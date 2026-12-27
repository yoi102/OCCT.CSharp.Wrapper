"""Capability floor, trait extraction and accounting fixtures; execution deferred."""
from copy import deepcopy
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "generator"))
from occtwrap.clang_index import read_trait_values
from occtwrap.emit import _value
from occtwrap.model import Method, Parameter, Record
from occtwrap.policy import BindingMethod, Policy
from occtwrap.surface import coverage_report, inspect_required, opaque_generated_types


def config():
    return {"exclude_types": [], "type_policy": {"transient_root": "Transient"}}


def method(owner, name="Value", parameters=None):
    parameters = parameters or []
    return Method(name, "CXXMethodDecl", "int", parameters, owner + "::" + name + "(" + ",".join(item.type for item in parameters) + ")")


def binding(value):
    return BindingMethod(value, value.result, value.parameters)


def floor(name="Derived", method_name="Value", arities=None):
    return {"schema_version": 1, "types": [{"id": "required", "task": "P5-05", "name": name,
                                            "members": [{"name": method_name, "arities": arities if arities is not None else [0]}]}]}


class RequiredSurface(unittest.TestCase):
    def test_base_member_is_visible_but_rejected_derived_declaration_still_hides_it(self):
        member = method("Base")
        base = Record("Base", "Base", "Base.hxx", "Foundation", methods=[member])
        derived = Record("Derived", "Derived", "Derived.hxx", "Geometry", bases=["Base"])
        policy = Policy(config(), [base, derived], [])
        accepted = {"Base": [binding(member)], "Derived": []}
        self.assertEqual("required_inputs_admitted", inspect_required(floor(), policy, accepted, {}, [])["status"])
        derived.methods.append(method("Derived", parameters=[Parameter("unknown", "void *")]))
        report = inspect_required(floor(), policy, accepted, {}, [])
        self.assertEqual("missing_required_inputs", report["status"])
        self.assertEqual("missing", report["checks"][1]["status"])

    def test_one_surviving_overload_does_not_satisfy_all_required_arities(self):
        raw = method("Derived", parameters=[Parameter("value", "int", "<native-default>")])
        record = Record("Derived", "Derived", "Derived.hxx", "Geometry", methods=[raw])
        admitted = binding(raw)
        admitted.parameter_alternatives = [raw.parameters]  # zero-arity lost to overload selection
        report = inspect_required(floor(arities=[0, 1]), Policy(config(), [record], []), {"Derived": [admitted]}, {}, [])
        self.assertEqual(["admitted_input", "missing", "admitted_input"], [row["status"] for row in report["checks"]])

    def test_trait_observed_default_construction_is_a_category_not_a_manual_method(self):
        record = Record("Builder", "Builder", "Builder.hxx", "Topology", default_constructible=True)
        policy = Policy(config(), [record], [])
        report = inspect_required(floor("Builder", ".ctor"), policy, {"Builder": []}, {}, [])
        self.assertEqual("required_inputs_admitted", report["status"])
        lines = "\n".join(_value(record, [], config(), [], "OCCTBinding::OwnerPolicy"))
        self.assertIn("Builder();", lines)
        record.default_constructible = False
        self.assertEqual("missing_required_inputs", inspect_required(floor("Builder", ".ctor"), policy, {"Builder": []}, {}, [])["status"])

    def test_required_handle_cannot_silently_become_a_value_proxy(self):
        record = Record("Derived", "Derived", "Derived.hxx", "Geometry")
        required = floor()
        required["types"][0]["representation"] = "handle"
        report = inspect_required(required, Policy(config(), [record], []), {"Derived": []}, {}, [])
        self.assertIn("Handle", report["checks"][0]["reason"])

    def test_unsupported_width_nested_and_unmeasured_enum_do_not_bypass_required_surface(self):
        plain = {"name": "State", "module": "Foundation", "members": [{"name": "Ready", "value": 0}]}
        for changed in ({"fixed_underlying_type": "unsigned __int128"}, {"nested": True}, {"members": [{"name": "Ready", "value": 2**40}]}):
            enum = {**plain, **changed}
            policy = Policy(config(), [], [enum])
            self.assertNotIn("State", policy.enums)
            self.assertIsNotNone(policy.type_reason("State"))
            required = {"schema_version": 1, "enums": [{"id": "enum", "task": "P5-05", "name": "State", "values": ["Ready"]}]}
            self.assertEqual("missing_required_inputs", inspect_required(required, policy, {}, {}, [enum])["status"])
        self.assertIn("State", Policy(config(), [], [plain]).enums)
        self.assertIn("State", Policy(config(), [], [{**plain, 'fixed_underlying_type':'unsigned long long'}]).enums)

    def test_traits_use_evaluated_values_in_exact_probe_namespace(self):
        def value(name, literal):
            return {"kind": "EnumConstantDecl", "name": name, "inner": [{"kind": "ImplicitCastExpr", "inner": [{"kind": "ConstantExpr", "value": literal}]}]}
        ast = {"kind": "TranslationUnitDecl", "inner": [
            {"kind": "NamespaceDecl", "name": "foreign", "inner": [value("default_0", "0")]},
            {"kind": "NamespaceDecl", "name": "probe", "inner": [value("default_0", "1"), value("copy_0", "false"), value("destroy_0", "true")]},
        ]}
        self.assertEqual({"default_0": True, "copy_0": False, "destroy_0": True}, read_trait_values(ast, "probe"))
        duplicate = deepcopy(ast)
        duplicate["inner"][1]["inner"].append(value("default_0", "1"))
        with self.assertRaisesRegex(ValueError, "duplicate"):
            read_trait_values(duplicate, "probe")


class CoverageAccounting(unittest.TestCase):
    def test_opaque_references_are_rejected_even_without_an_opaque_class_file(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "Point.cs").write_text("class Point { SWIGTYPE_p_unknown Get(); }", encoding="utf-8")
            findings = opaque_generated_types(root)
            self.assertEqual(["SWIGTYPE_p_unknown"], findings[0]["types"])
            self.assertEqual("Point.cs", findings[0]["path"])
            (root / "Point.cs").write_text("class Point { double X(); }", encoding="utf-8")
            self.assertEqual([], opaque_generated_types(root))

    def test_receiver_slots_and_omitted_arities_are_not_double_counted(self):
        candidates = [{"owner": "Foundation", "receiver": "Base", "signature": "Base::Value(int)"},
                      {"owner": "Geometry", "receiver": "Derived", "signature": "Base::Value(int)"},
                      {"owner": "Geometry", "receiver": "Derived", "signature": "Derived::Unsafe(void*)"}]
        excluded = [{"kind": "overload", "identity": "Base::Value(int)", "owner": "Geometry", "receiver": "Derived", "reason": "omitted default arity", "parameter_count": 0},
                    {"kind": "method", "identity": "Derived::Unsafe(void*)", "owner": "Geometry", "receiver": "Derived", "reason": "raw pointer"}]
        report = coverage_report([], [], {}, candidates, candidates[:2], excluded, ["Foundation", "Geometry"])
        self.assertEqual(3, report["candidate_public_members"])
        self.assertEqual(2, report["emitted_members"])
        self.assertEqual(1, report["excluded_members"])
        geometry = next(row for row in report["modules"] if row["module"] == "Geometry")
        self.assertEqual(1, geometry["emitted_members"])
        self.assertEqual(1, geometry["excluded_members"])
        self.assertIsNone(geometry["runtime_tested_members"])
        self.assertIsNone(report["full_occt_denominator"])

    def test_every_candidate_must_have_either_input_or_explicit_exclusion(self):
        row = {"owner": "Foundation", "receiver": "Point", "signature": "Point::X()"}
        with self.assertRaisesRegex(ValueError, "no admitted binding"):
            coverage_report([], [], {}, [row], [], [], ["Foundation"])
        with self.assertRaisesRegex(ValueError, "Duplicate candidate"):
            coverage_report([], [], {}, [row, row], [row], [], ["Foundation"])
        with self.assertRaisesRegex(ValueError, "absent from coverage"):
            coverage_report([], [], {}, [], [row], [], ["Foundation"])


if __name__ == "__main__":
    unittest.main()
