"""Index the actual frozen std::exception base as toolchain support, not OCCT API."""
from pathlib import Path
import argparse
import os
import sys

workspace = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(workspace/'generator'))
from occtwrap.model import read_json, write_json, sha256
from occtwrap.workspace_config import resolve_cache_root
from occtwrap.provenance import now, source_inventory, tool_environment, run_logged
from occtwrap.support_bases import probe

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--descriptor', type=Path, required=True)
parser.add_argument('--base-inputs', type=Path, required=True)
parser.add_argument('--output', type=Path, required=True)
args = parser.parse_args()
allowed = resolve_cache_root(workspace)
root = args.output.resolve()
if not workspace.is_relative_to(allowed) or not root.is_relative_to(allowed) or root == allowed:
    raise ValueError('Use a fresh isolated configured cache source/output workspace')
root.mkdir(exist_ok=False)
state = {'status': 'in_progress', 'started_at': now(), 'source_fingerprint': source_inventory(workspace)['fingerprint'],
         'scope': 'Frozen toolchain std::exception declaration, semantic identity and copy/delete traits only',
         'native_compile': 'not_run', 'managed_compile': 'not_run', 'runtime': 'not_run', 'swig': 'not_run'}
write_json(root/'checks.json', state)
try:
    descriptor = read_json(args.descriptor)
    lock = read_json(workspace/'versions/production/win-x64.lock.json')
    clang = Path(descriptor['tools']['clang']['path'])
    if sha256(clang) != lock['identity']['tools']['clang']['sha256']: raise ValueError('Frozen Clang changed')
    index = read_json(args.base_inputs/'index.json')
    if index['status'] != 'indexed_not_generated_or_compiled': raise ValueError('Original canonical OCCT index required')
    flags = index['toolkit_flags']['TKernel']
    environment = tool_environment(descriptor)
    os.environ.update(environment)
    bundle = probe(workspace, {'rid': 'win-x64', 'production_toolchain': lock}, flags, clang, root/'support', environment)
    write_json(root/'support-base.json', bundle)
    state.update(status='passed_standard_exception_support_index_only', record='std::exception',
                 native_OCCT_denominator_addition=0, support={'path': str(root/'support-base.json'), 'sha256': sha256(root/'support-base.json')})
except BaseException as error:
    state.update(status='failed', error=type(error).__name__+': '+str(error))
    raise
finally:
    state['finished_at'] = now()
    write_json(root/'checks.json', state)
