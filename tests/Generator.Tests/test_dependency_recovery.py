"""Archive confinement and identity checks for dependency recovery."""
from pathlib import Path
import importlib.util
import io
import sys
import tarfile
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "generator"))
from occtwrap.model import sha256, write_json
from occtwrap.provenance import inventory

SPEC = importlib.util.spec_from_file_location("dependency_recovery", ROOT / "tools/Rebuild-LocalDependencies.py")
RECOVERY = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(RECOVERY)


class DependencySourceRecovery(unittest.TestCase):
    def prepare(self, root, entries):
        archive = root / "source.tar.gz"
        with tarfile.open(archive, "w:gz") as stream:
            for name, content in entries:
                member = tarfile.TarInfo(name)
                if content is None:
                    member.type = tarfile.SYMTYPE
                    member.linkname = "../../outside"
                    stream.addfile(member)
                else:
                    member.size = len(content)
                    stream.addfile(member, io.BytesIO(content))
        return {"id": "fixture", "source": {"archive": str(archive), "sha256": sha256(archive)}}

    def test_only_matching_archive_can_create_sources(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            dependency = self.prepare(root, [("upstream/header.h", b"fixed")])
            dependency["source"]["sha256"] = "0" * 64
            with self.assertRaisesRegex(ValueError, "archive changed"):
                RECOVERY.extract_source(dependency, root / "run")
            self.assertFalse((root / "run/src").exists())

    def test_traversal_cannot_write_outside_source_root(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            dependency = self.prepare(root, [("upstream/../../outside", b"escape")])
            with self.assertRaisesRegex(ValueError, "Unsupported source member"):
                RECOVERY.extract_source(dependency, root / "run")
            self.assertFalse((root / "run/outside").exists())

    def test_archive_links_cannot_redirect_source_writes(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            dependency = self.prepare(root, [("upstream/link", None)])
            with self.assertRaisesRegex(ValueError, "Unsupported source member"):
                RECOVERY.extract_source(dependency, root / "run")

    def test_distinct_roots_cannot_be_merged_into_one_source(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            dependency = self.prepare(root, [("one/header.h", b"one"), ("two/other.h", b"two")])
            with self.assertRaisesRegex(ValueError, "multiple roots"):
                RECOVERY.extract_source(dependency, root / "run")

    def test_case_collisions_cannot_overwrite_windows_sources(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            dependency = self.prepare(root, [("upstream/Header.h", b"one"), ("upstream/header.h", b"two")])
            with self.assertRaisesRegex(ValueError, "Duplicate source member"):
                RECOVERY.extract_source(dependency, root / "run")

    def test_regular_source_is_measured_before_build_mutates_it(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            dependency = self.prepare(root, [("upstream/include/header.h", b"fixed input\n")])
            source = RECOVERY.extract_source(dependency, root / "run")
            self.assertEqual((source / "include/header.h").read_bytes(), b"fixed input\n")
            self.assertTrue((root / "run/logs/fixture/pristine-source.json").is_file())

    def test_completed_receipt_cannot_hide_changed_installation(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            dependency = {**self.prepare(root, [("upstream/header.h", b"fixed")]),
                          "kind": "header_only", "install_root": str(root / "install")}
            install = root / "install"
            install.mkdir()
            header = install / "header.h"
            header.write_bytes(b"original")
            measured = {**dependency, "inventory": inventory(install)}
            write_json(root / "previous/logs/fixture/dependency.json", measured)
            header.write_bytes(b"changed")
            with self.assertRaisesRegex(ValueError, "installation changed"):
                RECOVERY.reuse_completed(dependency, root / "previous", root / "next", {"abi": {}})

    def test_failed_native_command_cannot_be_reused_as_completed(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            dependency = {**self.prepare(root, [("upstream/header.h", b"fixed")]),
                          "kind": "shared", "install_root": str(root / "install")}
            install = root / "install"
            install.mkdir()
            (install / "library.dll").write_bytes(b"fixture")
            next_run = root / "next"
            next_run.mkdir()
            (next_run / "toolchain.lock.json").write_bytes(b"tool identity")
            command = root / "failed.command.json"
            write_json(command, {"exit_code": 1, "log": str(root / "not-successful.log")})
            measured = {**dependency, "inventory": inventory(install), "build": {
                "status": "built_installed", "abi": {},
                "tool_lock_sha256": sha256(next_run / "toolchain.lock.json"),
                "commands": [{"path": str(command), "sha256": sha256(command)}]}}
            write_json(root / "previous/logs/fixture/dependency.json", measured)
            with self.assertRaisesRegex(ValueError, "command did not pass"):
                RECOVERY.reuse_completed(dependency, root / "previous", next_run, {"abi": {}})


if __name__ == "__main__":
    unittest.main()
