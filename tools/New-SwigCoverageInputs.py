"""Build the next combined SWIG input batch; no native/managed build or runtime.

Revalidate existing canonical inputs and qualified concrete declarations, add
actual missing scalar-storage AST observations, and reparse the static type-name
category. No generated wrapper output or compiled artifact is copied/reused.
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
from occtwrap.provenance import inventory, sdk_inventory, source_inventory, tool_environment, now
from occtwrap.filtered_methods import replay
from occtwrap.inline_template_storage import probe as storage_probe, recipes
from occtwrap.emit import emit
from occtwrap.__main__ import generate

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--descriptor', type=Path, required=True)
parser.add_argument('--sdk-run', type=Path, required=True)
parser.add_argument('--base-index', type=Path, required=True)
parser.add_argument('--template-qualification', type=Path, required=True)
parser.add_argument('--output', type=Path, required=True)
parser.add_argument('--generate', action='store_true')
parser.add_argument('--literal-replay', type=Path, help='Reparse prior filtered AST after exact commands, source headers and log hashes are verified; no repeated Clang invocation')
args = parser.parse_args()
root = args.output.resolve()
allowed = resolve_cache_root(workspace)
if not workspace.is_relative_to(allowed) or not root.is_relative_to(allowed) or root == allowed:
    raise ValueError('Use a new isolated configured cache source/output workspace')
root.mkdir(exist_ok=False)
state = {'status': 'in_progress', 'started_at': now(), 'source_fingerprint': source_inventory(workspace)['fingerprint'],
         'scope': 'Combined canonical SWIG inputs, twenty qualified scalar identities, original transient Handle mappings and AST-proved static literal return copies',
         'native_compile': 'not_run', 'managed_compile': 'not_run', 'runtime': 'not_run', 'packages': 'not_run'}
write_json(root/'checks.json', state)
try:
    sdk_run = args.sdk_run.resolve(strict=True)
    original = sdk_run.parents[2]
    original_config = read_json(sdk_run/'production-config.json')
    bindings = original/'artifacts/production'/original_config['rid']/sdk_run.name/'bindings'
    discovery = read_json(bindings/'discovery.json')
    index = read_json(args.base_index)
    if index['status'] != 'indexed_not_generated_or_compiled':
        raise ValueError('Complete canonical base index required')
    install = original/original_config['install_root']
    sdk = read_json(sdk_run/'occt-install-inventory.json')
    if sdk['status'] != 'built_installed_and_inventory_captured' or inventory(install) != sdk['inventory']:
        raise ValueError('Original SDK full inventory changed')
    descriptor = read_json(args.descriptor)
    tool_path = workspace/'versions/production/win-x64.lock.json'
    tools = read_json(tool_path)
    for name in ('clang', 'swig'):
        if sha256(Path(descriptor['tools'][name]['path'])) != tools['identity']['tools'][name]['sha256']:
            raise ValueError('Frozen source-generation tool changed: ' + name)
    if sdk_inventory(Path(descriptor['swig_library'])) != tools['identity']['tools']['swig_library']:
        raise ValueError('Frozen SWIG library changed')
    config = read_json(workspace/'generator/config/production.json')
    config.update(production_toolchain=original_config['production_toolchain'],
                  occt_feature_inputs=original_config['occt_feature_inputs'], source_fingerprint=state['source_fingerprint'])
    qualification = args.template_qualification.resolve(strict=True)
    result = read_json(qualification/'checks.json')
    if (result['status'] != 'passed_reviewed_concrete_template_api_category_only'
            or result['current_tool_lock']['sha256'] != sha256(tool_path)
            or result['iterations'] != 10000 or result['outstanding_allocations'] != 0):
        raise ValueError('Concrete declarations require the successful same-toolchain category qualification')
    actual = read_json(qualification/'actual-index.json')
    selected = set(config['concrete_template_types'])
    if set(result['selected_types']) != selected:
        raise ValueError('Current template selection differs from its qualified declarations')
    updated_records = [r for r in actual['records'] if r['qualified_name'] in selected]
    if len(updated_records) != len(selected) or any(not r.get('concrete_template') for r in updated_records):
        raise ValueError('Qualified concrete class declarations are incomplete')
    headers = {h['include']: h for h in discovery['headers']}
    for record in updated_records:
        proof = record['concrete_template']
        header = headers[record['header']]
        if (header['sha256'] != proof['header_sha256'] or sha256(Path(header['path'])) != header['sha256']
                or sha256(Path(proof['primary_header_path'])) != header['sha256'] or record['module'] != 'Foundation'):
            raise ValueError('Concrete original/current header identity differs')
    index['records'] = [r for r in index['records'] if not r.get('concrete_template')] + updated_records
    for scope in index.get('scopes', []):
        scope['methods'] = [m for m in scope['methods'] if m.get('friend_owner') not in selected]
    by_type = {r['qualified_name']: r for r in updated_records}
    for incoming in actual.get('scopes', []):
        methods = [m for m in incoming['methods'] if m.get('friend_owner') in selected]
        if not methods:
            continue
        scope = next((s for s in index['scopes'] if s['name'] == incoming['name'] and s['module'] == incoming['module']), None)
        if scope is None:
            scope = {'name': incoming['name'], 'module': incoming['module'], 'headers': [], 'methods': []}
            index['scopes'].append(scope)
        scope['methods'] += methods
        scope['headers'] = sorted(set(scope['headers']) | {by_type[m['friend_owner']]['header'] for m in methods})
    environment = tool_environment(descriptor)
    os.environ.update(environment)
    observations = index.get('inline_template_storage', [])
    known = {row['type'] for row in observations}
    missing = [row for row in recipes(config) if row['type'] not in known]
    if missing:
        observed = storage_probe({**config, 'inline_template_contracts': missing}, discovery, install,
                                 descriptor['tools']['clang']['path'], index['toolkit_flags'], root/'storage')
        index['inline_template_storage'] = [*observations, *observed]
    state.update(base_index={'path': str(args.base_index), 'sha256': sha256(args.base_index)},
                 template_declarations={'path': str(qualification/'actual-index.json'), 'sha256': sha256(qualification/'actual-index.json')},
                 qualification={'path': str(qualification/'checks.json'), 'sha256': sha256(qualification/'checks.json')},
                 concrete_types=len(selected), newly_observed_storage=len(missing), sdk_inventory_unchanged=True)
    write_json(root/'checks.json', state)
    replay(index, bindings, descriptor['tools']['clang']['path'], workspace, environment,
           root/'type-names', 'get_type_name', lambda m: m['name'] == 'get_type_name' and m.get('static')
           and ''.join(m['result'].split()) in ('constchar*', 'charconst*') and m.get('definition_available'),
           reuse=args.literal_replay)
    write_json(root/'index.json', index)
    write_json(root/'discovery.json', discovery)
    write_json(root/'config.json', config)
    plan = emit(workspace, config, discovery, index, root)
    state.update(status='combined_inputs_emitted_not_compiled', candidate_members=plan['coverage']['candidate_public_members'],
                 emitted_members=plan['coverage']['emitted_members'], transient_handle_slots=len(plan['transient_handle_bridges']),
                 immutable_cstring_declarations=len(plan['immutable_cstring_contracts']))
    write_json(root/'checks.json', state)
    if args.generate:
        generate(workspace, root, config, discovery, plan, SimpleNamespace(swig=descriptor['tools']['swig']['path'],
            swig_lib=descriptor['swig_library'], swig_jobs=1, publish='generated/production', diagnostic_swig_xml=False))
        state['status'] = 'passed_generation_only'
except BaseException as error:
    state.update(status='failed', error=type(error).__name__+': '+str(error))
    raise
finally:
    state['finished_at'] = now()
    write_json(root/'checks.json', state)
