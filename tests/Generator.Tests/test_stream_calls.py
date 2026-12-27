from pathlib import Path
from copy import deepcopy
import sys
import tempfile
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'generator'))
from occtwrap.stream_calls import standard_nonmember
from occtwrap.stream_arguments import classify,stream_kind,solve


def fixture(root):
    header=root/'ostream';header.write_text('frozen std declaration')
    source=root/'original.cxx';source.write_text('original call')
    node={'kind':'CXXOperatorCallExpr','range':{'begin':{'offset':12},'end':{'offset':20,'tokLen':1}}}
    declaration={'name':'operator<<','kind':'FunctionDecl','symbol':'?actual_std_operator',
        'parameters':['std::basic_ostream<char> &','const char *'],'result':'std::basic_ostream<char> &',
        'parents':[{'kind':'Namespace','name':'std'},{'kind':'LinkageSpec','name':''}],
        'source':{'path':str(header),'sha256':'frozen','offset':11}}
    context={'calls':[{'path':str(source),'begin':12,'end':21,'callee':declaration}],
        'caller_source':str(source),'included_files':[{'path':str(header),'sha256':'frozen'}],'msvc_include':str(root)}
    return node,context


class StreamCalls(unittest.TestCase):
    def test_exact_source_extent_namespace_symbol_origin_and_signature_are_required(self):
        with tempfile.TemporaryDirectory() as directory:
            node,context=fixture(Path(directory));proof=standard_nonmember(node,context)
            self.assertEqual('output',proof['direction'])
            self.assertEqual('?actual_std_operator',proof['symbol'])
            for mutation in ('extent','namespace','symbol','kind','user_parameter','origin','ambiguous','wrong_source','direction'):
                changed=deepcopy(context);declaration=changed['calls'][0]['callee']
                if mutation=='extent':changed['calls'][0]['end']+=1
                elif mutation=='namespace':declaration['parents']=[]
                elif mutation=='symbol':declaration['symbol']=''
                elif mutation=='kind':declaration['kind']='CXXMethod'
                elif mutation=='user_parameter':declaration['parameters'][1]='const User &'
                elif mutation=='origin':changed['msvc_include']=str(Path(directory)/'different-sdk')
                elif mutation=='ambiguous':changed['calls'].append(deepcopy(changed['calls'][0]))
                elif mutation=='wrong_source':changed['calls'][0]['path']+='other'
                elif mutation=='direction':declaration['name']='operator>>'
                with self.subTest(mutation=mutation):self.assertIsNone(standard_nonmember(node,changed))

    def test_standard_char_operator_extends_alias_tracking_without_trusting_global_same_name(self):
        with tempfile.TemporaryDirectory() as directory:
            expression,context=fixture(Path(directory))
            expression.update(type={'qualType':'basic_ostream<char>'},valueCategory='lvalue',inner=[
                {'kind':'ImplicitCastExpr','inner':[{'kind':'DeclRefExpr','referencedDecl':{'kind':'FunctionDecl','name':'operator<<'}}]},
                {'kind':'DeclRefExpr','type':{'qualType':'Standard_OStream'},'referencedDecl':{'id':'stream','kind':'ParmVarDecl'}},
                {'kind':'StringLiteral','type':{'qualType':'const char[2]'},'value':'"a"'}])
            node={'kind':'CXXMethodDecl','type':{'qualType':'Standard_OStream &(Standard_OStream &)'},'inner':[
                {'kind':'ParmVarDecl','id':'stream','type':{'qualType':'Standard_OStream &'}},
                {'kind':'CompoundStmt','inner':[{'kind':'ReturnStmt','inner':[expression]}]}]}
            with self.assertRaises(ValueError):classify(node)
            result=classify(node,context=context)
            self.assertEqual([0],result['return_alias_parameters'])
            self.assertEqual(1,len(result['resolved_standard_functions']))
            context['calls'][0]['callee']['parents']=[]
            with self.assertRaises(ValueError):classify(node,context=context)

    def test_only_real_narrow_stream_spellings_are_selected(self):
        for bad in ('std::basic_istream<char16_t>','std::basic_istream<char,evil_traits>',
                    'std::basic_ostream<character>','User::istream','basic_istream<char>'):
            self.assertIsNone(stream_kind(bad))
        self.assertEqual('input',stream_kind('std::basic_istream<char, std::char_traits<char>> &'))

    def graph_fixture(self,root,cycle=False):
        def proof(owner,symbol,callee=None):
            statements=[{'kind':'ReturnStmt','inner':[{'kind':'IntegerLiteral','value':'0'}]}]
            if callee:statements.insert(0,{'kind':'CallExpr','range':{'begin':{'offset':12},'end':{'offset':20,'tokLen':1}},
                'type':{'qualType':'int'},'inner':[{'kind':'DeclRefExpr'},
                    {'kind':'DeclRefExpr','type':{'qualType':'Standard_IStream'},'referencedDecl':{'kind':'ParmVarDecl','id':owner}}]})
            node={'kind':'CXXMethodDecl','type':{'qualType':'int(Standard_IStream &)'},'inner':[
                {'kind':'ParmVarDecl','id':owner,'type':{'qualType':'Standard_IStream &'}},
                {'kind':'CompoundStmt','inner':statements}]}
            return {'owner':owner,'declaration':{'native_symbol':symbol,'signature':owner+'::Read(Standard_IStream &)'},
                'source':{'path':str(root/(owner+'.cxx')),'sha256':'frozen'},'node':node,'classification':{'untrusted':'must not be used as a seed'}}
        leaf=proof('Leaf','?leaf','?parent' if cycle else None);parent=proof('Parent','?parent','?leaf')
        contexts={owner:{'calls':[{'path':str(root/(owner+'.cxx')),'begin':12,'end':21,'callee':{
            'kind':'CXXMethod','symbol':symbol}}]} for owner,symbol in (('Parent','?leaf'),('Leaf','?parent'))}
        index={'records':[{'qualified_name':owner} for owner in ('Leaf','Parent')],
            'native_memory_streams':{'batches':[{'observations':[parent,leaf]}]}}
        return index,contexts

    def test_forwarding_uses_actual_callee_symbol_and_a_previously_proved_leaf(self):
        with tempfile.TemporaryDirectory() as directory:
            index,contexts=self.graph_fixture(Path(directory));known,rejected,rounds=solve(index,contexts)
            self.assertEqual([1,1],rounds);self.assertEqual({'?leaf','?parent'},set(known))
            forwarded=known['?parent']['classification']['qualified_forwarded_calls']
            self.assertEqual('?leaf',forwarded[0]['native_symbol'])
            contexts['Parent']['calls'][0]['callee']['symbol']='?same_name_different_function'
            known,_,_=solve(index,contexts)
            self.assertEqual({'?leaf'},set(known))

    def test_cycles_and_preexisting_claimed_classifications_are_not_qualification_seeds(self):
        with tempfile.TemporaryDirectory() as directory:
            index,contexts=self.graph_fixture(Path(directory),cycle=True)
            known,rejected,rounds=solve(index,contexts)
            self.assertEqual({},known);self.assertEqual([],rounds);self.assertEqual(2,len(rejected))

    def test_conflicting_native_body_sources_are_not_silently_selected(self):
        with tempfile.TemporaryDirectory() as directory:
            index,contexts=self.graph_fixture(Path(directory));duplicate=deepcopy(index['native_memory_streams']['batches'][0]['observations'][0])
            duplicate['source']['sha256']='different';index['native_memory_streams']['batches'][0]['observations'].append(duplicate)
            with self.assertRaises(ValueError):solve(index,contexts)


if __name__=='__main__':unittest.main()
