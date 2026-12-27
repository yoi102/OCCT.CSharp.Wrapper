"""D179 batch 5: owning containers in nested storage, inline outer views, container-base instances. Synthetic records only."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'generator'))
from occtwrap.alias_instances import injected_class_name, instance_aliases, split_template, substitute_aliases
from occtwrap.containers import discover_instances
from occtwrap.model import Field, Method, Parameter, Record
from occtwrap.policy import Policy, owned_elements

ON = {'exclude_types': [], 'type_policy': {'transient_root': 'Transient'}, 'auto_nested_container_storage': True,
      'auto_nested_handle_storage': True, 'auto_borrowed_views': True, 'auto_inline_outer_views': True}


def value(name, *types, methods=()):
    return Record(name.rsplit('::', 1)[-1], name, 'Nested.hxx', 'Foundation', nested=True, nested_public=True, traits_measured=True,
                  storage_complete=True, public_destructor=True, copyable=True, heap_deletable=True, methods=list(methods),
                  storage_fields=[Field('f%d' % i, t, canonical_type=t) for i, t in enumerate(types)])


class NestedContainerStorage(unittest.TestCase):
    def reason(self, record, config=ON, extra=()):
        return Policy(config, [record, *extra], []).excluded_types.get(record.qualified_name)

    def test_owning_containers_of_independent_elements_are_independent(self):
        record = value('Outer::Value', 'NCollection_DataMap<int, NCollection_List<double>, Some_Hasher>', 'std::optional<int>',
                       'NCollection_Sequence<opencascade::handle<Anything>>', 'std::array<double, 3>')
        self.assertIsNone(self.reason(record))
        self.assertIn('not indexed', self.reason(record, {**ON, 'auto_nested_container_storage': False}))

    def test_element_pointers_and_unknown_elements_are_not_independent(self):
        plain = {**ON, 'auto_borrowed_views': False}
        self.assertIn('retained-owner', self.reason(value('Outer::A', 'NCollection_List<int *>'), plain))
        self.assertIn('not indexed', self.reason(value('Outer::B', 'NCollection_List<Unknown>'), plain))

    def test_iterator_storage_is_only_a_borrowed_view(self):
        for spelling in ('NCollection_Iterator<NCollection_List<int>>', 'NCollection_Sequence<int>::Iterator', 'Other::Named::iterator'):
            record = value('Outer::Value', spelling)
            policy = Policy(ON, [record], [])
            self.assertEqual({'Outer::Value'}, policy.borrowing_types, spelling)
            self.assertIn('retained-owner', self.reason(record, {**ON, 'auto_borrowed_views': False}))

    def test_a_record_is_judged_by_its_storage_and_not_by_its_own_iterator_name(self):
        record = value('Outer::Iterator', 'opencascade::handle<Anything>', 'int')
        policy = Policy({**ON, 'auto_pointer_free_iterators': True}, [record], [])
        self.assertNotIn('retained-owner mapping', policy.excluded_types.get('Outer::Iterator', ''))

    def test_view_of_an_entirely_inline_outer_class_is_admitted(self):
        def outer(linkage):
            return Record('Outer', 'Outer', 'Nested.hxx', 'Foundation', storage_complete=True,
                          methods=[Method('Use', 'CXXMethodDecl', 'void', [], 'Outer::Use()', linkage=linkage)])
        view = value('Outer::View', 'Other *')
        self.assertIsNone(self.reason(view, extra=[outer('visible_definition')]))
        self.assertIn('no installed native export', self.reason(view, extra=[outer('missing_native_definition')]))
        self.assertIn('no installed native export', self.reason(view, {**ON, 'auto_inline_outer_views': False}, [outer('visible_definition')]))
        missing = value('Outer::View', 'Other *', methods=[Method('Get', 'CXXMethodDecl', 'int', [], 'Outer::View::Get()', linkage='missing_native_definition')])
        self.assertIn('no installed native export', self.reason(missing, extra=[outer('visible_definition')]))

    def test_copy_constructor_without_a_body_is_not_a_copy(self):
        for linkage, expected in (('missing_native_definition', False), ('visible_definition', True)):
            record = Record('Value', 'Value', 'V.hxx', 'Foundation', copyable=True, methods=[
                Method('Value', 'CXXConstructorDecl', '', [Parameter('other', 'const Value &')], 'Value::Value(const Value &)', linkage=linkage)])
            Policy(ON, [record], [])
            self.assertEqual(expected, record.copyable)

    def test_class_base_alone_creates_the_container_instance(self):
        derived = Record('Table', 'Table', 'Table.hxx', 'Foundation', bases=['NCollection_List<int>'], storage_complete=True)
        for enabled, expected in ((True, ['NCollection_List<int>']), (False, [])):
            policy = Policy({**ON, 'auto_container_base_instances': enabled, 'modules': [{'name': 'Foundation', 'depends_on': []}]}, [derived], [])
            self.assertEqual(expected, list(discover_instances(policy, {'aliases': [], 'scopes': []})))

    def test_owned_elements_drop_hashers_and_extents(self):
        self.assertEqual(['A', 'B'], owned_elements('NCollection_DataMap<A, B, H>'))
        self.assertEqual(['A'], owned_elements('std::array<A, 3>'))
        self.assertIsNone(owned_elements('std::shared_ptr<A>'))


class InstanceMemberTypes(unittest.TestCase):
    ITERATOR = 'Vector<std::pair<A, B>>::Cursor<true>'

    def test_member_template_of_an_instance_is_split_at_its_own_arguments(self):
        self.assertEqual(('Vector<std::pair<A, B>>::Cursor', 'true'), split_template(self.ITERATOR))
        self.assertEqual(('Space::Vector', 'int'), split_template('Space::Vector<int>'))
        self.assertIsNone(split_template('Vector<int>::Cursor'))

    def test_injected_name_of_a_member_template_is_qualified_by_its_instance(self):
        record = Record('Cursor', self.ITERATOR, 'V.hxx', 'Foundation', methods=[
            Method('operator++', 'CXXMethodDecl', 'Cursor<true> &', [], self.ITERATOR + '::operator++()'),
            Method('Same', 'CXXMethodDecl', 'bool', [Parameter('other', 'const Cursor<false> &')], self.ITERATOR + '::Same(const Cursor<false> &)')])
        injected_class_name(record)
        self.assertEqual(self.ITERATOR + ' &', record.methods[0].result)
        self.assertEqual('const Vector<std::pair<A, B>>::Cursor<false> &', record.methods[1].parameters[0].type)

    def test_instance_iterator_is_judged_by_its_own_storage(self):
        def policy(*types):
            record = Record('Cursor', 'Vector<int>::Iterator<true>', 'V.hxx', 'Foundation', storage_complete=True, copyable=True, public_destructor=True,
                            heap_deletable=True, storage_fields=[Field('f%d' % i, t) for i, t in enumerate(types)])
            record.name = 'Iterator'
            return Policy({**ON, 'auto_pointer_free_iterators': True}, [record], [])
        self.assertEqual({'Vector<int>::Iterator<true>'}, policy('const Vector<int> *', 'int').borrowing_types)
        self.assertEqual(set(), policy('int', 'double').borrowing_types)

    def test_only_compiler_given_class_types_replace_member_aliases(self):
        node = {'inner': [{'kind': 'TypeAliasDecl', 'name': 'iterator', 'type': {'qualType': 'Cursor<false>', 'desugaredQualType': 'Vector<int>::Cursor<false>'}},
                          {'kind': 'TypedefDecl', 'name': 'size_type', 'type': {'qualType': 'size_t', 'desugaredQualType': 'unsigned long long'}},
                          {'kind': 'TypeAliasDecl', 'name': 'Dependent', 'type': {'qualType': 'typename T::X<int>'}}]}
        aliases = instance_aliases(node)
        self.assertEqual({'iterator': 'Vector<int>::Cursor<false>'}, aliases)
        self.assertEqual('const Vector<int>::Cursor<false> &', substitute_aliases('const iterator &', aliases))
        self.assertEqual('size_type', substitute_aliases('size_type', aliases))

    def test_dereference_operators_follow_the_reference_and_address_rules(self):
        record = Record('Cursor', 'Cursor', 'V.hxx', 'Foundation', storage_complete=True, copyable=True, public_destructor=True)
        star = Method('operator*', 'CXXMethodDecl', 'const double &', [], 'Cursor::operator*() const', const=True)
        arrow = Method('operator->', 'CXXMethodDecl', 'double *', [], 'Cursor::operator->() const', const=True)
        policy = Policy({**ON, 'auto_dereference_operators': True, 'auto_raw_pointers': True}, [record], [])
        self.assertEqual((None, 'OperatorDereference', True), tuple(getattr(policy.method(record, star), x) for x in ('reason', 'name', 'copy_return')))
        self.assertEqual((None, 'OperatorArrow', True), tuple(getattr(policy.method(record, arrow), x) for x in ('reason', 'name', 'raw_pointer_return')))
        self.assertIsNotNone(Policy(ON, [record], []).method(record, star).reason)


if __name__ == '__main__':
    unittest.main()
