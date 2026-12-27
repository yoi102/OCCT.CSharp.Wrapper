from copy import deepcopy
from pathlib import Path
import sys,tempfile,unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'generator'))
from occtwrap.model import Record,Field,sha256
from occtwrap.owned_storage import qualify
from occtwrap.policy import Policy

class OwnedStorage(unittest.TestCase):
    def fixture(self,root):
        header=root/'Text.hxx';source=root/'Text.cxx'
        header.write_text('class Text { char* data; int size; };');source.write_text('// reviewed independent copy/destructor')
        (root/'FILES.cmake').write_text('set(OCCT_Text_FILES Text.hxx Text.cxx)')
        methods=[{'signature':'Text::Text(const Text &)','kind':'CXXConstructorDecl','native_symbol':'?Copy','linkage':'installed_native_export'},
                 {'signature':'Text::~Text()','kind':'CXXDestructorDecl','native_symbol':'?Dtor','linkage':'installed_native_export'}]
        record={'name':'Text','qualified_name':'Text','header':'Text.hxx','module':'Foundation','storage_complete':True,'storage_bases':[],
                'traits_measured':True,'copyable':True,'copy_assignable':True,'public_destructor':True,'heap_deletable':True,'nothrow_destructible':True,
                'storage_fields':[{'name':'data','canonical_type':'char *'},{'name':'size','canonical_type':'int'}],'methods':methods}
        index={'records':[record]};discovery={'headers':[{'include':'Text.hxx','path':str(header),'sha256':sha256(header),'package':'Text'}]}
        recipe={'type':'Text','module':'Foundation','header':'Text.hxx','header_sha256':sha256(header),'source':'Text.cxx','source_sha256':sha256(source),
                'semantics':'independent_copy_owned_storage','fields':{'data':'char *','size':'int'},
                'copy_constructor':{'signature':'Text::Text(const Text &)','native_symbol':'?Copy'},
                'destructor':{'signature':'Text::~Text()','native_symbol':'?Dtor'}}
        return index,discovery,{'rid':'win-x64','owned_storage_contracts':[recipe]}

    def test_exact_reviewed_value_is_usable_inside_nested_storage_without_allowing_borrowed_pointers(self):
        with tempfile.TemporaryDirectory() as tmp:
            index,discovery,config=self.fixture(Path(tmp));before=deepcopy(index);rows=qualify(index,discovery,config)
            self.assertEqual(before,index);self.assertEqual('reviewed_source_and_traits_not_runtime_qualified',rows[0]['status'])
            owner=Record('Text','Text','Text.hxx','Foundation',storage_complete=True,
                storage_fields=[Field('data','char *',canonical_type='char *'),Field('size','int',canonical_type='int')])
            safe=Record('Safe','Outer::Safe','Outer.hxx','Foundation',nested=True,nested_public=True,traits_measured=True,storage_complete=True,
                storage_fields=[Field('text','Text',canonical_type='Text')])
            borrowed=Record('Borrowed','Outer::Borrowed','Outer.hxx','Foundation',nested=True,nested_public=True,traits_measured=True,storage_complete=True,
                storage_fields=[Field('text','Text',canonical_type='Text'),Field('borrowed','int *',canonical_type='int *')])
            base={'exclude_types':[],'type_policy':{'transient_root':'Standard_Transient'}}
            self.assertIn(safe.qualified_name,Policy(base,[owner,safe,borrowed],[]).excluded_types)
            policy=Policy({**base,'qualified_owned_storage':{r['type'] for r in rows}},[owner,safe,borrowed],[])
            self.assertNotIn(safe.qualified_name,policy.excluded_types)
            self.assertIn('borrowed',policy.excluded_types[borrowed.qualified_name])

    def test_source_fields_traits_and_native_symbols_must_match_exact_review(self):
        for kind in ('header','source','manifest','module','semantics','field-type','field-extra','base','incomplete','transient',
                     'template','traits','copy','assign','dtor','delete','throwing-dtor','copy-symbol','copy-link','copy-access','dtor-kind','duplicate'):
            with self.subTest(kind=kind),tempfile.TemporaryDirectory() as tmp:
                index,discovery,config=self.fixture(Path(tmp));record=index['records'][0];rule=config['owned_storage_contracts'][0]
                if kind=='header':rule['header_sha256']='0'*64
                elif kind=='source':rule['source_sha256']='0'*64
                elif kind=='manifest':(Path(tmp)/'FILES.cmake').write_text('set(OCCT_Text_FILES Text.hxx)')
                elif kind=='module':record['module']='Other'
                elif kind=='semantics':rule['semantics']='borrowed'
                elif kind=='field-type':record['storage_fields'][0]['canonical_type']='int *'
                elif kind=='field-extra':record['storage_fields'].append({'name':'other','canonical_type':'int *'})
                elif kind=='base':record['storage_bases']=['Borrowed']
                elif kind=='incomplete':record['storage_complete']=False
                elif kind=='transient':record['transient']=True
                elif kind=='template':record['template']=True
                elif kind=='traits':record['traits_measured']=False
                elif kind=='copy':record['copyable']=False
                elif kind=='assign':record['copy_assignable']=False
                elif kind=='dtor':record['public_destructor']=False
                elif kind=='delete':record['heap_deletable']=False
                elif kind=='throwing-dtor':record['nothrow_destructible']=False
                elif kind=='copy-symbol':record['methods'][0]['native_symbol']='?Other'
                elif kind=='copy-link':record['methods'][0]['linkage']='missing_native_definition'
                elif kind=='copy-access':record['methods'][0]['access']='private'
                elif kind=='dtor-kind':record['methods'][1]['kind']='CXXMethodDecl'
                elif kind=='duplicate':config['owned_storage_contracts'].append(deepcopy(rule))
                before=deepcopy(index)
                with self.assertRaises(ValueError):qualify(index,discovery,config)
                self.assertEqual(before,index)

    def test_focused_index_does_not_claim_unselected_type(self):
        with tempfile.TemporaryDirectory() as tmp:
            index,discovery,config=self.fixture(Path(tmp));index['records']=[]
            self.assertEqual([],qualify(index,discovery,config))

if __name__=='__main__':unittest.main()
