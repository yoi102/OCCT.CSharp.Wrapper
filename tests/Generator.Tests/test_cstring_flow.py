from pathlib import Path
import sys
import unittest
from copy import deepcopy

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'generator'))
from occtwrap.cstring_flow import classify
from occtwrap.literal_cstrings import candidates
from occtwrap.clang_index import AstReader


def literal(text):
    return {'kind':'StringLiteral','value':'"'+text+'"','type':{'qualType':'const char['+str(len(text)+1)+']'}}
def ret(value):return {'kind':'ReturnStmt','inner':[value]}
def body(*statements):return {'kind':'CXXMethodDecl','inner':[{'kind':'CompoundStmt','inner':list(statements)}]}
def condition():return {'kind':'DeclRefExpr','referencedDecl':{'kind':'ParmVarDecl','name':'value'}}
def case(number,statement):return {'kind':'CaseStmt','inner':[{'kind':'ConstantExpr','inner':[{'kind':'IntegerLiteral','value':str(number)}]},statement]}
def default(statement):return {'kind':'DefaultStmt','inner':[statement]}
def switch(*sections):return {'kind':'SwitchStmt','inner':[condition(),{'kind':'CompoundStmt','inner':list(sections)}]}


class CStringFlow(unittest.TestCase):
    def test_if_else_and_conditional_return_keep_null_distinct_from_empty(self):
        nullable={'kind':'ConditionalOperator','inner':[condition(),literal(''),{'kind':'CXXNullPtrLiteralExpr'}]}
        result=classify(body({'kind':'IfStmt','hasElse':True,'inner':[condition(),ret(literal('first')),ret(nullable)]}))
        self.assertTrue(result['nullable'])
        self.assertEqual([{'kind':'static_ASCII_literal','value':'first'},{'kind':'static_ASCII_literal','value':''},{'kind':'null'}],result['sources'])

    def test_switch_chained_labels_fallthrough_and_default_are_exhaustive(self):
        node=body(switch(case(1,case(2,ret(literal('pair')))),case(3,{'kind':'NullStmt'}),default(ret(literal('other')))))
        self.assertFalse(classify(node)['nullable'])

    def test_break_and_absent_default_need_an_actual_following_return(self):
        for node in (body(switch(case(1,ret(literal('one'))))),
                     body(switch(case(1,{'kind':'BreakStmt'}),default(ret(literal('other')))))):
            with self.assertRaises(ValueError):classify(node)
            node['inner'][0]['inner'].append(ret(literal('fallback')))
            self.assertFalse(classify(node)['nullable'])

    def test_nested_switch_break_exits_its_switch_not_the_function(self):
        nested=switch(case(1,{'kind':'BreakStmt'}),default(ret(literal('inside'))))
        outer=body(switch(case(2,nested),default(ret(literal('outside')))),ret(literal('fallback')))
        self.assertEqual(3,len(classify(outer)['sources']))

    def test_early_return_without_else_can_be_completed_by_trailing_return(self):
        node=body({'kind':'IfStmt','inner':[condition(),ret(literal('yes'))]},ret(literal('no')))
        self.assertEqual(2,len(classify(node)['sources']))
        node['inner'][0]['inner'].pop()
        with self.assertRaises(ValueError):classify(node)

    def test_unknown_returns_side_effects_loops_and_incomplete_paths_remain_pending(self):
        for bad in ({'kind':'MemberExpr','name':'raw'}, {'kind':'CallExpr'},
                    {'kind':'StringLiteral','value':'"wide"','type':{'qualType':'const wchar_t[5]'}},
                    {'kind':'StringLiteral','value':'"\\377"','type':{'qualType':'const char[2]'}}):
            with self.assertRaises(ValueError):classify(body(ret(bad)))
        for bad in ({'kind':'CallExpr'}, {'kind':'WhileStmt'}, {'kind':'GotoStmt'},
                    {'kind':'DeclStmt','inner':[{'kind':'VarDecl'}]}):
            with self.assertRaises(ValueError):classify(body(bad,ret(literal('after'))))
        with self.assertRaises(ValueError):classify(body({'kind':'IfStmt','inner':[{'kind':'CallExpr'},ret(literal('yes')),ret(literal('no'))]}))

    def test_unreachable_unknown_return_is_not_hidden_by_an_earlier_literal(self):
        with self.assertRaises(ValueError):classify(body(ret(literal('first')),ret({'kind':'DeclRefExpr'})))

    def test_throwing_path_does_not_require_a_fake_string_return(self):
        self.assertFalse(classify(body({'kind':'IfStmt','inner':[condition(),{'kind':'CXXThrowExpr'}]},ret(literal('ok'))))['nullable'])
        with self.assertRaises(ValueError):classify(body({'kind':'CXXThrowExpr'}))

    def test_candidate_inventory_excludes_already_owned_or_immutable_mappings(self):
        method={'signature':'A::Text() const','native_symbol':'?text','result':'const char *','access':'public','linkage':'installed_native_export'}
        record={'qualified_name':'A','methods':[method]}
        index={'records':[record]}
        self.assertEqual({'?text'},set(candidates(index)['A']['methods']))
        previous=deepcopy(index)
        index['owned_cstring_returns']={'batches':[{'observations':[{'declaration':{'signature':method['signature']}}]}]}
        self.assertEqual({},candidates(index))
        previous['records'][0]['methods'][0]['immutable_cstring_origin']={'proof':'already-qualified'}
        self.assertEqual({},candidates(previous))

    def test_out_of_line_static_modifier_comes_from_actual_same_symbol_redeclaration_chain(self):
        prototype={'id':'header','kind':'CXXMethodDecl','name':'Name','mangledName':'?Name','storageClass':'static','type':{'qualType':'const char *()'}}
        definition={'id':'body','previousDecl':'header','kind':'CXXMethodDecl','name':'Name','mangledName':'?Name',
                    'type':{'qualType':'const char *()'},'inner':[{'kind':'CompoundStmt','inner':[ret(literal('A'))]}]}
        reader=AstReader({});reader.prepare_locations({'inner':[prototype,definition]})
        self.assertTrue(reader.method(definition,'public','Owner').static)
        chain=reader.static_redeclarations(definition)
        detached=AstReader({});detached.declarations_by_id={r['id']:r for r in chain}
        self.assertEqual(chain,detached.static_redeclarations(definition))
        self.assertTrue(detached.method(definition,'public','Owner').static)
        reader.prepare_locations({'referencedDecl':{'id':'header','kind':'CXXMethodDecl','name':'Name'}})
        self.assertTrue(reader.method(definition,'public','Owner').static)

    def test_static_redeclaration_cannot_borrow_another_symbol_or_guess_missing_context(self):
        node={'id':'body','previousDecl':'header','kind':'CXXMethodDecl','name':'Name','mangledName':'?Name','type':{'qualType':'const char *()'}}
        for previous in ({'id':'header','kind':'CXXMethodDecl','mangledName':'?Other','storageClass':'static'},
                         {'id':'header','kind':'CXXMethodDecl','mangledName':'?Name','previousDecl':'body'},None):
            reader=AstReader({});reader.declarations_by_id={'header':previous} if previous else {}
            self.assertFalse(reader.method(node,'public','Owner').static)


if __name__=='__main__':unittest.main()
