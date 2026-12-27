"""Assign through admitted mutable scalar/enum lvalue reference returns.

Each helper reacquires the native reference and assigns once in the same call.
No address or managed ref escapes. Getter/native declaration identities remain
unchanged; assignments add call forms to the original slot, never new OCCT slots.
"""
from dataclasses import replace
import hashlib
import re
from .model import Parameter
from .policy import PRIMITIVES, bare
from .overloads import alternatives, named_variant, managed_parameter


def qualify(binding, enums):
    method = binding.method
    spelling = method.result.strip()
    value_type = bare(spelling)
    if (binding.reason or method.kind not in ('CXXMethodDecl', 'FunctionDecl', 'CXXConversionDecl')
            or not spelling.endswith('&') or '&&' in spelling or '*' in spelling
            or re.search(r'\b(?:const|volatile)\b', spelling)
            or value_type == 'void' or value_type not in PRIMITIVES and value_type not in enums
            or not binding.copy_return or binding.result != value_type
            or any(getattr(binding, name) for name in ('buffer_view', 'argument_vector', 'semantic_adapter',
                'transient_bridge', 'immutable_cstring', 'exception_cstring', 'owned_cstring',
                'stream_capture', 'stream_alias', 'stream_arguments', 'retained_cstring', 'fixed_array_arguments'))):
        return None
    return {'native_reference_type': spelling, 'value_type': value_type,
            'native_signature': method.signature, 'native_symbol': method.native_symbol,
            'operation': 'reacquire_original_reference_once_then_assign_in_same_native_action',
            'pointer_exposure': False}


def assignments(bindings, rid='win-x64', enums=(), reserved_names=(), contract_attribute='scalar_reference'):
    """Deterministic names that never replace an original managed/native setter."""
    reserved = set(reserved_names)
    reserved.update(named_variant(binding, parameters).name for binding in bindings for parameters in alternatives(binding))
    selected = set()
    result = {}
    for binding in bindings:
        contract = getattr(binding, contract_attribute)
        if not contract:
            continue
        value_type = contract['value_type']
        input_type = 'const ' + value_type + ' &' if contract_attribute in ('value_reference', 'handle_reference') else value_type
        argument_name = 'value'
        used = {parameter.name for parameter in binding.method.parameters}
        while argument_name in used:
            argument_name = 'reference_' + argument_name
        rows = []
        for parameters in alternatives(binding):
            variant = named_variant(binding, parameters)
            name = 'Set' + variant.name
            if name in reserved:
                digest = hashlib.sha256((binding.method.signature + '\0' + variant.name).encode()).hexdigest()[:12]
                name = 'SetRefReturn_' + variant.name + '_Native_' + digest
            setter_parameters = [*parameters, Parameter(argument_name, input_type)]
            key = (name, *(managed_parameter(parameter.type, rid, enums) for parameter in setter_parameters))
            if key in selected:
                # Overloads may collapse even after the appended scalar value.
                digest = hashlib.sha256((binding.method.signature + '\0' + str(len(parameters))).encode()).hexdigest()[:12]
                name += '_Native_' + digest
                key = (name, *key[1:])
            if name in reserved or key in selected:
                raise ValueError('Scalar reference assignment helper collides with an original/generated member: ' + name)
            selected.add(key)
            rows.append({'binding': replace(variant, result='void', parameters=setter_parameters,
                                            copy_return=False, borrowed_result=False, reference_result=False,
                                            owned_result=False, result_expression=None, assignment_copy=None,
                                            transient_reference_return=None, raw_pointer_return=False,
                                            scalar_reference_value=argument_name),
                         'name': name, 'parameters': setter_parameters,
                         'value_parameter': argument_name, 'native_value_type': value_type,
                         'getter_name': variant.name})
        result[binding.method.signature] = rows
    return result
