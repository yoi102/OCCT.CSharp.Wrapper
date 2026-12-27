from pathlib import Path
from copy import deepcopy
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'generator'))
from occtwrap.stream_aliases import candidates,classify
from occtwrap.model import Record,Method,Parameter
from occtwrap.policy import Policy
from occtwrap.emit import _forward,_namespace,binding_member


def reference(identity='stream'):
    return {'kind':'DeclRefExpr','referencedDecl':{'id':identity,'kind':'ParmVarDecl','name':'out'}}
def ret(value=None):return {'kind':'ReturnStmt','inner':[value or reference()]}
def body(*statements):
    return {'kind':'CXXMethodDecl','inner':[{'id':'stream','kind':'ParmVarDecl','name':'out','type':{'qualType':'Standard_OStream &'}},
        {'kind':'CompoundStmt','inner':list(statements)}]}


class StreamAliases(unittest.TestCase):
    def test_parameter_declaration_identity_is_preserved_through_all_branches(self):
        node=body({'kind':'IfStmt','hasElse':True,'inner':[{'kind':'CallExpr'},ret(),ret()]})
        proof=classify(node)
        self.assertEqual(0,proof['parameter_index']);self.assertEqual(2,len(proof['returns']))
        self.assertEqual('preserved_with_runtime_alias_check',proof['virtual_dispatch'])

    def test_same_name_other_parameter_local_and_forwarded_results_do_not_prove_aliases(self):
        for value in (reference('other'),{'kind':'DeclRefExpr','referencedDecl':{'id':'stream','kind':'VarDecl'}},
                      {'kind':'CXXMemberCallExpr'},{'kind':'MemberExpr'},
                      {'kind':'ImplicitCastExpr','castKind':'DerivedToBase','inner':[reference()]}):
            with self.subTest(value=value),self.assertRaises(ValueError):classify(body(ret(value)))

    def test_loops_with_trailing_return_and_lambda_returns_are_kept_in_their_own_scope(self):
        node=body({'kind':'ForStmt','inner':[{'kind':'CompoundStmt','inner':[{'kind':'CallExpr'}]}]},
            {'kind':'LambdaExpr','inner':[ret({'kind':'IntegerLiteral','value':'9'})]},ret())
        self.assertEqual(1,len(classify(node)['returns']))

    def test_incomplete_or_nonlocal_paths_and_unreachable_wrong_returns_are_rejected(self):
        for node in (body({'kind':'IfStmt','inner':[{},ret()]}),body({'kind':'ForStmt','inner':[ret()]}),
                     body({'kind':'GotoStmt'},ret()),body({'kind':'GCCAsmStmt'},ret()),body({'kind':'SEHTryStmt'},ret()),
                     body(ret(),ret(reference('other'))),
                     body(ret({'kind':'ConditionalOperator','inner':[{'kind':'StmtExpr'},reference(),reference()]}))):
            with self.subTest(node=node),self.assertRaises(ValueError):classify(node)

    def fixture(self):
        method=Method('Dump','CXXMethodDecl','Standard_OStream &',
            [Parameter('out','Standard_OStream &'),Parameter('depth','int','-1')],'Owner::Dump(Standard_OStream &,int) const',
            const=True,native_symbol='?Dump',definition_available=True,linkage='visible_definition')
        record=Record('Owner','Owner','Owner.hxx','Foundation',methods=[method])
        policy=Policy({'exclude_types':[],'type_policy':{'transient_root':'Transient'}},[record],[])
        policy.stream_aliases={method.signature:{'native_symbol':'?Dump','parameter_index':0}}
        return method,record,policy

    def test_candidates_require_one_mutable_stream_reference_and_original_callable_body_category(self):
        method,record,_=self.fixture();index={'records':[record.json()]}
        self.assertEqual(1,len(candidates(index)['Owner']['methods']))
        for mutation in ('const','double','template','abstract','missing'):
            changed=deepcopy(index);m=changed['records'][0]['methods'][0]
            if mutation=='const':m['parameters'][0]['type']='const Standard_OStream &'
            elif mutation=='double':m['parameters'].append({'name':'other','type':'std::ostream &','default':None})
            elif mutation=='template':m['template']=True
            elif mutation=='abstract':m['abstract']=True
            else:m['linkage']='missing_native_definition'
            self.assertEqual({},candidates(changed))

    def test_original_call_once_alias_guard_and_capture_keep_other_arguments_and_const_dispatch(self):
        method,record,policy=self.fixture();binding=policy.method(record,method)
        self.assertIsNone(binding.reason);self.assertEqual('OCCTBinding::CapturedStreamBytes',binding.result)
        self.assertEqual(['depth'],[p.name for p in binding.parameters])
        original=deepcopy(method)
        for handle in (False,True):
            text=_forward(record,binding,binding.parameters,'Dump',handle=handle)
            self.assertEqual(1,text.count('Dump(capture, depth)'))
            self.assertLess(text.index('auto& OCCT_returnedStream'),text.index('&OCCT_returnedStream != &capture'))
            self.assertLess(text.index('&OCCT_returnedStream != &capture'),text.index('return OCCTBinding::CapturedStreamBytes{capture.str()}'))
            if handle:self.assertIn('static_cast<const Owner&>(**$self).Dump',text)
        self.assertEqual(original,method)
        row=binding_member('Foundation','Owner','Owner',binding,'native')
        self.assertEqual('same_output_stream_byte_capture',row['native_result_policy'])

    def test_static_facade_carries_the_alias_guard_and_missing_contract_stays_excluded(self):
        method,record,policy=self.fixture();method.static=True
        binding=policy.method(record,method);support=[]
        text='\n'.join(_namespace({'name':'Owner','module':'Foundation'},[binding],support,static_owner=record))
        self.assertIn('auto& OCCT_returnedStream = Owner::Dump(capture, depth);',text)
        self.assertIn('&OCCT_returnedStream != &capture',text)
        policy.stream_aliases={}
        self.assertIsNotNone(policy.method(record,method).reason)

    def test_symbol_mismatch_is_rejected_and_existing_void_capture_is_preserved(self):
        method,record,policy=self.fixture()
        policy.stream_aliases[method.signature]['native_symbol']='?Wrong'
        with self.assertRaises(ValueError):policy.method(record,method)
        policy.stream_aliases={};method.result='void'
        binding=policy.method(record,method)
        self.assertIsNone(binding.reason);self.assertTrue(binding.stream_capture);self.assertIsNone(binding.stream_alias)
        text=_forward(record,binding,binding.parameters,'Dump')
        self.assertIn('$self->Dump(capture, depth);',text);self.assertNotIn('OCCT_returnedStream',text)
        self.assertEqual('std::string',binding.result);self.assertIn('return capture.str();',text)

    def test_a_named_binary_writer_gives_bytes_and_not_text(self):
        method,record,policy=self.fixture();policy.stream_aliases={};method.result='void'
        policy.config['binary_stream_captures']=['Own*::Du*']
        binding=policy.method(record,method)
        self.assertIsNone(binding.reason);self.assertEqual('OCCTBinding::CapturedStreamBytes',binding.result)
        text=_forward(record,binding,binding.parameters,'Dump')
        self.assertIn('$self->Dump(capture, depth);',text);self.assertNotIn('OCCT_returnedStream',text)
        self.assertIn('return OCCTBinding::CapturedStreamBytes{capture.str()};',text)
        self.assertEqual('binary_output_stream_byte_capture_D189',
                         binding_member('Foundation','Owner','Owner',binding,'native')['native_result_policy'])
        policy.config['binary_stream_captures']=['Own*::Write*']
        self.assertEqual('std::string',policy.method(record,method).result)


if __name__=='__main__':unittest.main()
