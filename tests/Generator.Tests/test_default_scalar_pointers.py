"""Deferred tests; no execution requested for this source-only batch."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'generator'))
from occtwrap.model import Method, Parameter, Record
from occtwrap.policy import Policy
from occtwrap.emit import _value
from occtwrap.default_scalar_pointers import unresolved_form


class DefaultScalarPointers(unittest.TestCase):
    def fixture(self, pointer='bool *', default='<native-default>'):
        params = [Parameter('First', 'double &'), Parameter('Last', 'double &'),
                  Parameter('stored', pointer, default)]
        method = Method('Lookup', 'CXXMethodDecl', 'double', params, 'Tool::Lookup(double &,double &,bool *)',
                        static=True, linkage='installed_native_export', native_symbol='?Lookup')
        record = Record('Tool', 'Tool', 'Tool.hxx', 'Foundation', methods=[method])
        config = {'omit_default_scalar_pointers': True, 'exclude_types': [],
                  'type_policy': {'transient_root': 'Standard_Transient'}}
        policy = Policy(config, [record], [])
        return record, policy, method

    def test_omission_preserves_native_identity_and_output_refs(self):
        record, policy, method = self.fixture()
        before = deepcopy(method)
        binding = policy.method(record, method)
        self.assertIsNone(binding.reason)
        self.assertEqual(['First', 'Last'], [parameter.name for parameter in binding.parameters])
        self.assertEqual(before, method)
        self.assertEqual('bool *', binding.omitted_default_parameters[0]['native_type'])
        self.assertEqual('not_mapped', binding.omitted_default_parameters[0]['explicit_pointer_form'])
        code = '\n'.join(_value(record, [binding], policy.config, [], 'OCCTBinding::DefaultOwnerPolicy'))
        self.assertIn('Tool::Lookup(First, Last)', code)
        self.assertNotIn('Tool::Lookup(First, Last,', code)
        self.assertNotIn('nullptr', code)

    def test_required_pointer_has_no_omission_form(self):
        record, policy, method = self.fixture(default=None)
        binding = policy.method(record, method)
        self.assertIsNotNone(binding.reason)
        self.assertIsNone(binding.omitted_default_parameters)

    def test_object_void_volatile_and_multilevel_pointers_remain_pending(self):
        for spelling in ('void *', 'Thing *', 'bool **', 'volatile bool *', 'bool * &'):
            with self.subTest(spelling=spelling):
                record, policy, method = self.fixture(pointer=spelling)
                binding = policy.method(record, method)
                self.assertIsNotNone(binding.reason)
                self.assertIsNone(binding.omitted_default_parameters)

    def test_supported_utf8_pointer_is_not_removed(self):
        record, policy, method = self.fixture(pointer='const char *')
        binding = policy.method(record, method)
        self.assertIsNone(binding.reason)
        self.assertEqual(3, len(binding.parameters))
        self.assertIsNone(binding.omitted_default_parameters)

    def test_only_trailing_defaults_can_be_omitted(self):
        record, policy, method = self.fixture()
        method.parameters.append(Parameter('required', 'int'))
        binding = policy.method(record, method)
        self.assertIsNotNone(binding.reason)
        self.assertIsNone(binding.omitted_default_parameters)

    def test_explicit_pointer_form_remains_in_the_pending_ledger(self):
        record, policy, method = self.fixture()
        binding = policy.method(record, method)
        row = unresolved_form(binding, 'Foundation', 'Tool')
        self.assertEqual(method.signature, row['identity'])
        self.assertEqual(3, row['parameter_count'])
        self.assertIn('remain unmapped', row['reason'])


if __name__ == '__main__': unittest.main()
