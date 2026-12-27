"""Product preview version policy fixtures; not executed during source development."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "generator"))
from occtwrap.versioning import validate_version


class ProductVersion(unittest.TestCase):
    def test_release_matches_occt_and_preview_counter_is_independent(self):
        lock = {"downloads": [{"id": "occt", "version": "8.0.1"}]}
        for version in ("8.0.1-preview.1", "8.0.1-preview.26"):
            self.assertEqual(version, validate_version({"wrapper_version": version}, lock))

    def test_old_scheme_mismatch_nonpreview_and_noncanonical_counter_are_rejected(self):
        lock = {"downloads": [{"id": "occt", "version": "8.0.1"}]}
        for version in ("0.2.0-preview.1", "8.0.0-preview.1", "8.0.1", "8.0.1-preview.0",
                        "8.0.1-preview.01", "8.0.1-preview.1+local", "8.0.1-preview.x", None):
            with self.subTest(version=version), self.assertRaises(ValueError):
                validate_version({"wrapper_version": version}, lock)

    def test_upstream_upgrade_requires_a_matching_product_version(self):
        lock = {"downloads": [{"id": "occt", "version": "8.1.0"}]}
        with self.assertRaises(ValueError):
            validate_version({"wrapper_version": "8.0.1-preview.26"}, lock)
        self.assertEqual("8.1.0-preview.1", validate_version({"wrapper_version": "8.1.0-preview.1"}, lock))

    def test_duplicate_or_nonrelease_source_is_not_a_version_authority(self):
        for downloads in ([], [{"id": "occt", "version": "8.0.1"}] * 2,
                          [{"id": "occt", "version": "8.1.0-beta"}]):
            with self.assertRaises(ValueError):
                validate_version({"wrapper_version": "8.0.1-preview.1"}, {"downloads": downloads})


if __name__ == "__main__":
    unittest.main()
