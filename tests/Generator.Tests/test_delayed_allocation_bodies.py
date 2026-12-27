from pathlib import Path
import copy
import sys
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'generator'))
from occtwrap.clang_index import merge_fragments, reconcile_delayed_allocation_bodies


def origin(has_body):
    point = lambda line, col, offset: {'file': 'Standard_DefineAlloc.hxx', 'line': line, 'col': col, 'offset': offset, 'tokLen': 1}
    return {'header': 'Standard_DefineAlloc.hxx', 'header_sha256': 'H', 'function_type': 'void (void *)',
            'points': {'name': point(59, 8, 3603), 'begin': point(59, 3, 3598),
                       'end': point(62, 3, 3901) if has_body else point(59, 40, 3635)},
            'body_sha256': 'WITH' if has_body else 'DECL', 'has_body': has_body}


def record(has_body, **changes):
    method = {'name': 'operator delete', 'signature': 'NCollection_Array1::operator delete(void *)',
              'allocation_origin': origin(has_body)}
    other = {'name': 'Length', 'signature': 'NCollection_Array1::Length() const', 'allocation_origin': None}
    value = {'name': 'NCollection_Array1', 'qualified_name': 'NCollection_Array1', 'header': 'NCollection_Array1.hxx',
             'methods': [method, other]}
    value.update(changes)
    return value


def fragment(include, item):
    return {'header': {'include': include}, 'records': [item], 'enums': [], 'aliases': [], 'scopes': []}


class DelayedAllocationBodies(unittest.TestCase):
    def test_body_view_is_kept_in_either_order(self):
        for first, second in ((False, True), (True, False)):
            with self.subTest(first=first):
                records, _, _, _, conflicts = merge_fragments([fragment('a.hxx', record(first)), fragment('b.hxx', record(second))])
                self.assertEqual([], conflicts)
                self.assertTrue(records['NCollection_Array1']['methods'][0]['allocation_origin']['has_body'])

    def test_other_differences_remain_conflicts(self):
        base = record(True)
        mutations = {
            'record_field': record(False, header='Other.hxx'),
            'other_method': (lambda r: (r['methods'][1].update(signature='changed'), r)[1])(record(False)),
            'header_hash': (lambda r: (r['methods'][0]['allocation_origin'].update(header_sha256='X'), r)[1])(record(False)),
            'begin_point': (lambda r: (r['methods'][0]['allocation_origin']['points']['begin'].update(offset=1), r)[1])(record(False)),
            'function_type': (lambda r: (r['methods'][0]['allocation_origin'].update(function_type='void ()'), r)[1])(record(False)),
            'both_bodies_differ': (lambda r: (r['methods'][0]['allocation_origin'].update(body_sha256='OTHER'), r)[1])(record(True)),
            'missing_method': (lambda r: (r['methods'].pop(), r)[1])(record(False)),
        }
        for name, other in mutations.items():
            with self.subTest(mutation=name):
                self.assertIsNone(reconcile_delayed_allocation_bodies(copy.deepcopy(base), other))
                _, _, _, _, conflicts = merge_fragments([fragment('a.hxx', copy.deepcopy(base)), fragment('b.hxx', other)])
                self.assertEqual(1, len(conflicts))


if __name__ == '__main__':
    unittest.main()
