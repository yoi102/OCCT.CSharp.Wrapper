"""D185: a Visual Studio update may replace only what the frozen build never reads."""
from pathlib import Path
import copy
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]/'generator'))
from occtwrap.model import write_json, sha256
from occtwrap.provenance import fingerprint
from occtwrap.toolchain_migration import serviced_differences, verify_native_input_lock


def rows(**files):
    return {'files': [{'path': path, 'sha256': digest, 'size': 1} for path, digest in files.items()]}


class VsServicingUpdate(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        dotnet = {'dotnet.exe': 'old-host', 'sdk/10.0.402/dotnet.dll': 'sdk', 'sdk/11.0.100/dotnet.dll': 'other',
                  'shared/Microsoft.NETCore.App/10.0.13/coreclr.dll': 'clr', 'packs/Microsoft.NETCore.App.Ref/10.0.13/ref.dll': 'ref',
                  'packs/Microsoft.NETCore.App.Host.win-x64/10.0.13/apphost.exe': 'apphost'}
        identity = {'rid': 'win-x64', 'environment': {'INCLUDE': ['<sdk:windows_sdk>/Include'],
                                                      'LIB': ['<sdk:supplement>/um', '<sdk:windows_sdk>/Lib/1/um/x64']},
                    'tools': {'dotnet': {'sha256': 'old-host', 'version_output': '10.0.402'}, 'cxx': {'sha256': 'compiler'}, 'python': {'sha256': 'python'},
                              'sdk_roots': {'dotnet': rows(**dotnet), 'msvc': rows(**{'include/vector': 'v'}), 'supplement': rows(**{'um/GDI32.lib': 'g'}),
                                            'vc_auxiliary': rows(**{'lib/x64/VSCustomNativeHeapEtwProvider.lib': 'e'}),
                                            'windows_sdk': rows(**{'Include/windows.h': 'h', 'Lib/1/um/x64/kernel32.lib': 'k', 'bin/1/x64/ServicingCommon.dll': 's'})}}}
        self.previous = {'status': 'frozen', 'identity': identity, 'fingerprint': fingerprint(identity), 'source_inventory': {'fingerprint': 'source'}}
        self.current = copy.deepcopy(self.previous)
        self.current['native_input_migrations'] = ['migration.json']
        tools = self.current['identity']['tools']
        tools['dotnet']['sha256'] = 'new-host'
        del dotnet['sdk/11.0.100/dotnet.dll']
        tools['sdk_roots']['dotnet'] = rows(**{**dotnet, 'dotnet.exe': 'new-host', 'sdk/11.0.101/dotnet.dll': 'newer'})
        self.file('vc_auxiliary', 'lib/x64/VSCustomNativeHeapEtwProvider.lib', 'e2')
        self.file('windows_sdk', 'bin/1/x64/ServicingCommon.dll', 's2')
        self.file('windows_sdk', 'Lib/1/um/x64/Gdi32.Lib', 'g2')
        self.log = self.root/'link.log'
        self.log.write_text('link')
        self.proof = {'status': 'passed', 'scope': 'vs_servicing_update', 'resources': [{'identical': True}], 'links': [{'identical_except_time_stamps': True}],
                      'dotnet': {'sdk': '10.0.402', 'reference_pack': '10.0.13', 'build_exit_code': 0, 'run_exit_code': 0},
                      'logs': [{'path': str(self.log), 'sha256': sha256(self.log)}]}
        self.receipt = {}
        write_json(self.root/'previous.json', self.previous)

    def file(self, root, path, digest):
        files = self.current['identity']['tools']['sdk_roots'][root]['files']
        files[:] = [row for row in files if row['path'] != path] + ([{'path': path, 'sha256': digest, 'size': 1}] if digest else [])

    def check(self):
        self.current['fingerprint'] = fingerprint(self.current['identity'])
        current, proof = self.root/'current.json', self.root/'proof.json'
        write_json(current, self.current)
        write_json(proof, self.proof)
        write_json(self.root/'migration.json', {
            'schema_version': 1, 'kind': 'vs_servicing_update', 'status': 'qualified_for_native_input_reuse', 'bundled_runtime': '10.0.13',
            'previous_lock': 'previous.json', 'previous_lock_sha256': sha256(self.root/'previous.json'), 'current_lock_sha256': sha256(current),
            'previous_fingerprint': self.previous['fingerprint'], 'current_fingerprint': self.current['fingerprint'],
            'serviced_files': serviced_differences(self.previous, self.current), 'qualification': {'path': str(proof), 'sha256': sha256(proof)}, **self.receipt})
        return verify_native_input_lock(self.root, current, sha256(self.root/'previous.json'))

    def test_side_by_side_versions_and_helpers_keep_native_inputs_only(self):
        result = self.check()
        self.assertEqual('explicit_vs_servicing_update_verified_for_native_inputs', result['status'])
        self.assertEqual(('not_reusable', 4), (result['wrapper_outputs'], result['frozen_dotnet_files']))

    def test_anything_a_build_reads_is_rejected(self):
        tools = lambda: self.current['identity']['tools']
        mutations = {
            'frozen sdk': lambda: self.file('dotnet', 'sdk/10.0.402/dotnet.dll', 'x'),
            'frozen runtime removed': lambda: self.file('dotnet', 'shared/Microsoft.NETCore.App/10.0.13/coreclr.dll', None),
            'header': lambda: self.file('windows_sdk', 'Include/windows.h', 'x'),
            'linked library': lambda: self.file('windows_sdk', 'Lib/1/um/x64/kernel32.lib', 'x'),
            'library first on LIB': lambda: self.file('windows_sdk', 'Lib/1/um/x64/ole32.lib', 'x'),
            'library removed': lambda: self.file('windows_sdk', 'Lib/1/um/x64/kernel32.lib', None),
            'msvc': lambda: self.file('msvc', 'include/vector', 'x'),
            'compiler': lambda: tools().update(cxx={'sha256': 'x'}),
            'sdk version': lambda: tools()['dotnet'].update(version_output='10.0.405'),
            'environment': lambda: self.current['identity']['environment'].update(INCLUDE=['x']),
            'occt source': lambda: self.current.update(source_inventory={'fingerprint': 'x'}),
            'unlisted file': lambda: self.receipt.update(serviced_files={}),
            'relinked image': lambda: self.proof['links'][0].update(identical_except_time_stamps=False),
            'resource': lambda: self.proof.update(resources=[]),
            'reference pack': lambda: self.proof['dotnet'].update(reference_pack='10.0.16'),
            'log': lambda: self.proof['logs'][0].update(sha256='x'),
        }
        for name, mutate in mutations.items():
            with self.subTest(mutation=name):
                saved = copy.deepcopy((self.current, self.proof, self.receipt))
                mutate()
                with self.assertRaises(ValueError):
                    self.check()
                self.current, self.proof, self.receipt = saved


if __name__ == '__main__': unittest.main()
