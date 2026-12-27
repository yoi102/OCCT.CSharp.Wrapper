"""Minimum product capabilities and honest per-module binding-input accounting.

These reports describe indexed declarations and admitted SWIG inputs. They do
not claim generated, compiled, callable, or runtime-tested API coverage.
"""
from __future__ import annotations

from collections import Counter
from pathlib import Path
import re
from .overloads import alternatives


def inspect_required(requirements: dict, policy, accepted: dict, scope_bindings: dict,
                     enums: list[dict], static_facades=None) -> dict:
    static_facades = static_facades or {}
    if requirements.get("schema_version") != 1:
        raise ValueError("Unsupported required-surface schema.")
    outcomes, identities = [], set()

    def bindings_for(name, method_name, active=()):
        if name in active:
            raise ValueError("Required surface encountered cyclic inheritance: " + name)
        if name in static_facades:
            return [binding for binding in static_facades[name] if binding.method.name == method_name]
        if name in accepted:
            record = policy.records[name]
            own = [binding for binding in accepted[name]
                   if (".ctor" if binding.method.kind == "CXXConstructorDecl" else binding.method.name) == method_name]
            if method_name == ".ctor" or record.transient:
                return own
            # A rejected own declaration still hides same-named base overloads.
            if any(method.name == method_name for method in record.methods) or any(item.rsplit("::", 1)[-1] == method_name for item in record.public_using):
                return own
            return own + [binding for base in record.bases for binding in bindings_for(base, method_name, (*active, name))]
        return [binding for (module, namespace), bindings in scope_bindings.items() if namespace == name
                for binding in bindings if binding.method.name == method_name]

    def add(identity, task, kind, name, reason=None, **details):
        if identity in identities:
            raise ValueError("Duplicate required-surface identity: " + identity)
        identities.add(identity)
        outcomes.append({"id": identity, "task": task, "kind": kind, "name": name,
                         "status": "missing" if reason else "admitted_input", "reason": reason, **details})

    for requirement in requirements.get("types", []):
        identity, name, task = requirement["id"], requirement["name"], requirement["task"]
        record = policy.records.get(name)
        present = name in accepted or name in static_facades or any(namespace == name for module, namespace in scope_bindings)
        reason = None if present else policy.excluded_types.get(name, "absent from admitted class/namespace surface")
        representation = requirement.get("representation")
        if present and name in static_facades and representation in ('value', 'handle'):
            reason = 'static-only facade has no owning value or Handle representation'
        if present and representation == "handle" and (record is None or not record.transient):
            reason = "required owning Handle representation is absent"
        if present and representation == "value" and (record is None or record.transient):
            reason = "required independent value representation is absent"
        if representation not in (None, "handle", "value"):
            raise ValueError("Unknown required representation: " + str(representation))
        add(identity, task, "type", name, reason, source=requirement.get("source"))
        for member in requirement.get("members", []):
            method_name = member["name"]
            matches = bindings_for(name, method_name) if reason is None else []
            for arity in member["arities"]:
                if type(arity) is not int or arity < 0:
                    raise ValueError("Required member arity must be a nonnegative integer.")
                selected = [binding.method.signature for binding in matches
                            if any(len(parameters) == arity for parameters in alternatives(binding))
                            and ("static" not in member or binding.method.static == member["static"])]
                if (not selected and method_name == ".ctor" and arity == 0 and reason is None
                        and name not in static_facades
                        and record is not None and record.default_constructible and not record.abstract
                        and (record.transient or record.public_destructor)):
                    selected = ["<Clang-observed default construction category>"]
                add(f"{identity}/{method_name}/{arity}", task, "member", name + "::" + method_name,
                    None if selected else "required member/arity is absent after policy and overload selection",
                    arity=arity, admitted_native_signatures=sorted(set(selected)))
    available_enums = {enum["name"]: enum for enum in enums if enum["name"] in policy.enums}
    for requirement in requirements.get("enums", []):
        enum = available_enums.get(requirement["name"])
        missing = sorted(set(requirement.get("values", [])) - {member["name"] for member in enum["members"]}) if enum else requirement.get("values", [])
        add(requirement["id"], requirement["task"], "enum", requirement["name"],
            "required enum or constants absent" if enum is None or missing else None, missing_values=missing)
    for requirement in requirements.get("containers", []):
        instance = policy.container(requirement["native"])
        add(requirement["id"], requirement["task"], "container", requirement["native"],
            None if instance and instance.name == requirement["managed"] else "required approved container instance/name is absent",
            expected_managed_name=requirement["managed"])
    if not outcomes:
        raise ValueError("Required surface cannot be empty.")
    return {"schema_version": 1, "status": "missing_required_inputs" if any(row["status"] == "missing" for row in outcomes) else "required_inputs_admitted",
            "checks": outcomes, "limitation": "Member names/arities are minimum input obligations, not a proof of overload usability, compilation or behavior.",
            "generation": "not_checked", "native_compile": "not_checked", "managed_compile": "not_checked", "runtime": "not_checked"}


# D179 accounting. A declaration that C++ itself cannot call is listed apart and is
# not counted as unfinished work; a member of an uninstantiated class template is
# covered through its concrete instances. Everything else stays pending.
NONCALLABLE_REASONS = (
    'deleted method; not callable in C++',
    'declaration has no visible definition, virtual dispatch, or installed native export',
    'static field has no visible inline definition or installed native data export',
    'abstract type has no direct constructor',
    'copy constructor body failed its native instantiation probe',
    'member body does not compile for this class template instance; not callable in C++',
    'default-argument omission form is an ambiguous native call; not callable in C++',
    'hidden friend operator is only callable through argument-dependent lookup',
)
TEMPLATE_PATTERN_REASONS = ('unapproved class template', 'owning type excluded: unapproved class template',
                            'unapproved function template')


def exclusion_class(omissions: list[dict]) -> str:
    reasons = [item['reason'] for item in omissions]
    if reasons and all(reason in NONCALLABLE_REASONS or reason.startswith(('OCCT 8.0.1 inline ', 'OCCT 8.0.1 legacy ', 'OCCT 8.0.1 defect: ', 'OCCT 8.0.1 destructor alias: ',
                                                                           'OCCT 8.0.1 scope-bound type: ',
                                                                           # No C++ program can link a construction whose vtable needs them.
                                                                           'local construction requires unavailable vtable definitions'))
                       for reason in reasons):
        return 'cpp_noncallable'
    if reasons and all(reason in TEMPLATE_PATTERN_REASONS for reason in reasons):
        return 'template_pattern'
    return 'pending'


def coverage_report(records, enums, accepted, candidates: list[dict], support: list[dict], excluded: list[dict], modules: list[str]) -> dict:
    def identity(row):
        return row["owner"], row["receiver"], row["signature"]
    selected = {identity(row) for row in support}
    omissions_by_member = {}
    for item in excluded:
        key = (item.get("owner"), item.get("receiver"), item["identity"])
        omissions_by_member.setdefault(key, []).append(item)
    inventory = {}
    for row in candidates:
        key = identity(row)
        if key in inventory:
            raise ValueError("Duplicate candidate receiver/signature in coverage: " + str(key))
        omissions = omissions_by_member.get((row["owner"], row["receiver"], row["signature"]), [])
        emitted = key in selected
        if not emitted and not omissions:
            raise ValueError("Candidate has no admitted binding or exclusion: " + row["signature"])
        inventory[key] = {**row, "disposition": "emitted_input" if emitted else "excluded", "omissions": omissions}
        if not emitted:
            inventory[key]["exclusion_class"] = exclusion_class(omissions)
    if selected - inventory.keys():
        raise ValueError("Emitted member is absent from coverage denominator.")
    per_module = []
    for module in sorted(modules):
        rows = [row for row in inventory.values() if row["owner"] == module]
        emitted = sum(row["disposition"] == "emitted_input" for row in rows)
        owned = [record for record in records if record.module == module]
        per_module.append({"module": module, "candidate_classes": len(owned),
                           "emitted_classes": sum(record.qualified_name in accepted for record in owned),
                           "candidate_public_members": len(rows), "emitted_members": emitted,
                           "excluded_members": len(rows) - emitted,
                           "excluded_by_class": dict(sorted(Counter(row["exclusion_class"] for row in rows
                                                                    if row["disposition"] == "excluded").items())),
                           "omission_reasons": dict(sorted(Counter(item["reason"] for row in rows for item in row["omissions"]).items())),
                           "swig_generated_members": None, "native_compiled_members": None,
                           "managed_compiled_members": None, "runtime_tested_members": None})
    return {"schema_version": 2, "status": "binding_inputs_accounted_not_usable_api_coverage",
            "denominator": "Indexed public non-destructor receiver/signature slots, including separately identified field read/write access slots. Public native fields are also counted separately, never equated to two native declarations. Value classes use declared/public-using members; Handle proxies include visible inherited forwarders. Free functions use their namespace receiver. Implicit default/copy construction and helper/container methods are excluded from this native-member denominator.",
            "candidate_classes": len(records), "candidate_enums": len(enums), "candidate_public_members": len(inventory),
            "emitted_classes": len(accepted), "emitted_members": len(selected),
            "excluded_members": len(inventory) - len(selected),
            "excluded_by_class": dict(sorted(Counter(row["exclusion_class"] for row in inventory.values()
                                                     if row["disposition"] == "excluded").items())),
            "accounting": "D179: cpp_noncallable and template_pattern (members of uninstantiated class templates, covered through concrete instances) are listed apart; only pending counts as unfinished",
            "modules": per_module,
            "members": [inventory[key] for key in sorted(inventory)],
            "swig_generated_classes": None, "swig_generated_members": None, "native_compiled_members": None,
            "managed_compiled_members": None, "runtime_tested_members": None, "full_occt_denominator": None}


def opaque_generated_types(root: Path) -> list[dict]:
    """Refuse SWIG opaque placeholders before replacing the active output tree."""
    findings = []
    for path in sorted(root.rglob("*.cs")):
        for line_number, line in enumerate(path.read_text(encoding="utf-8-sig").splitlines(), 1):
            names = sorted(set(re.findall(r"\bSWIGTYPE_[A-Za-z0-9_]+\b", line)))
            if names:
                findings.append({"path": path.relative_to(root).as_posix(), "line": line_number, "types": names})
    return findings
