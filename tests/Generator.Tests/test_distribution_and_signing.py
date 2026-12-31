"""Unit tests for profile-scoped NuGet package IDs and the package signing pipeline."""
from pathlib import Path
from unittest.mock import patch
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "generator"))
from occtwrap.consumer_assets import inspect_consumption
from occtwrap.delivery import inspect_feed
from occtwrap.model import read_json, sha256, write_json
from occtwrap.packages import DEFAULT_PACKAGE_ID_PREFIX, package_id, package_id_prefix
from occtwrap.packaging import prepare
from occtwrap.signing import (
    DEFAULT_TIMESTAMPER,
    build_sign_command,
    evaluate_verification,
    parse_verify_output,
    redact_command,
    sign_feed,
)
from test_consumer_assets import ConsumerFixture
from test_delivery import pe_image
from test_package_groups import REPOSITORY, VERSION, fixture


class ProfilePackageIds(unittest.TestCase):
    def test_package_id_prefix_defaults_and_validation(self):
        self.assertEqual(DEFAULT_PACKAGE_ID_PREFIX, package_id_prefix(None))
        self.assertEqual(DEFAULT_PACKAGE_ID_PREFIX, package_id_prefix({}))
        self.assertEqual("OCCT.Wrapper.GLES", package_id_prefix({"package_id_prefix": "OCCT.Wrapper.GLES"}))
        self.assertEqual("OCCT.Wrapper.Linux.Modeling", package_id("Modeling", {"package_id_prefix": "OCCT.Wrapper.Linux"}))
        for bad in ("", "Other.Prefix", "OCCT.Wrapper.", "OCCT.Wrapper..GLES", "OCCT.Wrapper.123", "OCCT.Wrapper.GL ES", 42):
            with self.subTest(bad=bad), self.assertRaisesRegex(ValueError, "Invalid package_id_prefix"):
                package_id_prefix({"package_id_prefix": bad})

    def test_prepare_and_inspect_feed_support_gles_and_linux_package_id_prefixes(self):
        ns = {"n": "http://schemas.microsoft.com/packaging/2013/05/nuspec.xsd"}
        for prefix, rid, extra_tag in (
            ("OCCT.Wrapper.GLES", "win-x64", "gles"),
            ("OCCT.Wrapper.Linux", "linux-x64", "linux"),
        ):
            with self.subTest(prefix=prefix, rid=rid), tempfile.TemporaryDirectory() as directory:
                workspace = Path(directory)
                config, plan = fixture()
                config.update(
                    package_id_prefix=prefix,
                    framework="net6.0",
                    frameworks=["net6.0", "netstandard2.0"],
                    source_lock="lock.json",
                    install_root="install",
                    resources=[],
                )
                if prefix.endswith(".GLES"):
                    config["backend_profile"] = "gles"
                write_json(workspace / "lock.json", {"downloads": [{"id": "occt", "version": "8.0.1"}]})
                (workspace / "packages/licenses").mkdir(parents=True)
                (workspace / "packages/README.md").write_text("readme", encoding="utf-8")
                (workspace / "packages/icon.png").write_bytes((REPOSITORY / "packages/icon.png").read_bytes())
                for notice in ("LICENSE_MIT.txt", "LICENSE_LGPL_21.txt", "OCCT_LGPL_EXCEPTION.txt", "THIRD-PARTY-NOTICES.md"):
                    (workspace / "packages/licenses" / notice).write_text(notice, encoding="utf-8")
                for module in plan["modules"]:
                    name = "OCCT.Wrapper." + module["name"]
                    if rid == "win-x64":
                        bridge = workspace / "native/bin" / (name + ".Native.dll")
                        bridge.parent.mkdir(parents=True, exist_ok=True)
                        bridge.write_bytes(pe_image())
                    else:
                        from test_delivery import elf_image
                        bridge = workspace / "native/bin" / ("lib" + name + ".Native.so")
                        bridge.parent.mkdir(parents=True, exist_ok=True)
                        bridge.write_bytes(elf_image())
                    for fw in ("net6.0", "netstandard2.0"):
                        assembly = workspace / "managed" / name / "bin/Release" / fw / (name + ".dll")
                        assembly.parent.mkdir(parents=True)
                        assembly.write_bytes(f"{name}:{fw}".encode())
                output = workspace / "packaging"
                report = prepare(workspace, config, {"toolkit_owners": {}}, plan, workspace / "native", rid, "Release", output)
                self.assertEqual(prefix, report["package_id_prefix"])
                dx_nuspec = (output / "DataExchange.nuspec").read_text(encoding="utf-8")
                self.assertIn(f"<id>{prefix}.DataExchange</id>", dx_nuspec)
                self.assertIn(f'<dependency id="{prefix}.Modeling" version="[{VERSION}]" />', dx_nuspec)
                self.assertIn(f'target="buildTransitive/{prefix}.DataExchange.targets"', dx_nuspec)
                self.assertIn(f'target="build/{prefix}.DataExchange.targets"', dx_nuspec)
                self.assertIn(extra_tag, dx_nuspec)
                # Managed assemblies keep OCCT.Wrapper.<Module>.dll unchanged for source compatibility.
                self.assertIn('target="lib/net6.0/OCCT.Wrapper.DataExchange.dll"', dx_nuspec)

                feed = workspace / "feed"
                feed.mkdir()
                for row in report["packages"]:
                    spec_path = Path(row["nuspec"])
                    spec = ET.fromstring(spec_path.read_text(encoding="utf-8"))
                    pkg_id = row["id"]
                    nupkg = feed / f"{pkg_id}.{VERSION}.nupkg"
                    with zipfile.ZipFile(nupkg, "w") as archive:
                        archive.writestr(f"{pkg_id}.nuspec", spec_path.read_bytes())
                        for file_node in spec.findall("n:files/n:file", ns):
                            archive.writestr(file_node.attrib["target"], Path(file_node.attrib["src"]).read_bytes())

                inspected = inspect_feed(feed, config, plan, rid)
                self.assertEqual(prefix, inspected["package_id_prefix"])
                self.assertEqual({f"{prefix}.{g}" for g in ("Modeling", "DataExchange", "Draw", "Essentials", "All")},
                                 {row["id"] for row in inspected["packages"]})
                # A mismatched config prefix (e.g. desktop inspecting a GLES/Linux feed) must fail.
                desktop_config = {**config, "package_id_prefix": "OCCT.Wrapper"}
                with self.assertRaisesRegex(ValueError, "Unexpected or duplicate package"):
                    inspect_feed(feed, desktop_config, plan, rid)

    def test_consumer_assets_traces_profile_prefixed_packages_with_standard_assembly_names(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            # Build a fixture then rewrite package IDs to OCCT.Wrapper.GLES.* while keeping OCCT.Wrapper.Foundation.dll.
            fx = ConsumerFixture(root)
            prefix = "OCCT.Wrapper.GLES"
            id_prefix = prefix + "."
            fx.inspection["package_id_prefix"] = prefix
            assets = read_json(fx.assets)
            lock = read_json(fx.lock)
            deps = read_json(fx.deps)
            new_rows = []
            for row in fx.inspection["packages"]:
                old_id = "OCCT.Wrapper." + row["package"]
                new_id = id_prefix + row["package"]
                old_pkg = fx.feed / row["path"]
                new_pkg = fx.feed / f"{new_id}.{fx.version}.nupkg"
                with zipfile.ZipFile(old_pkg) as src_z, zipfile.ZipFile(new_pkg, "w") as dst_z:
                    for item in src_z.infolist():
                        name = item.filename
                        if name == f"buildTransitive/{old_id}.targets":
                            name = f"buildTransitive/{new_id}.targets"
                        dst_z.writestr(name, src_z.read(item.filename))
                old_pkg.unlink()
                # Repopulate cache under new package ID.
                new_dir = fx.cache / new_id.lower() / fx.version
                new_dir.mkdir(parents=True)
                cached = new_dir / new_pkg.name.lower()
                cached.write_bytes(new_pkg.read_bytes())
                from occtwrap.consumer_assets import hash512
                digest512 = hash512(new_pkg)
                Path(str(cached) + ".sha512").write_text(digest512, encoding="utf-8")
                with zipfile.ZipFile(new_pkg) as z:
                    for item in z.infolist():
                        t = new_dir / item.filename
                        t.parent.mkdir(parents=True, exist_ok=True)
                        t.write_bytes(z.read(item.filename))
                new_rows.append({**row, "id": new_id, "path": new_pkg.name, "sha256": sha256(new_pkg)})
                old_key, new_key = f"{old_id}/{fx.version}", f"{new_id}/{fx.version}"
                lib = assets["libraries"].pop(old_key)
                lib["path"] = f"{new_id.lower()}/{fx.version}"
                lib["sha512"] = digest512
                lib["files"] = [f.replace(f"buildTransitive/{old_id}.targets", f"buildTransitive/{new_id}.targets") for f in lib["files"]]
                assets["libraries"][new_key] = lib
                for tname, target in assets["targets"].items():
                    entry = target.pop(old_key)
                    entry["dependencies"] = {k.replace("OCCT.Wrapper.", id_prefix): v for k, v in entry["dependencies"].items()}
                    entry["build"] = {k.replace(f"buildTransitive/{old_id}.targets", f"buildTransitive/{new_id}.targets"): v for k, v in entry["build"].items()}
                    target[new_key] = entry
                for grp in lock["dependencies"].values():
                    lentry = grp.pop(old_id)
                    lentry["contentHash"] = digest512
                    lentry["dependencies"] = {k.replace("OCCT.Wrapper.", id_prefix): v for k, v in lentry["dependencies"].items()}
                    grp[new_id] = lentry
                dtarget = deps["targets"][deps["runtimeTarget"]["name"]]
                dentry = dtarget.pop(old_key)
                dentry["dependencies"] = {k.replace("OCCT.Wrapper.", id_prefix): v for k, v in dentry["dependencies"].items()}
                dtarget[new_key] = dentry
                dlib = deps["libraries"].pop(old_key)
                dlib["sha512"] = "sha512-" + digest512
                deps["libraries"][new_key] = dlib
            fx.inspection["packages"] = new_rows
            write_json(fx.assets, assets)
            write_json(fx.lock, lock)
            write_json(fx.deps, deps)
            result = fx.inspect()
            self.assertEqual("passed_asset_provenance_only", result["status"])
            self.assertEqual({f"{id_prefix}Foundation/{fx.version}", f"{id_prefix}All/{fx.version}"},
                             {row["identity"] for row in result["packages"]})


class PackageSigningPipeline(unittest.TestCase):
    def test_command_builder_redaction_and_validation(self):
        pkg = Path("C:/tmp/OCCT.Wrapper.Modeling.8.0.1-preview.29.nupkg")
        dotnet = Path("C:/Program Files/dotnet/dotnet.exe")
        pfx_cmd = build_sign_command(
            pkg, mode="pfx", dotnet=dotnet, certificate_path=Path("C:/sec/cert.pfx"),
            certificate_password="super-secret-password",
        )
        self.assertIn("super-secret-password", pfx_cmd)
        redacted = redact_command(pfx_cmd)
        self.assertNotIn("super-secret-password", redacted)
        self.assertIn("<REDACTED>", redacted)
        self.assertIn(DEFAULT_TIMESTAMPER, redacted)

        # Store mode requires valid SHA-256+ fingerprint or subject name (never both, never SHA-1).
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            build_sign_command(pkg, mode="store", dotnet=dotnet, certificate_fingerprint="9D55C023849B9187BE3C6DF9182C76690DC1644D")
        with self.assertRaisesRegex(ValueError, "exactly one"):
            build_sign_command(pkg, mode="store", dotnet=dotnet)
        with self.assertRaisesRegex(ValueError, "RFC 3161"):
            build_sign_command(pkg, mode="store", dotnet=dotnet, certificate_subject_name="yoiri", timestamper=None)

        # Trusted signing rejects --allow-untrusted-root.
        with self.assertRaisesRegex(ValueError, "not applicable"):
            build_sign_command(
                pkg, mode="trusted-signing", dotnet=dotnet, allow_untrusted_root=True,
                trusted_signing_endpoint="https://wus2.codesigning.azure.net",
                trusted_signing_account="acct", trusted_signing_profile="prof",
            )

    def test_verification_parser_and_trust_classification(self):
        ca_ok = """Verifying OCCT.Wrapper.Modeling.8.0.1-preview.29.nupkg
Signature type: Author
  Subject Name: CN=Example Publisher
  SHA256 hash: 0123456789ABCDEF0123456789ABCDEF0123456789ABCDEF0123456789ABCDEF
  Issued by: CN=DigiCert Trusted G4 Code Signing RSA4096 SHA384 2021 CA1
  Timestamp: 12/31/2026 09:00:00 +00:00
    SHA256 hash: FEDCBA9876543210FEDCBA9876543210FEDCBA9876543210FEDCBA9876543210
Successfully verified package 'OCCT.Wrapper.Modeling.8.0.1-preview.29.nupkg'.
"""
        parsed = parse_verify_output(ca_ok)
        self.assertTrue(parsed["has_author_signature"])
        self.assertTrue(parsed["has_timestamp"])
        self.assertEqual("CN=Example Publisher", parsed["subject"])
        self.assertEqual(("verified_public_trusted_ca", True),
                         evaluate_verification(0, parsed, allow_untrusted_root=False, expect_timestamp=True))

        self_signed = ca_ok + "\nerror NU3018: Certificate chain validation failed.\n"
        parsed_self = parse_verify_output(self_signed)
        with self.assertRaisesRegex(ValueError, "Production CA verification failed"):
            evaluate_verification(1, parsed_self, allow_untrusted_root=False, expect_timestamp=True)
        self.assertEqual(("verified_local_self_signed_smoke_untrusted_root", False),
                         evaluate_verification(1, parsed_self, allow_untrusted_root=True, expect_timestamp=True))

        corrupted = ca_ok + "\nerror NU3008: The package integrity check failed.\n"
        with self.assertRaisesRegex(ValueError, "integrity check failed: NU3008"):
            evaluate_verification(1, parse_verify_output(corrupted), allow_untrusted_root=True, expect_timestamp=True)

    def test_sign_feed_never_mutates_input_feed_and_enforces_independent_output(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            feed = root / "feed"
            feed.mkdir()
            pkg = feed / "OCCT.Wrapper.Modeling.8.0.1-preview.29.nupkg"
            with zipfile.ZipFile(pkg, "w") as z:
                z.writestr("OCCT.Wrapper.Modeling.nuspec", "<package/>")
            original_hash = sha256(pkg)
            fake_dotnet = root / "dotnet.exe"
            fake_dotnet.write_bytes(b"stub")

            def fake_run(cmd, cwd, env, capture_output, text, check):
                if cmd[2] == "sign":
                    target = Path(cmd[3])
                    with zipfile.ZipFile(target, "a") as z:
                        z.writestr(".signature.p7s", b"mock-pkcs7-signature")
                    return subprocess.CompletedProcess(cmd, 0, "Signed successfully.", "")
                if cmd[2] == "verify":
                    out = (
                        "Signature type: Author\n"
                        "  Subject Name: CN=yoiri\n"
                        "  SHA256 hash: " + ("A" * 64) + "\n"
                        "  Issued by: CN=yoiri\n"
                        "  Timestamp: 12/31/2026 09:00:00 +00:00\n"
                        "error NU3018: Untrusted root\n"
                    )
                    return subprocess.CompletedProcess(cmd, 1, out, "")
                raise AssertionError(cmd)

            out_dir = root / "signed-out"
            with patch("occtwrap.signing.subprocess.run", side_effect=fake_run), \
                 patch("occtwrap.signing.persistent_path_snapshot", return_value={"user": "same"}):
                report = sign_feed(
                    feed, out_dir, mode="store", dotnet=fake_dotnet,
                    certificate_subject_name="yoiri", allow_untrusted_root=True,
                )
            self.assertEqual("signed_and_verified_local_untrusted_root_only", report["status"])
            self.assertFalse(report["nuget_org_eligible"])
            self.assertTrue(report["path_unchanged"])
            # Original input feed is untouched.
            self.assertEqual(original_hash, sha256(pkg))
            self.assertNotEqual(original_hash, sha256(out_dir / "feed" / pkg.name))
            self.assertTrue((out_dir / "feed" / "SHA256SUMS").is_file())
            # Refuses to overwrite an existing output directory.
            with self.assertRaises(FileExistsError):
                sign_feed(feed, out_dir, mode="store", dotnet=fake_dotnet, certificate_subject_name="yoiri", allow_untrusted_root=True)

    def test_lock_history_dir_fallback_resolves_gitignored_previous_lock_with_exact_sha256(self):
        from occtwrap.provenance import fingerprint
        from occtwrap.toolchain_migration import ENV_LOCK_HISTORY_DIR, verify_native_input_lock
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            ws = root / "clean-checkout"
            hist = root / "external-history"
            (ws / "versions/production/migrations").mkdir(parents=True)
            hist.mkdir()
            identity = {"schema_version": 1, "rid": "win-x64", "abi": {}, "tools": {}}
            lock_data = {"status": "frozen", "identity": identity, "fingerprint": fingerprint(identity), "source_inventory": {"files": []}}
            prev_lock = hist / "prev.lock.json"
            write_json(prev_lock, lock_data)
            prev_sha = sha256(prev_lock)
            receipt_rel = "versions/production/migrations/refresh.json"
            cur_lock = ws / "versions/production/win-x64.lock.json"
            cur_data = {**lock_data, "native_input_migrations": [receipt_rel]}
            write_json(cur_lock, cur_data)
            cur_sha = sha256(cur_lock)
            proof = root / "proof.json"
            fixture_doc = root / "fixture.json"
            log = root / "stage.log"
            log.write_text("ok", encoding="utf-8")
            write_json(fixture_doc, {
                "status": "passed",
                "commands": [{"log": str(log), "exit_code": 0} for _ in range(1)],
                "runtime_counts": {"Foundation": {"complete_members": 1, "complete_variants": 1}},
            })
            # Build minimal qualification that gets past SHA-256 lock lookup (rejects on tampered hash first).
            write_json(ws / receipt_rel, {
                "schema_version": 1,
                "kind": "qualification_evidence_refresh",
                "status": "qualified_for_native_input_reuse",
                "previous_lock": "versions/production/history/prev.lock.json",
                "previous_lock_sha256": prev_sha,
                "current_lock_sha256": cur_sha,
                "previous_fingerprint": lock_data["fingerprint"],
                "current_fingerprint": cur_data["fingerprint"],
                "qualification": {"path": str(proof), "sha256": "0" * 64},
            })
            proof.write_text("{}", encoding="utf-8")
            # Without fallback env var, clean checkout fails FileNotFoundError.
            with patch.dict(os.environ, {}, clear=False):
                os.environ.pop(ENV_LOCK_HISTORY_DIR, None)
                with self.assertRaises(FileNotFoundError):
                    verify_native_input_lock(ws, cur_lock, prev_sha)
            # With fallback env var, lock resolves and proceeds past lock SHA-256 verification to qualification hash check.
            with patch.dict(os.environ, {ENV_LOCK_HISTORY_DIR: str(hist)}, clear=False):
                with self.assertRaisesRegex(ValueError, "qualification evidence changed"):
                    verify_native_input_lock(ws, cur_lock, prev_sha)
                # Tampered external history file is rejected immediately.
                prev_lock.write_text("{}", encoding="utf-8")
                with self.assertRaisesRegex(ValueError, "Historical Python migration tool lock changed"):
                    verify_native_input_lock(ws, cur_lock, prev_sha)


if __name__ == "__main__":
    unittest.main()
