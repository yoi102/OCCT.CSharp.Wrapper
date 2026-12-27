"""Observe call-scoped input/output stream references in original OCCT bodies."""
from pathlib import Path
import argparse
import os
import sys
from functools import partial

workspace=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(workspace/'generator'))
from occtwrap.model import read_json,sha256
from occtwrap.workspace_config import resolve_cache_root
from occtwrap.provenance import tool_environment
from occtwrap.owned_cstring_probe import probe
from occtwrap.stream_arguments import candidates,observation,pending_observation,promote_files

parser=argparse.ArgumentParser(description=__doc__)
for name in ('inputs','descriptor','bindings','output'):parser.add_argument('--'+name,type=Path,required=True)
parser.add_argument('--reuse',type=Path)
parser.add_argument('--contexts',type=Path)
args=parser.parse_args()
allowed=resolve_cache_root(workspace)
if not workspace.is_relative_to(allowed) or not args.output.resolve().is_relative_to(allowed):
    raise ValueError('Use isolated configured cache source and output paths')
index,discovery,config=[read_json(args.inputs/(name+'.json')) for name in ('index','discovery','config')]
config['semantic_diagnostic_reviews']=read_json(workspace/'generator/config/production.json')['semantic_diagnostic_reviews']
current=read_json(workspace/'generator/config/production.json')
contexts={}
if args.contexts:
    for key in ('stream_standard_calls','stream_callee_library','stream_msvc_include'):config[key]=current[key]
    index['stream_call_contexts']=read_json(args.contexts)
    from occtwrap.stream_calls import qualify as qualify_calls
    contexts=qualify_calls(workspace,config,index)
descriptor=read_json(args.descriptor);lock=read_json(workspace/'versions/production/win-x64.lock.json')
clang=descriptor['tools']['clang']['path']
if sha256(Path(clang))!=lock['identity']['tools']['clang']['sha256'] or config['production_toolchain']['fingerprint']!=lock['fingerprint']:
    raise ValueError('Frozen source-index toolchain changed')
os.environ.update(tool_environment(descriptor))
reuse={b['subject']:b['command']['path'] for key in ('owned_cstring_returns','literal_cstring_returns','stream_alias_captures')
       for b in index.get(key,{}).get('batches',[]) if b.get('subject')}
bundle=probe(workspace,config,discovery,index,clang,args.output,args.bindings,args.reuse,
    candidate_factory=candidates,observer=partial(observation,contexts=contexts),reuse_commands=reuse,category='stream_arguments',
    pending_observer=pending_observation if args.contexts else None)
if args.contexts:
    index['native_memory_streams']=bundle
    bundle=promote_files(index,contexts,args.output)
print({'status':bundle['status'],'subjects':len(bundle['candidate_declarations'])})
