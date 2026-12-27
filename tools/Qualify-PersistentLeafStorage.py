"""Qualify all pending owner-neutral leaves; preserve structured storage as recursion work."""
from pathlib import Path
import argparse
import sys

workspace=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(workspace/'generator'))
from occtwrap.model import read_json,write_json,sha256
from occtwrap.workspace_config import resolve_cache_root
from occtwrap.provenance import now
from occtwrap.owner_neutral import qualify

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--inputs',type=Path,required=True)
parser.add_argument('--traversal',type=Path,required=True)
parser.add_argument('--output',type=Path,required=True)
args=parser.parse_args()
allowed=resolve_cache_root(workspace)
root=args.output.resolve()
if not workspace.is_relative_to(allowed) or not root.is_relative_to(allowed) or root==allowed:
    raise ValueError('Use a fresh isolated configured cache workspace')
root.mkdir(exist_ok=False)
state={'status':'in_progress','started_at':now(),'compiler_invocations':0,'new_API_inputs':0,
    'SWIG':'not_run','native_managed_runtime_GC_fault_packages':'not_run'}
try:
    check=read_json(args.traversal.parent/'checks.json')
    if (check.get('status')!='passed_traversal_operation_classification_only'
            or check['plan']['sha256']!=sha256(args.traversal)):
        raise ValueError('Qualified traversal input classification changed')
    plan=read_json(args.traversal)
    requests={}
    def collect(operation):
        if operation['role']=='unmapped_storage_leaf':
            name=operation['type']
            requests[name]={'type':name,'through_handle':requests.get(name,{}).get('through_handle',False) or operation['through_handle']}
        if operation.get('element'):collect(operation['element'])
    for field in plan['fields']:collect(field['operation'])
    if requests.keys()!=set(plan['unmapped_leaf_types']):raise ValueError('Pending leaves were narrowed')
    index,discovery,config=[read_json(args.inputs/(name+'.json')) for name in ['index','discovery','config']]
    result=qualify(index,discovery,config,[requests[name] for name in sorted(requests)])
    write_json(root/'contracts.json',result)
    state.update(status='passed_source_leaf_classification_only',qualified_leaves=len(result['qualified']),
        qualified_types=[row['type'] for row in result['qualified']],recursive_required=result['recursive_required'],
        contracts={'path':str(root/'contracts.json'),'sha256':sha256(root/'contracts.json')},
        original_index={'path':str(args.inputs/'index.json'),'sha256':sha256(args.inputs/'index.json')})
except BaseException as error:
    state.update(status='failed',error=type(error).__name__+': '+str(error))
    raise
finally:
    state['finished_at']=now()
    write_json(root/'checks.json',state)
print({key:state.get(key) for key in ('status','qualified_leaves','qualified_types','recursive_required','compiler_invocations')})
