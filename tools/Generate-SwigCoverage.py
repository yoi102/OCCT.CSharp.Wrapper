"""Regenerate one cumulative source batch through SWIG only, never a build.

Requalify canonical source declarations using the current rules. Retain earlier
failed/incomplete candidates and create a fresh generation stage in this copy.
"""
from pathlib import Path
from types import SimpleNamespace
import argparse
import os
import sys

workspace = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(workspace/'generator'))
from occtwrap.model import read_json, write_json, sha256
from occtwrap.workspace_config import resolve_cache_root
from occtwrap.provenance import now, source_inventory, tool_environment, sdk_inventory
from occtwrap.emit import emit
from occtwrap.__main__ import generate
from occtwrap.source_batches import cumulative_config

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--descriptor', type=Path, required=True)
parser.add_argument('--input', type=Path, required=True)
parser.add_argument('--output', type=Path, required=True)
args = parser.parse_args()
allowed = resolve_cache_root(workspace)
root = args.output.resolve()
if not workspace.is_relative_to(allowed) or not root.is_relative_to(allowed) or root == allowed:
    raise ValueError('Use an isolated configured cache source workspace and a new output directory')
if len(str(workspace/'artifacts/production-generation/stage-00000000000000000000000000000000/csharp/Foundation')) > 150:
    raise ValueError('Choose a short source workspace to preserve Windows SWIG output path budget')
root.mkdir(exist_ok=False)
state = {'status': 'in_progress', 'started_at': now(), 'source_fingerprint': source_inventory(workspace)['fingerprint'],
         'scope': 'Current cumulative input qualification, emission and 25-module SWIG C# generation only',
         'native_compile': 'not_run', 'managed_compile': 'not_run', 'runtime': 'not_run', 'packages': 'not_run'}
write_json(root/'checks.json', state)
try:
    inputs = args.input.resolve(strict=True)
    prior = read_json(inputs.parent/'checks.json')
    index, discovery = read_json(inputs/'index.json'), read_json(inputs/'discovery.json')
    if index['status'] != 'indexed_not_generated_or_compiled':
        raise ValueError('A complete canonical source index is required')
    old_config = read_json(inputs/'config.json')
    config = cumulative_config(read_json(workspace/'generator/config/production.json'), old_config, prior)
    config['source_fingerprint'] = state['source_fingerprint']
    descriptor = read_json(args.descriptor)
    lock = read_json(workspace/'versions/production/win-x64.lock.json')
    if (config['production_toolchain']['fingerprint'] != lock['fingerprint']
            or sha256(Path(descriptor['tools']['swig']['path'])) != lock['identity']['tools']['swig']['sha256']
            or sdk_inventory(Path(descriptor['swig_library'])) != lock['identity']['tools']['swig_library']):
        raise ValueError('Frozen SWIG/toolchain input identity changed')
    os.environ.update(tool_environment(descriptor))
    plan = emit(workspace, config, discovery, index, root)
    state.update(input_receipt={'path': str(inputs.parent/'checks.json'), 'sha256': sha256(inputs.parent/'checks.json')},
                 canonical_index={'path': str(inputs/'index.json'), 'sha256': sha256(inputs/'index.json')},
                 candidate_members=plan['coverage']['candidate_public_members'], input_members=plan['coverage']['emitted_members'],
                 modules=len(plan['modules']), manual_lifetime_types=len(plan['manual_lifetime_contracts']),
                 owned_iterator_types=len(plan['owned_iterator_contracts']),
                 literal_declarations=len(plan['immutable_cstring_contracts']))
    write_json(root/'config.json', config)
    write_json(root/'checks.json', state)
    generate(workspace, root, config, discovery, plan, SimpleNamespace(swig=descriptor['tools']['swig']['path'],
        swig_lib=descriptor['swig_library'], swig_jobs=1, publish='generated/production', diagnostic_swig_xml=False))
    state['status'] = 'passed_full_SWIG_generation_only'
except BaseException as error:
    state.update(status='failed', error=type(error).__name__+': '+str(error))
    raise
finally:
    state['finished_at'] = now()
    write_json(root/'checks.json', state)
