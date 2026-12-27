"""Named C# operators retain native calls, mutation and safe reference copies."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'generator'))
from occtwrap.model import Method, Parameter, Record
from occtwrap.policy import Policy
from occtwrap.emit import _value, _namespace
from occtwrap.overloads import select


class Operators(unittest.TestCase):
    def setUp(self):
        self.record = Record('Value', 'Value', 'Value.hxx', 'Foundation')
        self.policy = Policy({'exclude_types': [], 'type_policy': {'transient_root': 'Transient'}}, [self.record], [])

    def method(self, name, result='Value', parameters=(), const=True):
        return Method(name, 'CXXMethodDecl', result, list(parameters),
                      'Value::' + name + '(' + ','.join(p.type for p in parameters) + ')', const=const)

    def test_arithmetic_comparison_and_compound_assignment_use_explicit_names(self):
        for name, result, parameters, expected in [
            ('operator+', 'Value', [Parameter('other', 'const Value &')], 'OperatorAdd'),
            ('operator-', 'Value', [], 'OperatorSubtract'),
            ('operator*', 'Value', [Parameter('scale', 'double')], 'OperatorMultiply'),
            ('operator==', 'bool', [Parameter('other', 'const Value &')], 'OperatorEqual'),
            ('operator+=', 'Value &', [Parameter('other', 'const Value &')], 'OperatorAddAssign')]:
            with self.subTest(operator=name):
                binding = self.policy.method(self.record, self.method(name, result, parameters))
                self.assertIsNone(binding.reason)
                self.assertEqual(expected, binding.name)
                support = []
                text = '\n'.join(_value(self.record, [binding], {}, support, 'OCCTBinding::DefaultOwnerPolicy'))
                self.assertIn('%rename('+expected+')', text)
                self.assertIn('$self->'+name+'(', text)
                self.assertEqual(result.endswith('&'), binding.copy_return)
                self.assertEqual(expected, support[0]['managed_name'])
                self.assertEqual('Value' if result == 'Value &' else result, binding.result)

    def test_dereference_allocation_and_noncopyable_aliases_remain_explicit_pending_categories(self):
        for name, result, parameters in [('operator*', 'Value &', []),
                                         ('operator new', 'void *', [Parameter('size', 'size_t')])]:
            with self.subTest(operator=name):
                self.assertIsNotNone(self.policy.method(self.record, self.method(name, result, parameters)).reason)
        self.record.copyable = False
        binding = self.policy.method(self.record, self.method('operator+=', 'Value &', [Parameter('other', 'const Value &')]))
        self.assertIn('copy/Handle policy', binding.reason)

    def test_subscript_const_and_mutable_calls_remain_distinct_and_copy_references(self):
        bindings = []
        for const in (True, False):
            binding = self.policy.method(self.record, self.method('operator[]', 'Value &', [Parameter('index','int')], const=const))
            self.assertIsNone(binding.reason)
            self.assertTrue(binding.copy_return)
            self.assertEqual('Value', binding.result)
            self.assertEqual('OperatorIndex' if const else 'OperatorIndexMutable', binding.name)
            text = '\n'.join(_value(self.record, [binding], {}, [], 'OCCTBinding::DefaultOwnerPolicy'))
            self.assertIn('$self->operator[](index)', text)
            bindings.append(binding)
        rejected = []
        self.assertEqual(2, len(select(bindings, 'Foundation', 'Value', 'win-x64', rejected)))
        self.assertEqual([], rejected)

    def test_subscript_does_not_open_raw_pointer_noncopyable_or_invalid_member_forms(self):
        parameter = [Parameter('index','int')]
        self.assertIn('raw pointer', self.policy.method(self.record, self.method('operator[]','Value *',parameter)).reason)
        self.record.copyable = False
        self.assertIn('copy/Handle policy', self.policy.method(self.record,self.method('operator[]','Value &',parameter)).reason)
        self.assertIn('C++17 subscript', self.policy.method(None,self.method('operator[]','double',parameter)).reason)
        self.assertIn('C++17 subscript', self.policy.method(self.record,self.method('operator[]','double',[])).reason)

    def test_deleted_private_or_unlinkable_operator_does_not_bypass_existing_safety(self):
        for property, value in [('deleted', True), ('access', 'private'), ('linkage', 'missing_native_definition')]:
            method = self.method('operator+', 'double', [Parameter('number', 'double')])
            setattr(method, property, value)
            self.assertIsNotNone(self.policy.method(self.record, method).reason)

    def test_conversion_operators_use_explicit_native_calls_and_safe_return_copies(self):
        for result in ('bool', 'double', 'const Value &'):
            method = Method('operator '+result, 'CXXConversionDecl', result, [], 'Value::operator '+result+'() const', const=True)
            binding = self.policy.method(self.record, method)
            self.assertIsNone(binding.reason)
            self.assertTrue(binding.name.startswith('OperatorConvertTo_'))
            text = '\n'.join(_value(self.record, [binding], {}, [], 'OCCTBinding::DefaultOwnerPolicy'))
            self.assertIn('$self->operator '+result+'()', text)
            self.assertEqual('&' in result, binding.copy_return)
        method = Method('operator void *', 'CXXConversionDecl', 'void *', [], 'Value::operator void *()')
        self.assertIn('raw pointer', self.policy.method(self.record, method).reason)
        method = Method('operator bool', 'CXXConversionDecl', 'bool', [], 'Value::operator bool() &&', ref_qualifier='&&')
        self.assertIn('ownership-transfer', self.policy.method(self.record, method).reason)

    def test_call_operator_keeps_native_arity_and_independent_reference_results(self):
        for result, parameters in [('const Value &', []), ('double', [Parameter('scale', 'double')])]:
            binding = self.policy.method(self.record, self.method('operator()', result, parameters))
            self.assertIsNone(binding.reason)
            self.assertEqual('OperatorCall', binding.name)
            self.assertEqual('&' in result, binding.copy_return)
            text = '\n'.join(_value(self.record, [binding], {}, [], 'OCCTBinding::DefaultOwnerPolicy'))
            self.assertIn('$self->operator()('+', '.join(p.name for p in parameters)+')', text)
        pointer = self.policy.method(self.record, self.method('operator()', 'Value *'))
        self.assertIn('raw pointer', pointer.reason)
        self.record.copyable = False
        reference = self.policy.method(self.record, self.method('operator()', 'Value &'))
        self.assertIn('copy/Handle policy', reference.reason)

    def test_assignment_bitwise_shift_and_increment_keep_native_calls_and_postfix_argument(self):
        for name, parameters, expected in [
            ('operator=', [Parameter('other','const Value &')], 'OperatorAssign'),
            ('operator&', [Parameter('other','const Value &')], 'OperatorAnd'),
            ('operator&=', [Parameter('other','const Value &')], 'OperatorAndAssign'),
            ('operator<<', [Parameter('amount','int')], 'OperatorShiftLeft'),
            ('operator>>', [Parameter('amount','int')], 'OperatorShiftRight'),
            ('operator<<=', [Parameter('amount','int')], 'OperatorShiftLeftAssign'),
            ('operator>>=', [Parameter('amount','int')], 'OperatorShiftRightAssign'),
            ('operator++', [], 'OperatorIncrement'), ('operator++', [Parameter('marker','int')], 'OperatorIncrement'),
            ('operator--', [], 'OperatorDecrement'), ('operator--', [Parameter('marker','int')], 'OperatorDecrement')]:
            with self.subTest(operator=name,arity=len(parameters)):
                binding=self.policy.method(self.record,self.method(name,'Value &',parameters,const=False))
                self.assertIsNone(binding.reason);self.assertEqual(expected,binding.name)
                text='\n'.join(_value(self.record,[binding],{},[],'OCCTBinding::DefaultOwnerPolicy'))
                self.assertIn('$self->'+name+'('+', '.join(p.name for p in parameters)+')',text)
                self.assertTrue(binding.copy_return)
        self.assertIn('address-of',self.policy.method(self.record,self.method('operator&','Value &',[])).reason)

    def test_free_binary_operator_calls_native_namespace_and_not_a_fictional_member(self):
        method = Method('operator+', 'FunctionDecl', 'Value',
                        [Parameter('first', 'const Value &'), Parameter('second', 'const Value &')], 'Math::operator+(Value,Value)')
        binding = self.policy.method(None, method)
        self.assertIsNone(binding.reason)
        text = '\n'.join(_namespace({'name': 'Math', 'module': 'Foundation'}, [binding], []))
        self.assertIn('Value OperatorAdd(', text)
        self.assertIn('Math::operator+(first, second)', text)

    def test_managed_name_collision_retains_named_native_and_operator_entries(self):
        native = self.policy.method(self.record, self.method('operator+', 'double', [Parameter('value', 'double')]))
        named = self.policy.method(self.record, self.method('OperatorAdd', 'double', [Parameter('value', 'double')]))
        excluded = []
        selected = select([native, named], 'Foundation', 'Value', 'win-x64', excluded)
        self.assertEqual(2, len(selected))
        self.assertEqual([], excluded)
        self.assertTrue(any(binding.overload_aliases for binding in selected))


if __name__ == '__main__':
    unittest.main()
