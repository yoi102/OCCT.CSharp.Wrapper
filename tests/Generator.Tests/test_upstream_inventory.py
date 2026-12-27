"""The full-source denominator must not shrink to the configured subset."""
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "generator"))
from occtwrap.source import toolkit_inventory, discover
from occtwrap.projects import emit_native_plan


class UpstreamInventory(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / "adm").mkdir()
        (self.root / "adm/MODULES").write_text("Core TKCore\nDraw DRAWEXE\n", encoding="utf-8")
        self.add_toolkit("Core", "TKCore", "Point")
        self.add_toolkit("Core", "TKUnlisted", "Extra")
        self.add_toolkit("Draw", "DRAWEXE", None, executable=True)
        self.config = {"modules": [{"name": "Core", "toolkits": ["TKCore"]}]}

    def add_toolkit(self, module, name, package, executable=False):
        directory = self.root / "src" / module / name
        directory.mkdir(parents=True)
        (directory / "PACKAGES.cmake").write_text(
            f"set(OCCT_{name}_LIST_OF_PACKAGES\n {package or ''}\n)\n", encoding="utf-8")
        (directory / "CMakeLists.txt").write_text(
            "set(EXECUTABLE_PROJECT ON)\n" if executable else f"project({name})\n", encoding="utf-8")
        (directory / 'EXTERNLIB.cmake').write_text(f'set(OCCT_{name}_EXTERNAL_LIBS\n)\n', encoding='utf-8')
        if package:
            (directory / package).mkdir()
            (directory / package / "FILES.cmake").write_text(
                f"set(OCCT_{package}_FILES\n {package}.hxx\n {package}.cxx\n)\n", encoding="utf-8")
            (directory / package / (package + '.hxx')).write_text('struct ' + package + ' {};\n', encoding='utf-8')
        return directory

    def discovery_config(self):
        return {**self.config, 'source_root': '.', 'header_suffix': '.hxx', 'exclude_headers': [],
                'modules': [{**module, 'depends_on': []} for module in self.config['modules']]}

    def test_alternate_backend_discovery_uses_shared_headers_and_selected_toolkit(self):
        alternate = self.add_toolkit('Core', 'TKAlternate', None)
        (alternate / 'PACKAGES.cmake').write_text('set(OCCT_TKAlternate_LIST_OF_PACKAGES ../TKCore/Point)\n')
        self.config['modules'][0]['toolkits'] = ['TKAlternate']
        report = discover(self.root, self.discovery_config(), self.root / 'discovery.json')
        self.assertEqual(1, len(report['headers']))
        self.assertEqual('Point', report['headers'][0]['package'])
        self.assertEqual('TKAlternate', report['headers'][0]['toolkit'])
        self.assertEqual(str((self.root/'src/Core/TKCore/Point/Point.hxx').resolve()), report['headers'][0]['path'])
        self.config['modules'][0]['toolkits'].append('TKCore')
        with self.assertRaisesRegex(ValueError, 'Ambiguous flattened header'):
            discover(self.root, self.discovery_config(), self.root / 'invalid-discovery.json')

    def test_executable_keeps_runtime_dependencies_without_becoming_a_link_library(self):
        self.config['modules'].append({'name': 'Draw', 'toolkits': ['DRAWEXE']})
        (self.root/'src/Draw/DRAWEXE/EXTERNLIB.cmake').write_text('set(OCCT_DRAWEXE_EXTERNAL_LIBS TKCore)\n')
        report = discover(self.root, self.discovery_config(), self.root / 'discovery.json')
        self.assertEqual('executable', report['toolkit_kinds']['DRAWEXE'])
        draw = next(module for module in report['modules'] if module['name'] == 'Draw')
        self.assertEqual(['Core'], draw['depends_on'])
        plan = {'modules': [{'name': 'Draw', 'toolkits': ['DRAWEXE', 'TKCore']}]}
        target = self.root/'native-plan.cmake'
        emit_native_plan(target, plan, report)
        text = target.read_text()
        self.assertNotIn('"DRAWEXE"', text)
        self.assertIn('"TKCore"', text)

    def test_backend_header_is_retained_as_inactive_and_is_indexed_in_its_actual_profile(self):
        config=self.discovery_config()
        config['header_feature_requirements']={'Point.hxx':{'USE_GLES2':True}}
        config['occt_build']={'features':{'USE_GLES2':False}}
        desktop=discover(self.root,config,self.root/'desktop.json')
        self.assertEqual([],desktop['headers'])
        self.assertEqual('Point.hxx',desktop['inactive_headers'][0]['include'])
        self.assertEqual({'USE_GLES2':True},desktop['inactive_headers'][0]['required_features'])
        self.assertEqual([],desktop['excluded_headers'])
        config['occt_build']['features']['USE_GLES2']=True
        gles=discover(self.root,config,self.root/'gles.json')
        self.assertEqual(1,len(gles['headers']))
        self.assertEqual(desktop['inactive_headers'][0]['sha256'],gles['headers'][0]['sha256'])
        self.assertEqual([],gles['inactive_headers'])

    def test_unlisted_source_toolkit_and_executable_remain_in_denominator(self):
        report = toolkit_inventory(self.root, self.config)
        self.assertEqual(3, report["toolkit_count"])
        self.assertEqual(["TKUnlisted"], report["source_only_toolkits"])
        self.assertEqual(["DRAWEXE", "TKUnlisted"], report["missing_toolkits"])
        self.assertEqual("executable", report["toolkits"][0]["kind"])
        self.assertEqual("selection_incomplete", report["status"])

    def test_complete_selection_never_claims_generated_or_runtime_passed(self):
        self.config["modules"][0]["toolkits"] += ["TKUnlisted", "DRAWEXE"]
        report = toolkit_inventory(self.root, self.config)
        self.assertEqual("selection_complete", report["status"])
        self.assertTrue(all(row["runtime"] == "not_measured" and row["generation"] == "not_measured"
                            for row in report["toolkits"]))

    def test_shared_backend_package_uses_canonical_package_variable(self):
        alternate = self.add_toolkit("Core", "TKAlternate", None)
        (alternate / "PACKAGES.cmake").write_text(
            "set(OCCT_TKAlternate_LIST_OF_PACKAGES ../TKCore/Point)\n", encoding="utf-8")
        row = next(row for row in toolkit_inventory(self.root, self.config)["toolkits"]
                   if row["toolkit"] == "TKAlternate")
        self.assertEqual(1, row["header_count"])
        self.assertTrue(row["packages"][0]["shared_source"])
        self.assertEqual("Point", row["packages"][0]["name"])

    def test_duplicate_owner_fails(self):
        self.config["modules"].append({"name": "Other", "toolkits": ["TKCore"]})
        with self.assertRaisesRegex(ValueError, "Duplicate toolkit owner"):
            toolkit_inventory(self.root, self.config)

    def test_unknown_selected_toolkit_fails(self):
        self.config["modules"][0]["toolkits"].append("TKTypo")
        with self.assertRaisesRegex(ValueError, "absent"):
            toolkit_inventory(self.root, self.config)

    def test_declared_upstream_toolkit_cannot_disappear(self):
        (self.root / "adm/MODULES").write_text("Core TKMissing\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "absent toolkits"):
            toolkit_inventory(self.root, self.config)

    def test_duplicate_upstream_declaration_fails(self):
        (self.root / "adm/MODULES").write_text("Core TKCore\nOther TKCore\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Duplicate upstream"):
            toolkit_inventory(self.root, self.config)


if __name__ == "__main__":
    unittest.main()
