"""Source-qualified call-scoped I/O references backed by an owned memory stream.

Unknown forwarding, address storage, callbacks and local reader construction
remain pending. This first pass admits direct standard stream operations only.
"""
from pathlib import Path
from .policy import bare
from .owned_cstrings import observation as observe_original,qualify as qualify_original

TYPE='OCCTBinding::NativeMemoryStream'


def stream_kind(spelling):
    value=''.join(bare(spelling).split()).rstrip('*')
    if value in ('Standard_IStream','std::istream','std::basic_istream<char>','std::basic_istream<char,std::char_traits<char>>'):return 'input'
    if value in ('Standard_OStream','std::ostream','std::basic_ostream<char>','std::basic_ostream<char,std::char_traits<char>>'):return 'output'
    if value in ('std::ios','std::ios_base','std::basic_ios<char>','std::basic_ios<char,std::char_traits<char>>'):return 'state'
    return None


def parameter_kind(spelling):
    return stream_kind(spelling) if '&' in spelling and not any(t in spelling for t in ('&&','*','volatile')) else None


def candidates(index):
    old={p['declaration']['signature'] for b in index.get('stream_alias_captures',{}).get('batches',[]) for p in b['observations']}
    result={}
    records={r['qualified_name']:r for r in index['records']}
    def virtual(record,method,seen=()):
        if method.get('static'):return False
        if method.get('virtual_method') or method.get('linkage')=='virtual_dispatch':return True
        shape=lambda m:(m['name'],[p['type'] for p in m['parameters']],m.get('const',False),m.get('ref_qualifier'))
        for base in record.get('bases',[]):
            if base in seen:continue
            parent=records.get(base)
            if parent and any(shape(m)==shape(method) and virtual(parent,m,(*seen,base)) for m in parent['methods']):return True
        return False
    for record in index['records']:
        if record.get('template') or record.get('concrete_template') or record.get('persistent_template'):continue
        methods={}
        for method in record['methods']:
            directions=[parameter_kind(p['type']) for p in method['parameters']]
            if (method.get('kind')!='CXXMethodDecl' or method.get('access')!='public' or not method.get('native_symbol')
                    or any(method.get(k) for k in ('template','deleted','abstract','variadic'))
                    or method.get('linkage') not in ('visible_definition','installed_native_export','virtual_dispatch')
                    or not any(k in ('input','output') for k in directions) or method['signature'] in old
                    or virtual(record,method)):continue
            # Preserve every established string-capture form. A future explicit
            # stream overload for those members needs a separate variant rule.
            if (method['result']=='void' and sum(k is not None for k in directions)==1 and directions.count('output')==1
                    and all('const' not in p['type'] for p,k in zip(method['parameters'],directions) if k=='output')):continue
            methods[method['native_symbol']]=method
        if methods:result[record['qualified_name']]={'record':record,'methods':methods}
    return result


def node_type(node):
    t=node.get('type',{})
    return t.get('desugaredQualType',t.get('qualType',''))


STATE={'good','eof','fail','bad','rdstate','clear','exceptions','flags','setf','unsetf','width','precision','fill','operator bool','operator!'}
INPUT={'read','readsome','get','getline','peek','ignore','gcount','tellg','seekg','unget','putback','operator>>'}
OUTPUT={'write','put','flush','tellp','seekp','operator<<'}
CASTS={'ImplicitCastExpr','ParenExpr','ExprWithCleanups','CXXStaticCastExpr'}


def classify(node,record=None,context=None,known=None):
    parameters=[p for p in node.get('inner',[]) if p.get('kind')=='ParmVarDecl']
    selected={p['id']:{'index':i,'kind':parameter_kind(node_type(p))} for i,p in enumerate(parameters)
              if p.get('id') and parameter_kind(node_type(p)) in ('input','output')}
    bodies=[p for p in node.get('inner',[]) if p.get('kind')=='CompoundStmt']
    if not selected or len(bodies)!=1:raise ValueError('Memory stream mapping requires original reference parameters and body')
    by_index={p['index']:p['kind'] for p in selected.values()};cache={};operations=[];returns=[];resolved={};forwarded={}
    def unwrap(value):
        while value.get('kind') in ('ImplicitCastExpr','ParenExpr') and len(value.get('inner',[]))==1:value=value['inner'][0]
        return value
    def standard_call(value):
        children=value.get('inner',[]);kind=value.get('kind')
        if not children:return None
        if kind=='CXXMemberCallExpr':
            member=unwrap(children[0]);parts=member.get('inner',[])
            if member.get('kind')!='MemberExpr' or len(parts)!=1:return None
            receiver=parts[0];name=member.get('name');arguments=children[1:]
        elif kind=='CXXOperatorCallExpr' and len(children)>=2:
            callee=unwrap(children[0]);declaration=callee.get('referencedDecl',{})
            if declaration.get('kind')=='FunctionDecl':
                from .stream_calls import standard_nonmember
                proof=standard_nonmember(value,context)
                if not proof:return None
                resolved[proof['symbol']]=proof
            elif declaration.get('kind')!='CXXMethodDecl':return None
            receiver=children[1];name=declaration.get('name');arguments=children[2:]
        else:return None
        owners=tag(receiver)
        if not owners:return None
        static_kind=stream_kind(node_type(receiver))
        if not static_kind:
            # A verified std call may spell its injected class name without std.
            static_kind=stream_kind('std::'+bare(node_type(receiver)))
        allowed=STATE | (INPUT if static_kind=='input' else OUTPUT if static_kind=='output' else set())
        if not static_kind or name not in allowed:raise ValueError('Stream operation has no standard nonretaining contract: '+str(name))
        if any('(*' in ''.join(node_type(a).split()) or '(&' in ''.join(node_type(a).split()) for a in arguments):
            raise ValueError('Stream manipulator/callback lifetime is unqualified')
        if any(tag(a) for a in arguments):raise ValueError('A stream reference is forwarded through another stream operation')
        return owners,name,receiver
    def forward_call(value):
        if not context or not known:return None
        from .stream_calls import resolved_target
        target=resolved_target(value,context)
        proof=(known or {}).get(target.get('symbol')) if target else None
        if not proof:return None
        children=value.get('inner',[]);kind=value.get('kind')
        if kind in ('CallExpr','CXXMemberCallExpr'):arguments=children[1:];positions={i+1:i for i in range(len(arguments))}
        elif kind=='CXXOperatorCallExpr':
            skip=2 if target['kind']=='CXXMethod' else 1
            arguments=children[skip:];positions={i+skip:i for i in range(len(arguments))}
        else:return None
        mapped={p['index']:p['direction'] for p in proof['classification']['parameters']}
        owners=set();aliases=set()
        for i,argument in enumerate(arguments):
            tags=tag(argument)
            if tags:
                if i not in mapped or any(by_index[index]!=mapped[i] for index in tags):
                    raise ValueError('Forwarded stream direction or parameter index differs from qualified callee')
                owners|=tags
                if i in proof['classification']['return_alias_parameters']:aliases|=tags
        if not owners:return None
        forwarded[target['symbol']]={'native_symbol':target['symbol'],'declaration':proof['declaration'],
            'source':proof['source'],'callee_return_alias_parameters':proof['classification']['return_alias_parameters']}
        return {'positions':positions,'parameters':mapped,'aliases':aliases,'owners':owners}
    def tag(value):
        key=id(value)
        if key in cache:return cache[key]
        kind=value.get('kind');children=value.get('inner',[]);result=set()
        if kind=='DeclRefExpr' and value.get('referencedDecl',{}).get('id') in selected:
            result={selected[value['referencedDecl']['id']]['index']}
        elif kind in CASTS and len(children)==1:
            result=tag(children[0])
            if result and kind!='ParenExpr' and value.get('castKind') not in (None,'NoOp','DerivedToBase','UncheckedDerivedToBase'):
                raise ValueError('Stream reference uses an unqualified cast')
        elif kind=='UnaryOperator' and value.get('opcode') in ('&','*') and len(children)==1:result=tag(children[0])
        elif kind=='MemberExpr' and len(children)==1:result=tag(children[0])
        elif kind in ('CallExpr','CXXMemberCallExpr','CXXOperatorCallExpr'):
            forward=forward_call(value)
            call=None if forward else standard_call(value)
            returned_spelling=''.join(bare(node_type(value)).split())
            member_stream_alias=returned_spelling in ('basic_istream<char>','basic_istream<char,std::char_traits<char>>',
                'basic_ostream<char>','basic_ostream<char,std::char_traits<char>>')
            if forward:result=set(forward['aliases'])
            elif call and value.get('valueCategory')=='lvalue' and (stream_kind(node_type(value)) or member_stream_alias or '__istream_type' in node_type(value) or '__ostream_type' in node_type(value)):
                result=set(call[0])
        elif kind=='ConditionalOperator' and len(children)==3:
            left,right=tag(children[1]),tag(children[2])
            if bool(left)!=bool(right):raise ValueError('Conditional stream alias has an unqualified branch')
            result=left|right
        elif kind=='BinaryOperator' and value.get('opcode')==',' and len(children)==2:result=tag(children[1])
        cache[key]=result
        return result
    result_type=node.get('type',{}).get('qualType','').split('(',1)[0].strip()
    returned_kind=parameter_kind(result_type)
    def walk(value,parent=None,position=0,lambda_scope=False):
        kind=value.get('kind');children=value.get('inner',[])
        # Every use is checked whatever the statement order, so a direct goto hides nothing;
        # only the proof that a stream-return function cannot fall off its end depends on it.
        if not lambda_scope and kind=='GotoStmt' and returned_kind:
            raise ValueError('Unqualified nonlocal stream control flow')
        if not lambda_scope and kind in ('IndirectGotoStmt','CXXTryStmt','CoroutineBodyStmt','StmtExpr','GCCAsmStmt','MSAsmStmt','SEHTryStmt','SEHLeaveStmt'):
            raise ValueError('Unqualified nonlocal stream control flow')
        owners=tag(value)
        if owners:
            if lambda_scope or kind=='LambdaExpr':raise ValueError('Stream reference is captured by a closure')
            pk=parent.get('kind') if parent else None
            forwarded_parent=forward_call(parent) if pk in ('CallExpr','CXXMemberCallExpr','CXXOperatorCallExpr') else None
            forwarded_argument=bool(forwarded_parent and position in forwarded_parent['positions']
                and forwarded_parent['positions'][position] in forwarded_parent['parameters'])
            allowed=(pk in CASTS or pk=='UnaryOperator' and parent.get('opcode') in ('&','*')
                or pk=='MemberExpr' and position==0
                or pk=='CXXMemberCallExpr' and position==0 and standard_call(parent) is not None
                or pk=='CXXOperatorCallExpr' and position==1 and standard_call(parent) is not None
                or pk=='ConditionalOperator' and position in (1,2)
                or pk=='BinaryOperator' and parent.get('opcode') in (',','==','!=','<','<=','>','>=')
                or pk=='CompoundStmt' or pk=='ReturnStmt' or forwarded_argument)
            if not allowed:raise ValueError('Stream reference may escape through '+str(pk))
        if kind in ('CallExpr','CXXMemberCallExpr','CXXOperatorCallExpr'):
            forward=forward_call(value)
            call=None if forward else standard_call(value)
            if call:operations.append({'name':call[1],'parameter_indices':sorted(call[0])})
        if kind=='ReturnStmt' and not lambda_scope:returns.append(sorted(tag(children[0])) if len(children)==1 else [])
        for i,child in enumerate(children):walk(child,value,i,lambda_scope or kind in ('LambdaExpr','CXXRecordDecl','ClassTemplateDecl'))
    walk(bodies[0])
    if returned_kind in ('input','output'):
        if 'const' in result_type or not returns or any(not r or any(by_index[i]!=returned_kind for i in r) for r in returns):
            raise ValueError('Original stream return is not a mapped parameter alias')
        def closed(value):
            children=value.get('inner',[]);kind=value.get('kind')
            return (kind in ('ReturnStmt','CXXThrowExpr') or kind=='CompoundStmt' and any(closed(c) for c in children)
                or kind=='IfStmt' and value.get('hasElse') and len(children)>=3 and closed(children[-2]) and closed(children[-1]))
        if not closed(bodies[0]):raise ValueError('Stream-return function has an unclosed normal exit')
    elif any(returns):raise ValueError('Stream address/reference escapes through the original result')
    proof={'parameters':[{'index':i,'direction':k} for i,k in sorted(by_index.items())],
        'return_alias_parameters':sorted({i for r in returns for i in r}) if returned_kind in ('input','output') else [],
        'return_kind':returned_kind,'standard_operations':operations,
        'lifetime':'original_parameter_used_only_by_direct_standard_operations_during_call',
        'unknown_calls_storage_or_closures':'rejected','original_result':'preserved_or_checked_same_stream_share'}
    if resolved:proof['resolved_standard_functions']=[resolved[key] for key in sorted(resolved)]
    if forwarded:proof['qualified_forwarded_calls']=[forwarded[key] for key in sorted(forwarded)]
    return proof


def observation(node,reader,record,method,discovery,*,contexts=None):
    context=(contexts or {}).get(record['qualified_name'])
    if context:
        begin=reader.spelling_location(node['range']['begin'])
        context={**context,'caller_source':begin['file']} if begin else None
    return observe_original(node,reader,record,method,discovery,classifier=lambda n,r:classify(n,r,context))


def pending_observation(node,reader,record,method,discovery):
    return observe_original(node,reader,record,method,discovery,classifier=lambda n,r:{'status':'unqualified_definition_only'})


def solve(index,contexts):
    """Least fixed point: cycles with no independently qualified leaf stay out."""
    records={r['qualified_name']:r for r in index['records']};bundle=index['native_memory_streams']
    nodes={}
    for batch in bundle['batches']:
        for proof in [*batch['observations'],*batch.get('unqualified',[])]:
            symbol=proof['declaration']['native_symbol'];previous=nodes.get(symbol)
            if previous and any(previous[k]!=proof[k] for k in ('declaration','source')):
                raise ValueError('Original call-graph declaration/source contexts conflict')
            nodes[symbol]=proof
    known={};rejected={};rounds=[]
    while True:
        added={}
        for symbol,proof in sorted(nodes.items()):
            if symbol in known:continue
            context=contexts.get(proof['owner'])
            if context:context={**context,'caller_source':proof['source']['path']}
            try:classification=classify(proof['node'],records[proof['owner']],context,known)
            except ValueError as error:rejected[symbol]=str(error)
            else:added[symbol]={**proof,'classification':classification}
        if not added:break
        known.update(added);rounds.append(len(added))
    return known,rejected,rounds


def promote(index,contexts):
    known,rejected,rounds=solve(index,contexts);bundle=index['native_memory_streams']
    for batch in bundle['batches']:
        nodes=[*batch['observations'],*batch.get('unqualified',[])];batch['observations']=[];batch['unqualified']=[]
        signatures={p['declaration']['signature'] for p in nodes}
        batch['pending']=[p for p in batch['pending'] if p['signature'] not in signatures]
        unique={p['declaration']['native_symbol']:p for p in nodes}
        for symbol,proof in unique.items():
            if symbol in known:batch['observations'].append(known[symbol])
            else:
                batch['unqualified'].append(proof)
                batch['pending'].append({'signature':proof['declaration']['signature'],'reason':rejected[symbol]})
    bundle['call_graph_qualification_rounds']=rounds
    return bundle


def promote_files(index,contexts,output):
    from .model import read_json,write_json,sha256
    for name in ('observations','checks'):
        with (output/(name+'-before-call-graph.json')).open('xb') as stream:
            stream.write((output/(name+'.json')).read_bytes())
    bundle=promote(index,contexts)
    write_json(output/'observations.json',bundle)
    state=read_json(output/'checks.json')
    state.update(qualified_methods=sum(len(b['observations']) for b in bundle['batches']),
        call_graph_qualification_rounds=bundle['call_graph_qualification_rounds'],
        observations={'path':str(output/'observations.json'),'sha256':sha256(output/'observations.json')})
    write_json(output/'checks.json',state)
    return bundle


def qualify(index,discovery,config):
    if not config.get('native_memory_streams') or not candidates(index):return {}
    from .stream_calls import qualify as qualify_calls
    contexts=qualify_calls(Path(__file__).resolve().parents[2],config,index)
    known,_,rounds=solve(index,contexts)
    final={p['declaration']['native_symbol']:p for b in index['native_memory_streams']['batches'] for p in b['observations']}
    if known.keys()!=final.keys() or any(known[k]['classification']!=final[k]['classification'] for k in known):
        raise ValueError('Stream call graph differs from its least fixed-point qualification')
    def classifier(node,record):
        context=contexts.get(record['qualified_name'])
        if context:
            # All original observations bind their actual definition source.
            sources={p['source']['path'] for b in index['native_memory_streams']['batches'] for p in b['observations']
                     if p['owner']==record['qualified_name'] and p['node'].get('id')==node.get('id')}
            if len(sources)!=1:raise ValueError('Semantic call receiver lacks its actual original definition source')
            context={**context,'caller_source':next(iter(sources))}
        return classify(node,record,context,known)
    result=qualify_original(index,discovery,config,candidate_factory=candidates,classifier=classifier,
        bundle_key='native_memory_streams',require_storage=False)
    methods={m['signature']:m for r in index['records'] for m in r['methods']}
    for signature,contract in result.items():
        contract['native_stream_default_overloads_pending']=[p['index'] for p in contract['parameters']
            if methods[signature]['parameters'][p['index']].get('default') is not None]
    return result
