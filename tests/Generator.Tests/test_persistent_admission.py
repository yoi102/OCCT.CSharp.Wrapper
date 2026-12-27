from pathlib import Path
from copy import deepcopy
import hashlib
import json
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'generator'))
from occtwrap.persistent_admission import qualify, PROTOCOL_SOURCES, checked, linked_projection
from occtwrap.persistent_templates import reject_unqualified_projections
from occtwrap.nested_records import lower, native_alias
from occtwrap.model import Record
from occtwrap.type_names import TypeNames


class PersistentAdmissionTests(unittest.TestCase):
    def test_construction_checks_include_nonprojected_native_base_vtable_slots(self):
        with tempfile.TemporaryDirectory() as directory:
            library = Path(directory) / 'native.dll'
            library.write_bytes(b'actual inventory fixture')
            proof = {'files': [{'path': str(library), 'sha256': hashlib.sha256(library.read_bytes()).hexdigest().upper(),
                                'toolkit': 'NativeFixture'}]}
            derived = {'name': 'Derived', 'qualified_name': 'Derived', 'abstract': False,
                       'bases': ['Root'], 'methods': [], 'default_constructible': True, 'copyable': True}
            root = {'name': 'Root', 'qualified_name': 'Root', 'abstract': True, 'bases': [], 'methods': [
                {'name': 'Read', 'signature': 'Root::Read()', 'kind': 'CXXMethodDecl', 'parameters': [],
                 'const': False, 'virtual_method': True, 'abstract': False, 'definition_available': False,
                 'native_symbol': 'missing-native-overrider'}]}
            with patch('occtwrap.native_symbols.functions', return_value={'functions': ['some-other-export']}):
                rows, report = linked_projection({'Derived': derived}, proof, native_bases={'Root': root})
            self.assertFalse(rows['Derived']['default_constructible'])
            self.assertEqual(['Root'], report['public_base_context'])
            self.assertIn('Root::Read()', rows['Derived']['construction_linkage_reason'])

    def test_compiler_qualified_nested_template_identity_is_not_qualified_twice(self):
        native = 'Outer<Actual>::Static'
        names = TypeNames([], [native, 'Outer<Actual>::Simple<int>'])
        self.assertEqual(native, names.resolve(native, 'Outer<Actual>::Simple<int>'))
        self.assertEqual('const opencascade::handle<' + native + '> &',
                         names.resolve('const opencascade::handle<' + native + '> &', 'Outer<Actual>::Simple<int>'))

    def test_concrete_name_protection_preserves_ordinary_lexical_alias_shadowing(self):
        names = TypeNames([{'name': 'Local::Item', 'type': 'Actual'}],
                          ['Item', 'Actual', 'Outer<Actual>::Static'])
        self.assertEqual('Actual', names.resolve('Item', 'Local'))

    def test_a_preparation_flag_cannot_admit_a_projection_without_requalification(self):
        row = {'qualified_name': 'Actual<T>', 'persistent_template': {'qualification': 'passed'}}
        with self.assertRaisesRegex(ValueError, 'qualification'):
            reject_unqualified_projections({'records': [row]})
        reject_unqualified_projections({'records': [row]}, {'Actual<T>': deepcopy(row)})
        changed = deepcopy(row)
        changed['persistent_template']['qualification'] = 'different'
        with self.assertRaisesRegex(ValueError, 'qualification'):
            reject_unqualified_projections({'records': [changed]}, {'Actual<T>': row})

    def test_missing_or_duplicate_subject_cannot_narrow_the_qualified_family(self):
        row = {'qualified_name': 'Actual<T>', 'persistent_template': {}}
        row['persistent_template']['family'] = 'persistent'
        for records in ([], [row, row]):
            with self.subTest(records=records), self.assertRaisesRegex(ValueError, 'family differs'):
                reject_unqualified_projections({'records': records}, {'Actual<T>': row})

    def test_protocol_drift_rejects_even_a_unchanged_successful_manifest(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            hashes = {}
            for name in PROTOCOL_SOURCES:
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(b'frozen protocol')
                hashes[name] = hashlib.sha256(path.read_bytes()).hexdigest().upper()
            manifest = root / 'manifest.json'
            manifest.write_text(json.dumps({'schema_version': 1, 'scope': 'persistent_generation_source_contract',
                                            'toolchain_fingerprint': 'actual-lock', 'protocol_sources': hashes}), encoding='utf-8')
            proof = {'path': str(manifest), 'sha256': hashlib.sha256(manifest.read_bytes()).hexdigest().upper()}
            (root / PROTOCOL_SOURCES[0]).write_bytes(b'changed protocol')
            with self.assertRaisesRegex(ValueError, 'protocol changed'):
                qualify(root, {'records': []}, {}, {'persistent_template_qualification': proof,
                                                   'production_toolchain': {'fingerprint': 'actual-lock'}})

    def test_top_level_persistent_specialization_has_its_own_alias_without_scalar_permission(self):
        row = Record('Actual', 'Actual<ns::Element>', 'Actual.hxx', 'OCAF', transient=True,
                     persistent_template={'family': 'persistent'})
        alias = native_alias(row)
        text = lower(['%{', '// OCCTWRAPPER_NESTED_NATIVE_ALIASES', '%}',
                      'class Actual<ns::Element>;', 'opencascade::handle<Actual<ns::Element>> value;'],
                     {row.qualified_name: row}, ['Actual.hxx'])
        self.assertIsNone(row.concrete_template)
        self.assertIn('using ' + alias + ' = ::Actual<ns::Element>;', text)
        self.assertIn('class ' + alias + ';', text)
        self.assertIn('opencascade::handle<' + alias + '> value;', text)
        self.assertNotIn('using ' + alias + ' = ::' + alias, text)


if __name__ == '__main__':
    unittest.main()
