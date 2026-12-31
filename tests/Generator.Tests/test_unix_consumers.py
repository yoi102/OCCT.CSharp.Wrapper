"""Authored Unix orchestration scenarios. Not executed during source development."""
from pathlib import Path
import os
import signal
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "generator"))
from occtwrap.model import read_json, sha256, write_json
from occtwrap.unix_consumers import attribution_command, command, isolated_environment, prepare_negative, wrong_architecture
from test_delivery import elf_image


class UnixConsumers(unittest.TestCase):
    def test_loader_and_startup_hook_overrides_are_removed(self):
        inherited = {"LD_LIBRARY_PATH": "/dev/occt", "LD_PRELOAD": "/dev/extra.so", "DYLD_LIBRARY_PATH": "/dev/mac",
                     "DOTNET_STARTUP_HOOKS": "/dev/hook.dll", "NUGET_PACKAGES": "/old/cache", "CSF_STEPDefaults": "/dev/resources",
                     "MSBuildSDKsPath": "/dev/sdks", "DISPLAY": ":9", "HOME": "/user", "LANG": "ja_JP.UTF-8"}
        environment = isolated_environment(Path("/matrix"), Path("/sdk/dotnet"), inherited)
        for key in ("LD_LIBRARY_PATH", "LD_PRELOAD", "DYLD_LIBRARY_PATH", "DOTNET_STARTUP_HOOKS", "CSF_STEPDefaults", "MSBuildSDKsPath", "DISPLAY"):
            self.assertNotIn(key, environment)
        self.assertEqual(str(Path("/matrix/packages")), environment["NUGET_PACKAGES"])
        self.assertEqual("/user", environment["HOME"])

    def test_a_display_is_passed_only_on_request(self):
        environment = isolated_environment(Path("/matrix"), Path("/sdk/dotnet"), {"DISPLAY": ":9"}, ":0")
        self.assertEqual(":0", environment["DISPLAY"])

    def test_foreign_binary_must_be_same_os_and_other_architecture(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "foreign.so"
            path.write_bytes(elf_image(machine=183))
            self.assertEqual("arm64", wrong_architecture(path, "linux-x64")["architecture"])
            with self.assertRaisesRegex(ValueError, "same OS"):
                wrong_architecture(path, "osx-x64")
            with self.assertRaisesRegex(ValueError, "other 64-bit"):
                wrong_architecture(path, "linux-arm64")

    def test_wrong_architecture_replacement_updates_hash_only_in_negative_copy(self):
        with tempfile.TemporaryDirectory() as root:
            root = Path(root)
            foreign = root / "foreign.so"
            foreign.write_bytes(elf_image(machine=183))
            deployment = root / "negative"
            (deployment / "occt/native").mkdir(parents=True)
            bridge = deployment / "occt/native/libOCCT.Wrapper.Foundation.Native.so"
            bridge.write_bytes(elf_image(machine=62))
            original_hash = sha256(bridge)
            manifest = deployment / "occt/manifests/Foundation.json"
            write_json(manifest, {"schema_version": 1, "rid": "linux-x64", "files": [{"kind": "bridge", "runtime_path": "occt/native/" + bridge.name, "sha256": original_hash}]})
            self.assertEqual(("BadImageFormatException", "actual architecture"),
                             prepare_negative(deployment, "wrong-architecture-binary", "linux-x64", foreign))
            self.assertEqual(sha256(foreign), read_json(manifest)["files"][0]["sha256"])
            self.assertEqual(original_hash, sha256(bridge.with_name(bridge.name + ".original")))

    def test_negative_case_changes_only_selected_variant_and_preserves_envelope(self):
        with tempfile.TemporaryDirectory() as root:
            root = Path(root)
            path = root / "occt/manifests/Foundation.json"
            variants = {rid: {"schema_version": 1, "rid": rid, "version": "original"} for rid in ("linux-x64", "osx-arm64")}
            write_json(path, {"schema_version": 2, "variants": variants})
            prepare_negative(root, "mixed-version", "linux-x64")
            document = read_json(path)
            self.assertEqual(2, document["schema_version"])
            self.assertEqual("0.0.0-mixed", document["variants"]["linux-x64"]["version"])
            self.assertEqual(variants["osx-arm64"], document["variants"]["osx-arm64"])

    @unittest.skipIf(os.name == "nt", "POSIX process-group runner requires a Unix host")
    def test_failure_and_timeout_preserve_command_and_output_records(self):
        with tempfile.TemporaryDirectory() as root:
            root = Path(root)
            result = command([sys.executable, "-c", "import sys; print('intentional failure'); sys.exit(7)"], root, dict(os.environ), root, "failed", 30)
            self.assertEqual(7, result["exit_code"])
            self.assertEqual("failed", read_json(root / "failed.command.json")["status"])
            self.assertIn("intentional failure", (root / "failed.stdout.log").read_text())
            result = command([sys.executable, "-c", "import time; time.sleep(30)"], root, dict(os.environ), root, "timed", 0.1)
            self.assertTrue(result["timed_out"])
            self.assertEqual(-signal.SIGKILL, result["exit_code"])
            self.assertEqual("failed", read_json(root / "timed.command.json")["status"])

    @unittest.skipIf(os.name == "nt", "POSIX runner requires a Unix host")
    def test_failed_process_start_is_not_left_as_running(self):
        with tempfile.TemporaryDirectory() as root:
            root = Path(root)
            with self.assertRaises(OSError):
                command([str(root / "missing-executable")], root, dict(os.environ), root, "absent", 30)
            self.assertEqual("failed_to_start", read_json(root / "absent.command.json")["status"])

    def test_attribution_matches_the_windows_matrix_inputs(self):
        workspace, build, matrix = Path("/w"), Path("/w/reports/runs/lp1"), Path("/w/reports/runs/lc1/consumer-matrix")
        argv = attribution_command(workspace, build, matrix, "self-contained")
        self.assertEqual(sys.executable, argv[0])
        self.assertEqual(str(workspace / "tools/Attribute-RuntimeMembers.py"), argv[2])
        options = dict(zip(argv[3::2], argv[4::2]))
        self.assertEqual({"--build-run": str(build), "--consumer-report": str(matrix / "self-contained.results.json"),
                          "--loaded-report": str(matrix / "self-contained.work" / "loaded-native-modules.json"),
                          "--output": str(matrix / "self-contained.member-evidence")}, options)


if __name__ == "__main__":
    unittest.main()
