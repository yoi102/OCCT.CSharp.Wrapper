"""Requalify persistent source/owner inputs before admitting any SWIG projection.

This is generation eligibility. Native compilation and runtime ownership remain
separate gates, including the new shared-registry and dependency-pin protocol.
"""
from __future__ import annotations

from copy import deepcopy
import hashlib
import json
from pathlib import Path

from .model import read_json, sha256
from .persistent_templates import qualify_public_preparation, project_public_inheritance
from .persistent_owners import traversal_plan
from .persistent_visitors import emit as emit_readers
from .owner_neutral import qualify as qualify_neutral
from .header_context import prerequisites, ordered_headers
from .policy import references


PROTOCOL_SOURCES = (
    'native/common/BindingOwners.hxx', 'native/common/BindingOwners.cxx',
    'native/common/BindingOwnerTraversal.hxx', 'native/common/BindingOwnerFields.hxx',
    'native/common/BindingOwnerTypes.hxx', 'native/common/OcafBindingOwners.hxx',
    'generator/occtwrap/persistent_owners.py', 'generator/occtwrap/persistent_factories.py',
    'generator/occtwrap/persistent_visitors.py',
)


def checked(proof: dict) -> Path:
    path = Path(proof['path'])
    if not path.is_file() or sha256(path) != proof['sha256']:
        raise ValueError('Persistent generation evidence is missing or changed: ' + str(path))
    return path


def measured(path: Path, key: str) -> dict:
    check = read_json(path.parent / 'checks.json')
    if not check.get('status', '').startswith('passed') or checked(check[key]) != path:
        raise ValueError('Persistent semantic input has no matching successful receipt')
    return read_json(path)


def combine(initial, nested, shape, factory, leaf, index, graph, discovery, config):
    """Preserve original fields and require equal semantic types on overlap."""
    neutral = deepcopy(leaf['qualified'])
    keys = {(row.get('receiver', row.get('receiver_canonical_type')), row['field']): row
            for row in [*initial, *nested, *shape['fields']]}
    additional, targets = [], list(shape['persistent_handle_targets'])
    for row in factory['targets']:
        targets.append({'type': row['type'], 'declaration_usr': row['observed']['declaration_usr'],
                        'evidence': 'is_base_of_static_assert_in_successful_semantic_source'})
        for field in row['fields']:
            key = (row['type'], field['field'])
            if key in keys:
                if keys[key]['observed'] != field['observed']:
                    raise ValueError('Persistent factory field disagrees with original semantic identity')
            else:
                keys[key] = field
                additional.append(field)
    expanded = [*nested, *additional]
    plan = traversal_plan(initial, expanded, index, graph, neutral, shape['fields'], targets)
    pending = {}

    def collect(operation):
        if operation['role'] == 'unmapped_storage_leaf':
            pending[operation['type']] = pending.get(operation['type'], False) or operation['through_handle']
        elif operation['role'] == 'owned_array_handle':
            collect(operation['element'])

    for row in plan['fields']:
        collect(row['operation'])
    extra = qualify_neutral(index, discovery, config,
                            [{'type': name, 'through_handle': value} for name, value in sorted(pending.items())])
    neutral += extra['qualified']
    plan = traversal_plan(initial, expanded, index, graph, neutral, shape['fields'], targets)
    if plan['unmapped_leaf_types']:
        raise ValueError('Persistent owner storage still contains unqualified leaves')
    return plan, neutral, extra


def linked_projection(projection: dict, evidence: dict, definitions: dict | None = None,
                      discovery: dict | None = None, native_bases: dict | None = None) -> tuple[dict, dict]:
    from .native_symbols import functions
    from .linkage import classify, construction_linkage
    symbols = {}
    for row in evidence['files']:
        path = checked(row)
        observed = functions(path)
        for symbol in observed['functions']:
            symbols.setdefault(symbol, set()).add(row['toolkit'])
    if not symbols:
        raise ValueError('Persistent methods require the frozen installed native symbol inventory')
    result = deepcopy(projection)
    header_report = None
    if definitions:
        from .header_definitions import apply
        header_report = apply(definitions, result, discovery)
    context = dict(result)
    pending = [base for row in result.values() for base in row['bases'] if base not in context]
    for name in pending:
        if name in context:
            continue
        if not native_bases or name not in native_bases:
            raise ValueError('Persistent construction linkage lacks an actual public base: ' + name)
        context[name] = deepcopy(native_bases[name])
        pending += [base for base in context[name]['bases'] if base not in context]
    for row in context.values():
        for method in row['methods']:
            classify(method, symbols)
    restrictions = construction_linkage(context)
    return result, {'scope': 'source_and_export_eligibility_only_not_bridge_compilation',
                    'header_definitions': header_report,
                    'public_base_context': sorted(context.keys() - result.keys()),
                    'construction_restrictions': restrictions,
                    'unavailable_declarations': [{'receiver': name, 'signature': method['signature']}
                        for name, row in result.items() for method in row['methods']
                        if method['linkage'] == 'missing_native_definition']}


def hooked_header(source: str) -> str:
    # A single root specialization also handles static Handle<T> aliases.
    # All dynamic selection remains in the exact-type qualified dispatcher.
    return source + '''
namespace OCCTBinding {
template<> struct OcafTransientOwnerTraits<Standard_Transient>
{
  template<class Policy> static OwnerSnapshot Acquire(const occ::handle<Standard_Transient>& value)
  {
    Policy policy;
    return OwnerStorage::Capture(value, policy);
  }
};
}
'''


def qualify(workspace: Path, index: dict, discovery: dict, config: dict) -> dict:
    proof = config.get('persistent_template_qualification')
    if not proof:
        return {'records': {}, 'header': None, 'report': None}
    manifest_path = checked(proof)
    manifest = read_json(manifest_path)
    if (manifest.get('schema_version') != 1 or manifest.get('scope') != 'persistent_generation_source_contract'
            or manifest['toolchain_fingerprint'] != config['production_toolchain']['fingerprint']):
        raise ValueError('Persistent source-contract toolchain/schema changed')
    if set(manifest['protocol_sources']) != set(PROTOCOL_SOURCES):
        raise ValueError('Persistent native protocol source inventory changed')
    for name, expected in manifest['protocol_sources'].items():
        if sha256(workspace / name) != expected:
            raise ValueError('Persistent native protocol changed and requires a fresh source contract: ' + name)
    inputs = {name: checked(value) for name, value in manifest['inputs'].items()}
    graph = measured(inputs['inheritance'], 'output')
    preparation = inputs['public_preparation'].parent
    qualify_public_preparation(inputs['inheritance'], preparation, discovery)
    subjects = read_json(preparation / 'measured-records.json')['records']
    projection = project_public_inheritance(graph, subjects)
    initial = measured(inputs['initial_fields'], 'field_identities')['fields']
    nested = measured(inputs['nested_fields'], 'field_identities')['fields']
    leaf = measured(inputs['leaf_contracts'], 'contracts')
    requests = [{'type': row['type'], 'through_handle': row['through_handle']} for row in leaf['qualified']]
    requests += [{'type': row['type'], 'through_handle': False} for row in leaf['recursive_required']]
    if qualify_neutral(index, discovery, config, requests) != leaf:
        raise ValueError('Persistent neutral storage source contract changed')
    shape = measured(inputs['shape_fields'], 'field_identities')
    factory = measured(inputs['factory_fields'], 'identities')
    for path, rows, constants in [
        (inputs['shape_fields'], shape['fields'], shape['persistent_handle_targets']),
        (inputs['factory_fields'], [row for target in factory['targets'] for row in [target, *target['fields']]], []),
    ]:
        semantic_path = path.parent / 'canonical-results.json'
        state = read_json(path.parent / 'checks.json')
        semantic_key = 'canonical_results'
        if checked(state[semantic_key]) != semantic_path:
            raise ValueError('Persistent semantic result path changed')
        semantic = read_json(semantic_path)
        if semantic.get('parse_error_code') != 0 or semantic.get('diagnostics'):
            raise ValueError('Persistent field semantics have diagnostics')
        for row in rows:
            if row['observed'] != semantic['aliases'][row['alias_identity']]:
                raise ValueError('Persistent field/receiver identity changed')
        for row in constants:
            if row['value'] != 1 or semantic['constants'][row['actual_compiler_constant']] != 1:
                raise ValueError('Persistent Shape base relationship changed')
    plan, neutral, extra = combine(initial, nested, shape, factory, leaf, index, graph, discovery, config)
    readers = read_json(inputs['reader_receipt'])
    if readers.get('status') != 'passed_native_reader_source_emission_only':
        raise ValueError('Complete persistent reader source emission is required')
    if plan != read_json(inputs['traversal_plan']):
        raise ValueError('Persistent traversal plan changed')
    headers = {row['include']: row for row in discovery['headers']}
    includes = [row['include'] for row in readers['headers']]
    if includes != ordered_headers(includes, prerequisites(config, discovery)):
        raise ValueError('Persistent header context changed')
    for item in readers['headers']:
        row = headers[item['include']]
        if row['sha256'] != item['sha256'] or sha256(Path(row['path'])) != item['sha256']:
            raise ValueError('Persistent reader declaration header changed')
    source, reader_plan = emit_readers(plan, initial, nested, shape['fields'], graph, neutral, includes, factory)
    if (source != checked(readers['source']).read_text(encoding='utf-8')
            or reader_plan != read_json(checked(readers['reader_plan']))):
        raise ValueError('Persistent readers differ from the actual complete source emission')
    if not set(projection) <= {row['type'] for row in reader_plan['types']}:
        raise ValueError('A persistent public subject has no typed owner reader')
    definitions = None
    if 'header_definitions' in inputs:
        path = inputs['header_definitions']
        state = read_json(path.parent / 'checks.json')
        if (state.get('status') != 'passed_original_header_definition_observations_only'
                or checked(state['definitions']) != path):
            raise ValueError('Original visible-header body observations are not qualified')
        definitions = read_json(path)
        if definitions.get('status') != 'original_header_definitions_observed_not_instantiated_or_linked':
            raise ValueError('Unsupported visible-header body evidence')
    projection, linkage = linked_projection(projection, read_json(inputs['native_linkage']), definitions, discovery,
                                            {row['qualified_name']: row for row in index['records']})
    header = hooked_header(source)
    body_identity = sorted({(symbol, proof['body']['source']['sha256'], proof['body']['source']['begin'],
                             proof['body']['source']['end'], proof['body']['source']['body_sha256'])
                            for batch in (definitions or {}).get('batches', []) for symbol, proof in batch['definitions'].items()})
    identity = {'protocol': manifest['protocol_sources'], 'header': hashlib.sha256(header.encode()).hexdigest(),
                'toolchain': manifest['toolchain_fingerprint']}
    if definitions:
        identity['header_definitions'] = body_identity
    fingerprint = hashlib.sha256(json.dumps(identity, sort_keys=True).encode()).hexdigest().upper()
    for row in projection.values():
        row['persistent_template'].update(qualification='source_owner_and_linkage_eligibility_requalified_not_compiled',
                                          source_contract=fingerprint)
    return {'records': projection, 'header': header, 'report': {
        'status': 'source_owner_and_linkage_eligibility_only', 'source_contract': fingerprint,
        'manifest': proof, 'public_types': len(projection), 'private_CSharp_types': 0,
        'reader_types': len(reader_plan['types']), 'measured_fields': plan['summary']['measured_fields'],
        'exact_dynamic_types': reader_plan['exact_dynamic_types'], 'linkage': linkage,
        'native_compile': 'not_run', 'managed_compile': 'not_run', 'runtime': 'not_run'}}
