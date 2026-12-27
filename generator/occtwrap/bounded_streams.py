"""Bounded forms of already admitted output-capture actions, with stable IDs."""
from dataclasses import replace
import hashlib

from .model import Parameter
from .overloads import alternatives, named_variant, managed_parameter


def captures(bindings, rid='win-x64', enums=(), reserved_names=()):
    reserved = set(reserved_names)
    reserved.update(named_variant(binding, parameters).name for binding in bindings for parameters in alternatives(binding))
    selected = set()
    result = {}
    for binding in bindings:
        if (not binding.stream_capture or binding.method.kind not in ('CXXMethodDecl', 'FunctionDecl')
                or binding.result not in ('std::string', 'OCCTBinding::CapturedStreamBytes')):
            continue
        argument = 'maximumBytes'
        used = {parameter.name for parameter in binding.method.parameters}
        while argument in used:
            argument = 'capture_' + argument
        rows = []
        for parameters in alternatives(binding):
            variant = named_variant(binding, parameters)
            name = variant.name + 'Bounded'
            if name in reserved:
                digest = hashlib.sha256((binding.method.signature + '\0' + variant.name).encode()).hexdigest()[:12]
                name += '_Native_' + digest
            bounded_parameters = [*parameters, Parameter(argument, 'unsigned long long')]
            key = (name, *(managed_parameter(p.type, rid, enums) for p in bounded_parameters))
            if key in selected:
                digest = hashlib.sha256((binding.method.signature + '\0' + str(len(parameters))).encode()).hexdigest()[:12]
                name += '_Native_' + digest
                key = (name, *key[1:])
            if name in reserved or key in selected:
                raise ValueError('Bounded stream capture name collides with an original/emitted method: ' + name)
            selected.add(key)
            rows.append({'binding': replace(variant, parameters=bounded_parameters, bounded_stream=argument),
                         'name': name, 'parameters': bounded_parameters, 'limit_parameter': argument,
                         'original_capture_name': variant.name})
        result[binding.method.signature] = rows
    return result
