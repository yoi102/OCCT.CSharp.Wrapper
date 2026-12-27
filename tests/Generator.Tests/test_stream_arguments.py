from pathlib import Path
from copy import deepcopy
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'generator'))
from occtwrap.stream_arguments import classify,candidates
from occtwrap.model import Method,Parameter,Record
from occtwrap.policy import Policy
from occtwrap.emit import _forward,binding_member


def param(identity='stream',type='Standard_IStream &'):
    return {'id':identity,'kind':'ParmVarDecl','name':identity,'type':{'qualType':type}}
def ref(identity='stream',type='Standard_IStream'):
    return {'kind':'DeclRefExpr','type':{'qualType':type},'referencedDecl':{'id':identity,'kind':'ParmVarDecl'}}
def integer(value=4):return {'kind':'IntegerLiteral','value':str(value),'type':{'qualType':'int'}}
def call(name='read',receiver=None,result='std::basic_istream<char>',arguments=None,lvalue=True):
    return {'kind':'CXXMemberCallExpr','type':{'qualType':result},'valueCategory':'lvalue' if lvalue else 'prvalue',
        'inner':[{'kind':'MemberExpr','name':name,'inner':[receiver or ref()],'type':{'qualType':'<bound member function type>'}},*(arguments or [])]}
def ret(value):return {'kind':'ReturnStmt','inner':[value]}
def body(*statements,result='int',parameters=None):
    return {'kind':'CXXMethodDecl','type':{'qualType':result+'(Standard_IStream &)'},
        'inner':[*(parameters or [param()]),{'kind':'CompoundStmt','inner':list(statements)}]}


class StreamArguments(unittest.TestCase):
    def test_direct_standard_read_and_status_queries_are_call_scoped(self):
        result=classify(body(call(arguments=[{'kind':'DeclRefExpr','type':{'qualType':'char *'}},integer()]),
            ret(call('good',result='bool',lvalue=False)),result='bool'))
        self.assertEqual([{'index':0,'direction':'input'}],result['parameters'])
        self.assertEqual([],result['return_alias_parameters'])
        self.assertEqual(['read','good'],[r['name'] for r in result['standard_operations']])

    def test_same_stream_return_after_read_is_an_owned_share_contract(self):
        result=classify(body(ret(call()),result='Standard_IStream &'))
        self.assertEqual([0],result['return_alias_parameters'])
        self.assertEqual('input',result['return_kind'])
        node=body({'kind':'LambdaExpr','inner':[ret(integer())]},ret(ref()),result='Standard_IStream &')
        self.assertEqual([0],classify(node)['return_alias_parameters'])

    def test_unknown_forwarding_storage_constructor_and_capture_remain_pending(self):
        uses=[{'kind':'CallExpr','inner':[{'kind':'DeclRefExpr'},ref()]},
              {'kind':'BinaryOperator','opcode':'=','inner':[{'kind':'MemberExpr'},{'kind':'UnaryOperator','opcode':'&','inner':[ref()]}]},
              {'kind':'CXXConstructExpr','inner':[ref()]},
              {'kind':'LambdaExpr','inner':[ref()]},
              {'kind':'VarDecl','inner':[ref()]},call('rdbuf',result='std::streambuf *',lvalue=False)]
        for use in uses:
            with self.subTest(use=use),self.assertRaises(ValueError):classify(body(use,ret(integer())))

    def test_std_manipulator_callback_is_not_treated_as_a_plain_insertion(self):
        callback={'kind':'ImplicitCastExpr','type':{'qualType':'std::ostream &(*)(std::ostream &)'},'inner':[{'kind':'DeclRefExpr'}]}
        expression=call('operator<<',receiver=ref(type='std::ostream'),result='std::ostream',arguments=[callback])
        with self.assertRaises(ValueError):classify(body(expression,ret(integer()),parameters=[param(type='std::ostream &')]))

    def test_two_native_stream_parameters_and_both_cursors_stay_distinct(self):
        result=classify(body(call(),call('write',ref('output','Standard_OStream'),'std::ostream'),ret(integer()),
            parameters=[param(),param('output','Standard_OStream &')]))
        self.assertEqual([{'index':0,'direction':'input'},{'index':1,'direction':'output'}],result['parameters'])

    def test_unknown_stream_return_branch_pointer_escape_and_nonlocal_paths_are_rejected(self):
        for node in (body(ret({'kind':'ConditionalOperator','inner':[integer(),ref(),ref('other')]}),result='Standard_IStream &'),
                     body(ret({'kind':'UnaryOperator','opcode':'&','inner':[ref()]}),result='void *'),
                     body({'kind':'GotoStmt'},ret(ref()),result='Standard_IStream &'),
                     body({'kind':'IndirectGotoStmt'},ret(integer())),body({'kind':'CXXTryStmt'},ret(integer())),
                     body({'kind':'IfStmt','inner':[integer(),ret(ref())]},result='Standard_IStream &')):
            with self.subTest(node=node),self.assertRaises(ValueError):classify(node)

    def test_goto_without_a_stream_return_keeps_every_use_check(self):
        jump={'kind':'GotoStmt'}
        result=classify(body(call('getline'),jump,call(),ret(integer())))
        self.assertEqual(['getline','read'],[r['name'] for r in result['standard_operations']])
        escape={'kind':'CXXConstructExpr','inner':[ref()]}
        for node in (body(jump,escape,ret(integer())),body(escape,jump,ret(integer()))):
            with self.subTest(node=node),self.assertRaises(ValueError):classify(node)

    def fixture(self):
        method=Method('Read','CXXMethodDecl','int',[Parameter('input','Standard_IStream &'),Parameter('count','int')],
            'Owner::Read(Standard_IStream &,int)',native_symbol='?Read',definition_available=True,linkage='visible_definition')
        record=Record('Owner','Owner','Owner.hxx','Foundation',methods=[method])
        policy=Policy({'exclude_types':[],'type_policy':{'transient_root':'Transient'},'native_memory_streams':True},[record],[])
        policy.stream_arguments={method.signature:{'native_symbol':'?Read','parameters':[{'index':0,'direction':'input'}],
            'return_alias_parameters':[],'return_kind':None}}
        return method,record,policy

    def test_policy_preserves_original_status_and_other_arguments_then_calls_original_once(self):
        method,record,policy=self.fixture();binding=policy.method(record,method)
        self.assertIsNone(binding.reason);self.assertEqual('int',binding.result)
        self.assertEqual('const OCCTBinding::NativeMemoryStream &',binding.parameters[0].type)
        text=_forward(record,binding,binding.parameters,'Read')
        self.assertEqual(1,text.count('$self->Read(input.Input(), count)'))
        self.assertIn('return $self->Read',text)
        policy.stream_arguments={}
        self.assertIsNotNone(policy.method(record,method).reason)

    def test_stream_reference_result_checks_identity_before_returning_an_independent_share(self):
        method,record,policy=self.fixture();method.result='Standard_IStream &'
        policy.stream_arguments[method.signature].update(return_alias_parameters=[0],return_kind='input')
        binding=policy.method(record,method)
        text=_forward(record,binding,binding.parameters,'Read')
        self.assertEqual('OCCTBinding::NativeMemoryStream',binding.result)
        self.assertIn('if (&OCCT_returnedStream == &input.Input()) return input.Share();',text)
        self.assertIn('throw OCCTBinding::GuardProgramError',text)
        row=binding_member('Foundation','Owner','Owner',binding,'native')
        self.assertEqual('checked_independent_shared_stream_wrapper',row['native_result_policy'])

    def test_native_global_stream_defaults_do_not_become_undefined_memory_stream_arguments(self):
        method,record,policy=self.fixture();method.parameters[0].default='std::cin'
        method.parameters[1].default='4'
        binding=policy.method(record,method)
        self.assertIsNone(binding.parameters[0].default)
        self.assertEqual('4',binding.parameters[1].default)

    def test_virtual_overrides_and_established_capture_forms_are_not_silently_remapped(self):
        method,record,_=self.fixture();base=record.json();base['qualified_name']='Base';base['methods'][0]['virtual_method']=True
        derived=record.json();derived['bases']=['Base']
        self.assertEqual({},candidates({'records':[base,derived]}))
        record.methods[0].result='void';record.methods[0].parameters=[Parameter('out','Standard_OStream &')]
        self.assertEqual({},candidates({'records':[record.json()]}))
        method,record,_=self.fixture()
        self.assertEqual({'Owner'},set(candidates({'records':[record.json()]})))
        index={'records':[record.json()],'stream_alias_captures':{'batches':[{'observations':[{'declaration':{'signature':method.signature}}]}]}}
        self.assertEqual({},candidates(index))


if __name__=='__main__':unittest.main()
