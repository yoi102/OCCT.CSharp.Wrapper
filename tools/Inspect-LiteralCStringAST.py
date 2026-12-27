"""Batch literal/null return paths from original class/member source ASTs."""
from pathlib import Path
import argparse
import os
import sys

workspace=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(workspace/'generator'))
from occtwrap.model import read_json,sha256
from occtwrap.workspace_config import resolve_cache_root
from occtwrap.provenance import tool_environment
from occtwrap.owned_cstring_probe import probe
from occtwrap.literal_cstrings import candidates,observation

parser=argparse.ArgumentParser(description=__doc__)
for name in ('inputs','descriptor','bindings','output'):parser.add_argument('--'+name,type=Path,required=True)
parser.add_argument('--reuse',type=Path)
args=parser.parse_args()
allowed=resolve_cache_root(workspace)
if not workspace.is_relative_to(allowed) or not args.output.resolve().is_relative_to(allowed):
    raise ValueError('Use isolated configured cache source and output paths')
index,discovery,config=[read_json(args.inputs/(name+'.json')) for name in ('index','discovery','config')]
current=read_json(workspace/'generator/config/production.json')
if current.get('semantic_diagnostic_reviews'):
    config['semantic_diagnostic_reviews']=current['semantic_diagnostic_reviews']
descriptor=read_json(args.descriptor);lock=read_json(workspace/'versions/production/win-x64.lock.json')
clang=descriptor['tools']['clang']['path']
if sha256(Path(clang))!=lock['identity']['tools']['clang']['sha256'] or config['production_toolchain']['fingerprint']!=lock['fingerprint']:
    raise ValueError('Frozen Clang source-index identity changed')
os.environ.update(tool_environment(descriptor))
reuse={batch['subject']:batch['command']['path'] for batch in index.get('owned_cstring_returns',{}).get('batches',[]) if batch.get('subject')}
bundle=probe(workspace,config,discovery,index,clang,args.output,args.bindings,args.reuse,
             candidate_factory=candidates,observer=observation,reuse_commands=reuse,category='literal')
print({'status':bundle['status'],'subjects':len(bundle['candidate_declarations'])})
