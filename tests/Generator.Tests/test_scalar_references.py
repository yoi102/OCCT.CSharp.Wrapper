"""Deferred regression cases for the scalar-reference write category."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'generator'))
from occtwrap.model import Method, Parameter, Record
from occtwrap.policy import Policy
from occtwrap.overloads import select
from occtwrap.scalar_references import assignments
from occtwrap.emit import _value, _handle, _namespace
from occtwrap.member_evidence import variants


class ScalarReferences(unittest.TestCase):
    def fixture(self, result='bool &', parameters=None, const=False, static=False):
        method = Method('Mode', 'CXXMethodDecl', result, parameters or [], 'Value::Mode()',
                        const=const, static=static, native_symbol='?Mode', linkage='visible_definition')
        record = Record('Value', 'Value', 'Value.hxx', 'Foundation', methods=[method])
        config = {'scalar_reference_setters': True, 'exclude_types': [],
                  'type_policy': {'transient_root': 'Standard_Transient'}}
        policy = Policy(config, [record], [])
        binding = policy.method(record, method)
        return record, policy, binding

    def test_same_original_slot_gains_write_form_and_keeps_getter(self):
        record, policy, binding = self.fixture()
        support = []
        text = '\n'.join(_value(record, [binding], policy.config, support, 'OCCTBinding::DefaultOwnerPolicy'))
        self.assertIn('bool OCCT_Auto_', text)
        self.assertIn('void SetMode(bool value)', text)
        self.assertIn('($self->Mode()) = value;', text)
        self.assertEqual(1, len(support))
        self.assertEqual(2, len(variants({'members': support})))
        self.assertIn('OCCT_AUTO_EXCEPTION(OCCTBinding::RecordMemberCall(', text)
        self.assertEqual('bool &', binding.method.result)
        self.assertEqual('bool', binding.result)

    def test_const_volatile_rvalue_pointer_and_object_references_do_not_qualify(self):
        for result in ('const bool &', 'bool const &', 'volatile bool &', 'bool &&', 'bool *&', 'Value &', 'bool'):
            with self.subTest(result=result):
                _, _, binding = self.fixture(result)
                self.assertIsNone(binding.scalar_reference)

    def test_handle_assignments_keep_null_guard_and_const_receiver_dispatch(self):
        record, policy, binding = self.fixture(const=True)
        text = '\n'.join(_handle(record, [binding], policy, [], 'OCCTBinding::DefaultOwnerPolicy'))
        self.assertIn('void SetMode(bool value) const', text)
        self.assertIn('if ($self->IsNull()) throw OCCTBinding::GuardNullObject', text)
        self.assertIn('(static_cast<const Value&>(**$self).Mode()) = value;', text)

    def test_real_native_setter_is_reserved_instead_of_replaced(self):
        _, _, binding = self.fixture()
        first = assignments([binding], reserved_names=['SetMode'])[binding.method.signature][0]
        self.assertTrue(first['name'].startswith('SetRefReturn_Mode_Native_'))
        self.assertEqual(first['name'], assignments([binding], reserved_names=['SetMode'])[binding.method.signature][0]['name'])

    def test_default_arguments_and_parameter_named_value_keep_original_invocation(self):
        parameters = [Parameter('value', 'int'), Parameter('index', 'int', '<native-default>')]
        record, policy, binding = self.fixture(parameters=parameters)
        selected = select([binding], 'Foundation', 'Value', 'win-x64', [])
        text = '\n'.join(_value(record, selected, policy.config, [], 'OCCTBinding::DefaultOwnerPolicy'))
        self.assertIn('void SetMode(int value, bool reference_value)', text)
        self.assertIn('void SetMode(int value, int index, bool reference_value)', text)
        self.assertIn('($self->Mode(value)) = reference_value;', text)
        self.assertIn('($self->Mode(value, index)) = reference_value;', text)

    def test_namespace_assignments_call_original_function_and_never_expose_reference(self):
        _, _, binding = self.fixture(static=True)
        text = '\n'.join(_namespace({'name': 'Value', 'module': 'Foundation'}, [binding], []))
        self.assertIn('static void SetMode(bool value)', text)
        self.assertIn('(Value::Mode()) = value;', text)
        # SWIG directives name the generated helper; the native call body must not invent a setter.
        self.assertNotIn('Value::SetMode(', text.split('%inline %{')[1])
        self.assertNotIn(' Value::SetMode(', text)


if __name__ == '__main__': unittest.main()
