"""D179 batch 7: global lifetimes, opaque values and fields, variadic calls. Synthetic records only."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'generator'))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from occtwrap import raw_pointers
from occtwrap.emit import _forward, _handle, _value
from occtwrap.model import Field, Method, Parameter, Record
from test_batch6_rules import ON as BATCH6, method, policy as make, record

ON = {**BATCH6, 'auto_global_lifetimes': True, 'auto_opaque_values': True, 'native_memory_streams': True,
      'auto_stream_arguments': True, 'auto_borrowed_views': True}


def policy(*records, config=ON):
    return make(*records, config=config)


class Lifetimes(unittest.TestCase):
    def test_allocator_owned_class_uses_global_new_and_delete(self):
        call = method('Node', 'Node', ['int'], kind='CXXConstructorDecl')
        node = record('Node', methods=[call], heap_deletable=False)
        rules = policy(node)
        self.assertNotIn('Node', rules.excluded_types)
        text = '\n'.join(_value(node, [rules.method(node, call)], ON, [], 'Policy'))
        self.assertIn('return ::new Node(p0);', text)
        self.assertIn('OCCTBinding::DeleteGlobally($self);', text)
        self.assertIsNotNone(rules.type_reason('Node'))  # No by-value use: SWIG would call the class's own operator new.

    def test_unreachable_destructor_is_never_called(self):
        gone = Method('~Node', 'CXXDestructorDecl', '', [], 'Node::~Node()', linkage='missing_native_definition')
        node = record('Node', methods=[gone, method('Node', 'Size', [], result='int')])
        rules = policy(node)
        self.assertNotIn('Node', rules.excluded_types)
        self.assertIn('(void)$self;', '\n'.join(_value(node, [], ON, [], 'Policy')))

    def test_derived_class_without_a_destructor_of_its_own_follows_its_base(self):
        gone = Method('~Node', 'CXXDestructorDecl', '', [], 'Node::~Node()', linkage='missing_native_definition')
        node, child = record('Node', methods=[gone]), record('Child')
        child.bases = ['Node']
        policy(node, child)
        self.assertEqual(('undestroyable', False, False), (child.lifetime, child.copyable, child.default_constructible))

    def test_destructor_that_ends_the_process_is_never_run(self):
        call = method('Interp', 'Interp', [], kind='CXXConstructorDecl')
        interp = record('Interp', methods=[call])
        rules = policy(interp, config={**ON, 'process_terminating_destructors': {'Interp': 'calls Tcl_Exit(0)'}})
        self.assertEqual(('undestroyable', False, False), (interp.lifetime, interp.public_destructor, interp.copyable))
        binding = rules.method(interp, call)
        self.assertIsNone(binding.reason)
        text = '\n'.join(_value(interp, [binding], ON, [], 'Policy'))
        self.assertIn('(void)$self;', text)
        self.assertNotIn('delete $self', text)
        other = record('Other')
        policy(other, config={**ON, 'process_terminating_destructors': {'Interp': 'x'}})
        self.assertIsNone(other.lifetime)

    def test_disabled_rule_keeps_the_class_excluded(self):
        node = record('Node', heap_deletable=False)
        self.assertIn('allocator-owned', policy(node, config=BATCH6).excluded_types['Node'])

    def test_handle_of_a_class_with_its_own_allocation(self):
        new = Method('operator new', 'CXXMethodDecl', 'void *', [Parameter('n', 'unsigned long long'), Parameter('a', 'int')],
                     'Curve::operator new(unsigned long long,int)', static=True)
        call = method('Curve', 'Curve', ['int'], kind='CXXConstructorDecl')
        curve = record('Curve', methods=[new, call])
        curve.bases = ['Standard_Transient']
        rules = policy(curve)
        binding = rules.method(curve, call)
        self.assertIsNone(binding.reason)
        binding.parameter_alternatives = [binding.parameters]
        self.assertIn('new OCCTBinding::GloballyAllocated<Curve>(p0)', '\n'.join(_handle(curve, [binding], rules, [], 'Policy')))


    def test_own_operator_delete_takes_an_address(self):
        gone = Method('operator delete', 'CXXMethodDecl', 'void', [Parameter('argument0', 'void *')], 'Curve::operator delete(void *)', static=True,
                      native_symbol='?delete', definition_available=True, linkage='visible_definition')
        curve = record('Curve', methods=[gone])
        binding = policy(curve).method(curve, gone)
        self.assertEqual((None, 'OperatorDelete', [raw_pointers.ADDRESS]), (binding.reason, binding.managed_name, [p.type for p in binding.parameters]))
        self.assertIn('reinterpret_cast<void *>(argument0)', _forward(curve, binding, binding.parameters, 'OperatorDelete'))


class Values(unittest.TestCase):
    def bind(self, *types, result='void', **more):
        call = method('Item', 'Call', types, result=result, **more)
        item = record('Item', methods=[call])
        return item, policy(item).method(item, call)

    def test_by_value_argument_is_an_address_or_number(self):
        item, binding = self.bind('const Unknown::Kind')
        self.assertIsNone(binding.reason)
        self.assertIn('OCCTBinding::FromAddress<Unknown::Kind>(p0)', _forward(item, binding, binding.parameters, 'Call'))

    def test_libstdcxx_stream_flags_are_qualified(self):
        item, binding = self.bind('const _Ios_Openmode')
        self.assertIn('OCCTBinding::FromAddress<std::_Ios_Openmode>(p0)', _forward(item, binding, binding.parameters, 'Call'))

    def test_by_value_result_is_a_registered_native_object(self):
        item, binding = self.bind(result='std::shared_ptr<Unknown>')
        self.assertEqual((None, raw_pointers.OBJECT, True), (binding.reason, binding.result, binding.borrowed_result))
        self.assertIn('NativeObject::Own($self->Call());', _forward(item, binding, [], 'Call'))

    def test_static_result_has_no_receiver(self):
        _, binding = self.bind(result='std::shared_ptr<Unknown>', static=True)
        self.assertEqual((None, False), (binding.reason, binding.borrowed_result))

    def test_initializer_list_and_absent_handle(self):
        item, binding = self.bind('std::initializer_list<double>')
        self.assertIn('OCCTBinding::InitializerList<double>(p0)', _forward(item, binding, binding.parameters, 'Call'))
        item, binding = self.bind('opencascade::handle<Absent> &&')
        self.assertIn('opencascade::handle<Absent>::DownCast(p0)', _forward(item, binding, binding.parameters, 'Call'))

    def test_array_reference_result_is_an_address(self):
        _, binding = self.bind(result='_JBTYPE (&)[16]')
        self.assertEqual((None, raw_pointers.ADDRESS), (binding.reason, binding.result))

    def test_constructor_stream_is_kept_by_the_proxy(self):
        call = method('Reader', 'Reader', ['Standard_IStream &'], kind='CXXConstructorDecl')
        reader = record('Reader', methods=[call])
        reader.storage_fields = [Field('myStream', 'Standard_IStream &', canonical_type='std::istream &')]
        binding = policy(reader).method(reader, call)
        self.assertEqual((None, ['p0']), (binding.reason, binding.retained_shares))
        self.assertIn('return new Reader(p0.Input());', '\n'.join(_value(reader, [binding], ON, [], 'Policy')))


class Fields(unittest.TestCase):
    def fields(self, declaration, *others):
        item = record('Item')
        item.field_declarations = [declaration]
        rules = policy(item, *others)
        return item, {b.method.kind: b for b in rules.field_methods(item)}

    def test_unmapped_field_is_an_address(self):
        item, rows = self.fields(Field('data', 'Hidden', canonical_type='Hidden', readable=True, writable=True))
        self.assertIn('ToAddress(std::addressof($self->data))', _forward(item, rows['FieldRead'], [], 'x'))
        self.assertIn('$self->data = *reinterpret_cast<const', _forward(item, rows['FieldWrite'], rows['FieldWrite'].parameters, 'x'))

    def test_unreadable_object_is_a_non_owning_proxy(self):
        item, rows = self.fields(Field('part', 'Part', canonical_type='Part', readable=False, writable=False), record('Part', False))
        self.assertTrue(rows['FieldRead'].reference_result)
        self.assertIn('return const_cast<Part &>(', _forward(item, rows['FieldRead'], [], 'x'))


class Variadic(unittest.TestCase):
    def test_counted_calls_only_by_rule(self):
        call = method('Dump', 'InitRealValues', ['int', 'int &', 'int'], result='bool', static=True, variadic=True)
        dump = record('Dump', methods=[call])
        rules = policy(dump)
        self.assertEqual({2}, set(rules._variadic_parameters(call)))
        text = rules._variadic_parameters(call)[2][1]
        self.assertTrue(text.startswith('OCCTBinding::VariadicCount(p2), OCCTBinding::VariadicPointer(p2, 0), '))
        self.assertTrue(text.endswith('VariadicPointer(p2, 31)'))
        other = method('Dump', 'Other', ['int'], variadic=True)
        self.assertIn('calling protocol', policy(record('Dump', methods=[other])).method(dump, other).reason)


if __name__ == '__main__':
    unittest.main()
