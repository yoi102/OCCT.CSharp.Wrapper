"""Measure the whole public persistent inheritance family once; no wrapper build."""
from pathlib import Path
import argparse
import os
import sys

workspace=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(workspace/'generator'))
from occtwrap.model import read_json,write_json,sha256
from occtwrap.workspace_config import resolve_cache_root
from occtwrap.provenance import now,tool_environment
from occtwrap.clang_index import probe_traits
from occtwrap.header_context import prerequisites
from occtwrap.persistent_templates import public_subjects,validate_public_subject,project_public_inheritance
from occtwrap.policy import references

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--descriptor',type=Path,required=True)
parser.add_argument('--inputs',type=Path,required=True)
parser.add_argument('--inheritance',type=Path,required=True)
parser.add_argument('--output',type=Path,required=True)
args=parser.parse_args()
allowed=resolve_cache_root(workspace)
root=args.output.resolve()
if not workspace.is_relative_to(allowed) or not root.is_relative_to(allowed) or root==allowed:
    raise ValueError('Use a fresh isolated configured cache workspace')
root.mkdir(exist_ok=False)
state={'status':'in_progress','started_at':now(),'scope':'Public native traits and inheritance proxy-view preparation only',
    'SWIG':'not_run','native_compile':'not_run','managed_compile':'not_run','runtime':'not_run','packages':'not_run','new_proxy_inputs':0}
write_json(root/'checks.json',state)
try:
    graph=read_json(args.inheritance)
    receipt=read_json(args.inheritance.parent/'checks.json')
    if receipt.get('status')!='passed_original_AST_inheritance_replay_only' or receipt['output']['sha256']!=sha256(args.inheritance):
        raise ValueError('Complete original inheritance replay changed')
    index=read_json(args.inputs/'index.json')
    if receipt['original_index']['sha256']!=sha256(args.inputs/'index.json'):
        raise ValueError('Original declaration index changed')
    config,discovery=read_json(args.inputs/'config.json'),read_json(args.inputs/'discovery.json')
    headers={row['include']:row for row in discovery['headers']}
    for node in graph['records'].values():
        header=headers[node['record']['header']]
        if sha256(Path(header['path']))!=header['sha256']:raise ValueError('Original inheritance header changed')
    descriptor=read_json(args.descriptor)
    lock=read_json(workspace/'versions/production/win-x64.lock.json')
    clang=descriptor['tools']['clang']['path']
    if (sha256(Path(clang))!=lock['identity']['tools']['clang']['sha256']
            or config['production_toolchain']['fingerprint']!=lock['fingerprint']):
        raise ValueError('Frozen compiler/toolchain changed')
    os.environ.update(tool_environment(descriptor))
    subjects=public_subjects(graph)
    flags={name:index['toolkit_flags'][headers[name]['toolkit']] for name in {row['header'] for row in subjects.values()}}
    context=prerequisites(config,discovery)
    native_records={row['qualified_name']:row for row in index['records']}
    for row in subjects.values():
        dependencies={native_records[name]['header'] for name in references(row['qualified_name'],set(native_records))}
        for name in dependencies:
            if sha256(Path(headers[name]['path']))!=headers[name]['sha256']:
                raise ValueError('Actual template argument declaration header changed')
        context[row['header']]=sorted(set(context.get(row['header'],[]))| (dependencies-{row['header']}))
    traits=probe_traits(subjects,clang,index['flags'],root,context,flags,
        subject_validator=lambda row:validate_public_subject(row,graph))
    projection=project_public_inheritance(graph,subjects)
    write_json(root/'measured-records.json',{'records':subjects})
    write_json(root/'projected-records.json',{'status':'prepared_not_owner_qualified_or_emitted','records':projection})
    state.update(status='passed_public_traits_and_proxy_view_preparation_only',public_types=len(subjects),
        concrete_public_types=sum(graph['records'][name]['source_kind']=='original_concrete_AST' for name in subjects),
        private_implementation_proxies=0,traits_status=traits['status'],
        inheritance={'path':str(args.inheritance),'sha256':sha256(args.inheritance)},
        public_traits={'path':str(root/'type-traits.json'),'sha256':sha256(root/'type-traits.json')},
        measured_records={'path':str(root/'measured-records.json'),'sha256':sha256(root/'measured-records.json')},
        projected_records={'path':str(root/'projected-records.json'),'sha256':sha256(root/'projected-records.json')},
        wrapper_objects_or_binaries_produced=0)
except BaseException as error:
    state.update(status='failed',error=type(error).__name__+': '+str(error))
    raise
finally:
    state['finished_at']=now()
    write_json(root/'checks.json',state)
print({key:state.get(key) for key in ('status','public_types','concrete_public_types','private_implementation_proxies','new_proxy_inputs')})
