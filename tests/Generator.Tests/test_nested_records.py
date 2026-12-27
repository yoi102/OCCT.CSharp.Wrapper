from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'generator'))
from occtwrap.clang_index import AstReader
from occtwrap.emit import emit
from occtwrap.model import Field, Header, Method, Parameter, Record, read_json
from occtwrap.policy import Policy
from occtwrap.nested_records import alias, lower


def value(name, module='Foundation', **options):
    return Record(name.rsplit('::', 1)[-1], name, 'Nested.hxx', module, nested=True,
                  nested_public=True, traits_measured=True, storage_complete=True, **options)


class NestedRecords(unittest.TestCase):
    def test_index_proves_the_entire_public_chain_and_keeps_private_storage(self):
        path = Path('Nested.hxx').resolve()
        header = Header(str(path), path.name, 'TKernel', 'Nested', 'Foundation', 'hash')
        node = {'kind':'CXXRecordDecl', 'name':'Outer', 'tagUsed':'class', 'completeDefinition':True,
                'loc':{'file':str(path)}, 'inner':[
                    {'kind':'CXXRecordDecl','name':'Hidden','tagUsed':'struct','completeDefinition':True},
                    {'kind':'AccessSpecDecl','access':'public'},
                    {'kind':'CXXRecordDecl','name':'Value','tagUsed':'class','completeDefinition':True,'inner':[
                        {'kind':'FieldDecl','name':'Borrowed','type':{'qualType':'int *'}},
                        {'kind':'AccessSpecDecl','access':'public'},
                        {'kind':'FieldDecl','name':'Count','type':{'qualType':'int'}}]}]}
        reader = AstReader({str(path):header})
        reader.walk(node)
        self.assertNotIn('Outer::Hidden', reader.records)
        child = reader.records['Outer::Value']
        self.assertTrue(child.nested_public)
        self.assertTrue(child.storage_complete)
        self.assertEqual(['Count'], child.fields)
        self.assertEqual(['Borrowed','Count'], [f.name for f in child.storage_fields])

    def test_unverified_or_borrowed_storage_is_pending_and_cannot_hide_behind_traits(self):
        safe = value('Outer::Value', storage_fields=[Field('x','int',canonical_type='int')])
        borrowed = value('Outer::Borrowed', storage_fields=[Field('hidden','int *',canonical_type='int *')])
        unknown = value('Outer::Unknown', storage_fields=[Field('x','int')])
        invisible = value('Outer::Invisible')
        invisible.nested_public = False
        policy = Policy({'exclude_types':[],'type_policy':{'transient_root':'Transient'}},
                        [safe,borrowed,unknown,invisible], [])
        self.assertNotIn(safe.qualified_name,policy.excluded_types)
        self.assertIn('retained-owner',policy.excluded_types[borrowed.qualified_name])
        self.assertIn('semantic identity',policy.excluded_types[unknown.qualified_name])
        self.assertIn('accessibility',policy.excluded_types[invisible.qualified_name])
        self.assertFalse(policy.can_static_facade(invisible))

    def test_storage_checks_private_bases_and_embedded_array_elements(self):
        base = Record('Base','Base','Nested.hxx','Foundation',storage_complete=True,
                      storage_fields=[Field('ptr','double *',canonical_type='double *')])
        derived = value('Outer::Derived',storage_bases=['Base'])
        arrays = value('Outer::Arrays',storage_fields=[Field('values','int[3]',canonical_type='int[3]')])
        policy = Policy({'exclude_types':[],'type_policy':{'transient_root':'Transient'}},[base,derived,arrays],[])
        self.assertIn('Base::ptr',policy.excluded_types[derived.qualified_name])
        self.assertNotIn(arrays.qualified_name,policy.excluded_types)

    def test_nested_rule_still_applies_native_destructor_definition_gate(self):
        record = value('Outer::Value', methods=[Method('~Value','CXXDestructorDecl','void',[],
                       'Outer::Value::~Value()',linkage='missing_native_definition')])
        policy = Policy({'exclude_types':[],'type_policy':{'transient_root':'Transient'}},[record],[])
        self.assertIn('destructor',policy.excluded_types[record.qualified_name])

    def test_native_aliases_preserve_scope_boundaries_and_do_not_alias_themselves(self):
        records = {name:value(name) for name in ('Outer::Value','Outer::Value::Deep')}
        text = lower(['%{','#include <Nested.hxx>','// OCCTWRAPPER_NESTED_NATIVE_ALIASES','%}',
                      'Outer::Value Copy(Outer::Value::Deep value);',
                      '::Outer::Value::Deep Global;',
                      'OtherOuter::Value SamePrefix; Outer::Values SameSuffix;'],records,['Nested.hxx'])
        self.assertIn('using '+alias('Outer::Value')+' = ::Outer::Value;',text)
        self.assertIn(alias('Outer::Value::Deep')+' value',text)
        self.assertIn('::'+alias('Outer::Value::Deep')+' Global;',text)
        self.assertIn('OtherOuter::Value SamePrefix; Outer::Values SameSuffix;',text)
        self.assertNotIn(' = ::'+alias('Outer::Value')+';',text)

    def test_cross_module_nested_values_keep_real_native_member_identity(self):
        config = read_json(ROOT / 'generator/config/production.json')
        config['concrete_template_types'] = []; config['concrete_template_member_types'] = []  # This diagnostic uses its own bounded declaration index.
        config['exact_native_type_queries'] = False  # No Standard_Transient root in this bounded index; see test_native_type_queries.
        config.pop('required_surface')
        config['type_owner_overrides'] = {}
        config['modules'] = [m for m in config['modules'] if m['name'] in ('Foundation','Geometry')]
        record = value('Outer::Value',methods=[
            Method('Value','CXXConstructorDecl','',[Parameter('x','int')],'Outer::Value::Value(int)'),
            Method('Get','CXXMethodDecl','int',[],'Outer::Value::Get() const',const=True)])
        other = value('Other::Value',module='Geometry',methods=[
            Method('Copy','CXXMethodDecl','const Outer::Value &',[Parameter('v','const Outer::Value &')],
                   'Other::Value::Copy(const Outer::Value &) const',const=True)])
        index = {'status':'indexed_not_generated_or_compiled','records':[record.json(),other.json()],
                 'enums':[],'aliases':[],'scopes':[]}
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            plan = emit(ROOT,config,{'modules':config['modules'],'headers':[]},index,root)
            self.assertEqual({'Outer::Value':'Foundation','Other::Value':'Geometry'},plan['type_owners'])
            self.assertEqual({'Outer::Value','Other::Value'},{row['receiver'] for row in plan['members']})
            foundation = (root / 'interfaces/Foundation.i').read_text(encoding='utf-8')
            geometry = (root / 'interfaces/Geometry.i').read_text(encoding='utf-8')
            self.assertNotIn('namespace Outer',foundation)
            self.assertIn('class '+alias('Outer::Value'),foundation)
            self.assertIn('%rename(Outer_Value) '+alias('Outer::Value')+';',foundation)
            self.assertIn(alias('Outer::Value')+'(int x);',foundation)
            self.assertIn('%import "Foundation.i"',geometry)
            self.assertIn('using '+alias('Outer::Value')+' = ::Outer::Value;',geometry)
            self.assertIn('Outer::Value::Value(int)',{row['signature'] for row in plan['members']})


if __name__ == '__main__':
    unittest.main()
