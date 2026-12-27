"""Observe original owning-string getter bodies; no wrapper compilation."""
from pathlib import Path
import argparse
import os
import sys

workspace = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(workspace / 'generator'))
from occtwrap.model import read_json, sha256
from occtwrap.workspace_config import resolve_cache_root
from occtwrap.provenance import tool_environment
from occtwrap.owned_cstring_probe import probe

parser = argparse.ArgumentParser(description=__doc__)
for name in ('inputs', 'descriptor', 'bindings', 'output'):
    parser.add_argument('--' + name, type=Path, required=True)
parser.add_argument('--reuse', type=Path)
args = parser.parse_args()
allowed = resolve_cache_root(workspace)
if not workspace.is_relative_to(allowed) or not args.output.resolve().is_relative_to(allowed):
    raise ValueError('Use isolated configured cache source/output directories')
index, discovery, config = [read_json(args.inputs / (name + '.json')) for name in ('index', 'discovery', 'config')]
descriptor = read_json(args.descriptor)
lock = read_json(workspace / 'versions/production/win-x64.lock.json')
clang = descriptor['tools']['clang']['path']
if sha256(Path(clang)) != lock['identity']['tools']['clang']['sha256'] or config['production_toolchain']['fingerprint'] != lock['fingerprint']:
    raise ValueError('Frozen C-string source indexing compiler changed')
os.environ.update(tool_environment(descriptor))
bundle = probe(workspace, config, discovery, index, clang, args.output, args.bindings, args.reuse)
print({'status': bundle['status'], 'subjects': len(bundle['candidate_declarations'])})
