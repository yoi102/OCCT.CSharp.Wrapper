"""Replayed allocation origins point at the current install (lp07 conflict, D176)."""
from pathlib import Path
import hashlib
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "generator"))
from occtwrap.ast_replay import AstReplay


def replay(root: Path) -> AstReplay:
    value = AstReplay.__new__(AstReplay)
    value.workspace, value.config = root / "current", {"install_root": "install"}
    value.origins = {root / "old": {"install_root": "install"}}
    return value


def origin(path: Path, data: bytes) -> dict:
    point = {"file": str(path), "offset": 0, "line": 1, "col": 1}
    return {"header": str(path), "header_sha256": hashlib.sha256(data).hexdigest().upper(),
            "points": {"name": dict(point), "begin": dict(point), "end": dict(point)}, "has_body": True}


class ReplayRelocation(unittest.TestCase):
    def test_reused_origins_move_to_the_identical_current_header(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            data = b"#define DEFINE_STANDARD_ALLOC\n"
            for side in ("old", "current"):
                header = root / side / "install/include/opencascade/Standard_DefineAlloc.hxx"
                header.parent.mkdir(parents=True)
                header.write_bytes(data)
            old = (root / "old/install/include/opencascade/Standard_DefineAlloc.hxx").resolve()
            current = (root / "current/install/include/opencascade/Standard_DefineAlloc.hxx").resolve()
            literal = {"header": str(old), "header_sha256": origin(old, data)["header_sha256"], "begin": 0, "end": 1}
            records = [{"methods": [{"allocation_origin": origin(old, data)}, {"allocation_origin": None},
                                    {"immutable_cstring_origin": literal}]}]
            self.assertEqual(2, replay(root).relocate_origins(records))
            self.assertEqual(str(current), records[0]["methods"][2]["immutable_cstring_origin"]["header"])
            moved = records[0]["methods"][0]["allocation_origin"]
            self.assertEqual(str(current), moved["header"])
            self.assertEqual({str(current)}, {point["file"] for point in moved["points"].values()})
            # A fresh unit already names the current install and is left alone.
            self.assertEqual(0, replay(root).relocate_origins(records))

    def test_changed_current_header_fails_closed(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for side, data in (("old", b"a\n"), ("current", b"b\n")):
                header = root / side / "install/include/opencascade/Standard_DefineAlloc.hxx"
                header.parent.mkdir(parents=True)
                header.write_bytes(data)
            old = (root / "old/install/include/opencascade/Standard_DefineAlloc.hxx").resolve()
            records = [{"methods": [{"allocation_origin": origin(old, b"a\n")}]}]
            with self.assertRaisesRegex(ValueError, "differs"):
                replay(root).relocate_origins(records)


class UnnamedTypeRelocation(unittest.TestCase):
    """Unnamed-type spellings carry the install path (p66 Graphic3d_TransformPers conflict, D177)."""

    def headers(self, root: Path, old_data: bytes, current_data: bytes):
        result = []
        for side, data in (("old", old_data), ("current", current_data)):
            header = root / side / "install/include/opencascade/Graphic3d_TransformPers.hxx"
            header.parent.mkdir(parents=True)
            header.write_bytes(data)
            result.append(header.resolve())
        return result

    def test_unnamed_union_spelling_moves_to_the_identical_current_header(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            old, current = self.headers(root, b"union {};\n", b"union {};\n")
            elsewhere = "struct (unnamed at " + str(root / "elsewhere.hxx") + ":1:1)"
            records = [{"storage_fields": [{"type": "union (unnamed at " + str(old) + ":565:3)"},
                                           {"type": "int"}, {"type": elsewhere}]}]
            self.assertEqual(1, replay(root).relocate_anonymous_types([records, [], {}]))
            self.assertEqual("union (unnamed at " + str(current) + ":565:3)", records[0]["storage_fields"][0]["type"])
            self.assertEqual(elsewhere, records[0]["storage_fields"][2]["type"])
            self.assertEqual(0, replay(root).relocate_anonymous_types([records]))

    def test_changed_current_header_fails_closed(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            old, _ = self.headers(root, b"a\n", b"b\n")
            records = [{"type": "struct (anonymous struct at " + str(old) + ":2:5)"}]
            with self.assertRaisesRegex(ValueError, "differs"):
                replay(root).relocate_anonymous_types(records)


if __name__ == "__main__":
    unittest.main()
