"""Conservative class-level accounting over exact, independently attributed members."""
from collections import defaultdict
from pathlib import Path
import json
import re

from .emit import identifier
from .member_evidence import variants


def summarize(plan: dict, coverage: dict, generated: Path, namespace: str,
              native: dict | None = None, managed: dict | None = None,
              contract: dict | None = None, runtime: dict | None = None) -> dict:
    expected = variants(plan)
    successful = {}
    stages = (("native", native, "native_members_attributed", "native_member_attributed"),
              ("managed", managed, "managed_members_attributed", "managed_member_attributed"),
              ("runtime", runtime, "runtime_members_attributed", "runtime_member_observed"))
    for stage, report, status, member_status in stages:
        if report is None:
            successful[stage] = None
            continue
        if report["status"] != status or len(report["members"]) != len(expected) or {row["binding_id"] for row in report["members"]} != set(expected):
            raise ValueError("Class accounting needs exact complete member evidence: " + stage)
        successful[stage] = {row["binding_id"] for row in report["members"] if row["status"] == member_status}
    if managed is not None and (contract is None or contract.get("status") != "metadata_read_only"):
        raise ValueError("Managed class accounting requires actual assembly metadata.")
    by_receiver = defaultdict(set)
    for key, row in expected.items():
        by_receiver[(row["owner"], row["receiver"])].add(key)
    rows = []
    external_support = {row['type'] for row in plan.get('external_support_bases', [])}
    support_rows = []
    for native_name, owner in sorted(plan["type_owners"].items()):
        proxy = identifier(native_name)
        if plan["handle_owners"].get("Handle_" + proxy) == owner:
            proxy = "Handle_" + proxy
        path = generated / "csharp" / owner / (proxy + ".cs")
        text = path.read_text(encoding="utf-8-sig") if path.is_file() else ""
        present = bool(re.search(r"\bpublic\s+(?:(?:abstract|sealed|partial|static)\s+)*class\s+" + re.escape(proxy) + r"\b", text))
        if not present:
            raise ValueError("An admitted class has no actual public generated proxy: " + native_name)
        ids = by_receiver[(owner, native_name)]
        row = dict(native_type=native_name, proxy=namespace + "." + proxy, owner=owner,
                   generated=True, admitted_parameter_variants=len(ids),
                   native_compiled=None, managed_compiled=None, runtime_exercised=None,
                   runtime_complete_admitted_surface=None)
        if native is not None:
            row["native_compiled"] = bool(ids) and ids <= successful["native"]
            if not ids:
                row["native_count_exclusion"] = "no attributed native member variants; type-level native compilation is not inferred from module success"
        if managed is not None:
            assembly = contract["assemblies"]["OCCT.Wrapper." + owner]
            type_row = assembly["rows"].get("Type|" + row["proxy"])
            if type_row is None or json.loads(type_row)["flags"] & 7 != 1:
                raise ValueError("Public class is absent from its actual owner assembly: " + row["proxy"])
            row["managed_compiled"] = ids <= successful["managed"]
        if runtime is not None:
            row["runtime_exercised"] = bool(ids & successful["runtime"])
            row["runtime_complete_admitted_surface"] = bool(ids) and ids <= successful["runtime"]
        (support_rows if native_name in external_support else rows).append(row)
    fields = {"generated_classes": "generated", "native_compiled_classes": "native_compiled",
              "managed_compiled_classes": "managed_compiled", "runtime_exercised_classes": "runtime_exercised",
              "runtime_complete_admitted_surface_classes": "runtime_complete_admitted_surface"}
    modules = []
    for item in coverage["modules"]:
        owned = [row for row in rows if row["owner"] == item["module"]]
        result = dict(module=item["module"], candidate_classes=item["candidate_classes"], admitted_classes=len(owned))
        for name, key in fields.items():
            measured = key == "generated" or successful["native" if key == "native_compiled" else "managed" if key == "managed_compiled" else "runtime"] is not None
            result[name] = sum(row[key] is True for row in owned) if measured else None
        result["native_class_count_exclusions"] = sum("native_count_exclusion" in row for row in owned) if native is not None else None
        modules.append(result)
    totals = {key: sum(row[key] for row in modules) if all(row[key] is not None for row in modules) else None
              for key in ("candidate_classes", "admitted_classes", *fields, "native_class_count_exclusions")}
    return dict(schema_version=1, status="class_stage_evidence_only", totals=totals, modules=modules, classes=rows,
                external_support_classes=support_rows,
                definitions={"denominator": "Indexed native classes; one owning Handle proxy or value/view proxy per admitted type. Namespace utilities and synthesized container instances are separate, not counted as native classes.",
                             "generated": "Actual public C# class declaration in the inventoried SWIG snapshot.",
                             "native_compiled": "Nonempty admitted native member surface with all parameter variants attributed to actual exports. Empty surfaces remain excluded from this conservative count.",
                             "managed_compiled": "Public class in exact compiled metadata, and all admitted parameter variants have compiled IL attribution.",
                             "runtime_exercised": "At least one admitted native action observed in a passing scenario; does not establish all class behaviors.",
                             "runtime_complete_admitted_surface": "Every admitted parameter variant observed, not exhaustive behavioral or lifetime correctness."},
                unmeasured="null", acceptance="independent_gates")
