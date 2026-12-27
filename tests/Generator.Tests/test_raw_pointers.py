"""Caller-owned raw pointers (D179 batch 4). Synthetic records only."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "generator"))
from occtwrap import raw_pointers
from occtwrap.emit import _forward
from occtwrap.model import Field, Method, Parameter, Record
from occtwrap.overloads import managed_parameter
from occtwrap.policy import Policy


def configuration(enabled=True):
    return {"exclude_types": [], "type_policy": {"transient_root": "Standard_Transient"},
            "auto_call_borrowed_transients": True, "auto_value_pointer_parameters": True, "auto_raw_pointers": enabled}


def value(name, fields=()):
    return Record(name, name, name + '.hxx', 'Geometry', storage_fields=list(fields), storage_complete=True, default_constructible=True)


def transient(name, fields=()):
    return Record(name, name, name + '.hxx', 'Geometry', bases=['Standard_Transient'], storage_bases=['Standard_Transient'],
                  storage_fields=list(fields), storage_complete=True)


def method(owner, name, types, static=False, kind='CXXMethodDecl', result='void'):
    parameters = [Parameter('p' + str(i), t) for i, t in enumerate(types)]
    return Method(name, kind, '' if kind == 'CXXConstructorDecl' else result, parameters,
                  f'{owner}::{name}({", ".join(types)})', static=static, native_symbol='?' + name, definition_available=True)


def bind(owner, call, *others, enabled=True):
    owner.methods.append(call)
    root = Record('Standard_Transient', 'Standard_Transient', 'Standard_Transient.hxx', 'Foundation', transient=True, storage_complete=True)
    return Policy(configuration(enabled), [root, owner, *others], []).method(owner, call)


class RawPointers(unittest.TestCase):
    def test_numeric_pointer_of_a_call_scoped_receiver_is_a_pinned_array(self):
        owner = value('Math', [Field('myCount', 'int')])
        call = method('Math', 'Sum', ['const double *', 'int *', 'char *', 'int'])
        binding = bind(owner, call)
        self.assertIsNone(binding.reason)
        self.assertEqual(['OCCTBinding::DoubleArray', 'OCCTBinding::Int32Elements', 'OCCTBinding::ByteElements', 'int'],
                         [p.type for p in binding.parameters])
        self.assertIn('$self->Sum(reinterpret_cast<const double *>(p0.data), reinterpret_cast<int *>(p1.data), '
                      'reinterpret_cast<char *>(p2.data), p3)', _forward(owner, binding, binding.parameters, 'Sum'))
        self.assertEqual(['double[]', 'int[]', 'byte[]', 'int'],
                         [managed_parameter(p.type, 'win-x64') for p in binding.parameters])

    def test_an_address_that_may_outlive_the_call_is_not_a_pinned_array(self):
        keeper = value('Keeper', [Field('myData', 'double *', canonical_type='double *')])
        self.assertEqual(raw_pointers.ADDRESS, bind(keeper, method('Keeper', 'Set', ['double *'])).parameters[0].type)
        plain = value('Plain', [Field('myCount', 'int')])
        self.assertEqual(raw_pointers.ADDRESS, bind(plain, method('Plain', 'Plain', ['double *'], kind='CXXConstructorDecl')).parameters[0].type)
        alias = bind(value('Plain', [Field('myCount', 'int')]), method('Plain', 'Find', ['const double *'], result='const double *'))
        self.assertEqual((raw_pointers.ADDRESS, raw_pointers.ADDRESS), (alias.parameters[0].type, alias.result))

    def test_void_opaque_function_and_multilevel_pointers_are_addresses(self):
        owner = value('Host', [Field('myCount', 'int')])
        types = ['void *const', 'HWND__ *', 'const int **', 'int (*const)(double)', 'const char *&', 'void *const &']
        binding = bind(owner, method('Host', 'Use', types, static=True))
        self.assertIsNone(binding.reason)
        self.assertEqual([raw_pointers.ADDRESS] * 4 + [raw_pointers.ADDRESS + ' &', raw_pointers.ADDRESS], [p.type for p in binding.parameters])
        text = _forward(owner, binding, binding.parameters, 'Use')
        for expected in ('reinterpret_cast<void *>(p0)', 'reinterpret_cast<HWND__ *>(p1)', 'reinterpret_cast<const int **>(p2)',
                         'reinterpret_cast<int (*)(double)>(p3)', 'OCCTBinding::AddressReference<const char *>(p4).Pointer()',
                         'reinterpret_cast<void *>(p5)'):
            self.assertIn(expected, text)
        self.assertEqual('ref nint', managed_parameter(binding.parameters[4].type, 'win-x64'))

    def test_unindexed_nested_pointee_is_qualified_by_the_symbol(self):
        for symbol, pointee, expected in (('??0Scope@@QEAA@PEBVNull@0@N@Z', 'Null', 'const Scope::Null *'),
                                          ('_ZN5ScopeC1EPKNS_4NullEd', 'Null', 'const Scope::Null *'),
                                          ('?Use@Scope@@QEAAXPEBUHWND__@@@Z', 'HWND__', 'const HWND__ *'),
                                          ('_ZN5Scope3UseEPK6HWND__', 'HWND__', 'const HWND__ *'),
                                          ('_ZN5Scope3UseEPb', 'bool', 'const bool *')):
            owner = value('Scope', [Field('myCount', 'int')])
            call = method('Scope', 'Use', ['const ' + pointee + ' *'])
            call.native_symbol = symbol
            self.assertEqual(expected, bind(owner, call).raw_pointers[0]['native_type'], symbol)

    def test_system_v_va_list_argument_is_spelled_through_the_builtin_type(self):
        from occtwrap import raw_pointers
        mapping = {'kind': 'address', 'native_type': '__va_list_tag *', 'mapped_type': raw_pointers.ADDRESS}
        self.assertEqual('*reinterpret_cast<__builtin_va_list *>(theArgs)', raw_pointers.argument(mapping, 'theArgs'))

    def test_pointer_results_and_fields_are_addresses_that_are_never_dereferenced(self):
        owner = value('Buffer', [Field('myCount', 'int')])
        binding = bind(owner, method('Buffer', 'Data', [], result='const unsigned char *'))
        self.assertEqual(raw_pointers.ADDRESS, binding.result)
        self.assertIn('return OCCTBinding::ToAddress($self->Data());', _forward(owner, binding, [], 'Data'))
        holder = value('Holder')
        holder.field_declarations = [Field('Next', 'Holder *', canonical_type='Holder *', readable=True, writable=True)]
        root = Record('Standard_Transient', 'Standard_Transient', 'Standard_Transient.hxx', 'Foundation', transient=True, storage_complete=True)
        read, write = Policy(configuration(), [root, holder], []).field_methods(holder)
        self.assertEqual((None, None), (read.reason, write.reason))
        self.assertIn('return OCCTBinding::ToAddress($self->Next);', _forward(holder, read, [], 'GetField_Next'))
        self.assertIn('= reinterpret_cast<std::remove_reference_t<decltype($self->Next)>>(value);',
                      _forward(holder, write, write.parameters, 'SetField_Next'))

    def test_reviewed_void_pointer_is_the_proxy_of_its_class_and_kept(self):
        # D187: DrawFairCurve_Batten keeps a FairCurve_Batten as void * and only ever casts it back.
        root = Record('Standard_Transient', 'Standard_Transient', 'Standard_Transient.hxx', 'Foundation', transient=True, storage_complete=True)
        batten = value('Batten', [Field('myCount', 'int'), Field('myCurve', 'Curve *', canonical_type='Curve *')])
        owner = value('Drawable', [Field('myBatten', 'void *', canonical_type='void *')])
        call = method('Drawable', 'Drawable', ['void *const'], kind='CXXConstructorDecl')
        other = method('Drawable', 'Use', ['void *const'])
        owner.methods += [call, other]
        rules = {call.signature: {'p0': 'Batten'}}
        policy = Policy(configuration() | {'auto_opaque_references': True, 'typed_void_pointers': rules}, [root, owner, batten], [])
        binding = policy.method(owner, call)
        self.assertIsNone(binding.reason)
        self.assertEqual('Batten *', binding.parameters[0].type)
        self.assertEqual(('object', True), (binding.raw_pointers[0]['kind'], binding.raw_pointers[0]['retained']))
        self.assertEqual(raw_pointers.ADDRESS, policy.method(owner, other).parameters[0].type)
        self.assertEqual([], raw_pointers.unused_typed_addresses(policy))
        unused = Policy(configuration() | {'auto_opaque_references': True, 'typed_void_pointers': {'Drawable::Drawable(int)': {'p0': 'Batten'}}},
                        [root, owner, batten], [])
        self.assertEqual(['Drawable::Drawable(int) p0'], raw_pointers.unused_typed_addresses(unused))
        wrong = Policy(configuration() | {'auto_opaque_references': True, 'typed_void_pointers': {call.signature: {'p0': 'Missing'}}},
                       [root, owner, batten], [])
        with self.assertRaisesRegex(ValueError, 'Typed void pointer rule'):
            wrong.method(owner, call)

    def test_class_rule_types_the_void_pointers_of_every_method(self):
        # D189: HLRBRep_CurvePtr is void *, spelled through the typedef, as void *const or, in a template instance, void *const &.
        root = Record('Standard_Transient', 'Standard_Transient', 'Standard_Transient.hxx', 'Foundation', transient=True, storage_complete=True)
        curve = value('Curve', [Field('myCount', 'int'), Field('myNext', 'Curve *', canonical_type='Curve *')])
        tool = value('Tool', [Field('myCurve', 'void *', canonical_type='void *')])
        static = method('Tool', 'Value', ['void *const', 'double'], static=True)
        alias = method('Tool', 'Perform', ['const HLRBRep_CurvePtr &'])
        kept = method('Tool', 'Initialize', ['void *const &'])
        other = method('Tool', 'Count', ['int'])
        tool.methods += [static, alias, kept, other]
        policy = Policy(configuration() | {'auto_opaque_references': True, 'typed_void_pointers': {'Tool': {'p0': 'Curve'}}}, [root, tool, curve], [])
        with self.assertRaisesRegex(ValueError, 'Typed void pointer rule'):
            raw_pointers.typed_address(policy, other, other.parameters[0])
        bound = [policy.method(tool, item) for item in (static, alias, kept)]
        self.assertEqual([None] * 3, [b.reason for b in bound])
        self.assertEqual(['Curve *'] * 3, [b.parameters[0].type for b in bound])
        self.assertEqual([('object', False), ('object', True), ('object_slot', True)],
                         [(b.raw_pointers[0]['kind'], b.raw_pointers[0]['retained']) for b in bound])
        self.assertEqual('p0', raw_pointers.argument(bound[1].raw_pointers[0], 'p0'))
        self.assertEqual('OCCTBinding::PointerSlot(p0)', raw_pointers.argument(bound[2].raw_pointers[0], 'p0'))
        self.assertEqual([], raw_pointers.unused_typed_addresses(policy))
        unused = Policy(configuration() | {'typed_void_pointers': {'Tool': {'p9': 'Curve'}, 'Elsewhere': {'p0': 'Curve'}}}, [root, tool, curve], [])
        self.assertEqual(['Tool p9'], raw_pointers.unused_typed_addresses(unused))

    def test_a_named_numeric_class_is_one_object_and_not_an_array(self):
        # D189: HLRBRep_Curve keeps a pointer to one HLRAlgo_Projector, whose fields are all numbers.
        projector = value('Projector', [Field('myFocus', 'double')])
        owner = value('Curve', [Field('myProj', 'const Projector *', canonical_type='const Projector *')])
        call = method('Curve', 'SetProjector', ['const Projector *'])
        root = Record('Standard_Transient', 'Standard_Transient', 'Standard_Transient.hxx', 'Foundation', transient=True, storage_complete=True)
        plain = Policy(configuration() | {'auto_opaque_references': True}, [root, owner, projector], []).method(owner, call)
        self.assertEqual(raw_pointers.ADDRESS, plain.parameters[0].type)
        typed = Policy(configuration() | {'auto_opaque_references': True, 'single_object_types': ['Proj*']}, [root, owner, projector], []).method(owner, call)
        self.assertEqual('const Projector *', typed.parameters[0].type)
        self.assertTrue(typed.raw_pointers[0]['retained'])

    def test_transient_pointer_is_a_nullable_pinned_handle(self):
        node = transient('Node')
        owner = value('Walker', [Field('myCount', 'int')])
        binding = bind(owner, method('Walker', 'Visit', ['Node *']), node)
        self.assertIsNone(binding.reason)
        self.assertEqual('const opencascade::handle<Node> &', binding.parameters[0].type)
        text = _forward(owner, binding, binding.parameters, 'Visit')
        self.assertIn('static_cast<Node*>(OCCT_callBorrowed_0.get())', text)
        self.assertNotIn('IsNull', text)
        constant = bind(value('Walker', [Field('myCount', 'int')]), method('Walker', 'Visit', ['Node *const &']), transient('Node'))
        self.assertEqual('const opencascade::handle<Node> &', constant.parameters[0].type)
        keeper = value('Keeper', [Field('myNode', 'Node *', canonical_type='Node *')])
        self.assertIn('needs a receiver-held Handle', bind(keeper, method('Keeper', 'Set', ['Node *']), transient('Node')).reason)

    def test_approved_value_classes_template_arguments_and_disabled_rule_are_untouched(self):
        vector = value('Vector', [Field('x', 'double'), Field('y', 'double[2]')])
        point = value('Point', [Field('myVector', 'Vector')])
        box = value('Box', [Field('mySize', 'double')])
        corners = bind(box, method('Box', 'GetVertex', ['Point *']), point, vector)  # gp_Pnt theP[8]
        self.assertEqual(raw_pointers.ADDRESS, corners.parameters[0].type)
        point = value('Point', [Field('myName', 'TCollection_AsciiString')])
        owner = value('Math', [Field('myCount', 'int')])
        binding = bind(owner, Method('Many', 'CXXMethodDecl', 'void', [Parameter('p0', 'const Point *'), Parameter('theNbPoints', 'int')],
                                     'Math::Many(const Point *,int)', native_symbol='?Many'), point)
        self.assertIn(raw_pointers.RAW_REASON, binding.reason)  # An array of proxies is a separate mapping.
        self.assertIsNone(raw_pointers.shape('Map<Node *> &'))
        self.assertIsNone(raw_pointers.shape('int (*)(const char *, ...)'))
        self.assertIn(raw_pointers.RAW_REASON, bind(value('Math'), method('Math', 'Sum', ['double *']), enabled=False).reason)

    def test_constant_pointer_alias_and_established_overload_names(self):
        from occtwrap.overloads import select
        from occtwrap.type_names import TypeNames
        names = TypeNames([{'name': 'Ptr', 'type': 'T *'}, {'name': 'Call', 'type': 'int (*)(double)'}])
        self.assertEqual(['T *const &', 'T * &', 'int (*const)(double)', 'const double &'],
                         [names.resolve(s) for s in ('const Ptr &', 'Ptr &', 'const Call', 'const double &')])
        owner = value('Owner', [Field('myCount', 'int')])
        handle = bind(owner, method('Owner', 'Set', ['const opencascade::handle<Node> &']), transient('Node'))
        pointer = bind(owner, method('Owner', 'Set', ['Node *']), transient('Node'))
        chosen = {b.method.parameters[0].type: b for b in select([pointer, handle], 'Geometry', 'Owner', 'win-x64', [])}
        self.assertEqual({}, chosen['const opencascade::handle<Node> &'].overload_aliases)
        self.assertEqual(['SetMutable'], [row['managed_name'] for row in chosen['Node *'].overload_aliases.values()])


if __name__ == '__main__':
    unittest.main()
