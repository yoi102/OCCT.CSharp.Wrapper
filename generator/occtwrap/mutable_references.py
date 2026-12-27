"""D193 (FULL-05 #1): writeback setters for mutable Handle references and D190-style non-owning mutable views for value references.

* ``qualify_handle`` / ``handle_assignments``: for any accepted method returning non-const
  ``opencascade::handle<T> &``, generates ``Set<Method>(..., const opencascade::handle<T> &value)``
  which reacquires the reference and assigns once in the same native call.
* ``qualify_view`` / ``mutable_views``: for any accepted non-static instance method returning
  non-const ``T &`` (where ``T`` is an approved non-transient class or non-handle container
  whose normal binding returns an independent copy), generates ``View<Method>(...)`` returning
  ``T &`` wrapped as a non-owning proxy registered with ``BorrowedDependents.Register(this, ret)``.
  The original copy-returning method is unchanged.
"""
from dataclasses import replace
import hashlib
import re

from .policy import PRIMITIVES, bare, handle_target
from .overloads import alternatives, managed_parameter, named_variant
from .scalar_references import assignments as reference_assignments


_EXCLUDED_ADAPTERS = (
    'buffer_view', 'argument_vector', 'semantic_adapter', 'transient_bridge',
    'immutable_cstring', 'exception_cstring', 'owned_cstring', 'stream_capture',
    'stream_alias', 'stream_arguments', 'retained_cstring', 'fixed_array_arguments',
    'moved', 'transferred',
)


def _outside_templates(spelling: str) -> str:
    depth, out = 0, []
    for ch in spelling:
        if ch == '<':
            depth += 1
        elif ch == '>':
            depth = max(0, depth - 1)
        elif depth == 0:
            out.append(ch)
    return ''.join(out)


def _is_mutable_lvalue_ref(spelling: str) -> bool:
    s = spelling.strip()
    if not s.endswith('&') or '&&' in s:
        return False
    outer = _outside_templates(s)
    if '*' in outer or re.search(r'\b(?:const|volatile)\b', outer):
        return False
    return True


def qualify_handle(binding, policy):
    """Qualify a mutable Handle lvalue reference return (opencascade::handle<T> &) for a Set<Method> helper."""
    method = binding.method
    spelling = method.result.strip()
    if (binding.reason or method.kind not in ('CXXMethodDecl', 'FunctionDecl')
            or method.name == 'operator=' or not _is_mutable_lvalue_ref(spelling)
            or any(getattr(binding, name, None) for name in _EXCLUDED_ADAPTERS)):
        return None
    target = handle_target(spelling)
    if not target:
        return None
    canonical_handle = 'opencascade::handle<' + target + '>'
    if binding.result != canonical_handle:
        return None
    if policy.container(canonical_handle) is None:
        record = policy.records.get(target)
        if record is None or target in policy.excluded_types or not record.transient:
            return None
    return {
        'native_reference_type': spelling,
        'value_type': canonical_handle,
        'native_signature': method.signature,
        'native_symbol': method.native_symbol,
        'operation': 'reacquire_original_handle_reference_once_and_assign_in_same_action',
        'pointer_exposure': False,
    }


def handle_assignments(bindings, rid='win-x64', enums=(), reserved_names=()):
    return reference_assignments(bindings, rid, enums, reserved_names, contract_attribute='handle_reference')


def qualify_view(binding, policy):
    """Qualify a mutable non-transient value/container lvalue reference return (T &) for a View<Method> helper."""
    method = binding.method
    spelling = method.result.strip()
    if (binding.reason or method.kind != 'CXXMethodDecl' or method.static
            or method.name in ('operator=', 'operator<<', 'operator>>')
            or not _is_mutable_lvalue_ref(spelling)
            or not binding.copy_return
            or any(getattr(binding, name, None) for name in _EXCLUDED_ADAPTERS)):
        return None
    if handle_target(spelling):
        return None
    value_type = bare(spelling)
    if value_type in PRIMITIVES or value_type == 'std::string' or value_type in policy.enums or binding.result != value_type:
        return None
    if value_type in policy.config.get('retained_value_owners', {}):
        return None
    container = policy.container(value_type)
    if container is not None:
        if container.handle_managed:
            return None
    else:
        record = policy.records.get(value_type)
        if record is None or value_type in policy.excluded_types or record.transient or record.support_kind:
            return None
    return {
        'native_reference_type': spelling,
        'value_type': value_type,
        'native_signature': method.signature,
        'native_symbol': method.native_symbol,
        'operation': 'return_non_owning_mutable_view_registered_with_receiver',
        'pointer_exposure': False,
    }


def mutable_views(bindings, rid='win-x64', enums=(), reserved_names=()):
    """Deterministic View<Method> names that never collide with existing managed/native members."""
    reserved = set(reserved_names)
    reserved.update(named_variant(binding, parameters).name for binding in bindings for parameters in alternatives(binding))
    selected = set()
    result = {}
    for binding in bindings:
        contract = getattr(binding, 'mutable_view', None)
        if not contract:
            continue
        value_type = contract['value_type']
        ref_result = value_type + ' &'
        rows = []
        for parameters in alternatives(binding):
            variant = named_variant(binding, parameters)
            name = 'View' + variant.name
            if name in reserved:
                digest = hashlib.sha256((binding.method.signature + '\0' + variant.name).encode()).hexdigest()[:12]
                name = 'ViewRefReturn_' + variant.name + '_Native_' + digest
            key = (name, *(managed_parameter(parameter.type, rid, enums) for parameter in parameters))
            if key in selected:
                digest = hashlib.sha256((binding.method.signature + '\0' + str(len(parameters))).encode()).hexdigest()[:12]
                name += '_Native_' + digest
                key = (name, *key[1:])
            if name in reserved or key in selected:
                raise ValueError('Mutable view helper collides with an original/generated member: ' + name)
            selected.add(key)
            rows.append({
                'binding': replace(variant, result=ref_result, copy_return=False, reference_result=True,
                                   borrowed_result=False, owned_result=False, assignment_copy=None,
                                   result_expression=None, transient_reference_return=None,
                                   raw_pointer_return=False),
                'name': name,
                'parameters': parameters,
                'native_value_type': value_type,
                'result': ref_result,
                'getter_name': variant.name,
            })
        result[binding.method.signature] = rows
    return result
