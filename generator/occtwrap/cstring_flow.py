"""Prove all normal function exits return static ASCII literals or null.

This small AST control-flow interpreter never executes the C++ condition.
Unsupported statements/expressions and falling off the function stay pending.
Switch fallthrough, break and absent default are tracked explicitly.
"""
import re


def pure(node):
    kind, children = node.get('kind'), node.get('inner', [])
    if kind in ('ImplicitCastExpr','ParenExpr','ConstantExpr','ExprWithCleanups') and len(children)==1:
        return pure(children[0])
    if kind in ('IntegerLiteral','CharacterLiteral','CXXBoolLiteralExpr','CXXThisExpr'):
        return not children
    if kind=='DeclRefExpr':
        return not children and node.get('referencedDecl',{}).get('kind') in ('ParmVarDecl','EnumConstantDecl','VarDecl')
    if kind=='MemberExpr':
        return len(children)==1 and pure(children[0])
    if kind=='UnaryOperator':
        return node.get('opcode') in ('!','~','+','-') and len(children)==1 and pure(children[0])
    if kind=='BinaryOperator':
        return node.get('opcode') in ('==','!=','<','<=','>','>=','&&','||','&','|','^','+','-','*','/','%','<<','>>') and len(children)==2 and all(pure(c) for c in children)
    return False


def returned(node):
    children=node.get('inner',[]);kind=node.get('kind')
    if kind in ('ImplicitCastExpr','ParenExpr','ConstantExpr','ExprWithCleanups') and len(children)==1:
        if node.get('castKind')=='NullToPointer':
            value=children[0]
            if value.get('kind') in ('GNUNullExpr','CXXNullPtrLiteralExpr') or value.get('kind')=='IntegerLiteral' and value.get('value')=='0':
                return [{'kind':'null'}]
        return returned(children[0])
    if kind=='ConditionalOperator' and len(children)==3 and pure(children[0]):
        return returned(children[1])+returned(children[2])
    if kind in ('CXXNullPtrLiteralExpr','GNUNullExpr'):
        return [{'kind':'null'}]
    value=node.get('value','')
    if (kind=='StringLiteral' and re.fullmatch(r'(?:const\s+)?char\s*\[\d+\]',node.get('type',{}).get('qualType',''))
            and re.fullmatch(r'"[\x20-\x21\x23-\x5B\x5D-\x7E]*"',value)):
        return [{'kind':'static_ASCII_literal','value':value[1:-1]}]
    raise ValueError('Return is not an actual static ASCII literal or null')


def classify(node,record=None):
    bodies=[child for child in node.get('inner',[]) if child.get('kind')=='CompoundStmt']
    if len(bodies)!=1:raise ValueError('Literal return requires an actual function body')
    sources=[]
    def sequence(statements):
        exits={'next'}
        for statement in statements:
            observed=flow(statement) # Also inspect unreachable returns; never hide unknown values.
            if 'next' in exits:exits=(exits-{'next'})|observed
        return exits
    def flow(statement):
        kind,children=statement.get('kind'),statement.get('inner',[])
        if kind=='CompoundStmt':return sequence(children)
        if kind=='ReturnStmt' and len(children)==1:
            sources.extend(returned(children[0]));return {'return'}
        if kind=='CXXThrowExpr':return {'throw'}
        if kind=='BreakStmt' and not children:return {'break'}
        if kind=='NullStmt' and not children:return {'next'}
        if kind=='DeclStmt' and children and all(c.get('kind')=='StaticAssertDecl' for c in children):return {'next'}
        if kind=='IfStmt' and len(children) in (2,3) and not statement.get('hasInit') and not statement.get('hasVar'):
            if not pure(children[0]):raise ValueError('Unsupported literal-return condition')
            return flow(children[1])|(flow(children[2]) if len(children)==3 else {'next'})
        if kind=='SwitchStmt' and len(children)==2 and not statement.get('hasInit') and not statement.get('hasVar'):
            if not pure(children[0]) or children[1].get('kind')!='CompoundStmt':raise ValueError('Unsupported literal-return switch')
            sections=[];defaults=0
            def labeled(item):
                nonlocal defaults
                values=item.get('inner',[]);tag=item.get('kind')
                if tag=='CaseStmt' and len(values)==2 and pure(values[0]):
                    sections.append([]);labeled(values[1]);return
                if tag=='DefaultStmt' and len(values)==1:
                    defaults+=1;sections.append([]);labeled(values[0]);return
                if not sections:raise ValueError('Unlabeled runtime statement in literal-return switch')
                sections[-1].append(item)
            for item in children[1].get('inner',[]):labeled(item)
            if not sections or defaults>1:raise ValueError('Invalid literal-return switch labels')
            following={'next'};exits=set()
            for section in reversed(sections):
                local=sequence(section)
                current=(local-{'next','break'})|(following if 'next' in local else set())|({'next'} if 'break' in local else set())
                exits|=current;following=current
            return exits|({'next'} if defaults==0 else set())
        raise ValueError('Unsupported literal-return control flow: '+str(kind))
    exits=flow(bodies[0])
    if not sources or not exits or not exits<={'return','throw'}:
        raise ValueError('Literal-return function can fall through or has no observed return')
    return {'sources':sources,'nullable':any(s['kind']=='null' for s in sources),'fields':[],
            'return_policy':'original_call_once_then_independent_nullable_UTF8_snapshot',
            'control_flow_proof':'all_normal_exits_static_ASCII_literals_or_null'}
