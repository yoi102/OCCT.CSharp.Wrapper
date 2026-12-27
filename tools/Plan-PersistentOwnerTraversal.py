"""Join real storage identities to recursive owner operations without compiling wrappers."""
from pathlib import Path
import argparse
import sys

workspace=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(workspace/'generator'))
from occtwrap.model import read_json,write_json,sha256
from occtwrap.workspace_config import resolve_cache_root
from occtwrap.provenance import now
from occtwrap.persistent_owners import traversal_plan

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--index',type=Path,required=True)
parser.add_argument('--inheritance',type=Path,required=True)
parser.add_argument('--fields',type=Path,required=True)
parser.add_argument('--nested',type=Path,required=True)
parser.add_argument('--requalification',type=Path,required=True)
parser.add_argument('--output',type=Path,required=True)
parser.add_argument('--leaf-contracts',type=Path)
parser.add_argument('--shape-fields',type=Path)
args=parser.parse_args()
allowed=resolve_cache_root(workspace)
root=args.output.resolve()
if not workspace.is_relative_to(allowed) or not root.is_relative_to(allowed) or root==allowed:
    raise ValueError('Use a fresh isolated configured cache workspace')
root.mkdir(exist_ok=False)
state={'status':'in_progress','started_at':now(),'compiler_invocations':0,'new_API_inputs':0,
    'SWIG':'not_run','native_managed_runtime_GC_fault_packages':'not_run'}
try:
    qualification=read_json(args.requalification)
    if qualification.get('status')!='passed_readonly_field_identity_and_source_requalification_only':
        raise ValueError('Complete field requalification is required')
    for path in [args.fields,args.nested]:
        checks=read_json(path.parent/'checks.json')
        if checks['field_identities']['sha256']!=sha256(path):raise ValueError('Measured storage identities changed')
    index,graph=read_json(args.index),read_json(args.inheritance)
    origin=read_json(args.inheritance.parent/'checks.json')
    if (origin['output']['sha256']!=sha256(args.inheritance)
            or origin['original_index']['sha256']!=sha256(args.index)):
        raise ValueError('Immutable original inheritance/index changed')
    neutral,structured,targets=[],[],[]
    if bool(args.leaf_contracts)!=bool(args.shape_fields):raise ValueError('Leaf and structured shape qualification must be joined')
    if args.leaf_contracts:
        from occtwrap.owner_neutral import qualify as qualify_neutral
        leaf_check=read_json(args.leaf_contracts.parent/'checks.json')
        if leaf_check['contracts']['sha256']!=sha256(args.leaf_contracts):raise ValueError('Leaf contract receipt changed')
        leaf=read_json(args.leaf_contracts)
        requests=[{'type':row['type'],'through_handle':row['through_handle']} for row in leaf['qualified']]
        requests += [{'type':row['type'],'through_handle':False} for row in leaf['recursive_required']]
        discovery=read_json(args.index.parent/'discovery.json')
        config=read_json(args.index.parent/'config.json')
        if qualify_neutral(index,discovery,config,requests)!=leaf:raise ValueError('Owner-neutral source storage changed')
        shape_check=read_json(args.shape_fields.parent/'checks.json')
        if (shape_check.get('status')!='passed_structured_shape_field_and_inheritance_observations_only'
                or shape_check['field_identities']['sha256']!=sha256(args.shape_fields)):
            raise ValueError('Structured shape field measurements changed')
        shape=read_json(args.shape_fields)
        semantic=read_json(args.shape_fields.parent/'canonical-results.json')
        if sha256(args.shape_fields.parent/'canonical-results.json')!=shape_check['canonical_results']['sha256']:
            raise ValueError('Actual structured type/base observations changed')
        if semantic.get('parse_error_code')!=0 or semantic.get('diagnostics'):raise ValueError('Structured type parse is not successful')
        for row in shape['fields']:
            if row['observed']!=semantic['aliases'][row['alias_identity']]:raise ValueError('Structured field semantic identity changed')
        for row in shape['persistent_handle_targets']:
            if row['value']!=1 or semantic['constants'][row['actual_compiler_constant']]!=1:
                raise ValueError('Actual persistent subtype was not proven')
        neutral,structured,targets=leaf['qualified'],shape['fields'],shape['persistent_handle_targets']
    result=traversal_plan(read_json(args.fields)['fields'],read_json(args.nested)['fields'],index,graph,
        neutral_contracts=neutral,structured_fields=structured,persistent_targets=targets)
    if result['summary']['measured_fields']!=qualification['total_measured_field_accesses']+len(structured):
        raise ValueError('Owner traversal dropped a measured native field')
    write_json(root/'traversal-plan.json',result)
    state.update(status='passed_traversal_operation_classification_only',summary=result['summary'],
        unmapped_leaf_types=result['unmapped_leaf_types'],dynamic_dispatch='not_implemented',owner_qualification='not_completed',
        plan={'path':str(root/'traversal-plan.json'),'sha256':sha256(root/'traversal-plan.json')})
except BaseException as error:
    state.update(status='failed',error=type(error).__name__+': '+str(error))
    raise
finally:
    state['finished_at']=now()
    write_json(root/'checks.json',state)
print({key:state.get(key) for key in ('status','summary','unmapped_leaf_types','new_API_inputs')})
