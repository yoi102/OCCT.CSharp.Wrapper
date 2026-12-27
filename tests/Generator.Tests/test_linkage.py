from dataclasses import asdict
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'generator'))
from occtwrap.linkage import classify, construction_linkage, inline_linkage
from occtwrap.model import Method, Record, Parameter
from occtwrap.policy import Policy


class NativeLinkage(unittest.TestCase):
    def test_unexported_virtuals_restrict_local_construction_but_preserve_dispatch(self):
        hidden = Method('Write', 'CXXMethodDecl', 'void', [], 'Writer::Write()',
                        access='private', virtual_method=True, native_symbol='?Write')
        ctor = Method('Writer', 'CXXConstructorDecl', '', [], 'Writer::Writer()', native_symbol='?ctor')
        record = asdict(Record('Writer', 'Writer', 'Writer.hxx', 'Topology',
                               methods=[hidden, ctor], default_constructible=True))
        for method in record['methods']:
            classify(method, {'?ctor': {'TKBRep'}})
        result = construction_linkage({'Writer': record})
        self.assertTrue(record['default_constructible'])
        self.assertFalse(record['copyable'])
        self.assertEqual('virtual_dispatch', record['methods'][0]['linkage'])
        self.assertEqual(['Writer::Writer()'], result[0]['exported_constructors_retained'])

    def test_implicit_and_inline_construction_cannot_emit_unavailable_vtables(self):
        hidden = Method('Read', 'CXXMethodDecl', 'void', [], 'Base::Read()', virtual_method=True)
        inline = Method('Base', 'CXXConstructorDecl', '', [Parameter('x', 'int')],
                        'Base::Base(int)', definition_available=True)
        base = asdict(Record('Base', 'Base', 'Base.hxx', 'Foundation',
                             methods=[hidden, inline], default_constructible=True))
        override = Method('Read', 'CXXMethodDecl', 'void', [], 'Derived::Read()', definition_available=True)
        derived = asdict(Record('Derived', 'Derived', 'Derived.hxx', 'Foundation', bases=['Base'], methods=[override]))
        for record in [base, derived]:
            for method in record['methods']:
                classify(method, {})
        restrictions = construction_linkage({'Base': base, 'Derived': derived})
        self.assertEqual(['Base'], [r['type'] for r in restrictions])
        self.assertFalse(base['default_constructible'])
        self.assertFalse(base['copyable'])
        self.assertEqual('missing_native_definition', base['methods'][1]['linkage'])
        self.assertTrue(derived['copyable'])

    def test_inline_exclusion_checks_missing_dependency_and_rejects_stale_rules(self):
        method = asdict(Method('Hash', 'CXXMethodDecl', 'int', [], 'Memory::Hash()', definition_available=True))
        rules = [{'signature': 'Memory::Hash()', 'unavailable_dependency': '?privateHash', 'reason': 'unexported inline dependency'}]
        classify(method, {})
        inline_linkage(method, {}, rules)
        self.assertEqual('missing_native_definition', method['linkage'])
        self.assertEqual('unexported inline dependency', method['linkage_reason'])
        with self.assertRaisesRegex(ValueError, 'needs review'):
            inline_linkage(method, {'?privateHash': {'TKLCAF'}}, rules)

    def test_any_changed_inline_dependency_requires_rule_review(self):
        method = asdict(Method('Run', 'CXXMethodDecl', 'void', [], 'Mesh::Run()', definition_available=True))
        rules = [dict(signature='Mesh::Run()', unavailable_dependencies=['?first', '?second'], reason='two private dependencies')]
        inline_linkage(method, {}, rules)
        self.assertEqual('missing_native_definition', method['linkage'])
        for symbol in ('?first', '?second'):
            with self.assertRaisesRegex(ValueError, 'needs review'):
                inline_linkage(method, {symbol: {'TKMesh'}}, rules)

    def test_virtual_destructor_maps_the_helper_function_class_to_real_export(self):
        method = asdict(Method('~Builder', 'CXXDestructorDecl', '', [], 'Builder::~Builder()',
                               native_symbol='??_DBuilder@@QEAAXXZ', virtual_method=True))
        classify(method, {'??1Builder@@UEAA@XZ': {'TKTopAlgo'}})
        self.assertEqual('installed_native_export', method['linkage'])
        self.assertEqual('??1Builder@@UEAA@XZ', method['linkage_symbol'])
        self.assertEqual(['TKTopAlgo'], method['native_toolkits'])
        classify(method, {})
        self.assertEqual('missing_native_definition', method['linkage'])

    def test_msvc_ast_vbase_destructor_requires_an_observed_complete_destructor(self):
        method = asdict(Method('~Text', 'CXXDestructorDecl', '', [], 'Text::~Text()', native_symbol='??_DText@@QEAAXXZ'))
        classify(method, {'??1Text@@QEAA@XZ': {'TKernel'}})
        self.assertEqual('installed_native_export', method['linkage'])
        self.assertEqual('??1Text@@QEAA@XZ', method['linkage_symbol'])
        classify(method, {})
        self.assertEqual('missing_native_definition', method['linkage'])

    def test_visible_bodies_dispatch_and_real_exports_have_distinct_evidence(self):
        source = asdict(Method('Value', 'CXXMethodDecl', 'int', [], 'Base::Value()', native_symbol='?Value'))
        for changes, expected, owners in [({}, 'missing_native_definition', []),
                ({'definition_available': True}, 'visible_definition', []),
                ({'virtual_method': True}, 'virtual_dispatch', [])]:
            value = {**source, **changes}
            classify(value, {})
            self.assertEqual(expected, value['linkage'])
            self.assertEqual(owners, value['native_toolkits'])
        classify(source, {'?Value': {'TKMath'}})
        self.assertEqual('installed_native_export', source['linkage'])
        self.assertEqual(['TKMath'], source['native_toolkits'])

    def test_unavailable_destructor_cannot_create_an_owning_value_proxy(self):
        destructor = Method('~Bucket', 'CXXDestructorDecl', '', [], 'Bucket::~Bucket()',
                            native_symbol='??1Bucket', virtual_method=True)
        raw = asdict(destructor)
        classify(raw, {})
        record = Record('Bucket', 'Bucket', 'Bucket.hxx', 'Foundation', methods=[Method(**raw)])
        policy = Policy({'exclude_types': [], 'type_policy': {'transient_root': 'Standard_Transient'}}, [record], [])
        self.assertIn('destructor', policy.excluded_types['Bucket'])


if __name__ == '__main__':
    unittest.main()
