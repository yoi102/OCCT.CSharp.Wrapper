"""Keep native overloads through deterministic names for C# signature collisions."""
from __future__ import annotations
from dataclasses import replace
import hashlib

from .containers import key
from .policy import BindingMethod, PRIMITIVES, bare
from .raw_pointers import OPAQUE_KINDS, managed as managed_raw_pointer


AMBIGUOUS_DEFAULT_FORM = 'default-argument omission form is an ambiguous native call; not callable in C++'


def arities(parameters):
    result = [parameters]
    while parameters and parameters[-1].default is not None:
        parameters = parameters[:-1]
        result.append(parameters)
    return list(reversed(result))


def managed_parameter(spelling: str, rid: str, enums=()) -> str:
    value = bare(spelling)
    raw = managed_raw_pointer(spelling)
    if raw:
        return raw
    if value == 'OCCTBinding::Utf8Arguments':
        return 'OCCT.Utf8Arguments'
    if value == "std::string" and "&" in spelling and "const" not in spelling:
        return "OCCT.Utf8String"
    if value == "std::string" or value.replace(" ", "") == "char*":
        return "string"
    integers = {"size_t": "ulong", "std::size_t": "ulong", "ptrdiff_t": "long", "std::ptrdiff_t": "long",
                "long long": "long", "unsigned long long": "ulong",
                "long": "long", "unsigned long": "ulong",
                "unsigned int": "uint", "unsigned short": "ushort", "signed char": "sbyte", "unsigned char": "byte",
                "char16_t": "char", "char32_t": "uint"}
    if value in PRIMITIVES or value in enums:
        prefix = "ref " if "&" in spelling and "const" not in spelling else ""
        return prefix + integers.get(value, value)
    if value.endswith('*') and value.count('*') == 1:
        # D179 nullable value-object pointers use the same SWIG proxy as T & / const T &.
        pointee = bare(value[:-1])
        if pointee not in PRIMITIVES and pointee not in enums and pointee not in ('void', 'char'):
            return key(pointee)
    return key(value)


# SWIG's own (IntPtr cPtr, bool cMemoryOwn) constructor exists in every value proxy.
PROXY_CONSTRUCTOR = {'native_signature': 'SWIG proxy constructor (IntPtr, bool)', 'parameter_count': 2}


def factory_candidate(binding) -> bool:
    """Constructors whose arguments need no body of their own can be a named static factory."""
    return not (binding.dynamic_numeric or binding.method.template_specialization or binding.fixed_array_arguments
                or binding.retained_cstring or binding.retained_shares or binding.retained_parents or binding.moved)


def pointer_form(binding) -> bool:
    return bool(binding.raw_pointers or binding.raw_pointer_return or binding.retained_shares or binding.retained_parents or
                any(row.get('pointer') for row in (binding.call_borrowed_transients or {}).get('parameters', [])) or
                binding.argument_expressions or binding.rvalue_copies and binding.method.kind == 'CXXConstructorDecl')


def opaque_form(binding) -> bool:
    return bool(binding.result_expression or any(row['kind'] in OPAQUE_KINDS for row in (binding.raw_pointers or {}).values()))


def select(bindings: list[BindingMethod], owner: str, receiver: str, rid: str,
           excluded: list[dict], handle: bool = False, enums=()) -> list[BindingMethod]:
    # Preserve the established primary-name ordering. Aliases may never steal a
    # real original method signature, including one visited later in this loop.
    def key(name, parameters):
        return (name, *(managed_parameter(p.type, rid, enums) for p in parameters))
    # D179: omitting C++ default arguments can make two distinct overloads one
    # identical native call (IntPolyh_Array(int = 256) / (int, int = 256) called as
    # X(n)). C++ itself rejects that call as ambiguous; neither form is emitted.
    def native_form(b, parameters):
        # Omitted arguments whose default expression the wrapper writes explicitly
        # keep the full native call, which is never ambiguous.
        # The original C++ parameter types decide overload resolution: a binding may
        # map T && to const T & and pass T(name), which still selects the rvalue form.
        if [p.name for p in b.parameters] != [p.name for p in b.method.parameters]:
            # A rule removed or replaced arguments (stream capture, owned strings); the
            # emitted native call is its own, not a plain default-omission prefix.
            return ('transformed', id(b))
        explicit = b.native_default_expressions or {}
        count = len(b.parameters) if all(i in explicit for i in range(len(parameters), len(b.parameters))) else len(parameters)
        return (b.method.kind, b.method.name, b.method.static, b.method.const, b.method.ref_qualifier,
                tuple(p.type for p in b.method.parameters[:count]))
    forms: dict[tuple, set[int]] = {}
    for b in bindings:
        for parameters in arities(b.parameters):
            forms.setdefault(native_form(b, parameters), set()).add(id(b))
    ambiguous = {form for form, owners in forms.items() if len(owners) > 1}
    reserved = {key(('Create' if handle else '.ctor') if b.method.kind == 'CXXConstructorDecl' else b.name, p)
                for b in bindings for p in arities(b.parameters) if native_form(b, p) not in ambiguous}
    selected: dict[tuple, dict] = {} if handle else {('.ctor', 'nint', 'bool'): PROXY_CONSTRUCTOR}
    result = []
    # Pointer forms (D179 batch 4) come last, so that they never rename an established overload.
    for binding in sorted(bindings, key=lambda b: (pointer_form(b), opaque_form(b), not b.method.const,
                          sum("&" in p.type and "const" not in p.type for p in b.parameters),
                          b.method.signature, b.result)):
        method = binding.method
        name = ("Create" if handle else ".ctor") if method.kind == "CXXConstructorDecl" else binding.name
        binding.parameter_alternatives = []
        binding.overload_aliases = {}
        for parameters in arities(binding.parameters):
            if native_form(binding, parameters) in ambiguous:
                excluded.append({'kind': 'overload', 'identity': method.signature, 'owner': owner, 'receiver': receiver,
                                 'parameter_count': len(parameters), 'reason': AMBIGUOUS_DEFAULT_FORM})
                continue
            signature = key(name, parameters)
            if signature in selected:
                if method.kind == 'CXXConstructorDecl' and not handle and not factory_candidate(binding):
                    excluded.append({'kind': 'overload', 'identity': method.signature, 'owner': owner,
                        'receiver': receiver, 'parameter_count': len(parameters),
                        'reason': 'constructor C# signature collision requires a named owning factory', 'selected': selected[signature]})
                    continue
                mutable = (not method.static and not method.const and method.kind != 'FunctionDecl'
                           or any('&' in p.type and 'const' not in p.type for p in binding.parameters))
                stem = 'CreateOverload' if method.kind == 'CXXConstructorDecl' else name + ('Mutable' if mutable else 'Overload')
                alias = stem
                if key(alias, parameters) in reserved or key(alias, parameters) in selected:
                    digest = hashlib.sha256((receiver+'\0'+method.signature+'\0'+str(len(parameters))+'\0'+binding.result).encode()).hexdigest()
                    alias += '_Native_' + digest[:12]
                if key(alias, parameters) in reserved or key(alias, parameters) in selected:
                    raise ValueError('Deterministic overload alias collides with an original/emitted method: '+receiver+'::'+alias)
                binding.overload_aliases[len(parameters)] = {'managed_name': alias, 'original_managed_name': name,
                    'selected_primary': dict(selected[signature]), 'reason': 'distinct_native_overload_collapses_to_same_CSharp_signature'}
                signature = key(alias, parameters)
            selected[signature] = {"native_signature": method.signature, "parameter_count": len(parameters)}
            binding.parameter_alternatives.append(parameters)
        if binding.parameter_alternatives:
            result.append(binding)
    return result


def alternatives(binding: BindingMethod):
    return arities(binding.parameters) if binding.parameter_alternatives is None else binding.parameter_alternatives


def named_variant(binding: BindingMethod, parameters) -> BindingMethod:
    alias = (binding.overload_aliases or {}).get(len(parameters))
    return replace(binding, managed_name=alias['managed_name']) if alias else binding
