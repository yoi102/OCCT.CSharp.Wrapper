"""Synthetic multi-RID packaging scenarios. Authored only; never native evidence."""
from copy import deepcopy
from pathlib import Path
import hashlib
import json
import sys
import tempfile
import unittest
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "generator"))
from occtwrap.delivery import inspect_feed, zip_hash
from occtwrap.managed_contracts import compare_candidates
from occtwrap.model import read_json, write_json
from occtwrap.multi_rid import inspect_candidate, merge
from occtwrap.packages import package_layout
from occtwrap.provenance import inventory


VERSION = "8.0.1-preview.1"
CONTENT = "contentFiles/any/net6.0/"


def digest(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest().upper()


def fixture(root: Path, rid: str, resource=b"shared resource", signed=False, grouped=False) -> Path:
    """Reports contain fixture metadata, not a claim of executing a compiler."""
    root.mkdir()
    feed = root / "feed"
    feed.mkdir()
    config = {"wrapper_version": VERSION, "modules": [
        {"name": "Foundation", "depends_on": []}, {"name": "All", "depends_on": ["Foundation"]}]}
    if grouped:
        # Geometry ships inside the Foundation package but keeps its own assembly, bridge and manifest.
        config["modules"].insert(1, {"name": "Geometry", "nuget_package": "Foundation", "depends_on": ["Foundation"]})
        config["modules"][-1]["depends_on"] = ["Foundation", "Geometry"]
    plan = {"modules": config["modules"][:-1], "abi_fingerprint": rid + "-fixture-abi",
            "type_owners": {"gp_Pnt": "Foundation"}, "handle_owners": {}}
    managed = (rid + " compiled fixture bytes").encode()
    configured = {module["name"]: module for module in config["modules"]}
    for package, row in package_layout(config, plan).items():
        identifier = "OCCT.Wrapper." + package
        graph = "".join(f'<dependency id="OCCT.Wrapper.{dependency}" version="[{VERSION}]" />' for dependency in row["depends_on"])
        files = {
            identifier + ".nuspec": f'''<package xmlns="http://schemas.microsoft.com/packaging/2013/05/nuspec.xsd"><metadata>
<id>{identifier}</id><version>{VERSION}</version><description>fixture</description>
<license type="file">licenses/LICENSE_MIT.txt</license>
<icon>icon.png</icon>
<dependencies><group targetFramework="net6.0">{graph}</group></dependencies>
</metadata></package>'''.encode(),
            "[Content_Types].xml": b'<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="dll" ContentType="application/octet-stream" /></Types>',
            "README.md": b"fixture only", "icon.png": b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x80\x00\x00\x00\x80",
            "licenses/LICENSE_MIT.txt": b"fixture mit",
            "licenses/LICENSE_LGPL_21.txt": b"fixture license",
            "licenses/OCCT_LGPL_EXCEPTION.txt": b"fixture exception", "licenses/THIRD-PARTY-NOTICES.md": b"fixture notice",
            f"buildTransitive/{identifier}.targets": b"<Project />",
        }
        for name in row["modules"]:
            assembly = "OCCT.Wrapper." + name
            manifest = {"schema_version": 1, "module": name, "version": VERSION, "rid": rid, "configuration": "Release",
                        "abi_fingerprint": plan["abi_fingerprint"], "depends_on": configured[name]["depends_on"], "files": [], "resources": []}
            if name != "All":
                bridge = assembly + ".Native.dll" if rid.startswith("win-") else "lib" + assembly + ".Native.so"
                payloads = [
                    ("managed", "lib/net6.0/" + assembly + ".dll", assembly + ".dll", managed + name.encode() if grouped else managed),
                    ("bridge", f"native/{rid}/{bridge}", "occt/native/" + bridge, (rid + name).encode() if grouped else rid.encode()),
                ]
                if name == "Foundation":
                    payloads.append(("resource", CONTENT + "occt/resources/message.txt", "occt/resources/message.txt", resource))
                    manifest["resources"] = [{"path": "occt/resources", "environment": "CSF_Test"}]
                for kind, pkg_path, runtime_path, value in payloads:
                    files[pkg_path] = value
                    manifest["files"].append({"kind": kind, "runtime_path": runtime_path, "sha256": digest(value)})
            files[CONTENT + f"occt/manifests/{name}.json"] = json.dumps(manifest).encode()
        if signed:
            files[".signature.p7s"] = b"fixture signature sentinel"
        with zipfile.ZipFile(feed / f"{identifier}.{VERSION}.nupkg", "w") as archive:
            for member, value in files.items():
                archive.writestr(member, value)
    source = root / "source"
    source.mkdir()
    (source / "authored.cs").write_text("class Authored {}", encoding="utf-8")
    generated = root / "managed-inputs/csharp/Foundation"
    generated.mkdir(parents=True)
    (generated / "Point.cs").write_text("class Point {}", encoding="utf-8")
    generated_inventory = inventory(root / "managed-inputs")
    source_inventory = inventory(source)
    contract = {"schema_version": 1, "status": "metadata_read_only", "assemblies": {
        "OCCT.Wrapper." + module["name"]: {"sha256": digest(managed + module["name"].encode() if grouped else managed),
                                           "rows": {"Type|OCCT.Point": "fixture class metadata"}} for module in plan["modules"]}}
    evidence = root / "evidence"
    for name, value in {
        "production-build.json": {"status": "packed", "rid": rid}, "production-config.json": config,
        "binding-plan.json": plan, "managed-contract.json": contract, "source-inputs.json": {**source_inventory, "scope": "fixture"},
        "generated-files.json": generated_inventory, "production-toolchain.lock.json": {"fixture": True},
        "native-dependencies.json": {"fixture": True},
    }.items():
        write_json(evidence / name, value)
    write_json(root / "managed-inputs.json", generated_inventory)
    write_json(root / "package-inspection.json", inspect_feed(feed, config, plan, rid))
    write_json(root / "candidate.json", {"status": "local_development_candidate", "packaging": "succeeded", "version": VERSION,
                                          "rid": rid, "source_fingerprint": source_inventory["fingerprint"], "abi_fingerprint": plan["abi_fingerprint"]})
    seal(root)
    return root


def seal(root: Path):
    write_json(root / "checksums.json", inventory(root, sorted(path for path in root.rglob("*") if path.is_file() and path != root / "checksums.json")))


class MultiRid(unittest.TestCase):
    def test_shared_managed_bytes_and_distinct_native_variants_require_fresh_runtime(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            windows = fixture(root / "windows", "win-x64")
            linux = fixture(root / "linux", "linux-x64")
            output = root / "merged"
            merge([linux, windows], output)
            state = read_json(output / "multi-rid-candidate.json")
            self.assertEqual("win-x64", state["managed_origin_rid"])
            self.assertEqual("MIT", state["wrapper_license"])
            self.assertTrue(all(row["runtime"] == "not_run" for row in state["per_rid_validation"].values()))
            for rid in ("win-x64", "linux-x64"):
                inspection = inspect_candidate(output, rid)
                self.assertEqual(rid + "-fixture-abi", inspection["abi_fingerprint"])
                self.assertEqual(2, inspection["deployment_manifest_schema"])
            package = output / "feed" / f"OCCT.Wrapper.Foundation.{VERSION}.nupkg"
            with zipfile.ZipFile(package) as archive:
                shared_hash = zip_hash(archive, "lib/net6.0/OCCT.Wrapper.Foundation.dll")
                self.assertEqual(digest(b"win-x64 compiled fixture bytes"), shared_hash)
                envelope = json.loads(archive.read(CONTENT + "occt/manifests/Foundation.json"))
                for rid, manifest in envelope["variants"].items():
                    self.assertEqual(shared_hash, next(row["sha256"] for row in manifest["files"] if row["kind"] == "managed"))
                    self.assertTrue(any(name.startswith(f"native/{rid}/") for name in archive.namelist()))

    def test_grouped_package_merges_every_member_manifest_and_assembly(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            windows = fixture(root / "windows", "win-x64", grouped=True)
            linux = fixture(root / "linux", "linux-x64", grouped=True)
            output = root / "merged"
            merge([linux, windows], output)
            state = read_json(output / "multi-rid-candidate.json")
            self.assertEqual({"All": ["All"], "Foundation": ["Foundation", "Geometry"]}, {row["package"]: row["modules"] for row in state["packages"]})
            self.assertEqual(["OCCT.Wrapper.All." + VERSION + ".nupkg", "OCCT.Wrapper.Foundation." + VERSION + ".nupkg"],
                             sorted(path.name for path in (output / "feed").glob("*.nupkg")))
            with zipfile.ZipFile(output / "feed" / f"OCCT.Wrapper.Foundation.{VERSION}.nupkg") as archive:
                names = set(archive.namelist())
                for module in ("Foundation", "Geometry"):
                    envelope = json.loads(archive.read(CONTENT + f"occt/manifests/{module}.json"))
                    self.assertEqual({"win-x64", "linux-x64"}, set(envelope["variants"]))
                    self.assertEqual({module}, {variant["module"] for variant in envelope["variants"].values()})
                    self.assertIn(f"lib/net6.0/OCCT.Wrapper.{module}.dll", names)
                    self.assertIn(f"native/win-x64/OCCT.Wrapper.{module}.Native.dll", names)
                    self.assertIn(f"native/linux-x64/libOCCT.Wrapper.{module}.Native.so", names)
                self.assertEqual(1, sum(name.startswith("buildTransitive/") for name in names))
            for rid in ("win-x64", "linux-x64"):
                inspection = inspect_candidate(output, rid)
                row = next(row for row in inspection["packages"] if row["package"] == "Foundation")
                self.assertEqual(["Foundation", "Geometry"], row["modules"])
            # Candidates that group the same modules differently are not mergeable.
            other = fixture(root / "ungrouped", "linux-x64")
            with self.assertRaises(ValueError):
                merge([windows, other], root / "mixed")

    def test_different_resources_or_signed_input_cannot_be_merged(self):
        for signed in (False, True):
            with tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                windows = fixture(root / "windows", "win-x64")
                linux = fixture(root / "linux", "linux-x64", resource=b"shared resource" if signed else b"different resources", signed=signed)
                with self.assertRaisesRegex(ValueError, "resources/notices|signature"):
                    merge([windows, linux], root / "merged")
                self.assertEqual("failed", read_json(root / "merged/merge-failure.json")["status"])

    def test_different_metadata_or_author_source_cannot_be_merged(self):
        for source in (False, True):
            with tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                windows = fixture(root / "windows", "win-x64")
                linux = fixture(root / "linux", "linux-x64")
                if source:
                    (linux / "source/authored.cs").write_text("class Changed {}", encoding="utf-8")
                    inputs = inventory(linux / "source")
                    write_json(linux / "evidence/source-inputs.json", inputs)
                    state = read_json(linux / "candidate.json")
                    state["source_fingerprint"] = inputs["fingerprint"]
                    write_json(linux / "candidate.json", state)
                else:
                    path = linux / "evidence/managed-contract.json"
                    contract = read_json(path)
                    contract["assemblies"]["OCCT.Wrapper.Foundation"]["rows"]["Type|OCCT.Point"] = "changed metadata"
                    write_json(path, contract)
                seal(linux)
                with self.assertRaisesRegex(ValueError, "identical source and managed contracts"):
                    merge([windows, linux], root / "merged")
                self.assertEqual("different", read_json(root / "merged/contract-comparison.json")["status"])

    def test_report_output_is_rejected_before_mutating_immutable_inputs(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for operation in (merge, compare_candidates):
                input_root = root / operation.__name__
                input_root.mkdir()
                before = inventory(input_root)
                with self.assertRaisesRegex(ValueError, "outside every input"):
                    operation([input_root], input_root / "nested/report")
                self.assertEqual(before, inventory(input_root))

    def test_package_inspection_uses_rid_local_owners_and_rejects_wrong_abi(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            windows = fixture(root / "windows", "win-x64")
            linux = fixture(root / "linux", "linux-x64")
            output = root / "merged"
            merge([windows, linux], output)
            plans = {rid: read_json(output / "evidence" / rid / "binding-plan.json") for rid in ("win-x64", "linux-x64")}
            config = read_json(output / "evidence/win-x64/production-config.json")
            inspection = inspect_feed(output / "feed", config, plans["linux-x64"], "linux-x64", plans)
            self.assertIn("occt/native/libOCCT.Wrapper.Foundation.Native.so", inspection["runtime_owners"])
            self.assertNotIn("occt/native/OCCT.Wrapper.Foundation.Native.dll", inspection["runtime_owners"])
            altered = deepcopy(plans)
            altered["linux-x64"]["abi_fingerprint"] = "wrong"
            with self.assertRaisesRegex(ValueError, "abi_fingerprint"):
                inspect_feed(output / "feed", config, altered["linux-x64"], "linux-x64", altered)

    def test_resealed_identity_change_is_rejected_by_semantic_checks(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            merge([fixture(root / "windows", "win-x64"), fixture(root / "linux", "linux-x64")], root / "merged")
            output = root / "merged"
            path = output / "multi-rid-candidate.json"
            state = read_json(path)
            state["abi_fingerprints"]["linux-x64"] = "unrelated ABI"
            write_json(path, state)
            seal(output)
            with self.assertRaisesRegex(ValueError, "version/ABI identity"):
                inspect_candidate(output, "win-x64")


if __name__ == "__main__":
    unittest.main()
