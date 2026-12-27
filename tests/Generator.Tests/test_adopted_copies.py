"""D181: NCollection_Handle<T>(T *) adopts an independent heap copy of the managed argument. Synthetic records only."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'generator'))
from occtwrap import adopted_copies, raw_pointers
from occtwrap.emit import _value
from occtwrap.model import Method, Parameter, Record
from occtwrap.policy import Policy

ON = {'exclude_types': [], 'type_policy': {'transient_root': 'Standard_Transient'}, 'auto_rvalue_copies': True,
      'auto_value_pointer_parameters': True, 'auto_raw_pointers': True, 'auto_adopted_pointer_copies': True}
HANDLE = 'NCollection_Handle<Item>'


def record(name, copyable=True, methods=(), **more):
    return Record(name, name, name + '.hxx', 'Foundation', storage_complete=True, copyable=copyable, default_constructible=True,
                  methods=list(methods), **more)


def constructor(owner, types, name='theObject'):
    return Method(owner.split('<')[0], 'CXXConstructorDecl', '', [Parameter(name, t) for t in types],
                  f'{owner}::{owner.split("<")[0]}({",".join(types)})', native_symbol='?ctor', definition_available=True,
                  linkage='visible_definition')


def policy(*records, config=ON):
    root = Record('Standard_Transient', 'Standard_Transient', 'Standard_Transient.hxx', 'Foundation', transient=True, storage_complete=True)
    return Policy(config, [root, *records], [])


class AdoptedCopies(unittest.TestCase):
    def handle(self, item_copyable=True, config=ON, types=('Item *',), owner=HANDLE):
        call = constructor(owner, list(types))
        handle = record(owner, methods=[call])
        item = record('Item', item_copyable)
        return handle, policy(handle, item, config=config).method(handle, call)

    def test_the_handle_adopts_a_heap_copy_and_the_parameter_is_a_const_reference(self):
        handle, binding = self.handle()
        self.assertIsNone(binding.reason)
        self.assertEqual([0], binding.adopted_copies)
        self.assertEqual(['const Item &'], [p.type for p in binding.parameters])
        self.assertIsNone(binding.raw_pointers)
        self.assertEqual('OCCTBinding::AdoptedCopy(theObject)', raw_pointers.call_arguments(binding, binding.parameters))
        text = '\n'.join(_value(handle, [binding], ON, [], 'Policy'))
        self.assertIn('(const Item & theObject) { return new NCollection_Handle<Item>(OCCTBinding::AdoptedCopy(theObject)); }', text)
        self.assertIn('NCollection_Handle<Item>(const Item &) "b_', text)

    def test_spacing_of_the_element_spelling_does_not_matter(self):
        _, binding = self.handle(types=('Item*',), owner='NCollection_Handle< Item >')
        self.assertEqual(([0], None), (binding.adopted_copies, binding.reason))

    def test_an_element_without_a_copy_stays_pending(self):
        _, binding = self.handle(item_copyable=False)
        self.assertEqual(adopted_copies.NO_COPY, binding.reason)
        self.assertIsNone(binding.adopted_copies)

    def test_a_const_pointer_or_another_type_is_not_adopted(self):
        for types in (('const Item *',), ('Other *',), ('Item *', 'int')):
            other = record('Other')
            call = constructor(HANDLE, list(types))
            handle = record(HANDLE, methods=[call])
            binding = policy(handle, record('Item'), other).method(handle, call)
            self.assertIsNone(binding.adopted_copies, types)

    def test_other_classes_keep_the_value_pointer_rule(self):
        call = constructor('Holder', ['Item *'])
        holder = record('Holder', methods=[call])
        binding = policy(holder, record('Item')).method(holder, call)
        self.assertIsNone(binding.adopted_copies)
        self.assertEqual(['Item *'], [p.type for p in binding.parameters])

    def test_disabled_rule_keeps_the_previous_mapping(self):
        _, binding = self.handle(config={**ON, 'auto_adopted_pointer_copies': False})
        self.assertIsNone(binding.adopted_copies)
        self.assertEqual(['Item *'], [p.type for p in binding.parameters])

    def test_the_default_constructor_is_untouched(self):
        call = constructor(HANDLE, [])
        handle = record(HANDLE, methods=[call])
        self.assertIsNone(policy(handle, record('Item')).method(handle, call).adopted_copies)


if __name__ == '__main__':
    unittest.main()
