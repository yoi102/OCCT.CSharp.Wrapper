"""Synchronous assignment to reviewed owning values returned by mutable reference."""
from pathlib import Path
import re

from .collection_iterators import declaration
from .model import read_json, sha256, platform_config
from .policy import bare, handle_target, references
from .scalar_references import assignments as reference_assignments
from .source import cmake_list


def source_contracts(index, discovery, config):
    if not config.get('value_reference_setters'):
        return {}
    headers = {row['include']: row for row in discovery['headers']}
    if 'NCollection_List.hxx' not in headers:
        return {}
    manifest = read_json(platform_config('value-references.json', config.get('rid', 'win-x64')))
    records = {row['qualified_name']: row for row in index['records']}
    for source in manifest['sources']:
        header = headers.get(source['header'])
        if not header or Path(source['file']).name != source['file']:
            raise ValueError('Writable value-reference ownership source absent')
        path = Path(header['path']).with_name(source['file'])
        if (path.is_symlink() or source['file'] not in cmake_list(path.parent / 'FILES.cmake', 'OCCT_' + header['package'] + '_FILES')
                or sha256(path) != source['sha256']):
            raise ValueError('Writable value-reference assignment source changed: ' + source['file'])
    qualified = {'NCollection_List': {'category': 'owned_list_element_copy_assignment', 'sources': manifest['sources']}}
    for name, expected in manifest['values'].items():
        record = records.get(name)
        if record is None:
            continue
        actual = {'fields': {row['name']: row['canonical_type'] for row in record['storage_fields']},
                  'methods': sorted((declaration(row) for row in record['methods']), key=lambda row: row['signature'])}
        if (actual != expected or not record['storage_complete'] or record['bases'] or record['storage_bases']
                or record['transient'] or not all(record[key] for key in ('traits_measured','copyable','copy_assignable','public_destructor','nothrow_destructible'))):
            raise ValueError('Writable value-reference storage or assignment trait changed: ' + name)
        qualified[name] = {'category': 'owned_location_map_copy_assignment', 'sources': manifest['sources']}
    return qualified


def qualify(binding, policy):
    method = binding.method
    spelling, value_type = method.result.strip(), bare(method.result)
    contracts = policy.config.get('qualified_value_reference_contracts', {})
    if (binding.reason or method.kind not in ('CXXMethodDecl', 'FunctionDecl')
            or not spelling.endswith('&') or '&&' in spelling or '*' in spelling
            or re.search(r'\b(?:const|volatile)\b', spelling) or not binding.copy_return
            or binding.result != value_type or any(getattr(binding, key) for key in (
                'buffer_view','argument_vector','semantic_adapter','transient_bridge','immutable_cstring',
                'exception_cstring','owned_cstring','stream_capture','stream_alias','stream_arguments','retained_cstring','fixed_array_arguments'))):
        return None
    proof = contracts.get(value_type)
    instance = policy.container(value_type)
    if instance and instance.family == 'NCollection_List':
        retained = references(instance.element, policy.config.get('retained_value_owners', {}))
        target = handle_target(instance.element)
        pending = [target] if target else []
        visited = set()
        while pending:
            current = pending.pop()
            if current in visited:
                continue
            visited.add(current)
            record = policy.records.get(current)
            if record:
                pending.extend(record.bases)
        if retained or 'TDF_Attribute' in visited:
            binding.value_reference_pending = {'native_value_type': value_type,
                'reason': 'parent-dependent elements require an authoritative receiver owner traversal after assignment'}
            return None
        proof = contracts.get('NCollection_List')
    if proof is None:
        return None
    return {'native_reference_type': spelling, 'value_type': value_type, 'native_signature': method.signature,
            'native_symbol': method.native_symbol, 'assignment_proof': proof,
            'operation': 'reacquire_original_mutable_reference_once_and_copy_assign_in_same_action',
            'pointer_exposure': False}


def assignments(bindings, rid='win-x64', enums=(), reserved_names=()):
    return reference_assignments(bindings, rid, enums, reserved_names, contract_attribute='value_reference')
