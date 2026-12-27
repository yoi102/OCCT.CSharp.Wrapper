"""Approved enum reference ABI is shared by ordinary methods and containers."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'generator'))
from occtwrap.model import Method, Parameter
from occtwrap.policy import Policy
from occtwrap.overloads import managed_parameter, select


class EnumReferences(unittest.TestCase):
    def setUp(self):
        self.policy = Policy({'exclude_types': [], 'type_policy': {'transient_root': 'Transient'}}, [],
                             [{'name':'Phase','members':[{'name':'Idle','value':-2}]}])

    def test_const_and_mutable_references_are_admitted_with_distinct_managed_contracts(self):
        for spelling, expected in [('const Phase &','Phase'), ('Phase &','ref Phase')]:
            self.assertIsNone(self.policy.type_reason(spelling, parameter=True))
            self.assertEqual(expected, managed_parameter(spelling, 'win-x64', self.policy.enums))

    def test_ref_overload_cannot_be_removed_as_a_const_or_value_duplicate(self):
        bindings = [self.policy.method(None, Method('Use','FunctionDecl','void',[Parameter('value', spelling)],
                                                   'Use('+spelling+')'))
                    for spelling in ('const Phase &', 'Phase &')]
        excluded = []
        self.assertEqual(2, len(select(bindings, 'Foundation', 'Functions', 'win-x64', excluded, enums=self.policy.enums)))
        self.assertEqual([], excluded)

    def test_reference_does_not_bypass_unsupported_enum_width_validation(self):
        policy = Policy({'exclude_types': [], 'type_policy': {'transient_root':'Transient'}}, [],
                        [{'name':'Wide','fixed_underlying_type':'unsigned __int128','members':[{'name':'Large','value':2**100}]}])
        self.assertIn('width',policy.type_reason('Wide &', parameter=True))


if __name__ == '__main__':
    unittest.main()
