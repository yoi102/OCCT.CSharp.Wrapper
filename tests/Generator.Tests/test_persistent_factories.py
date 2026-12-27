from pathlib import Path
from copy import deepcopy
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'generator'))
from occtwrap.persistent_factories import allocated_type, storage_plan, source, record_type_names, self_parameter_type


def factory():
    return {'owner': 'Outer', 'template_arguments': [{'qualType': 'Payload'}],
            'node': {'id': 'factory-id', 'inner': [{'kind': 'CXXNewExpr', 'inner': [
                {'kind': 'CXXConstructExpr', 'constructionKind': 'complete',
                 'type': {'qualType': 'Hidden<Payload>', 'desugaredQualType': 'Outer::Hidden<Payload>'}}]}]}}


class PersistentFactoryTests(unittest.TestCase):
    def test_missing_template_template_payload_can_be_recovered_from_actual_copy_move_self_type(self):
        node = {'name': 'Value', 'inner': [
            {'kind': 'CXXConstructorDecl', 'isImplicit': True, 'explicitlyDefaulted': 'default',
             'inner': [{'kind': 'ParmVarDecl', 'type': {'qualType': spelling}}]}
            for spelling in ['const Value<Owner::ArrayBase, int> &', 'Value<Owner::ArrayBase, int> &&']]}
        self.assertEqual('Value<Owner::ArrayBase, int>', self_parameter_type(node))
        node['inner'][1]['inner'][0]['type']['qualType'] = 'Value<Other, int> &&'
        with self.assertRaisesRegex(ValueError, 'self types disagree'):
            self_parameter_type(node)

    def test_template_template_argument_identity_comes_from_actual_declaration_id(self):
        value = {'inner': [{'kind': 'RecordType', 'type': {'qualType': 'Owner::Value<ActualTemplate, int>'},
                            'decl': {'id': 'real-declaration'}},
                           {'kind': 'ClassTemplateSpecializationDecl', 'id': 'real-declaration',
                            'inner': [{'kind': 'TemplateArgument'}, {'kind': 'TemplateArgument', 'type': {'qualType': 'int'}}]}]}
        self.assertEqual({'real-declaration': 'Owner::Value<ActualTemplate, int>'}, record_type_names(value))

    def test_lexical_and_qualified_spellings_keep_the_same_compiler_declaration_identity(self):
        value = {'inner': [{'kind': 'RecordType', 'type': {'qualType': name}, 'decl': {'id': 'one-class'}}
                           for name in ['Owner::Nested', 'Nested']]}
        self.assertEqual({'one-class': 'Owner::Nested'}, record_type_names(value))

    def test_allocation_uses_actual_constructed_type_instead_of_unqualified_spelling(self):
        self.assertEqual('Outer::Hidden<Payload>', allocated_type(factory()))
        for broken in ('no_new', 'two_news', 'no_constructor'):
            value = factory()
            if broken == 'no_new': value['node']['inner'] = []
            elif broken == 'two_news': value['node']['inner'] *= 2
            else: value['node']['inner'][0]['inner'] = []
            with self.subTest(broken=broken), self.assertRaises(ValueError):
                allocated_type(value)

    def test_private_factory_identity_is_exposed_only_as_explicit_instantiation_argument(self):
        batch = {'factories': [factory()], 'records': [
            {'identity': 'Outer::Hidden<Payload>', 'source': 'source.hxx', 'source_sha256': 'original',
             'node': {'id': 'hidden', 'completeDefinition': True, 'inner': [
                 {'id': 'field', 'kind': 'FieldDecl', 'name': 'data', 'type': {'qualType': 'Payload'}}]},
             'bases': [{'type': {'qualType': 'Standard_Transient'}}]}]}
        index = {'records': [{'qualified_name': 'Standard_Transient', 'header': 'Standard_Transient.hxx',
                              'storage_complete': True, 'storage_fields': [], 'storage_bases': []}]}
        plan = storage_plan([batch], index, {'semantic_type_spellings': {}})
        text = source(plan, ['source.hxx'])
        self.assertEqual(1, plan['summary']['field_accesses'])
        self.assertEqual(1, text.count('Outer::Hidden<Payload>'))
        self.assertIn('template struct TypeAccess<', text)
        self.assertNotIn('using Receiver = ::Outer::Hidden', text)
        self.assertIn('BindingOwnerType(', text)

    def test_inconsistent_storage_between_factory_translation_units_is_rejected(self):
        first = {'factories': [factory()], 'records': [
            {'identity': 'Outer::Hidden<Payload>', 'source': 'source.hxx', 'source_sha256': 'first',
             'node': {'id': 'hidden', 'completeDefinition': True, 'inner': []}, 'bases': []}]}
        second = deepcopy(first)
        second['records'][0]['source_sha256'] = 'different'
        with self.assertRaisesRegex(ValueError, 'differs'):
            storage_plan([first, second], {'records': []}, {'semantic_type_spellings': {}})

    def test_hidden_handle_payload_is_recursively_included_beyond_factory_roots(self):
        def record(name, fields):
            return {'identity': name, 'source': 'source.hxx', 'source_sha256': 'original',
                    'node': {'id': name, 'completeDefinition': True, 'inner': [
                        {'id': name + member, 'kind': 'FieldDecl', 'name': member, 'type': {'qualType': native}}
                        for member, native in fields]}, 'bases': [{'type': {'qualType': 'Standard_Transient'}}]}
        batch = {'factories': [factory()], 'records': [
            record('Outer::Hidden<Payload>', [('held', 'occ::handle<Outer::Payload>')]),
            record('Outer::Payload', [('count', 'int')])]}
        index = {'records': [{'qualified_name': 'Standard_Transient', 'header': 'Standard_Transient.hxx',
                              'storage_complete': True, 'storage_fields': [], 'storage_bases': []}]}
        plan = storage_plan([batch], index, {'semantic_type_spellings': {}})
        self.assertEqual(1, plan['summary']['distinct_factory_types'])
        self.assertEqual(2, plan['summary']['reader_receivers'])
        self.assertEqual(1, plan['summary']['stored_handle_receivers'])


if __name__ == '__main__':
    unittest.main()
