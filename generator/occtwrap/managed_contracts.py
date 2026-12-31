"""Compare actual local RID candidates before sharing any managed assembly."""
from __future__ import annotations

from pathlib import Path
import argparse
import sys
import zipfile

from .delivery import inspect_feed, zip_hash
from .frameworks import contract_filename, lib_prefix, package_frameworks
from .model import meta_packages, read_json, write_json
from .provenance import fingerprint, inventory, now, tree_files


def _inventory_matches(observed: dict, recorded: dict) -> bool:
    """Compare file sets by exact path, SHA-256 and size across Windows/POSIX path sorting."""
    obs_files, rec_files = observed.get("files"), recorded.get("files")
    if not isinstance(obs_files, list) or not isinstance(rec_files, list):
        return False
    if recorded.get("fingerprint") != fingerprint(rec_files) or len(obs_files) != len(rec_files):
        return False
    return ({row["path"]: (row["sha256"], row["size"]) for row in obs_files}
            == {row["path"]: (row["sha256"], row["size"]) for row in rec_files})


def independent_output(inputs: list[Path], output: Path) -> Path:
    """Reject writes into immutable inputs before creating any report directory."""
    output = output.resolve()
    if any(output.is_relative_to(path.resolve()) for path in inputs):
        raise ValueError("Output must be outside every input candidate.")
    return output


def load_candidate(root: Path) -> dict:
    root = root.resolve()
    checksum = root / "checksums.json"
    recorded = read_json(checksum)
    observed = inventory(root, [path for path in tree_files(root) if path != checksum])
    if not _inventory_matches(observed, recorded):
        raise ValueError("Candidate files differ from their immutable inventory: " + str(root))
    state = read_json(root / "candidate.json")
    if state.get("status") != "local_development_candidate" or state.get("packaging") != "succeeded":
        raise ValueError("A complete single-RID local candidate is required.")
    sources = read_json(root / "evidence/source-inputs.json")
    if state["source_fingerprint"] != sources["fingerprint"] or not _inventory_matches(inventory(root / "source"), sources):
        raise ValueError("Candidate author-source snapshot differs from its build.")
    generated = inventory(root / "managed-inputs")
    if not _inventory_matches(generated, read_json(root / "managed-inputs.json")):
        raise ValueError("Candidate generated managed inputs differ from their snapshot.")
    expected_generated = {row["path"]: row["sha256"] for row in read_json(root / "evidence/generated-files.json")["files"]
                          if row["path"].startswith("csharp/") and row["path"].endswith(".cs")
                          or row["path"].startswith("managed/") and row["path"].endswith(".props")}
    if {row["path"]: row["sha256"] for row in generated["files"]} != expected_generated or not any(name.endswith(".cs") for name in expected_generated):
        raise ValueError("Managed inputs do not match the original generated-file inventory.")
    config = read_json(root / "evidence/production-config.json")
    plan = read_json(root / "evidence/binding-plan.json")
    inspection = inspect_feed(root / "feed", config, plan, state["rid"])
    if inspection != read_json(root / "package-inspection.json"):
        raise ValueError("Candidate package inspection differs from actual bytes.")
    frameworks = package_frameworks(config)
    primary = frameworks[0]
    assembly_names = {"OCCT.Wrapper." + module["name"] for module in plan["modules"]}
    meta = meta_packages(config)
    contracts = {}
    for fw in frameworks:
        contract = read_json(root / "evidence" / contract_filename(fw, primary))
        if contract.get("schema_version") != 1 or contract.get("status") != "metadata_read_only":
            raise ValueError(f"Actual compiled-assembly metadata report is required for {fw}.")
        if set(contract["assemblies"]) != assembly_names:
            raise ValueError(f"Contract report for {fw} does not cover the complete managed module group.")
        lib = lib_prefix(fw)
        for row in inspection["packages"]:
            with zipfile.ZipFile(root / "feed" / row["path"]) as archive:
                for module in row["modules"]:
                    if module in meta:
                        continue
                    name = "OCCT.Wrapper." + module
                    if zip_hash(archive, lib + name + ".dll") != contract["assemblies"][name]["sha256"]:
                        raise ValueError(f"Contract report ({fw}) belongs to a different compiled assembly: {name}")
                    if not contract["assemblies"][name].get("rows"):
                        raise ValueError(f"Empty assembly contract ({fw}): {name}")
        contracts[fw] = contract
    return {"root": str(root), "state": state, "sources": sources, "generated": generated,
            "inspection": inspection, "plan": plan, "config": config,
            "contract": contracts[primary], "contracts": contracts}


def compare_inputs(left: dict, right: dict) -> list[dict]:
    """Strong source + metadata equality; native ABI fingerprints remain RID-local."""
    differences = []
    for key in ("version", "source_fingerprint"):
        if left["state"][key] != right["state"][key]:
            differences.append({"kind": key, "left": left["state"][key], "right": right["state"][key]})
    left_fws = package_frameworks(left.get("config"))
    right_fws = package_frameworks(right.get("config"))
    if left_fws != right_fws:
        differences.append({"kind": "framework", "left": list(left_fws), "right": list(right_fws)})
    for key in ("type_owners", "handle_owners"):
        if left["plan"][key] != right["plan"][key]:
            differences.append({"kind": key, "left": left["plan"][key], "right": right["plan"][key]})
    def graph(candidate):
        return {row["name"]: sorted(row["depends_on"]) for row in candidate["plan"]["modules"]}
    if graph(left) != graph(right):
        differences.append({"kind": "module_graph", "left": graph(left), "right": graph(right)})
    a = {row["path"]: row["sha256"] for row in left["generated"]["files"]}
    b = {row["path"]: row["sha256"] for row in right["generated"]["files"]}
    for path in sorted(a.keys() | b.keys()):
        if a.get(path) != b.get(path):
            differences.append({"kind": "generated_managed_input", "path": path, "left": a.get(path), "right": b.get(path)})
    left_contracts = left.get("contracts") or {left_fws[0]: left["contract"]}
    right_contracts = right.get("contracts") or {right_fws[0]: right["contract"]}
    for fw in sorted(set(left_contracts) | set(right_contracts)):
        if fw not in left_contracts or fw not in right_contracts:
            differences.append({"kind": "contract_framework", "framework": fw, "left": fw in left_contracts, "right": fw in right_contracts})
            continue
        a, b = left_contracts[fw]["assemblies"], right_contracts[fw]["assemblies"]
        for name in sorted(a.keys() | b.keys()):
            if name not in a or name not in b:
                differences.append({"kind": "assembly_presence", "framework": fw, "assembly": name, "left": name in a, "right": name in b})
                continue
            # SHA/MVID/debug paths may differ. Metadata and exact source equality are
            # prerequisites, not a claim that every RID's native behavior is equal.
            ar, br = a[name]["rows"], b[name]["rows"]
            for identity in sorted(ar.keys() | br.keys()):
                if ar.get(identity) != br.get(identity):
                    differences.append({"kind": "managed_metadata", "framework": fw, "assembly": name, "member": identity, "left": ar.get(identity), "right": br.get(identity)})
    return differences


def compare_candidates(candidates: list[Path], output: Path) -> dict:
    output = independent_output(candidates, output)
    output.mkdir(parents=True, exist_ok=False)
    try:
        if len(candidates) < 2:
            raise ValueError("At least two independently built RID candidates are required.")
        loaded = [load_candidate(path) for path in candidates]
        rids = [item["state"]["rid"] for item in loaded]
        if len(set(rids)) != len(rids):
            raise ValueError("Each comparison input must have a distinct RID.")
        first = loaded[0]
        differences = [{"rid": value["state"]["rid"], **difference} for value in loaded[1:] for difference in compare_inputs(first, value)]
        report = {"schema_version": 1, "created_at": now(), "status": "equal_source_and_metadata" if not differences else "different",
                  "inputs": [{"candidate": item["root"], "rid": item["state"]["rid"], "abi_fingerprint": item["state"]["abi_fingerprint"],
                              "source_fingerprint": item["state"]["source_fingerprint"],
                              "assemblies": {name: row["sha256"] for name, row in item["contract"]["assemblies"].items()},
                              "assemblies_by_framework": {fw: {name: row["sha256"] for name, row in c["assemblies"].items()} for fw, c in item["contracts"].items()}}
                             for item in loaded], "differences": differences, "runtime": "not_run",
                  "limitation": "Equal metadata and exact authored/generated inputs permit considering one managed assembly set. A merged package still needs fresh per-RID consumption; method IL bodies and native behavior are not compared here."}
        write_json(output / "comparison.json", report)
        return report
    except BaseException as error:
        write_json(output / "comparison-failure.json", {"status": "failed", "error": str(error)})
        raise


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate", type=Path, action="append", required=True)
    parser.add_argument("--output", type=Path, required=True)
    arguments = parser.parse_args()
    report = compare_candidates(arguments.candidate, arguments.output)
    return 0 if report["status"] == "equal_source_and_metadata" else 1
