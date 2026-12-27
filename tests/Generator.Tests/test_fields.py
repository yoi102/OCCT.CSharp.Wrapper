from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'generator'))
from occtwrap.clang_index import AstReader
from occtwrap.canonical_types import apply_fields, semantic_field_name
from occtwrap.emit import emit, _forward
from occtwrap.model import Field, Header, Method, Record, read_json
from occtwrap.policy import Policy
from occtwrap.type_names import normalize_index_types


def configuration():
    return {'exclude_types': [], 'type_policy': {'transient_root': 'Transient'}}


def measured(name, type, **details):
    return Field(name, type, readable=True, writable=True, **details)


class Fields(unittest.TestCase):
    def test_semantic_field_identity_never_includes_the_translation_unit_filename(self):
        from types import SimpleNamespace
        for tu_kind in (300, 350):
            unit = SimpleNamespace(kind=tu_kind, name='G:/current/index.cxx', parent=None)
            namespace = SimpleNamespace(kind=22, name='Native', parent=unit)
            owner = SimpleNamespace(kind=2, name='Data', parent=namespace)
            value = SimpleNamespace(kind=6, name='Count', parent=owner)
            self.assertEqual('Native::Data::Count', semantic_field_name(value, lambda v:v.name, lambda v:v.parent))

    def test_index_keeps_type_static_bitfield_and_public_access(self):
        path = Path('Fields.hxx').resolve()
        header = Header(str(path), path.name, 'TKernel', 'Fields', 'Foundation', 'hash')
        node = {'kind': 'CXXRecordDecl', 'name': 'Fields', 'tagUsed': 'class', 'completeDefinition': True,
                'loc': {'file': str(path)}, 'inner': [
                    {'kind': 'FieldDecl', 'name': 'Hidden', 'type': {'qualType': 'int'}},
                    {'kind': 'AccessSpecDecl', 'access': 'public'},
                    {'kind': 'FieldDecl', 'name': 'Bits', 'type': {'qualType': 'unsigned int'}, 'isBitfield': True},
                    {'kind': 'VarDecl', 'name': 'Limit', 'type': {'qualType': 'const unsigned long long'},
                     'constexpr': True, 'mangledName': 'actual-data-symbol'}]}
        reader = AstReader({str(path): header})
        reader.walk(node)
        record = reader.records['Fields']
        self.assertEqual(['Bits', 'Limit'], record.fields)
        self.assertTrue(record.field_declarations[0].bitfield)
        self.assertTrue(record.field_declarations[1].static)
        self.assertEqual('actual-data-symbol', record.field_declarations[1].native_symbol)
        self.assertTrue(record.field_declarations[1].definition_available)

    def test_compiler_field_identity_is_required_and_not_lexically_rebound(self):
        records = [Record('Owner', 'Owner', 'Owner.hxx', 'Foundation',
                          field_declarations=[Field('Result', 'Result')]).json()]
        with self.assertRaisesRegex(ValueError, 'not observed'):
            apply_fields(records, {})
        apply_fields(records, {'Owner::Result': 'Original::Result'})
        index = {'records': [*records, Record('Result', 'Owner::Result', 'Other.hxx', 'Foundation').json()],
                 'aliases': [], 'enums': [], 'scopes': []}
        normalized = normalize_index_types(index)
        self.assertEqual('Original::Result', normalized['records'][0]['field_declarations'][0]['type'])
        self.assertEqual('Result', records[0]['field_declarations'][0]['type'])

    def test_scalar_const_value_and_reference_fields_keep_distinct_contracts(self):
        point = Record('Point', 'Point', 'Point.hxx', 'Foundation')
        owner = Record('Owner', 'Owner', 'Owner.hxx', 'Geometry', field_declarations=[
            measured('Count', 'unsigned long long'), Field('Limit', 'const int', readable=True, writable=False),
            measured('Point', 'Point'), measured('Borrowed', 'Point &'), measured('Raw', 'void *')])
        policy = Policy(configuration(), [owner, point], [])
        bindings = {b.name: b for b in policy.field_methods(owner)}
        self.assertNotIn('SetField_Limit', bindings)
        self.assertEqual('int', bindings['GetField_Limit'].result)
        self.assertEqual('Point', bindings['GetField_Point'].result)
        self.assertEqual('const Point &', bindings['SetField_Point'].parameters[0].type)
        self.assertIn('retained-owner', bindings['GetField_Borrowed'].reason)
        self.assertIn('pointer', bindings['GetField_Raw'].reason)
        self.assertIn('return $self->Point;', _forward(owner, bindings['GetField_Point'], [], 'Read'))
        self.assertIn('$self->Point = value;', _forward(owner, bindings['SetField_Point'], bindings['SetField_Point'].parameters, 'Write'))

    def test_function_pointer_fields_are_read_and_assigned_as_addresses(self):
        fields = [measured('glClear', 'void (*)(GLbitfield) __attribute__((stdcall))', canonical_type='void (*)(unsigned int)'),
                  measured('glGetString', 'const GLubyte *(*)(GLenum)', canonical_type='const unsigned char *(*)(unsigned int)'),
                  measured('glDebug', 'void (*)(void (*)(int))', canonical_type='void (*)(void (*)(int))')]
        owner = Record('Table', 'Table', 'Table.hxx', 'Rendering', field_declarations=fields)
        disabled = {b.name: b for b in Policy(configuration(), [owner], []).field_methods(owner)}
        self.assertIn('function pointer', disabled['GetField_glClear'].reason)
        policy = Policy(configuration() | {'auto_function_address_fields': True}, [owner], [])
        bindings = {b.name: b for b in policy.field_methods(owner)}
        for name in ('glClear', 'glGetString'):
            read, write = bindings['GetField_' + name], bindings['SetField_' + name]
            self.assertIsNone(read.reason)
            self.assertTrue(read.function_address)
            self.assertEqual('OCCTBinding::FunctionAddress', read.result)
            self.assertIsNone(write.reason)
            self.assertTrue(write.function_address)
            self.assertEqual(['OCCTBinding::FunctionAddress'], [item.type for item in write.parameters])
        self.assertIn('function pointer', bindings['GetField_glDebug'].reason)
        text = _forward(owner, bindings['GetField_glClear'], [], 'Read')
        self.assertIn('return reinterpret_cast<OCCTBinding::FunctionAddress>($self->glClear);', text)
        self.assertIn('std::is_function_v', text)
        written = _forward(owner, bindings['SetField_glClear'], bindings['SetField_glClear'].parameters, 'Write')
        self.assertIn('$self->glClear = reinterpret_cast<std::remove_reference_t<decltype($self->glClear)>>(value);', written)
        self.assertIsNone(policy.type_reason('OCCTBinding::FunctionAddress', parameter=True))

    def test_unmeasured_and_unlinked_static_fields_never_become_bindings(self):
        owner = Record('Owner', 'Owner', 'Owner.hxx', 'Foundation', field_declarations=[
            Field('Unknown', 'int'), measured('Missing', 'int', static=True, definition_available=False)])
        policy = Policy(configuration(), [owner], [])
        bindings = policy.field_methods(owner)
        self.assertTrue(all(b.reason for b in bindings))
        self.assertIn('measured', bindings[0].reason)
        self.assertTrue(any('native data export' in b.reason for b in bindings))
        owner.field_declarations[1].linkage = 'installed_native_export'
        self.assertTrue(all(b.reason is None for b in policy.field_methods(owner) if b.method.field_name == 'Missing'))

    def test_handle_fields_follow_native_hiding_and_null_receiver_guard(self):
        base = Record('Transient', 'Transient', 'Base.hxx', 'Foundation', transient=True,
                      field_declarations=[measured('Value', 'int'), measured('Visible', 'int')])
        child = Record('Child', 'Child', 'Child.hxx', 'Geometry', bases=['Transient'], hidden_names=['Value'])
        policy = Policy(configuration(), [base, child], [])
        bindings = policy.field_methods(child)
        self.assertEqual({'Visible'}, {b.method.field_name for b in bindings})
        text = _forward(child, next(b for b in bindings if b.method.kind == 'FieldRead'), [], 'Read', handle=True)
        self.assertIn('IsNull()', text)
        self.assertIn('static_cast<const Child&>(**$self).Visible', text)

    def test_native_accessor_name_collision_is_an_explicit_failure(self):
        owner = Record('Owner', 'Owner', 'Owner.hxx', 'Foundation', field_declarations=[measured('Count', 'int')],
            methods=[Method('GetField_Count', 'CXXMethodDecl', 'int', [], 'Owner::GetField_Count()')])
        with self.assertRaisesRegex(ValueError, 'collides'):
            Policy(configuration(), [owner], []).field_methods(owner)

    def test_emission_accounts_for_fields_and_keeps_cross_module_value_copies(self):
        config = read_json(ROOT / 'generator/config/production.json')
        config['concrete_template_types'] = []; config['concrete_template_member_types'] = []  # This diagnostic uses its own bounded declaration index.
        config['exact_native_type_queries'] = False  # No Standard_Transient root in this bounded index; see test_native_type_queries.
        config.pop('required_surface')
        config['type_owner_overrides'] = {}
        config['modules'] = [m for m in config['modules'] if m['name'] in ('Foundation', 'Geometry')]
        point = Record('Point', 'Point', 'Point.hxx', 'Foundation')
        owner = Record('Owner', 'Owner', 'Owner.hxx', 'Geometry', fields=['Value', 'Legacy'],
                       field_declarations=[measured('Value', 'Point')])
        index = {'status': 'indexed_not_generated_or_compiled', 'records': [point.json(), owner.json()],
                 'enums': [], 'aliases': [], 'scopes': []}
        with tempfile.TemporaryDirectory() as temporary:
            plan = emit(ROOT, config, {'modules': config['modules'], 'headers': []}, index, Path(temporary))
            self.assertEqual({'field_value_copy', 'field_assign'}, {m['kind'] for m in plan['members']})
            self.assertEqual(2, plan['coverage']['candidate_public_fields'])
            self.assertEqual(2, len(plan['coverage']['public_fields'][0]['accessor_members']))
            self.assertIsNone(plan['coverage']['public_fields'][1]['declaration'])
            self.assertTrue(any(e['identity'] == 'Owner::Legacy' and 'fresh Clang' in e['reason'] for e in plan['excluded']))
            self.assertIn('Foundation', next(m for m in plan['modules'] if m['name'] == 'Geometry')['depends_on'])


if __name__ == '__main__':
    unittest.main()
