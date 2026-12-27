"""Preserve callable native default forms without exposing scalar pointers.

Only a trailing compiler-indexed defaulted suffix of otherwise unsupported
single scalar/enum pointers is omitted. C++ supplies its original default;
there is no invented null expression, allocation or substitute algorithm.
"""
import re
from .policy import PRIMITIVES, bare


def omit(binding, policy):
    method = binding.method
    if (binding.reason or len(binding.parameters) != len(method.parameters)
            or any(a.type != b.type or a.name != b.name for a, b in zip(binding.parameters, method.parameters))
            or any(getattr(binding, name) for name in ('buffer_view', 'argument_vector', 'semantic_adapter',
                'transient_bridge', 'stream_capture', 'stream_alias', 'stream_arguments',
                'retained_cstring', 'fixed_array_arguments'))):
        return
    count = len(binding.parameters)
    omitted = []
    reviewed = (getattr(policy, 'reviewed_inputs', None) or {}).get('default_opaque_pointers', {})
    while count:
        parameter = binding.parameters[count - 1]
        spelling = parameter.type.strip()
        opaque = reviewed.get((method.signature, parameter.name))
        if opaque:
            # Source-reviewed opaque pointer (e.g. a rendering context) whose
            # original C++ default is used; the explicit form stays unmapped.
            if parameter.default is None or count - 1 != opaque['index'] or re.sub(r'(\*)\s*const\s*$', r'\1', spelling) != opaque['bound_type']:
                break
            omitted.append({'index': count - 1, 'name': parameter.name, 'native_type': parameter.type,
                            'compiler_indexed_default': parameter.default,
                            'native_default_policy': opaque['native_default_policy'],
                            'explicit_pointer_form': opaque['explicit_pointer_form'], 'reviewed_opaque_pointer': True})
            count -= 1
            continue
        # The caller already accepts ordinary const char* inputs as UTF-8.
        # Do not remove supported parameters or attempt pointer/ref protocols.
        if (parameter.default is None or not policy.type_reason(spelling, parameter=True)
                or spelling.count('*') != 1 or not spelling.endswith('*') or '&' in spelling
                or any(token in spelling for token in ('(', ')', '[', ']', '...'))
                or re.search(r'\bvolatile\b', spelling)):
            break
        if policy.config.get('auto_raw_pointers'):
            break  # The explicit pointer form is mapped; its default stays an ordinary shorter arity.
        value_type = bare(spelling[:-1])
        if value_type == 'void' or value_type not in PRIMITIVES and value_type not in policy.enums:
            break
        omitted.append({'index': count - 1, 'name': parameter.name, 'native_type': parameter.type,
                        'compiler_indexed_default': parameter.default,
                        'native_default_policy': 'omit_argument_and_use_original_Cpp_default',
                        'explicit_pointer_form': 'not_mapped'})
        count -= 1
    if omitted:
        binding.parameters = binding.parameters[:count]
        binding.omitted_default_parameters = list(reversed(omitted))


def unresolved_form(binding, owner, receiver):
    return {'kind': 'call_form', 'owner': owner, 'receiver': receiver,
            'identity': binding.method.signature, 'parameter_count': len(binding.method.parameters),
            'omitted_default_parameters': binding.omitted_default_parameters,
            'reason': 'explicit scalar-pointer arguments remain unmapped; only original C++ default omission forms admitted'}
