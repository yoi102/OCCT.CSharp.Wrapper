"""Requalify prepared persistent traits/projections without rerunning the compiler."""
from pathlib import Path
import argparse
import sys

workspace=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(workspace/'generator'))
from occtwrap.model import read_json,write_json
from occtwrap.workspace_config import resolve_cache_root
from occtwrap.persistent_templates import qualify_public_preparation
from occtwrap.provenance import now

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--inheritance',type=Path,required=True)
parser.add_argument('--measurement',type=Path,required=True)
parser.add_argument('--discovery',type=Path,required=True)
parser.add_argument('--output',type=Path,required=True)
args=parser.parse_args()
allowed=resolve_cache_root(workspace)
root=args.output.resolve()
if not workspace.is_relative_to(allowed) or not root.is_relative_to(allowed) or root==allowed:
    raise ValueError('Use a fresh isolated configured cache workspace')
root.mkdir(exist_ok=False)
checks={'status':'in_progress','started_at':now(),'compiler_invocations':0,'new_API_inputs':0}
try:
    result=qualify_public_preparation(args.inheritance,args.measurement,read_json(args.discovery))
    write_json(root/'preparation.json',result)
    checks.update(result)
except BaseException as error:
    checks.update(status='failed',error=type(error).__name__+': '+str(error))
    raise
finally:
    checks['finished_at']=now()
    write_json(root/'checks.json',checks)
print({key:checks.get(key) for key in ('status','public_types','concrete_public_types','private_inherited_methods','new_API_inputs')})
