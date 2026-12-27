from copy import deepcopy
from dataclasses import asdict
from pathlib import Path
from unittest.mock import patch
import json
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'generator'))
from occtwrap import exception_cstrings as strings
from occtwrap.model import Record, Method, read_json, write_json, sha256
from occtwrap.policy import Policy
from occtwrap.emit import _forward, binding_member
from occtwrap.member_evidence import tag


class ExceptionCStrings(unittest.TestCase):
    def fixture(self, root):
        records, nodes = [], []
        dynamic = strings.recipe()['dynamic_methods']
        for name in ('Standard_Failure', 'Standard_OutOfMemory'):
            header = root/(name+'.hxx')
            text = 'virtual const char* ExceptionType() const noexcept { return "'+name+'"; }'
            header.write_text(text)
            node = {'kind': 'CXXMethodDecl', 'name': 'ExceptionType', 'mangledName': 'type_name_'+name, 'virtual': True,
                'type': {'qualType': 'const char *() const noexcept'}, 'loc': {'file': str(header), 'offset': 20},
                'range': {'begin': {'offset': 0}, 'end': {'offset': len(text)-1, 'tokLen': 1}},
                'inner': [{'kind': 'CompoundStmt', 'inner': [{'kind': 'ReturnStmt', 'inner': [
                    {'kind': 'ImplicitCastExpr', 'inner': [{'kind': 'StringLiteral', 'value': '"'+name+'"',
                        'type': {'qualType': 'const char['+str(len(name)+1)+']'}}]}]}]}]}
            nodes.append(node)
            record = Record(name, name, header.name, 'Foundation', bases=['std::exception'] if name == 'Standard_Failure' else ['Standard_Failure'],
                methods=[Method('ExceptionType', 'CXXMethodDecl', 'const char *', [], name+'::ExceptionType() const',
                                const=True, virtual_method=True, native_symbol=node['mangledName'], definition_available=True)])
            row = record.json()
            row['methods'] += [deepcopy(d['method']) for d in dynamic if d['type'] == name]
            records.append(row)
        index = {'records': records, 'toolkit_flags': {'TKernel': ['-std=c++17']}}
        source = root/'source.cxx'
        source.write_text(strings.source_text(strings.family(index)))
        (root/'ast.json').write_text('\n'.join(json.dumps(n) for n in nodes))
        (root/'diagnostics.log').write_text('')
        (root/'clang').write_text('fixture compiler')
        command = [str(root/'clang'), '-std=c++17', '-fsyntax-only', '-fno-color-diagnostics', '-Xclang', '-ast-dump=json',
                   '-Xclang', '-ast-dump-filter=ExceptionType', str(source)]
        write_json(root/'command.json', {'command': command, 'exit_code': 0})
        headers = [{'include': r['header'], 'path': str(root/r['header']), 'sha256': sha256(root/r['header']), 'package': 'Standard'} for r in records]
        bundle = {'kind': 'complete_exception_virtual_type_name_literals', 'toolchain_fingerprint': 'fixture', 'headers': headers,
            'literals': strings.extract((root/'ast.json').read_text(), strings.family(index)), 'reviewed_diagnostics': [],
            **{key: {'path': str(root/file), 'sha256': sha256(root/file)} for key, file in
               [('ast','ast.json'), ('source','source.cxx'), ('command','command.json'), ('diagnostics','diagnostics.log')]}}
        index['exception_cstring_literals'] = bundle
        config = {'rid': 'win-x64', 'exception_cstring_returns': True, 'production_toolchain': {'fingerprint': 'fixture', 'identity': {'tools': {
            'clang': {'sha256': sha256(root/'clang')}}}}}
        return index, {'headers': headers}, config, nodes

    def test_all_original_virtual_and_dynamic_getters_are_qualified_without_rewriting_records(self):
        with tempfile.TemporaryDirectory() as directory:
            index, discovery, config, _ = self.fixture(Path(directory))
            original = deepcopy(index)
            with patch.object(strings, 'source_inputs', return_value=[]):
                contracts = strings.qualify(index, discovery, config, [{'type': r['qualified_name']} for r in index['records']])
            self.assertEqual(6, len(contracts))
            self.assertEqual(original, index)
            self.assertEqual('original_virtual_call', contracts[('Standard_Failure', 'Standard_Failure::what() const')]['dispatch'])
            self.assertEqual('original_instance_call', contracts[('Standard_Failure', 'Standard_Failure::GetMessageString() const')]['dispatch'])

    def test_ast_replay_rejects_dynamic_literal_side_effect_virtuality_and_missing_family_evidence(self):
        for mutation in ('dynamic', 'wrong-literal', 'side-effect', 'virtual', 'missing'):
            with self.subTest(mutation=mutation), tempfile.TemporaryDirectory() as directory:
                index, _, _, nodes = self.fixture(Path(directory))
                if mutation == 'dynamic': nodes[0]['inner'][0]['inner'][0]['inner'][0]['inner'][0]['kind'] = 'DeclRefExpr'
                elif mutation == 'wrong-literal': nodes[0]['inner'][0]['inner'][0]['inner'][0]['inner'][0]['value'] = '"Other"'
                elif mutation == 'side-effect': nodes[0]['inner'][0]['inner'].insert(0, {'kind': 'CallExpr'})
                elif mutation == 'virtual': nodes[0]['virtual'] = False
                else: nodes.pop()
                with self.assertRaises(ValueError):
                    strings.extract('\n'.join(json.dumps(n) for n in nodes), strings.family(index))

    def test_unmeasured_storage_unknown_overrides_and_compiler_evidence_drift_are_rejected(self):
        for mutation in ('storage', 'unknown-getter', 'symbol', 'command', 'AST-file', 'header', 'diagnostic'):
            with self.subTest(mutation=mutation), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                index, discovery, config, _ = self.fixture(root)
                storage = [{'type': r['qualified_name']} for r in index['records']]
                if mutation == 'storage': storage.pop()
                elif mutation == 'unknown-getter': index['records'][1]['methods'].append(asdict(Method('Buffer','CXXMethodDecl','const char *',[],'Standard_OutOfMemory::Buffer()')))
                elif mutation == 'symbol': index['records'][1]['methods'][-1]['native_symbol'] = 'other-what'
                elif mutation == 'command': index['toolkit_flags']['TKernel'].append('-Ddifferent_context')
                elif mutation == 'AST-file': (root/'ast.json').write_text('changed')
                elif mutation == 'header': (root/'Standard_Failure.hxx').write_text('changed')
                else: (root/'diagnostics.log').write_text('warning: different')
                with patch.object(strings, 'source_inputs', return_value=[]), self.assertRaises(ValueError):
                    strings.qualify(index, discovery, config, storage)

    def test_original_extent_implementations_and_discovery_hashes_are_required(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            recipe = strings.recipe()
            headers = [{'include': r['file'], 'path': str(root/r['file']), 'sha256': r['sha256']}
                       for r in recipe['sources'] if r['file'].endswith('.hxx')]
            hashes = {str(root/r['file']): r['sha256'] for r in recipe['sources']}
            with patch.object(strings, 'sha256', side_effect=lambda p: hashes[str(p)]):
                self.assertEqual(5, len(strings.source_inputs({'headers': headers})))
                hashes[str(root/'Standard_OutOfMemory.cxx')] = 'changed'
                with self.assertRaises(ValueError): strings.source_inputs({'headers': headers})

    def test_binding_copies_under_guard_and_preserves_original_virtual_call(self):
        config = {'exclude_types': [], 'type_policy': {'transient_root': 'Standard_Transient'}}
        owner = Record('Standard_Failure', 'Standard_Failure', 'Standard_Failure.hxx', 'Foundation')
        method = Method('what', 'CXXMethodDecl', 'const char *', [], 'Standard_Failure::what() const',
                        const=True, virtual_method=True, native_symbol='what_symbol')
        policy = Policy(config, [owner], [])
        self.assertIsNotNone(policy.method(owner, method).reason)
        policy.exception_storage_types = {'Standard_Failure'}
        policy.exception_cstrings = {('Standard_Failure', method.signature): {'native_symbol': 'what_symbol'}}
        binding = policy.method(owner, method)
        self.assertIsNone(binding.reason)
        self.assertEqual('std::string', binding.result)
        self.assertIn('CopyExceptionCString($self->what())', _forward(owner, binding, [], 'Probe'))
        self.assertNotIn('Standard_Failure::what()', _forward(owner, binding, [], 'Probe'))
        row = binding_member('Foundation', owner.name, owner.name, binding, 'native')
        self.assertIn('OCCT_EXCEPTION_AUTO_EXCEPTION', '\n'.join(tag(row, owner.name+'::Probe', [], binding.result)))
        policy.exception_storage_types = set()
        with self.assertRaises(ValueError): policy.method(owner, method)


if __name__ == '__main__': unittest.main()
