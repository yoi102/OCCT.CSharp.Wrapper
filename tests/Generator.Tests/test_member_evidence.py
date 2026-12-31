"""Member evidence fixtures. Authored only; execution is deferred by the user."""
from copy import deepcopy
from pathlib import Path
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "generator"))
from occtwrap.emit import _handle, _namespace, _value
from occtwrap.member_evidence import ATTRIBUTE, counts_by_member, generated, managed, member, tag, xml_bindings, cpp_bindings, runtime
from occtwrap.model import Method, Parameter, Record, sha256
from occtwrap.policy import BindingMethod, Policy
from occtwrap.nested_records import alias as nested_alias


def fixture_plan():
    row = member("Foundation", "Point", "Point", "Point::X(int=0)", "native")
    tag(row, "Point::X", [], "double", True)
    tag(row, "Point::X", [Parameter("index", "int")], "double", True)
    return {"modules": [{"name": "Foundation", "bridge": "OCCT.Wrapper.Foundation.Native"}], "members": [row]}


def write_output(root, plan):
    xml_root = ET.Element("top")
    cpp, proxy, pinvoke = [], [], []
    for index, variant in enumerate(plan["members"][0]["variants"]):
        symbol = f"CSharp_Point_X__SWIG_{index}"
        node = ET.SubElement(xml_root, "cdecl")
        attributes = ET.SubElement(node, "attributelist")
        ET.SubElement(attributes, "attribute", name="feature_occt_binding", value=variant["binding_id"])
        ET.SubElement(attributes, "attribute", name="wrap_name", value=symbol)
        cpp.append(f'SWIGEXPORT double SWIGSTDCALL {symbol}(void *self) {{\n  OCCTBinding::RecordMemberCall("{variant["binding_id"]}");\n  return 1;\n}}')
        proxy.append(f'[{ATTRIBUTE}("{variant["binding_id"]}")]\npublic double X() {{ return 1; }}')
        pinvoke.append(f'[global::System.Runtime.InteropServices.DllImport("OCCT.Wrapper.Foundation.Native", EntryPoint="{symbol}")]\npublic static extern double Point_X__SWIG_{index}(System.IntPtr self);')
    sources = {"cpp/Foundation/Foundation_wrap.cxx": "\n".join(cpp),
               "csharp/Foundation/Point.cs": "\n".join(proxy),
               "csharp/Foundation/OCCTFoundationPINVOKE.cs": "\n".join(pinvoke)}
    for name, text in sources.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    ET.ElementTree(xml_root).write(root / "swig-Foundation.xml", encoding="utf-8")


class MemberEvidence(unittest.TestCase):
    def test_constructor_completion_does_not_change_native_member_identity(self):
        first = member("Foundation", "Value", "Value", "Value::Value(int)", "native")
        second = deepcopy(first)
        ordinary = tag(first, "Value::Value", [Parameter("x", "int")], "")
        owning = tag(second, "Value::Value", [Parameter("x", "int")], "", constructor_result=True)
        self.assertEqual(first, second)
        self.assertIn('OCCT_AUTO_EXCEPTION(', ordinary[1])
        self.assertIn('OCCT_AUTO_CONSTRUCTOR_EXCEPTION(', owning[1])

    def test_value_constructors_cleanup_raw_results_but_handle_factories_return_values(self):
        constructor = Method("Value", "CXXConstructorDecl", "", [Parameter("x", "int")], "Outer::Value::Value(int)")
        record = Record("Value", "Outer::Value", "Value.hxx", "Foundation", nested=True, nested_public=True)
        binding = BindingMethod(constructor, "", constructor.parameters)
        support = []
        output = "\n".join(_value(record, [binding], {}, support, "OCCTBinding::DefaultOwnerPolicy"))
        self.assertIn('OCCT_AUTO_CONSTRUCTOR_EXCEPTION(OCCTBinding::RecordMemberCall(', output)
        self.assertIn('::~' + nested_alias(record.qualified_name) + '()', output)
        record.transient = True
        policy = Policy({"exclude_types": [], "type_policy": {"transient_root": "Outer::Value"}}, [record], [])
        support = []
        output = "\n".join(_handle(record, [binding], policy, support, "OCCTBinding::DefaultOwnerPolicy"))
        selector = support[0]['variants'][0]['selector']
        self.assertIn('%exception ' + selector + ' { OCCT_AUTO_EXCEPTION(', output)

    def test_export_action_identity_requires_a_body_and_rejects_duplicate_exports(self):
        key = 'b_' + 'f' * 64
        helper = f'void Helper() {{ OCCTBinding::RecordMemberCall("{key}"); }}\n'
        declaration = 'SWIGEXPORT int SWIGSTDCALL Declared();\n'
        self.assertEqual({}, cpp_bindings(helper + declaration))
        body = f'SWIGEXPORT int SWIGSTDCALL Exported() {{\n OCCTBinding::RecordMemberCall("{key}");\n return 1;\n}}\n'
        self.assertEqual({key: 'Exported'}, cpp_bindings(helper + declaration + body))
        with self.assertRaisesRegex(ValueError, 'multiple generated exports'):
            cpp_bindings(body + body.replace('Exported', 'Other'))

    def test_source_attribution_without_xml_still_requires_native_action_ids(self):
        with tempfile.TemporaryDirectory() as directory:
            root, plan = Path(directory), fixture_plan()
            write_output(root, plan)
            (root / 'swig-Foundation.xml').unlink()
            self.assertEqual('generated_members_attributed', generated(plan, root, root)['status'])
            path = root / 'cpp/Foundation/Foundation_wrap.cxx'
            path.write_text(path.read_text().replace('OCCTBinding::RecordMemberCall', 'UnattributedCall'))
            self.assertEqual('incomplete', generated(plan, root, root)['status'])

    def test_runtime_requires_exact_loaded_build_and_all_admitted_variants(self):
        plan = fixture_plan()
        plan["abi_fingerprint"] = "abi-test"
        ids = [row["binding_id"] for row in plan["members"][0]["variants"]]
        native_report = {"status": "native_members_attributed", "members": [{"binding_id": key} for key in ids],
                         "files": {"Foundation": {"path": "Foundation.Native.dll", "sha256": "native-hash"}}}
        managed_report = {"status": "managed_members_attributed", "members": [{"binding_id": key} for key in ids],
                          "files": {"Foundation": {"path": "Foundation.dll", "sha256": "managed-hash"}}}
        consumer = {"abi": "abi-test", "member_trace_scope": "current_thread_completed_native_actions_in_passing_scenarios",
                    "binding_artifacts": {"Foundation.Native.dll": "native-hash", "Foundation.dll": "managed-hash"},
                    "results": [{"name": "coordinate", "status": "passed", "binding_ids": ids[:1]},
                                {"name": "indexed-coordinate", "status": "failed", "binding_ids": ids[1:]}]}
        loaded = {"status": "passed", "modules": [{"file": "Foundation.Native.dll", "sha256": "native-hash"}]}
        self.assertEqual({"complete_members": 0, "complete_variants": 1}, runtime(plan, native_report, managed_report, consumer, loaded)["counts"]["Foundation"])
        consumer["results"][1]["status"] = "passed"
        self.assertEqual({"complete_members": 1, "complete_variants": 2}, runtime(plan, native_report, managed_report, consumer, loaded)["counts"]["Foundation"])
        loaded["modules"][0]["sha256"] = "other-build"
        with self.assertRaisesRegex(ValueError, "loaded bridge"):
            runtime(plan, native_report, managed_report, consumer, loaded)
        loaded["modules"][0]["sha256"] = "native-hash"
        consumer["results"][0]["binding_ids"] = ["invented-id"]
        with self.assertRaisesRegex(ValueError, "Unknown runtime"):
            runtime(plan, native_report, managed_report, consumer, loaded)

    def test_ids_distinguish_receiver_and_parameter_variants_not_parameter_names(self):
        first = member("Geometry", "Curve", "Handle_Curve", "Base::Value(double)", "handle")
        second = member("Geometry", "Surface", "Handle_Surface", "Base::Value(double)", "handle")
        self.assertNotEqual(first["member_id"], second["member_id"])
        renamed = deepcopy(first)
        tag(first, "Handle::Value", [Parameter("u", "double")], "Point")
        tag(renamed, "Handle::Value", [Parameter("parameter", "double")], "Point")
        self.assertEqual(first["variants"], renamed["variants"])
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            tag(first, "Handle::Value", [Parameter("again", "double")], "Point")

    def test_xml_ignores_imported_and_overload_ignored_nodes_even_with_wrap_name(self):
        with tempfile.TemporaryDirectory() as directory:
            root, plan = Path(directory), fixture_plan()
            write_output(root, plan)
            path = root / "swig-Foundation.xml"
            tree = ET.parse(path)
            first = tree.getroot()[0]
            ET.SubElement(first.find("attributelist"), "attribute", name="overload_ignore", value="1")
            imported = ET.SubElement(tree.getroot(), "import")
            imported.append(deepcopy(tree.getroot()[1]))
            # SWIG embeds symbol-table copies below attributelist. They are
            # metadata, not additional emitted members, even with binding IDs.
            metadata = ET.SubElement(tree.getroot(), "attributelist")
            copied = deepcopy(tree.getroot()[1])
            copied.find("attributelist/attribute[@name='wrap_name']").set("value", "ConflictingMetadataCopy")
            metadata.append(copied)
            tree.write(path)
            observed = xml_bindings(path)
            self.assertEqual({plan["members"][0]["variants"][1]["binding_id"]}, set(observed))
            report = generated(plan, root, root)
            self.assertEqual("incomplete", report["status"])
            self.assertEqual(0, report["counts"]["Foundation"]["complete_members"])

    def test_every_variant_needs_proxy_import_and_cpp_not_just_xml(self):
        with tempfile.TemporaryDirectory() as directory:
            root, plan = Path(directory), fixture_plan()
            write_output(root, plan)
            report = generated(plan, root, root)
            self.assertEqual("generated_members_attributed", report["status"])
            self.assertEqual({"complete_members": 1, "complete_variants": 2}, report["counts"]["Foundation"])
            for name in ("cpp/Foundation/Foundation_wrap.cxx", "csharp/Foundation/Point.cs", "csharp/Foundation/OCCTFoundationPINVOKE.cs"):
                path = root / name
                saved = path.read_text()
                path.write_text("")
                self.assertEqual("incomplete", generated(plan, root, root)["status"])
                path.write_text(saved)

    def test_unknown_attributes_and_wrong_bridge_fail(self):
        with tempfile.TemporaryDirectory() as directory:
            root, plan = Path(directory), fixture_plan()
            write_output(root, plan)
            proxy = root / "csharp/Foundation/Point.cs"
            proxy.write_text(proxy.read_text() + f'\n[{ATTRIBUTE}("b_{"f" * 64}")]')
            self.assertEqual("incomplete", generated(plan, root, root)["status"])
            write_output(root, plan)
            pinvoke = root / "csharp/Foundation/OCCTFoundationPINVOKE.cs"
            pinvoke.write_text(pinvoke.read_text().replace("Foundation.Native", "Wrong.Native"))
            self.assertEqual("incomplete", generated(plan, root, root)["status"])

    def test_compiled_member_requires_matching_public_il_import_and_actual_hash(self):
        with tempfile.TemporaryDirectory() as directory:
            root, plan = Path(directory), fixture_plan()
            write_output(root, plan)
            source = generated(plan, root, root)
            path = root / "fixture.dll"
            path.write_bytes(b"synthetic hash fixture, not a PE assembly")
            name = "OCCT.Wrapper.Foundation"
            methods = [{"binding_id": row["binding_id"], "public": True, "method": "Point::X|fixture",
                        "imports": [{"library": name + ".Native", "entry_point": row["entry_point"]}]} for row in source["members"]]
            contract = {"status": "metadata_read_only", "assemblies": {name: {"sha256": sha256(path), "binding_evidence": methods}}}
            self.assertEqual("managed_members_attributed", managed(plan, source, contract, {name: path})["status"])
            methods[0]["public"] = False
            self.assertEqual("incomplete", managed(plan, source, contract, {name: path})["status"])
            methods[0]["public"] = True
            methods[0]["imports"][0]["entry_point"] = "different_overload"
            self.assertEqual("incomplete", managed(plan, source, contract, {name: path})["status"])
            path.write_bytes(b"changed assembly")
            with self.assertRaisesRegex(ValueError, "hash"):
                managed(plan, source, contract, {name: path})

    def test_netstandard_dllimport_constant_and_dll_suffix_enforcement(self):
        from occtwrap.__main__ import apply_netstandard_dllimport
        with tempfile.TemporaryDirectory() as directory:
            root, plan = Path(directory), fixture_plan()
            write_output(root, plan)
            pinvoke = root / "csharp/Foundation/OCCTFoundationPINVOKE.cs"
            pinvoke.write_text("class OCCTFoundationPINVOKE {\n" + pinvoke.read_text(encoding="utf-8") + "\n}\n", encoding="utf-8")
            apply_netstandard_dllimport(root / "csharp/Foundation", "OCCT", "Foundation", "OCCT.Wrapper.Foundation.Native")
            text = pinvoke.read_text(encoding="utf-8")
            self.assertIn('internal const string NativeLibraryName = "OCCT.Wrapper.Foundation.Native.dll";', text)
            self.assertIn('internal const string NativeLibraryName = "OCCT.Wrapper.Foundation.Native";', text)
            self.assertIn("DllImport(NativeLibraryName,", text)
            source = generated(plan, root, root)
            self.assertEqual("generated_members_attributed", source["status"])
            path = root / "fixture.dll"
            path.write_bytes(b"synthetic ns20 fixture")
            name = "OCCT.Wrapper.Foundation"
            methods = [{"binding_id": row["binding_id"], "public": True, "method": "Point::X|fixture",
                        "imports": [{"library": name + ".Native.dll", "entry_point": row["entry_point"]}]} for row in source["members"]]
            contract = {"status": "metadata_read_only", "assemblies": {name: {
                "sha256": sha256(path), "target_framework": ".NETStandard,Version=v2.0", "binding_evidence": methods}}}
            self.assertEqual("managed_members_attributed", managed(plan, source, contract, {name: path})["status"])
            # Missing .dll on netstandard2.0 must fail; stray .dll on net6.0 must also fail.
            contract["assemblies"][name]["target_framework"] = ".NETCoreApp,Version=v6.0"
            self.assertEqual("incomplete", managed(plan, source, contract, {name: path})["status"])

    def test_category_emitters_tag_actual_adapters_and_handle_factories(self):
        method = Method("Value", "CXXMethodDecl", "const Point&", [], "Curve::Value() const", const=True)
        record = Record("Curve", "Curve", "Curve.hxx", "Geometry")
        binding = BindingMethod(method, "Point", [], copy_return=True)
        support = []
        output = "\n".join(_value(record, [binding], {}, support, "OCCTBinding::DefaultOwnerPolicy"))
        self.assertIn("Curve::OCCT_Auto_", support[0]["variants"][0]["selector"])
        self.assertLess(output.index('%feature("occt:binding")'), output.index("class Curve"))
        constructor = Method("Curve", "CXXConstructorDecl", "", [Parameter("radius", "double")], "Curve::Curve(double)")
        record.transient = True
        policy = Policy({"exclude_types": [], "type_policy": {"transient_root": "Curve"}}, [record], [])
        support = []
        output = "\n".join(_handle(record, [BindingMethod(constructor, "", constructor.parameters)], policy, support, "OCCTBinding::DefaultOwnerPolicy"))
        self.assertEqual("opencascade::handle<Curve>::Create(double)", support[0]["variants"][0]["selector"])
        self.assertIn("static opencascade::handle<Curve> Create", output)
        support = []
        _namespace({"name": "Math", "module": "Foundation"}, [binding], support)
        self.assertEqual("OCCT_AutoNamespace_Math::Value()", support[0]["variants"][0]["selector"])


if __name__ == "__main__":
    unittest.main()
