from copy import deepcopy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]/'generator'))
from occtwrap.source_batches import cumulative_config, QUALIFIED_INPUT_STATES


class SourceBatches(unittest.TestCase):
    def inputs(self):
        return ({'concrete_template_types': ['Approved<int>'], 'concrete_template_member_types': [],
                 'raw_allocation_storage': True, 'wrapper_version': '8.0.1-preview.2'},
                {'concrete_template_types': ['Approved<int>', 'Candidate<double>'],
                 'concrete_template_member_types': ['Candidate<double>'], 'raw_allocation_storage': False,
                 'wrapper_version': 'old', 'production_toolchain': {'fingerprint': 'measured'},
                 'occt_feature_inputs': {'fingerprint': 'measured-features'}})

    def test_source_success_keeps_current_policy_and_explicit_candidates_without_mutating_inputs(self):
        current, prior = self.inputs()
        original = deepcopy((current, prior))
        for status in QUALIFIED_INPUT_STATES:
            result = cumulative_config(current, prior, {'status': status})
            self.assertEqual(['Approved<int>', 'Candidate<double>'], result['concrete_template_types'])
            self.assertEqual(['Candidate<double>'], result['concrete_template_member_types'])
            self.assertTrue(result['raw_allocation_storage'])
            self.assertEqual('8.0.1-preview.2', result['wrapper_version'])
            self.assertEqual('measured', result['production_toolchain']['fingerprint'])
            self.assertEqual(original, (current, prior))

    def test_failed_incomplete_unknown_and_swig_only_receipts_are_not_input_success(self):
        current, prior = self.inputs()
        for status in ('failed', 'in_progress', 'passed', 'passed_full_SWIG_generation_only', 'not_run'):
            with self.subTest(status=status), self.assertRaises(ValueError):
                cumulative_config(current, prior, {'status': status})

    def test_missing_measured_inputs_and_invalid_candidate_selections_are_rejected(self):
        for mutation in ('missing-tool', 'missing-features', 'duplicate', 'not-list', 'unknown-type-value'):
            current, prior = self.inputs()
            if mutation == 'missing-tool': prior.pop('production_toolchain')
            elif mutation == 'missing-features': prior.pop('occt_feature_inputs')
            elif mutation == 'duplicate': prior['concrete_template_types'] *= 2
            elif mutation == 'not-list': prior['concrete_template_types'] = 'Candidate<double>'
            else: prior['concrete_template_types'] = [None]
            with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                cumulative_config(current, prior, {'status': 'passed_syntax_and_inputs_only'})
