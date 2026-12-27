"""An in-place SDK repair may only add files back to the frozen dotnet root."""
from pathlib import Path
import copy
import hashlib
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]/'generator'))
from occtwrap.model import write_json, sha256
from occtwrap.provenance import fingerprint
from occtwrap.toolchain_migration import verify_native_input_lock


class DotnetSdkRepair(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        files = [{'path': 'dnx.cmd', 'sha256': 'launcher', 'size': 1}, {'path': 'dotnet.exe', 'sha256': 'host', 'size': 1},
                 {'path': 'packs/Ref/10.0.13/analyzers/a.dll', 'sha256': 'a', 'size': 1}]
        identity = {'rid': 'win-x64', 'environment': {'INCLUDE': ['sdk']},
                    'tools': {'dotnet': {'sha256': 'host', 'version_output': '10.0.402'}, 'cxx': {'sha256': 'compiler'},
                              'python': {'sha256': 'python'},
                              'sdk_roots': {'dotnet': {'fingerprint': 'old', 'files': files}, 'msvc': {'fingerprint': 'msvc'}}}}
        self.previous = {'status': 'frozen', 'identity': identity, 'fingerprint': fingerprint(identity),
                         'source_inventory': {'fingerprint': 'source'}}
        self.current = copy.deepcopy(self.previous)
        self.current['identity']['tools']['sdk_roots']['dotnet']['files'].append(
            {'path': 'packs/Ref/10.0.13/ref/net10.0/System.Runtime.dll', 'sha256': 'r', 'size': 1})
        self.current['identity']['tools']['sdk_roots']['dotnet']['fingerprint'] = 'new'
        self.current['native_input_migrations'] = ['migration.json']
        self.installer = self.root/'installer.exe'
        self.installer.write_bytes(b'official installer')
        self.log = self.root/'repair.log'
        self.log.write_text('repair')
        self.qualification = {'status': 'passed', 'scope': 'dotnet_sdk_repair', 'sdk_version': '10.0.402',
                              'installer': {'path': str(self.installer), 'sha512': hashlib.sha512(b'official installer').hexdigest(),
                                            'official_sha512': hashlib.sha512(b'official installer').hexdigest()},
                              'logs': [{'path': str(self.log), 'sha256': sha256(self.log)}],
                              'probe': {'exit_code': 0, 'targeting_pack_root': 'frozen_sdk_packs'}}
        self.changed = []
        write_json(self.root/'previous.json', self.previous)

    def check(self):
        self.current['fingerprint'] = fingerprint(self.current['identity'])
        current = self.root/'current.json'
        write_json(current, self.current)
        proof = self.root/'qualification.json'
        write_json(proof, self.qualification)
        write_json(self.root/'migration.json', {
            'schema_version': 1, 'kind': 'dotnet_sdk_repair', 'status': 'qualified_for_native_input_reuse',
            'previous_lock': 'previous.json', 'previous_lock_sha256': sha256(self.root/'previous.json'),
            'current_lock_sha256': sha256(current), 'previous_fingerprint': self.previous['fingerprint'],
            'current_fingerprint': self.current['fingerprint'], 'added_files': 1, 'changed_files': self.changed,
            'qualification': {'path': str(proof), 'sha256': sha256(proof)}})
        return verify_native_input_lock(self.root, current, sha256(self.root/'previous.json'))

    def test_additive_repair_keeps_native_inputs_but_not_wrapper_outputs(self):
        result = self.check()
        self.assertEqual('explicit_dotnet_sdk_repair_verified_for_native_inputs', result['status'])
        self.assertEqual(('not_reusable', 1), (result['wrapper_outputs'], result['added_dotnet_files']))

    def test_changed_removed_or_foreign_identity_changes_are_rejected(self):
        mutations = {
            'changed-file': lambda c: c['identity']['tools']['sdk_roots']['dotnet']['files'][2].update(sha256='other'),
            'removed-file': lambda c: c['identity']['tools']['sdk_roots']['dotnet']['files'].pop(2),
            'unlisted-launcher': lambda c: c['identity']['tools']['sdk_roots']['dotnet']['files'][0].update(sha256='new'),
            'host': lambda c: c['identity']['tools']['dotnet'].update(sha256='new-host'),
            'compiler': lambda c: c['identity']['tools'].update(cxx={'sha256': 'new-compiler'}),
            'msvc-root': lambda c: c['identity']['tools']['sdk_roots']['msvc'].update(fingerprint='new'),
            'environment': lambda c: c['identity'].update(environment={'INCLUDE': ['other']}),
            'source': lambda c: c.update(source_inventory={'fingerprint': 'other'}),
        }
        for name, mutate in mutations.items():
            with self.subTest(mutation=name):
                saved = copy.deepcopy(self.current)
                mutate(self.current)
                with self.assertRaises(ValueError):
                    self.check()
                self.current = saved

    def test_only_receipt_listed_dnx_launcher_replacement_is_accepted(self):
        self.current['identity']['tools']['sdk_roots']['dotnet']['files'][0]['sha256'] = 'new-launcher'
        self.changed = [{'path': 'dnx.cmd', 'previous_sha256': 'launcher', 'current_sha256': 'new-launcher'}]
        self.assertEqual(['dnx.cmd'], self.check()['replaced_dnx_launchers'])

    def test_installer_logs_and_probe_must_match(self):
        for name in ('installer', 'official', 'log', 'probe', 'scope'):
            with self.subTest(mutation=name):
                saved = copy.deepcopy(self.qualification)
                if name == 'installer': self.installer.write_bytes(b'other')
                elif name == 'official': self.qualification['installer']['official_sha512'] = '0'*128
                elif name == 'log': self.log.write_text('changed')
                elif name == 'probe': self.qualification['probe']['targeting_pack_root'] = 'private'
                elif name == 'scope': self.qualification['scope'] = 'python_runtime_migration'
                with self.assertRaises(ValueError):
                    self.check()
                self.qualification = saved
                self.installer.write_bytes(b'official installer')
                self.log.write_text('repair')
                self.qualification['logs'] = [{'path': str(self.log), 'sha256': sha256(self.log)}]


if __name__ == '__main__': unittest.main()
