from copy import deepcopy
from pathlib import Path
import json,sys,tempfile,unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'generator'))
from occtwrap.model import Record,Field,sha256,write_json
from occtwrap.inline_template_storage import inspect_ast,qualify,validate_recipe
from occtwrap.policy import Policy

class InlineTemplateStorage(unittest.TestCase):
    def recipe(self,root):
        header=root/'Vec.hxx';header.write_text('template<class T> class Vec { T v[3]; };')
        row={'type':'Vec<float>','template':'Vec','element':'float','extent':3,'field':'v','header':'Vec.hxx',
             'header_sha256':sha256(header),'semantics':'trivial_owned_scalar_array'}
        node={'kind':'ClassTemplateSpecializationDecl','name':'Vec','completeDefinition':True,
              'definitionData':{'isTriviallyCopyable':True,'isStandardLayout':True,'dtor':{'trivial':True}},
              'inner':[{'kind':'TemplateArgument','type':{'qualType':'float'}},{'kind':'FieldDecl','name':'v','type':{'qualType':'float[3]'}}]}
        return row,node,header

    def test_actual_specialization_shape_is_required_and_borrowed_storage_stays_excluded(self):
        with tempfile.TemporaryDirectory() as tmp:
            row,node,_=self.recipe(Path(tmp));shape=inspect_ast(json.dumps(node),row)
            self.assertEqual([{'name':'v','type':'float[3]'}],shape['fields'])
            color=Record('Color','Color','Color.hxx','Foundation',storage_complete=True,
                         storage_fields=[Field('rgb','Vec<float>',canonical_type='Vec<float>')])
            nested=Record('Value','Outer::Value','Outer.hxx','Foundation',nested=True,nested_public=True,traits_measured=True,storage_complete=True,
                          storage_fields=[Field('color','Color',canonical_type='Color')])
            borrowed=Record('Borrowed','Outer::Borrowed','Outer.hxx','Foundation',nested=True,nested_public=True,traits_measured=True,storage_complete=True,
                            storage_fields=[Field('color','Color',canonical_type='Color'),Field('pointer','int *',canonical_type='int *')])
            base={'exclude_types':[],'type_policy':{'transient_root':'Standard_Transient'}}
            self.assertIn(nested.qualified_name,Policy(base,[color,nested,borrowed],[]).excluded_types)
            policy=Policy({**base,'qualified_inline_template_storage':{row['type']}},[color,nested,borrowed],[])
            self.assertNotIn(nested.qualified_name,policy.excluded_types)
            self.assertIn('pointer',policy.excluded_types[borrowed.qualified_name])

    def test_wrong_argument_field_base_or_copy_traits_are_rejected(self):
        for change in ('argument','pointer','extra','name','base','copy','layout','destructor','missing'):
            with self.subTest(change=change),tempfile.TemporaryDirectory() as tmp:
                row,node,_=self.recipe(Path(tmp))
                if change=='argument':node['inner'][0]['type']['qualType']='double'
                elif change=='pointer':node['inner'][1]['type']['qualType']='float *[3]'
                elif change=='extra':node['inner'].append({'kind':'FieldDecl','name':'ptr','type':{'qualType':'void *'}})
                elif change=='name':node['inner'][1]['name']='other'
                elif change=='base':node['bases']=[{'type':{'qualType':'Base'}}]
                elif change=='copy':node['definitionData']['isTriviallyCopyable']=False
                elif change=='layout':node['definitionData']['isStandardLayout']=False
                elif change=='destructor':node['definitionData']['dtor']['trivial']=False
                elif change=='missing':node['completeDefinition']=False
                with self.assertRaises(ValueError):inspect_ast(json.dumps(node),row)

    def test_qualification_verifies_observation_receipts_and_current_header(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);row,node,header=self.recipe(root);shape=inspect_ast(json.dumps(node),row)
            ast=root/'ast.jsons';ast.write_text(json.dumps(node));cmd=root/'command.json';write_json(cmd,{'exit_code':0})
            observed={**shape,'status':'clang_scalar_storage_observed','header':row['header'],'header_sha256':row['header_sha256'],
                      'ast_path':str(ast),'ast_sha256':sha256(ast),'command_path':str(cmd),'command_sha256':sha256(cmd)}
            config={'rid':'win-x64','inline_template_contracts':[row],'production_toolchain':{'identity':{}},'require_inline_template_storage':True}
            discovery={'headers':[{'include':'Vec.hxx','path':str(header),'sha256':sha256(header)}]};index={'inline_template_storage':[observed]}
            self.assertEqual([row['type']],[r['type'] for r in qualify(index,discovery,config)])
            for change in ('ast','command','header','shape','missing','duplicate'):
                with self.subTest(change=change):
                    a=deepcopy(index);c=deepcopy(config);d=deepcopy(discovery)
                    if change=='ast':a['inline_template_storage'][0]['ast_sha256']='0'*64
                    elif change=='command':a['inline_template_storage'][0]['command_sha256']='0'*64
                    elif change=='header':d['headers'][0]['sha256']='0'*64
                    elif change=='shape':a['inline_template_storage'][0]['fields'][0]['type']='float *'
                    elif change=='missing':a['inline_template_storage']=[]
                    elif change=='duplicate':c['inline_template_contracts'].append(deepcopy(row))
                    with self.assertRaises(ValueError):qualify(a,d,c)

    def test_recipe_rejects_unknown_or_injected_cpp_type(self):
        with tempfile.TemporaryDirectory() as tmp:
            row,_,_=self.recipe(Path(tmp))
            for key,value in [('template','Vec;bad'),('element','void *'),('extent',True),('field','v;bad'),('header','../Vec.hxx')]:
                with self.subTest(key=key):
                    changed={**row,key:value}
                    with self.assertRaises(ValueError):validate_recipe(changed)

    def test_additional_scalar_domains_require_exact_argument_and_unaliased_owned_array(self):
        for element in ('bool', 'unsigned char', 'unsigned long long'):
            with self.subTest(element=element), tempfile.TemporaryDirectory() as tmp:
                row,node,_=self.recipe(Path(tmp))
                row.update(type='Vec<'+element+'>',element=element)
                node['inner'][0]['type']['qualType']=element
                node['inner'][1]['type']['qualType']=element+'[3]'
                self.assertEqual([{'name':'v','type':element+'[3]'}],inspect_ast(json.dumps(node),row)['fields'])
                # Width-equivalent aliases and pointers need separate identity
                # evidence; adding a domain never trusts an arbitrary spelling.
                node['inner'][1]['type']['qualType']=element+' *[3]'
                with self.assertRaises(ValueError):inspect_ast(json.dumps(node),row)
        with tempfile.TemporaryDirectory() as tmp:
            row,_,_=self.recipe(Path(tmp))
            for alias in ('size_t','uint8_t','uint64_t','Boolean','unsigned char *'):
                with self.subTest(alias=alias), self.assertRaises(ValueError):
                    validate_recipe({**row,'type':'Vec<'+alias+'>','element':alias})

    def test_rehashed_pointer_ast_cannot_be_hidden_by_a_scalar_summary(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);row,node,header=self.recipe(root);shape=inspect_ast(json.dumps(node),row)
            node['inner'][1]['type']['qualType']='float *[3]'
            ast=root/'ast.jsons';ast.write_text(json.dumps(node));cmd=root/'command.json';write_json(cmd,{'exit_code':0})
            observed={**shape,'status':'clang_scalar_storage_observed','header':row['header'],'header_sha256':row['header_sha256'],
                      'ast_path':str(ast),'ast_sha256':sha256(ast),'command_path':str(cmd),'command_sha256':sha256(cmd)}
            config={'rid':'win-x64','inline_template_contracts':[row],'require_inline_template_storage':True}
            discovery={'headers':[{'include':row['header'],'path':str(header),'sha256':sha256(header)}]}
            with self.assertRaises(ValueError):qualify({'inline_template_storage':[observed]},discovery,config)

if __name__=='__main__':unittest.main()
