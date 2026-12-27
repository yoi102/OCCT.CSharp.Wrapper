"""D186: reference arguments whose address the callee keeps are held by the managed proxies.

C++ callers see ``const T &`` and know from the documentation, or from the source, that the object must
outlive the receiver. A managed caller does not: its argument proxy may be collected as soon as the call
returns. ``AdvApprox_SimpleApprox`` stores ``(void *)&Func``; in cp99-01 the evaluator's finalizer ran before
``Perform`` and the process ended with 0xC0000005.

Neither the signature nor the storage tells whether an address is kept, so every rule below comes from the
source and is written down in generator/config/kept-references.json:

* ``arguments``: the receiver (or the object a constructor creates) depends on the argument's proxy.
* ``shares``: the receiver keeps a raw pointer to the object behind a Handle argument. Its proxy holds its own
  Handle to that object, so the argument's proxy may be disposed as usual.
* ``mutual``: an ``arguments`` row whose argument also points back to the receiver; each depends on the other.
* ``argument_shares``: the object behind a Handle argument keeps a raw pointer to the receiver, so the
  argument's proxy holds a Handle to the receiver.
* ``argument_dependents``: an argument keeps a raw pointer to a non-transient receiver, so the argument
  proxy depends on the receiver proxy (D193, e.g. OpenGl_GlFunctions::load).
* ``result_shares``: the returned object keeps a raw pointer to the receiver; its proxy holds a Handle to it.
* ``inherited``: the receiver copies the argument's own pointers, so it takes over what the argument depends on.
* ``results``: the returned value points into the receiver, or into the named arguments of a static method.
  A value whose own storage holds an object pointer needs no rule: it always depends on the receiver.
* ``shared_results``: the returned raw pointer or reference addresses an object that Handles manage (or the receiver
  itself), so the new Handle is enough. Any other result whose object the receiver's raw storage could keep depends on
  the receiver, because the receiver may have allocated it and will delete it (D189).
* ``transferred``: the receiver deletes the object, so the argument's proxy gives its ownership up.
* ``void_assignments``: copying an object of the type changes it, so ``operator=`` returns nothing.
* ``streams``: the receiver keeps the address of an output stream, so the caller passes a stream of its own instead
  of getting the text of a temporary one.
* ``uncopyable``: the implicit copy constructor copies a pointer that both destructors free.
* ``addresses``: the type holds an address its storage does not show (a member of an unnamed union).
* ``arena_objects``: OCCT constructs the objects in an NCollection_IncAllocator that its owner keeps. Their destructors
  still read the object after the last Handle to that memory is released, so every proxy of such an object takes over
  what the first one holds: ``Share``, the casts and the results of ``result_shares`` rows (D191).
* ``independent``: the type holds object pointers, but a copy never needs the original (a Handle beside the
  pointer keeps the object, the pointer is only compared, or it is the caller's opaque address).

An implicit copy of any other type with object pointers shares them with the original, or points into the
original itself (GeomAPI_ProjectPointOnCurve keeps the address of its own adaptor), so the copy depends on it.

The storage does tell where an address *could* be kept. Every such argument must have a rule or an entry in
``not_kept``; generation fails for one that has neither, and for a rule that matches nothing.
"""
from __future__ import annotations

import fnmatch
import json
import re

POLICY = 'reviewed_kept_reference_D186'
CONSTRUCTOR = 'new'
SECTIONS = ('arguments', 'shares', 'argument_shares', 'argument_dependents', 'result_shares', 'inherited', 'results', 'shared_results', 'transferred', 'void_assignments', 'streams')
# Types that copy what they own. Their iterators do not: an iterator is an address in the container.
DEEP = re.compile(r'(?:NCollection_|TCollection_|std::|BVH_)(?!.*Iterator)')
SCALAR_POINTEE = re.compile(r'(?:(?:unsigned|signed|long|short|char|int|double|float|bool|wchar_t|char16_t|char32_t|size_t|byte)\b|std::)')


def spelling(value: str) -> str:
    """A type without its outer const and reference, and without spaces."""
    value = re.sub(r'\s*&+\s*$', '', value.strip())
    return re.sub(r'\s+', '', re.sub(r'^const\s+', '', value))


def owner_of(record, method) -> str:
    """The class that declares the method; a derived record binds the methods of its bases too."""
    prefix = method.signature[:method.signature.rfind('::' + method.name + '(')]
    return prefix if method.signature.startswith(prefix + '::') and prefix else record.qualified_name


def matches(pattern: str, name: str) -> bool:
    return pattern == name or '*' in pattern and fnmatch.fnmatchcase(name, pattern)


def shared_return(contract: dict) -> dict:
    from .auto_borrowed_transients import RETURN_POLICY
    return {**{key: value for key, value in contract.items() if key != 'pinned'}, 'policy': RETURN_POLICY}


class KeptReferences:
    def __init__(self, contents: dict):
        if contents.get('schema_version') != 1:
            raise ValueError('Unsupported kept-reference configuration.')
        self.rows = {section: contents.get(section, []) for section in SECTIONS}
        self.uncopyable = contents.get('uncopyable', {})
        self.not_kept = contents.get('not_kept', [])
        self.independent = contents.get('independent', {})
        self.addresses = contents.get('addresses', {})
        self.arena_objects = contents.get('arena_objects', {})
        self.transferred_types = {row['object'] for row in self.rows['transferred']}
        self.shared: dict[str, bool] = {}
        self.used: set[tuple] = set()
        self.unreviewed: dict[str, list[str]] = {}
        self.storages: dict[str, list[str]] = {}

    def in_arena(self, name: str) -> bool:
        """Whether an object behind this Handle can be in the memory of another object's allocator."""
        found = [pattern for pattern in self.arena_objects if matches(pattern, name)]
        self.used.update(('arena_objects', pattern) for pattern in found)
        return bool(found)

    def select(self, section, record, method):
        if method.static and section != 'results':
            return  # No receiver: only a result can depend on an argument.
        owner = owner_of(record, method)
        name = CONSTRUCTOR if method.kind == 'CXXConstructorDecl' else method.name
        for index, row in enumerate(self.rows[section]):
            if name in row['methods'] and matches(row['type'], owner):
                found = [p.name for p in method.parameters if p.name in row.get('names', ())]
                if row.get('names') and not found:
                    continue
                self.used.add((section, index, 'method', name))
                self.used.update((section, index, 'name', p) for p in found)
                yield row, found

    def apply(self, policy, record, method, binding):
        """Add the reviewed rules to a binding that every other rule accepted."""
        if record is None or binding.reason:
            return
        kept = []
        for row, names in self.select('arguments', record, method):
            kept += names
            if row.get('mutual'):
                binding.dependent_arguments = names
        if kept:
            held = [*(binding.call_borrowed_transients or {}).get('retained', []), *(binding.stream_arguments or {}).get('retained', [])]
            if binding.borrowed_factory is not None:
                binding.borrowed_factory = list(dict.fromkeys([*binding.borrowed_factory, *kept]))
            else:
                binding.retained_parents = list(dict.fromkeys([*(binding.retained_parents or []), *(n for n in kept if n not in held)])) or None
        shared = [name for _, names in self.select('shares', record, method) for name in names]
        if shared:
            binding.kept_shares = list(dict.fromkeys(shared))
        for _, names in self.select('argument_shares', record, method):
            binding.holding_arguments = names
        dep_args = [name for _, names in self.select('argument_dependents', record, method) for name in names]
        if dep_args:
            binding.dependent_arguments = list(dict.fromkeys([*(binding.dependent_arguments or []), *dep_args]))
        for _ in self.select('result_shares', record, method):
            binding.result_share = True
        for _, names in self.select('inherited', record, method):
            binding.inherited_parents = list(dict.fromkeys([*(binding.inherited_parents or []), *names]))
            for field in ('retained_parents', 'borrowed_factory'):
                rest = [name for name in getattr(binding, field) or [] if name not in names]
                setattr(binding, field, rest or None)
        for row, names in self.select('results', record, method):
            if method.static:
                if not names:
                    raise ValueError('A static result rule needs the argument that owns the result: ' + method.signature)
                binding.result_owners = names
            elif not binding.reference_result and not binding.owned_result:
                binding.borrowed_result = True
        if (method.kind != 'CXXConstructorDecl' and not method.static and binding.result and not (method.name == 'operator=' and binding.assignment_copy) and not (
                binding.borrowed_result or binding.reference_result or binding.owned_result or binding.raw_pointer_return
                or binding.transient_reference_return)):
            value = re.sub(r'^const\s+', '', binding.result.strip()).strip()
            if (value in policy.records and value not in policy.config.get('retained_value_owners', {})
                    and self.shares_addresses(policy, value)):
                binding.borrowed_result = True
        for _, names in self.select('transferred', record, method):
            binding.transferred = names
            binding.retained_parents = [name for name in binding.retained_parents or [] if name not in names] or None
        for _ in self.select('void_assignments', record, method):
            binding.result, binding.copy_return, binding.assignment_copy, binding.borrowed_result = 'void', False, None, False
        for _ in self.select('shared_results', record, method):
            returned = binding.transient_reference_return
            if returned is not None and returned.get('pinned') == 'member':
                raise ValueError('A shared result rule names a by-value member: ' + method.signature)
            binding.borrowed_result = False
            if returned is not None:
                binding.transient_reference_return = shared_return(returned)

    def storage(self, policy, name: str, active=()) -> list[str]:
        """Pointee spellings of every pointer/reference in the object's own storage, its bases' included."""
        if name in self.storages:
            return self.storages[name]
        record = policy.records.get(name)
        if record is None or name in active:
            return []
        result = []
        for field in record.storage_fields:
            if field.static:
                continue
            value = re.sub(r'\[\d*\]', '', (field.canonical_type or field.type)).strip()
            plain = re.sub(r'\s*\bconst\s*$', '', value)
            if plain.endswith(('*', '&')):
                result.append(spelling(re.sub(r'(?:\s*[*&]\s*(?:const)?)+$', '', plain)))
            elif not value.startswith('opencascade::handle<'):
                result += self.storage(policy, re.sub(r'^(?:const|mutable)\s+', '', value), (*active, name))
        for base in record.storage_bases or record.bases:
            result += self.storage(policy, base, (*active, name))
        if not active:
            self.storages[name] = result
        return result

    def shares_addresses(self, policy, name: str) -> bool:
        """Whether a copy of this value holds an object pointer of the original."""
        if name in self.shared:
            return self.shared[name]
        record = policy.records.get(name)
        result = False
        if record is not None and not record.transient and not record.support_kind and not DEEP.match(name):
            if any(matches(pattern, name) for pattern in self.independent):
                self.used.update(('independent', pattern) for pattern in self.independent if matches(pattern, name))
            else:
                result = self.object_pointer(policy, name)
        self.shared[name] = result
        return result

    def object_pointer(self, policy, name: str, active=()) -> bool:
        record = policy.records.get(name)
        if record is None or record.transient or name in active or DEEP.match(name):
            return False
        if any(matches(pattern, name) for pattern in self.independent):
            return False
        if name in self.addresses:
            self.used.add(('addresses', name))
            return True
        for field in record.storage_fields:
            value = re.sub(r'\s*\bconst\s*$', '', re.sub(r'\[\d*\]', '', field.canonical_type or field.type).strip())
            if field.static or '(' in value or value.startswith('opencascade::handle<'):
                continue
            plain = re.sub(r'^(?:(?:const|mutable|volatile)\s+)+', '', value)
            if value.endswith(('*', '&')):
                pointee = plain.rstrip('*& ')
                if value.count('*') + value.count('&') == 1 and not SCALAR_POINTEE.match(pointee) and pointee not in policy.enums:
                    return True
            elif self.object_pointer(policy, plain, (*active, name)):
                return True
        return any(self.object_pointer(policy, base, (*active, name)) for base in record.storage_bases or record.bases)

    def check(self, policy, record, method, binding):
        """Record an argument whose address the receiver could keep and nobody reviewed."""
        if record is None or method.static or binding.reason or method.field_name or method.name == 'operator=':
            return
        storage = self.storage(policy, record.qualified_name)
        if not storage:
            return
        protected = {*(binding.retained_parents or []), *(binding.retained_shares or []), *(binding.borrowed_factory or []),
                     *(binding.inherited_parents or []), *(binding.transferred or []), *(binding.moved or []),
                     *(binding.call_borrowed_transients or {}).get('retained', []), *(binding.stream_arguments or {}).get('retained', [])}
        owner = owner_of(record, method)
        borrowed = {row['index'] for row in (binding.call_borrowed_transients or {}).get('parameters', [])}
        for parameter in method.parameters:
            kind = re.sub(r'\*\s*const$', '*', parameter.type.strip())
            if kind.endswith('&&') or parameter.name in protected or not kind.endswith(('&', '*')):
                continue
            pointer = kind.endswith('*')
            if pointer and method.parameters.index(parameter) not in borrowed:
                continue  # A pointer is the caller's address (raw_pointers) unless it is mapped as a shared object.
            element = spelling(kind[:-1] if pointer else kind)
            if method.kind == 'CXXConstructorDecl' and len(method.parameters) == 1 and element == spelling(record.qualified_name):
                continue
            handle = re.fullmatch(r'(?:opencascade::handle|occ::handle)<(.*)>', element)
            if handle:
                # Either the Handle itself or the object behind it can be remembered by address.
                inner = handle.group(1); target = policy.records.get(inner)
                family = {inner, *(self.ancestors(policy, target) if target is not None else ())} - {'Standard_Transient'}
                fits = element in storage or 'void' in storage or any(
                    name in family or name in policy.records and inner in self.ancestors(policy, policy.records[name]) for name in storage)
            else:
                target = policy.records.get(re.sub(r'^const\s+', '', kind[:-1].strip()).strip())
                if target is None and '<' not in element or element.startswith('std::'):
                    continue  # Scalars and text.
                if target is not None and target.transient and '<' not in record.qualified_name:
                    continue  # A raw transient reference has its own rule (auto_borrowed_transients); it cannot see into a template.
                names = {element, *(spelling(name) for name in self.ancestors(policy, target))} if target is not None else {element}
                fits = 'void' in storage or any(name in names for name in storage)
            if not fits:
                continue
            for index, row in enumerate(self.not_kept):
                if matches(row['type'], owner) and any(matches(pattern, element) for pattern in row['arguments']):
                    self.used.add(('not_kept', index))
                    break
            else:
                self.unreviewed.setdefault(owner, []).append(f'{method.signature[len(owner) + 2:]} | {parameter.name} | {element}')

    @staticmethod
    def ancestors(policy, record, seen=None):
        seen = [] if seen is None else seen
        for base in record.bases:
            if base not in seen:
                seen.append(base)
                if base in policy.records:
                    KeptReferences.ancestors(policy, policy.records[base], seen)
        return seen

    def unused(self, rid=None) -> list[str]:
        """Rules and entries that matched nothing: a renamed class, method or parameter.

        A row with ``platforms`` names a member that only these libraries export; elsewhere it may match nothing.
        """
        result = []
        for section, rows in self.rows.items():
            for index, row in enumerate(rows):
                if rid not in row.get('platforms', [rid]):
                    continue
                for kind, values in (('method', row['methods']), ('name', row.get('names', ()))):
                    result += [f"{section}: {row['type']} {kind} {value}" for value in values if (section, index, kind, value) not in self.used]
        result += [f"not_kept: {row['type']}" for index, row in enumerate(self.not_kept) if ('not_kept', index) not in self.used]
        return result + [f'{section}: {name}' for section in ('uncopyable', 'independent', 'addresses', 'arena_objects') for name in getattr(self, section)
                         if (section, name) not in self.used]

    def absent(self, policy) -> set[str]:
        """Types with a rule that this platform does not bind (D3D, WNT or Xw classes, for example)."""
        names = {row['type'] for rows in (*self.rows.values(), self.not_kept) for row in rows} | set(self.uncopyable) | set(self.independent) | set(self.addresses) | set(self.arena_objects)
        return {pattern for pattern in names if not any(matches(pattern, name) for name in policy.records)}

    def report(self, policy) -> dict:
        return {'policy': POLICY, 'unbound_types': sorted(self.absent(policy)), 'unused': self.unused(policy.config.get('rid')), 'unreviewed': self.unreviewed,
                'copies_depend_on_their_source': sorted(name for name, shared in self.shared.items() if shared)}

    def finish(self, policy):
        absent = self.absent(policy)
        # A storage field can be a pointer on one platform and an integer on another (Aspect_Window), so an entry that
        # is not needed here is only reported.
        problems = [row for row in self.unused(policy.config.get('rid')) if not row.startswith('not_kept: ')
                    and row.split(': ', 1)[1].split(' method ')[0].split(' name ')[0] not in absent]
        if problems:
            raise ValueError('Kept-reference rules match nothing: ' + '; '.join(problems[:20]))
        if self.unreviewed:
            rows = [f'{owner}::{row}' for owner, found in sorted(self.unreviewed.items()) for row in found]
            raise ValueError(f'{len(rows)} reference arguments could be kept by their receiver and are not reviewed: ' + '; '.join(rows[:20]))


def load(workspace, config: dict):
    path = config.get('kept_references')
    if not path:
        return None
    return KeptReferences(json.loads((workspace / path).read_text(encoding='utf-8')))
