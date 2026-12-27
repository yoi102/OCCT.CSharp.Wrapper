from pathlib import Path
import sys
from types import SimpleNamespace
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'generator'))
from occtwrap.canonical_types import apply_results, explicit_type_spelling
from occtwrap.type_names import normalize_index_types


class CanonicalResults(unittest.TestCase):
    def expand(self, value):
        return explicit_type_spelling(value, lambda item: item.spelling,
            lambda item: len(item.arguments) if hasattr(item, 'arguments') else -1,
            lambda item, position: item.arguments[position], lambda item: item.pointee)

    def test_omitted_defaults_use_semantic_template_arguments_including_nested_types(self):
        scalar = SimpleNamespace(kind=22, spelling='double')
        vector = SimpleNamespace(kind=105, spelling='math_VectorBase<>', arguments=[scalar])
        optional = SimpleNamespace(kind=105, spelling='std::optional<math_VectorBase<>>', arguments=[vector])
        self.assertEqual('math_VectorBase<double>', self.expand(vector))
        self.assertEqual('std::optional<math_VectorBase<double>>', self.expand(optional))
        # The same printed spelling can denote a different specialization in
        # another TU. Its actual CXType argument, not its name, is authoritative.
        vector.arguments = [SimpleNamespace(kind=17, spelling='int')]
        self.assertEqual('math_VectorBase<int>', self.expand(vector))

    def test_reference_pointer_and_outer_const_qualifiers_are_preserved(self):
        vector = SimpleNamespace(kind=105, spelling='const math_VectorBase<>',
                                 arguments=[SimpleNamespace(kind=22, spelling='double')])
        for kind, suffix in ((101, ' *const'), (103, ' &'), (104, ' &&')):
            with self.subTest(kind=kind):
                value = SimpleNamespace(kind=kind, spelling=vector.spelling+suffix, pointee=vector)
                self.assertEqual('const math_VectorBase<double>'+suffix, self.expand(value))

    def test_unmeasured_defaults_and_nested_declaration_identity_are_not_guessed(self):
        unknown = SimpleNamespace(kind=0, spelling='')
        for spelling in ('Buffer<>', 'Buffer<>::Iterator'):
            with self.subTest(spelling=spelling):
                self.assertEqual(spelling, self.expand(SimpleNamespace(kind=105, spelling=spelling, arguments=[unknown])))

    def test_existing_nontype_arguments_are_preserved_while_nested_type_defaults_expand(self):
        vector = SimpleNamespace(kind=105, spelling='math_VectorBase<>',
                                 arguments=[SimpleNamespace(kind=22, spelling='double')])
        value = SimpleNamespace(kind=105, spelling='Fixed<math_VectorBase<>, 4>',
                                arguments=[vector, SimpleNamespace(kind=0, spelling='')])
        self.assertEqual('Fixed<math_VectorBase<double>, 4>', self.expand(value))

    def test_canonical_result_is_not_rebound_to_a_later_same_named_record(self):
        methods = [{'name': 'Calculate', 'native_symbol': 'actual-function', 'signature': 'Ops::Calculate()',
                    'result': 'Result', 'parameters': []}]
        apply_results(methods, {'actual-function': 'Original::Result'})
        index = {'records': [{'qualified_name': name, 'methods': [], 'bases': []} for name in ('Original::Result', 'Ops::Result')],
                 'aliases': [], 'enums': [], 'scopes': [{'name': 'Ops', 'methods': methods}]}
        normalized = normalize_index_types(index)
        self.assertEqual('Original::Result', normalized['scopes'][0]['methods'][0]['result'])
        self.assertEqual('Result', index['scopes'][0]['methods'][0]['result'])

    def test_missing_semantic_result_cannot_silently_fall_back_to_lexical_lookup(self):
        for results in ({}, {'function': ''}):
            with self.subTest(results=results), self.assertRaisesRegex(ValueError, 'not observed'):
                apply_results([{'native_symbol': 'function', 'signature': 'Ops::Function()'}], results)


if __name__ == '__main__':
    unittest.main()
