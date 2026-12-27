"""Measure every inherited persistent field without invoking a getter or building wrappers."""
from pathlib import Path
import argparse
import os
import sys

workspace=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(workspace/'generator'))
from occtwrap.model import read_json,write_json,sha256
from occtwrap.workspace_config import resolve_cache_root
from occtwrap.provenance import now,tool_environment
from occtwrap.persistent_templates import qualify_public_preparation
from occtwrap.persistent_owners import access_plan,source
from occtwrap.canonical_types import canonical_results
from occtwrap.header_context import prerequisites,ordered_headers
from occtwrap.policy import references

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--descriptor',type=Path,required=True)
parser.add_argument('--inputs',type=Path,required=True)
parser.add_argument('--inheritance',type=Path,required=True)
parser.add_argument('--measurement',type=Path,required=True)
parser.add_argument('--output',type=Path,required=True)
args=parser.parse_args()
allowed=resolve_cache_root(workspace)
root=args.output.resolve()
if not workspace.is_relative_to(allowed) or not root.is_relative_to(allowed) or root==allowed:
    raise ValueError('Use a fresh isolated configured cache workspace')
root.mkdir(exist_ok=False)
state={'status':'in_progress','started_at':now(),'scope':'Native read-only ownership field semantic identities only',
    'new_API_inputs':0,'SWIG':'not_run','wrapper_native_managed_runtime_GC_fault_packages':'not_run'}
write_json(root/'checks.json',state)
try:
    config,discovery,index=[read_json(args.inputs/(name+'.json')) for name in ['config','discovery','index']]
    preparation=qualify_public_preparation(args.inheritance,args.measurement,discovery)
    graph=read_json(args.inheritance)
    subjects=read_json(args.measurement/'measured-records.json')['records']
    descriptor=read_json(args.descriptor)
    lock=read_json(workspace/'versions/production/win-x64.lock.json')
    clang=descriptor['tools']['clang']['path']
    if (sha256(Path(clang))!=lock['identity']['tools']['clang']['sha256']
            or config['production_toolchain']['fingerprint']!=lock['fingerprint']):
        raise ValueError('Frozen compiler/toolchain changed')
    os.environ.update(tool_environment(descriptor))
    plan=access_plan(graph,subjects)
    write_json(root/'access-plan.json',{'fields':plan})
    headers={row['include']:row for row in discovery['headers']}
    natives={row['qualified_name']:row for row in index['records']}
    context=prerequisites(config,discovery)
    groups={}
    for row in plan:
        toolkit=headers[subjects[row['receiver']]['header']]['toolkit']
        groups.setdefault(toolkit,[]).append(row)
    measured={}
    for toolkit,batch in sorted(groups.items()):
        directory=root/toolkit
        directory.mkdir()
        includes={subjects[row['receiver']]['header'] for row in batch}
        for row in batch:
            includes.update(natives[name]['header'] for name in references(row['receiver'],set(natives)))
        for name in includes:
            if sha256(Path(headers[name]['path']))!=headers[name]['sha256']:
                raise ValueError('Owner field declaration context changed')
        unit=directory/'field-identities.cxx'
        unit.write_text(source(batch,ordered_headers(sorted(includes),context)),encoding='utf-8')
        flags=[*index['toolkit_flags'][toolkit],'-I'+str(workspace/'native/common')]
        result=canonical_results(clang,unit,flags,{str(unit.resolve()):None},[],[],directory,
            capture_aliases=[row['alias_identity'] for row in batch])
        if result['diagnostics']:raise ValueError('Owner field semantic probe produced diagnostics')
        measured.update(result['aliases'])
    if measured.keys()!={row['alias_identity'] for row in plan}:raise ValueError('Not all native storage fields were measured')
    for row in plan:row['observed']=measured[row['alias_identity']]
    write_json(root/'field-identities.json',{'status':'measured_not_owner_qualified_or_emitted','fields':plan})
    state.update(status='passed_native_readonly_owner_field_identity_observations_only',
        public_types=preparation['public_types'],receivers_with_fields=len({row['receiver'] for row in plan}),
        fields=len(plan),fields_through_private_implementation=sum(row['private_declaring_record'] for row in plan),
        semantic_batches=len(groups),native_getter_calls=0,wrapper_objects_or_binaries=0,
        field_identities={'path':str(root/'field-identities.json'),'sha256':sha256(root/'field-identities.json')},
        inheritance={'path':str(args.inheritance),'sha256':sha256(args.inheritance)})
except BaseException as error:
    state.update(status='failed',error=type(error).__name__+': '+str(error))
    raise
finally:
    state['finished_at']=now()
    write_json(root/'checks.json',state)
print({key:state.get(key) for key in ('status','public_types','receivers_with_fields','fields','fields_through_private_implementation','semantic_batches')})
