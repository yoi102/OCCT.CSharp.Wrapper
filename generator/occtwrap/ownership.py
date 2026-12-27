"""Generate the same ownership instrumentation for every approved proxy instance."""
from __future__ import annotations


def owner_policy(module: str, graph: dict[str, set[str]]) -> str:
    seen: set[str] = set()
    pending = [module]
    while pending:
        current = pending.pop()
        if current == "OCAF":
            return "OCCTBinding::OcafOwnerPolicy"
        if current not in seen:
            seen.add(current)
            pending.extend(graph[current])
    return "OCCTBinding::DefaultOwnerPolicy"


def lifetime_features(cpp_type: str, name: str | None = None, exception_storage: bool = False) -> str:
    name = name or cpp_type.split("<", 1)[0].rsplit("::", 1)[-1]
    constructor_macro = 'OCCT_EXCEPTION_CONSTRUCTOR_EXCEPTION' if exception_storage else 'OCCT_AUTO_CONSTRUCTOR_EXCEPTION'
    destructor_macro = 'OCCT_EXCEPTION_DESTRUCTOR_EXCEPTION' if exception_storage else 'OCCT_AUTO_DESTRUCTOR_EXCEPTION'
    return f"""
%exception {cpp_type}::{name} {{ {constructor_macro}(;) }}
%exception {cpp_type}::~{name}() {{ {destructor_macro} }}
"""


def registry_typemaps(cpp_type: str, policy: str, name: str | None = None, exception_storage: bool = False, copyable: bool = True) -> str:
    guard = f"OCCTBinding::RefreshOwnersOnExit<{cpp_type}, {policy}>"
    extra_guard = 'OCCTBinding::ExceptionStorageGuard exceptionStorageGuard, ' if exception_storage else ''
    output_guard = 'OCCTBinding::ExceptionStorageGuard exceptionStorageGuard;' if exception_storage else ''
    reference_maps = lifetime_features(cpp_type, name, exception_storage) + f"""
%typemap(in, canthrow=1) {cpp_type} * ({extra_guard}std::optional<{guard}> bindingOwnerGuard) {{
  $1 = static_cast<{cpp_type}*>($input);
  bindingOwnerGuard.emplace($1);
}}
%typemap(in, canthrow=1) {cpp_type} & ({extra_guard}std::optional<{guard}> bindingOwnerGuard), const {cpp_type} & ({extra_guard}std::optional<{guard}> bindingOwnerGuard) {{
  $1 = static_cast<{cpp_type}*>($input);
  bindingOwnerGuard.emplace($1);
}}
"""
    if not copyable:
        return reference_maps
    return reference_maps + f"""
%typemap(in, canthrow=1) {cpp_type} ({extra_guard}std::optional<{guard}> bindingOwnerGuard) {{
  const auto* bindingSource$argnum = static_cast<const {cpp_type}*>($input);
  try {{
    OCCTBinding::RequireValidProxy(bindingSource$argnum);
    $1 = *bindingSource$argnum;
  }}
  OCCT_AUTO_CATCH
  bindingOwnerGuard.emplace(bindingSource$argnum);
}}
%typemap(out, canthrow=1) {cpp_type} {{
  {output_guard}
  try {{
    {cpp_type}* bindingResult = nullptr;
    try {{
      bindingResult = new {cpp_type}($1);
      OCCTBinding::RegisterViewProxy(bindingResult);
      OCCTBinding::TrackProxy<{cpp_type}, {policy}>(bindingResult);
      $result = static_cast<void*>(bindingResult);
    }} catch (...) {{
      OCCTBinding::DeleteProxy(bindingResult);
      throw;
    }}
  }}
  OCCT_AUTO_CATCH
}}
"""


def constructor(cpp_type: str, policy: str, name: str, parameters: str = "", arguments: str = "", before: str = "", allocation: str = "") -> str:
    preamble = '    ' + before + '\n' if before else ''
    allocation = allocation or f'new {cpp_type}({arguments})'
    return f"""{name}({parameters}) {{
{preamble}    auto* proxy = {allocation};
    try {{ OCCTBinding::TrackProxy<{cpp_type}, {policy}>(proxy); }}
    catch (...) {{ OCCTBinding::DeleteProxy(proxy); throw; }}
    return proxy;
  }}"""


def destructor(name: str) -> str:
    return f"~{name}() {{ OCCTBinding::DeleteProxy($self); }}"
