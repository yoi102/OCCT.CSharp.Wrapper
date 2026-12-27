"""Typed storage mappings for original allocator Allocate/AllocateOptimal/Free."""
from pathlib import Path
from .model import Parameter, read_json, platform_config
from .member_evidence import member, tag


def qualify(policy, config):
    if not config.get('allocator_pointer_apis') or not getattr(policy, 'allocator_lease_types', set()):
        return []
    recipe = read_json(platform_config('allocator-operations.json', config.get('rid', 'win-x64')))
    if config['rid'] != recipe['rid']:
        raise ValueError('Allocator pointer ABI requires the frozen RID')
    if {row['type'] for row in recipe['types']} != policy.allocator_lease_types:
        raise ValueError('Allocator operations differ from the complete reviewed storage family')
    result = []
    for row in recipe['types']:
        record = policy.records[row['type']]
        methods = {}
        for rule in row['methods']:
            actual = [method for method in policy.visible_methods(record) if method.name == rule['name']]
            if len(actual) != 1:
                raise ValueError('Allocator original operation is absent/ambiguous: '+row['type']+'::'+rule['name'])
            method = actual[0]
            observed = {key: getattr(method, key) for key in ('name', 'kind', 'signature', 'native_symbol', 'result',
                        'access', 'static', 'const', 'virtual_method', 'deleted', 'template', 'variadic')}
            observed['parameters'] = [parameter.type for parameter in method.parameters]
            if observed != rule or method.linkage not in ('visible_definition', 'virtual_dispatch', 'installed_export'):
                raise ValueError('Allocator original operation needs review: '+method.signature)
            methods[rule['name']] = method
        if set(methods) != {'Allocate', 'AllocateOptimal', 'Free'}:
            raise ValueError('Allocator allocation requires its actual matching Free operation')
        result.append({'record': record, 'methods': methods})
    return result


def public_name(record):
    from .emit import identifier
    return identifier(record.qualified_name)+'MemoryOperations'


def emit(contract, support):
    from .emit import identifier
    record, methods = contract['record'], contract['methods']
    native, public = record.qualified_name, public_name(record)
    utility = 'OCCT_AllocatorOperations_'+identifier(native)
    lines = [f'%rename({public}) {utility};', f'%typemap(csclassmodifiers) {utility} "public static class";',
             *[f'%typemap({kind}) {utility} "";' for kind in ('csbody', 'csinterfaces', 'csdispose', 'csdisposing')]]
    bodies = []
    for name, method in methods.items():
        parameters = [Parameter('allocator', 'const OCCTBinding::AllocatorLease&')]
        if name == 'Free':
            result = 'void'
            parameters += [Parameter('storage', 'const OCCTBinding::RawStorage&')]
            body = f'OCCTBinding::DirectAllocatorOperations<{native}>::Free(storage, allocator);'
        else:
            result = 'OCCTBinding::RawStorage'
            parameters += [Parameter('bytes', 'unsigned long long')]
            body = f'return OCCTBinding::DirectAllocatorOperations<{native}>::{name}(static_cast<std::size_t>(bytes), allocator);'
        row = member(record.module, native, public, method.signature, 'allocator_typed_storage')
        row.update(native_symbol=method.native_symbol, original_virtual_dispatch=True,
                   allocator_protocol='retained_exact_allocator_lease_transfer',
                   storage_semantics='unconstructed_bytes_no_object_or_address',
                   release_policy='same_allocator_full_owned_root_virtual_Free')
        if native == 'NCollection_AccAllocator' and name != 'Free':
            row['native_domain_guard'] = 'reject_zero_extent_whose_original_Free_cannot_pair'
        lines += tag(row, utility+'::'+name, parameters, result)
        bodies.append('  static '+result+' '+name+'('+', '.join(p.type+' '+p.name for p in parameters)+') { '+body+' }')
        support.append(row)
    return [*lines, '%inline %{', 'class '+utility+' {', 'public:', *bodies, '};', '%}']
