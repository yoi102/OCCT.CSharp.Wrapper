"""Raw pointers whose extent or lifetime C++ does not declare (D179, batch 4).

The user accepted that the caller is responsible for them ("放开，调用方负责"):

* a single-level numeric pointer parameter is a C# array. The runtime pins the
  blittable array for exactly one call and passes its first element, so nothing
  is copied and writes are visible. Null passes a null pointer. The array must be
  as long as the OCCT function expects; nothing here can check that.
* where the address could outlive the call (a constructor, a receiver or writable
  argument that stores any pointer, or a pointer result that may point into the
  argument), the parameter is a ``nint`` instead, so that the caller pins memory
  deliberately and keeps it alive.
* ``void *``, pointers to types without an approved proxy, multi-level pointers
  and function pointers are ``nint`` addresses; ``T *&`` is ``ref nint``.
* a pointer result and a pointer field are read as ``nint``. The wrapper never
  dereferences it, never owns it and never creates a proxy from it.

A wrong address, length or lifetime is undefined behavior, as in C++. Pointers to
approved value types and reference-counted objects are not part of this rule: they
keep their own typed mappings (nullable proxy, Handle) or stay pending.
"""
import fnmatch
import re

ADDRESS = 'OCCTBinding::NativeAddress'
POLICY = 'caller_owned_extent_and_lifetime_D179'
RAW_REASON = 'raw pointer is not approved'
FUNCTION_REASON = 'function pointer, array extent, or variadic type is not approved'
# C++ element -> array type of generator/interfaces/common/RawPointers.i.
ELEMENTS = {
    'double': 'DoubleArray', 'Standard_Real': 'DoubleArray', 'float': 'SingleArray', 'Standard_ShortReal': 'SingleArray',
    'int': 'Int32Elements', 'Standard_Integer': 'Int32Elements', 'int32_t': 'Int32Elements', 'std::int32_t': 'Int32Elements',
    'unsigned int': 'UInt32Elements', 'unsigned': 'UInt32Elements', 'uint32_t': 'UInt32Elements',
    'std::uint32_t': 'UInt32Elements', 'char32_t': 'UInt32Elements',
    'short': 'Int16Elements', 'int16_t': 'Int16Elements', 'std::int16_t': 'Int16Elements',
    'unsigned short': 'UInt16Elements', 'uint16_t': 'UInt16Elements', 'std::uint16_t': 'UInt16Elements', 'char16_t': 'UInt16Elements',
    'long long': 'Int64Elements', 'int64_t': 'Int64Elements', 'std::int64_t': 'Int64Elements', 'intptr_t': 'Int64Elements',
    'unsigned long long': 'UInt64Elements', 'uint64_t': 'UInt64Elements', 'std::uint64_t': 'UInt64Elements',
    'size_t': 'UInt64Elements', 'std::size_t': 'UInt64Elements',
    'signed char': 'SByteElements', 'int8_t': 'SByteElements', 'std::int8_t': 'SByteElements',
    'unsigned char': 'ByteElements', 'uint8_t': 'ByteElements', 'std::uint8_t': 'ByteElements', 'char': 'ByteElements',
}
MANAGED = {
    'OCCTBinding::DoubleArray': 'double[]', 'OCCTBinding::SingleArray': 'float[]', 'OCCTBinding::Int32Elements': 'int[]',
    'OCCTBinding::UInt32Elements': 'uint[]', 'OCCTBinding::Int16Elements': 'short[]', 'OCCTBinding::UInt16Elements': 'ushort[]',
    'OCCTBinding::Int64Elements': 'long[]', 'OCCTBinding::UInt64Elements': 'ulong[]', 'OCCTBinding::SByteElements': 'sbyte[]',
    'OCCTBinding::ByteElements': 'byte[]',
}
TYPES = {ADDRESS, *MANAGED}
FUNCTION = re.compile(r'([^()]+)\(\*\s*(?:const)?\)\(([^()]*)\)(\s*noexcept)?')


def managed(spelling):
    """The C# parameter type of one of this rule's bridge types, or None."""
    from .policy import bare
    value = bare(spelling)
    if value == ADDRESS:
        return ('ref ' if '&' in spelling else '') + 'nint'
    return MANAGED.get(value)


def shape(spelling):
    """('pointer'|'reference'|'function', pointer type to cast to, pointee), or None."""
    value = spelling.strip()
    if 'volatile' in value or '...' in value or '&&' in value:
        return None
    function = FUNCTION.fullmatch(value)
    if function:
        return 'function', f'{function.group(1).strip()} (*)({function.group(2)})' + (function.group(3) or ''), None
    if any(mark in value for mark in '()['):
        return None
    reference = value.endswith('&')
    if reference:
        value = value[:-1].strip()
    constant = bool(re.search(r'\*\s*const$', value))
    if constant:
        value = value[:-len('const')].strip()
    if not value.endswith('*'):
        return None  # A pointer only inside template arguments is not a pointer.
    pointee = value[:-1].strip()
    return ('reference' if reference and not constant else 'pointer'), value, pointee


def _approved_class(policy, pointee):
    """A pointee with its own proxy: such pointers have (or await) a typed mapping."""
    from .auto_borrowed_transients import Storage, plain_value
    name = Storage.clean(re.sub(r'\s*const$', '', pointee))
    if plain_value(policy, name) and not any(fnmatch.fnmatchcase(name, pattern) for pattern in policy.config.get('single_object_types', ())):
        return False  # An array of numeric values is caller-owned memory, not a proxy; OCCT points to one object of the named types (D189).
    record = policy.records.get(name)
    if record is not None:
        return name not in policy.excluded_types
    return policy.container(name) is not None


def _keeps_no_address(policy, name, active=()):
    """True only when the complete storage closure holds no pointer or reference at all."""
    from .auto_borrowed_transients import HANDLE, Storage
    storage = getattr(policy, '_auto_storage', None) or Storage(policy)
    policy._auto_storage = storage
    name = storage.clean(name)
    if name in active or HANDLE.match(name) or storage.scalar(name):
        return True
    record = policy.records.get(name)
    if '<' in name and record is None:
        arguments = name[name.index('<') + 1:name.rindex('>')]
        return not re.search(r'[*&]', arguments) and all(
            _keeps_no_address(policy, token, (*active, name))
            for token in re.findall(r'[A-Za-z_][\w:]*', arguments) if token in policy.records)
    if record is None or not record.storage_complete or record.template:
        return False
    for base in record.storage_bases or record.bases:
        if not _keeps_no_address(policy, base, (*active, name)):
            return False
    for field in record.storage_fields:
        if field.static:
            continue
        spelling = storage.clean(field.canonical_type or field.type)
        if '(' in spelling:
            continue
        spelling = spelling.split('[')[0].strip()
        if spelling.endswith(('*', '&')) or spelling == 'Standard_Address' or not _keeps_no_address(policy, spelling, (*active, name)):
            return False
    return True


def _call_scoped(policy, record, method):
    """Whether no argument address can reasonably outlive the call."""
    from .auto_borrowed_transients import Storage, _reference_target
    if method.kind == 'CXXConstructorDecl' or '*' in method.result:
        return False
    writable = [] if record is None or method.static else [record.qualified_name]
    for parameter in method.parameters:
        target = _reference_target(parameter.type)
        if target and not target[1]:
            writable.append(target[0])
    return all(_keeps_no_address(policy, Storage.clean(name)) for name in writable)


def _qualified(policy, record, method, native, pointee):
    """An unindexed nested pointee (Message_ProgressScope::NullString) is printed without its
    class; the mangled symbol tells a nested type from a global one."""
    name = re.sub(r'\bconst\b', '', pointee).strip()
    symbol = method.native_symbol or ''
    if record is None or not re.fullmatch(r'[A-Za-z_]\w*', name) or name in ('void', 'bool', 'char', 'wchar_t', 'long'):
        return native
    if name in policy.records or name in policy.enums:
        return native  # An indexed global name; a template argument of the owner mangles like a nested one.
    if symbol.startswith('?'):
        nested = name + '@' in symbol and name + '@@' not in symbol
    else:
        nested = bool(re.search(r'(?:N\w*|S\w*_)' + str(len(name)) + name + 'E', symbol)) and not re.search(r'[PK]' + str(len(name)) + name, symbol)
    return re.sub(r'\b' + name + r'\b', record.qualified_name + '::' + name, native) if nested else native


def qualify(policy, record, method, parameter, reason):
    """The mapping of one pointer parameter, or None when this rule does not apply."""
    opaque = policy.config.get('auto_opaque_references')
    if not policy.config.get('auto_raw_pointers') or reason not in (RAW_REASON, FUNCTION_REASON) and not (
            opaque and reason.startswith(OPAQUE_REASONS) or policy.config.get('auto_opaque_values') and reason.startswith(VALUE_REASONS)):
        return None
    found = shape(parameter.type)
    if opaque:
        mapping = _opaque_parameter(policy, record, method, parameter, reason, found)
        if mapping is not None:
            return mapping
    if found is None or reason not in (RAW_REASON, FUNCTION_REASON):
        return None
    kind, native, pointee = found
    if kind == 'function':
        return {'kind': kind, 'native_type': native, 'mapped_type': ADDRESS}
    if kind == 'reference':
        return {'kind': kind, 'native_type': native, 'mapped_type': ADDRESS + ' &'}
    if _approved_class(policy, pointee):
        return None
    element = ELEMENTS.get(re.sub(r'^const\s+|\s+const$', '', pointee).strip())
    if element and _call_scoped(policy, record, method):
        return {'kind': 'array', 'native_type': native, 'mapped_type': 'OCCTBinding::' + element}
    return {'kind': 'address', 'native_type': _qualified(policy, record, method, native, pointee), 'mapped_type': ADDRESS}


# Reasons of a reference to a type without a usable proxy, and of a pointer to one that has a proxy.
OPAQUE_REASONS = ('type is not present in the indexed/approved surface: ', 'type is excluded: ', RAW_REASON, FUNCTION_REASON,
                  'Handle target is absent', 'map ', 'std value ', 'custom native hasher', 'no approved native default hash',
                  'external inheritance base', 'inheritance view has', 'value pointer may be retained')
OPAQUE_KINDS = {'object', 'object_slot', 'transient_object', 'down_cast', 'object_reference', 'opaque_value', 'initializer_list', 'null_handle'}
# A C++ value no other rule maps, owned by its own proxy (native/common/MemoryStreams.hxx).
OBJECT = 'OCCTBinding::NativeObject'
VALUE_REASONS = ('type is not present in the indexed/approved surface: ', 'rvalue reference has no ownership-transfer rule',
                 'UTF-16 string may be retained')
ARRAY = re.compile(r'([^()]+)\((\*|&)\s*(?:const)?\)((?:\[\d*\])+)')


# `void *`, and a constant reference to one: spelled so in a template instance, or through one of HLRBRep's typedefs.
VOID_POINTER = re.compile(r'void ?\*(?: ?const)?|void ?\* ?const ?&|const HLRBRep_(?:Curve|Surface)Ptr ?&')


def typed_address(policy, method, parameter):
    """The reviewed class behind a `void *` parameter (config `typed_void_pointers`), or None.

    A rule names one signature (D187), or a class: then it covers the parameters of that name in all its
    methods (D189, the HLRBRep_CurvePtr and HLRBRep_SurfacePtr families)."""
    rules = policy.config.get('typed_void_pointers') or {}
    owner = method.signature.split('(', 1)[0].rpartition('::')[0]
    rule = next((key for key in (method.signature, owner) if parameter.name in rules.get(key, {})), None)
    if rule is None:
        return None
    typed = rules[rule][parameter.name]
    if not VOID_POINTER.fullmatch(parameter.type.strip()) or not _approved_class(policy, typed):
        raise ValueError(f'Typed void pointer rule does not match an approved class: {method.signature} {parameter.name}')
    policy.__dict__.setdefault('typed_void_pointers_used', set()).add((rule, parameter.name))
    return typed


def unused_typed_addresses(policy) -> list[str]:
    """Rules of `typed_void_pointers` no binding used; generation fails on them. A rule of a class
    outside this index (a partial index in tests, a module this RID does not build) is not checked."""
    used = policy.__dict__.get('typed_void_pointers_used', set())
    return sorted(f'{signature} {name}' for signature, names in (policy.config.get('typed_void_pointers') or {}).items()
                  for name in names if (signature, name) not in used
                  and (signature.split('(', 1)[0].rpartition('::')[0] if '(' in signature else signature) in policy.records)


def _object_array_rule(policy, method, parameter) -> str | None:
    """Matching config key in `object_array_pointers`, or None (pure, no side effects)."""
    rules = policy.config.get('object_array_pointers') or {}
    qualified = method.signature.split('(', 1)[0]
    return next((key for key in (method.signature, qualified) if parameter.name in rules.get(key, ())), None)


def is_object_array_pointer(policy, method, parameter) -> bool:
    """D193 (FULL-05 #4): an object pointer parameter that OCCT indexes as an array (e.g. ChFi3d_EdgeState
    reads 3 TopoDS_Edge elements; BRepGraph_LayerDeferred::RegisterDeferredRepresentations* reads an array
    of Representation structs). Passing a single C# proxy would read out of bounds, so map to NativeAddress."""
    rule = _object_array_rule(policy, method, parameter)
    if rule is None:
        return False
    policy.__dict__.setdefault('object_array_pointers_used', set()).add((rule, parameter.name))
    return True


def unused_object_array_pointers(policy) -> list[str]:
    """Rules of `object_array_pointers` no binding used when their owner exists and is linkable in this index."""
    used = policy.__dict__.get('object_array_pointers_used', set())
    unused = []
    for key, names in (policy.config.get('object_array_pointers') or {}).items():
        head = key.split('(', 1)[0]
        owner = head.rpartition('::')[0]
        if owner:
            if owner not in policy.records or owner in policy.excluded_types:
                continue
        else:
            # Free function (e.g. ::ChFi3d_EdgeState, Linux-only): check only if linkable in scopes.
            def _present_method(m):
                sig = m['signature'] if isinstance(m, dict) else m.signature
                linkage = m.get('linkage') if isinstance(m, dict) else m.linkage
                return sig.split('(', 1)[0] == head and linkage != 'missing_native_definition'
            present = any(
                any(_present_method(m) for m in scope.get('methods', ()))
                for scope in getattr(policy, '_scopes_checked', ())
            )
            if not present:
                continue
        for name in names:
            if (key, name) not in used:
                unused.append(f'{key} {name}')
    return sorted(unused)


def _opaque_parameter(policy, record, method, parameter, reason, found):
    """D179 batch 6 ("放开，调用方负责"): the remaining pointer and reference arguments.

    A pointer to a class with a proxy is that proxy or null; where the receiver could keep the
    address, its proxy depends on the argument's. A reference to a type without a proxy, and an
    array, are caller-owned addresses (a null address is undefined behavior for a reference)."""
    from .policy import bare, handle_target
    spelling = parameter.type.strip()
    typed = typed_address(policy, method, parameter)
    if typed:
        # D187: an address the callee only ever casts to one class (DrawFairCurve_Batten keeps its
        # FairCurve_Batten as void *) is that class's proxy, kept by the receiver like any pointer.
        found = ('pointer', typed + ' *', typed)
        if not method.static and re.fullmatch(r'void ?\* ?const ?&', spelling):
            # D189: a template instance over `void *` may keep the address of the pointer itself (Extrema_GFuncExtPC).
            return {'kind': 'object_slot', 'native_type': found[1], 'mapped_type': found[1], 'retained': True}
    array = ARRAY.fullmatch(spelling)
    if array:
        pointer = f'{array.group(1).strip()} (*){array.group(3)}'
        return {'kind': 'address' if array.group(2) == '*' else 'object_reference', 'native_type': pointer, 'mapped_type': ADDRESS}
    function = (re.fullmatch(r'([^()]+)\(\*\s*(const)?\s*&\)\(([^()]*)\)(\s*noexcept)?', spelling)
                or re.fullmatch(r'([^()]+)\(\*\s*(const)?\)\(([^()]*)\)(\s*noexcept)?\s*&', spelling))
    if function:
        native = f'{function.group(1).strip()} (*)({function.group(3)})' + (function.group(4) or '')
        return ({'kind': 'function', 'native_type': native, 'mapped_type': ADDRESS} if function.group(2) else
                {'kind': 'reference', 'native_type': native, 'mapped_type': ADDRESS + ' &'})
    if method.name == 'deallocate' and found and found[0] == 'pointer':
        return {'kind': 'address', 'native_type': found[1], 'mapped_type': ADDRESS}  # Raw storage, never a proxy's object.
    if found and found[0] == 'pointer' and is_object_array_pointer(policy, method, parameter):
        return {'kind': 'address', 'native_type': found[1], 'mapped_type': ADDRESS}  # Object array pointer, never a single proxy (D193).
    if found and found[0] == 'pointer' and found[1].count('*') == 1 and _approved_class(policy, found[2]):
        name = re.sub(r'\s*\bconst\b\s*', ' ', found[2]).strip()
        target = policy.records.get(name)
        if name in policy.config.get('retained_value_owners', {}):
            return None
        kept = record is not None and (record.qualified_name not in policy.borrowing_types if method.kind == 'CXXConstructorDecl'
                                       else not method.static)
        if target is not None and target.transient:
            return {'kind': 'transient_object', 'native_type': found[1], 'retained': kept,
                    'mapped_type': 'const opencascade::handle<' + name + '> &'}
        return {'kind': 'object', 'native_type': found[1], 'mapped_type': found[1], 'retained': kept}
    if policy.config.get('auto_opaque_values'):
        if reason.startswith('UTF-16 string may be retained') and found and found[0] == 'pointer':
            return {'kind': 'address', 'native_type': found[1], 'mapped_type': ADDRESS}
        if spelling == 'std::initializer_list<double>':
            return {'kind': 'initializer_list', 'native_type': 'double', 'mapped_type': 'const NCollection_Array1<double> &'}
        target = handle_target(spelling) if spelling.endswith('&&') else None
        if target and (target not in policy.records or target in policy.excluded_types):
            return {'kind': 'down_cast', 'native_type': 'opencascade::handle<' + target + '>',
                    'mapped_type': 'const opencascade::handle<Standard_Transient> &'}
        if target and not policy.records[target].transient:
            # A class no Handle can refer to (an exception): only the null Handle exists.
            return {'kind': 'null_handle', 'native_type': 'opencascade::handle<' + target + '>',
                    'mapped_type': 'const opencascade::handle<Standard_Transient> &'}
        if reason.startswith(VALUE_REASONS[0]) and not found and '(' not in spelling and not spelling.endswith(('&', '*')):
            # By value: the address of such an object, or an enumeration's number.
            native = re.sub(r'^(?:const|typename)\s+', '', re.sub(r'^const\s+', '', spelling))
            # libstdc++ spells std::ios_base's flag types by their implementation enums, without the namespace.
            native = 'std::' + native if re.fullmatch(r'_Ios_\w+', native) else native
            return {'kind': 'opaque_value', 'native_type': native, 'mapped_type': ADDRESS}
    if found or not spelling.endswith('&') or spelling.endswith('&&') or '(' in spelling or 'volatile' in spelling:
        return None
    native = spelling[:-1].strip()
    scope = bare(native).rpartition('::')[0]
    if scope in policy.records and bare(native) not in policy.records and bare(native) not in policy.enums:
        return None  # A member class outside the index is not public and cannot be named.
    if reason.startswith('Handle target is absent'):
        target = handle_target(native)
        if not target or not native.startswith('const ') or '*' in native:
            return {'kind': 'object_reference', 'native_type': native + ' *', 'mapped_type': ADDRESS}
        return {'kind': 'down_cast', 'native_type': 'opencascade::handle<' + target + '>',
                'mapped_type': 'const opencascade::handle<Standard_Transient> &'}
    return {'kind': 'object_reference', 'native_type': _qualified(policy, record, method, native, native) + ' *', 'mapped_type': ADDRESS}


MEMBER_RESULT = 'return OCCTBinding::HandleOfMember(std::addressof({call}));'


def opaque_result(policy, method, reason):
    """(result type, statement over {call}) for a result no other rule maps, or None.

    A Handle of a type without a proxy is returned as its Standard_Transient base; a returned
    reference-counted object becomes a Handle (a counter of zero means it is not managed by any
    Handle: it is kept by one more reference, and the proxy is a view of the receiver's, D189); any other unmapped reference or function is an address."""
    from .policy import FUNCTION_ADDRESS, FUNCTION_POINTER, bare, handle_target
    spelling = method.result.strip()
    value = bare(spelling)
    if reason == 'raw Standard_Transient object; use its owning Handle proxy':
        target = policy.records.get(value)
        if target is None or '*' in spelling or '&&' in spelling:
            return None
        handle = 'opencascade::handle<' + value + '>'
        if spelling.endswith('&'):
            return handle, MEMBER_RESULT
        return None if target.abstract or target.allocation_reason else (handle, f'return {handle}(new {value}({{call}}));')
    if reason.startswith('Handle target is absent'):
        target = handle_target(spelling)
        record = policy.records.get(target)
        if not target or '*' in target or record is not None and not record.transient:
            return None
        return 'opencascade::handle<Standard_Transient>', 'return opencascade::handle<Standard_Transient>({call});'
    if reason == FUNCTION_REASON and FUNCTION_POINTER.fullmatch(spelling):
        return FUNCTION_ADDRESS, 'return reinterpret_cast<' + FUNCTION_ADDRESS + '>({call});'
    array = ARRAY.fullmatch(spelling)
    if policy.config.get('auto_opaque_values'):
        if array and array.group(2) == '&':
            return ADDRESS, 'return OCCTBinding::ToAddress(std::addressof({call}));'
        if ((reason.startswith('type is not present in the indexed/approved surface: ') or reason == RAW_REASON) and not spelling.endswith(('&', '*')) and method.kind != 'FieldRead'
                and '(' not in spelling and policy.config.get('native_memory_streams')):
            if spelling.startswith('vtkSmartPointer<'):
                # Its own accessors need the complete class; the base's do not.
                return OBJECT, ('auto OCCT_value = {call}; const auto OCCT_target = OCCTBinding::ToAddress('
                                'static_cast<const vtkSmartPointerBase&>(OCCT_value).GetPointer()); '
                                'return OCCTBinding::NativeObject::OwnPointing(std::move(OCCT_value), OCCT_target);')
            return OBJECT, 'return OCCTBinding::NativeObject::Own({call});'
    if reason.startswith(OPAQUE_REASONS) and spelling.endswith('&') and not spelling.endswith('&&'):
        return ADDRESS, 'return OCCTBinding::ToAddress(std::addressof({call}));'
    return None


def result(policy, method):
    """Whether a pointer result is read as an address."""
    if not policy.config.get('auto_raw_pointers') or method.kind == 'CXXConstructorDecl':
        return False
    found = shape(method.result)
    return found is not None and found[0] in ('pointer', 'reference')


def field(policy, spelling):
    found = shape(spelling) if policy.config.get('auto_raw_pointers') else None
    return found is not None and found[0] == 'pointer' and '&' not in spelling


def argument(mapping, name):
    """The native argument expression for a mapped parameter."""
    kind, native = mapping['kind'], mapping['native_type']
    if kind == 'array':
        return f'reinterpret_cast<{native}>({name}.data)'
    if kind == 'reference':
        return f'OCCTBinding::AddressReference<{native}>({name}).Pointer()'
    if kind == 'object':
        return name
    if kind == 'object_slot':
        return f'OCCTBinding::PointerSlot({name})'
    if kind == 'transient_object':
        return f'{name}.get()'
    if kind == 'opaque_value':
        return f'OCCTBinding::FromAddress<{native}>({name})'
    if kind == 'null_handle':
        return f'OCCTBinding::NullHandle<{native}>({name}.IsNull())'
    if kind == 'initializer_list':
        return f'OCCTBinding::InitializerList<{native}>({name})'
    if kind == 'down_cast':
        return f'{native}::DownCast({name})'
    if kind == 'object_reference':
        return f'*reinterpret_cast<{native}>({name})'
    if native == '__va_list_tag *':  # A System V va_list parameter; the tag type cannot be spelled.
        return f'*reinterpret_cast<__builtin_va_list *>({name})'
    return f'reinterpret_cast<{native}>({name})'


def call_arguments(binding, parameters):
    """Constructor arguments when no other argument mapping applies."""
    mapped = binding.raw_pointers or {}
    rvalues = binding.rvalue_copies or {}
    streams = {row['index']: '.Input()' if row['direction'] == 'input' else '.Output()'
               for row in (binding.stream_arguments or {}).get('parameters', [])}
    return ', '.join(parameter.name + streams[index] if index in streams else
                     argument(mapped[index], parameter.name) if index in mapped else
                     rvalue_argument(binding, index, parameter.name, constructor=True) if index in rvalues else
                     (binding.argument_expressions or {}).get(index, parameter.name)
                     for index, parameter in enumerate(parameters))


def rvalue_argument(binding, index, name, constructor=False):
    """T && arguments: a temporary copy, or the caller's own move-only object."""
    copied = binding.rvalue_copies[index]
    if name in (binding.moved or ()):
        return f'static_cast<{copied} &&>({name})'
    # 'unsigned int(x)' is no valid functional cast in standard C++ (MSVC accepts it).
    value = (f'static_cast<{copied}>' if ' ' in copied.split('<')[0] else copied) + '(' + name + ')'
    # new T(T(x)) elides the temporary and never calls the move constructor; an xvalue does.
    return f'static_cast<{copied} &&>({value})' if constructor else value
