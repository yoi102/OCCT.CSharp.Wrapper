"""Desktop and GLES production configs must expose the same wrapper feature categories."""
from pathlib import Path
import json
import unittest

ROOT = Path(__file__).resolve().parents[2]
CONFIG = ROOT / "generator" / "config"
# Only the backend selection may differ: which modules/toolkits are built,
# how OCCT is configured, and the diagnostic review manifest whose rows bind
# the backend-specific Clang command. Every wrapper generation category is
# shared, so a consumer of one backend's packages compiles unchanged against
# the other.
BACKEND_KEYS = {"modules", "occt_build", "semantic_diagnostic_reviews", "package_id_prefix"}
GLES_ONLY = {"backend_profile"}
# Fields a backend review may change: the command it binds and its provenance.
REVIEW_BACKEND_FIELDS = {"command_template_fingerprint", "observed_in", "reason", "backend",
                         "desktop_template_command_fingerprint"}


def load(name: str) -> dict:
    return json.loads((CONFIG / name).read_text(encoding="utf-8"))


def reviews(config: dict) -> list[dict]:
    return json.loads((ROOT / config["semantic_diagnostic_reviews"]).read_text(encoding="utf-8"))["reviews"]


class ProductionConfigParity(unittest.TestCase):
    def test_gles_profile_has_every_desktop_feature_category(self):
        desktop, gles = load("production.json"), load("production-gles.json")
        self.assertEqual(set(), set(desktop) - set(gles), "GLES profile lacks desktop feature categories")
        self.assertEqual(GLES_ONLY, set(gles) - set(desktop))
        differing = {key for key in desktop if desktop[key] != gles[key]}
        self.assertLessEqual(differing, BACKEND_KEYS, "Shared feature settings differ between backends")

    def test_occt_source_overrides_are_shared(self):
        # The TKXSBase fixes are backend independent; a GLES OCCT without them
        # would ship different native behaviour under the same version.
        self.assertEqual(load("production.json")["occt_source_overrides"], load("production-gles.json")["occt_source_overrides"])

    def test_package_id_prefixes_separate_desktop_and_gles_on_nuget_org(self):
        self.assertEqual("OCCT.Wrapper", load("production.json")["package_id_prefix"])
        self.assertEqual("OCCT.Wrapper.GLES", load("production-gles.json")["package_id_prefix"])

    def test_gles_reviews_mirror_desktop_template_reviews(self):
        # A GLES row may only rebind the backend command; the warnings, the
        # normalized diagnostics and every hashed origin must be the reviewed
        # desktop ones. The desktop manifest keeps its bytes so desktop AST
        # replay receipts stay valid.
        desktop = [row for row in reviews(load("production.json")) if row.get("command_template_fingerprint")]
        gles = reviews(load("production-gles.json"))
        self.assertTrue(gles)
        self.assertEqual({row["subject"] for row in desktop}, {row["subject"] for row in gles})
        by_command = {row["command_template_fingerprint"]: row for row in desktop}
        for row in gles:
            self.assertEqual("gles", row["backend"])
            self.assertNotIn(row["command_template_fingerprint"], by_command, "GLES row must bind its own command")
            original = by_command[row["desktop_template_command_fingerprint"]]
            shared = lambda value: {k: v for k, v in value.items() if k not in REVIEW_BACKEND_FIELDS}
            self.assertEqual(shared(original), shared(row))
            self.assertEqual([], row["sources"], "GLES rows are template rows")


if __name__ == "__main__":
    unittest.main()
