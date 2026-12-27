"""Parse actual standard-stream callee namespaces and symbols, without compiling."""
from pathlib import Path
import argparse
import os
import sys

workspace=Path(__file__).resolve().parents[1];sys.path.insert(0,str(workspace/'generator'))
from occtwrap.model import read_json,write_json
from occtwrap.workspace_config import resolve_cache_root
from occtwrap.provenance import tool_environment
from occtwrap.source_batches import cumulative_config
from occtwrap.stream_calls import probe

parser=argparse.ArgumentParser(description=__doc__)
for name in ('inputs','descriptor','output'):parser.add_argument('--'+name,type=Path,required=True)
args=parser.parse_args();allowed=resolve_cache_root(workspace)
if not workspace.is_relative_to(allowed) or not args.output.resolve().is_relative_to(allowed):raise ValueError('Use isolated source/output paths')
index=read_json(args.inputs/'index.json');discovery=read_json(args.inputs/'discovery.json')
config=cumulative_config(read_json(workspace/'generator/config/production.json'),read_json(args.inputs/'config.json'),read_json(args.inputs.parent/'checks.json'))
os.environ.update(tool_environment(read_json(args.descriptor)))
bundle=probe(workspace,config,index,discovery,args.output)
write_json(args.output/'contexts.json',bundle)
print({'status':bundle['status'],'batches':len(bundle['batches'])})
