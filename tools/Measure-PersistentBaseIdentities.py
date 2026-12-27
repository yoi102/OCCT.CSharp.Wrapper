"""Measure actual canonical base/alias declarations; never admit proxy inputs."""
from pathlib import Path
import argparse
import os
import re
import sys

workspace=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(workspace/'generator'))
from occtwrap.model import read_json,write_json,sha256
from occtwrap.workspace_config import resolve_cache_root
from occtwrap.provenance import now,tool_environment
from occtwrap.canonical_types import canonical_results

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--descriptor',type=Path,required=True)
parser.add_argument('--index',type=Path,required=True)
parser.add_argument('--owners',type=Path,required=True)
parser.add_argument('--receipt',type=Path,required=True)
parser.add_argument('--output',type=Path,required=True)
parser.add_argument('--closure',action='store_true',help='Capture transitive concrete base definitions, fields, methods and semantic template arguments')
parser.add_argument('--explicit-observations',type=Path,help='Diagnose CIndex implicit-child omissions using extern declarations of exact original AST specializations')
args=parser.parse_args()
allowed=resolve_cache_root(workspace)
root=args.output.resolve()
if not workspace.is_relative_to(allowed) or not root.is_relative_to(allowed) or root==allowed:
    raise ValueError('Use an isolated configured cache source/output workspace')
root.mkdir(exist_ok=False)
state={'status':'in_progress','started_at':now(),'scope':'Canonical base/alias declaration and access observations only',
    'proxy_inputs':'not_run','SWIG':'not_run','native_compile':'not_run','managed_compile':'not_run','runtime':'not_run','packages':'not_run'}
write_json(root/'checks.json',state)
try:
    descriptor=read_json(args.descriptor)
    lock=read_json(workspace/'versions/production/win-x64.lock.json')
    clang=descriptor['tools']['clang']['path']
    if sha256(Path(clang))!=lock['identity']['tools']['clang']['sha256']:raise ValueError('Frozen compiler changed')
    os.environ.update(tool_environment(descriptor))
    request=read_json(args.owners)
    receipt=read_json(args.receipt)
    if receipt.get('exit_code')!=0 or sha256(args.receipt) not in {r['receipt']['sha256'] for r in request['selected_original_receipts']}:
        raise ValueError('Original successful selected TU is not frozen')
    command=receipt['command']
    if Path(command[0]).resolve()!=Path(clang).resolve():raise ValueError('Original compiler identity changed')
    flags=[]
    for argument in command[1:-1]:
        if argument not in ('-fsyntax-only','-fno-color-diagnostics','-Xclang','-ast-dump=json'):flags.append(argument)
    source=Path(command[-1])
    # Reuse the original complete TU context; no simplified header approximation
    # or private class spelling is introduced into a new C++ source file.
    known={}
    headers={}
    installed=[Path(arg[2:]) for arg in flags if arg.startswith('-I') and 'occt-install' in arg]
    if len(installed)!=1:raise ValueError('Original installed-header context is ambiguous')
    for h in receipt['headers']:
        for p in (Path(h['path']),installed[0]/h['include']):
            if sha256(p)!=h['sha256']:raise ValueError('Original base observation header changed: '+h['include'])
            known[str(p.resolve())]=None
        headers[h['include']]=h
    # Owner headers and names come from the original canonical index, not a
    # textual derivation from class names. The request records the exact set.
    names={r['type'] for r in request['owners']}
    index_path=args.index.resolve(strict=True)
    index=read_json(index_path)
    records=[{'qualified_name':r['qualified_name'],'methods':[],'field_declarations':[],'storage_fields':[]}
        for r in index['records'] if r['qualified_name'] in names and r['header'] in headers]
    if not records:raise ValueError('No requested owners in this original TU')
    if args.explicit_observations:
        if not args.closure:raise ValueError('Explicit diagnostic requires closure observations')
        observation_checks=read_json(args.explicit_observations.parent/'checks.json')
        if (observation_checks.get('status')!='passed_AST_observations_only_not_proxy_inputs'
                or observation_checks['original_command']['sha256']!=sha256(args.receipt)
                or observation_checks['observations']['sha256']!=sha256(args.explicit_observations)):
            raise ValueError('Explicit diagnostic needs the same successful original AST observations')
        observed=read_json(args.explicit_observations)['records']
        names=sorted({row['identity'] for row in observed if row['kind']=='ClassTemplateSpecializationDecl'})
        for name in names:
            if not re.fullmatch(r'[A-Za-z_][A-Za-z_0-9:<> ,]*',name):
                raise ValueError('Non-type template spelling requires a separate measurement')
        original_source=source
        source=root/'index-with-explicit-instances.cxx'
        source.write_text(original_source.read_text(encoding='utf-8')+'\n'+
            '\n'.join('extern template class '+name+';' for name in names)+'\n',encoding='utf-8')
        state['explicit_diagnostic']={'original_source':str(original_source),'original_sha256':sha256(original_source),
            'observations':str(args.explicit_observations),'observations_sha256':sha256(args.explicit_observations),
            'specializations':len(names),'objects_or_binaries':0}
    result=canonical_results(clang,source,flags,known,records,[],root,capture_bases=True,capture_base_closure=args.closure)
    if any(not result['bases'][r['qualified_name']] for r in records):raise ValueError('A requested persistent owner has no actual base')
    state.update(status='passed_canonical_base_observations_only_not_proxy_inputs',owners=len(records),
        base_edges=sum(len(v) for v in result['bases'].values()),base_owners=sorted(result['bases']),
        original_receipt={'path':str(args.receipt),'sha256':sha256(args.receipt)},
        original_index={'path':str(index_path),'sha256':sha256(index_path)},
        source={'path':str(source),'sha256':sha256(source)},
        canonical_results={'path':str(root/'canonical-results.json'),'sha256':sha256(root/'canonical-results.json')})
    if args.closure:
        write_json(root/'record-graph.json',result['base_closure'])
        state.update(record_graph={'path':str(root/'record-graph.json'),'sha256':sha256(root/'record-graph.json')},
                     record_graph_summary=result['base_closure']['summary'],
                     incomplete_specialization_definitions=len(result['base_closure']['unmeasured_definition_children']))
except BaseException as error:
    state.update(status='failed',error=type(error).__name__+': '+str(error))
    raise
finally:
    state['finished_at']=now()
    write_json(root/'checks.json',state)
print({k:state.get(k) for k in ('status','owners','base_edges')})
