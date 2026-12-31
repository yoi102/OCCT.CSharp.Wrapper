"""Dependency-only package scenarios. Synthetic inputs; never build or runtime evidence."""
from pathlib import Path
import hashlib
import json
import re
import sys
import tempfile
import unittest
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "generator"))
from occtwrap.delivery import inspect_feed
from occtwrap.model import meta_packages, read_json, write_json
from occtwrap.packages import package_layout
from occtwrap.packaging import prepare
from occtwrap.projects import author_projects, emit_managed_plan
from test_delivery import pe_image


VERSION = "8.0.1-preview.2"
CONTENT = "contentFiles/any/net6.0/"
REPOSITORY = Path(__file__).resolve().parents[2]


def modules():
    return [{"name": "Foundation", "toolkits": [], "depends_on": []},
            {"name": "Draw", "toolkits": [], "depends_on": ["Foundation"]},
            {"name": "Essentials", "toolkits": [], "meta_package": True, "description": "Application set <fixture>",
             "depends_on": ["Foundation"]},
            {"name": "All", "toolkits": [], "meta_package": True, "depends_on": ["Essentials", "Draw"]}]


def digest(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest().upper()


def write_feed(feed: Path, config: dict, plan: dict, rid="win-x64", skip=(), payload_in=(), dependencies=None,
               omit_manifest=(), extra=None):
    """Packages shaped like packaging.prepare output.

    payload_in adds an undue assembly to a dependency-only module, omit_manifest
    drops a member manifest, extra adds raw entries to a package.
    """
    feed.mkdir()
    product = {module["name"] for module in plan["modules"]}
    configured = {module["name"]: module for module in config["modules"]}
    for package, row in package_layout(config, plan).items():
        if package in skip:
            continue
        identifier = "OCCT.Wrapper." + package
        depends_on = (dependencies or {}).get(package, row["depends_on"])
        graph = "".join(f'<dependency id="OCCT.Wrapper.{dependency}" version="[{VERSION}]" />' for dependency in depends_on)
        files = {identifier + ".nuspec": f'''<package xmlns="http://schemas.microsoft.com/packaging/2013/05/nuspec.xsd"><metadata>
<id>{identifier}</id><version>{VERSION}</version><description>fixture</description>
<license type="file">licenses/LICENSE_MIT.txt</license>
<icon>icon.png</icon>
<dependencies><group targetFramework="net6.0">{graph}</group></dependencies>
</metadata></package>'''.encode(),
                 "README.md": b"fixture only", "icon.png": b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x80\x00\x00\x00\x80",
                 "licenses/LICENSE_MIT.txt": b"fixture mit",
                 "licenses/LICENSE_LGPL_21.txt": b"fixture license",
                 "licenses/OCCT_LGPL_EXCEPTION.txt": b"fixture exception", "licenses/THIRD-PARTY-NOTICES.md": b"fixture notice",
                 f"buildTransitive/{identifier}.targets": b"<Project />"}
        for name in row["modules"]:
            assembly = "OCCT.Wrapper." + name
            manifest = {"schema_version": 1, "module": name, "version": VERSION, "rid": rid, "configuration": "Release",
                        "abi_fingerprint": plan["abi_fingerprint"], "depends_on": configured[name]["depends_on"], "files": [], "resources": []}
            payloads = []
            if name in product or name in payload_in:
                payloads.append(("managed", "lib/net6.0/" + assembly + ".dll", assembly + ".dll", (name + " managed").encode()))
            if name in product:
                payloads.append(("bridge", f"native/{rid}/" + assembly + ".Native.dll", "occt/native/" + assembly + ".Native.dll", (name + " bridge").encode()))
            for kind, pkg_path, runtime_path, value in payloads:
                files[pkg_path] = value
                manifest["files"].append({"kind": kind, "runtime_path": runtime_path, "sha256": digest(value)})
            if name not in omit_manifest:
                files[CONTENT + f"occt/manifests/{name}.json"] = json.dumps(manifest).encode()
        files.update((extra or {}).get(package, {}))
        with zipfile.ZipFile(feed / f"{identifier}.{VERSION}.nupkg", "w") as archive:
            for member, value in files.items():
                archive.writestr(member, value)


class MetaPackages(unittest.TestCase):
    def test_all_is_required_and_flagged_packages_cannot_own_native_inputs(self):
        config = {"modules": modules()}
        self.assertEqual(["All", "Essentials"], sorted(meta_packages(config)))
        legacy = {"modules": [{"name": "Foundation", "depends_on": []}, {"name": "All", "depends_on": ["Foundation"]}]}
        self.assertEqual(["All"], list(meta_packages(legacy)))
        with self.assertRaisesRegex(ValueError, "no All"):
            meta_packages({"modules": [module for module in modules() if module["name"] != "All"]})
        for field, value in (("toolkits", ["TKernel"]), ("packages", ["XCAFDoc"])):
            owning = modules()
            owning[2][field] = value
            with self.assertRaisesRegex(ValueError, "cannot own.*Essentials"):
                meta_packages({"modules": owning})

    def test_production_profiles_keep_all_as_essentials_plus_the_excluded_modules(self):
        for name, excluded in (("production.json", {"Draw", "IVtk"}), ("production-gles.json", {"Draw", "IVtk"})):
            with self.subTest(config=name):
                config = read_json(REPOSITORY / "generator/config" / name)
                by_name = {module["name"]: module for module in config["modules"]}
                meta = meta_packages(config)
                self.assertEqual({"All", "Essentials"}, set(meta))
                product = set(by_name) - set(meta)
                essentials = by_name["Essentials"]["depends_on"]
                self.assertEqual(len(essentials), len(set(essentials)))
                self.assertEqual(product - excluded, set(essentials))
                # A product module added later must be placed deliberately.
                self.assertEqual({"Essentials"} | excluded, set(by_name["All"]["depends_on"]))
                self.assertEqual(3, len(by_name["All"]["depends_on"]))
                self.assertFalse(any(set(by_name[module]["depends_on"]) & set(meta) for module in product))

    def test_authored_projects_and_generated_graph_treat_every_meta_package_alike(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace = Path(directory)
            config = {"modules": modules()}
            plan = {"modules": config["modules"][:2]}
            # A binding plan lists product modules only; meta projects still come from the configuration.
            written = author_projects(workspace, config, plan)
            self.assertIn(str(Path("managed/OCCT.Wrapper.Essentials/OCCT.Wrapper.Essentials.csproj")), written)
            project = lambda name: (workspace / f"managed/OCCT.Wrapper.{name}/OCCT.Wrapper.{name}.csproj").read_text(encoding="utf-8")
            for name in ("Essentials", "All"):
                self.assertIn("<IncludeBuildOutput>false</IncludeBuildOutput>", project(name))
            for name in ("Foundation", "Draw"):
                self.assertNotIn("IncludeBuildOutput", project(name))
            self.assertEqual(1, project("Essentials").count("<ProjectReference"))
            self.assertIn("OCCT.Wrapper.Foundation.csproj", project("Essentials"))
            self.assertEqual(2, project("All").count("<ProjectReference"))
            self.assertNotIn("OCCT.Wrapper.Foundation.csproj", project("All"))
            # Product assemblies keep the existing friend list; codeless projects grant none.
            for name in ("Essentials", "All", "Draw"):
                self.assertIn(f'<InternalsVisibleTo Include="OCCT.Wrapper.{name}" />', project("Foundation"))
            self.assertNotIn("InternalsVisibleTo", project("Essentials") + project("All"))
            self.assertIn('"OCCT.Wrapper.Essentials"', (workspace / "OCCT.CSharp.Wrapper.sln").read_text(encoding="utf-8"))
            emit_managed_plan(workspace / "generated/managed", config, plan)
            generated = lambda name: (workspace / f"generated/managed/{name}.props").read_text(encoding="utf-8")
            self.assertIn("OCCT.Wrapper.Foundation.csproj", generated("Essentials"))
            self.assertNotIn("OCCT.Wrapper.Draw.csproj", generated("Essentials"))
            self.assertEqual(2, generated("All").count("<ProjectReference"))
            self.assertNotIn("InternalsVisibleTo", generated("Essentials") + generated("All"))

    def test_package_preparation_gives_meta_packages_dependencies_and_no_assembly(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace = Path(directory)
            config = {"wrapper_version": VERSION, "source_lock": "lock.json", "install_root": "install", "resources": [], "modules": modules()}
            write_json(workspace / "lock.json", {"downloads": [{"id": "occt", "version": "8.0.1"}]})
            plan = {"modules": config["modules"][:2], "abi_fingerprint": "fixture-abi"}
            for module in plan["modules"]:
                name = "OCCT.Wrapper." + module["name"]
                bridge = workspace / "native/bin" / (name + ".Native.dll")
                bridge.parent.mkdir(parents=True, exist_ok=True)
                bridge.write_bytes(pe_image())
                assembly = workspace / "managed" / name / "bin/Release/net6.0" / (name + ".dll")
                assembly.parent.mkdir(parents=True)
                assembly.write_bytes(b"fixture managed")
            output = workspace / "packaging"
            report = prepare(workspace, config, {"toolkit_owners": {}}, plan, workspace / "native", "win-x64", "Release", output)
            self.assertEqual(["Foundation", "Draw", "Essentials", "All"], [row["module"] for row in report["modules"]])
            self.assertEqual(["Foundation", "Draw", "Essentials", "All"], [row["package"] for row in report["packages"]])
            for name, dependencies in (("Essentials", ["Foundation"]), ("All", ["Essentials", "Draw"])):
                manifest = read_json(output / f"{name}.manifest.json")
                self.assertEqual([], manifest["files"])
                self.assertEqual(dependencies, manifest["depends_on"])
                nuspec = (output / f"{name}.nuspec").read_text(encoding="utf-8")
                self.assertNotIn('target="lib/', nuspec)
                self.assertNotIn('target="native/', nuspec)
                self.assertNotIn('target="runtimes/', nuspec)
                # Package dependencies are derived per package; their order in the nuspec carries no meaning.
                self.assertEqual(sorted("OCCT.Wrapper." + dependency for dependency in dependencies),
                                 sorted(re.findall(r'<dependency id="([^"]+)" version="\[' + re.escape(VERSION) + r'\]" />', nuspec)))
                self.assertEqual(len(dependencies), nuspec.count("<dependency "))
            self.assertIn('target="lib/net6.0/OCCT.Wrapper.Foundation.dll"', (output / "Foundation.nuspec").read_text(encoding="utf-8"))
            # Configured text tells the two sets apart on a feed; modules keep the generated wording.
            self.assertIn("<description>Application set &lt;fixture&gt;, .NET 6+ (net6.0; compatible with .NET 6, 7, 8, 9, 10, 11), win-x64.", (output / "Essentials.nuspec").read_text(encoding="utf-8"))
            self.assertIn("<description>SWIG-generated OCCT All, .NET 6+ (net6.0; compatible with .NET 6, 7, 8, 9, 10, 11), win-x64.", (output / "All.nuspec").read_text(encoding="utf-8"))
            self.assertIn("<description>SWIG-generated OCCT Foundation, .NET 6+ (net6.0; compatible with .NET 6, 7, 8, 9, 10, 11), win-x64.", (output / "Foundation.nuspec").read_text(encoding="utf-8"))
            self.assertIn('<license type="file">licenses/LICENSE_MIT.txt</license>', (output / "Foundation.nuspec").read_text(encoding="utf-8"))
            self.assertIn("<icon>icon.png</icon>", (output / "Foundation.nuspec").read_text(encoding="utf-8"))
            self.assertIn("<projectUrl>https://github.com/yoi102/OCCT.CSharp.Wrapper</projectUrl>", (output / "Foundation.nuspec").read_text(encoding="utf-8"))
            self.assertIn('target="icon.png"', (output / "Foundation.nuspec").read_text(encoding="utf-8"))
            self.assertEqual("MIT", report["wrapper_license"])

    def test_wrapper_package_icon_is_valid_and_enforced(self):
        icon = (REPOSITORY / "packages/icon.png").read_bytes()
        self.assertTrue(icon.startswith(b"\x89PNG\r\n\x1a\n"))
        self.assertEqual(b"IHDR", icon[12:16])
        self.assertEqual((128, 128), (int.from_bytes(icon[16:20], "big"), int.from_bytes(icon[20:24], "big")))
        self.assertLessEqual(len(icon), 1024 * 1024)
        with tempfile.TemporaryDirectory() as directory:
            workspace = Path(directory)
            config = {"wrapper_version": VERSION, "source_lock": "lock.json", "install_root": "install", "resources": [], "modules": modules()}
            write_json(workspace / "lock.json", {"downloads": [{"id": "occt", "version": "8.0.1"}]})
            plan = {"modules": config["modules"][:2], "abi_fingerprint": "fixture-abi"}
            for module in plan["modules"]:
                name = "OCCT.Wrapper." + module["name"]
                bridge = workspace / "native/bin" / (name + ".Native.dll")
                bridge.parent.mkdir(parents=True, exist_ok=True)
                bridge.write_bytes(pe_image())
                assembly = workspace / "managed" / name / "bin/Release/net6.0" / (name + ".dll")
                assembly.parent.mkdir(parents=True)
                assembly.write_bytes(b"fixture managed")
            (workspace / "packages").mkdir(parents=True)
            (workspace / "packages/icon.png").write_bytes(b"not a png")
            with self.assertRaisesRegex(ValueError, "valid PNG"):
                prepare(workspace, config, {"toolkit_owners": {}}, plan, workspace / "native", "win-x64", "Release", workspace / "out-bad")
            (workspace / "packages/icon.png").write_bytes(b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x40\x00\x00\x00\x40")
            with self.assertRaisesRegex(ValueError, "128x128"):
                prepare(workspace, config, {"toolkit_owners": {}}, plan, workspace / "native", "win-x64", "Release", workspace / "out-dim")

            no_icon_tag = f'''<package xmlns="http://schemas.microsoft.com/packaging/2013/05/nuspec.xsd"><metadata>
<id>OCCT.Wrapper.Foundation</id><version>{VERSION}</version><description>fixture</description>
<license type="file">licenses/LICENSE_MIT.txt</license>
<dependencies><group targetFramework="net6.0"></group></dependencies>
</metadata></package>'''.encode()
            write_feed(workspace / "missing-icon-tag", config, plan, extra={"Foundation": {"OCCT.Wrapper.Foundation.nuspec": no_icon_tag}})
            with self.assertRaisesRegex(ValueError, "must declare <icon>icon.png</icon>"):
                inspect_feed(workspace / "missing-icon-tag", config, plan, "win-x64")

            write_feed(workspace / "bad-icon-bytes", config, plan, extra={"Foundation": {"icon.png": b"not-a-png"}})
            with self.assertRaisesRegex(ValueError, "icon.png must be a valid PNG"):
                inspect_feed(workspace / "bad-icon-bytes", config, plan, "win-x64")

    def test_wrapper_mit_license_is_consistent_and_enforced(self):
        root_mit = (REPOSITORY / "LICENSE").read_bytes()
        pkg_mit = (REPOSITORY / "packages/licenses/LICENSE_MIT.txt").read_bytes()
        self.assertEqual(root_mit, pkg_mit)
        self.assertIn(b"MIT License", root_mit)
        with tempfile.TemporaryDirectory() as directory:
            workspace = Path(directory)
            config = {"wrapper_version": VERSION, "source_lock": "lock.json", "install_root": "install", "resources": [], "modules": modules()}
            write_json(workspace / "lock.json", {"downloads": [{"id": "occt", "version": "8.0.1"}]})
            plan = {"modules": config["modules"][:2], "abi_fingerprint": "fixture-abi"}
            for module in plan["modules"]:
                name = "OCCT.Wrapper." + module["name"]
                bridge = workspace / "native/bin" / (name + ".Native.dll")
                bridge.parent.mkdir(parents=True, exist_ok=True)
                bridge.write_bytes(pe_image())
                assembly = workspace / "managed" / name / "bin/Release/net6.0" / (name + ".dll")
                assembly.parent.mkdir(parents=True)
                assembly.write_bytes(b"fixture managed")
            (workspace / "LICENSE").write_text("MIT A", encoding="utf-8")
            (workspace / "packages/licenses").mkdir(parents=True)
            (workspace / "packages/licenses/LICENSE_MIT.txt").write_text("MIT B", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "LICENSE_MIT.txt differs"):
                prepare(workspace, config, {"toolkit_owners": {}}, plan, workspace / "native", "win-x64", "Release", workspace / "out")

            # inspect_feed must reject packages missing the MIT license metadata.
            bad_nuspec = f'''<package xmlns="http://schemas.microsoft.com/packaging/2013/05/nuspec.xsd"><metadata>
<id>OCCT.Wrapper.Foundation</id><version>{VERSION}</version><description>fixture</description>
<dependencies><group targetFramework="net6.0"></group></dependencies>
</metadata></package>'''.encode()
            write_feed(workspace / "missing-lic-tag", config, plan, extra={"Foundation": {"OCCT.Wrapper.Foundation.nuspec": bad_nuspec}})
            with self.assertRaisesRegex(ValueError, "must declare <license"):
                inspect_feed(workspace / "missing-lic-tag", config, plan, "win-x64")

    def test_feed_inspection_requires_each_meta_package_and_keeps_it_dependency_only(self):
        config = {"wrapper_version": VERSION, "modules": modules()}
        plan = {"modules": config["modules"][:2], "abi_fingerprint": "fixture-abi"}
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            write_feed(root / "complete", config, plan)
            inspection = inspect_feed(root / "complete", config, plan, "win-x64")
            self.assertEqual(["All", "Draw", "Essentials", "Foundation"], [row["package"] for row in inspection["packages"]])
            self.assertEqual([], next(row for row in inspection["packages"] if row["package"] == "Essentials")["assets"])
            write_feed(root / "missing", config, plan, skip=("Essentials",))
            with self.assertRaisesRegex(ValueError, "complete package group: Essentials"):
                inspect_feed(root / "missing", config, plan, "win-x64")
            write_feed(root / "payload", config, plan, payload_in=("Essentials",))
            with self.assertRaisesRegex(ValueError, "Essentials must be a dependency-only package"):
                inspect_feed(root / "payload", config, plan, "win-x64")
            # All must reach the product modules through Essentials, exactly as configured.
            write_feed(root / "flattened", config, plan, dependencies={"All": ["Foundation", "Draw"]})
            with self.assertRaisesRegex(ValueError, "dependencies differ from the exact module graph: All"):
                inspect_feed(root / "flattened", config, plan, "win-x64")


if __name__ == "__main__":
    unittest.main()
