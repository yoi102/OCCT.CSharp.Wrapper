from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'generator'))
from occtwrap.emit import emit, validate_managed_names
from occtwrap.model import Method, Record, read_json


class QualifiedManagedNames(unittest.TestCase):
    def test_flat_nested_enum_name_collision_is_rejected_across_assemblies(self):
        validate_managed_names([('Owner_Mode', 'Owner::Mode'), ('OtherOwner_Mode', 'OtherOwner::Mode')])
        with self.assertRaisesRegex(ValueError, 'Managed type name collision: Owner_Mode'):
            validate_managed_names([('Owner_Mode', 'Owner::Mode'), ('Owner_Mode', 'Owner_Mode')])

    def test_inherited_mapped_signature_explicitly_marks_native_hiding(self):
        from occtwrap.model import Parameter
        config = read_json(ROOT / 'generator/config/production.json')
        config['concrete_template_types'] = []; config['concrete_template_member_types'] = []  # This diagnostic uses its own bounded declaration index.
        config['exact_native_type_queries'] = False  # No Standard_Transient root in this bounded index; see test_native_type_queries.
        config.pop('required_surface')
        config['type_owner_overrides'] = {}
        config['modules'] = [config['modules'][0]]
        base = Method('Read', 'CXXMethodDecl', 'int', [Parameter('x', 'const int &')], 'Base::Read(const int &)')
        child = Method('Read', 'CXXMethodDecl', 'double', [Parameter('x', 'int')], 'Child::Read(int)')
        records = [Record('Base', 'Base', 'Base.hxx', 'Foundation', methods=[base]).json(),
                   Record('Child', 'Child', 'Child.hxx', 'Foundation', bases=['Base'], methods=[child]).json()]
        index = dict(status='indexed_not_generated_or_compiled', records=records, enums=[], aliases=[], scopes=[])
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary)
            emit(ROOT, config, dict(modules=config['modules'], headers=[]), index, output)
            self.assertIn('%csmethodmodifiers Child::Read(int x) "public new";', (output / 'interfaces/Foundation.i').read_text())

    def test_cross_module_value_returns_include_complete_native_definition(self):
        config = read_json(ROOT / 'generator/config/production.json')
        config['concrete_template_types'] = []; config['concrete_template_member_types'] = []  # This diagnostic uses its own bounded declaration index.
        config['exact_native_type_queries'] = False  # No Standard_Transient root in this bounded index; see test_native_type_queries.
        config.pop('required_surface')
        config['type_owner_overrides'] = {}
        config['header_prerequisites'] = {}
        config['package_prerequisites'] = {}
        config['modules'] = [m for m in config['modules'] if m['name'] in ('Foundation', 'Geometry')]
        value = Record('Bounds', 'Bounds', 'Bounds.hxx', 'Foundation')
        method = Method('GetBounds', 'CXXMethodDecl', 'const Bounds &', [], 'Algorithm::GetBounds() const', const=True)
        algorithm = Record('Algorithm', 'Algorithm', 'Algorithm.hxx', 'Geometry', methods=[method])
        index = dict(status='indexed_not_generated_or_compiled', records=[value.json(), algorithm.json()], enums=[], aliases=[], scopes=[])
        discovery = dict(modules=config['modules'], headers=[])
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary)
            emit(ROOT, config, discovery, index, output)
            interface = (output / 'interfaces/Geometry.i').read_text()
            self.assertIn('#include <Bounds.hxx>', interface.split('%}')[0])
            self.assertIn('%import "Foundation.i"', interface)

    def test_namespaced_values_enums_and_functions_keep_distinct_identities(self):
        config = read_json(ROOT / 'generator/config/production.json')
        config['concrete_template_types'] = []; config['concrete_template_member_types'] = []  # This diagnostic uses its own bounded declaration index.
        config['exact_native_type_queries'] = False  # No Standard_Transient root in this bounded index; see test_native_type_queries.
        config.pop('required_surface')
        config['type_owner_overrides'] = {}
        config['modules'] = [config['modules'][0]]
        records, enums, scopes = [], [], []
        for namespace in ('MathA', 'MathB'):
            qualified = namespace + '::Result'
            method = Method('Value', 'CXXMethodDecl', 'int', [], qualified + '::Value() const', const=True)
            records.append(Record('Result', qualified, namespace + '.hxx', 'Foundation', methods=[method]).json())
            enums.append(dict(name=namespace + '::State', header=namespace + '.hxx', module='Foundation',
                              nested=False, scoped=True, members=[dict(name='Ready', value=1)]))
            free = Method('Probe', 'FunctionDecl', 'int', [], namespace + '::Probe()', static=True)
            scopes.append(dict(name=namespace, module='Foundation', headers=[namespace + '.hxx'], methods=[free.__dict__]))
        index = dict(status='indexed_not_generated_or_compiled', records=records, enums=enums, aliases=[], scopes=scopes)
        discovery = dict(modules=config['modules'], headers=[])
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary)
            plan = emit(ROOT, config, discovery, index, output)
            interface = (output / 'interfaces/Foundation.i').read_text()
            for namespace in ('MathA', 'MathB'):
                rename = f'%rename({namespace}_Result) {namespace}::Result;'
                self.assertLess(interface.index(rename), interface.index(f'namespace {namespace} {{ class Result;'))
                self.assertIn(f'%rename({namespace}_State) {namespace}::State;', interface)
                self.assertIn(f'%rename({namespace}Functions) OCCT_AutoNamespace_{namespace};', interface)
            self.assertEqual({'MathA_Result', 'MathB_Result', 'MathAFunctions', 'MathBFunctions'},
                             {row['type'] for row in plan['members']})


if __name__ == '__main__':
    unittest.main()
