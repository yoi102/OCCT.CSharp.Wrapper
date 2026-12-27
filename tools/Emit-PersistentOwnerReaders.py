"""Emit a whole native storage-reader category from immutable semantic receipts."""
from pathlib import Path
import argparse
import sys

workspace = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(workspace / 'generator'))
from occtwrap.model import read_json, write_json, sha256
from occtwrap.workspace_config import resolve_cache_root
from occtwrap.provenance import now
from occtwrap.persistent_owners import traversal_plan
from occtwrap.persistent_visitors import emit
from occtwrap.owner_neutral import qualify
from occtwrap.header_context import prerequisites, ordered_headers
from occtwrap.policy import references

parser = argparse.ArgumentParser(description=__doc__)
for name in ('inputs', 'inheritance', 'fields', 'nested', 'leaf-contracts', 'shape-fields', 'plan', 'output'):
    parser.add_argument('--' + name, type=Path, required=True)
parser.add_argument('--factory-storage', type=Path)
args = parser.parse_args()
allowed = resolve_cache_root(workspace)
root = args.output.resolve()
if not workspace.is_relative_to(allowed) or not root.is_relative_to(allowed) or root == allowed:
    raise ValueError('Use a fresh isolated configured cache workspace')
root.mkdir(exist_ok=False)
state = {'status': 'in_progress', 'started_at': now(), 'compiler_invocations': 0,
         'new_API_inputs': 0, 'SWIG': 'not_run', 'owner_qualification': 'not_completed',
         'wrapper_native_managed_runtime_GC_fault_packages': 'not_run'}
try:
    inputs = {}
    for path, key in [(args.inheritance, 'output'), (args.fields, 'field_identities'),
                      (args.nested, 'field_identities'), (args.leaf_contracts, 'contracts'),
                      (args.shape_fields, 'field_identities'), (args.plan, 'plan')]:
        check = read_json(path.parent / 'checks.json')
        if not check.get('status', '').startswith('passed') or check[key]['sha256'] != sha256(path):
            raise ValueError('Input receipt is unsuccessful or changed: ' + str(path))
        inputs[str(path)] = sha256(path)
    index, config, discovery = [read_json(args.inputs / (name + '.json')) for name in ('index', 'config', 'discovery')]
    graph = read_json(args.inheritance)
    if read_json(args.inheritance.parent / 'checks.json')['original_index']['sha256'] != sha256(args.inputs / 'index.json'):
        raise ValueError('Original source index changed')
    leaf = read_json(args.leaf_contracts)
    requests = [{'type': row['type'], 'through_handle': row['through_handle']} for row in leaf['qualified']]
    requests += [{'type': row['type'], 'through_handle': False} for row in leaf['recursive_required']]
    if qualify(index, discovery, config, requests) != leaf:
        raise ValueError('Owner-neutral source proofs changed')
    initial, nested, shape = read_json(args.fields)['fields'], read_json(args.nested)['fields'], read_json(args.shape_fields)
    semantic = read_json(args.shape_fields.parent / 'canonical-results.json')
    shape_check = read_json(args.shape_fields.parent / 'checks.json')
    if (sha256(args.shape_fields.parent / 'canonical-results.json') != shape_check['canonical_results']['sha256']
            or semantic.get('parse_error_code') != 0 or semantic.get('diagnostics')):
        raise ValueError('Structured semantic receipt changed')
    if any(row['observed'] != semantic['aliases'][row['alias_identity']] for row in shape['fields']):
        raise ValueError('Structured field identity changed')
    if any(row['value'] != 1 or semantic['constants'][row['actual_compiler_constant']] != 1
           for row in shape['persistent_handle_targets']):
        raise ValueError('Persistent base proof changed')
    plan = traversal_plan(initial, nested, index, graph, leaf['qualified'], shape['fields'], shape['persistent_handle_targets'])
    if plan != read_json(args.plan):
        raise ValueError('Replayed traversal operations changed')
    factory = None
    if args.factory_storage:
        factory_check = read_json(args.factory_storage.parent / 'checks.json')
        if (factory_check.get('status') != 'passed_actual_factory_type_and_field_semantic_observations_only'
                or factory_check['identities']['sha256'] != sha256(args.factory_storage)):
            raise ValueError('Actual factory storage receipt changed')
        for key in ('source', 'canonical_results'):
            if sha256(Path(factory_check[key]['path'])) != factory_check[key]['sha256']:
                raise ValueError('Original factory semantic source/result changed')
        factory = read_json(args.factory_storage)
        observed = read_json(Path(factory_check['canonical_results']['path']))
        if observed.get('parse_error_code') != 0 or observed.get('diagnostics'):
            raise ValueError('Factory semantic parse was not successful')
        keys = {(row.get('receiver', row.get('receiver_canonical_type')), row['field']): row for row in [*initial, *nested, *shape['fields']]}
        additional, targets = [], list(shape['persistent_handle_targets'])
        for row in factory['targets']:
            if row['observed'] != observed['aliases'][row['alias_identity']]:
                raise ValueError('Factory receiver semantic identity changed')
            targets.append({'type': row['type'], 'declaration_usr': row['observed']['declaration_usr'],
                            'evidence': 'is_base_of_static_assert_in_successful_semantic_source'})
            for field in row['fields']:
                if field['observed'] != observed['aliases'][field['alias_identity']]:
                    raise ValueError('Factory field semantic identity changed')
                key = (row['type'], field['field'])
                if key in keys:
                    if keys[key]['observed'] != field['observed']:
                        raise ValueError('Factory field disagrees with original measurement')
                else:
                    keys[key] = field
                    additional.append(field)
        expanded = [*nested, *additional]
        plan = traversal_plan(initial, expanded, index, graph, leaf['qualified'], shape['fields'], targets)
        # Any newly encountered value/Handle leaf needs the same full source
        # proof as D127, never an assumption based on its name or shape.
        pending = {}
        def collect_pending(operation):
            if operation['role'] == 'unmapped_storage_leaf':
                name = operation['type']
                pending[name] = pending.get(name, False) or operation['through_handle']
            if operation['role'] == 'owned_array_handle': collect_pending(operation['element'])
        for field in plan['fields']: collect_pending(field['operation'])
        extra = qualify(index, discovery, config, [{'type': name, 'through_handle': handle} for name, handle in sorted(pending.items())])
        write_json(root / 'additional-leaf-contracts.json', extra)
        leaf['qualified'] += extra['qualified']
        plan = traversal_plan(initial, expanded, index, graph, leaf['qualified'], shape['fields'], targets)
        inputs[str(args.factory_storage)] = sha256(args.factory_storage)
        write_json(root / 'traversal-plan.json', plan)
    records = {row['qualified_name']: row for row in index['records']}
    headers = {row['include']: row for row in discovery['headers']}
    includes = {row['record']['header'] for row in graph['records'].values() if row['name_accessible']}
    includes.update(row['record']['header'] for row in shape['records'].values())
    if factory:
        includes.update(Path(row['source']).name if 'source' in row else row['header'] for row in factory['records'].values())
    for row in leaf['qualified']:
        includes.update(value['header'] for value in row['declarations'].values())
    for name, row in graph['records'].items():
        if row['name_accessible']:
            includes.update(records[ref]['header'] for ref in references(name, set(records)))
    includes.update(['TDF_Attribute.hxx', 'NCollection_HArray1.hxx', 'NCollection_HArray2.hxx'])
    includes = ordered_headers(sorted(includes), prerequisites(config, discovery))
    for header in includes:
        if sha256(Path(headers[header]['path'])) != headers[header]['sha256']:
            raise ValueError('Native reader source header changed: ' + header)
    text, result = emit(plan, initial, nested, shape['fields'], graph, leaf['qualified'], includes, factory_plan=factory)
    output = root / 'PersistentOwnerReaders.hxx'
    output.write_text(text, encoding='utf-8')
    write_json(root / 'reader-plan.json', result)
    state.update(status='passed_native_reader_source_emission_only',
                 measured_fields=result['measured_fields'], type_kinds=result['type_kinds'],
                 exact_dynamic_types=result['exact_dynamic_types'],
                 unknown_dynamic_types=result['unknown_dynamic_types'],
                 factory_private_dynamic_types=result['factory_private_dynamic_types'], production_integration='not_implemented',
                 input_receipts=inputs,
                 headers=[{'include': name, 'sha256': headers[name]['sha256']} for name in includes],
                 source={'path': str(output), 'sha256': sha256(output)},
                 reader_plan={'path': str(root / 'reader-plan.json'), 'sha256': sha256(root / 'reader-plan.json')})
except BaseException as error:
    state.update(status='failed', error=type(error).__name__ + ': ' + str(error))
    raise
finally:
    state['finished_at'] = now()
    write_json(root / 'checks.json', state)
print({key: state.get(key) for key in ('status', 'measured_fields', 'type_kinds', 'exact_dynamic_types', 'new_API_inputs')})
