"""NuGet package grouping scenarios. Synthetic inputs; never build, pack or runtime evidence."""
from pathlib import Path
import re
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "generator"))
from occtwrap.delivery import inspect_feed
from occtwrap.model import read_json, write_json
from occtwrap.packages import module_packages, package_layout
from occtwrap.packaging import prepare
from occtwrap.projects import author_projects
from test_delivery import pe_image
from test_meta_packages import CONTENT, VERSION, write_feed

REPOSITORY = Path(__file__).resolve().parents[2]


def modules():
    """Two grouped packages, one ungrouped module and the dependency-only sets."""
    return [{"name": "Foundation", "nuget_package": "Modeling", "toolkits": [], "depends_on": []},
            {"name": "Modeling", "toolkits": [], "depends_on": ["Foundation"]},
            {"name": "DataExchange", "toolkits": [], "depends_on": ["Modeling"]},
            {"name": "STEP", "nuget_package": "DataExchange", "toolkits": [], "depends_on": ["DataExchange", "Foundation"]},
            {"name": "Draw", "toolkits": [], "depends_on": ["STEP"]},
            {"name": "Essentials", "toolkits": [], "meta_package": True, "depends_on": ["Foundation", "Modeling", "DataExchange", "STEP"]},
            {"name": "All", "toolkits": [], "meta_package": True, "depends_on": ["Essentials", "Draw"]}]


def fixture():
    config = {"wrapper_version": VERSION, "modules": modules()}
    return config, {"modules": config["modules"][:5], "abi_fingerprint": "fixture-abi"}


class PackageGroups(unittest.TestCase):
    def test_package_dependencies_are_derived_from_member_module_dependencies(self):
        config, plan = fixture()
        layout = package_layout(config, plan)
        self.assertEqual(["Modeling", "DataExchange", "Draw", "Essentials", "All"], list(layout))
        self.assertEqual({"Modeling": ["Foundation", "Modeling"], "DataExchange": ["DataExchange", "STEP"], "Draw": ["Draw"],
                          "Essentials": ["Essentials"], "All": ["All"]}, {name: row["modules"] for name, row in layout.items()})
        # Dependencies inside one package disappear; several module edges to one package collapse.
        self.assertEqual({"Modeling": [], "DataExchange": ["Modeling"], "Draw": ["DataExchange"],
                          "Essentials": ["Modeling", "DataExchange"], "All": ["Draw", "Essentials"]},
                         {name: row["depends_on"] for name, row in layout.items()})
        self.assertEqual([False, False, False, True, True], [row["meta_package"] for row in layout.values()])
        self.assertEqual("DataExchange", module_packages(layout)["STEP"])
        self.assertEqual(layout, package_layout(config))

    def test_invalid_groupings_are_rejected(self):
        def changed(**fields):
            rows = modules()
            for name, values in fields.items():
                next(row for row in rows if row["name"] == name).update(values)
            return {"modules": rows}
        cases = (
            (changed(Draw={"nuget_package": "Tools"}), "named after one of its member modules: Tools"),
            (changed(Essentials={"nuget_package": "All"}), "cannot be grouped into another package: Essentials"),
            (changed(Draw={"nuget_package": "All"}), "cannot contain product modules: All"),
            (changed(Draw={"nuget_package": ""}), "Invalid NuGet package name for module: Draw"),
            # Modeling(package) -> DataExchange(package) through Foundation, while DataExchange already needs Modeling.
            (changed(Foundation={"depends_on": ["STEP"]}, STEP={"depends_on": ["DataExchange"]}), "Dependency cycle"),
        )
        for config, message in cases:
            with self.subTest(message=message), self.assertRaisesRegex(ValueError, message):
                package_layout(config)
        config, plan = fixture()
        with self.assertRaisesRegex(ValueError, "differ from the configuration: Unknown"):
            package_layout(config, {"modules": [*plan["modules"], {"name": "Unknown", "depends_on": []}]})
        with self.assertRaisesRegex(ValueError, "has no package: Draw -> STEP"):
            package_layout(config, {"modules": [row for row in plan["modules"] if row["name"] != "STEP"]})

    def test_production_profiles_ship_seven_product_packages_and_two_sets(self):
        expected = {"Modeling": {"Foundation", "Geometry", "Topology", "Modeling", "Mesh"}, "Visualization": {"Visualization", "MeshVS"},
                    "Rendering": {"Rendering", "D3DHost"}, "OCAF": {"OCAF", "TObj"},
                    "DataExchange": {"DataExchange", "STEP", "XDE", "IGES", "STL", "VRML", "OBJ", "PLY", "GLTF", "MeshExchange", "Cascade", "Express"},
                    "IVtk": {"IVtk"}, "Draw": {"Draw"}, "Essentials": {"Essentials"}, "All": {"All"}}
        for name in ("production.json", "production-gles.json"):
            with self.subTest(config=name):
                config = read_json(REPOSITORY / "generator/config" / name)
                layout = package_layout(config)
                present = {module["name"] for module in config["modules"]}
                self.assertEqual({package: members & present for package, members in expected.items()},
                                 {package: set(row["modules"]) for package, row in layout.items()})
                self.assertEqual(present, {module for row in layout.values() for module in row["modules"]})
                self.assertEqual([], layout["Modeling"]["depends_on"])
                self.assertEqual(["Modeling", "Visualization", "OCAF"], layout["DataExchange"]["depends_on"])
                self.assertEqual({"Modeling", "Visualization", "OCAF", "DataExchange", "Rendering"}, set(layout["Essentials"]["depends_on"]))
                self.assertEqual({"Essentials", "IVtk", "Draw"}, set(layout["All"]["depends_on"]))

    def test_only_the_lead_module_project_is_packable(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace = Path(directory)
            config, plan = fixture()
            author_projects(workspace, config, plan)
            project = lambda name: (workspace / f"managed/OCCT.Wrapper.{name}/OCCT.Wrapper.{name}.csproj").read_text(encoding="utf-8")
            for name in ("Foundation", "STEP"):
                self.assertIn("<IsPackable Condition=\"'$(WrapperProfile)' != 'Bootstrap'\">false</IsPackable>", project(name))
            for name in ("Modeling", "DataExchange", "Draw", "Essentials", "All"):
                self.assertNotIn("IsPackable", project(name))
            # Assemblies, references and friends stay per module.
            self.assertIn("<PackageId>OCCT.Wrapper.STEP</PackageId>", project("STEP"))
            self.assertIn('<InternalsVisibleTo Include="OCCT.Wrapper.STEP" />', project("Foundation"))
            invalid = {"modules": [dict(row, nuget_package="Tools") if row["name"] == "Draw" else row for row in config["modules"]]}
            with self.assertRaisesRegex(ValueError, "named after one of its member modules"):
                author_projects(workspace / "invalid", invalid)
            self.assertFalse((workspace / "invalid").exists())

    def test_one_nuspec_per_package_carries_every_member_assembly_bridge_and_manifest(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace = Path(directory)
            config, plan = fixture()
            config.update(source_lock="lock.json", install_root="install", resources=[])
            write_json(workspace / "lock.json", {"downloads": [{"id": "occt", "version": "8.0.1"}]})
            for module in plan["modules"]:
                name = "OCCT.Wrapper." + module["name"]
                bridge = workspace / "native/bin" / (name + ".Native.dll")
                bridge.parent.mkdir(parents=True, exist_ok=True)
                bridge.write_bytes(pe_image())
                assembly = workspace / "managed" / name / "bin/Release/net6.0" / (name + ".dll")
                assembly.parent.mkdir(parents=True)
                assembly.write_bytes(name.encode())
            output = workspace / "packaging"
            report = prepare(workspace, config, {"toolkit_owners": {}}, plan, workspace / "native", "win-x64", "Release", output)
            self.assertEqual(["Modeling", "DataExchange", "Draw", "Essentials", "All"], [row["package"] for row in report["packages"]])
            self.assertEqual(["managed/OCCT.Wrapper.Modeling/OCCT.Wrapper.Modeling.csproj", "managed/OCCT.Wrapper.DataExchange/OCCT.Wrapper.DataExchange.csproj"],
                             [row["project"] for row in report["packages"][:2]])
            self.assertEqual({"Foundation": "Modeling", "Modeling": "Modeling", "DataExchange": "DataExchange", "STEP": "DataExchange",
                              "Draw": "Draw", "Essentials": "Essentials", "All": "All"}, {row["module"]: row["package"] for row in report["modules"]})
            self.assertEqual({"Modeling.nuspec", "DataExchange.nuspec", "Draw.nuspec", "Essentials.nuspec", "All.nuspec"},
                             {path.name for path in output.glob("*.nuspec")})
            nuspec = (output / "DataExchange.nuspec").read_text(encoding="utf-8")
            targets = set(re.findall(r'target="([^"]+)"', nuspec))
            for target in ("lib/net6.0/OCCT.Wrapper.DataExchange.dll", "lib/net6.0/OCCT.Wrapper.STEP.dll",
                           "native/win-x64/OCCT.Wrapper.DataExchange.Native.dll", "native/win-x64/OCCT.Wrapper.STEP.Native.dll",
                           CONTENT + "occt/manifests/DataExchange.json", CONTENT + "occt/manifests/STEP.json",
                           "buildTransitive/OCCT.Wrapper.DataExchange.targets", "README.md", "icon.png"):
                self.assertIn(target, targets)
            self.assertFalse(any("Foundation" in target or "OCCT.Wrapper.Modeling" in target for target in targets))
            self.assertEqual(1, sum(target.startswith("buildTransitive/") for target in targets))
            self.assertEqual(["OCCT.Wrapper.Modeling"], re.findall(r'<dependency id="([^"]+)"', nuspec))
            self.assertIn("<id>OCCT.Wrapper.DataExchange</id>", nuspec)
            self.assertIn("<description>SWIG-generated OCCT DataExchange (DataExchange, STEP), .NET 6+ (net6.0; compatible with .NET 6, 7, 8, 9, 10, 11), win-x64.", nuspec)
            # The module manifest keeps the finer module graph for runtime ownership checks.
            self.assertEqual(["DataExchange", "Foundation"], read_json(output / "STEP.manifest.json")["depends_on"])
            self.assertEqual(sorted(["OCCT.Wrapper.Modeling", "OCCT.Wrapper.DataExchange"]),
                             sorted(re.findall(r'<dependency id="([^"]+)"', (output / "Essentials.nuspec").read_text(encoding="utf-8"))))

    def test_dual_tfm_nuspec_and_feed_inspection_cover_net6_and_netstandard20_with_netfx_targets(self):
        import zipfile
        with tempfile.TemporaryDirectory() as directory:
            workspace = Path(directory)
            config, plan = fixture()
            config.update(framework="net6.0", frameworks=["net6.0", "netstandard2.0"],
                          source_lock="lock.json", install_root="install", resources=[])
            write_json(workspace / "lock.json", {"downloads": [{"id": "occt", "version": "8.0.1"}]})
            (workspace / "packages/licenses").mkdir(parents=True)
            (workspace / "packages/README.md").write_text("readme", encoding="utf-8")
            (workspace / "packages/icon.png").write_bytes((REPOSITORY / "packages/icon.png").read_bytes())
            for notice in ("LICENSE_MIT.txt", "LICENSE_LGPL_21.txt", "OCCT_LGPL_EXCEPTION.txt", "THIRD-PARTY-NOTICES.md"):
                (workspace / "packages/licenses" / notice).write_text(notice, encoding="utf-8")
            for module in plan["modules"]:
                name = "OCCT.Wrapper." + module["name"]
                bridge = workspace / "native/bin" / (name + ".Native.dll")
                bridge.parent.mkdir(parents=True, exist_ok=True)
                bridge.write_bytes(pe_image())
                for fw in ("net6.0", "netstandard2.0"):
                    assembly = workspace / "managed" / name / "bin/Release" / fw / (name + ".dll")
                    assembly.parent.mkdir(parents=True)
                    assembly.write_bytes(f"{name}:{fw}".encode())
            output = workspace / "packaging"
            report = prepare(workspace, config, {"toolkit_owners": {}}, plan, workspace / "native", "win-x64", "Release", output)
            self.assertEqual(["net6.0", "netstandard2.0"], report["frameworks"])
            modeling_nuspec = (output / "Modeling.nuspec").read_text(encoding="utf-8")
            self.assertIn('<group targetFramework="net6.0"></group>', modeling_nuspec)
            self.assertIn('<group targetFramework="netstandard2.0"><dependency id="System.Memory" version="4.5.5" /></group>', modeling_nuspec)
            self.assertIn('include="any/any/occt/**/*"', modeling_nuspec)
            dx_nuspec = (output / "DataExchange.nuspec").read_text(encoding="utf-8")
            self.assertNotIn("System.Memory", dx_nuspec)
            targets_xml = (output / "OCCT.Wrapper.Modeling.targets").read_text(encoding="utf-8")
            self.assertIn("CheckOCCTNetFrameworkArchitecture", targets_xml)
            self.assertIn("CheckOCCTSingleRid", targets_xml)
            self.assertIn("../native/win-x64/**/*", targets_xml)
            self.assertIn("occt/native/%(RecursiveDir)%(Filename)%(Extension)", targets_xml)
            self.assertIn("../contentFiles/any/any/occt/**/*", targets_xml)
            # Pack synthetic nupkgs directly from the generated nuspec file entries and inspect the feed.
            feed = workspace / "feed"
            feed.mkdir()
            import xml.etree.ElementTree as ET
            ns = {"n": "http://schemas.microsoft.com/packaging/2013/05/nuspec.xsd"}
            for row in report["packages"]:
                spec_path = Path(row["nuspec"])
                spec = ET.fromstring(spec_path.read_text(encoding="utf-8"))
                nupkg = feed / f"OCCT.Wrapper.{row['package']}.{VERSION}.nupkg"
                with zipfile.ZipFile(nupkg, "w") as archive:
                    archive.writestr(f"OCCT.Wrapper.{row['package']}.nuspec", spec_path.read_bytes())
                    for file_node in spec.findall("n:files/n:file", ns):
                        archive.writestr(file_node.attrib["target"], Path(file_node.attrib["src"]).read_bytes())
            inspected = inspect_feed(feed, config, plan, "win-x64")
            self.assertEqual(["net6.0", "netstandard2.0"], inspected["frameworks"])
            foundation_manifest = read_json(output / "Foundation.manifest.json")
            managed_fws = {item["framework"] for item in foundation_manifest["files"] if item["kind"] == "managed"}
            self.assertEqual({"net6.0", "netstandard2.0"}, managed_fws)

    def test_feed_inspection_follows_the_package_layout_exactly(self):
        config, plan = fixture()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            write_feed(root / "complete", config, plan)
            self.assertEqual(5, len(list((root / "complete").glob("*.nupkg"))))
            inspection = inspect_feed(root / "complete", config, plan, "win-x64")
            rows = {row["package"]: row for row in inspection["packages"]}
            self.assertEqual(["DataExchange", "STEP"], rows["DataExchange"]["modules"])
            self.assertEqual(["Modeling"], rows["DataExchange"]["depends_on"])
            self.assertEqual({"OCCT.Wrapper.DataExchange.dll", "OCCT.Wrapper.STEP.dll",
                              "occt/native/OCCT.Wrapper.DataExchange.Native.dll", "occt/native/OCCT.Wrapper.STEP.Native.dll"},
                             {asset["runtime_path"] for asset in rows["DataExchange"]["assets"]})
            # Runtime ownership stays per module even though the files travel in one package.
            self.assertEqual("STEP", inspection["runtime_owners"]["occt/native/occt.wrapper.step.native.dll"])

            write_feed(root / "no-manifest", config, plan, omit_manifest=("STEP",))
            with self.assertRaisesRegex(ValueError, "missing a member module manifest: DataExchange: STEP"):
                inspect_feed(root / "no-manifest", config, plan, "win-x64")

            # A module that the layout ships inside Modeling cannot also appear as its own package.
            ungrouped = {**config, "modules": [{k: v for k, v in row.items() if k != "nuget_package"} if row["name"] == "Foundation" else row
                                                for row in config["modules"]]}
            write_feed(root / "ungrouped", ungrouped, plan)
            write_feed(root / "extra-package", config, plan)
            name = f"OCCT.Wrapper.Foundation.{VERSION}.nupkg"
            (root / "extra-package" / name).write_bytes((root / "ungrouped" / name).read_bytes())
            with self.assertRaisesRegex(ValueError, "Unexpected or duplicate package: OCCT.Wrapper.Foundation"):
                inspect_feed(root / "extra-package", config, plan, "win-x64")
            # The same modules split differently are a different package graph, not an equivalent feed.
            with self.assertRaisesRegex(ValueError, "dependencies differ from the exact module graph|Unexpected or duplicate package"):
                inspect_feed(root / "ungrouped", config, plan, "win-x64")

            stray = {"Draw": {"lib/net6.0/OCCT.Wrapper.STEP.dll": b"copied from another package"}}
            write_feed(root / "stray-assembly", config, plan, extra=stray)
            with self.assertRaisesRegex(ValueError, "Undeclared deployment assets: Draw"):
                inspect_feed(root / "stray-assembly", config, plan, "win-x64")

            write_feed(root / "module-deps", config, plan, dependencies={"DataExchange": ["Modeling", "Foundation"]})
            with self.assertRaisesRegex(ValueError, "dependencies differ from the exact module graph: DataExchange"):
                inspect_feed(root / "module-deps", config, plan, "win-x64")

            write_feed(root / "second-target", config, plan, extra={"Modeling": {"buildTransitive/OCCT.Wrapper.Foundation.targets": b"<Project />"}})
            with self.assertRaisesRegex(ValueError, "one resource-copy target named after the package: Modeling"):
                inspect_feed(root / "second-target", config, plan, "win-x64")


if __name__ == "__main__":
    unittest.main()
