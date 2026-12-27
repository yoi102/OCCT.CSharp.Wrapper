"""Batch map OCCT's original allocation macros to address-free byte storage.

This category never constructs/deletes a T object. Allocation slots retain their
original identities, including inherited receivers, and have separate generated
actions. Custom operators cannot qualify merely by sharing a signature.
"""
from pathlib import Path

from .model import Parameter, REVIEWED_64BIT_RIDS, sha256
from .member_evidence import member, tag


HEADER_SHA256 = 'C4EDBBBB740A167EDDBC49F455F3B86CB5FEE733BAB557D4F0FD4825ECF8DE67'
# Original physical AST ranges in the frozen Standard_DefineAlloc.hxx, with the
# end token included. These are source contracts, never C++ declaration parsing.
ROLES = {
    'AllocateRaw': ('operator new', ('unsigned long long',), 'void*', 3194, 3498,
                    'FE75824A1C8248EEFC9D3206F636576B6664387D26E4D9F90E9C6B13BBCF3A67'),
    'ReleaseRaw': ('operator delete', ('void*',), 'void', 3598, 3902,
                   '6872A74060ADD96B866045867A3CFB465E6718648265124BF475892D37ED4143'),
    'AllocateRawArray': ('operator new[]', ('unsigned long long',), 'void*', 1080, 1384,
                         '3B7CE692CC22D0EE803443313120E295C2F60BADC19C212AA12EEB4D59C9DCD7'),
    'ReleaseRawArray': ('operator delete[]', ('void*',), 'void', 1484, 1788,
                        '02CC8F981BD3B767F7AC0DE4280B7F4F082F27B1596FD8DB4384B7F3AB16607D'),
    'PlaceRaw': ('operator new', ('unsigned long long', 'void*'), 'void*', 2560, 2864,
                 'FE75DB26102CE4519EA64467A3FF712F263967C1624CF4B5EB2C8F20D8B002BC'),
    'ReleasePlacedRaw': ('operator delete', ('void*', 'void*'), 'void', 2964, 3010,
                         '37CE1B67942EE8C69F6F175E9D26EB86AE1033EAD926351235F67A4CE50EEC7F'),
}
# size_t as Clang spells it in these declarations: LLP64 win-x64, LP64 linux-x64.
# ROLES keep the reviewed win-x64 spelling; qualify() substitutes the RID's own.
SIZE_T = {'win-x64': 'unsigned long long', 'linux-x64': 'unsigned long'}


def rid_roles(roles, rid):
    size = SIZE_T[rid]
    return {name: (rule[0], tuple(size if kind == 'unsigned long long' else kind for kind in rule[1]), *rule[2:])
            for name, rule in roles.items()}


PAIRS = (('AllocateRaw', 'ReleaseRaw'), ('AllocateRawArray', 'ReleaseRawArray'), ('PlaceRaw', 'ReleasePlacedRaw'))
ALLOCATOR_HEADER_SHA256 = 'C74FA4624723646574D22B4FCFB60C5BD38D72023B88ADCB80E1FE11D6AEF75F'
ALLOCATOR_ROLES = {
    'AllocateRawWithAllocator': ('operator new', ('unsigned long long', 'const opencascade::handle<NCollection_BaseAllocator> &'),
        'void*', 1016, 1320, 'C1B94FAE6157F69D7B6B391A6914B97A467C85AC90DED4DDD5E9D763CE875E7A'),
    'ReleaseRawWithAllocator': ('operator delete', ('void*', 'const opencascade::handle<NCollection_BaseAllocator> &'),
        'void', 1420, 1825, '1B18DCBA9A84F3E8923538974F01504EDD5E91329448E9A9B07998EE98BC345B'),
}


def compact(value):
    return ''.join(value.split())


def qualify(policy, discovery, config):
    if not config.get('raw_allocation_storage', False):
        return []
    if not any(method.allocation_origin for record in policy.records.values() for method in record.methods):
        return []  # Partial/old indexes cannot invent original macro evidence.
    if config['rid'] not in REVIEWED_64BIT_RIDS:
        raise ValueError('Raw allocation size_t ABI is only qualified for the reviewed 64-bit RIDs')
    headers = [h for h in discovery['headers'] if h['include'] == 'Standard_DefineAlloc.hxx']
    if len(headers) != 1 or headers[0]['sha256'] != HEADER_SHA256 or sha256(Path(headers[0]['path'])) != HEADER_SHA256:
        raise ValueError('Original allocation macro header needs review')
    verified_headers = set()
    allocator_enabled = bool(config.get('allocator_raw_storage') and getattr(policy, 'allocator_lease_types', set()))
    roles = rid_roles({**ROLES, **ALLOCATOR_ROLES} if allocator_enabled else ROLES, config['rid'])
    pairs = (*PAIRS, tuple(ALLOCATOR_ROLES)) if allocator_enabled else PAIRS
    result = []
    for record in policy.records.values():
        if record.template or record.nested and not record.nested_public:
            continue
        methods = policy.visible_methods(record) if record.transient else policy.declared_methods(record)
        selected = {}
        for method in methods:
            if method.name not in ('operator new', 'operator new[]', 'operator delete', 'operator delete[]'):
                continue
            origin = method.allocation_origin
            if origin is None:
                continue  # Old indexes and custom operators still need evidence.
            role = next((name for name, rule in roles.items() if method.name == rule[0]
                         and tuple(compact(p.type) for p in method.parameters) == tuple(compact(t) for t in rule[1])), None)
            if role is None:
                continue
            rule = roles[role]
            allocator_role = role in ALLOCATOR_ROLES
            header_hash = ALLOCATOR_HEADER_SHA256 if allocator_role else HEADER_SHA256
            header_name = 'NCollection_DefineAlloc.hxx' if allocator_role else 'Standard_DefineAlloc.hxx'
            # A matching macro family may still be private/deleted or hidden by
            # a derived declaration; visible_methods supplies the real lookup.
            if method.access != 'public' or method.deleted:
                continue
            points = origin.get('points', {})
            if (method.kind != 'CXXMethodDecl' or not method.static or method.const or method.template
                    or method.variadic or not method.native_symbol or not method.definition_available
                    or compact(method.result) != compact(rule[2]) or not origin.get('has_body')
                    or origin.get('header_sha256') != header_hash or origin.get('body_sha256') != rule[5]
                    or points.get('begin', {}).get('offset') != rule[3]
                    or points.get('end', {}).get('offset', -1) + points.get('end', {}).get('tokLen', 0) != rule[4]
                    or set(points) != {'name', 'begin', 'end'}
                    or any(p.get('file') != origin.get('header') for p in points.values())
                    or not rule[3] <= points['name'].get('offset', -1) < rule[4]):
                raise ValueError('Original allocation declaration/macro needs review: ' + method.signature)
            path = origin['header']
            if path not in verified_headers:
                if Path(path).name != header_name or sha256(Path(path)) != header_hash:
                    raise ValueError('Allocation AST physical header changed: ' + path)
                verified_headers.add(path)
            if allocator_role:
                source_headers = [h for h in discovery['headers'] if h['include'] == header_name]
                if len(source_headers) != 1 or source_headers[0]['sha256'] != header_hash or sha256(Path(source_headers[0]['path'])) != header_hash:
                    raise ValueError('Original allocator macro header changed')
            if role in selected:
                raise ValueError('Ambiguous allocation lookup: ' + record.qualified_name + ':' + role)
            selected[role] = method
        paired = {role: selected[role] for pair in pairs if all(name in selected for name in pair) for role in pair}
        if paired:
            result.append({'record': record, 'methods': paired})
    return result


def public_name(record):
    from .emit import identifier
    return identifier(record.qualified_name) + 'Allocation'


def emit(contract, support):
    from .emit import identifier
    record, methods = contract['record'], contract['methods']
    public = public_name(record)
    utility = 'OCCT_RawAllocation_' + identifier(record.qualified_name)
    lines = [f'%rename({public}) {utility};', f'%typemap(csclassmodifiers) {utility} "public static class";',
             *[f'%typemap({kind}) {utility} "";' for kind in ('csbody', 'csinterfaces', 'csdispose', 'csdisposing')]]
    bodies = []
    native = record.qualified_name
    provider = '"' + native + '"'
    for role, method in methods.items():
        result = 'void' if role.startswith('Release') else 'OCCTBinding::RawStorage'
        if role == 'AllocateRawWithAllocator':
            parameters = [Parameter('bytes', 'unsigned long long'), Parameter('allocator', 'const OCCTBinding::AllocatorLease&')]
            body = f'return OCCTBinding::StandardRawAllocation<{native}>::AllocateWithAllocator(static_cast<std::size_t>(bytes), allocator, {provider});'
        elif role == 'ReleaseRawWithAllocator':
            parameters = [Parameter('storage', 'const OCCTBinding::RawStorage&'), Parameter('allocator', 'const OCCTBinding::AllocatorLease&')]
            body = f'storage.ReleaseWithAllocator({provider}, allocator);'
        elif role in ('AllocateRaw', 'AllocateRawArray'):
            parameters = [Parameter('bytes', 'unsigned long long')]
            operation = 'AllocateArray' if role == 'AllocateRawArray' else 'Allocate'
            body = f'return OCCTBinding::StandardRawAllocation<{native}>::{operation}(static_cast<std::size_t>(bytes), {provider});'
        elif role == 'PlaceRaw':
            parameters = [Parameter('bytes', 'unsigned long long'), Parameter('parent', 'const OCCTBinding::RawStorage&'),
                          Parameter('offset', 'unsigned long long')]
            body = f'return OCCTBinding::StandardRawAllocation<{native}>::Place(static_cast<std::size_t>(bytes), parent, static_cast<std::size_t>(offset), {provider});'
            lines.append(f'OCCT_RAW_STORAGE_ALIAS_RESULT({utility}::PlaceRaw, parent)')
        else:
            parameters = [Parameter('storage', 'const OCCTBinding::RawStorage&')]
            kind = 'Array' if role == 'ReleaseRawArray' else 'Single'
            body = (f'storage.ReleasePlacement({provider});' if role == 'ReleasePlacedRaw' else
                    f'storage.ReleaseOwned({provider}, OCCTBinding::RawStorageKind::{kind});')
        row = member(record.module, native, public, method.signature, 'raw_storage_allocation')
        row.update(allocation_origin=method.allocation_origin, native_symbol=method.native_symbol,
                   native_operation=method.name, storage_semantics='unconstructed_bytes_no_object_or_address',
                   release_policy='paired_provider_and_kind_root_invalidation')
        if role in ALLOCATOR_ROLES:
            row.update(allocator_protocol='retained_exact_allocator_lease_transfer',
                       release_policy='paired_provider_allocator_identity_kind_root_invalidation')
        lines += tag(row, utility + '::' + role, parameters, result)
        declaration = ', '.join(p.type + ' ' + p.name for p in parameters)
        bodies.append(f'  static {result} {role}({declaration}) {{ {body} }}')
        support.append(row)
    lines += ['%inline %{', f'class {utility} {{', 'public:', *bodies, '};', '%}']
    return lines
