from pathlib import Path
from copy import deepcopy
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'generator'))
from occtwrap.persistent_visitors import emit


def record(name, bases=()):
    return {'name_accessible': True, 'resolved_storage_bases': list(bases), 'record': {}}


def field(receiver, name, role, target, **operation):
    return {'receiver': receiver, 'declaring_record': receiver, 'field': name,
            'tag': 'Tag_' + name, 'type_alias': 'Field_' + name, 'observed': {'actual': True},
            'operation': {'role': role, 'type': target, **operation}}


def inputs(fields):
    initial = [{key: value for key, value in row.items() if key != 'operation'} for row in fields]
    plan = {'summary': {'unmapped_leaf_types': 0}, 'unmapped_leaf_types': [],
            'fields': [{key: value for key, value in row.items() if key != 'observed'} for row in fields]}
    graph = {'records': {'Standard_Transient': record('Standard_Transient'),
                        'Receiver': record('Receiver', ['Standard_Transient'])}}
    return plan, initial, graph


class PersistentVisitorTests(unittest.TestCase):
    def test_measured_private_factory_adds_a_reader_without_exposing_a_private_type_name(self):
        plan, initial, graph = inputs([])
        native = {'type': 'Outer::Factory', 'tag': 'FactoryTag', 'type_alias': 'FactoryAlias',
                  'factories': [{'native_symbol': 'actual_factory'}],
                  'observed': {'canonical_type': 'Outer::Factory', 'declaration_usr': 'actual-factory'},
                  'fields': [{'receiver_canonical_type': 'Outer::Factory', 'receiver_expression': 'FactoryAlias',
                              'declaring_record': 'Outer::Factory', 'field': 'count', 'tag': 'FactoryFieldTag',
                              'type_alias': 'FactoryFieldAlias', 'observed': {'canonical_type': 'int'}}]}
        plan['fields'].append({'receiver': 'Outer::Factory', **{k: native['fields'][0][k]
                               for k in ('declaring_record', 'field', 'tag', 'type_alias')},
                               'operation': {'role': 'independent_scalar', 'type': 'int'}})
        text, result = emit(plan, initial, [], [], graph, [], [], factory_plan={'targets': [native]})
        self.assertEqual(1, result['type_kinds']['factory_storage'])
        self.assertEqual(1, text.count('Outer::Factory'))
        self.assertIn('next.Unknown(&current);', text)
        native['observed']['declaration_usr'] = None
        with self.assertRaisesRegex(ValueError, 'semantic identity'):
            emit(plan, initial, [], [], graph, [], [], factory_plan={'targets': [native]})

    def test_exact_dynamic_guard_precedes_neutral_reader_and_unknown_is_retained(self):
        plan, initial, graph = inputs([field('Receiver', 'text', 'owner_neutral_handle', 'Text')])
        source, result = emit(plan, initial, [], [], graph,
                              [{'type': 'Text', 'through_handle': True, 'exact_dynamic_type_required': True}], [])
        self.assertEqual(0, result['new_API_inputs'])
        self.assertEqual('not_covered', result['factory_private_dynamic_types'])
        self.assertIn('typeid(current) == typeid(', source)
        self.assertIn('next.Unknown(&current);', source)
        self.assertIn('walk.Visit(value,', source)
        self.assertNotIn('reinterpret_cast', source)

    def test_duplicate_missing_or_rebound_field_identity_is_rejected(self):
        plan, initial, graph = inputs([field('Receiver', 'text', 'independent_scalar', 'int')])
        for mutate in ('duplicate', 'missing', 'rebound'):
            changed = deepcopy(plan)
            if mutate == 'duplicate':
                changed['fields'] += changed['fields']
            elif mutate == 'missing':
                changed['fields'] = []
            else:
                changed['fields'][0]['tag'] = 'OtherOrigin'
            with self.subTest(mutate=mutate), self.assertRaisesRegex(ValueError, 'measured'):
                emit(changed, initial, [], [], graph, [], [])

    def test_private_receiver_is_deduced_without_naming_the_private_class(self):
        plan, initial, graph = inputs([field('Receiver', 'data', 'private_storage_value', 'Private::Value')])
        nested = {'receiver_canonical_type': 'Private::Value', 'receiver_expression': 'Field_data',
                  'declaring_record': 'Private::Value', 'field': 'count', 'tag': 'Nested_count',
                  'type_alias': 'NestedField_count', 'observed': {'actual': True}}
        plan['fields'].append({'receiver': 'Private::Value', **{key: nested[key] for key in ('declaring_record', 'field', 'tag', 'type_alias')},
                               'operation': {'role': 'independent_scalar', 'type': 'int'}})
        source, result = emit(plan, initial, [nested], [], graph, [], [])
        self.assertNotIn('Private::Value', source)
        self.assertIn('typename Nested_count::Receiver', source)
        self.assertEqual(1, result['type_kinds']['private_storage'])

    def test_attribute_edges_use_shared_pin_protocol_and_arrays_are_const(self):
        fields = [field('Receiver', 'attribute', 'attribute_dependency', 'Attribute'),
                  field('Receiver', 'array', 'owned_array_handle', 'NCollection_HArray2<int>',
                        family='NCollection_HArray2', element={'role': 'independent_scalar', 'type': 'int'})]
        plan, initial, graph = inputs(fields)
        source, result = emit(plan, initial, [], [], graph, [], [])
        self.assertIn('walk.Attribute(field_0,', source)
        self.assertIn('policy.AcquireAttribute(attribute)', source)
        self.assertIn('for (const auto& item : value.Array2())', source)
        self.assertEqual(2, result['measured_fields'])
        self.assertNotIn('GetAttribute(', source)
        self.assertNotIn('PChildren(', source)

    def test_unmapped_leaf_cannot_be_silently_emitted(self):
        plan, initial, graph = inputs([])
        plan['unmapped_leaf_types'] = ['Unknown']
        with self.assertRaisesRegex(ValueError, 'classified'):
            emit(plan, initial, [], [], graph, [], [])


if __name__ == '__main__':
    unittest.main()
