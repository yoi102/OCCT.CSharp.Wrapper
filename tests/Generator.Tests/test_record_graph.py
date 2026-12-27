from copy import deepcopy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'generator'))
from occtwrap.record_graph import public_frontier, validate


def record(usr, bases=(), canonical_type=None):
    return {'usr': usr, 'definition': True, 'children_complete': True, 'canonical_type': canonical_type or usr,
            'source': {'sha256': 'actual-source'}, 'bases': list(bases), 'fields': [], 'methods': []}


def graph():
    return {'roots': {'Public': 'public'}, 'records': {
        'public': record('public', [{'target_usr': 'implementation', 'access': 1}]),
        'implementation': record('implementation', [{'target_usr': 'transient', 'access': 1}]),
        'transient': record('transient')}}


class NativeRecordGraphTests(unittest.TestCase):
    def test_complete_private_implementation_chain_is_preserved(self):
        value = graph()
        value['records']['implementation'].update(access=0, methods=[{'name': 'InheritedPublic', 'access': 1}])
        before = deepcopy(value)
        self.assertEqual({'roots': 1, 'records': 3, 'base_edges': 2, 'fields': 0, 'methods': 1}, validate(value))
        frontier = public_frontier(value, 'public', {'transient'})
        self.assertEqual(['implementation', 'transient'], [row['target_usr'] for row in frontier[0]['path']])
        self.assertEqual(before, value)  # No fabricated public record or index rewrite.

    def test_accessible_set_is_explicit_not_inferred_from_unspecified_access(self):
        value = graph()
        value['records']['implementation']['access'] = 0
        self.assertEqual('transient', public_frontier(value, 'public', {'transient'})[0]['target_usr'])
        self.assertEqual('implementation', public_frontier(value, 'public', {'implementation'})[0]['target_usr'])

    def test_private_or_protected_inheritance_does_not_become_public_conversion(self):
        for access in (2, 3):
            value = graph()
            value['records']['implementation']['bases'][0]['access'] = access
            self.assertEqual([], public_frontier(value, 'public', {'transient'}))

    def test_matching_printed_name_never_resolves_a_missing_usr(self):
        value = graph()
        value['records']['implementation']['canonical_type'] = 'Missing<T>'
        value['records']['public']['bases'][0]['target_usr'] = 'different-usr'
        with self.assertRaisesRegex(ValueError, 'edge is unmeasured'):
            validate(value)

    def test_empty_specialization_children_are_unknown_not_an_empty_storage_contract(self):
        value = graph()
        value['records']['implementation'].update(children_complete=False, bases=[], methods=[], fields=[])
        del value['records']['transient']
        with self.assertRaisesRegex(ValueError, 'children are not proven complete'):
            validate(value)
        self.assertEqual(2, validate(value, require_complete=False)['records'])

    def test_cyclic_missing_disconnected_and_undefined_records_fail(self):
        for change in ('cycle', 'missing', 'disconnected', 'definition', 'source', 'access'):
            with self.subTest(change=change):
                value = graph()
                if change == 'cycle':
                    value['records']['transient']['bases'] = [{'target_usr': 'public', 'access': 1}]
                elif change == 'missing':
                    value['roots']['Other'] = 'missing'
                elif change == 'disconnected':
                    value['records']['other'] = record('other')
                elif change == 'definition':
                    value['records']['implementation']['definition'] = False
                elif change == 'source':
                    value['records']['implementation']['source'] = {}
                else:
                    value['records']['implementation']['bases'][0]['access'] = 0
                with self.assertRaises(ValueError):
                    validate(value)

    def test_multiple_paths_are_retained_for_later_native_ambiguity_checks(self):
        value = graph()
        value['records']['other'] = record('other', [{'target_usr': 'transient', 'access': 1}])
        value['records']['public']['bases'].append({'target_usr': 'other', 'access': 1})
        paths = public_frontier(value, 'public', {'transient'})
        self.assertEqual(2, len(paths))
        self.assertNotEqual(paths[0]['path'], paths[1]['path'])


if __name__ == '__main__':
    unittest.main()
