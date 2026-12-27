"""Expand structured persistent Shape storage and measure actual Handle inheritance."""
from pathlib import Path
from copy import deepcopy
import argparse
import os
import sys

workspace=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(workspace/'generator'))
from occtwrap.model import read_json,write_json,sha256
from occtwrap.workspace_config import resolve_cache_root
from occtwrap.provenance import now,tool_environment
from occtwrap.persistent_owners import access_plan,source
from occtwrap.policy import PRIMITIVES,bare,handle_target,references
from occtwrap.header_context import prerequisites,ordered_headers
from occtwrap.canonical_types import canonical_results
from occtwrap.clang_index import canonical

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--descriptor',type=Path,required=True)
parser.add_argument('--inputs',type=Path,required=True)
parser.add_argument('--leaf-contracts',type=Path,required=True)
parser.add_argument('--inheritance',type=Path,required=True)
parser.add_argument('--output',type=Path,required=True)
args=parser.parse_args()
allowed=resolve_cache_root(workspace)
root=args.output.resolve()
if not workspace.is_relative_to(allowed) or not root.is_relative_to(allowed) or root==allowed:
    raise ValueError('Use a fresh isolated configured cache workspace')
root.mkdir(exist_ok=False)
state={'status':'in_progress','started_at':now(),'new_API_inputs':0,'SWIG':'not_run',
    'wrapper_native_managed_runtime_GC_fault_packages':'not_run'}
write_json(root/'checks.json',state)
try:
    contracts=read_json(args.leaf_contracts)
    check=read_json(args.leaf_contracts.parent/'checks.json')
    if check['contracts']['sha256']!=sha256(args.leaf_contracts):raise ValueError('Leaf classification changed')
    index,discovery,config=[read_json(args.inputs/(name+'.json')) for name in ['index','discovery','config']]
    neutral={row['type'] for row in contracts['qualified']}
    records={row['qualified_name']:row for row in index['records']}
    headers={row['include']:row for row in discovery['headers']}
    selected={}
    def add(name):
        if name in selected or name in neutral or name in PRIMITIVES:return
        record=records.get(name)
        if not record or record.get('template') or not record.get('storage_complete'):
            raise ValueError('Structured storage declaration is incomplete: '+name)
        selected[name]={'record':deepcopy(record),'name_accessible':not record['nested'] or record['nested_public'],
            'resolved_storage_bases':record.get('storage_bases',[])}
        for base in record.get('storage_bases',[]):add(base)
        for field in record['storage_fields']:
            spelling=field.get('canonical_type')
            if not spelling:raise ValueError('Structured storage field lacks a semantic type')
            if not handle_target(spelling):add(bare(spelling))
    for pending in contracts['recursive_required']:add(pending['type'])
    graph={'records':selected}
    plan=access_plan(graph,{name:{} for name in selected})
    known_family=set(read_json(args.inheritance)['records'])
    unknown=[row for row in plan if (target:=handle_target(row['source_canonical_type'])) and target not in known_family and target not in neutral]
    descriptor=read_json(args.descriptor)
    lock=read_json(workspace/'versions/production/win-x64.lock.json')
    clang=descriptor['tools']['clang']['path']
    if (sha256(Path(clang))!=lock['identity']['tools']['clang']['sha256'] or config['production_toolchain']['fingerprint']!=lock['fingerprint']):
        raise ValueError('Frozen compiler/toolchain changed')
    os.environ.update(tool_environment(descriptor))
    includes={row['record']['header'] for row in selected.values()}
    for row in plan:includes.update(records[name]['header'] for name in references(row['receiver'],set(records)))
    for include in includes:
        if sha256(Path(headers[include]['path']))!=headers[include]['sha256']:raise ValueError('Structured source header changed')
    context=prerequisites(config,discovery)
    constants={}
    declarations=['namespace OCCTBinding::OwnerStorage { enum ShapeInheritance {']
    for position,row in enumerate(unknown):
        name='IsPersistent_'+str(position)
        identity='OCCTBinding::OwnerStorage::ShapeInheritance::'+name
        constants[identity]=row['alias_identity']
        declarations.append(f'{name}=std::is_base_of_v<::StdObjMgt_Persistent,typename {row["type_alias"]}::element_type>,')
    declarations.append('}; }')
    unit=root/'shape-field-identities.cxx'
    unit.write_text(source(plan,ordered_headers(sorted(includes),context))+'\n'.join(declarations)+'\n',encoding='utf-8')
    toolkits={headers[row['record']['header']]['toolkit'] for row in selected.values()}
    if len(toolkits)!=1:raise ValueError('Structured field types require one actual compiler context per toolkit')
    toolkit=next(iter(toolkits))
    flags=[*index['toolkit_flags'][toolkit],'-I'+str(workspace/'native/common')]
    result=canonical_results(clang,unit,flags,{str(unit.resolve()):None},[],[],root,
        capture_aliases=[row['alias_identity'] for row in plan],capture_constants=list(constants))
    if result['diagnostics']:raise ValueError('Structured field observation produced diagnostics')
    for row in plan:
        row['observed']=result['aliases'][row['alias_identity']]
        if canonical(row['observed']['canonical_type'])!=canonical(row['source_canonical_type']):
            raise ValueError('Actual structured field differs from original compiler field identity')
    targets=[]
    for constant,alias in constants.items():
        if result['constants'][constant]!=1:raise ValueError('Nested persistent Handle is not actually a persistent subtype')
        info=result['aliases'][alias]['template_arguments'][0]
        targets.append({'type':info['canonical_type'],'declaration_usr':info['declaration_usr'],
            'base':'StdObjMgt_Persistent','actual_compiler_constant':constant,'value':1})
    write_json(root/'field-identities.json',{'status':'structured_storage_measured_not_owner_qualified_or_emitted',
        'records':selected,'fields':plan,'persistent_handle_targets':targets})
    state.update(status='passed_structured_shape_field_and_inheritance_observations_only',
        structured_types=len(selected),fields=len(plan),persistent_targets=len(targets),semantic_batches=1,
        native_getter_calls=0,wrapper_objects_or_binaries=0,
        field_identities={'path':str(root/'field-identities.json'),'sha256':sha256(root/'field-identities.json')},
        canonical_results={'path':str(root/'canonical-results.json'),'sha256':sha256(root/'canonical-results.json')})
except BaseException as error:
    state.update(status='failed',error=type(error).__name__+': '+str(error))
    raise
finally:
    state['finished_at']=now()
    write_json(root/'checks.json',state)
print({key:state.get(key) for key in ('status','structured_types','fields','persistent_targets','semantic_batches')})
