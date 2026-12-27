"""Source admission for exact-type predicates and exception origin. No compiler or runtime evidence."""
from pathlib import Path
from types import SimpleNamespace
import shutil
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'generator'))
from occtwrap import exception_origin, native_type_queries
from occtwrap.model import Method, Record, read_json, sha256

CONFIG = read_json(ROOT / 'generator/config/production.json')
STANDARD = ROOT / CONFIG['source_root'] / 'src/FoundationClasses/TKernel/Standard'


def header(directory: Path, name: str) -> dict:
    return {'include': name, 'path': str(directory / name), 'sha256': sha256(directory / name), 'package': 'Standard'}


@unittest.skipUnless(STANDARD.is_dir(), 'frozen OCCT source is not present')
class ExactNativeTypeQueries(unittest.TestCase):
    def inputs(self, directory=STANDARD):
        records = {'Standard_Transient': Record('Standard_Transient', 'Standard_Transient', 'Standard_Transient.hxx', 'Foundation', transient=True),
                   'Geom_Curve': Record('Geom_Curve', 'Geom_Curve', 'Geom_Curve.hxx', 'Geometry', transient=True),
                   'gp_Pnt': Record('gp_Pnt', 'gp_Pnt', 'gp_Pnt.hxx', 'Foundation')}
        accepted = {name: [SimpleNamespace(name='Method')] for name in records}
        return SimpleNamespace(records=records), {'headers': [header(directory, 'Standard_Transient.hxx')]}, accepted

    def test_disabled_category_emits_no_contract(self):
        policy, discovery, accepted = self.inputs()
        self.assertIsNone(native_type_queries.qualify(policy, discovery, {}, accepted))

    def test_every_admitted_handle_type_gets_one_predicate_and_values_get_none(self):
        policy, discovery, accepted = self.inputs()
        contract = native_type_queries.qualify(policy, discovery, {'exact_native_type_queries': True}, accepted)
        self.assertEqual([{'native_type': 'Geom_Curve', 'owner': 'Geometry'}, {'native_type': 'Standard_Transient', 'owner': 'Foundation'}],
                         contract['types'])
        self.assertEqual(2, contract['actions'])
        self.assertEqual(0, contract['original_slot_addition'])
        self.assertIn('typeid(*OCCT_exactTypeSource.get()) == typeid(Geom_Curve)', native_type_queries.method('Geom_Curve'))
        self.assertIn('GuardNullObject', native_type_queries.method('Geom_Curve'))

    def test_missing_root_handle_or_colliding_original_member_is_rejected(self):
        policy, discovery, accepted = self.inputs()
        without_root = {name: rows for name, rows in accepted.items() if name != 'Standard_Transient'}
        with self.assertRaisesRegex(ValueError, 'owning root Handle'):
            native_type_queries.qualify(policy, discovery, {'exact_native_type_queries': True}, without_root)
        accepted['Geom_Curve'] = [SimpleNamespace(name='IsExactNativeType')]
        with self.assertRaisesRegex(ValueError, 'collides with original member: Geom_Curve'):
            native_type_queries.qualify(policy, discovery, {'exact_native_type_queries': True}, accepted)

    def test_changed_root_declaration_or_implementation_is_rejected(self):
        for changed in ('Standard_Transient.hxx', 'Standard_Transient.cxx', 'stale_index_hash', 'duplicate_header'):
            with self.subTest(changed=changed), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                for name in ('Standard_Transient.hxx', 'Standard_Transient.cxx'):
                    shutil.copyfile(STANDARD / name, root / name)
                policy, discovery, accepted = self.inputs(root)
                if changed == 'stale_index_hash':
                    discovery['headers'][0]['sha256'] = '0' * 64
                elif changed == 'duplicate_header':
                    discovery['headers'].append(dict(discovery['headers'][0]))
                else:
                    (root / changed).write_bytes((root / changed).read_bytes() + b'\n// changed\n')
                with self.assertRaisesRegex(ValueError, 'declaration/implementation changed'):
                    native_type_queries.qualify(policy, discovery, {'exact_native_type_queries': True}, accepted)


@unittest.skipUnless(STANDARD.is_dir(), 'frozen OCCT source is not present')
class ExceptionOrigin(unittest.TestCase):
    def inputs(self, directory=STANDARD, **method):
        values = dict(const=True, virtual_method=True, canonical_result='const char *')
        values.update(method)
        failure = Record('Standard_Failure', 'Standard_Failure', 'Standard_Failure.hxx', 'Foundation', methods=[
            Method('ExceptionType', 'CXXMethodDecl', 'const char *', [], 'Standard_Failure::ExceptionType() const', **values)])
        return {'records': [failure.json()]}, {'headers': [header(directory, 'Standard_Failure.hxx')]}

    def test_index_without_the_exception_root_has_no_origin_contract(self):
        self.assertIsNone(exception_origin.qualify({'records': []}, {'headers': []}, {}))

    def test_frozen_virtual_type_name_api_is_bound_to_its_sources(self):
        index, discovery = self.inputs()
        contract = exception_origin.qualify(index, discovery, {})
        self.assertEqual('Standard_Failure::ExceptionType() const', contract['signature'])
        self.assertEqual('OCCT.Native.Type', contract['type_key'])
        self.assertEqual(['Standard_Failure.hxx', 'Standard_DefineException.hxx'], [row['file'] for row in contract['sources']])

    def test_changed_declaration_shape_is_rejected(self):
        for drift in (dict(virtual_method=False), dict(const=False), dict(canonical_result='const wchar_t *')):
            with self.subTest(drift=drift):
                index, discovery = self.inputs(**drift)
                with self.assertRaisesRegex(ValueError, 'exception type API changed'):
                    exception_origin.qualify(index, discovery, {})
        index, discovery = self.inputs()
        index['records'][0]['methods'] = []
        with self.assertRaisesRegex(ValueError, 'exception type API changed'):
            exception_origin.qualify(index, discovery, {})

    def test_changed_or_unlisted_source_is_rejected(self):
        for drift in ('Standard_DefineException.hxx', 'unlisted'):
            with self.subTest(drift=drift), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                for name in ('Standard_Failure.hxx', 'Standard_DefineException.hxx'):
                    shutil.copyfile(STANDARD / name, root / name)
                listed = 'Standard_Failure.hxx Standard_DefineException.hxx'
                if drift == 'unlisted':
                    listed = 'Standard_Failure.hxx'
                else:
                    (root / drift).write_bytes((root / drift).read_bytes() + b'\n// changed\n')
                (root / 'FILES.cmake').write_text('set(OCCT_Standard_FILES ' + listed + ')', encoding='utf-8')
                index, discovery = self.inputs(root)
                with self.assertRaisesRegex(ValueError, 'origin source changed: Standard_DefineException.hxx'):
                    exception_origin.qualify(index, discovery, {})


if __name__ == '__main__':
    unittest.main()
