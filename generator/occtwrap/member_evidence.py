"""Attribute admitted native members to actual SWIG and compiled artifacts.

IDs are generated from indexed signatures, never from a hand-maintained API list.
Source presence, compiled methods and runtime behavior remain separate evidence.
"""
from __future__ import annotations

from collections import defaultdict
from bisect import bisect_right
from pathlib import Path
import hashlib
import json
import re
import xml.etree.ElementTree as ET

from .model import sha256


ATTRIBUTE = "global::OCCT.Diagnostics.BindingMemberAttribute"


def identity(*parts) -> str:
    return hashlib.sha256(json.dumps(parts, ensure_ascii=True, separators=(",", ":")).encode("utf-8")).hexdigest()


def member(owner: str, receiver: str, proxy: str, signature: str, kind: str) -> dict:
    return {"owner": owner, "receiver": receiver, "type": proxy, "signature": signature,
            "member_id": "m_" + identity(owner, receiver, signature), "kind": kind,
            "verification": "not_run", "variants": []}


def tag(row: dict, target: str, parameters: list, result: str, const: bool = False,
        constructor_result: bool = False) -> list[str]:
    """Features precede the corresponding declaration/extend/template instance."""
    types = [parameter.type for parameter in parameters]
    selector = target + "(" + ", ".join(types) + ")" + (" const" if const else "")
    binding_id = "b_" + identity(row["member_id"], selector, result)
    if any(item["binding_id"] == binding_id for item in row["variants"]):
        raise ValueError("Duplicate emitted member variant: " + selector)
    row["variants"].append({"binding_id": binding_id, "selector": selector,
                            "parameter_types": types, "result": result, "arity": len(types)})
    exception = "OCCT_AUTO_CONSTRUCTOR_EXCEPTION" if constructor_result else "OCCT_AUTO_EXCEPTION"
    if row.get('exception_storage_guard'):
        exception = 'OCCT_EXCEPTION_CONSTRUCTOR_EXCEPTION' if constructor_result else 'OCCT_EXCEPTION_AUTO_EXCEPTION'
    nullable = '[return: global::System.Diagnostics.CodeAnalysis.MaybeNull]\n' if result == 'OCCTBinding::NullableUtf8' else ''
    return [f'%feature("occt:binding") {selector} "{binding_id}";',
            f'%exception {selector} {{ {exception}(OCCTBinding::RecordMemberCall("{binding_id}");) }}',
            f'%feature("cs:attributes") {selector} %{{\n{nullable}[{ATTRIBUTE}("{binding_id}")]\n%}}']


def variants(plan: dict) -> dict[str, dict]:
    result = {}
    member_ids = set()
    for row in plan["members"]:
        if row["member_id"] in member_ids or not row["variants"]:
            raise ValueError("Duplicate member or admitted member without a variant: " + row["signature"])
        member_ids.add(row["member_id"])
        for variant in row["variants"]:
            key = variant["binding_id"]
            if key in result:
                raise ValueError("Duplicate binding ID: " + key)
            result[key] = {key: value for key, value in row.items() if key != "variants"} | variant
    return result


def xml_bindings(path: Path) -> dict[str, str]:
    """Read post-C#-backend XML; imports/template declarations are not outputs."""
    result = {}
    # Full Foundation alone produces a multi-gigabyte SWIG XML dump. Retain
    # only the current ancestry and direct member attributes, not its repeated
    # symbol-table trees. Detach completed elements as well as clearing them.
    stack = []
    for event, node in ET.iterparse(path, events=("start", "end")):
        if event == "start":
            parent = stack[-1] if stack else None
            skipped = node.tag == "import" or bool(parent and (parent[1] or parent[0].tag == "attributelist"))
            stack.append([node, skipped, {}])
            continue
        frame = stack[-1]
        if node.tag == "attribute" and len(stack) >= 3 and stack[-2][0].tag == "attributelist":
            owner = stack[-3]
            if not owner[1] and owner[0].tag in ("cdecl", "constructor"):
                owner[2][node.attrib["name"]] = node.attrib.get("value", "")
        elif node.tag == "attributelist" and len(stack) >= 2:
            owner = stack[-2]
            attributes = owner[2]
            # SWIG sets wrap:name BEFORE its overload-ignore check.
            if attributes.get("feature_occt_binding") and attributes.get("wrap_name") and any(
                    attributes.get(key) not in (None, "0", "") for key in ("overload_ignore", "feature_ignore")):
                owner[1] = True
        elif not frame[1] and node.tag in ("cdecl", "constructor"):
            key, symbol = frame[2].get("feature_occt_binding"), frame[2].get("wrap_name")
            if key and symbol:
                if not re.fullmatch(r"b_[0-9a-f]{64}", key) or not re.fullmatch(r"[A-Za-z_]\w*", symbol):
                    raise ValueError("Invalid SWIG binding identity or export symbol.")
                if key in result and result[key] != symbol:
                    raise ValueError("A binding ID mapped to multiple native exports: " + key)
                result[key] = symbol
        stack.pop()
        node.clear()
        if stack:
            stack[-1][0].remove(node)
    return result


def cpp_bindings(text: str) -> dict[str, str]:
    """Read exact action IDs from this pinned SWIG backend's exported bodies.

    This is generated-format evidence, not a parser for upstream C++ APIs.
    Markers in helper definitions/declarations cannot prove an exported action.
    """
    result = {}
    exports = list(re.finditer(r"^SWIGEXPORT\s+[^\r\n]*?\bSWIGSTDCALL\s+([A-Za-z_]\w*)\s*\([^\r\n]*\)\s*\{\s*$", text, re.M))
    for position, match in enumerate(exports):
        limit = exports[position + 1].start() if position + 1 < len(exports) else len(text)
        body = text[match.end():limit]
        closing = re.search(r"^}\s*$", body, re.M)
        if not closing:
            raise ValueError("Unterminated generated export: " + match.group(1))
        body = body[:closing.start()]
        # A trace is injected immediately after the native action by %exception.
        # It is not a comment or string containing a method-name approximation.
        markers = re.findall(r'(?<![\\\w])OCCTBinding::RecordMemberCall\("(b_[0-9a-f]{64})"\);', body)
        if len(markers) > 1:
            raise ValueError("Multiple action IDs in one generated export: " + match.group(1))
        for key in markers:
            if key in result:
                raise ValueError("A binding ID mapped to multiple generated exports: " + key)
            result[key] = match.group(1)
    return result


def generated(plan: dict, root: Path, xml_root: Path) -> dict:
    """Inspect actual generated files. No count is inferred from SWIG exit code."""
    expected = variants(plan)
    rows, files, failures = [], {}, []
    for module in plan["modules"]:
        name = module["name"]
        wanted = {key: row for key, row in expected.items() if row["owner"] == name}
        cpp = root / "cpp" / name / f"{name}_wrap.cxx"
        cpp_text = cpp.read_text(encoding="utf-8-sig")
        mapped = cpp_bindings(cpp_text)
        xml = xml_root / f"swig-{name}.xml"
        if xml.exists():
            xml_mapped = xml_bindings(xml)
            if mapped != xml_mapped:
                failures.append({"module": name, "reason": "generated export action IDs differ from diagnostic SWIG XML"})
                mapped = {key: symbol for key, symbol in mapped.items() if xml_mapped.get(key) == symbol}
            # Optional XML is additional evidence, never a substitute for an
            # actual exported body. Preserve it and its hash when requested.
            files[f"xml/{name}"] = {"path": str(xml), "sha256": sha256(xml)}
        cpp_newlines = [match.start() for match in re.finditer("\n", cpp_text)]
        definitions = {}
        for match in re.finditer(r"\bSWIGEXPORT\s+[^\r\n]*?\bSWIGSTDCALL\s+([A-Za-z_]\w*)\s*\(", cpp_text):
            definitions.setdefault(match.group(1), bisect_right(cpp_newlines, match.start()) + 1)
        cpp_path = cpp.relative_to(root).as_posix()
        files[cpp_path] = {"path": cpp_path, "sha256": sha256(cpp)}
        imports, markers = defaultdict(list), defaultdict(list)
        # Recognize this pinned SWIG backend's output format, not arbitrary C#.
        # The later metadata reader checks compiled methods and IL call edges.
        for source in sorted((root / "csharp" / name).glob("*.cs")):
            relative = source.relative_to(root).as_posix()
            text = source.read_text(encoding="utf-8-sig")
            newlines = [match.start() for match in re.finditer("\n", text)]
            files[relative] = {"path": relative, "sha256": sha256(source)}
            const_match = re.search(
                r'#if\s+NETSTANDARD2_0\s+internal const string NativeLibraryName = "([^"\r\n]+)";\s+#else\s+internal const string NativeLibraryName = "([^"\r\n]+)";\s+#endif',
                text,
            )
            native_const_lib = None
            if const_match:
                ns20_lib, default_lib = const_match.groups()
                if ns20_lib == default_lib + ".dll":
                    native_const_lib = default_lib
            pattern = r'\[global::System\.Runtime\.InteropServices\.DllImport\((?:"([^"\r\n]+)"|(NativeLibraryName)),\s*EntryPoint="([^"\r\n]+)"\)\]\s*(?:\[[^\r\n]+\]\s*)*public static extern [^\r\n(]+?\s+(\w+)\('
            for match in re.finditer(pattern, text):
                literal_lib, const_ref, entry, method_name = match.groups()
                library = literal_lib if literal_lib is not None else (native_const_lib or "")
                imports[entry].append({"library": library, "method": method_name, "path": relative,
                                       "line": bisect_right(newlines, match.start()) + 1})
            marker_pattern = r'\[' + re.escape(ATTRIBUTE) + r'\("(b_[0-9a-f]{64})"\)\]'
            for match in re.finditer(marker_pattern, text):
                markers[match.group(1)].append({"path": relative, "line": bisect_right(newlines, match.start()) + 1})
        unexpected = (mapped.keys() | markers.keys()) - wanted.keys()
        if unexpected:
            failures.append({"module": name, "reason": "unexpected binding IDs in module output", "ids": sorted(unexpected)})
        for key, variant in sorted(wanted.items()):
            entry = mapped.get(key)
            links = imports.get(entry, [])
            definition_line = definitions.get(entry)
            reasons = []
            if entry is None:
                reasons.append("no attributed native action in an emitted SWIG export (or diagnostic XML mismatch)")
            if len(links) != 1 or links and links[0]["library"] != module["bridge"]:
                reasons.append("missing/ambiguous PInvoke entry or wrong bridge")
            if not markers.get(key):
                reasons.append("no attributed C# proxy method/constructor")
            if definition_line is None:
                reasons.append("no native wrapper definition in generated C++")
            if reasons:
                failures.append({"module": name, "binding_id": key, "reasons": reasons})
            rows.append({**variant, "status": "missing" if reasons else "generated_source_observed",
                         "entry_point": entry, "pinvoke": links, "proxy": markers.get(key, []),
                         "native": None if definition_line is None else {"path": cpp_path, "line": definition_line}})
    counts = counts_by_member(plan, rows, "generated_source_observed")
    return {"schema_version": 1, "status": "incomplete" if failures else "generated_members_attributed",
            "members": rows, "counts": counts, "files": files, "failures": failures,
            "native_compile": "not_checked", "managed_compile": "not_checked", "runtime": "not_run",
            "definition": "A member counts only when every admitted parameter variant has its exact action ID inside a generated C++ export body, C# marker and matching PInvoke entry. Optional diagnostic XML must agree. Source presence does not prove compiled association or runtime behavior."}


def counts_by_member(plan: dict, rows: list[dict], successful_status: str) -> dict:
    observed = {row["binding_id"] for row in rows if row["status"] == successful_status}
    result = {module["name"]: {"complete_members": 0, "complete_variants": 0} for module in plan["modules"]}
    for row in plan["members"]:
        ids = {item["binding_id"] for item in row["variants"]}
        result[row["owner"]]["complete_variants"] += len(ids & observed)
        result[row["owner"]]["complete_members"] += bool(ids) and ids <= observed
    return result


def apply_counts(coverage: dict, report: dict, field: str) -> None:
    """Apply only measured successful-stage totals; keep every other stage null."""
    statuses = {"swig_generated_members": "generated_members_attributed",
                "native_compiled_members": "native_members_attributed",
                "managed_compiled_members": "managed_members_attributed",
                "runtime_tested_members": "runtime_members_attributed"}
    if field not in statuses or report["status"] != statuses[field]:
        raise ValueError("Only a complete attributed stage may update coverage totals.")
    if set(report["counts"]) != {row["module"] for row in coverage["modules"]}:
        raise ValueError("Member evidence and coverage module sets differ.")
    for module in coverage["modules"]:
        module[field] = report["counts"][module["module"]]["complete_members"]
    coverage[field] = sum(row[field] for row in coverage["modules"])
    coverage["status"] = "separate_stage_evidence_available_not_runtime_acceptance"


def native(plan: dict, source: dict, bridges: dict[str, Path], rid: str) -> dict:
    from .native_symbols import functions

    if source.get("status") != "generated_members_attributed":
        raise ValueError("Native attribution requires successful SWIG source attribution.")
    expected = variants(plan)
    sources = {row["binding_id"]: row for row in source["members"]}
    if set(expected) != set(sources):
        raise ValueError("Generated member evidence belongs to a different binding plan.")
    image_format = "PE" if rid.startswith("win-") else "Mach-O" if rid.startswith("osx-") else "ELF"
    rows, files, failures = [], {}, []
    for module in plan["modules"]:
        name = module["name"]
        observed = functions(bridges[name])
        files[name] = observed
        if observed["format"] != image_format or observed["architecture"] != rid.split("-")[1]:
            raise ValueError("Compiled bridge format/architecture differs from target RID: " + name)
        exported = set(observed["functions"])
        for key, variant in sorted(expected.items()):
            if variant["owner"] != name:
                continue
            entry = sources[key]["entry_point"]
            found = entry in exported
            if not found:
                failures.append({"binding_id": key, "entry_point": entry, "reason": "expected bridge function is not a local executable export"})
            rows.append({"binding_id": key, "member_id": variant["member_id"], "owner": name, "entry_point": entry,
                         "status": "native_member_attributed" if found else "missing"})
    return {"schema_version": 1, "status": "incomplete" if failures else "native_members_attributed", "rid": rid,
            "members": rows, "counts": counts_by_member(plan, rows, "native_member_attributed"),
            "files": files, "failures": failures, "managed_compile": "not_checked", "runtime": "not_run"}


def managed(plan: dict, source: dict, contract: dict, assemblies: dict[str, Path]) -> dict:
    """Attribute metadata/IL edges from the exact assemblies supplied by the build."""
    if source.get("status") != "generated_members_attributed" or contract.get("status") != "metadata_read_only":
        raise ValueError("Successful source attribution and actual assembly metadata are required.")
    expected = variants(plan)
    sources = {row["binding_id"]: row for row in source["members"]}
    if set(sources) != set(expected):
        raise ValueError("Generated member evidence belongs to a different binding plan.")
    rows, failures, files = [], [], {}
    for module in plan["modules"]:
        name = "OCCT.Wrapper." + module["name"]
        path, metadata = assemblies[name], contract["assemblies"][name]
        if sha256(path) != metadata["sha256"]:
            raise ValueError("Compiled metadata hash differs from actual assembly: " + name)
        files[name] = {"path": str(path), "sha256": metadata["sha256"]}
        evidence = metadata.get("binding_evidence")
        if evidence is None:
            raise ValueError("Contract reader did not record compiled member/IL evidence.")
        owned = {key for key, row in expected.items() if row["owner"] == module["name"]}
        if {row["binding_id"] for row in evidence} - owned:
            raise ValueError("Compiled member attribute belongs to another module/plan: " + name)
        evidence_by_id = defaultdict(list)
        for row in evidence:
            evidence_by_id[row["binding_id"]].append(row)
        expected_library = (
            module["bridge"] + ".dll"
            if metadata.get("target_framework") == ".NETStandard,Version=v2.0"
            else module["bridge"]
        )
        for key in sorted(owned):
            entry = sources[key]["entry_point"]
            matches = [row for row in evidence_by_id[key] if row["public"]
                       and any(edge["library"] == expected_library and edge["entry_point"] == entry for edge in row["imports"])]
            if not matches:
                failures.append({"binding_id": key, "reason": "no public attributed compiled member reaches the expected PInvoke through IL calls"})
            rows.append({"binding_id": key, "member_id": expected[key]["member_id"], "owner": module["name"],
                         "status": "managed_member_attributed" if matches else "missing", "compiled_methods": matches})
    return {"schema_version": 1, "status": "incomplete" if failures else "managed_members_attributed",
            "members": rows, "counts": counts_by_member(plan, rows, "managed_member_attributed"),
            "files": files, "failures": failures, "native_compile": "not_checked", "runtime": "not_run"}


def runtime(plan: dict, native_report: dict, managed_report: dict, consumer: dict, loaded: dict) -> dict:
    """Join observed native action IDs to this exact compiled and loaded build.

    A passing scenario proves only that the recorded actions ran in that scenario;
    it does not establish all behaviors of an API or execution on worker threads.
    """
    expected = variants(plan)
    if native_report.get("status") != "native_members_attributed" or managed_report.get("status") != "managed_members_attributed":
        raise ValueError("Runtime attribution requires both compiled member reports.")
    for report in (native_report, managed_report):
        if {row["binding_id"] for row in report["members"]} != set(expected):
            raise ValueError("Compiled member evidence belongs to another binding plan.")
    if consumer.get("abi") != plan["abi_fingerprint"]:
        raise ValueError("Runtime ABI differs from the binding plan.")
    if consumer.get("member_trace_scope") != "current_thread_completed_native_actions_in_passing_scenarios":
        raise ValueError("Consumer did not record native action traces.")
    if loaded.get("status") != "passed":
        raise ValueError("Actual loaded native modules were not verified.")
    modules = loaded.get("modules", [])
    if len({row["file"] for row in modules}) != len(modules):
        raise ValueError("Duplicate loaded module identities.")
    loaded_hashes = {row["file"]: row["sha256"] for row in modules}
    artifacts = consumer.get("binding_artifacts", {})
    for report in (native_report, managed_report):
        for item in report["files"].values():
            name = Path(item["path"]).name
            if artifacts.get(name) != item["sha256"]:
                raise ValueError("Consumer artifact differs from compiled evidence: " + name)
            if report is native_report and loaded_hashes.get(name) != item["sha256"]:
                raise ValueError("Actual loaded bridge differs from compiled evidence: " + name)
    scenarios = consumer.get("results", [])
    if not scenarios or len({row["name"] for row in scenarios}) != len(scenarios):
        raise ValueError("Missing or duplicate runtime scenarios.")
    evidence = defaultdict(list)
    for scenario in scenarios:
        ids = scenario.get("binding_ids", [])
        if not isinstance(ids, list) or any(key not in expected for key in ids):
            raise ValueError("Unknown runtime binding ID.")
        if scenario["status"] == "passed":
            for key in set(ids):
                evidence[key].append(scenario["name"])
    rows = [{"binding_id": key, "member_id": variant["member_id"], "owner": variant["owner"],
             "status": "runtime_member_observed" if key in evidence else "not_observed",
             "scenarios": sorted(evidence.get(key, []))} for key, variant in sorted(expected.items())]
    failures = [row["name"] for row in scenarios if row["status"] != "passed"]
    return {"schema_version": 1, "status": "runtime_members_attributed", "members": rows,
            "counts": counts_by_member(plan, rows, "runtime_member_observed"), "scenario_failures": failures,
            "acceptance": "see_independent_gates", "scope": consumer["member_trace_scope"],
            "definition": "All admitted parameter variants must have executed native actions in passing scenarios; unobserved variants are not counted. This is execution evidence, not exhaustive API correctness or leak proof."}
