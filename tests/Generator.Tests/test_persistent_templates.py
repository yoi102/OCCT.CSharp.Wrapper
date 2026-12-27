from copy import deepcopy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'generator'))
from occtwrap.persistent_templates import parent_scope, resolve_base, concrete_access, semantic_match


class PersistentTemplateIdentityTests(unittest.TestCase):
    def test_scope_walk_does_not_split_namespaces_inside_template_arguments(self):
        self.assertEqual('Outer<ns::Element>', parent_scope('Outer<ns::Element>::Simple<occ::handle<T>>'))
        self.assertEqual('Outer', parent_scope('Outer::Simple<ns::Element>'))
        self.assertEqual('', parent_scope('Outer<ns::Element>'))

    def test_base_lookup_uses_exact_declarations_and_nearest_lexical_context(self):
        names = {'Outer<T>::Static', 'Static', 'Outer<T>::Simple<int>'}
        self.assertEqual('Outer<T>::Static', resolve_base('Static', 'Outer<T>::Simple<int>', names, {}))
        self.assertEqual('Outer<T>::Static', resolve_base('Outer<T>::Static', 'Public', names, {}))
        with self.assertRaisesRegex(ValueError, 'not closed'):
            resolve_base('Missing<int>', 'Public', names, {})

    def test_defaults_are_resolved_only_by_supplied_semantic_identity(self):
        names = {'Base<T, RealDefault>'}
        with self.assertRaisesRegex(ValueError, 'not closed'):
            resolve_base('Base<T>', 'Public', names, {})
        self.assertEqual('Base<T, RealDefault>', resolve_base('Base<T>', 'Public', names,
            {'Base<T>': 'Base<T, RealDefault>'}))

    def test_private_primary_is_not_made_public_by_implicit_specialization(self):
        row = {'identity': 'Outer::Private<T>', 'node': {'name': 'Private'}, 'lexical_access_in_parent': None,
               'declaration_contexts': [{'kind': 'ClassTemplateDecl', 'name': 'Private', 'access_in_parent': 'private'}]}
        self.assertFalse(concrete_access(row, {'lexical_access_in_parent': None}))
        self.assertFalse(concrete_access({'identity': 'Outer::Unknown', 'node': {'name': 'Unknown'}}, {}))

    def test_public_nested_template_requires_explicit_public_lexical_evidence(self):
        row = {'identity': 'Outer::Public<T>', 'node': {'name': 'Public'},
               'declaration_contexts': [{'kind': 'ClassTemplateDecl', 'name': 'Public', 'access_in_parent': 'public'}]}
        self.assertTrue(concrete_access(row, {}))
        row['declaration_contexts'].insert(0, {'name': 'Parent', 'access_in_parent': 'private'})
        self.assertFalse(concrete_access(row, {}))

    def observations(self):
        return [{'identity': 'Outer::Base<T, ActualDefault>', 'source_sha256': 'source',
                 'node': {'name': 'Base', 'loc': {'offset': 123}}, 'template_arguments': ['T', 'ActualDefault']}]

    def semantic(self):
        return {'source': {'sha256': 'explicit-declaration', 'offset': 999},
                'specialized_template': {'source': {'sha256': 'source', 'offset': 123}},
                'name': 'Base', 'canonical_type': 'Outer::Base<T>',
                'template_arguments': [{'canonical_type': 'T'}, {'canonical_type': 'ActualDefault'}]}

    def test_omitted_default_matches_actual_arguments_and_original_primary_location(self):
        row, observations = self.semantic(), self.observations()
        before = deepcopy((row, observations))
        self.assertEqual('Outer::Base<T, ActualDefault>', semantic_match(row, observations)['identity'])
        self.assertEqual(before, (row, observations))

    def test_matching_printed_name_cannot_replace_missing_primary_location(self):
        row, observations = self.semantic(), self.observations()
        row['canonical_type'] = observations[0]['identity']
        row['specialized_template']['source']['offset'] += 1
        with self.assertRaisesRegex(ValueError, 'absent or ambiguous'):
            semantic_match(row, observations)

    def test_full_printed_name_cannot_override_conflicting_actual_arguments(self):
        row, observations = self.semantic(), self.observations()
        row['canonical_type'] = observations[0]['identity']
        row['template_arguments'][-1]['canonical_type'] = 'DifferentActualType'
        with self.assertRaisesRegex(ValueError, 'absent or ambiguous'):
            semantic_match(row, observations)

    def test_unmeasured_ambiguous_and_wrong_default_arguments_are_rejected(self):
        for mutation in ('unmeasured', 'wrong', 'ambiguous'):
            with self.subTest(mutation=mutation):
                row, observations = self.semantic(), self.observations()
                if mutation == 'unmeasured':
                    row['template_arguments'][-1] = None
                elif mutation == 'wrong':
                    row['template_arguments'][-1]['canonical_type'] = 'GuessedDefault'
                else:
                    observations.append(deepcopy(observations[0]))
                with self.assertRaises(ValueError):
                    semantic_match(row, observations)


if __name__ == '__main__':
    unittest.main()
