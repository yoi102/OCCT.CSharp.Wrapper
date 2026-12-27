"""Measure all actual registered factory receiver/field aliases in one category."""
from pathlib import Path
import argparse
import os
import sys

workspace = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(workspace / 'generator'))
from occtwrap.model import read_json, write_json, sha256
from occtwrap.workspace_config import resolve_cache_root
from occtwrap.provenance import now, tool_environment
from occtwrap.persistent_factories import storage_plan, source
from occtwrap.canonical_types import canonical_results
from occtwrap.header_context import prerequisites, ordered_headers
from occtwrap.policy import references

parser = argparse.ArgumentParser(description=__doc__)
for name in ('inputs', 'descriptor', 'inheritance', 'factory-asts', 'output'):
    parser.add_argument('--' + name, type=Path, required=True)
args = parser.parse_args()
allowed = resolve_cache_root(workspace)
root = args.output.resolve()
if not workspace.is_relative_to(allowed) or not root.is_relative_to(allowed) or root == allowed:
    raise ValueError('Use a fresh isolated configured cache workspace')
root.mkdir(exist_ok=False)
state = {'status': 'in_progress', 'started_at': now(), 'new_API_inputs': 0, 'SWIG': 'not_run',
         'wrapper_compile_runtime_packages': 'not_run'}
write_json(root / 'checks.json', state)
try:
    index, config, discovery = [read_json(args.inputs / (name + '.json')) for name in ('index', 'config', 'discovery')]
    graph = read_json(args.inheritance)
    origin = read_json(args.inheritance.parent / 'checks.json')
    if origin['output']['sha256'] != sha256(args.inheritance) or origin['original_index']['sha256'] != sha256(args.inputs / 'index.json'):
        raise ValueError('Original factory inheritance/index changed')
    asts = read_json(args.factory_asts / 'checks.json')
    if asts['status'] != 'passed_original_factory_AST_observations_only':
        raise ValueError('Successful original factory ASTs are required')
    batches = []
    for batch in asts['batches']:
        for name in ('command', 'observations'):
            if sha256(Path(batch[name]['path'])) != batch[name]['sha256']:
                raise ValueError('Original factory AST receipt changed')
        command = read_json(Path(batch['command']['path']))
        if (command['exit_code'] != 0 or sha256(Path(command['source'])) != command['source_sha256']
                or sha256(Path(batch['command']['path']).parent / command['ast']) != command['ast_sha256']):
            raise ValueError('Original factory compiler/source/AST changed')
        observed = read_json(Path(batch['observations']['path']))
        for row in observed['records']:
            if sha256(Path(row['source'])) != row['source_sha256']:
                raise ValueError('Original factory record header changed')
        batches.append(observed)
    plan = storage_plan(batches, index, graph)
    write_json(root / 'access-plan.json', plan)
    descriptor = read_json(args.descriptor)
    lock = read_json(workspace / 'versions/production/win-x64.lock.json')
    clang = descriptor['tools']['clang']['path']
    if sha256(Path(clang)) != lock['identity']['tools']['clang']['sha256'] or config['production_toolchain']['fingerprint'] != lock['fingerprint']:
        raise ValueError('Frozen native semantic toolchain changed')
    os.environ.update(tool_environment(descriptor))
    headers = {row['include']: row for row in discovery['headers']}
    includes = {Path(row['source']).name if 'source' in row else row['header'] for row in plan['records'].values()}
    records = {row['qualified_name']: row for row in index['records']}
    concrete_headers = {row['identity']: Path(row['source']).name for batch in batches for row in batch['records']}
    for row in plan['targets']:
        includes.update(records[name]['header'] for name in references(row['type'], set(records)))
        # Factory payload arguments can be private concrete types absent from
        # the ordinary index and from the receiver's inheritance closure.
        includes.update(concrete_headers[name] for name in references(row['type'], set(concrete_headers)))
    includes = ordered_headers(sorted(includes), prerequisites(config, discovery))
    for header in includes:
        if sha256(Path(headers[header]['path'])) != headers[header]['sha256']:
            raise ValueError('Factory source header changed: ' + header)
    unit = root / 'factory-storage.cxx'
    unit.write_text(source(plan, includes), encoding='utf-8')
    aliases = [row['alias_identity'] for row in plan['targets']]
    aliases += [field['alias_identity'] for row in plan['targets'] for field in row['fields']]
    flags = [*index['toolkit_flags']['TKStd'], '-I' + str(workspace / 'native/common')]
    semantic = canonical_results(clang, unit, flags, {str(unit.resolve()): None}, [], [], root, capture_aliases=aliases)
    if semantic['diagnostics']:
        raise ValueError('Factory storage semantic parse produced diagnostics')
    for row in plan['targets']:
        row['observed'] = semantic['aliases'][row['alias_identity']]
        if not row['observed']['declaration_usr']:
            raise ValueError('Actual factory type has no compiler declaration identity')
        for field in row['fields']:
            field['observed'] = semantic['aliases'][field['alias_identity']]
    plan['status'] = 'actual_factory_types_and_fields_measured_not_owner_qualified'
    write_json(root / 'field-identities.json', plan)
    state.update(status='passed_actual_factory_type_and_field_semantic_observations_only',
                 summary=plan['summary'], semantic_batches=1, native_getter_calls=0,
                 private_CSharp_proxies_added=0, wrapper_objects_or_binaries=0,
                 identities={'path': str(root / 'field-identities.json'), 'sha256': sha256(root / 'field-identities.json')},
                 source={'path': str(unit), 'sha256': sha256(unit)},
                 canonical_results={'path': str(root / 'canonical-results.json'), 'sha256': sha256(root / 'canonical-results.json')})
except BaseException as error:
    state.update(status='failed', error=type(error).__name__ + ': ' + str(error))
    raise
finally:
    state['finished_at'] = now()
    write_json(root / 'checks.json', state)
print({key: state.get(key) for key in ('status', 'summary', 'semantic_batches', 'new_API_inputs')})
