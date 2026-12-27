from copy import deepcopy
from pathlib import Path
import sys
import unittest
import tempfile
import hashlib
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'generator'))
from occtwrap.owned_cstrings import classify, candidates, qualify
from occtwrap.policy import Policy
from occtwrap.model import Method, Parameter, Record, Field
from occtwrap.emit import _forward
from occtwrap.member_evidence import member, tag
from occtwrap.model import write_json, read_json, sha256
from occtwrap.collection_iterators import declaration


class OwnedCStringReturns(unittest.TestCase):
    def fixture(self):
        record = Record('Owner', 'Owner', 'Owner.hxx', 'Foundation', storage_complete=True,
                        storage_fields=[Field('name', 'TCollection_AsciiString', canonical_type='TCollection_AsciiString')],
                        methods=[Method('Name', 'CXXMethodDecl', 'const char *', [], 'Owner::Name() const',
                                        const=True, native_symbol='?Name', definition_available=True, linkage='visible_definition')])
        field = {'kind': 'MemberExpr', 'name': 'name', 'type': {'qualType': 'const TCollection_AsciiString'},
                 'inner': [{'kind': 'CXXThisExpr', 'type': {'qualType': 'const Owner *'}}]}
        call = {'kind': 'CXXMemberCallExpr', 'inner': [{'kind': 'MemberExpr', 'name': 'ToCString', 'inner': [field]}]}
        node = {'kind': 'CXXMethodDecl', 'inner': [{'kind': 'CompoundStmt', 'inner': [{'kind': 'ReturnStmt', 'inner': [call]}]}]}
        return record, node, call

    def test_all_returns_must_be_owned_strings_literals_or_actual_null_constants(self):
        record, node, call = self.fixture()
        original = deepcopy(node)
        proof = classify(node, record.json())
        self.assertEqual(['name'], proof['fields'])
        self.assertFalse(proof['nullable'])
        node['inner'][0]['inner'][0]['inner'] = [{'kind': 'ConditionalOperator', 'inner': [
            {'kind': 'CallExpr', 'name': 'original_condition_is_never_evaluated_by_the_generator'}, call,
            {'kind': 'ImplicitCastExpr', 'castKind': 'NullToPointer', 'inner': [{'kind': 'IntegerLiteral', 'value': '0'}]}]}]
        self.assertTrue(classify(node, record.json())['nullable'])
        node['inner'][0]['inner'].append({'kind': 'ReturnStmt', 'inner': [{'kind': 'DeclRefExpr', 'referencedDecl': {'kind': 'VarDecl', 'name': 'local'}}]})
        with self.assertRaises(ValueError): classify(node, record.json())
        self.assertEqual(['name'], classify(original, record.json())['fields'])

    def test_raw_fields_temporary_string_and_other_receivers_do_not_become_owning(self):
        for mutation in ('raw-field', 'reference-field', 'local', 'temporary', 'other-this', 'offset', 'different-getter', 'wide', 'nonzero-null-cast'):
            with self.subTest(mutation=mutation):
                record, node, call = self.fixture()
                field = call['inner'][0]['inner'][0]
                if mutation == 'raw-field': record.storage_fields[0].canonical_type = 'const char *'
                elif mutation == 'reference-field': record.storage_fields[0].canonical_type = 'TCollection_AsciiString &'
                elif mutation == 'local': field['inner'][0] = {'kind': 'DeclRefExpr', 'referencedDecl': {'kind': 'VarDecl'}}
                elif mutation == 'temporary': call['inner'][0]['inner'][0] = {'kind': 'CXXTemporaryObjectExpr', 'type': {'qualType': 'TCollection_AsciiString'}}
                elif mutation == 'other-this': field['inner'][0]['type']['qualType'] = 'DifferentOwner *'
                elif mutation == 'offset': call['kind'] = 'BinaryOperator'
                elif mutation == 'different-getter': call['inner'][0]['name'] = 'UnknownCString'
                elif mutation == 'wide': node['inner'][0]['inner'][0]['inner'] = [{'kind': 'StringLiteral', 'type': {'qualType': 'const wchar_t[2]'}}]
                elif mutation == 'nonzero-null-cast': node['inner'][0]['inner'][0]['inner'] = [{'kind': 'ImplicitCastExpr', 'castKind': 'NullToPointer', 'inner': [{'kind': 'IntegerLiteral', 'value': '1'}]}]
                with self.assertRaises(ValueError): classify(node, record.json())

    def test_owning_handle_field_requires_actual_operator_arrow_and_owning_storage(self):
        record, node, call = self.fixture()
        record.storage_fields[0].canonical_type = 'opencascade::handle<TCollection_HAsciiString>'
        field = call['inner'][0]['inner'][0]
        field['type'] = {'qualType': 'const opencascade::handle<TCollection_HAsciiString>'}
        arrow = {'kind': 'CXXOperatorCallExpr', 'inner': [
            {'kind': 'ImplicitCastExpr', 'inner': [{'kind': 'DeclRefExpr', 'referencedDecl': {'name': 'operator->'}}]}, field]}
        call['inner'][0]['inner'][0] = arrow
        self.assertEqual(['name'], classify(node, record.json())['fields'])
        arrow['inner'][0]['inner'][0]['referencedDecl']['name'] = 'get_unretained'
        with self.assertRaises(ValueError): classify(node, record.json())

    def test_original_operation_is_called_once_then_snapshot_is_copied(self):
        record, _, _ = self.fixture()
        config = {'exclude_types': [], 'rid': 'win-x64', 'type_policy': {'transient_root': 'Standard_Transient'}}
        policy = Policy(config, [record], [])
        self.assertIsNotNone(policy.method(record, record.methods[0]).reason)
        policy.owned_cstrings = {record.methods[0].signature: {'native_symbol': '?Name'}}
        binding = policy.method(record, record.methods[0])
        self.assertIsNone(binding.reason)
        self.assertEqual('OCCTBinding::NullableUtf8', binding.result)
        code = _forward(record, binding, [], 'NameSnapshot')
        self.assertEqual(1, code.count('self->Name()'))
        self.assertIn('CopyNullableCString', code)
        self.assertIsNotNone(policy.type_reason('OCCTBinding::NullableUtf8', parameter=True))
        features = '\n'.join(tag(member('Foundation', 'Owner', 'Owner', 'Owner::Name() const', 'native'),
                                 'Owner::NameSnapshot', [], binding.result, const=True))
        self.assertIn('[return: global::System.Diagnostics.CodeAnalysis.MaybeNull]', features)

    def test_nullable_result_typemap_checks_pending_before_decode_and_always_frees(self):
        text = (Path(__file__).resolve().parents[2] / 'generator/interfaces/common/Utf8.i').read_text(encoding='utf-8')
        start = text.index('%typemap(csout, excode=SWIGEXCODE) OCCTBinding::NullableUtf8')
        code = text[start:text.index('%typemap(in, canthrow=1) std::string', start)]
        self.assertLess(code.index('$excode'), code.index('Utf8Interop.Decode'))
        self.assertIn('IntPtr.Zero ? null!', code)
        self.assertIn('finally', code)
        self.assertIn('OCCT_FreeUtf8(pointer)', code)
        native = text[text.index('%typemap(out, canthrow=1) OCCTBinding::NullableUtf8'):start]
        self.assertIn('if ($1.isNull)', native)
        self.assertIn('$result = nullptr', native)
        self.assertIn('SWIG_CSharpOutOfMemoryException', native)

    def admission_fixture(self, root):
        record, node, _ = self.fixture()
        node.update(name='Name', mangledName='?Name', type={'qualType': 'const char *() const'})
        paths = {name: root / name for name in ('Owner.hxx', 'Owner.cxx', 'ast.jsons', 'diagnostics.log', 'command.json', 'clang.fixture')}
        paths['Owner.hxx'].write_text('const char* Owner::Name() const { return name.ToCString(); }')
        paths['Owner.cxx'].write_text('#include "Owner.hxx"')
        paths['ast.jsons'].write_text('fixture original AST identity')
        paths['diagnostics.log'].write_text('')
        paths['clang.fixture'].write_text('frozen compiler identity, never executed by this test')
        (root / 'FILES.cmake').write_text('set(OCCT_P_FILES Owner.hxx Owner.cxx)')
        command = [str(paths['clang.fixture']), '-std=c++17', '-fsyntax-only', '-fno-color-diagnostics',
                   '-Xclang', '-ast-dump=json', '-Xclang', '-ast-dump-filter=Owner', str(paths['Owner.cxx'])]
        write_json(paths['command.json'], {'command': command, 'exit_code': 0, 'diagnostic_bytes': 0,
                                           'source_sha256': sha256(paths['Owner.cxx'])})
        proof = lambda name: {'path': str(paths[name]), 'sha256': sha256(paths[name])}
        data = paths['Owner.hxx'].read_bytes()
        observation = {'owner': 'Owner', 'declaration': declaration(record.json()['methods'][0]), 'node': node,
                       'classification': classify(node, record.json()),
                       'source': {**proof('Owner.hxx'), 'begin': 0, 'end': len(data),
                                  'body_sha256': hashlib.sha256(data).hexdigest().upper()}}
        index = {'records': [record.json()], 'toolkit_flags': {'TK': ['-std=c++17']}}
        index['owned_cstring_returns'] = {'status': 'source_AST_return_category_observed_not_compiled_or_runtime_tested',
            'toolchain_fingerprint': 'frozen', 'candidate_declarations': {'Owner': {'?Name': observation['declaration']}},
            'batches': [{'subject': 'Owner', 'command': proof('command.json'), 'ast': proof('ast.jsons'),
                         'diagnostics': proof('diagnostics.log'), 'observations': [observation]}]}
        config = {'owned_cstring_returns': True, 'production_toolchain': {'fingerprint': 'frozen',
                    'identity': {'tools': {'clang': {'sha256': sha256(paths['clang.fixture'])}}}}}
        discovery = {'headers': [{'include': 'Owner.hxx', 'path': str(paths['Owner.hxx']),
                                  'sha256': sha256(paths['Owner.hxx']), 'package': 'P', 'toolkit': 'TK'}]}
        return index, discovery, config, paths

    def test_source_admission_recomputes_inventory_and_native_declaration(self):
        with tempfile.TemporaryDirectory() as directory, patch('occtwrap.owned_storage.qualify', return_value=[{'type': 'TCollection_AsciiString'}]):
            index, discovery, config, _ = self.admission_fixture(Path(directory))
            self.assertIn('Owner::Name() const', qualify(index, discovery, config))
            original = deepcopy(index)
            index['owned_cstring_returns']['batches'][0]['observations'][0]['node']['type']['qualType'] = 'const char *(int) const'
            index['owned_cstring_returns']['batches'][0]['observations'][0]['node']['inner'].insert(0,
                {'kind': 'ParmVarDecl', 'name': 'unreviewed', 'type': {'qualType': 'int'}})
            with self.assertRaises(ValueError): qualify(index, discovery, config)
            index = original
            index['records'][0]['methods'].append({**index['records'][0]['methods'][0], 'signature': 'Owner::NewGetter() const', 'native_symbol': '?NewGetter'})
            with self.assertRaises(ValueError): qualify(index, discovery, config)

    def test_rehashed_receipt_cannot_approve_different_compiler_flags_source_or_diagnostics(self):
        for mutation in ('flags', 'compiler', 'source', 'diagnostics', 'body'):
            with self.subTest(mutation=mutation), tempfile.TemporaryDirectory() as directory, patch('occtwrap.owned_storage.qualify', return_value=[{'type': 'TCollection_AsciiString'}]):
                index, discovery, config, paths = self.admission_fixture(Path(directory))
                batch = index['owned_cstring_returns']['batches'][0]
                if mutation == 'flags':
                    receipt = read_json(paths['command.json'])
                    receipt['command'].insert(1, '-DOTHER_NATIVE_PROFILE')
                    write_json(paths['command.json'], receipt)
                    batch['command']['sha256'] = sha256(paths['command.json'])
                elif mutation == 'compiler': paths['clang.fixture'].write_text('different compiler')
                elif mutation == 'source': paths['Owner.cxx'].write_text('different upstream source')
                elif mutation == 'diagnostics':
                    paths['diagnostics.log'].write_text('warning: unreviewed')
                    batch['diagnostics']['sha256'] = sha256(paths['diagnostics.log'])
                elif mutation == 'body': paths['Owner.hxx'].write_text('different body')
                with self.assertRaises(ValueError): qualify(index, discovery, config)


if __name__ == '__main__': unittest.main()
