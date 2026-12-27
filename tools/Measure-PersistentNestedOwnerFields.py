"""Measure recursively stored private persistent fields using frozen ASTs and deduced native receivers."""
from pathlib import Path
import argparse
import os
import sys

workspace=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(workspace/'generator'))
from occtwrap.model import read_json,write_json,sha256
from occtwrap.workspace_config import resolve_cache_root
from occtwrap.provenance import now,tool_environment
from occtwrap.persistent_owners import nested_access_plan,nested_source
from occtwrap.canonical_types import canonical_results
from occtwrap.clang_index import canonical

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--descriptor',type=Path,required=True)
parser.add_argument('--inputs',type=Path,required=True)
parser.add_argument('--inheritance',type=Path,required=True)
parser.add_argument('--fields',type=Path,required=True)
parser.add_argument('--observations',type=Path,action='append',required=True)
parser.add_argument('--output',type=Path,required=True)
args=parser.parse_args()
allowed=resolve_cache_root(workspace)
root=args.output.resolve()
if not workspace.is_relative_to(allowed) or not root.is_relative_to(allowed) or root==allowed:
    raise ValueError('Use a new isolated configured cache workspace')
root.mkdir(exist_ok=False)
state={'status':'in_progress','started_at':now(),'new_API_inputs':0,'native_getter_calls':0,
    'SWIG':'not_run','wrapper_native_managed_runtime_GC_fault_packages':'not_run'}
write_json(root/'checks.json',state)
try:
    check=read_json(args.fields.parent/'checks.json')
    if (check.get('status')!='passed_native_readonly_owner_field_identity_observations_only'
            or check['field_identities']['sha256']!=sha256(args.fields)
            or check['inheritance']['sha256']!=sha256(args.inheritance)):
        raise ValueError('Initial real native field observations changed')
    observations=[]
    for path in args.observations:
        original=read_json(path.parent/'checks.json')
        if (original.get('status')!='passed_AST_observations_only_not_proxy_inputs'
                or original['observations']['sha256']!=sha256(path)
                or sha256(Path(original['original_AST']['path']))!=original['original_AST']['sha256']):
            raise ValueError('Original nested storage AST changed')
        rows=read_json(path)
        for row in rows['records']:
            if sha256(Path(row['source']))!=row['source_sha256']:raise ValueError('Original nested storage header changed')
        observations.append(rows)
    config,index,discovery=[read_json(args.inputs/(name+'.json')) for name in ['config','index','discovery']]
    descriptor=read_json(args.descriptor)
    lock=read_json(workspace/'versions/production/win-x64.lock.json')
    clang=descriptor['tools']['clang']['path']
    if (sha256(Path(clang))!=lock['identity']['tools']['clang']['sha256']
            or config['production_toolchain']['fingerprint']!=lock['fingerprint']):
        raise ValueError('Frozen compiler/toolchain changed')
    os.environ.update(tool_environment(descriptor))
    graph=read_json(args.inheritance)
    initial=read_json(args.fields)['fields']
    plan=nested_access_plan(initial,observations,graph)
    write_json(root/'access-plan.json',{'fields':plan})
    headers={row['include']:row for row in discovery['headers']}
    groups={}
    for row in plan:
        toolkit=headers[graph['records'][row['root_receiver']]['record']['header']]['toolkit']
        groups.setdefault(toolkit,[]).append(row)
    measured={}
    for toolkit,batch in sorted(groups.items()):
        directory=root/toolkit
        directory.mkdir()
        original_source=args.fields.parent/toolkit/'field-identities.cxx'
        if not original_source.is_file():raise ValueError('Original public receiver source is missing')
        unit=directory/'nested-field-identities.cxx'
        unit.write_text(nested_source(batch,original_source),encoding='utf-8')
        flags=[*index['toolkit_flags'][toolkit],'-I'+str(workspace/'native/common')]
        result=canonical_results(clang,unit,flags,{str(unit.resolve()):None},[],[],directory,
            capture_aliases=[row['alias_identity'] for row in batch])
        if result['diagnostics']:raise ValueError('Nested owner field probe produced diagnostics')
        measured.update(result['aliases'])
    for row in plan:
        row['observed']=measured[row['alias_identity']]
        if canonical(row['observed']['canonical_type'])!=row['source_type']:
            raise ValueError('Actual nested field type differs from original complete AST: '+row['declaring_record']+'::'+row['field'])
    write_json(root/'field-identities.json',{'status':'measured_not_owner_qualified_or_emitted','fields':plan})
    state.update(status='passed_native_readonly_nested_owner_field_identity_observations_only',
        nested_fields=len(plan),nested_storage_types=len({row['receiver_canonical_type'] for row in plan}),
        semantic_batches=len(groups),wrapper_objects_or_binaries=0,
        field_identities={'path':str(root/'field-identities.json'),'sha256':sha256(root/'field-identities.json')},
        initial_fields={'path':str(args.fields),'sha256':sha256(args.fields)})
except BaseException as error:
    state.update(status='failed',error=type(error).__name__+': '+str(error))
    raise
finally:
    state['finished_at']=now()
    write_json(root/'checks.json',state)
print({key:state.get(key) for key in ('status','nested_fields','nested_storage_types','semantic_batches','native_getter_calls')})
