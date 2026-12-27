from copy import deepcopy
from pathlib import Path
import sys,tempfile,unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'generator'))
from occtwrap.model import Record,Method,Parameter,sha256
from occtwrap.argument_vectors import qualify
from occtwrap.policy import Policy
from occtwrap.emit import _forward

class ArgumentVectors(unittest.TestCase):
    def fixture(self,root):
        header=root/'Owner.hxx';header.write_text('struct Owner { void Parse(int,const char* const*); };')
        (root/'FILES.cmake').write_text('set(OCCT_Owner_FILES Owner.hxx)')
        method={'name':'Parse','kind':'CXXMethodDecl','signature':'Owner::Parse(int,const char *const *)','result':'void',
                'parameters':[{'name':'count','type':'int','default':None},{'name':'argv','type':'const char *const *','default':None}],
                'native_symbol':'?Parse','access':'public','linkage':'visible_definition'}
        index={'records':[{'qualified_name':'Owner','module':'Draw','methods':[method]}]}
        discovery={'headers':[{'include':'Owner.hxx','path':str(header),'sha256':sha256(header),'package':'Owner'}]}
        recipe={'type':'Owner','module':'Draw','header':'Owner.hxx','header_sha256':sha256(header),'source':'Owner.hxx',
                'source_sha256':sha256(header),'signature':method['signature'],'native_symbol':'?Parse','count_index':0,'pointer_index':1,
                'lifetime':'borrowed_for_call','null_terminated':True}
        return index,discovery,{'rid':'win-x64','argument_vector_contracts':[recipe],'require_argument_contracts':True}

    def test_reviewed_counted_pointer_maps_to_owned_arguments_and_real_native_call(self):
        with tempfile.TemporaryDirectory() as tmp:
            index,discovery,config=self.fixture(Path(tmp));before=deepcopy(index);rows=qualify(index,discovery,config)
            self.assertEqual(before,index)
            record=Record('Owner','Owner','Owner.hxx','Draw')
            policy=Policy({'exclude_types':[],'type_policy':{'transient_root':'Standard_Transient'}},[record],[])
            method=Method('Parse','CXXMethodDecl','void',[Parameter('count','int'),Parameter('argv','const char *const *')],rows[0]['signature'])
            self.assertIsNotNone(policy.method(record,method).reason)
            policy.argument_vectors={('Owner',method.signature):rows[0]};binding=policy.method(record,method)
            self.assertIsNone(binding.reason);self.assertEqual('const OCCTBinding::Utf8Arguments &',binding.parameters[1].type)
            code=_forward(record,binding,binding.parameters,'Adapter',False)
            self.assertIn('argv.ForCall(count)',code);self.assertIn('->Parse(count, OCCT_arguments.Data())',code)
            self.assertEqual('const char *const *',method.parameters[1].type)

    def test_signature_source_access_count_and_lifetime_drift_are_rejected(self):
        for kind in ('header','source','symbol','private','deleted','template','kind','linkage','count','pointer','same','bool-index','defaults','retained','terminator','duplicate','missing'):
            with self.subTest(kind=kind),tempfile.TemporaryDirectory() as tmp:
                index,discovery,config=self.fixture(Path(tmp));method=index['records'][0]['methods'][0];rule=config['argument_vector_contracts'][0]
                if kind=='header':rule['header_sha256']='0'*64
                elif kind=='source':rule['source_sha256']='0'*64
                elif kind=='symbol':method['native_symbol']='?Other'
                elif kind=='private':method['access']='private'
                elif kind=='deleted':method['deleted']=True
                elif kind=='template':method['template']=True
                elif kind=='kind':method['kind']='CXXConstructorDecl'
                elif kind=='linkage':method['linkage']='missing_native_definition'
                elif kind=='count':method['parameters'][0]['type']='unsigned int'
                elif kind=='pointer':method['parameters'][1]['type']='char **'
                elif kind=='same':rule['pointer_index']=0
                elif kind=='bool-index':rule['count_index']=True
                elif kind=='defaults':method['parameters'][0]['default']='0'
                elif kind=='retained':rule['lifetime']='stored'
                elif kind=='terminator':rule['null_terminated']=False
                elif kind=='duplicate':config['argument_vector_contracts'].append(deepcopy(rule))
                elif kind=='missing':index['records'][0]['methods']=[]
                before=deepcopy(index)
                with self.assertRaises(ValueError):qualify(index,discovery,config)
                self.assertEqual(before,index)

    def test_focused_indexes_do_not_claim_unselected_contracts(self):
        with tempfile.TemporaryDirectory() as tmp:
            index,discovery,config=self.fixture(Path(tmp));index['records']=[]
            self.assertEqual([],qualify(index,discovery,config))

if __name__=='__main__':unittest.main()
