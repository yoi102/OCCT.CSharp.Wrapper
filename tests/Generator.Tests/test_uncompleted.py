import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'generator'))
from occtwrap.uncompleted import CATEGORIES, CLOSED, Reviews, constructor_reasons


def row(type_name, signature, disposition='occt_exception', detail=None, module='Core'):
    return {'module': module, 'type': type_name, 'signature': signature, 'disposition': disposition, 'detail': detail}


class UncompletedTests(unittest.TestCase):
    rule = {'category': 'other_kind', 'type': 'Geom_(Line|Plane)', 'member': '::Period\\(', 'reason': 'Throws by contract: not periodic.'}

    def test_constructor_reasons_are_those_of_the_class_itself(self):
        missing, abstract = 'no installed native export', 'abstract type has no direct constructor'
        found = constructor_reasons([
            {'kind': 'method', 'identity': 'Rep_Line::Rep_Line()', 'receiver': 'Rep_Line', 'reason': missing},
            {'kind': 'method', 'identity': 'Rep_Line::Rep_Line(const gp_Lin &)', 'receiver': 'Rep_Line', 'reason': missing},
            {'kind': 'method', 'identity': 'Rep_Line::Value(const double)', 'receiver': 'Rep_Line', 'reason': 'another'},
            {'kind': 'method', 'identity': 'Outer::Inner::Inner()', 'receiver': 'Outer::Inner', 'reason': abstract},
            {'kind': 'type', 'identity': 'Rep_Type', 'reason': 'another'}])
        self.assertEqual(found, {'Rep_Line': [missing], 'Outer::Inner': [abstract]})

    def test_a_rule_closes_the_rows_of_its_class_member_and_detail(self):
        reviews = Reviews({'rules': [self.rule, {**self.rule, 'type': 'Geom_.*', 'member': '::Set\\(', 'detail': 'null'}]})
        rows = [row('Handle_Geom_Line', 'Geom_Curve::Period() const'), row('Handle_Geom_Line', 'Geom_Curve::Value(const double) const'),
                row('Handle_Geom_LineSet', 'Geom_Curve::Period() const'), row('Geom_Mesh', 'Geom_Mesh::Set(int)', detail='null argument'),
                row('Geom_Mesh', 'Geom_Mesh::Set(int)', detail='out of range', module='Mesh')]
        account = reviews.apply(rows)
        self.assertEqual([r['account'] for r in rows], ['other_kind', 'open', 'open', 'other_kind', 'open'])
        self.assertEqual((rows[0]['rule'], rows[3]['rule'], 'rule' in rows[1]), (0, 1, False))
        self.assertEqual((account['open'], account['open_by_module']), (3, {'Core': {'occt_exception': 2}, 'Mesh': {'occt_exception': 1}}))
        self.assertEqual([r['bindings'] for r in account['rules']], [1, 1])

    def test_a_closed_disposition_needs_no_rule_and_uses_none(self):
        reviews = Reviews({'rules': [self.rule]})
        rows = [row('Geom_Line', 'Geom_Curve::Period() const', disposition) for disposition in CLOSED]
        account = reviews.apply(rows)
        self.assertEqual([r['account'] for r in rows], list(CLOSED))
        self.assertEqual((account['open'], account['unused_rules']), (0, [0]))

    def test_a_rule_can_name_its_dispositions(self):
        reviews = Reviews({'rules': [{**self.rule, 'dispositions': ['no_object']}]})
        self.assertIsNone(reviews.match(row('Geom_Line', 'Geom_Curve::Period() const')))
        self.assertEqual(reviews.match(row('Geom_Line', 'Geom_Curve::Period() const', 'no_object')), 0)

    def test_a_rule_without_a_known_category_or_a_reason_is_refused(self):
        for change in ({'category': 'skip'}, {'reason': ''}, {'reason': 'no'}, {'typo': 'x'}):
            with self.subTest(change), self.assertRaises(ValueError):
                Reviews({'rules': [{**self.rule, **change}]})

    def test_the_rules_of_the_repository_are_valid(self):
        path = ROOT / 'tools' / 'uncompleted-bindings-reviewed.json'
        rules = json.loads(path.read_text(encoding='utf-8'))['rules']
        self.assertEqual(len(Reviews.read(path).rules), len(rules))
        self.assertLessEqual({r['category'] for r in rules}, set(CATEGORIES))
        self.assertNotIn('.*', [r['type'] for r in rules])


if __name__ == '__main__':
    unittest.main()
