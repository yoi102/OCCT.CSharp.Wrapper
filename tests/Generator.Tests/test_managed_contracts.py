"""Candidate compatibility scenarios, authored without executing production."""
from copy import deepcopy
from pathlib import Path
import os
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "generator"))
from occtwrap.managed_contracts import compare_inputs, load_candidate
from occtwrap.model import write_json
from occtwrap.provenance import inventory, tool_environment


def candidate():
    return {"state": {"version": "8.0.1-preview.1", "source_fingerprint": "same-source", "abi_fingerprint": "native-abi"},
            "plan": {"type_owners": {"gp_Pnt": "Foundation"}, "handle_owners": {}, "modules": [{"name": "Foundation", "depends_on": []}]},
            "generated": {"files": [{"path": "csharp/Foundation/gp_Pnt.cs", "sha256": "same-code"}, {"path": "managed/Foundation.props", "sha256": "same-props"}]},
            "contract": {"assemblies": {"OCCT.Wrapper.Foundation": {"sha256": "compiled-bytes", "rows": {
                "Field|OCCT.Enum::Value": '{"type":"Int64","constant":1}',
                "Method|OCCT.PInvoke::Call": '{"signature":"Int64(Int64&)","import":"bridge:call:cdecl","marshal":"utf8"}'}}}}}


class ManagedContracts(unittest.TestCase):
    def test_rid_native_abi_and_dll_debug_identity_do_not_replace_contract_comparison(self):
        left = candidate(); right = deepcopy(left)
        right["state"]["abi_fingerprint"] = "other-rid-native-abi"
        right["contract"]["assemblies"]["OCCT.Wrapper.Foundation"]["sha256"] = "other-mvid-debug-bytes"
        self.assertEqual([], compare_inputs(left, right))

    def test_same_metadata_with_changed_csharp_body_cannot_share_managed_assembly(self):
        left = candidate(); right = deepcopy(left)
        right["generated"]["files"][0]["sha256"] = "changed-method-body"
        self.assertEqual("generated_managed_input", compare_inputs(left, right)[0]["kind"])

    def test_enum_constant_and_pinvoke_marshaling_changes_are_reported(self):
        for member in ("Field|OCCT.Enum::Value", "Method|OCCT.PInvoke::Call"):
            left = candidate(); right = deepcopy(left)
            right["contract"]["assemblies"]["OCCT.Wrapper.Foundation"]["rows"][member] = "changed"
            result = compare_inputs(left, right)
            self.assertEqual("managed_metadata", result[0]["kind"])
            self.assertEqual(member, result[0]["member"])

    def test_module_ownership_and_dependency_changes_are_not_hidden(self):
        left = candidate(); right = deepcopy(left)
        right["plan"]["type_owners"]["gp_Pnt"] = "Geometry"
        right["plan"]["modules"][0]["depends_on"] = ["Geometry"]
        self.assertEqual({"type_owners", "module_graph"}, {row["kind"] for row in compare_inputs(left, right)})

    def test_candidate_inventory_is_checked_before_trusting_reports(self):
        with tempfile.TemporaryDirectory() as root:
            root = Path(root)
            (root / "payload").write_bytes(b"original")
            write_json(root / "checksums.json", inventory(root))
            (root / "payload").write_bytes(b"changed")
            with self.assertRaisesRegex(ValueError, "immutable inventory"):
                load_candidate(root)

    def test_build_does_not_inherit_msbuild_properties_or_native_loader_overrides(self):
        descriptor = {"tools": {"dotnet": {"path": str(Path("/locked-sdk/dotnet"))}}, "swig_library": str(Path("/locked-swig/Lib")), "environment": {"INCLUDE": "locked-include"}}
        with patch.dict(os.environ, {"DefineConstants": "ALTER_API", "MSBuildSDKsPath": "/foreign/sdk", "PATH": "/foreign/bin",
                                     "LD_PRELOAD": "/foreign/lib.so", "DOTNET_STARTUP_HOOKS": "/foreign/hook.dll"}):
            environment = tool_environment(descriptor)
        for name in ("DefineConstants", "MSBuildSDKsPath", "LD_PRELOAD", "DOTNET_STARTUP_HOOKS"):
            self.assertNotIn(name, environment)
        self.assertNotIn("/foreign/bin", environment["PATH"])
        self.assertEqual("locked-include", environment["INCLUDE"])


if __name__ == "__main__":
    unittest.main()
