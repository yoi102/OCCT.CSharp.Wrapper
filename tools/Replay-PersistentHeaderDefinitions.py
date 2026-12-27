"""Recover visible template bodies from two saved original factory ASTs.

No compiler invocation, wrapper build, generated output edit or upstream patch.
"""
from pathlib import Path
import argparse
import gzip
import json
import sys

workspace = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(workspace / 'generator'))
from occtwrap.model import read_json, write_json, sha256
from occtwrap.workspace_config import resolve_cache_root
from occtwrap.provenance import now
from occtwrap.clang_index import AstReader
from occtwrap.persistent_admission import checked
from occtwrap.persistent_templates import qualify_public_preparation, project_public_inheritance
from occtwrap.header_definitions import observe

parser = argparse.ArgumentParser(description=__doc__)
for name in ('source-contract', 'inputs', 'factory-asts', 'output'):
    parser.add_argument('--' + name, type=Path, required=True)
args = parser.parse_args()
allowed = resolve_cache_root(workspace)
root = args.output.resolve()
if not workspace.is_relative_to(allowed) or not root.is_relative_to(allowed) or root == allowed:
    raise ValueError('Use a fresh isolated configured cache workspace')
root.mkdir(exist_ok=False)
state = {'status': 'in_progress', 'started_at': now(), 'compiler_invocations': 0, 'new_API_inputs': 0,
         'SWIG': 'not_run', 'native_managed_runtime_packages': 'not_run'}
write_json(root / 'checks.json', state)
try:
    manifest = read_json(args.source_contract)
    graph_path = checked(manifest['inputs']['inheritance'])
    prep = checked(manifest['inputs']['public_preparation']).parent
    discovery = read_json(args.inputs / 'discovery.json')
    qualify_public_preparation(graph_path, prep, discovery)
    projection = project_public_inheritance(read_json(graph_path), read_json(prep / 'measured-records.json')['records'])
    wanted = {method['native_symbol'] for row in projection.values() for method in row['methods']
              if method.get('native_symbol') and not method.get('definition_available') and not method.get('template')}
    original = read_json(args.factory_asts / 'checks.json')
    if original['status'] != 'passed_original_factory_AST_observations_only':
        raise ValueError('Successful original factory ASTs are required')
    headers = {row['include']: row for row in discovery['headers']}
    batches = []
    for batch in original['batches']:
        command_path = checked(batch['command'])
        command = read_json(command_path)
        ast = command_path.parent / command['ast']
        if (command['exit_code'] != 0 or sha256(ast) != command['ast_sha256']
                or sha256(Path(command['source'])) != command['source_sha256']):
            raise ValueError('Original factory AST/source changed')
        with gzip.open(ast, 'rt', encoding='utf-8') as stream:
            tree = json.load(stream)
        reader = AstReader({}, instance_literals=True)
        reader.prepare_locations(tree)
        result = observe(tree, reader, wanted, headers)
        batches.append({'toolkit': batch['toolkit'], 'original_command': batch['command'],
                        'original_AST': {'path': str(ast), 'sha256': command['ast_sha256']}, **result})
        del tree, reader
    symbols = set().union(*(batch['definitions'] for batch in batches))
    bundle = {'status': 'original_header_definitions_observed_not_instantiated_or_linked',
              'wanted_symbols': sorted(wanted), 'batches': batches}
    write_json(root / 'header-definitions.json', bundle)
    state.update(status='passed_original_header_definition_observations_only', wanted_symbols=len(wanted),
                 observed_header_definitions=len(symbols), pending_symbols=sorted(wanted - symbols),
                 definitions={'path': str(root / 'header-definitions.json'), 'sha256': sha256(root / 'header-definitions.json')},
                 source_contract={'path': str(args.source_contract), 'sha256': sha256(args.source_contract)})
except BaseException as error:
    state.update(status='failed', error=type(error).__name__ + ': ' + str(error))
    raise
finally:
    state['finished_at'] = now()
    write_json(root / 'checks.json', state)
print({key: state.get(key) for key in ('status', 'wanted_symbols', 'observed_header_definitions', 'compiler_invocations')})
