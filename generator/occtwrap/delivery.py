"""Explicit, local-only delivery tooling. Never publishes, signs, or starts CI."""
from __future__ import annotations

from pathlib import Path, PurePosixPath
import argparse
import hashlib
import json
import shutil
import sys
import xml.etree.ElementTree as ET
import zipfile

from .model import confined, meta_packages, read_json, sha256, write_json
from .packages import package_layout
from .provenance import capture_tools, fingerprint, inventory, now, source_inventory


NS = {"n": "http://schemas.microsoft.com/packaging/2013/05/nuspec.xsd"}


def zip_hash(archive: zipfile.ZipFile, name: str) -> str:
    digest = hashlib.sha256()
    with archive.open(name) as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest().upper()


def inspect_feed(feed: Path, config: dict, plan: dict, rid: str, variant_plans: dict[str, dict] | None = None) -> dict:
    """Inspect actual nupkg contents, independent of their packing input files."""
    version = config["wrapper_version"]
    modules = {module["name"]: module for module in plan["modules"]}
    meta = meta_packages(config)
    modules.update(meta)
    layout = package_layout(config, plan)
    plans = variant_plans or {rid: plan}
    if rid not in plans or (variant_plans is not None and len(plans) < 2):
        raise ValueError("Multi-RID inspection requires at least two explicit plans including the selected RID.")
    for value in plans.values():
        if {row["name"]: row["depends_on"] for row in value["modules"]} != {row["name"]: row["depends_on"] for row in plan["modules"]}:
            raise ValueError("Multi-RID package graphs differ.")
    owners, found, rows = {}, set(), []
    for package in sorted(feed.glob("*.nupkg")):
        with zipfile.ZipFile(package) as archive:
            names = [item.filename for item in archive.infolist() if not item.is_dir()]
            folded = set()
            for name in names:
                path = PurePosixPath(name)
                if path.is_absolute() or ".." in path.parts or "\\" in name or ":" in name or name.casefold() in folded:
                    raise ValueError(f"Duplicate or unsafe package entry: {package.name}: {name}")
                folded.add(name.casefold())
                if name.startswith("lib/") and not name.startswith("lib/net10.0/"):
                    raise ValueError("Only net10.0 assemblies may be delivered.")
                if name.startswith("runtimes/") and not any(name.startswith(f"runtimes/{platform}/native/") for platform in plans):
                    raise ValueError("Unexpected RID or non-native runtime asset: " + name)
            specs = [name for name in names if name.endswith(".nuspec")]
            if len(specs) != 1:
                raise ValueError(f"Exactly one nuspec required: {package}")
            metadata = ET.fromstring(archive.read(specs[0])).find("n:metadata", NS)
            if metadata is None:
                raise ValueError("Missing nuspec metadata.")
            identifier = metadata.findtext("n:id", namespaces=NS)
            group = (identifier or "").removeprefix("OCCT.Wrapper.")
            if identifier != "OCCT.Wrapper." + group or group not in layout or group in found:
                raise ValueError("Unexpected or duplicate package: " + str(identifier))
            if metadata.findtext("n:version", namespaces=NS) != version:
                raise ValueError("Mixed package version: " + str(identifier))
            dependencies = metadata.findall("n:dependencies/n:group/n:dependency", NS)
            groups = metadata.findall("n:dependencies/n:group", NS)
            if len(groups) != 1 or groups[0].attrib.get("targetFramework") not in ("net10.0", ".NETCoreApp10.0"):
                raise ValueError("Exactly one net10.0 dependency group is required.")
            actual = {item.attrib["id"]: item.attrib["version"] for item in dependencies}
            expected = {"OCCT.Wrapper." + name: f"[{version}]" for name in layout[group]["depends_on"]}
            if actual != expected or len(dependencies) != len(actual):
                raise ValueError("Package dependencies differ from the exact module graph: " + group)
            declared, manifest_names, assets = set(), set(), []
            # A package carries one manifest per member module and nothing from any other module.
            for module in layout[group]["modules"]:
                manifest_name = f"contentFiles/any/net10.0/occt/manifests/{module}.json"
                if manifest_name not in names:
                    raise ValueError(f"Package is missing a member module manifest: {group}: {module}")
                manifest_names.add(manifest_name)
                envelope = json.loads(archive.read(manifest_name))
                if variant_plans is None:
                    if envelope.get("schema_version") != 1:
                        raise ValueError("Single-RID inspection requires schema 1.")
                    variants = {rid: envelope}
                else:
                    if envelope.get("schema_version") != 2 or set(envelope.get("variants", {})) != set(plans):
                        raise ValueError("Multi-RID manifest variants differ from the requested plans.")
                    variants = envelope["variants"]
                for platform, manifest in variants.items():
                    for key, value in (("schema_version", 1), ("module", module), ("version", version), ("rid", platform), ("configuration", "Release"), ("abi_fingerprint", plans[platform]["abi_fingerprint"])):
                        if manifest.get(key) != value:
                            raise ValueError(f"Deployment manifest mismatch: {module}/{platform}.{key}")
                    if manifest.get("depends_on") != modules[module]["depends_on"]:
                        raise ValueError("Manifest dependencies differ from package dependencies.")
                    variant_declared = set()
                    for item in manifest["files"]:
                        relative = item["runtime_path"]
                        kind = item["kind"]
                        if kind == "resource":
                            member = "contentFiles/any/net10.0/" + relative
                        elif kind == "managed":
                            member = "lib/net10.0/" + relative
                        elif kind in ("toolkit", "bridge", "third_party", "executable"):
                            member = f"runtimes/{platform}/native/" + relative
                        else:
                            raise ValueError("Unknown deployment asset kind: " + kind)
                        if member in variant_declared or member not in names or zip_hash(archive, member) != item["sha256"].upper():
                            raise ValueError(f"Missing, duplicate or changed package asset: {module}: {member}")
                        variant_declared.add(member)
                        key = (platform, relative.casefold() if platform.startswith("win-") else relative)
                        if key in owners:
                            raise ValueError(f"Runtime asset has multiple owners: {relative}: {owners[key]}, {module}")
                        owners[key] = module
                    declared.update(variant_declared)
                    if module in meta and manifest["files"]:
                        raise ValueError(module + " must be a dependency-only package.")
                    if module not in meta and (not any(item["kind"] == "bridge" for item in manifest["files"]) or not any(item["kind"] == "managed" for item in manifest["files"])):
                        raise ValueError("Every product module needs a bridge and managed assembly: " + module)
                assets.extend(variants[rid]["files"])
            deployable = {name for name in names if name.startswith(("lib/", "runtimes/", "contentFiles/any/net10.0/"))}
            if deployable != declared | manifest_names:
                raise ValueError("Undeclared deployment assets: " + group)
            if {name for name in names if name.startswith("buildTransitive/")} != {f"buildTransitive/{identifier}.targets"}:
                raise ValueError("Expected one resource-copy target named after the package: " + group)
            license_node = metadata.find("n:license", NS)
            if license_node is None or license_node.attrib.get("type") != "file" or (license_node.text or "").strip() != "licenses/LICENSE_MIT.txt":
                raise ValueError("Package nuspec must declare <license type=\"file\">licenses/LICENSE_MIT.txt</license>: " + group)
            icon_node = metadata.find("n:icon", NS)
            if icon_node is None or (icon_node.text or "").strip() != "icon.png":
                raise ValueError("Package nuspec must declare <icon>icon.png</icon>: " + group)
            for required in ("README.md", "icon.png", "licenses/LICENSE_MIT.txt", "licenses/LICENSE_LGPL_21.txt", "licenses/OCCT_LGPL_EXCEPTION.txt", "licenses/THIRD-PARTY-NOTICES.md"):
                if required not in names:
                    raise ValueError("Required notice is missing from " + group + ": " + required)
            if not archive.read("icon.png").startswith(b"\x89PNG\r\n\x1a\n"):
                raise ValueError("Package icon.png must be a valid PNG image: " + group)
            rows.append({"package": group, "modules": layout[group]["modules"], "depends_on": layout[group]["depends_on"],
                         "path": package.name, "sha256": sha256(package), "entries": len(names), "assets": assets})
            found.add(group)
    if found != set(layout):
        raise ValueError("Candidate feed does not contain the complete package group: " + ", ".join(sorted(set(layout) - found)))
    result = {"schema_version": 1, "status": "package_contents_checked", "version": version, "rid": rid,
              "abi_fingerprint": plans[rid]["abi_fingerprint"], "packages": rows, "runtime_owners": {key: owner for (platform, key), owner in owners.items() if platform == rid},
              "native_dependency_closure": "not_checked_by_this_inspector", "runtime": "not_run"}
    if variant_plans is not None:
        result.update(rids=sorted(plans), deployment_manifest_schema=2)
    return result


def candidate(workspace: Path, run: Path, output: Path) -> None:
    """Copy an immutable local candidate; do not turn absent gates into passes."""
    output.mkdir(parents=True, exist_ok=False)
    try:
        build = read_json(run / "production-build.json")
        if build.get("status") != "packed" or build.get("action") != "Pack":
            raise ValueError("Candidate requires a successfully packed production run.")
        inputs = read_json(run / "source-inputs.json")
        current = source_inventory(workspace)
        if current != inputs:
            raise ValueError("Authored source changed after this build. Rebuild in a new run before assembling a candidate.")
        config = read_json(run / "production-config.json")
        plan = read_json(run / "binding-plan.json")
        feed = confined(workspace, build["feed"])
        inspection = inspect_feed(feed, config, plan, build["rid"])
        if build.get("source_fingerprint") != inputs["fingerprint"]:
            raise ValueError("Build/source identity mismatch.")
        package_output = output / "feed"
        package_output.mkdir()
        for row in inspection["packages"]:
            destination = package_output / row["path"]
            shutil.copyfile(feed / row["path"], destination)
            if sha256(destination) != row["sha256"]:
                raise ValueError("Package changed while copying: " + row["path"])
        # Fixed source snapshot, including wrapper rules and notices, not caches.
        for row in inputs["files"]:
            source = confined(workspace, row["path"])
            target = confined(output / "source", row["path"])
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, target)
            if sha256(target) != row["sha256"]:
                raise ValueError("Source changed while copying: " + row["path"])
        for path in sorted(run.iterdir()):
            if path.is_file() and (path.suffix in (".json", ".log") or path.name.startswith("swig-") and path.suffix == ".xml"):
                destination = output / "evidence" / path.name
                destination.parent.mkdir(exist_ok=True)
                shutil.copyfile(path, destination)
        if not (output / "evidence/managed-contract.json").is_file():
            raise ValueError("Candidate requires the actual managed metadata contract from this build.")
        generated = confined(workspace, build["generated_snapshot"])
        generated_files = read_json(run / "generated-files.json")
        for row in generated_files["files"]:
            if not (row["path"].startswith("csharp/") and row["path"].endswith(".cs")
                    or row["path"].startswith("managed/") and row["path"].endswith(".props")):
                continue
            source = confined(generated, row["path"])
            target = confined(output / "managed-inputs", row["path"])
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, target)
            if sha256(target) != row["sha256"]:
                raise ValueError("Generated managed input differs from this build: " + row["path"])
        managed_inputs = inventory(output / "managed-inputs")
        if not any(row["path"].endswith(".cs") for row in managed_inputs["files"]):
            raise ValueError("Candidate is missing generated C# inputs.")
        write_json(output / "managed-inputs.json", managed_inputs)
        write_json(output / "package-inspection.json", inspection)
        state = {"schema_version": 1, "created_at": now(), "status": "local_development_candidate",
                 "version": config["wrapper_version"], "rid": build["rid"], "abi_fingerprint": plan["abi_fingerprint"],
                 "source_fingerprint": inputs["fingerprint"], "build_run": str(run.relative_to(workspace)),
                 "generation": "succeeded", "native_compile": "succeeded", "managed_compile": "succeeded", "packaging": "succeeded",
                 "runtime": "not_run", "consumer_matrix": "not_run", "clean_system": "not_run", "reproducibility": "not_run",
                 "ci": "see_separate_workflow_run", "signing": "not_run", "public_release": "not_authorized",
                 "wrapper_license": "MIT", "lgpl_corresponding_source": "upstream_archive_plus_repo_source_and_occt_patches", "upstream_source": read_json(workspace / config["source_lock"])["downloads"],
                 "note": "Successful build steps do not satisfy acceptance gates. Independent reports remain separate."}
        write_json(output / "candidate.json", state)
        write_json(output / "checksums.json", inventory(output))
    except BaseException as error:
        write_json(output / "candidate-failure.json", {"status": "failed", "error": str(error), "failed_at": now()})
        raise


def compare_generated(left: Path, right: Path, output: Path) -> bool:
    output.mkdir(parents=True, exist_ok=False)
    def items(directory: Path) -> dict[str, str]:
        values = {path.relative_to(directory).as_posix(): sha256(path) for path in directory.rglob("*")
                  if path.is_file() and (path.suffix in (".cs", ".cxx", ".props") or path.name == "modules.cmake")}
        if not any(name.endswith(".cs") for name in values) or not any(name.endswith(".cxx") for name in values):
            raise ValueError("Both snapshots must contain actual generated C# and C++ files.")
        return values
    a, b = items(left), items(right)
    differences = [{"path": name, "left": a.get(name), "right": b.get(name)} for name in sorted(a.keys() | b.keys()) if a.get(name) != b.get(name)]
    write_json(output / "comparison.json", {"status": "passed" if not differences else "failed", "comparison": "exact bytes, no ignored code differences",
               "left": str(left), "right": str(right), "left_files": a, "right_files": b, "differences": differences,
               "limitation": "File comparison alone does not prove independent clean regeneration; keep both generation command records."})
    return not differences


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", type=Path, default=Path(__file__).resolve().parents[2])
    commands = parser.add_subparsers(dest="action", required=True)
    capture = commands.add_parser("capture-tools")
    capture.add_argument("--descriptor", type=Path, required=True)
    capture.add_argument("--output", required=True)
    capture.add_argument("--occt-source", required=True)
    create = commands.add_parser("candidate")
    create.add_argument("--run", required=True)
    create.add_argument("--output", required=True)
    compare = commands.add_parser("compare-generation")
    compare.add_argument("--left", required=True)
    compare.add_argument("--right", required=True)
    compare.add_argument("--output", required=True)
    arguments = parser.parse_args()
    workspace = arguments.workspace.resolve()
    output = confined(workspace, arguments.output)
    if arguments.action == "capture-tools":
        output.mkdir(parents=True, exist_ok=False)
        observed = capture_tools(read_json(arguments.descriptor), workspace)
        observed["source_inventory"] = inventory(confined(workspace, arguments.occt_source))
        write_json(output / "toolchain.observed.json", observed)
    elif arguments.action == "candidate":
        candidate(workspace, confined(workspace, arguments.run), output)
    else:
        return 0 if compare_generated(confined(workspace, arguments.left), confined(workspace, arguments.right), output) else 1
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as error:
        print(str(error), file=sys.stderr)
        raise SystemExit(1)
