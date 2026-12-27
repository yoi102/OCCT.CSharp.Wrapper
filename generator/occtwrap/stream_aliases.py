"""Capture output methods whose original return aliases their stream argument.

The source observation proves return identity, not arbitrary stream ownership.
Full caller-owned/binary/custom stream APIs remain a separate pending category.
"""
from .owned_cstrings import observation as observe_original, qualify as qualify_original
from .policy import bare


def output_reference(spelling):
    return (bare(spelling) in ('std::ostream','Standard_OStream') and '&' in spelling
            and not any(token in spelling for token in ('const','volatile','&&','*')))


def candidates(index):
    result={}
    for record in index['records']:
        if record.get('template') or record.get('concrete_template') or record.get('persistent_template'):continue
        methods={m['native_symbol']:m for m in record['methods'] if m.get('native_symbol')
            and m.get('access')=='public' and not any(m.get(k) for k in ('template','deleted','abstract','variadic'))
            and m.get('kind')=='CXXMethodDecl' and output_reference(m['result'])
            and sum(output_reference(p['type']) for p in m['parameters'])==1
            and m.get('linkage') in ('visible_definition','installed_native_export','virtual_dispatch')}
        if methods:result[record['qualified_name']]={'record':record,'methods':methods}
    return result


def classify(node,record=None):
    parameters=[p for p in node.get('inner',[]) if p.get('kind')=='ParmVarDecl']
    streams=[(i,p) for i,p in enumerate(parameters) if output_reference(p.get('type',{}).get('qualType',''))]
    bodies=[p for p in node.get('inner',[]) if p.get('kind')=='CompoundStmt']
    if len(streams)!=1 or len(bodies)!=1:raise ValueError('Stream capture requires one actual output reference and a body')
    position,parameter=streams[0]
    if not parameter.get('id'):raise ValueError('Stream parameter has no original AST declaration identity')
    returns=[]
    def returned(value):
        children=value.get('inner',[]);kind=value.get('kind')
        if kind in ('ParenExpr','ImplicitCastExpr','ExprWithCleanups') and len(children)==1:
            if kind=='ImplicitCastExpr' and value.get('castKind') not in ('NoOp','LValueToRValue'):
                raise ValueError('Stream return uses an unqualified cast')
            return returned(children[0])
        if kind=='ConditionalOperator' and len(children)==3:
            inspect(children[0])
            returned(children[1]);returned(children[2]);return
        reference=value.get('referencedDecl',{})
        if kind!='DeclRefExpr' or reference.get('kind')!='ParmVarDecl' or reference.get('id')!=parameter['id']:
            raise ValueError('Stream result is not the original output parameter reference')
        returns.append({'parameter_id':parameter['id'],'parameter_index':position})
    def inspect(value):
        kind=value.get('kind');children=value.get('inner',[])
        if kind in ('LambdaExpr','CXXRecordDecl','ClassTemplateDecl'):return
        if kind in ('GotoStmt','IndirectGotoStmt','CXXTryStmt','CoroutineBodyStmt','StmtExpr','GCCAsmStmt','MSAsmStmt','SEHTryStmt','SEHLeaveStmt'):
            raise ValueError('Unqualified nonlocal stream-return control flow')
        if kind=='ReturnStmt':
            if len(children)!=1:raise ValueError('Stream result has no actual expression')
            returned(children[0]);return
        for child in children:inspect(child)
    def closed(value):
        kind=value.get('kind');children=value.get('inner',[])
        if kind in ('ReturnStmt','CXXThrowExpr'):return True
        if kind=='CompoundStmt':return any(closed(child) for child in children)
        if kind=='IfStmt' and value.get('hasElse') and len(children)>=3:
            return closed(children[-2]) and closed(children[-1])
        # Loops and switches may reach the following statement. A subsequent
        # closed statement proves those exits too; do not guess exhaustiveness.
        return False
    inspect(bodies[0])
    if not returns or not closed(bodies[0]):raise ValueError('Stream function can fall through or has no observed return')
    return {'parameter_index':position,'parameter_name':parameter.get('name'),
    'return_policy':'original_call_once_checked_same_stream_then_independent_byte_snapshot',
        'return_alias_proof':'every_observed_return_is_original_parameter_and_normal_exit_is_closed',
        'returns':returns,'virtual_dispatch':'preserved_with_runtime_alias_check'}


def observation(node,reader,record,method,discovery):
    return observe_original(node,reader,record,method,discovery,classifier=classify)


def qualify(index,discovery,config):
    return qualify_original(index,discovery,config,candidate_factory=candidates,classifier=classify,
                            bundle_key='stream_alias_captures',require_storage=False)
