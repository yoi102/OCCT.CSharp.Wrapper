"""File provenance fixtures; authored only, no restore/build/native execution."""
from pathlib import Path
import json
import shutil
import sys
import tempfile
import unittest
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "generator"))
from occtwrap.consumer_assets import build_workspace, hash512, inspect_consumption
from occtwrap.model import read_json, sha256, write_json


class ConsumerFixture:
    def __init__(self, root: Path, multi_rid=False, grouped=False, metapackage=False,
                 package_framework="net6.0", consumer_framework="net10.0"):
        self.feed, self.cache, self.publish = (root / name for name in ("feed", "cache", "publish"))
        self.project, self.assets, self.lock = (root / name for name in ("Consumer.csproj", "project.assets.json", "packages.lock.json"))
        self.feed.mkdir(parents=True); self.cache.mkdir(parents=True); self.publish.mkdir(parents=True)
        self.project.write_text('<Project Sdk="Microsoft.NET.Sdk"/>', encoding="utf-8")
        self.version, self.rid = "8.0.1-preview.1", "win-x64"
        self.package_framework = package_framework
        self.consumer_framework = consumer_framework
        content_prefix = f"contentFiles/any/{package_framework}/"
        lib_prefix = f"lib/{package_framework}/"
        targets = {consumer_framework: {}, consumer_framework + "/" + self.rid: {}}
        libraries, lock, runtime, deps_libraries, rows = {}, {}, {}, {}, []
        # metapackage: All -> Essentials -> Foundation, Essentials carrying no asset.
        graph_by_module = ({"Foundation": [], "Essentials": ["Foundation"], "All": ["Essentials"]} if metapackage
                           else {"Foundation": [], "All": ["Foundation"]})
        for module, dependencies in graph_by_module.items():
            identifier = "OCCT.Wrapper." + module
            identity = identifier + "/" + self.version
            graph = {"OCCT.Wrapper." + name: "[" + self.version + "]" for name in dependencies}
            manifest = {"schema_version": 1, "rid": self.rid, "module": module, "depends_on": dependencies}
            if multi_rid:
                manifest = {"schema_version": 2, "variants": {self.rid: manifest, "linux-x64": {**manifest, "rid": "linux-x64"}}}
            files = {f"{content_prefix}occt/manifests/{module}.json": json.dumps(manifest).encode(),
                     f"buildTransitive/{identifier}.targets": b"<Project />"}
            if module == "Foundation":
                files.update({f"{lib_prefix}{identifier}.dll": b"fixture managed",
                              f"native/{self.rid}/{identifier}.Native.dll": b"fixture native",
                              f"{content_prefix}occt/resources/message.txt": b"fixture resource"})
                if multi_rid:
                    files[f"native/linux-x64/lib{identifier}.Native.so"] = b"other RID native fixture"
                if grouped:
                    # A second module shipped inside the same package keeps its own assembly, bridge and manifest.
                    member = {"schema_version": 1, "rid": self.rid, "module": "Geometry", "depends_on": ["Foundation"]}
                    files.update({f"{content_prefix}occt/manifests/Geometry.json": json.dumps(member).encode(),
                                  f"{lib_prefix}OCCT.Wrapper.Geometry.dll": b"fixture managed geometry",
                                  f"native/{self.rid}/OCCT.Wrapper.Geometry.Native.dll": b"fixture native geometry"})
            package = self.feed / (identifier + "." + self.version + ".nupkg")
            with zipfile.ZipFile(package, "w") as archive:
                for name, content in files.items():
                    archive.writestr(name, content)
            directory = self.cache / identifier.lower() / self.version
            directory.mkdir(parents=True)
            cached = directory / package.name.lower()
            shutil.copyfile(package, cached)
            digest = hash512(package)
            Path(str(cached) + ".sha512").write_text(digest, encoding="utf-8")
            for name, content in files.items():
                target = directory / name
                target.parent.mkdir(parents=True, exist_ok=True); target.write_bytes(content)
                if not name.startswith(("buildTransitive/", "native/linux-x64/")):
                    if name.startswith("contentFiles/"):
                        output = name.removeprefix(content_prefix)
                    elif name.startswith(f"native/{self.rid}/"):
                        output = "occt/native/" + Path(name).name
                    else:
                        output = Path(name).name
                    target = self.publish / output
                    target.parent.mkdir(parents=True, exist_ok=True); target.write_bytes(content)
            managed = {name: {} for name in files if name.startswith("lib/")}
            build = {name: {} for name in files if name.startswith("buildTransitive/")}
            for name, target in targets.items():
                target[identity] = {"type": "package", "compile": managed, "runtime": managed, "dependencies": graph, "build": build}
                target[identity]["contentFiles"] = {path: {"buildAction": "None", "copyToOutput": False} for path in files if path.startswith("contentFiles/")}
            libraries[identity] = {"type": "package", "sha512": digest, "path": identifier.lower() + "/" + self.version, "files": list(files)}
            lock[identifier] = {"type": "Direct" if module == "All" else "Transitive", "resolved": self.version, "contentHash": digest, "dependencies": graph}
            runtime[identity] = {"runtime": managed, "dependencies": {key: self.version for key in graph}}
            deps_libraries[identity] = {"type": "package", "sha512": "sha512-" + digest}
            rows.append({"package": module, "modules": [module, "Geometry"] if grouped and module == "Foundation" else [module],
                         "depends_on": dependencies, "path": package.name, "sha256": sha256(package)})
        self.inspection = {"status": "package_contents_checked", "rid": self.rid, "version": self.version,
                           "framework": package_framework, "abi_fingerprint": "fixture", "packages": rows}
        if multi_rid:
            self.inspection.update(rids=["win-x64", "linux-x64"], deployment_manifest_schema=2)
        write_json(self.assets, {"targets": targets, "libraries": libraries, "packageFolders": {str(self.cache): {}},
                                "project": {"restore": {"packagesPath": str(self.cache), "projectPath": str(self.project), "frameworks": {consumer_framework: {"projectReferences": {}}}}}})
        write_json(self.lock, {"dependencies": {consumer_framework: lock}})
        self.deps = self.publish / "Consumer.deps.json"
        major = consumer_framework.split(".", 1)[0].removeprefix("net")
        target = f".NETCoreApp,Version=v{major}.0/" + self.rid
        write_json(self.deps, {"runtimeTarget": {"name": target}, "targets": {target: runtime}, "libraries": deps_libraries})

    def trim_deps_without_assets(self):
        """What the SDK default TrimDepsJsonLibrariesWithoutAssets writes for Essentials."""
        data = read_json(self.deps)
        identity = "OCCT.Wrapper.Essentials/" + self.version
        runtime = data["targets"][data["runtimeTarget"]["name"]]
        del runtime[identity], data["libraries"][identity]
        del runtime["OCCT.Wrapper.All/" + self.version]["dependencies"]["OCCT.Wrapper.Essentials"]
        write_json(self.deps, data)
        return data

    def inspect(self):
        return inspect_consumption(self.feed, self.inspection, self.assets, self.lock, self.cache, self.publish, self.project,
                                   framework=self.consumer_framework)


class ConsumerAssets(unittest.TestCase):
    def test_net6_package_is_consumable_from_net6_through_net11_and_rejects_unsupported(self):
        for consumer_tfm in ("net6.0", "net7.0", "net8.0", "net9.0", "net10.0", "net11.0"):
            with self.subTest(consumer_tfm=consumer_tfm), tempfile.TemporaryDirectory() as directory:
                fixture = ConsumerFixture(Path(directory), package_framework="net6.0", consumer_framework=consumer_tfm)
                report = fixture.inspect()
                self.assertEqual("passed_asset_provenance_only", report["status"])
                self.assertEqual("net6.0", report["package_framework"])
                self.assertEqual(consumer_tfm, report["consumer_framework"])
        with tempfile.TemporaryDirectory() as directory:
            fixture = ConsumerFixture(Path(directory), package_framework="net6.0", consumer_framework="net10.0")
            for rejected in ("net5.0", "net12.0", "net461"):
                with self.subTest(rejected=rejected), self.assertRaisesRegex(ValueError, "Unsupported consumer framework"):
                    inspect_consumption(fixture.feed, fixture.inspection, fixture.assets, fixture.lock,
                                        fixture.cache, fixture.publish, fixture.project, framework=rejected)
            for needs_ns20 in ("net48", "netstandard2.0"):
                with self.subTest(needs_ns20=needs_ns20), self.assertRaisesRegex(ValueError, "requires a netstandard2.0"):
                    inspect_consumption(fixture.feed, fixture.inspection, fixture.assets, fixture.lock,
                                        fixture.cache, fixture.publish, fixture.project, framework=needs_ns20)

    def test_package_grouping_several_modules_is_traced_through_every_member_manifest(self):
        with tempfile.TemporaryDirectory() as directory:
            fixture = ConsumerFixture(Path(directory), grouped=True)
            report = fixture.inspect()
            foundation = next(row for row in report["packages"] if row["identity"].startswith("OCCT.Wrapper.Foundation/"))
            self.assertEqual(["lib/net6.0/OCCT.Wrapper.Foundation.dll", "lib/net6.0/OCCT.Wrapper.Geometry.dll"], foundation["managed"])
            self.assertEqual(2, len(foundation["native"]))
            self.assertEqual({"OCCT.Wrapper.Foundation.dll", "OCCT.Wrapper.Geometry.dll"},
                             {row["path"] for row in report["published_assets"] if row["member"].startswith("lib/")})
            # The inspected feed says Geometry is a member; a manifest naming another module is not accepted in its place.
            fixture.inspection["packages"][0]["modules"] = ["Foundation", "Topology"]
            with self.assertRaises(KeyError):
                fixture.inspect()

    def test_sdk_trimmed_transitive_metapackage_is_the_only_allowed_deps_omission(self):
        with tempfile.TemporaryDirectory() as directory:
            fixture = ConsumerFixture(Path(directory), metapackage=True)
            original = read_json(fixture.deps)
            # SDK default output: the asset-free transitive Essentials and the edge to it are gone.
            trimmed = fixture.trim_deps_without_assets()
            report = fixture.inspect()
            self.assertEqual(["OCCT.Wrapper.Essentials/" + fixture.version], report["deps_trimmed_without_assets"])
            # Keeping it (trimming disabled) is not the default consumer output and is rejected.
            write_json(fixture.deps, original)
            with self.assertRaisesRegex(ValueError, "deps wrapper package group"):
                fixture.inspect()
            target = trimmed["runtimeTarget"]["name"]
            all_identity = "OCCT.Wrapper.All/" + fixture.version
            # A package with assets, or the direct asset-free reference, may never be dropped.
            for identity in ("OCCT.Wrapper.Foundation/" + fixture.version, all_identity):
                data = json.loads(json.dumps(trimmed))
                del data["targets"][target][identity], data["libraries"][identity]
                write_json(fixture.deps, data)
                with self.subTest(dropped=identity), self.assertRaisesRegex(ValueError, "deps wrapper package group"):
                    fixture.inspect()
            # The surviving edges are still exact: a re-pointed edge is rejected.
            data = json.loads(json.dumps(trimmed))
            data["targets"][target][all_identity]["dependencies"] = {"OCCT.Wrapper.Foundation": fixture.version}
            write_json(fixture.deps, data)
            with self.assertRaisesRegex(ValueError, "deps OCCT.Wrapper.All"):
                fixture.inspect()

    def test_transitive_content_marker_still_requires_all_published_resources(self):
        with tempfile.TemporaryDirectory() as directory:
            fixture = ConsumerFixture(Path(directory))
            assets = read_json(fixture.assets)
            marker = {"contentFiles/any/any/_._": {"buildAction": "None", "codeLanguage": "any", "copyToOutput": False}}
            for target in assets["targets"].values():
                target["OCCT.Wrapper.Foundation/" + fixture.version]["contentFiles"] = marker
            write_json(fixture.assets, assets)
            self.assertEqual("passed_asset_provenance_only", fixture.inspect()["status"])
            resource = fixture.publish / "occt/resources/message.txt"
            resource.write_bytes(b"changed transitive resource")
            with self.assertRaisesRegex(ValueError, "Published asset differs"):
                fixture.inspect()

    def test_direct_content_cannot_be_replaced_by_transitive_marker(self):
        with tempfile.TemporaryDirectory() as directory:
            fixture = ConsumerFixture(Path(directory))
            assets = read_json(fixture.assets)
            for target in assets["targets"].values():
                target["OCCT.Wrapper.All/" + fixture.version]["contentFiles"] = {
                    "contentFiles/any/any/_._": {"buildAction": "None", "codeLanguage": "any", "copyToOutput": False}}
            write_json(fixture.assets, assets)
            with self.assertRaisesRegex(ValueError, "Resources must"):
                fixture.inspect()

    def test_windows_host_framework_requires_an_explicit_expectation(self):
        for framework in ("net6.0-windows", "net10.0-windows", "net10.0-windows7.0", "net11.0-windows"):
            with self.subTest(framework=framework):
                self.check_windows_host_framework(framework)

    def check_windows_host_framework(self, framework):
        base = framework.split("-", 1)[0]
        with tempfile.TemporaryDirectory() as directory:
            fixture = ConsumerFixture(Path(directory), package_framework="net6.0", consumer_framework=base)
            assets = read_json(fixture.assets)
            assets["targets"] = {name.replace(base, framework): target for name, target in assets["targets"].items()}
            canonical = f"{base}-windows7.0" if framework == f"{base}-windows" else framework
            assets["project"]["frameworks"] = {framework: {"targetAlias": framework, "framework": canonical}}
            write_json(fixture.assets, assets)
            lock = read_json(fixture.lock)
            lock["dependencies"] = {canonical: lock["dependencies"][base]}
            write_json(fixture.lock, lock)
            with self.assertRaisesRegex(ValueError, "requested framework"):
                fixture.inspect()
            report = inspect_consumption(fixture.feed, fixture.inspection, fixture.assets, fixture.lock,
                                         fixture.cache, fixture.publish, fixture.project, framework=framework)
            self.assertEqual(framework, report["consumer_framework"])
            if canonical != framework:
                assets["project"]["frameworks"][framework]["framework"] = f"{base}-windows8.0"
                write_json(fixture.assets, assets)
                with self.assertRaisesRegex(ValueError, "canonical framework"):
                    inspect_consumption(fixture.feed, fixture.inspection, fixture.assets, fixture.lock,
                                        fixture.cache, fixture.publish, fixture.project, framework=framework)
            with self.assertRaisesRegex(ValueError, "requires a netstandard2.0"):
                inspect_consumption(fixture.feed, fixture.inspection, fixture.assets, fixture.lock,
                                    fixture.cache, fixture.publish, fixture.project, framework="net48")
            with self.assertRaisesRegex(ValueError, "Unsupported consumer framework"):
                inspect_consumption(fixture.feed, fixture.inspection, fixture.assets, fixture.lock,
                                    fixture.cache, fixture.publish, fixture.project, framework="net461")
            fixture10 = ConsumerFixture(Path(directory) / "net10pkg", package_framework="net10.0", consumer_framework="net10.0")
            with self.assertRaisesRegex(ValueError, "older than available package frameworks"):
                inspect_consumption(fixture10.feed, fixture10.inspection, fixture10.assets, fixture10.lock,
                                    fixture10.cache, fixture10.publish, fixture10.project, framework="net9.0")

    def test_original_build_root_is_independent_of_new_consumer_sources(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "original"
            run = root / "reports/runs/pack-01"
            newer = Path(directory) / "newer-consumer"
            newer.mkdir()
            build = {"status": "packed", "run_id": "pack-01", "source_fingerprint": "fixture",
                     "commands": [{"working_directory": str(root)}]}
            write_json(run / "production-build.json", build)
            write_json(run / "source-inputs.json", {"fingerprint": "fixture"})
            self.assertEqual(root.resolve(), build_workspace(run))
            with self.assertRaisesRegex(ValueError, "Requested workspace differs"):
                build_workspace(run, newer)
            moved = newer / "reports/runs/pack-01"
            shutil.copytree(run, moved)
            with self.assertRaisesRegex(ValueError, "not in its recorded"):
                build_workspace(moved)
            write_json(run / "source-inputs.json", {"fingerprint": "changed"})
            with self.assertRaisesRegex(ValueError, "fingerprint differs"):
                build_workspace(run)

    def test_multi_rid_restores_all_native_inputs_but_publishes_only_selected_rid(self):
        with tempfile.TemporaryDirectory() as directory:
            fixture = ConsumerFixture(Path(directory), multi_rid=True)
            report = fixture.inspect()
            foundation = next(row for row in report["packages"] if row["identity"].startswith("OCCT.Wrapper.Foundation/"))
            self.assertEqual(2, len(foundation["packaged_native"]))
            self.assertEqual(1, len(foundation["native"]))
            self.assertFalse(list(fixture.publish.glob("*.so")))
            foreign = next(fixture.cache.rglob("*.so"))
            foreign.write_bytes(b"foreign cache corruption")
            with self.assertRaisesRegex(ValueError, "Extracted cache asset"):
                fixture.inspect()

    def test_multi_rid_portable_and_selected_asset_sets_cannot_be_swapped(self):
        for portable in (True, False):
            with tempfile.TemporaryDirectory() as directory:
                fixture = ConsumerFixture(Path(directory), multi_rid=True)
                assets = read_json(fixture.assets)
                name = "net10.0" if portable else "net10.0/win-x64"
                item = assets["targets"][name]["OCCT.Wrapper.Foundation/" + fixture.version]
                if portable:
                    item["runtimeTargets"] = {"runtimes/win-x64/native/OCCT.Wrapper.Foundation.Native.dll": {"rid": "win-x64", "assetType": "native"}}
                else:
                    item["native"] = {"runtimes/win-x64/native/OCCT.Wrapper.Foundation.Native.dll": {}}
                write_json(fixture.assets, assets)
                with self.assertRaisesRegex(ValueError, "occt/native/"):
                    fixture.inspect()

    def test_native_binary_leaked_into_publish_root_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            fixture = ConsumerFixture(Path(directory))
            leaked = fixture.publish / "OCCT.Wrapper.Foundation.Native.dll"
            shutil.copyfile(fixture.publish / "occt/native/OCCT.Wrapper.Foundation.Native.dll", leaked)
            with self.assertRaisesRegex(ValueError, "Undeclared wrapper/OCCT"):
                fixture.inspect()

    def test_multi_rid_foreign_library_cannot_leak_into_publish(self):
        with tempfile.TemporaryDirectory() as directory:
            fixture = ConsumerFixture(Path(directory), multi_rid=True)
            foreign = next(fixture.cache.rglob("*.so"))
            shutil.copyfile(foreign, fixture.publish / foreign.name)
            with self.assertRaisesRegex(ValueError, "Undeclared wrapper/OCCT"):
                fixture.inspect()

    def fixture(self, callback):
        with tempfile.TemporaryDirectory() as directory:
            callback(ConsumerFixture(Path(directory)))

    def test_complete_matching_files_do_not_claim_runtime_success(self):
        def case(fixture):
            report = fixture.inspect()
            self.assertEqual("passed_asset_provenance_only", report["status"])
            self.assertEqual("not_checked", report["runtime"])
        self.fixture(case)

    def test_cached_archive_and_extracted_files_are_checked_independently(self):
        for archive in (True, False):
            def case(fixture):
                pattern = "*.nupkg" if archive else "*.Native.dll"
                next(fixture.cache.rglob(pattern)).write_bytes(b"unrelated cached bytes")
                with self.assertRaisesRegex(ValueError, "Cached nupkg|Extracted cache asset"):
                    fixture.inspect()
            self.fixture(case)

    def test_global_cache_or_source_project_cannot_pass(self):
        for source in (True, False):
            def case(fixture):
                assets = read_json(fixture.assets)
                if source:
                    assets["project"]["restore"]["frameworks"]["net10.0"]["projectReferences"] = {"wrapper.csproj": {}}
                else:
                    assets["packageFolders"][str(fixture.cache.parent / "old-cache")] = {}
                write_json(fixture.assets, assets)
                with self.assertRaisesRegex(ValueError, "ProjectReference|unexpected package cache"):
                    fixture.inspect()
            self.fixture(case)

    def test_lock_hash_and_deps_rid_are_not_trusted_from_filenames(self):
        for lock in (True, False):
            def case(fixture):
                if lock:
                    data = read_json(fixture.lock)
                    data["dependencies"]["net10.0"]["OCCT.Wrapper.Foundation"]["contentHash"] = "old content"
                    write_json(fixture.lock, data)
                else:
                    data = read_json(fixture.deps)
                    data["runtimeTarget"]["name"] = ".NETCoreApp,Version=v10.0/win-arm64"
                    write_json(fixture.deps, data)
                with self.assertRaisesRegex(ValueError, "Lock file|deps runtime target"):
                    fixture.inspect()
            self.fixture(case)

    def test_published_file_and_extra_resource_are_rejected(self):
        for extra in (True, False):
            def case(fixture):
                path = fixture.publish / ("occt/resources/stale.txt" if extra else "OCCT.Wrapper.Foundation.dll")
                path.write_bytes(b"stale")
                with self.assertRaisesRegex(ValueError, "resources/manifests|Published asset differs"):
                    fixture.inspect()
            self.fixture(case)

    def test_content_cannot_be_compiled_or_implicitly_copied(self):
        def case(fixture):
            assets = read_json(fixture.assets)
            package = assets["targets"]["net10.0"]["OCCT.Wrapper.Foundation/" + fixture.version]
            next(iter(package["contentFiles"].values()))["buildAction"] = "Compile"
            write_json(fixture.assets, assets)
            with self.assertRaisesRegex(ValueError, "non-compiled content"):
                fixture.inspect()
        self.fixture(case)

    def test_dual_tfm_package_supports_netframework_and_netstandard_consumers_with_strict_provenance(self):
        for consumer_tfm, lock_fw, with_rid in (
            ("net462", ".NETFramework,Version=v4.6.2", False),
            ("net472", ".NETFramework,Version=v4.7.2", False),
            ("net48", ".NETFramework,Version=v4.8", True),
            ("net481", ".NETFramework,Version=v4.8.1", False),
            ("netstandard2.0", ".NETStandard,Version=v2.0", False),
        ):
            with self.subTest(consumer_tfm=consumer_tfm, with_rid=with_rid), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                feed, cache, publish = (root / name for name in ("feed", "cache", "publish"))
                project, assets_path, lock_path = (root / name for name in ("Consumer.csproj", "project.assets.json", "packages.lock.json"))
                feed.mkdir(); cache.mkdir(); publish.mkdir()
                project.write_text('<Project Sdk="Microsoft.NET.Sdk"/>', encoding="utf-8")
                version, rid = "8.0.1-preview.27", "win-x64"
                content_prefix = "contentFiles/any/any/"
                identifier = "OCCT.Wrapper.Foundation"
                identity = f"{identifier}/{version}"
                manifest = {"schema_version": 1, "rid": rid, "module": "Foundation", "depends_on": []}
                files = {
                    f"{content_prefix}occt/manifests/Foundation.json": json.dumps(manifest).encode(),
                    f"buildTransitive/{identifier}.targets": b"<Project />",
                    f"build/{identifier}.targets": b"<Project />",
                    f"lib/net6.0/{identifier}.dll": b"fixture managed net6",
                    f"lib/netstandard2.0/{identifier}.dll": b"fixture managed ns20",
                    f"native/{rid}/{identifier}.Native.dll": b"fixture native",
                    f"{content_prefix}occt/resources/message.txt": b"fixture resource",
                }
                pkg = feed / f"{identifier}.{version}.nupkg"
                with zipfile.ZipFile(pkg, "w") as archive:
                    for name, content in files.items():
                        archive.writestr(name, content)
                pkg_dir = cache / identifier.lower() / version
                pkg_dir.mkdir(parents=True)
                cached = pkg_dir / pkg.name.lower()
                shutil.copyfile(pkg, cached)
                digest = hash512(pkg)
                Path(str(cached) + ".sha512").write_text(digest, encoding="utf-8")
                for name, content in files.items():
                    t = pkg_dir / name
                    t.parent.mkdir(parents=True, exist_ok=True); t.write_bytes(content)
                    if consumer_tfm != "netstandard2.0" and not name.startswith(("build/", "buildTransitive/", "lib/net6.0/")):
                        if name.startswith("contentFiles/"):
                            out_rel = name.removeprefix(content_prefix)
                        elif name.startswith(f"native/{rid}/"):
                            out_rel = "occt/native/" + Path(name).name
                        else:
                            out_rel = Path(name).name
                        p = publish / out_rel
                        p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(content)
                managed = {f"lib/netstandard2.0/{identifier}.dll": {}}
                bt = {f"buildTransitive/{identifier}.targets": {}}
                cf = {path: {"buildAction": "None", "copyToOutput": False} for path in files if path.startswith("contentFiles/")}
                targets = {
                    consumer_tfm: {
                        identity: {
                            "type": "package", "compile": managed, "runtime": managed,
                            "dependencies": {"System.Memory": "4.5.5"},
                            "build": bt, "buildTransitive": bt, "contentFiles": cf,
                        }
                    }
                }
                if with_rid:
                    targets[f"{consumer_tfm}/{rid}"] = {
                        identity: {
                            "type": "package", "compile": managed, "runtime": managed,
                            "dependencies": {"System.Memory": "4.5.5"},
                            "build": bt, "buildTransitive": bt, "contentFiles": cf,
                        }
                    }
                libraries = {
                    identity: {"type": "package", "sha512": digest, "path": f"{identifier.lower()}/{version}", "files": list(files)},
                    "System.Memory/4.5.5": {"type": "package", "sha512": "mem", "path": "system.memory/4.5.5", "files": []},
                    "NETStandard.Library/2.0.3": {"type": "package", "sha512": "ns", "path": "netstandard.library/2.0.3", "files": []},
                }
                write_json(assets_path, {
                    "targets": targets, "libraries": libraries,
                    "packageFolders": {str(cache): {}},
                    "project": {"restore": {"packagesPath": str(cache), "projectPath": str(project),
                                            "frameworks": {consumer_tfm: {"projectReferences": {}}}}},
                })
                write_json(lock_path, {
                    "dependencies": {
                        lock_fw: {
                            identifier: {"type": "Direct", "resolved": version, "contentHash": digest,
                                         "dependencies": {"System.Memory": "[4.5.5, )"}}
                        }
                    }
                })
                inspection = {
                    "status": "package_contents_checked", "rid": rid, "version": version,
                    "framework": "net6.0", "frameworks": ["net6.0", "netstandard2.0"],
                    "abi_fingerprint": "fixture",
                    "packages": [{"package": "Foundation", "modules": ["Foundation"], "depends_on": [],
                                  "path": pkg.name, "sha256": sha256(pkg)}],
                }
                report = inspect_consumption(feed, inspection, assets_path, lock_path, cache, publish, project, framework=consumer_tfm)
                self.assertEqual("passed_asset_provenance_only", report["status"])
                self.assertEqual("netstandard2.0", report["package_framework"])
                self.assertEqual(consumer_tfm, report["consumer_framework"])
                self.assertTrue(report["deps_json"].startswith("not_applicable_for_"))
                # Arbitrary external packages are still rejected even on netstandard2.0/.NET Framework.
                bad_assets = read_json(assets_path)
                bad_assets["libraries"]["Newtonsoft.Json/13.0.3"] = {"type": "package", "sha512": "bad", "path": "x", "files": []}
                write_json(assets_path, bad_assets)
                with self.assertRaisesRegex(ValueError, "Unexpected external package"):
                    inspect_consumption(feed, inspection, assets_path, lock_path, cache, publish, project, framework=consumer_tfm)


if __name__ == "__main__":
    unittest.main()
