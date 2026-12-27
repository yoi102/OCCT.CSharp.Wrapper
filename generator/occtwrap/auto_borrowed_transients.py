"""Automatic call-scoped borrowing of raw Standard_Transient reference parameters (D179).

A raw ``T &`` / ``const T &`` parameter of a reference-counted OCCT type is exposed
as its owning Handle proxy. The native wrapper copies the Handle into a local,
rejects null, and passes ``*local`` for exactly one original call, so the object
stays alive for the duration of the call even if the managed proxy is disposed
concurrently by the caller's own thread afterwards.

Admission is automatic but conservative about retention. Because the objects are
intrusively reference counted, a callee that keeps them through an
``opencascade::handle`` field is safe. The only escape that can dangle is raw
storage, so a parameter is admitted only when no object the call can write to
(the receiver, for non-static members and constructors, and every non-const
reference argument) has, anywhere in its complete storage closure, a raw
pointer, a reference, ``void *``/``Standard_Address``, or storage the index does
not fully describe. Those calls keep a distinct pending reason that names the
receiver-held Handle work they still need.

Residual risk, recorded in D179: out-of-line bodies are not read, so a callee can
still retain an address in global/static storage, and a virtual override in a
derived class could keep one in its own fields. Explicit reviewed contracts in
call-borrowed-transients.json take precedence over this rule.
"""
import re

RAW_TRANSIENT = 'raw Standard_Transient object; use its owning Handle proxy'
RETAINING = ('raw transient reference may be retained by raw pointer/reference storage of {owner}; '
             'needs a receiver-held Handle')
LIFETIME = 'auto_call_scoped_no_raw_storage_in_writable_objects'
HANDLE = re.compile(r'^(?:opencascade|occ)::handle<.+>$')
HANDLE_PART = re.compile(r'(?:opencascade|occ)::handle<[^<>]*(?:<[^<>]*>[^<>]*)*>')
SCALAR = re.compile(r'^(?:(?:unsigned|signed|short|long|int|char|bool|float|double|wchar_t|char16_t|char32_t|size_t|'
                    r'std::size_t|std::u?int\d+_t|u?int\d+_t|Standard_(?:Integer|Real|Boolean|ShortReal|Character|'
                    r'ExtCharacter|Byte|Size|Utf8Char|Utf8UChar|Utf16Char|Utf32Char|WideChar|Time|ThreadId))\s*)+$')


def _reference_target(spelling):
    """Return (target, const) for exactly ``T &`` or ``const T &``; anything else is None."""
    match = re.fullmatch(r'\s*(const\s+)?([A-Za-z_][\w:]*)\s*&\s*', spelling)
    return (match.group(2), bool(match.group(1))) if match else None


def _instance_reference_target(spelling):
    """Like _reference_target, also for a template instance (``const NCollection_Shared<X> &``,
    a canonical spelling of an alias); only for an argument the call borrows (D179 batch 8)."""
    match = re.fullmatch(r'\s*(const\s+)?([A-Za-z_][\w:]*<[^*&()]*>)\s*&\s*', spelling)
    return (match.group(2).strip(), bool(match.group(1))) if match else _reference_target(spelling)


STREAM = 'std::ios_base'
# Standard value types that can keep an address of the caller's without naming its type.
TYPE_ERASED = {'std::any', 'std::thread', 'std::jthread', 'std::exception_ptr'}


def template_arguments(value):
    """Top-level arguments of the first template argument list."""
    depth, start, result = 0, value.index('<') + 1, []
    for position in range(start, value.rindex('>')):
        character = value[position]
        if character in '<(':
            depth += 1
        elif character in '>)':
            depth -= 1
        elif character == ',' and depth == 0:
            result.append(value[start:position])
            start = position + 1
    return [*result, value[start:value.rindex('>')]]


class Storage:
    """Whether an object of a given type can hold the address of a transient, by its complete storage closure.

    Pointers/references to scalars and to OCCT's own container nodes cannot hold a
    transient address in a type-correct way; ``void *`` (``Standard_Address``),
    pointers/references to a transient or to an unknown type can, and a pointer to
    another record can when that record's own storage can (the callee may write
    through it). With a target, only a pointer whose pointee is the target, one of its
    bases or one of its derived classes can hold the address of that target; STREAM is
    the standard stream family.
    """

    def __init__(self, policy, target=None):
        self.policy, self.memo, self.target = policy, {}, target

    @classmethod
    def of(cls, policy, target):
        storages = policy.__dict__.setdefault('_auto_storages', {})
        if target not in storages:
            storages[target] = cls(policy, target)
        return storages[target]

    def holds(self, name, record):
        """Whether a ``name *`` can be the target's own address."""
        if self.target is None:
            return record.transient
        if self.target == STREAM:
            return False
        return _derives_from(self.policy, name, self.target) or _derives_from(self.policy, self.target, name)

    def raw(self, name, active=(), base=False):
        """Return the owner whose storage can hold a raw address, or None when it provably cannot.

        The bases of a receiver are part of the receiver, transient or not.
        """
        name = self.clean(name)
        if name in self.memo:
            return self.memo[name]
        if name in active:
            return None  # Recursion through a pointer cycle adds nothing new.
        if '<' in name and not HANDLE.match(name):
            result = name if self.template_raw(name, (*active, name)) else None
        elif HANDLE.match(name) or self.scalar(name):
            result = None
        elif name.startswith('std::') and name not in TYPE_ERASED and name not in self.policy.records:
            # std::mutex, std::locale: no caller address; a stream is only its own target.
            result = name if self.target in (None, STREAM) and 'stream' in name else None
        else:
            record = self.policy.records.get(name)
            if record is None or not record.storage_complete or record.template:
                result = name
            elif name == self.policy.config['type_policy']['transient_root']:
                result = None  # The counter only.
            elif record.transient and active and not base:
                return None  # Not a fact about the type as a receiver, so never memoized. Reached by value or through a pointer: a transient's own fields are checked as a receiver.
            else:
                result = None
                for parent in record.storage_bases or record.bases:
                    if self.raw(parent, (*active, name), base=True):
                        result = name
                        break
                if result is None:
                    for field in record.storage_fields:
                        if not field.static and self.field_raw(field.canonical_type or field.type, (*active, name)):
                            result = name
                            break
        self.memo[name] = result
        return result

    @staticmethod
    def clean(spelling):
        return re.sub(r'^(?:(?:const|volatile|mutable|struct|class|enum)\s+)+', '', spelling.strip()).strip()

    def scalar(self, value):
        return (bool(SCALAR.match(value)) or value in self.policy.enums or value in self.policy.excluded_enums
                or value in ('std::string', 'TCollection_AsciiString', 'TCollection_ExtendedString'))

    def pointee_raw(self, pointee, active):
        pointee = self.clean(re.sub(r'\s*(?:const|volatile)\s*$', '', pointee.strip()))
        if pointee in ('void', 'Standard_Address'):
            return True
        if self.scalar(pointee) or pointee.rstrip('*& ') != pointee and self.scalar(pointee.rstrip('*& ')):
            return False
        record = self.policy.records.get(pointee)
        if record is not None and self.holds(pointee, record):
            return True
        if record is not None and record.transient:
            return False  # Another object's own fields, as behind a Handle, are its own receiver check.
        return self.raw(pointee, active) is not None

    def template_raw(self, value, active):
        """Each template argument is stored as its own kind of value; an unindexed plain
        name (a hasher, an allocator tag) or a constant stores nothing of the caller's."""
        for argument in template_arguments(value):
            argument = self.clean(re.sub(r'\s*\bconst\s*$', '', argument.strip()))
            plain = re.fullmatch(r'[A-Za-z_][\w:]*', argument)
            if plain and (argument not in self.policy.records or self.policy.records[argument].template):
                continue
            if not plain and not re.search(r'[A-Za-z_]', argument):
                continue  # An integral constant.
            record = self.policy.records.get(argument)
            if record is not None and record.transient:
                continue
            if self.field_raw(argument, active):
                return True
        return False

    def field_raw(self, spelling, active):
        value = self.clean(spelling)
        if '(' in value:
            return False  # Function pointers cannot hold an object address.
        if '[' in value:
            return self.field_raw(value[:value.index('[')], active)
        if value.endswith(('*', '&')):
            return self.pointee_raw(value.rstrip('*& '), active) if value.count('*') + value.count('&') == 1 else True
        if value == 'Standard_Address':
            return True
        if HANDLE.match(value) or self.scalar(value):
            return False
        return self.raw(value, active) is not None


def receiver_holds(policy, record, method, owner):
    """Whether the only storage that can keep the argument is the receiver's own, whose
    proxy (or the proxy a constructor returns) then holds what it needs."""
    return bool(policy.config.get('auto_retained_arguments') and record is not None and not method.static
                and method.kind in ('CXXMethodDecl', 'CXXConstructorDecl') and owner == record.qualified_name
                and owner not in policy.config.get('retained_value_owners', {})
                and not getattr(record, 'support_kind', None))


def transient_pointer(policy, spelling):
    """(target, const) of ``T *``/``const T *`` for an approved reference-counted T, else None."""
    match = re.fullmatch(r'\s*(const\s+)?([A-Za-z_][\w:]*)\s*\*\s*(?:const\s*&?)?\s*', spelling)
    if not match or not policy.config.get('auto_raw_pointers'):
        return None
    record = policy.records.get(match.group(2))
    if record is None or not record.transient or match.group(2) in policy.excluded_types:
        return None
    return match.group(2), bool(match.group(1))


def qualify(policy, record, method):
    """Return a call-borrowed contract, a pending reason string, or None when the rule does not apply."""
    if not policy.config.get('auto_call_borrowed_transients'):
        return None
    borrowed = []
    for position, parameter in enumerate(method.parameters):
        pointer = transient_pointer(policy, parameter.type)
        if pointer is None and policy.type_reason(parameter.type, parameter=True) != RAW_TRANSIENT:
            continue
        shape = pointer or _instance_reference_target(parameter.type)
        if pointer and parameter.default is not None:
            continue  # The omitted form needs no Handle; the explicit one keeps its pointer reason.
        if shape is None or parameter.default is not None:
            return None
        target, constant = shape
        if (target not in policy.records or not policy.records[target].transient
                or target in policy.excluded_types):
            return None
        local = 'OCCT_callBorrowed_' + str(position)
        if any(p.name == local for p in method.parameters):
            return None
        borrowed.append({'index': position, 'name': parameter.name, 'native_type': parameter.type, 'target': target,
                         'mapped_type': 'const opencascade::handle<' + target + '> &', 'local': local,
                         'const': constant} | ({'pointer': True} if pointer else {}))
    if not borrowed:
        return None
    writable = []
    if record is not None and not method.static:
        writable.append(record.qualified_name)
    borrowed_indices = {row['index'] for row in borrowed}
    for position, parameter in enumerate(method.parameters):
        shape = _reference_target(parameter.type)
        if position in borrowed_indices or shape is None or shape[1]:
            continue
        if SCALAR.match(shape[0]) or shape[0] in policy.enums:
            continue
        writable.append(shape[0])
    if method.signature.startswith(policy.config['type_policy']['transient_root'] + '::operator='):
        writable = []  # The root has no state to copy; it keeps nothing of its argument.
    retained = []
    for target in sorted({row['target'] for row in borrowed}):
        for owner in writable:
            culprit = Storage.of(policy, target).raw(owner)
            if culprit and receiver_holds(policy, record, method, owner):
                retained += [row['name'] for row in borrowed if row['target'] == target]
            elif culprit:
                return RETAINING.format(owner=culprit)
    return ({'retained': sorted(set(retained))} if retained else {}) | {'type': record.qualified_name if record else None, 'module': record.module if record else None,
            'signature': method.signature, 'native_symbol': method.native_symbol, 'parameters': borrowed,
            'lifetime': LIFETIME, 'pin': 'independent_local_Handle_copy',
            'dispatch': 'original_reference_to_same_dynamic_object', 'sources': [],
            'writable_objects_checked': writable}


RETURN_PENDING = ('raw transient reference return may refer to {why} of {owner}; '
                  'wrapping it in a Handle could delete storage it does not own')
RETURN_POLICY = 'shared_Handle_of_returned_refcounted_object_D179'


def _embedded_transients(policy, storage, name, active=()):
    """Transient types stored by value (or statically) in the closure; None means unknown storage."""
    name = storage.clean(name)
    if name in active or '<' in name or HANDLE.match(name) or storage.scalar(name):
        return set()
    record = policy.records.get(name)
    if record is None:
        return None
    found = set()
    for base in record.storage_bases or record.bases:
        inner = _embedded_transients(policy, storage, base, (*active, name))
        if inner is None:
            return None
        found |= inner
    for field in record.storage_fields:
        spelling = storage.clean(field.canonical_type or field.type)
        if any(mark in spelling for mark in '*&(') or HANDLE.match(spelling):
            continue
        spelling = spelling.split('[')[0].strip()
        if '<' in spelling:
            for token in re.findall(r'[A-Za-z_][\w:]*', spelling[spelling.index('<') + 1:]):
                if token in policy.records and policy.records[token].transient:
                    found.add(token)
            # D189: a container's elements hold their own by-value members; those behind a Handle are not its storage.
            for token in set(re.findall(r'[A-Za-z_][\w:]*', HANDLE_PART.sub(' ', spelling[spelling.index('<') + 1:]))):
                element = policy.records.get(token)
                if element is not None and not element.transient and not storage.scalar(token):
                    found |= _embedded_transients(policy, storage, token, (*active, name)) or set()
            continue
        inner_record = policy.records.get(spelling)
        if inner_record is not None and inner_record.transient:
            found.add(spelling)
        elif inner_record is not None and not storage.scalar(spelling):
            inner = _embedded_transients(policy, storage, spelling, (*active, name))
            if inner is None:
                return None
            found |= inner
    return found


def _derives_from(policy, name, target, active=()):
    if name == target:
        return True
    record = policy.records.get(name)
    if record is None or name in active:
        return False
    return any(_derives_from(policy, base, target, (*active, name)) for base in record.bases)


def _embedded_transient(policy, storage, name, target=None):
    """Owner name when a by-value transient member could be the returned object, else None."""
    types = _embedded_transients(policy, storage, name)
    if types is None:
        return name
    if target is None:
        return name if types else None
    return name if any(_derives_from(policy, kind, target) for kind in types) else None


def qualify_return(policy, record, method):
    """Map a raw ``T &``/``const T &``/``T *``/``const T *`` result to a shared Handle, a pending reason, or None.

    The returned object must be an independently allocated, reference-counted object.
    A by-value (or static) transient member of the receiver closure would be deleted
    by the new Handle, so that stays pending; so do static and global results. A
    pointer kept in raw receiver storage addresses a Handle-managed object (D179), or
    the receiver's own allocation, which its destructor deletes: with
    auto_pinned_member_returns that result is pinned like a member unless it is reviewed
    as shared (``shared_results`` in kept-references.json, D189). A null pointer becomes
    a null Handle.
    """
    if not policy.config.get('auto_call_borrowed_transients'):
        return None
    shape = _reference_target(method.result)
    pointer = False
    if shape is None:
        match = re.fullmatch(r'\s*(const\s+)?([A-Za-z_][\w:]*)\s*\*\s*', method.result)
        if not match:
            return None
        shape, pointer = (match.group(2), bool(match.group(1))), True
    target, constant = shape
    if target not in policy.records or not policy.records[target].transient or target in policy.excluded_types:
        return None
    if record is None or method.static or method.kind != 'CXXMethodDecl':
        return RETURN_PENDING.format(why='static or global storage', owner=record.qualified_name if record else method.signature)
    storage = getattr(policy, '_auto_storage', None) or Storage(policy)
    policy._auto_storage = storage
    embedded = _embedded_transient(policy, storage, record.qualified_name, target)
    if embedded and not policy.config.get('auto_pinned_member_returns'):
        return RETURN_PENDING.format(why='a by-value transient member', owner=embedded)
    contract = {'target': target, 'const': constant, 'pointer': pointer, 'native_type': method.result,
                'result': 'opencascade::handle<' + target + '>', 'policy': RETURN_POLICY}
    itself = method.signature.startswith(policy.config['type_policy']['transient_root'] + '::')  # This() and operator= return *this.
    if embedded or not itself and policy.config.get('auto_pinned_member_returns') and Storage.of(policy, target).raw(record.qualified_name):
        # The object may be a by-value member, or one that the receiver allocated and will
        # delete: the managed Handle is a borrowed view of the receiver proxy, invalidated
        # before the receiver's native object goes away.
        contract.update(pinned='member' if embedded else 'storage', policy='pinned_member_Handle_registered_with_receiver_D179')
    return contract


def return_statement(contract, call):
    address = f'({call})' if contract.get('pointer') else f'&({call})'
    pointer = f'const_cast<{contract["target"]}*>({address})' if contract['const'] else address
    return f'return OCCTBinding::HandleOfMember<{contract["target"]}>({pointer});'


POINTER_PENDING = 'value pointer may be retained by object pointer storage of {owner}; needs a receiver-held copy'
COUNT_NAME = re.compile(r'(?:^|_|[a-z])(?:nb|Nb|NB|num|Num|count|Count|size|Size|len|Len|length|Length)', re.I)


def _object_pointer_free(policy, storage, name, active=()):
    """True only when the complete storage closure holds no pointer/reference to a class object."""
    name = storage.clean(name)
    if name in active or HANDLE.match(name) or storage.scalar(name):
        return True
    # An indexed instance is judged by its own storage, never by its arguments alone.
    if '<' in name and name not in policy.records:
        arguments = name[name.index('<') + 1:name.rindex('>')]
        if re.search(r'[*&]', arguments):
            pointees = re.findall(r'([A-Za-z_][\w:]*)\s*(?:const\s*)?[*&]', arguments)
            if any(not storage.scalar(p) for p in pointees):
                return False
        return all(_object_pointer_free(policy, storage, token, (*active, name))
                   for token in re.findall(r'[A-Za-z_][\w:]*', arguments) if token in policy.records)
    record = policy.records.get(name)
    if record is None or not record.storage_complete or record.template:
        return False
    for base in record.storage_bases or record.bases:
        if not _object_pointer_free(policy, storage, base, (*active, name)):
            return False
    for field in record.storage_fields:
        if field.static:
            continue
        spelling = storage.clean(field.canonical_type or field.type)
        if '(' in spelling:
            continue
        spelling = spelling.split('[')[0].strip()
        if spelling.endswith(('*', '&')):
            pointee = storage.clean(re.sub(r'\s*(?:const|volatile)\s*$', '', spelling.rstrip('*& ')))
            if not storage.scalar(pointee) or spelling.count('*') + spelling.count('&') > 1:
                return False
            continue
        if not _object_pointer_free(policy, storage, spelling, (*active, name)):
            return False
    return True


def plain_value(policy, spelling, active=()):
    """A value made of numbers only (gp_Pnt, gp_XYZ, Poly_Triangle, Vec3): its pointer is
    conventionally an array, and C++ erases the extent of an array parameter."""
    name = Storage.clean(re.sub(r'\s*\bconst\s*$', '', spelling.strip()))
    storage = getattr(policy, '_auto_storage', None) or Storage(policy)
    policy._auto_storage = storage
    if storage.scalar(name) and name not in ('std::string', 'TCollection_AsciiString', 'TCollection_ExtendedString'):
        return True
    record = policy.records.get(name)
    if record is None or record.transient or record.template or not record.storage_complete or record.abstract or name in active:
        return False
    parts = [*(record.storage_bases or record.bases),
             *(re.sub(r'\[[^\]]*\]', '', f.canonical_type or f.type) for f in record.storage_fields if not f.static)]
    return bool(parts) and all('*' not in part and '&' not in part and plain_value(policy, part, (*active, name)) for part in parts)


def qualify_value_pointers(policy, record, method):
    """Indexes of nullable ``T *``/``const T *`` value-object parameters, a pending reason, or None."""
    if not policy.config.get('auto_value_pointer_parameters'):
        return None
    if method.name == 'deallocate' and record is not None and record.qualified_name.startswith('NCollection_OccAllocator<'):
        return None  # Raw storage from allocate() is an address; a proxy owns a different object.
    from . import raw_pointers
    indexes = []
    for position, parameter in enumerate(method.parameters):
        spelling = parameter.type.strip()
        match = re.fullmatch(r'(const\s+)?(.+?)\s*\*\s*(?:const)?', spelling)
        if policy.type_reason(spelling, parameter=True) != 'raw pointer is not approved' or not match:
            continue
        if raw_pointers._object_array_rule(policy, method, parameter) is not None:
            continue  # Object array pointer (D193): never map to a single proxy; handled as NativeAddress.
        pointee = match.group(2).strip()
        if '*' in pointee or '&' in pointee or parameter.default not in (None, 'nullptr', 'NULL', '0', '0L'):
            return None
        if pointee in ('void', 'char', 'Standard_Address') or Storage.clean(pointee) in policy.enums:
            return None
        stripped = Storage(policy)
        if stripped.scalar(Storage.clean(pointee)):
            return None
        reference = ('const ' if match.group(1) else '') + pointee + ' &'
        if policy.type_reason(reference, parameter=True) is not None:
            return None
        target = policy.records.get(Storage.clean(pointee))
        if plain_value(policy, pointee):
            return None  # gp_Pnt theP[8] decays to gp_Pnt *: one proxy is not an array.
        if target is not None and target.transient:
            return None  # Transient pointers keep the Handle rule, not value-pointer passing.
        indexes.append(position)
    if not indexes:
        return None
    if any(COUNT_NAME.search(p.name or '') and re.fullmatch(r'(?:const\s+)?(?:int|unsigned|size_t|std::size_t|long|long long|unsigned int)',
                                                              p.type.strip()) for p in method.parameters):
        return None  # A count argument suggests the pointer addresses an array.
    storage = getattr(policy, '_auto_storage', None) or Storage(policy)
    policy._auto_storage = storage
    writable = []
    if record is not None and not method.static and not (
            method.kind == 'CXXConstructorDecl' and record.qualified_name in policy.borrowing_types):
        writable.append(record.qualified_name)  # A borrowed view's factory registers its arguments as owners.
    for position, parameter in enumerate(method.parameters):
        spelling = parameter.type.strip()
        if spelling.startswith('const ') or position in indexes and spelling.startswith('const'):
            continue
        shape = _reference_target(spelling)
        if shape and not shape[1] and not storage.scalar(shape[0]):
            writable.append(shape[0])
        pointer = re.fullmatch(r'([A-Za-z_][\w:<>, ]*?)\s*\*\s*(?:const)?', spelling)
        if pointer and not storage.scalar(storage.clean(pointer.group(1))) and indexes != [position]:  # An object does not keep itself.
            writable.append(storage.clean(pointer.group(1)))
    for owner in writable:
        if not _object_pointer_free(policy, storage, owner):
            return POINTER_PENDING.format(owner=owner)
    return indexes


STREAM_PENDING = 'stream reference may be retained by raw pointer/reference storage of {owner}; needs a retained-stream protocol'


def qualify_streams(policy, record, method):
    """Automatic call-scoped NativeMemoryStream contract (D179), a pending reason, or None.

    Applies only where no reviewed stream contract, stream alias capture or the
    established single-ostream void capture already decides the mapping. A
    returned stream reference must be the one mapped parameter of that kind; the
    bridge compares addresses at run time and fails instead of guessing.
    """
    if not policy.config.get('auto_stream_arguments') or not policy.config.get('native_memory_streams'):
        return None
    from .stream_arguments import parameter_kind, stream_kind
    from .policy import bare
    streams = [(i, parameter_kind(p.type)) for i, p in enumerate(method.parameters)]
    streams = [(i, kind) for i, kind in streams if kind in ('input', 'output') and 'const' not in method.parameters[i].type]
    if not streams:
        return None
    if any(stream_kind(p.type) and (i, parameter_kind(p.type)) not in streams for i, p in enumerate(method.parameters)):
        return None  # const, pointer or state (std::ios) stream spellings keep their own reasons.
    outputs = [i for i, kind in streams if kind == 'output']
    kept = policy.kept_references is not None and record is not None and any(policy.kept_references.select('streams', record, method))
    if method.result == 'void' and len(streams) == 1 and outputs and not kept:
        return None  # Established text capture: void Dump(Standard_OStream&) returns its bytes.
    return_kind = stream_kind(method.result) if '&' in method.result else None
    aliases = []
    if stream_kind(method.result):
        if not return_kind or '*' in method.result:
            return None
        same = [i for i, kind in streams if kind == return_kind]
        if len(same) != 1:
            return None
        aliases = same
    storage = Storage.of(policy, STREAM)
    writable = []
    if record is not None and not method.static:
        writable.append(record.qualified_name)
    indexes = {i for i, _ in streams}
    for position, parameter in enumerate(method.parameters):
        shape = _reference_target(parameter.type)
        if position in indexes or shape is None or shape[1] or storage.scalar(shape[0]):
            continue
        writable.append(shape[0])
    retained = kept  # D186: reviewed in the source, whatever the storage shows.
    for owner in writable:
        culprit = storage.raw(owner)
        if culprit and receiver_holds(policy, record, method, owner) and method.kind == 'CXXMethodDecl':
            retained = True
        elif (culprit and method.kind == 'CXXConstructorDecl' and owner == record.qualified_name
              and policy.config.get('auto_opaque_values')):
            retained = True  # D179 batch 7: the new object's proxy shares the stream it keeps.
        elif culprit:
            return STREAM_PENDING.format(owner=culprit)
    return ({'retained': [method.parameters[i].name for i, _ in streams]} if retained else {}) | {'native_symbol': method.native_symbol,
            'parameters': [{'index': i, 'direction': kind} for i, kind in streams],
            'return_alias_parameters': aliases, 'return_kind': return_kind if aliases else None,
            'source_family': 'auto_call_scoped_stream_D179',
            'native_stream_default_overloads_pending': [i for i, _ in streams if method.parameters[i].default is not None]}


UTF16_PENDING = 'UTF-16 string may be retained by char16_t pointer storage of {owner}; needs a retained-string protocol'
UTF16 = re.compile(r'const\s+char16_t\s*\*(?:\s*const)?')


def _holds_utf16_pointer(policy, storage, name, active=()):
    name = storage.clean(name)
    if name in active or HANDLE.match(name) or storage.scalar(name):
        return None
    record = policy.records.get(name)
    if record is None or not record.storage_complete or record.template:
        return name
    for base in record.storage_bases or record.bases:
        found = _holds_utf16_pointer(policy, storage, base, (*active, name))
        if found:
            return found
    for field in record.storage_fields:
        spelling = storage.clean(field.canonical_type or field.type)
        if 'char16_t' in spelling and ('*' in spelling or '&' in spelling) or 'Standard_ExtString' in field.type:
            return name
        if '*' in spelling or '&' in spelling or '(' in spelling or '<' in spelling:
            continue
        spelling = spelling.split('[')[0].strip()
        if spelling in policy.records and not policy.records[spelling].transient:
            found = _holds_utf16_pointer(policy, storage, spelling, (*active, name))
            if found:
                return found
    return None


def qualify_utf16_arguments(policy, record, method):
    """Indexes of ``const char16_t *`` parameters passed as call-scoped UTF-16 temporaries, a pending reason, or None."""
    indexes = [i for i, p in enumerate(method.parameters) if UTF16.fullmatch(p.type.strip())]
    if not indexes or method.kind == 'CXXConstructorDecl':
        return None  # Constructors forward argument names directly; they keep the original reason.
    if any(method.parameters[i].default is not None for i in indexes):
        return None  # A null default has no std::string equivalent.
    if any(COUNT_NAME.search(p.name or '') for p in method.parameters if not UTF16.fullmatch(p.type.strip())
           and re.fullmatch(r'(?:const\s+)?(?:int|unsigned|size_t|std::size_t|long|unsigned int)', p.type.strip())):
        return None  # A length argument suggests a counted buffer, not a terminated string.
    storage = getattr(policy, '_auto_storage', None) or Storage(policy)
    policy._auto_storage = storage
    writable = [record.qualified_name] if record is not None and not method.static else []
    for parameter in method.parameters:
        shape = _reference_target(parameter.type)
        if shape and not shape[1] and not storage.scalar(shape[0]):
            writable.append(shape[0])
    for owner in writable:
        culprit = _holds_utf16_pointer(policy, storage, owner)
        if culprit:
            return UTF16_PENDING.format(owner=culprit)
    return indexes


TEXT_STREAM = re.compile(r'const\s+(?:std::(?:basic_)?stringstream(?:<char>)?|Standard_SStream)\s*&')
TEXT_VIEW = re.compile(r'(?:const\s+)?std::(?:basic_)?(u16)?string_view(?:<(char|char16_t)>)?(?:\s*&)?')


def text_arguments(policy, record, method):
    """D179 batch 6: {index: native expression} of text parameters built from a managed string for one call.

    A const string stream is a temporary holding exactly that text. A u16string_view (and, in a
    constructor, a string_view) refers to a temporary; a receiver that stores views keeps its reason."""
    result, views = {}, False
    for index, parameter in enumerate(method.parameters):
        spelling = parameter.type.strip()
        match = TEXT_VIEW.fullmatch(spelling)
        if TEXT_STREAM.fullmatch(spelling):
            result[index] = f'std::stringstream({parameter.name})'
        elif match and (not spelling.endswith('&') or spelling.startswith('const')) and parameter.default is None:
            wide = match.group(1) or match.group(2) == 'char16_t'
            if not wide and method.kind != 'CXXConstructorDecl':
                continue  # The string_view rule already covers ordinary calls.
            views = True
            result[index] = (f'std::u16string_view(OCCTBinding::Utf8ToUtf16({parameter.name}))' if wide
                             else f'std::string_view({parameter.name})')
    if views:
        storage = getattr(policy, '_auto_storage', None) or Storage(policy)
        policy._auto_storage = storage
        if record is not None and not method.static and _holds_string_view(policy, storage, record.qualified_name) and not re.fullmatch(
                r'TCollection_(?:Ascii|Extended)String', record.qualified_name):  # Both copy every character.
            return None
    return result or None


def text_result(spelling):
    """A C++ expression over {call} that yields an independent UTF-8 std::string, or None."""
    spelling = (spelling or '').strip()
    if TEXT_STREAM.fullmatch(spelling):
        return 'return ({call}).str();'
    match = TEXT_VIEW.fullmatch(spelling)
    if not match or (spelling.endswith('&') and not spelling.startswith('const')):
        return None
    if match.group(1) or match.group(2) == 'char16_t':
        return 'return OCCTBinding::Utf16ViewToUtf8({call});'
    return 'return std::string({call});'


VIEW_PENDING = 'string view may be retained by string_view storage of {owner}; needs a retained-string protocol'
STRING_VIEW = re.compile(r'(?:const\s+)?std::(?:basic_)?string_view(?:<char(?:,\s*std::char_traits<char>)?>)?(?:\s*const)?(?:\s*&)?')


def _holds_string_view(policy, storage, name, active=()):
    name = storage.clean(name)
    if name in active or HANDLE.match(name) or storage.scalar(name):
        return None
    record = policy.records.get(name)
    if record is None or not record.storage_complete or record.template:
        return name
    for base in record.storage_bases or record.bases:
        found = _holds_string_view(policy, storage, base, (*active, name))
        if found:
            return found
    for field in record.storage_fields:
        spelling = storage.clean(field.canonical_type or field.type)
        compact = spelling.replace(' ', '')
        if 'string_view' in spelling or 'char*' in compact:
            return name
        if '*' in spelling or '&' in spelling or '(' in spelling or '<' in spelling:
            continue
        spelling = spelling.split('[')[0].strip()
        if spelling in policy.records and not policy.records[spelling].transient:
            found = _holds_string_view(policy, storage, spelling, (*active, name))
            if found:
                return found
    return None


def qualify_string_views(policy, record, method):
    """Indexes of std::string_view parameters passed from a managed string for one call, a pending reason, or None."""
    indexes = [i for i, p in enumerate(method.parameters)
               if STRING_VIEW.fullmatch(p.type.strip()) and (not p.type.strip().endswith('&') or p.type.strip().startswith('const'))]
    if not indexes or method.kind == 'CXXConstructorDecl':
        return None
    if any(method.parameters[i].default is not None for i in indexes):
        return None
    storage = getattr(policy, '_auto_storage', None) or Storage(policy)
    policy._auto_storage = storage
    writable = [record.qualified_name] if record is not None and not method.static else []
    for parameter in method.parameters:
        shape = _reference_target(parameter.type)
        if shape and not shape[1] and not storage.scalar(shape[0]):
            writable.append(shape[0])
    for owner in writable:
        culprit = _holds_string_view(policy, storage, owner)
        if culprit:
            return VIEW_PENDING.format(owner=culprit)
    return indexes
