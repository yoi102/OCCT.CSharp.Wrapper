"""Header additions may reuse lossless AST; identity drift must never do so."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "generator"))
from occtwrap.ast_replay import verified_header_extension


class AstExtension(unittest.TestCase):
    def setUp(self):
        self.header = dict(include="Point.hxx", path="old/Point.hxx", module="Foundation",
                           toolkit="TKMath", package="gp", sha256="A" * 64)

    def test_new_header_is_reported_and_old_physical_root_can_change(self):
        added = {**self.header, "include": "Curve.hxx", "module": "Geometry"}
        self.assertEqual(["Curve.hxx"], verified_header_extension(
            [self.header], [{**self.header, "path": "new/Point.hxx"}, added]))

    def test_removal_or_any_semantic_identity_change_fails(self):
        for changed in ([], [{**self.header, "sha256": "B" * 64}],
                        [{**self.header, "module": "Other"}], [{**self.header, "toolkit": "Other"}],
                        [{**self.header, "package": "Other"}]):
            with self.subTest(current=changed), self.assertRaisesRegex(ValueError, "differ"):
                verified_header_extension([self.header], changed)

    def test_duplicate_identity_is_rejected_on_both_sides(self):
        for old, new in (([self.header] * 2, [self.header]), ([self.header], [self.header] * 2)):
            with self.assertRaisesRegex(ValueError, "duplicate"):
                verified_header_extension(old, new)


if __name__ == "__main__":
    unittest.main()
