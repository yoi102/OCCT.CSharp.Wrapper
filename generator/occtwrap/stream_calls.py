"""Freeze and verify actual std stream call targets from original source parses."""
from pathlib import Path
from .model import read_json,write_json,sha256
from .provenance import now
from .canonical_types import sdk_library


def standard_include(config):
    # win-x64 keeps its original key; other RIDs name the standard library root generically.
    # Report rows keep the historical 'msvc_include' field name for that root on every RID.
    return config['stream_standard_include'] if 'stream_standard_include' in config else config['stream_msvc_include']


def identity(workspace,config,index):
    lockpath=workspace/config['stream_callee_library'];lock=read_json(lockpath)
    clang=Path(index['clang']);library=sdk_library(str(clang))
    if (lock['production_toolchain_fingerprint']!=config['production_toolchain']['fingerprint']
            or lock['primary_clang_sha256']!=sha256(clang) or lock['sha256']!=sha256(library)
            or Path(lock['standard_library_include']).resolve()!=Path(standard_include(config)).resolve()):
        raise ValueError('Supplemental Clang semantic library identity changed')
    return library,lock


def probe(workspace,config,index,discovery,output):
    from .clang_calls import Reader
    output.mkdir(parents=True,exist_ok=False)
    library,lock=identity(workspace,config,index);reader=Reader(library)
    if reader.version()!=lock['version']:raise ValueError('Supplemental Clang semantic version changed')
    original=index['native_memory_streams'];headers={h['include']:h for h in discovery['headers']}
    records={r['qualified_name']:r for r in index['records']}
    state={'status':'in_progress','started_at':now(),'scope':'libclang semantic call targets only, no binary compilation',
        'new_semantic_parses':0,'batches':[],'failures':[],'library_identity':lock}
    write_json(output/'checks.json',state)
    for number,batch in enumerate(original['batches']):
        if not batch['pending']:continue
        names=[batch['subject']] if batch.get('subject') else batch['subjects']
        receipt=read_json(Path(batch['command']['path']));command=receipt['command']
        flags=command[1:command.index('-fsyntax-only')];source=Path(command[-1]).resolve()
        targets={source}
        for name in names:
            header=headers[records[name]['header']]
            targets.add(Path(header['path']).resolve())
            # Header bodies may be spelled at the installed include path.
            for flag in flags:
                if flag.startswith('-I'):
                    installed=Path(flag[2:])/header['include']
                    if installed.is_file() and sha256(installed)==header['sha256']:targets.add(installed.resolve())
        print('semantic-stream-callees '+','.join(names),flush=True)
        parsed=reader.parse(source,flags,targets);state['new_semantic_parses']+=1
        parsed['msvc_include']=standard_include(config)
        parsed.update(subjects=names,original_AST_command=batch['command'],library_identity=lock)
        resultpath=output/('calls-'+str(number)+'.json');write_json(resultpath,parsed)
        row={'subjects':names,'context':{'path':str(resultpath),'sha256':sha256(resultpath)}}
        if parsed['diagnostics']:
            row['diagnostics']=parsed['diagnostics'];state['failures'].append(row)
        else:state['batches'].append(row)
        write_json(output/'checks.json',state)
    state.update(status='failed_semantic_diagnostics' if state['failures'] else 'passed_semantic_call_targets_only',finished_at=now())
    write_json(output/'checks.json',state)
    if state['failures']:raise ValueError('New semantic parse diagnostics retained; no stream contexts admitted')
    return {'status':'source_semantic_call_contexts_not_compiled','library_identity':lock,'batches':state['batches'],
        'candidate_declarations':original['candidate_declarations'],
        'original_batches':[{k:b[k] for k in ('subject','subjects','command','ast','diagnostics','pending') if k in b}
                            for b in original['batches'] if b['pending']],
        'receipt':{'path':str(output/'checks.json'),'sha256':sha256(output/'checks.json')}}


def qualify(workspace,config,index):
    if not config.get('stream_standard_calls'):return {}
    library,lock=identity(workspace,config,index)
    bundle=index.get('stream_call_contexts')
    if not bundle or bundle.get('status')!='source_semantic_call_contexts_not_compiled' or bundle['library_identity']!=lock:
        raise ValueError('Stream call targets require the complete frozen semantic context bundle')
    receipt=bundle['receipt'];receiptpath=Path(receipt['path'])
    if sha256(receiptpath)!=receipt['sha256'] or read_json(receiptpath)['status']!='passed_semantic_call_targets_only':
        raise ValueError('Original complete semantic call-target receipt changed or failed')
    result={};verified=set();records={r['qualified_name']:r for r in index['records']}
    expected=bundle['original_batches']
    if (bundle['candidate_declarations']!=index['native_memory_streams']['candidate_declarations']
            or [[b['subject']] if b.get('subject') else b['subjects'] for b in expected]!=[b['subjects'] for b in bundle['batches']]):
        raise ValueError('Original semantic call candidate batch inventory changed')
    for original,batch in zip(expected,bundle['batches']):
        proof=batch['context'];path=Path(proof['path'])
        if sha256(path)!=proof['sha256']:raise ValueError('Semantic call context bytes changed')
        context=read_json(path);receipt=read_json(Path(original['command']['path']));command=receipt['command']
        for key in ('command','ast','diagnostics'):
            entry=original[key]
            if sha256(Path(entry['path']))!=entry['sha256']:raise ValueError('Original semantic context AST receipt changed')
        if (context['original_AST_command']!=original['command'] or context['flags']!=command[1:command.index('-fsyntax-only')]
                or Path(context['source']['path'])!=Path(command[-1]).resolve() or context['library_identity']!=lock
                or context['version']!=lock['version'] or context['exit_code'] or context['diagnostics']
                or context['msvc_include']!=standard_include(config)):
            raise ValueError('Semantic call context command/compiler/source or diagnostics changed')
        for file in [context['source'],*context['included_files']]:
            key=(file['path'],file['sha256'])
            if key not in verified:
                if sha256(Path(file['path']))!=file['sha256']:raise ValueError('Semantic parse input file changed: '+file['path'])
                verified.add(key)
        for name in batch['subjects']:
            if name in result:raise ValueError('Duplicate semantic call context for original receiver')
            result[name]=context
    return result


def resolved_target(node,context):
    if not context:return None
    point=node.get('range',{});begin=point.get('begin',{});end=point.get('end',{})
    if 'offset' not in begin or 'offset' not in end:return None
    stop=end['offset']+end.get('tokLen',0)
    matches=[c for c in context['calls'] if c['begin']==begin['offset'] and c['end']==stop
             and (not context.get('caller_source') or c['path']==context['caller_source'])]
    if len(matches)!=1:return None
    return matches[0]['callee']


def standard_nonmember(node,context):
    """Only actual namespace-std char insertions/extractions, with SDK origin."""
    target=resolved_target(node,context)
    if not target:return None
    if target['kind']!='FunctionDecl' or target['name'] not in ('operator<<','operator>>'):return None
    parents=[p for p in target['parents'] if p['kind'] not in ('LinkageSpec','UnexposedDecl')]
    if parents!=[{'kind':'Namespace','name':'std'}]:return None
    if not target['symbol'] or not target['source']:return None
    source=target['source']
    inputs={p['path']:p['sha256'] for p in context['included_files']}
    if inputs.get(source['path'])!=source['sha256']:return None
    library_headers=Path(context['msvc_include']).resolve()
    if not Path(source['path']).resolve().is_relative_to(library_headers):return None
    from .stream_arguments import stream_kind
    parameters=target['parameters']
    if len(parameters)!=2 or stream_kind(parameters[0]) not in ('input','output') or stream_kind(target['result'])!=stream_kind(parameters[0]):return None
    direction=stream_kind(parameters[0]);other=''.join(parameters[1].split())
    permitted={'char','signedchar','unsignedchar','constchar*','constsignedchar*','constunsignedchar*'} if direction=='output' else {'char&','signedchar&','unsignedchar&','char*','signedchar*','unsignedchar*'}
    if target['name']!=('operator<<' if direction=='output' else 'operator>>') or other not in permitted:return None
    return {'name':target['name'],'direction':direction,'symbol':target['symbol'],'declaration':target,
        'contract':'standard_char_insertion_or_extraction_call_scoped_same_stream_reference'}
