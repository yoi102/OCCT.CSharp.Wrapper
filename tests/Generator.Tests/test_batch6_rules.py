"""D179 batch 6: moves, text arguments, non-owning results, std values, compiler spellings. Synthetic records only."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'generator'))
from occtwrap import alias_instances, canonical_spellings, raw_pointers
from occtwrap.containers import discover_instances, emit_instance
from occtwrap.emit import _forward, _value, identifier
from occtwrap.model import Method, Parameter, Record
from occtwrap.overloads import select
from occtwrap.policy import Policy

ON = {'exclude_types': [], 'type_policy': {'transient_root': 'Standard_Transient'}, 'auto_rvalue_copies': True,
      'auto_rvalue_constructors': True, 'auto_text_arguments': True, 'auto_borrowed_references': True, 'auto_raw_pointers': True,
      'auto_opaque_references': True, 'auto_retained_parent_values': True, 'auto_call_borrowed_transients': True,
      'auto_function_address_fields': True, 'auto_value_pointer_parameters': True}


def record(name, copyable=True, methods=(), **more):
    return Record(name, name, name + '.hxx', 'Foundation', storage_complete=True, copyable=copyable, default_constructible=True,
                  methods=list(methods), **more)


def method(owner, name, types, result='void', kind='CXXMethodDecl', **more):
    return Method(name, kind, '' if kind == 'CXXConstructorDecl' else result, [Parameter('p%d' % i, t) for i, t in enumerate(types)],
                  f'{owner}::{name}({",".join(types)})', native_symbol='?' + name, definition_available=True, linkage='visible_definition', **more)


def policy(*records, config=ON):
    root = Record('Standard_Transient', 'Standard_Transient', 'Standard_Transient.hxx', 'Foundation', transient=True, storage_complete=True)
    return Policy(config, [root, *records], [])


class Moves(unittest.TestCase):
    def constructor(self, copyable):
        call = method('Item', 'Item', ['Item &&'], kind='CXXConstructorDecl')
        item = record('Item', copyable, [call])
        rules = policy(item)
        return item, rules.method(item, call), rules

    def test_copyable_value_moves_a_temporary_copy(self):
        _, binding, _ = self.constructor(True)
        self.assertIsNone(binding.reason)
        self.assertIsNone(binding.moved)
        self.assertEqual('static_cast<Item &&>(Item(p0))', raw_pointers.call_arguments(binding, binding.parameters))

    def test_move_only_value_is_moved_and_its_proxy_hands_over(self):
        item, binding, _ = self.constructor(False)
        self.assertEqual(['p0'], binding.moved)
        self.assertEqual('static_cast<Item &&>(p0)', raw_pointers.call_arguments(binding, binding.parameters))
        text = '\n'.join(_value(item, [binding], ON, [], 'Policy'))
        self.assertIn('global::OCCT.BorrowedDependents.MoveFrom(p0, ret);', text)
        self.assertIn('%rename(Create) Item::', text)

    def test_move_never_takes_the_name_of_the_copy(self):
        copy = method('Item', 'Item', ['const Item &'], kind='CXXConstructorDecl')
        move = method('Item', 'Item', ['Item &&'], kind='CXXConstructorDecl')
        item = record('Item', True, [copy, move])
        rules = policy(item)
        bindings = select([rules.method(item, move), rules.method(item, copy)], 'Foundation', 'Item', 'win-x64', [])
        names = {b.method.signature: b.overload_aliases for b in bindings}
        self.assertEqual({}, names['Item::Item(const Item &)'])
        self.assertEqual('CreateOverload', names['Item::Item(Item &&)'][1]['managed_name'])

    def test_move_assignment_of_a_move_only_value_returns_nothing(self):
        call = method('Item', 'operator=', ['Item &&'], result='Item &')
        item = record('Item', False, [call])
        binding = policy(item).method(item, call)
        self.assertIsNone(binding.reason)
        self.assertEqual('void', binding.result)
        self.assertEqual(['p0'], binding.moved)
        self.assertNotIn('return', _forward(item, binding, binding.parameters, 'x'))

    def test_disabled_rule_keeps_the_constructor_pending(self):
        call = method('Item', 'Item', ['Item &&'], kind='CXXConstructorDecl')
        item = record('Item', True, [call])
        self.assertIn('rvalue reference', policy(item, config={**ON, 'auto_rvalue_constructors': False}).method(item, call).reason)


class Text(unittest.TestCase):
    def test_string_stream_and_wide_view_are_call_scoped_temporaries(self):
        call = method('Item', 'Read', ['const std::basic_stringstream<char> &', 'const std::u16string_view &'])
        item = record('Item', methods=[call])
        binding = policy(item).method(item, call)
        self.assertIsNone(binding.reason)
        self.assertEqual(['const std::string &'] * 2, [p.type for p in binding.parameters])
        text = _forward(item, binding, binding.parameters, 'Read')
        self.assertIn('std::stringstream(p0)', text)
        self.assertIn('std::u16string_view(OCCTBinding::Utf8ToUtf16(p1))', text)

    def test_text_results_are_copied(self):
        for result, expected in (('const std::basic_string_view<char> &', 'return std::string($self->Get());'),
                                 ('std::basic_string_view<char16_t>', 'return OCCTBinding::Utf16ViewToUtf8($self->Get());'),
                                 ('const Standard_SStream &', 'return ($self->Get()).str();')):
            call = method('Item', 'Get', [], result=result)
            item = record('Item', methods=[call])
            binding = policy(item).method(item, call)
            self.assertEqual((None, 'std::string'), (binding.reason, binding.result), result)
            self.assertIn(expected, _forward(item, binding, [], 'Get'))

    def test_a_mutable_stream_is_not_text(self):
        call = method('Item', 'Get', [], result='Standard_SStream &')
        item = record('Item', methods=[call])
        self.assertNotEqual('std::string', policy(item).method(item, call).result)


class Results(unittest.TestCase):
    def test_non_copyable_reference_is_a_registered_non_owning_proxy(self):
        call = method('Owner', 'Part', [], result='const Part &', const=True)
        owner, part = record('Owner', methods=[call]), record('Part', False)
        binding = policy(owner, part).method(owner, call)
        self.assertEqual((None, 'Part &', True), (binding.reason, binding.result, binding.reference_result))
        self.assertIn('return const_cast<Part &>($self->Part());', _forward(owner, binding, [], 'Part'))
        text = '\n'.join(_value(owner, [binding], ON, [], 'Policy'))
        self.assertIn('new $csclassname($imcall, false);', text)
        self.assertIn('BorrowedDependents.Register(this, ret)', text)

    def test_copyable_reference_stays_an_independent_copy(self):
        call = method('Owner', 'Part', [], result='const Part &')
        owner, part = record('Owner', methods=[call]), record('Part', True)
        self.assertTrue(policy(owner, part).method(owner, call).copy_return)

    def test_move_only_value_result_is_constructed_in_its_proxy(self):
        call = method('Owner', 'Make', [], result='Part')
        owner, part = record('Owner', methods=[call]), record('Part', False)
        binding = policy(owner, part).method(owner, call)
        self.assertEqual((None, 'Part *', True), (binding.reason, binding.result, binding.owned_result))
        self.assertIn('return new Part($self->Make());', _forward(owner, binding, [], 'Make'))

    def test_transient_results(self):
        item = Record('Item', 'Item', 'Item.hxx', 'Foundation', bases=['Standard_Transient'], storage_complete=True, copyable=True)
        rules = policy(item)
        raw = 'raw Standard_Transient object; use its owning Handle proxy'
        self.assertEqual(('opencascade::handle<Item>', 'return opencascade::handle<Item>(new Item({call}));'),
                         raw_pointers.opaque_result(rules, method('X', 'Get', [], result='Item'), raw))
        self.assertEqual('return OCCTBinding::HandleOfMember(std::addressof({call}));',
                         raw_pointers.opaque_result(rules, method('X', 'Get', [], result='const Item &'), raw)[1])
        self.assertEqual('opencascade::handle<Standard_Transient>',
                         raw_pointers.opaque_result(rules, method('X', 'Get', [], result='opencascade::handle<Absent>'),
                                                    'Handle target is absent, excluded, or not reference-counted')[0])


class Opaque(unittest.TestCase):
    def bind(self, *types, kind='CXXMethodDecl', extra=(), **more):
        call = method('Owner', 'Owner' if kind == 'CXXConstructorDecl' else 'Call', list(types), kind=kind, **more)
        owner = record('Owner', methods=[call])
        rules = policy(owner, *extra)
        return owner, rules.method(owner, call)

    def test_reference_to_an_unmapped_type_is_an_address(self):
        owner, binding = self.bind('Unknown &')
        self.assertIsNone(binding.reason)
        self.assertEqual('OCCTBinding::NativeAddress', binding.parameters[0].type)
        self.assertIn('*reinterpret_cast<Unknown *>(p0)', _forward(owner, binding, binding.parameters, 'Call'))

    def test_value_of_an_unmapped_type_stays_pending(self):
        self.assertIn('type is not present', self.bind('Unknown')[1].reason)

    def test_object_pointer_is_a_nullable_proxy_held_by_the_receiver(self):
        part = record('Part', False, abstract=True)
        owner, binding = self.bind('Part *', 'int', kind='CXXConstructorDecl', extra=[part])
        self.assertIsNone(binding.reason)
        self.assertEqual(['Part *', 'int'], [p.type for p in binding.parameters])

    def test_function_pointer_reference_and_arrays(self):
        _, binding = self.bind('void *(*const)(void *) &', 'const double (*)[3]', 'double (&)[4]')
        self.assertIsNone(binding.reason)
        self.assertEqual(['function', 'address', 'object_reference'], [binding.raw_pointers[i]['kind'] for i in range(3)])
        self.assertEqual('*reinterpret_cast<double (*)[4]>(p2)', raw_pointers.argument(binding.raw_pointers[2], 'p2'))

    def test_allocator_storage_is_never_a_proxy(self):
        call = method('NCollection_OccAllocator<Part>', 'deallocate', ['Part *', 'unsigned long long'])
        owner, part = record('NCollection_OccAllocator<Part>', methods=[call]), record('Part')
        binding = policy(owner, part).method(owner, call)
        self.assertEqual('OCCTBinding::NativeAddress', binding.parameters[0].type)

    def test_unmapped_reference_result_is_an_address(self):
        _, binding = self.bind(result='std::mutex &')
        self.assertEqual((None, 'OCCTBinding::NativeAddress'), (binding.reason, binding.result))
        self.assertIn('std::addressof', binding.result_expression)

    def test_constructor_holds_the_proxy_of_a_parent_dependent_value(self):
        call = method('Owner', 'Owner', ['const Label &'], kind='CXXConstructorDecl')
        owner, label = record('Owner', methods=[call]), record('Label')
        config = {**ON, 'retained_value_owners': {'Label': {}}}
        self.assertEqual(['p0'], policy(owner, label, config=config).method(owner, call).retained_parents)


class StandardValues(unittest.TestCase):
    def test_pair_array_complex_and_bitset_are_instances(self):
        call = method('Owner', 'Get', ['std::pair<double, Part>', 'std::array<float, 3>', 'std::complex<double>', 'std::bitset<18>',
                                       'std::array<double, N>', 'std::pair<Part *, int>'])
        owner, part = record('Owner', methods=[call]), record('Part')
        config = {**ON, 'modules': [{'name': 'Foundation', 'depends_on': []}],
                  'container_families': ['std::pair', 'std::array', 'std::complex', 'std::bitset']}
        rules = policy(owner, part, config=config)
        found = discover_instances(rules, {'aliases': [], 'scopes': []})
        self.assertEqual({'std::pair<double, Part>', 'std::array<float, 3>', 'std::complex<double>', 'std::bitset<18>'}, set(found))
        pair = '\n'.join(emit_instance(found['std::pair<double, Part>'], 'P'))
        self.assertIn('Part GetSecond() const', pair)
        self.assertIn('%template(std_pair_double_Part) std::pair<double, Part>;', pair)
        self.assertIn('GuardOutOfRange', '\n'.join(emit_instance(found['std::array<float, 3>'], 'P')))


class Spellings(unittest.TestCase):
    def test_apply_keeps_marks_and_skips_unknown_identities(self):
        names = {'typename X<int>::Type': 'Y<float>', 'RawReturn': 'const Z &', 'Link': None}
        self.assertEqual('const Y<float> &', canonical_spellings.apply('const typename X<int>::Type &', names))
        self.assertEqual('const Z &', canonical_spellings.apply('RawReturn', names))
        self.assertEqual('RawReturn &', canonical_spellings.apply('RawReturn &', names))
        self.assertEqual('const Link &', canonical_spellings.apply('const Link &', names))
        self.assertEqual('int', canonical_spellings.apply('int', None))

    def test_probe_source_names_each_spelling_inside_its_class(self):
        text, owners, aliases = canonical_spellings.source('A.hxx', [({'qualified_name': 'N::A<int>'}, ['Type', 'RawReturn'])])
        self.assertIn('struct OCCTSpellingOwner_0 : ::N::A<int> {', text)
        self.assertIn('using OCCTSpelling_0_1 = OCCTSpellingBox<OCCTSpellingOwner_0::T1>;', text)
        self.assertEqual(('N::A<int>', 'RawReturn'), aliases['OCCTSpelling_0_1'])
        self.assertEqual({('N::A<int>', 'Type'), ('N::A<int>', 'RawReturn')}, set(owners.values()))

    def test_pointers_inside_template_arguments_belong_to_the_type(self):
        self.assertEqual('NCollection_Map<const Item *>', alias_instances.used_type('const NCollection_Map<const Item *> &'))
        self.assertEqual('NCollection_List<int>', alias_instances.used_type('const opencascade::handle<NCollection_List<int>> &'))
        self.assertEqual('Item', alias_instances.used_type('const Item *const &'))

    def test_member_class_of_an_instance_is_a_candidate(self):
        outer = record('Map<int>').json() | {'concrete_template': {'template': 'Map'}, 'methods': [
            method('Map<int>', 'begin', [], result='Map<int>::Iterator').__dict__ | {'parameters': []}]}
        rows = alias_instances.candidates({'auto_used_template_instances': True, 'auto_instance_member_classes': True},
                                          [{'records': [outer], 'aliases': [], 'enums': [], 'scopes': [], 'header': {'include': 'Map.hxx'}}])
        self.assertEqual([('Map<int>::Iterator', 'Map', 'Map<int>')], [(row['type'], row['template'], row['member_of']) for row in rows])


class CopyBodies(unittest.TestCase):
    def test_a_copy_without_a_body_also_removes_the_implicit_copies_that_need_it(self):
        base = record('Base', methods=[method('Base', 'Base', ['const Base &'], kind='CXXConstructorDecl')])
        base.methods[0].linkage = 'missing_native_definition'
        derived, other = record('Derived', bases=['Base'], storage_bases=['Base']), record('Other')
        rules = policy(base, derived, other)
        self.assertEqual([False, False, True], [rules.records[name].copyable for name in ('Base', 'Derived', 'Other')])


class HandleClasses(unittest.TestCase):
    def test_class_deriving_from_a_handle_is_a_value_with_a_distinct_name(self):
        item = Record('Item', 'Item', 'Item.hxx', 'Foundation', bases=['Standard_Transient'], storage_complete=True)
        handle = record('Handle_Item', bases=['opencascade::handle<Item>'])
        rules = policy(item, handle, config={**ON, 'auto_handle_bases': True})
        self.assertNotIn('Handle_Item', rules.excluded_types)
        self.assertEqual(['opencascade::handle<Item>'], handle.handle_bases)
        self.assertEqual('NativeHandle_Item', identifier('Handle_Item'))
        self.assertIn('AsHandle()', '\n'.join(_value(handle, [], ON, [], 'Policy')))


if __name__ == '__main__':
    unittest.main()
