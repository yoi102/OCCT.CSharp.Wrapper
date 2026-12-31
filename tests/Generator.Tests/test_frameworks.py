"""Target framework compatibility and multi-TFM consumer rules (net6.0;netstandard2.0)."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "generator"))
from occtwrap.frameworks import (
    DEFAULT_PACKAGE_FRAMEWORK,
    DEFAULT_PACKAGE_FRAMEWORKS,
    SUPPORTED_NETFX_FRAMEWORKS,
    SUPPORTED_NETSTANDARD_CONSUMER_FRAMEWORKS,
    SUPPORTED_PACKAGE_FRAMEWORKS,
    content_files_include,
    content_prefix,
    contract_filename,
    extra_package_dependencies,
    lib_prefix,
    managed_members_filename,
    nuspec_framework_aliases,
    package_framework,
    package_framework_label,
    package_frameworks,
    target_framework_attribute_name,
    validate_consumer_framework,
)
from occtwrap.model import read_json


REPOSITORY = Path(__file__).resolve().parents[2]


class TargetFrameworks(unittest.TestCase):
    def test_production_configs_target_net6_and_netstandard20_dual_tfm(self):
        self.assertEqual("net6.0", DEFAULT_PACKAGE_FRAMEWORK)
        self.assertEqual(("net6.0", "netstandard2.0"), DEFAULT_PACKAGE_FRAMEWORKS)
        self.assertEqual(
            ("net6.0", "net7.0", "net8.0", "net9.0", "net10.0", "net11.0", "netstandard2.0"),
            SUPPORTED_PACKAGE_FRAMEWORKS,
        )
        for name in ("production.json", "production-gles.json", "production-linux-x64.json"):
            config = read_json(REPOSITORY / "generator/config" / name)
            with self.subTest(config=name):
                self.assertEqual("net6.0", package_framework(config))
                self.assertEqual(("net6.0", "netstandard2.0"), package_frameworks(config))

    def test_package_framework_validation_and_helpers(self):
        for tfm, major in (("net6.0", 6), ("net7.0", 7), ("net8.0", 8), ("net9.0", 9), ("net10.0", 10), ("net11.0", 11)):
            self.assertEqual(tfm, package_framework({"framework": tfm}))
            self.assertEqual((tfm,), package_frameworks({"framework": tfm}))
            self.assertEqual((tfm, f".NETCoreApp{major}.0"), nuspec_framework_aliases(tfm))
            self.assertEqual(f".NETCoreApp,Version=v{major}.0", target_framework_attribute_name(tfm))
            self.assertEqual(f"lib/{tfm}/", lib_prefix(tfm))
            self.assertEqual(f"contentFiles/any/{tfm}/", content_prefix(tfm))
            self.assertEqual(f"any/{tfm}/occt/**/*", content_files_include(tfm))
        self.assertEqual("netstandard2.0", package_framework({"framework": "netstandard2.0"}))
        self.assertEqual(("netstandard2.0", ".NETStandard2.0"), nuspec_framework_aliases("netstandard2.0"))
        self.assertEqual(".NETStandard,Version=v2.0", target_framework_attribute_name("netstandard2.0"))
        self.assertEqual("lib/netstandard2.0/", lib_prefix("netstandard2.0"))
        self.assertEqual("contentFiles/any/any/", content_prefix(("net6.0", "netstandard2.0")))
        self.assertEqual("any/any/occt/**/*", content_files_include(("net6.0", "netstandard2.0")))
        self.assertEqual({"System.Memory": "4.5.5"}, extra_package_dependencies(["Foundation", "Modeling"], "netstandard2.0"))
        self.assertEqual({}, extra_package_dependencies(["Foundation", "Modeling"], "net6.0"))
        self.assertEqual({}, extra_package_dependencies(["Visualization", "MeshVS"], "netstandard2.0"))
        self.assertEqual("managed-contract.json", contract_filename("net6.0", "net6.0"))
        self.assertEqual("managed-contract-netstandard2.0.json", contract_filename("netstandard2.0", "net6.0"))
        self.assertEqual("managed-members-netstandard2.0.json", managed_members_filename("netstandard2.0", "net6.0"))
        self.assertIn("6, 7, 8, 9, 10, 11", package_framework_label("net6.0"))
        self.assertIn(".NET Framework 4.6.2+", package_framework_label(("net6.0", "netstandard2.0")))
        for bad in ("net48", "net472", "netstandard2.1", "netcoreapp3.1", "net5.0", "net6.0-windows", "net12.0", "", None):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                package_framework({"framework": bad})
        with self.assertRaisesRegex(ValueError, "must match"):
            package_frameworks({"framework": "net10.0", "frameworks": ["net6.0", "netstandard2.0"]})
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            package_frameworks({"frameworks": ["net6.0", "net6.0"]})

    def test_dual_tfm_package_accepts_dotnet_netstandard_and_netfx_consumers(self):
        dual = ("net6.0", "netstandard2.0")
        for tfm in ("net6.0", "net7.0", "net8.0", "net9.0", "net10.0", "net11.0"):
            info = validate_consumer_framework(tfm, dual)
            self.assertEqual("netcore", info["family"])
            self.assertEqual("net6.0", info["selected_package_framework"])
            self.assertTrue(info["has_deps_json"])
            self.assertEqual(tfm, info["lock_framework"])
            self.assertEqual(f".NETCoreApp,Version=v{info['consumer_major']}.0", info["deps_target_prefix"])
            win = validate_consumer_framework(tfm + "-windows", dual)
            self.assertEqual(tfm + "-windows7.0", win["lock_framework"])
            win10 = validate_consumer_framework(tfm + "-windows10.0.19041.0", dual)
            self.assertEqual(tfm + "-windows10.0.19041.0", win10["lock_framework"])

        for tfm in SUPPORTED_NETSTANDARD_CONSUMER_FRAMEWORKS:
            info = validate_consumer_framework(tfm, dual)
            self.assertEqual("netstandard", info["family"])
            self.assertEqual("netstandard2.0", info["selected_package_framework"])
            self.assertFalse(info["has_deps_json"])

        for tfm, expected_lock in (
            ("net462", ".NETFramework,Version=v4.6.2"),
            ("net47", ".NETFramework,Version=v4.7"),
            ("net471", ".NETFramework,Version=v4.7.1"),
            ("net472", ".NETFramework,Version=v4.7.2"),
            ("net48", ".NETFramework,Version=v4.8"),
            ("net481", ".NETFramework,Version=v4.8.1"),
        ):
            self.assertIn(tfm, SUPPORTED_NETFX_FRAMEWORKS)
            info = validate_consumer_framework(tfm, dual)
            self.assertEqual("netframework", info["family"])
            self.assertEqual("netstandard2.0", info["selected_package_framework"])
            self.assertFalse(info["has_deps_json"])
            self.assertEqual(expected_lock, info["lock_framework"])

        for rejected in ("net45", "net46", "net461", "netstandard1.6", "netcoreapp3.1", "net5.0", "net12.0", "net6.0-android"):
            with self.subTest(rejected=rejected), self.assertRaises(ValueError):
                validate_consumer_framework(rejected, dual)

    def test_single_tfm_net6_package_rejects_netfx_and_netstandard_without_netstandard_asset(self):
        for rejected in ("net462", "net472", "net48", "net481", "netstandard2.0", "netstandard2.1"):
            with self.subTest(rejected=rejected), self.assertRaisesRegex(ValueError, "requires a netstandard2.0"):
                validate_consumer_framework(rejected, "net6.0")

    def test_consumer_older_than_package_framework_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "older than available package frameworks"):
            validate_consumer_framework("net9.0", "net10.0")
        with self.assertRaisesRegex(ValueError, "older than available package frameworks"):
            validate_consumer_framework("net6.0-windows", "net8.0")
        self.assertEqual(10, validate_consumer_framework("net10.0", "net10.0")["consumer_major"])
        self.assertEqual(11, validate_consumer_framework("net11.0", "net10.0")["consumer_major"])


if __name__ == "__main__":
    unittest.main()
