from copy import deepcopy
from pathlib import Path
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'generator'))
from occtwrap.clang_index import AstReader
from occtwrap.immutable_strings import qualify
from occtwrap.inline_cstrings import candidates,choose_batches,verify_declarations
from occtwrap.model import Record,Method,Parameter,sha256,write_json
from occtwrap.policy import Policy
from occtwrap.emit import _forward,_handle,_value


class InlineCStrings(unittest.TestCase):
    def fixture(self,root):
        path=root/'Owner.hxx'
        text='virtual const char* Name() const { return "Owner"; }'
        path.write_text(text)
        node={'kind':'CXXMethodDecl','name':'Name','mangledName':'?originalName','virtual':True,
            'type':{'qualType':'const char *() const'},'loc':{'file':str(path),'offset':20},
            'range':{'begin':{'offset':0},'end':{'offset':len(text)-1,'tokLen':1}},
            'inner':[{'kind':'CompoundStmt','inner':[{'kind':'ReturnStmt','inner':[
                {'kind':'ImplicitCastExpr','inner':[{'kind':'StringLiteral','value':'"Owner"','type':{'qualType':'const char[6]'}}]}]}]}]}
        reader=AstReader({},instance_literals=True)
        reader.prepare_locations(node)
        method=reader.method(node,'public','Owner')
        record=Record('Owner','Owner',path.name,'Foundation',methods=[method])
        index={'records':[record.json()],'scopes':[]}
        discovery={'headers':[{'include':path.name,'path':str(path),'sha256':sha256(path)}]}
        config={'rid':'win-x64','exclude_types':[],'type_policy':{'transient_root':'Transient'},
            'immutable_cstring_returns':True,'instance_literal_cstring_returns':True}
        return index,discovery,config,node

    def test_explicit_instance_literal_proof_keeps_original_virtual_call_and_checked_copy(self):
        with tempfile.TemporaryDirectory() as directory:
            index,discovery,config,_=self.fixture(Path(directory))
            before=deepcopy(index)
            contracts=qualify(index,discovery,config)
            record=Record.from_json(index['records'][0])
            policy=Policy(config,[record],[])
            policy.immutable_cstrings=contracts
            binding=policy.method(record,record.methods[0])
            self.assertIsNone(binding.reason)
            self.assertEqual('std::string',binding.result)
            text=_forward(record,binding,[],'Probe')
            self.assertIn('CopyNonNullCString($self->Name())',text)
            self.assertNotIn('Owner::Name()',text)
            for code in (_value(record,[binding],config,[],'OCCTBinding::DefaultOwnerPolicy'),
                         _handle(record,[binding],policy,[],'OCCTBinding::DefaultOwnerPolicy')):
                self.assertIn('CopyNonNullCString','\n'.join(code))
            self.assertEqual(before,index)

    def test_instance_proof_rejects_missing_identity_fields_or_native_dispatch_drift(self):
        for mutation in ('disabled','missing-proof','missing-field','signature','symbol','const','virtual','parameter','ref','access'):
            with self.subTest(mutation=mutation),tempfile.TemporaryDirectory() as directory:
                index,discovery,config,_=self.fixture(Path(directory))
                method=index['records'][0]['methods'][0]
                if mutation=='disabled':config['instance_literal_cstring_returns']=False
                elif mutation=='missing-proof':method['immutable_cstring_origin'].pop('instance_literal')
                elif mutation=='missing-field':method['immutable_cstring_origin']['declaration'].pop('signature')
                elif mutation=='signature':method['signature']='Other::Name() const'
                elif mutation=='symbol':method['native_symbol']='?other'
                elif mutation=='const':method['const']=False
                elif mutation=='virtual':method['virtual_method']=False
                elif mutation=='parameter':method['parameters']=[{'name':'x','type':'int','default':None}]
                elif mutation=='ref':method['ref_qualifier']='&&'
                else:method['access']='private'
                with self.assertRaises(ValueError):qualify(index,discovery,config)

    def test_dynamic_branch_null_and_side_effect_bodies_do_not_gain_literal_proof(self):
        for mutation in ('dynamic','branch','null','side-effect'):
            with self.subTest(mutation=mutation),tempfile.TemporaryDirectory() as directory:
                _,_,_,node=self.fixture(Path(directory))
                body=node['inner'][0]
                literal=body['inner'][0]['inner'][0]['inner'][0]
                if mutation=='dynamic':literal['kind']='MemberExpr'
                elif mutation=='branch':body['inner'][0]['kind']='IfStmt'
                elif mutation=='null':literal['kind']='CXXNullPtrLiteralExpr'
                else:body['inner'].insert(0,{'kind':'CallExpr'})
                reader=AstReader({},instance_literals=True)
                reader.prepare_locations(node)
                self.assertIsNone(reader.method(node,'public','Owner').immutable_cstring_origin)

    def test_replay_selection_covers_each_original_inline_symbol_once_and_rejects_missing_AST(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            index,_,_,_=self.fixture(root)
            method=index['records'][0]['methods'][0]
            method['immutable_cstring_origin']=None
            self.assertEqual({'?originalName'},set(candidates(index)))
            receipt=root/'translation-units/batch/command.json'
            receipt.parent.mkdir(parents=True)
            write_json(receipt,{'exit_code':0,'status':'indexed','headers':[{'include':'Owner.hxx'}]})
            wanted,batches=choose_batches(index,root)
            self.assertEqual(1,len(wanted))
            self.assertEqual([(receipt,['?originalName'])],batches)
            write_json(receipt,{'exit_code':1,'status':'failed','headers':[{'include':'Owner.hxx'}]})
            with self.assertRaises(ValueError):choose_batches(index,root)

    def test_free_function_raw_AST_selection_keeps_module_identity_for_shared_namespace(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            method=Method('Name','FunctionDecl','const char *',[],'::Name()',
                definition_available=True,native_symbol='?FreeName').__dict__
            index={'records':[],'scopes':[
                {'name':'','module':'First','headers':['First.hxx'],'methods':[]},
                {'name':'','module':'Second','headers':['Second.hxx'],'methods':[method]}]}
            for name in ('First','Second'):
                write_json(root/('translation-units/'+name+'/command.json'),
                    {'exit_code':0,'status':'indexed','headers':[{'include':name+'.hxx'}]})
            _,chosen=choose_batches(index,root)
            self.assertEqual(root/'translation-units/Second/command.json',chosen[0][0])

    def test_original_declaration_audit_preserves_distinct_template_overloads_with_same_printed_signature(self):
        index={'records':[{'qualified_name':'Template','methods':[
            {'signature':'Template::construct(int)','native_symbol':None,'template':True,'parameters':[{'name':'first','type':'int'}]},
            {'signature':'Template::construct(int)','native_symbol':None,'template':True,'parameters':[{'name':'second','type':'int'}]}]}], 'scopes':[]}
        verify_declarations(index,deepcopy(index),{})
        changed=deepcopy(index)
        changed['records'][0]['methods'][1]['parameters'][0]['name']='changed'
        with self.assertRaises(ValueError):verify_declarations(index,changed,{})


if __name__=='__main__':unittest.main()
