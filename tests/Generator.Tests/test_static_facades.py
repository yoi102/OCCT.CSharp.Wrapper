from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'generator'))
from occtwrap.emit import emit, _namespace
from occtwrap.model import Method, Parameter, Record, read_json
from occtwrap.policy import Policy
from occtwrap.surface import inspect_required


class StaticFacades(unittest.TestCase):
    def setUp(self):
        self.config = read_json(ROOT / 'generator/config/production.json')
        self.config['concrete_template_types'] = []; self.config['concrete_template_member_types'] = []  # This diagnostic uses its own bounded declaration index.
        self.config['exact_native_type_queries'] = False  # No Standard_Transient root in this bounded index; see test_native_type_queries.
        self.config.pop('required_surface')
        self.config['type_owner_overrides'] = {}
        self.config['modules'] = [m for m in self.config['modules'] if m['name'] in ('Foundation', 'Geometry')]
        self.echo = Method('Echo', 'CXXMethodDecl', 'int', [], 'Utility::Echo()', static=True)
        self.hidden = Method('Echo', 'CXXMethodDecl', 'int', [Parameter('hidden', 'int', '0')],
                             'Utility::Echo(int)', static=True, access='private')
        self.value = Record('Value', 'Value', 'Value.hxx', 'Foundation')
        self.utility = Record('Utility', 'Utility', 'Utility.hxx', 'Geometry', heap_deletable=False,
            default_constructible=True, methods=[self.echo, self.hidden,
                Method('Read', 'CXXMethodDecl', 'int', [], 'Utility::Read()'),
                Method('Consume', 'CXXMethodDecl', 'void', [Parameter('value', 'const Value &')],
                       'Utility::Consume(const Value &)', static=True),
                Method('Unsafe', 'CXXMethodDecl', 'Utility &', [], 'Utility::Unsafe()', static=True)])

    def test_static_calls_survive_without_owning_construction_and_keep_dependencies(self):
        index = dict(status='indexed_not_generated_or_compiled', records=[self.value.json(), self.utility.json()],
                     enums=[], aliases=[], scopes=[])
        self.config['auto_opaque_references'] = False  # Otherwise Unsafe() is an address (test_batch6_rules).
        self.config['auto_global_lifetimes'] = False  # Otherwise Utility is a whole class (test_batch7_rules).
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary)
            plan = emit(ROOT, self.config, dict(modules=self.config['modules'], headers=[]), index, output)
            self.assertNotIn('Utility', plan['type_owners'])
            self.assertEqual({'Utility': 'Geometry'}, plan['static_class_owners'])
            self.assertEqual(1, plan['coverage']['emitted_static_facades'])
            text = (output / 'interfaces/Geometry.i').read_text(encoding='utf-8')
            self.assertIn('%rename(Utility)', text)
            self.assertIn('"public static class"', text)
            self.assertIn('static_cast<int (*)()>(&Utility::Echo)', text)
            self.assertIn('Utility::Consume(value)', text)
            self.assertNotIn('new Utility', text)
            self.assertNotIn('delete ', text)
            self.assertEqual({'Echo', 'Consume'}, {r['signature'].split('::')[1].split('(')[0]
                                                   for r in plan['members'] if r['receiver'] == 'Utility'})
            self.assertIn('Foundation', next(m for m in plan['modules'] if m['name'] == 'Geometry')['depends_on'])

    def test_explicit_exclusions_and_templates_do_not_become_facades(self):
        for explicit, template in [(True, False), (False, True)]:
            self.utility.template = template
            config = {**self.config, 'exclude_types': ['Utility'] if explicit else []}
            policy = Policy(config, [self.utility], [])
            self.assertFalse(policy.can_static_facade(self.utility))

    def test_required_static_facade_cannot_satisfy_a_value_or_constructor_requirement(self):
        policy = Policy(self.config, [self.utility], [])
        bindings = [policy.method(self.utility, self.echo)]
        for representation, method, expected in [(None, 'Echo', 'admitted_input'),
                                                  ('value', 'Echo', 'missing'),
                                                  (None, '.ctor', 'missing')]:
            requirements = {'schema_version': 1, 'types': [{'id': 'utility', 'task': 'FULL-02', 'name': 'Utility',
                'representation': representation, 'members': [{'name': method, 'arities': [0]}]}]}
            report = inspect_required(requirements, policy, {}, {}, [], {'Utility': bindings})
            self.assertEqual(expected, report['checks'][-1]['status'])


if __name__ == '__main__':
    unittest.main()
