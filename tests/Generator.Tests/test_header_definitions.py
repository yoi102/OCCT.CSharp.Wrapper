from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'generator'))
from occtwrap.header_definitions import resolve, literal_origin


def node(symbol=None, body=False, visible=False, **links):
    return {'node': {'kind': 'CXXMethodDecl', 'name': 'Value', 'mangledName': symbol, **links},
            'has_body': body, 'visible_body': visible, 'source': None}


class HeaderDefinitionTests(unittest.TestCase):
    def test_template_body_is_reached_only_through_exact_compiler_pattern_edge(self):
        nodes = {'actual': node('actual-symbol', TemplateInstantiationPattern='primary'),
                 'primary': node(body=True, visible=True)}
        proof = resolve(nodes, 'actual-symbol')
        self.assertEqual('primary', proof['body_node_id'])
        self.assertEqual('TemplateInstantiationPattern', proof['path'][0]['relation'])

    def test_another_specializations_body_cannot_supply_the_missing_primary_body(self):
        nodes = {'actual': node('actual-symbol', TemplateInstantiationPattern='primary'), 'primary': node(),
                 'other': node('different-specialization', body=True, visible=True, TemplateInstantiationPattern='primary')}
        self.assertIsNone(resolve(nodes, 'actual-symbol'))

    def test_actual_cxx_definition_prevents_inventing_header_visibility_from_primary(self):
        nodes = {'actual': node('actual-symbol', TemplateInstantiationPattern='primary'),
                 'out_of_line': node('actual-symbol', body=True, previousDecl='actual'),
                 'primary': node(body=True, visible=True)}
        self.assertIsNone(resolve(nodes, 'actual-symbol'))

    def test_redeclaration_with_a_different_native_identity_is_rejected(self):
        nodes = {'actual': node('actual-symbol', previousDecl='different'),
                 'different': node('other-symbol', body=True, visible=True)}
        with self.assertRaisesRegex(ValueError, 'mangled identity'):
            resolve(nodes, 'actual-symbol')

    def test_literal_contract_does_not_accept_branching_or_pointer_expressions(self):
        method = {'result': 'const char *', 'kind': 'CXXMethodDecl', 'static': False}
        for statement in [{'kind': 'IfStmt'}, {'kind': 'ReturnStmt', 'inner': [{'kind': 'DeclRefExpr'}]}]:
            proof = {'body': {'node': {'inner': [{'kind': 'CompoundStmt', 'inner': [statement]}]}}}
            with self.subTest(statement=statement):
                self.assertIsNone(literal_origin(proof, method))


if __name__ == '__main__':
    unittest.main()
