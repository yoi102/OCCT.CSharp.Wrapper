"""Prevent silent feature fallback, dependency drift and duplicate native owners."""
from pathlib import Path
import copy
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'generator'))
from occtwrap.model import read_json, write_json, sha256
from occtwrap.provenance import inventory
from occtwrap.occt_features import MODULES, FEATURE_DEPENDENCIES, resolve_build_profile, verify_configured_profile
from occtwrap.packaging import third_party_assets
from occtwrap.production import reuse_occt


class OcctFeatures(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.tool_lock = self.root / 'tools.json'
        write_json(self.tool_lock, {'tool': 'fixture'})
        self.descriptor = {'rid': 'win-x64', 'abi': {'crt': 'MultiThreadedDLL'}}
        self.config = {'modules': [{'name': 'GLTF', 'toolkits': ['TKDEGLTF']}], 'occt_build': {
            'modules': {name: name != 'Draw' for name in MODULES},
            'features': {name: name == 'USE_RAPIDJSON' for name in FEATURE_DEPENDENCIES},
            'third_party_lock': 'deps.json'}}
        self.install = self.root / 'install'
        (self.install / 'include/rapidjson').mkdir(parents=True)
        (self.install / 'include/rapidjson/rapidjson.h').write_text('fixture header')
        (self.install / 'license.txt').write_text('fixture license')
        archive = self.root / 'source.tar.gz'
        archive.write_bytes(b'fixture archive identity')
        self.dependency = {'id': 'rapidjson', 'version': '1.1.0', 'kind': 'header_only',
            'source': {'archive': str(archive), 'sha256': sha256(archive), 'url': 'https://example.test/pinned', 'commit': 'a'*40},
            'install_root': str(self.install), 'inventory': inventory(self.install),
            'cmake_paths': {'3RDPARTY_RAPIDJSON_INCLUDE_DIR': 'include'},
            'licenses': ['license.txt'], 'license_owners': ['GLTF'], 'native_assets': []}
        self.save()

    def save(self):
        write_json(self.root / 'deps.json', {'schema_version': 1, 'rid': 'win-x64', 'dependencies': [self.dependency]})

    def resolve(self):
        return resolve_build_profile(self.root, self.config, self.descriptor, self.tool_lock)

    def test_explicit_frozen_header_dependency_and_packaged_license(self):
        profile = self.resolve()
        self.assertIn('-DUSE_RAPIDJSON=ON', profile['cmake_options'])
        self.assertIn('-DBUILD_MODULE_Draw=OFF', profile['cmake_options'])
        self.assertIn(self.dependency['inventory']['fingerprint'], str(profile['identity']))
        assets, owners = {'GLTF': []}, {}
        licenses = third_party_assets(profile['dependencies'], assets, owners, 'win-x64')
        self.assertEqual([], assets['GLTF'])
        self.assertEqual('licenses/rapidjson/license.txt', licenses['GLTF'][0]['package_path'])

    def test_changed_header_or_archive_is_rejected(self):
        (self.install / 'include/rapidjson/rapidjson.h').write_text('changed header')
        with self.assertRaisesRegex(ValueError, 'installed files changed'):
            self.resolve()
        self.dependency['inventory'] = inventory(self.install)
        self.save()
        Path(self.dependency['source']['archive']).write_bytes(b'changed archive')
        with self.assertRaisesRegex(ValueError, 'archive identity'):
            self.resolve()

    def test_incomplete_or_unknown_switches_fail_instead_of_using_upstream_defaults(self):
        for mutate in (lambda values: values.pop('USE_OPENGL'),
                       lambda values: values.update(USE_TYPO=False),
                       lambda values: values.update(USE_TK='OFF')):
            with self.subTest(mutate=mutate):
                config = copy.deepcopy(self.config)
                mutate(config['occt_build']['features'])
                with self.assertRaisesRegex(ValueError, 'boolean'):
                    resolve_build_profile(self.root, config, self.descriptor, self.tool_lock)

    def test_required_dependency_and_selected_toolkit_cannot_be_silently_disabled(self):
        self.config['occt_build']['features']['USE_RAPIDJSON'] = False
        with self.assertRaisesRegex(ValueError, 'TKDEGLTF selected without'):
            self.resolve()
        self.config['occt_build']['features']['USE_RAPIDJSON'] = True
        self.config['occt_build']['modules']['Draw'] = True
        with self.assertRaisesRegex(ValueError, 'third-party set differs'):
            self.resolve()

    def test_feature_identity_changes_without_dependency_version_change(self):
        before = self.resolve()
        self.config['occt_build']['features']['USE_OPENGL'] = True
        self.assertNotEqual(before['fingerprint'], self.resolve()['fingerprint'])

    def test_dependency_paths_cannot_override_compiler_or_escape_install(self):
        for variable, relative in (('CMAKE_CXX_COMPILER', 'include'),
                                   ('3RDPARTY_RAPIDJSON_INCLUDE_DIR', '../elsewhere')):
            self.dependency['cmake_paths'] = {variable: relative}
            self.save()
            with self.assertRaises(ValueError):
                self.resolve()

    def test_actual_cmake_cache_cannot_silently_disable_feature_or_choose_other_headers(self):
        profile = self.resolve()
        cache = self.root / 'CMakeCache.txt'
        lines = [option[2:].replace('=', ':STRING=', 1) for option in profile['cmake_options']]
        cache.write_text('\n'.join(lines))
        verify_configured_profile(cache, profile)
        for changed in ('USE_RAPIDJSON:STRING=OFF', '3RDPARTY_RAPIDJSON_INCLUDE_DIR:PATH=C:/host/include'):
            cache.write_text('\n'.join(lines + [changed]))
            with self.assertRaisesRegex(ValueError, 'Configured OCCT input differs'):
                verify_configured_profile(cache, profile)

    def test_shared_dependency_requires_matching_abi_successful_command_and_unique_owner(self):
        binary = self.install / 'runtime.dll'
        binary.write_bytes(b'fixture binary')
        command = self.root / 'command.json'
        write_json(command, {'exit_code': 0})
        self.dependency.update(kind='shared', inventory=inventory(self.install),
                              native_assets=[{'path': 'runtime.dll', 'owner': 'GLTF'}],
                              build={'abi': self.descriptor['abi'], 'tool_lock_sha256': sha256(self.tool_lock),
                                     'status': 'built_installed', 'commands': [{'path': str(command), 'sha256': sha256(command)}]})
        self.save()
        profile = self.resolve()
        with self.assertRaisesRegex(ValueError, 'Duplicate'):
            third_party_assets(profile['dependencies'], {'GLTF': []}, {'RUNTIME.DLL': 'Other'}, 'win-x64')
        self.dependency['build']['abi'] = {'crt': 'MultiThreadedDebugDLL'}
        self.save()
        with self.assertRaisesRegex(ValueError, 'ABI/build identity differs'):
            self.resolve()
        self.dependency['build']['abi'] = self.descriptor['abi']
        self.save()
        write_json(command, {'exit_code': 1})
        with self.assertRaisesRegex(ValueError, 'build evidence changed'):
            self.resolve()

    def test_changed_dependency_rejects_upstream_reuse_before_copying(self):
        run = self.root / 'previous'
        write_json(run / 'occt-install-inventory.json', {
            'status': 'built_installed_and_inventory_captured', 'feature_fingerprint': 'old'})
        with self.assertRaisesRegex(ValueError, 'feature/dependency identity differs'):
            reuse_occt(run, self.tool_lock, [], self.root / 'copy', self.root / 'new', 'new')
        self.assertFalse((self.root / 'copy').exists())

    def test_runtime_qualification_is_hash_bound_and_must_have_passed(self):
        report = self.root / 'runtime.json'
        write_json(report, {'status': 'passed'})
        self.dependency['qualifications'] = [{'path': str(report), 'sha256': sha256(report)}]
        self.save()
        self.resolve()
        write_json(report, {'status': 'failed'})
        with self.assertRaisesRegex(ValueError, 'runtime qualification changed'):
            self.resolve()
        self.dependency['qualifications'][0]['sha256'] = sha256(report)
        self.save()
        with self.assertRaisesRegex(ValueError, 'did not pass'):
            self.resolve()

    def test_gles_search_paths_allow_only_its_two_real_import_libraries(self):
        self.config['modules'][0]['toolkits'] = ['TKOpenGles']
        self.config['occt_build']['features'].update(USE_RAPIDJSON=False, USE_GLES2=True)
        self.dependency['id'] = 'gles2'
        self.dependency['cmake_paths'] = {'3RDPARTY_GLES2_LIBRARY_DIR_libEGL': 'include',
                                         '3RDPARTY_GLES2_DLL_DIR_libGLESv2': 'include'}
        self.save()
        self.resolve()
        self.dependency['cmake_paths'] = {'3RDPARTY_GLES2_LIBRARY_DIR_ArbitraryHostLibrary': 'include'}
        self.save()
        with self.assertRaisesRegex(ValueError, 'Unsupported dependency CMake path'):
            self.resolve()

    def test_additional_toolkit_selection_cannot_add_unowned_or_duplicate_targets(self):
        for values in (['TKHostOnly'], ['TKDEGLTF', 'TKDEGLTF'], ['TKDEGLTF;TKOther']):
            self.config['occt_build']['additional_toolkits'] = values
            with self.subTest(values=values), self.assertRaisesRegex(ValueError, 'unique selected target names'):
                self.resolve()

    def test_additional_target_cache_is_a_set_of_names_not_a_filesystem_path(self):
        cache = self.root / 'CMakeCache.txt'
        expected = {'cmake_options': ['-DBUILD_ADDITIONAL_TOOLKITS=TKDraw TKOpenGlesTest']}
        cache.write_text('BUILD_ADDITIONAL_TOOLKITS:STRING=TKOpenGlesTest;TKDraw\n')
        verify_configured_profile(cache, expected)
        cache.write_text('BUILD_ADDITIONAL_TOOLKITS:STRING=TKDraw\n')
        with self.assertRaisesRegex(ValueError, 'Configured OCCT input differs'):
            verify_configured_profile(cache, expected)

    def test_transitive_runtime_dependencies_are_explicit_reachable_and_acyclic(self):
        supplement = copy.deepcopy(self.dependency)
        supplement.update(id='support',cmake_paths={})
        self.dependency['depends_on']=['support']
        path=self.root/'deps.json'
        write_json(path,{'schema_version':1,'rid':'win-x64','dependencies':[self.dependency,supplement]})
        self.assertEqual(2,len(self.resolve()['dependencies']))
        supplement['depends_on']=['rapidjson']
        write_json(path,{'schema_version':1,'rid':'win-x64','dependencies':[self.dependency,supplement]})
        with self.assertRaisesRegex(ValueError,'Dependency cycle'):
            self.resolve()
        supplement.pop('depends_on')
        self.dependency.pop('depends_on')
        write_json(path,{'schema_version':1,'rid':'win-x64','dependencies':[self.dependency,supplement]})
        with self.assertRaisesRegex(ValueError,'third-party set differs'):
            self.resolve()

    def test_existing_include_directory_without_required_header_is_rejected_before_cmake(self):
        self.dependency['cmake_paths']['3RDPARTY_RAPIDJSON_INCLUDE_DIR']='.'
        self.save()
        with self.assertRaisesRegex(ValueError,'lacks its required header'):
            self.resolve()


if __name__ == '__main__':
    unittest.main()
