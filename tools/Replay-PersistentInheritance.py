"""Close the persistent family using original JSON, not CIndex's missing children."""
from pathlib import Path
import argparse
import sys

workspace=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(workspace/'generator'))
from occtwrap.model import read_json,write_json,sha256
from occtwrap.workspace_config import resolve_cache_root
from occtwrap.provenance import now
from occtwrap.persistent_templates import assemble

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--inputs',type=Path,required=True)
parser.add_argument('--observations',type=Path,action='append',required=True)
parser.add_argument('--semantic',type=Path,action='append',required=True)
parser.add_argument('--owners',type=Path,required=True)
parser.add_argument('--output',type=Path,required=True)
args=parser.parse_args()
allowed=resolve_cache_root(workspace)
root=args.output.resolve()
if not workspace.is_relative_to(allowed) or not root.is_relative_to(allowed) or root==allowed:
    raise ValueError('Use a new isolated configured cache source/output workspace')
root.mkdir(exist_ok=False)
state={'status':'in_progress','started_at':now(),'compiler_invocations':0,'new_proxy_inputs':0,
    'SWIG':'not_run','native_managed_runtime_packages':'not_run'}
write_json(root/'checks.json',state)
try:
    request=read_json(args.owners)
    receipts={row['receipt']['sha256'] for row in request['selected_original_receipts']}
    observations=[]
    evidence=[]
    for path in args.observations:
        checks=read_json(path.parent/'checks.json')
        if (checks.get('status')!='passed_AST_observations_only_not_proxy_inputs'
                or checks['original_command']['sha256'] not in receipts
                or checks['observations']['sha256']!=sha256(path)
                or sha256(Path(checks['original_command']['path']))!=checks['original_command']['sha256']
                or sha256(Path(checks['original_AST']['path']))!=checks['original_AST']['sha256']):
            raise ValueError('Original complete JSON observation provenance changed')
        data=read_json(path)
        for row in data['records']:
            if sha256(Path(row['source']))!=row['source_sha256']:raise ValueError('Original template header changed')
        observations.append(data)
        evidence.append({'path':str(path),'sha256':sha256(path)})
    semantics=[]
    for path in args.semantic:
        checks=read_json(path.parent/'checks.json')
        if (checks.get('status')!='passed_canonical_base_observations_only_not_proxy_inputs'
                or checks['original_receipt']['sha256'] not in receipts
                or checks['record_graph']['sha256']!=sha256(path)
                or sha256(Path(checks['canonical_results']['path']))!=checks['canonical_results']['sha256']):
            raise ValueError('Actual canonical graph provenance changed')
        data=read_json(path)
        if data.get('algorithm')!='libclang_USR_base_closure_with_semantic_type_arguments_v1':
            raise ValueError('Unexpected semantic graph algorithm')
        for row in data['records'].values():
            if sha256(Path(row['source']['path']))!=row['source']['sha256']:raise ValueError('Semantic header changed')
        semantics.append(data)
        evidence.append({'path':str(path),'sha256':sha256(path)})
    result=assemble(observations,semantics,read_json(args.inputs/'index.json'),
        read_json(args.inputs/'discovery.json'),{row['type'] for row in request['owners']})
    write_json(root/'inheritance.json',result)
    state.update(status='passed_original_AST_inheritance_replay_only',summary=result['summary'],evidence=evidence,
        output={'path':str(root/'inheritance.json'),'sha256':sha256(root/'inheritance.json')},
        original_index={'path':str(args.inputs/'index.json'),'sha256':sha256(args.inputs/'index.json')})
except BaseException as error:
    state.update(status='failed',error=type(error).__name__+': '+str(error))
    raise
finally:
    state['finished_at']=now()
    write_json(root/'checks.json',state)
print({key:state.get(key) for key in ('status','summary','compiler_invocations','new_proxy_inputs')})
