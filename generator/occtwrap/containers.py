"""Approved container families, instantiated from types found in the real AST."""
from __future__ import annotations

from dataclasses import asdict, dataclass
import hashlib
import re

from .ownership import constructor, destructor, registry_typemaps
from .policy import PRIMITIVES, bare, handle_target
from .array_fields import fixed_array
from .container_aliases import qualify as qualify_aliases


HANDLE_FAMILIES = {"NCollection_HArray1": "NCollection_Array1", "NCollection_HArray2": "NCollection_Array2", "NCollection_HSequence": "NCollection_Sequence"}
MAP_FAMILIES = {"NCollection_Map": 1, "NCollection_IndexedMap": 1, "NCollection_DataMap": 2, "NCollection_IndexedDataMap": 2}
# D179: std::optional<T> is an owning value with one optional independent element.
OPTIONAL_FAMILY = "std::optional"
# D179 batch 6: plain std values: two elements, a fixed extent, two scalar parts, a bit set.
STD_FAMILIES = {"std::pair", "std::array", "std::complex", "std::bitset"}
FAMILIES = {"NCollection_Array1", "NCollection_Array2", "NCollection_Sequence", "NCollection_List", OPTIONAL_FAMILY, *STD_FAMILIES,
            *HANDLE_FAMILIES, *MAP_FAMILIES}


def proxy_name(readable: str, binding_type: str) -> str:
    """Bound SWIG C# filenames while retaining a stable native identity suffix."""
    if len(readable) <= 100:
        return readable
    digest = hashlib.sha256(binding_type.encode("utf-8")).hexdigest()[:16]
    return readable[:83] + "_" + digest


def template_parts(spelling: str) -> tuple[str, list[str]] | None:
    value = bare(spelling)
    start = value.find("<")
    if start < 0 or not value.endswith(">"):
        return None
    family = value[:start].strip()
    arguments: list[str] = []
    depth, begin = 0, start + 1
    for index in range(begin, len(value) - 1):
        character = value[index]
        if character == "<":
            depth += 1
        elif character == ">":
            depth -= 1
        elif character == "," and depth == 0:
            arguments.append(value[begin:index].strip())
            begin = index + 1
    arguments.append(value[begin:-1].strip())
    return family, arguments


def key(spelling: str, argument: bool = False, aliases=None) -> str:
    value = spelling.strip() if argument else bare(spelling)
    if argument and bare(value) != value:
        return value  # Preserve nested cv/ref qualifiers for explicit rejection.
    parts = template_parts(value)
    if not parts:
        return (aliases or {}).get(value,value)
    family, values = parts
    values = [key(value, True, aliases) for value in values]
    arity = MAP_FAMILIES.get(family)
    if arity and len(values) == arity + 1 and values[-1] == "NCollection_DefaultHasher<" + values[0] + ">":
        values.pop()  # One native instantiation, regardless of explicit default spelling.
    return family + "<" + ", ".join(values) + ">"


class CanonicalKeys(dict):
    """Store each native identity once while accepting its measured spellings."""
    def __init__(self,values=(),*,aliases=None):
        self.aliases=aliases or {}
        super().__init__()
        for spelling,value in dict(values).items():self[spelling]=value
    def canonical(self,spelling):return key(spelling,aliases=self.aliases)
    def __contains__(self,spelling):return super().__contains__(self.canonical(spelling))
    def __getitem__(self,spelling):return super().__getitem__(self.canonical(spelling))
    def __setitem__(self,spelling,value):return super().__setitem__(self.canonical(spelling),value)
    def get(self,spelling,default=None):return super().get(self.canonical(spelling),default)


@dataclass
class Instance:
    cpp_type: str
    family: str
    element: str
    name: str
    module: str
    aliases: list[str]
    handle_managed: bool = False
    backing: str | None = None
    key_type: str | None = None
    hasher: str | None = None
    snapshot: str | None = None

    @property
    def dependencies(self) -> list[str]:
        return [value for value in (self.element, self.key_type, self.hasher, self.backing, self.snapshot) if value]

    @property
    def binding_type(self) -> str:
        return "opencascade::handle<" + self.cpp_type + ">" if self.handle_managed else self.cpp_type

    def json(self) -> dict:
        return asdict(self)


def discover_instances(policy, index: dict) -> dict[str, Instance]:
    configured = set(policy.config.get("container_families", sorted(FAMILIES)))
    if configured - FAMILIES:
        raise ValueError("Unimplemented container families: " + ", ".join(sorted(configured - FAMILIES)))
    aliases=qualify_aliases(index,policy.config)
    instances=CanonicalKeys(aliases=aliases)
    policy.container_rejections=CanonicalKeys(aliases=aliases)
    graph = {item["name"]: set(item["depends_on"]) for item in policy.config.get("modules", [])}

    def reachable(module: str) -> set[str]:
        visited, pending = set(), [module]
        while pending:
            current = pending.pop()
            if current not in visited:
                visited.add(current)
                pending.extend(graph.get(current, ()))
        return visited

    def element_owner(element: str, depth: int) -> str | None:
        if re.search(r"\b(?:const|volatile)\b|[&*]", element):
            return None
        target = handle_target(element)
        nested = add(element, depth + 1)
        if element in PRIMITIVES - {"void"}:
            return "Foundation"
        if nested and element == nested.binding_type:
            return nested.module
        if target in policy.records and target not in policy.excluded_types and policy.records[target].transient:
            return policy.records[target].module
        if element in policy.records and element not in policy.excluded_types and not policy.records[element].transient and policy.records[element].copyable and policy.records[element].public_destructor:
            return policy.records[element].module
        if element in policy.enums:
            return policy.enums[element]["module"]
        return None

    def map_instance(family: str, arguments: list[str], depth: int) -> Instance | None:
        arity = MAP_FAMILIES[family]
        cpp_type = key(family + "<" + ", ".join(arguments) + ">",aliases=aliases)
        arguments = template_parts(cpp_type)[1]
        if len(arguments) not in (arity, arity + 1):
            policy.container_rejections[cpp_type] = "map template has an unsupported argument list"
            return None
        if cpp_type in instances:
            return instances[cpp_type]
        key_type = arguments[0]
        element = arguments[1] if arity == 2 else key_type
        hasher = arguments[-1] if len(arguments) == arity + 1 else None
        owners = {element_owner(value, depth) for value in (key_type, element)}
        if None in owners:
            policy.container_rejections[cpp_type] = "map key/value lacks an approved independent value or Handle rule"
            return None
        if hasher:
            configured_hashers = policy.config.get("container_hashers", {})
            if key_type not in configured_hashers.get(hasher, []) or hasher not in policy.records:
                policy.container_rejections[cpp_type] = "custom native hasher is not approved for this exact key type: " + hasher
                return None
            owners.add(policy.records[hasher].module)
        elif not (key_type in PRIMITIVES - {"void"} or key_type in policy.enums or handle_target(key_type)
                  or key_type in policy.config.get("default_hash_key_types", [])):
            policy.container_rejections[cpp_type] = "no approved native default hash/equality rule for key: " + key_type
            return None
        candidates = sorted(owner for owner in owners if owners <= reachable(owner))
        if len(candidates) != 1:
            policy.container_rejections[cpp_type] = "map key/value modules have no unique acyclic owning module"
            return None
        snapshot = "NCollection_Sequence<" + key_type + ">" if family in ("NCollection_Map", "NCollection_DataMap") else None
        if snapshot and add(snapshot, depth) is None:
            policy.container_rejections[cpp_type] = "map key snapshot container is not approved"
            return None
        name = family + "_" + "_".join(re.sub(r"[^A-Za-z0-9_]", "_", value).strip("_") for value in arguments)
        name = proxy_name(name, cpp_type)
        public_aliases = sorted(alias["name"] for alias in index.get("aliases", []) if not alias.get("nested") and key(alias["type"],aliases=aliases) == cpp_type)
        instance = Instance(cpp_type, family, element, name, candidates[0], public_aliases,
                            key_type=key_type, hasher=hasher, snapshot=snapshot)
        instances[cpp_type] = instance
        return instance

    def std_instance(family: str, arguments: list[str], depth: int) -> Instance | None:
        counted = family in ("std::array", "std::bitset")
        if len(arguments) != (1 if family in ("std::bitset", "std::complex") else 2) or counted and not re.fullmatch(r"[1-9]\d*", arguments[-1]):
            return None
        arguments = [value if counted and value is arguments[-1] else key(value, True, aliases) for value in arguments]
        cpp_type = family + "<" + ", ".join(arguments) + ">"
        if cpp_type in instances:
            return instances[cpp_type]
        elements = [] if family == "std::bitset" else arguments[:1] if counted else arguments
        owners = {element_owner(value, depth) for value in elements} or {"Foundation"}
        if None in owners:
            policy.container_rejections[cpp_type] = "std value element lacks an approved independent value or Handle rule: " + cpp_type
            return None
        candidates = sorted(owner for owner in owners if owners <= reachable(owner))
        if len(candidates) != 1:
            policy.container_rejections[cpp_type] = "std value element modules have no unique acyclic owning module"
            return None
        name = family.replace("::", "_") + "_" + "_".join(re.sub(r"[^A-Za-z0-9_]", "_", value).strip("_") for value in arguments)
        instance = Instance(cpp_type, family, elements[0] if elements else "bool", proxy_name(name, cpp_type), candidates[0], [],
                            key_type=elements[1] if len(elements) == 2 else None)
        instances[cpp_type] = instance
        return instance

    def add(spelling: str, depth: int = 0) -> Instance | None:
        if handle_target(spelling):
            spelling = handle_target(spelling)
        spelling = key(spelling,aliases=aliases)
        parts = template_parts(spelling)
        if not parts or parts[0] not in configured or depth > 4 or "*" in spelling or "&" in spelling:
            return None
        family, arguments = parts
        if family in MAP_FAMILIES:
            return map_instance(family, arguments, depth)
        if family in STD_FAMILIES:
            return std_instance(family, arguments, depth)
        if len(arguments) != 1:
            return None
        element = key(arguments[0], True,aliases)
        cpp_type = family + "<" + element + ">"
        handle_managed = family in HANDLE_FAMILIES
        binding_type = "opencascade::handle<" + cpp_type + ">" if handle_managed else cpp_type
        if binding_type in instances:
            return instances[binding_type]
        module = element_owner(element, depth)
        if module is None:
            return None
        name = ("Handle_" if handle_managed else "") + family.replace("::", "_") + "_" + re.sub(r"[^A-Za-z0-9_]", "_", element).strip("_")
        name = proxy_name(name, binding_type)
        public_aliases = sorted(alias["name"] for alias in index.get("aliases", []) if not alias.get("nested") and key(alias["type"],aliases=aliases) == cpp_type)
        backing = None
        if handle_managed:
            backing = HANDLE_FAMILIES[family] + "<" + element + ">"
            if add(backing, depth) is None:
                return None
        instance = Instance(cpp_type, family, element, name, module, public_aliases, handle_managed, backing)
        instances[binding_type] = instance
        return instance

    for record in policy.records.values():
        for item in record.field_declarations:
            array = fixed_array(item.canonical_type or item.type)
            add(array[0] if array else item.type)
        for method in record.methods:
            add(method.result)
            for parameter in method.parameters:
                add(parameter.type)
        if policy.config.get('auto_container_base_instances') and (
                not record.transient or policy.config.get('auto_shared_containers')):
            for base in record.bases:
                add(base)  # A class may be the only use of its container base.
    for alias in index.get("aliases", []):
        add(alias["type"])
    for scope in index.get("scopes", []):
        for method in scope["methods"]:
            add(method["result"])
            for parameter in method["parameters"]:
                add(parameter["type"])
    names: dict[str, str] = {}
    for instance in instances.values():
        previous = names.setdefault(instance.name, instance.binding_type)
        if previous != instance.binding_type:
            raise ValueError(f"Container proxy name collision: {previous} / {instance.binding_type}")
    return CanonicalKeys(sorted(instances.items()),aliases=aliases)


def emit_instance(instance: Instance, owner_policy: str, bases=frozenset()) -> list[str]:
    from .base_views import container_base, view
    lines = _instance(instance, owner_policy)
    base = container_base(instance.family, bases)
    if base:
        typemap, member = view(instance.cpp_type, base, base, '*$self')
        start = lines.index(f'%extend {instance.cpp_type} {{')
        lines[start:start + 1] = [*typemap, lines[start], member]
    return lines


def _instance(instance: Instance, owner_policy: str) -> list[str]:
    if instance.handle_managed:
        return _handle_instance(instance, owner_policy)
    if instance.family in MAP_FAMILIES:
        return _map_instance(instance, owner_policy)
    native, name, element = instance.cpp_type, instance.family, instance.element
    if name == OPTIONAL_FAMILY:
        return _optional_instance(instance, owner_policy)
    if name in STD_FAMILIES:
        return _std_instance(instance, owner_policy)
    lines = [value_temporary(native), registry_typemaps(native, owner_policy), f"%extend {native} {{"]
    if name == "NCollection_Array1":
        lines += [constructor(native, owner_policy, name, "int lower, int upper", "lower, upper")]
    elif name == "NCollection_Array2":
        lines += [constructor(native, owner_policy, name, "int lowerRow, int upperRow, int lowerColumn, int upperColumn", "lowerRow, upperRow, lowerColumn, upperColumn")]
    else:
        lines += [constructor(native, owner_policy, name)]
    lines += [constructor(native, owner_policy, name, f"const {native}& other", "other"), destructor(name)]
    if name == "NCollection_Array2":
        lines += [f"  {element} Value(int row, int column) const {{ return $self->Value(row, column); }}"]
    elif name in ("NCollection_Array1", "NCollection_Sequence"):
        lines += [f"  {element} Value(int index) const {{ return $self->Value(index); }}"]
    elif name == "NCollection_List":
        lines += [
            f"  {element} Append(const {element}& value) {{ return $self->Append(value); }}",
            f"  {element} Prepend(const {element}& value) {{ return $self->Prepend(value); }}",
            f"  {element} First() const {{ return $self->First(); }}",
            f"  {element} Last() const {{ return $self->Last(); }}",
            f"  {element} Value(int index) const {{",
            '    if (index < 1 || index > $self->Size()) throw OCCTBinding::GuardOutOfRange("List index");',
            f"    typename {native}::Iterator item(*$self);",
            "    for (int current = 1; current < index; ++current) item.Next();",
            "    return item.Value();",
            "  }",
        ]
    lines += ["}", f"%template({instance.name}) {native};"]
    return lines


def _optional_instance(instance: Instance, owner_policy: str) -> list[str]:
    """An empty or engaged copy; Value() of an empty optional throws, never reads storage."""
    native, element = instance.cpp_type, instance.element
    lines = [value_temporary(native), registry_typemaps(native, owner_policy), f"%extend {native} {{",
             constructor(native, owner_policy, "optional"),
             constructor(native, owner_policy, "optional", f"const {element}& value", "value"),
             constructor(native, owner_policy, "optional", f"const {native}& other", "other"), destructor("optional"),
             "  bool HasValue() const { return $self->has_value(); }",
             f"  {element} Value() const {{",
             '    if (!$self->has_value()) throw OCCTBinding::GuardNullObject("Empty std::optional");',
             "    return **$self;",
             "  }",
             f"  void SetValue(const {element}& value) {{ *$self = value; }}",
             "  void Reset() { $self->reset(); }",
             "}", f"%template({instance.name}) {native};"]
    return lines


def _std_instance(instance: Instance, owner_policy: str) -> list[str]:
    """An independent copy of a std value; reads and writes cross one element at a time."""
    native, element, short = instance.cpp_type, instance.element, instance.family.removeprefix("std::")
    lines = [value_temporary(native), registry_typemaps(native, owner_policy), f"%extend {native} {{",
             constructor(native, owner_policy, short, "", "", allocation=f"new {native}{{}}"),
             constructor(native, owner_policy, short, f"const {native}& other", "other"), destructor(short)]
    if instance.family == "std::pair":
        second = instance.key_type
        lines += [constructor(native, owner_policy, short, f"const {element}& first, const {second}& second", "first, second"),
                  f"  {element} GetFirst() const {{ return $self->first; }}", f"  {second} GetSecond() const {{ return $self->second; }}",
                  f"  void SetFirst(const {element}& value) {{ $self->first = value; }}",
                  f"  void SetSecond(const {second}& value) {{ $self->second = value; }}"]
    elif instance.family == "std::complex":
        lines += [constructor(native, owner_policy, short, f"{element} real, {element} imaginary", "real, imaginary"),
                  f"  {element} Real() const {{ return $self->real(); }}", f"  {element} Imaginary() const {{ return $self->imag(); }}"]
    elif instance.family == "std::bitset":
        lines += ["  int Size() const { return static_cast<int>($self->size()); }",
                  "  bool Test(int index) const {", '    if (index < 0 || static_cast<size_t>(index) >= $self->size()) throw OCCTBinding::GuardOutOfRange("Bit index");',
                  "    return $self->test(static_cast<size_t>(index));", "  }",
                  "  void Set(int index, bool value) {", '    if (index < 0 || static_cast<size_t>(index) >= $self->size()) throw OCCTBinding::GuardOutOfRange("Bit index");',
                  "    $self->set(static_cast<size_t>(index), value);", "  }",
                  "  int Count() const { return static_cast<int>($self->count()); }"]
    else:
        guard = 'if (index < 0 || static_cast<size_t>(index) >= $self->size()) throw OCCTBinding::GuardOutOfRange("Array index"); '
        lines += ["  int Size() const { return static_cast<int>($self->size()); }",
                  f"  {element} Value(int index) const {{ {guard}return (*$self)[static_cast<size_t>(index)]; }}",
                  f"  void SetValue(int index, const {element}& value) {{ {guard}(*$self)[static_cast<size_t>(index)] = value; }}"]
    lines += ["}", f"%template({instance.name}) {native};"]
    return lines


def _map_instance(instance: Instance, owner_policy: str) -> list[str]:
    native, family, key_type, element = instance.cpp_type, instance.family, instance.key_type, instance.element
    lines = [value_temporary(native), registry_typemaps(native, owner_policy), f"%extend {native} {{",
             constructor(native, owner_policy, family),
             constructor(native, owner_policy, family, f"const {native}& other", "other"), destructor(family)]
    if family == "NCollection_DataMap":
        lines.append(f"  {element} Find(const {key_type}& key) const {{ return $self->Find(key); }}")
    elif family in ("NCollection_IndexedMap", "NCollection_IndexedDataMap"):
        lines.append(f"  {key_type} FindKey(int index) const {{ return $self->FindKey(index); }}")
        if family == "NCollection_IndexedDataMap":
            lines += [f"  {element} FindFromIndex(int index) const {{ return $self->FindFromIndex(index); }}",
                      f"  {element} FindFromKey(const {key_type}& key) const {{ return $self->FindFromKey(key); }}"]
    if instance.snapshot:
        lines += [f"  {instance.snapshot} KeysSnapshot() const {{",
                  f"    {instance.snapshot} result;",
                  f"    for (typename {native}::Iterator item(*$self); item.More(); item.Next()) result.Append(item.Key());",
                  "    return result;", "  }"]
    lines += ["}", f"%template({instance.name}) {native};"]
    return lines


def value_temporary(native: str) -> str:
    # The default constructor can allocate (e.g. a native allocator Handle).
    # Construct a temporary from its actual value only; reject unsafe teardown.
    return f'''%feature("valuewrapper") {native};
%{{ static_assert(std::is_nothrow_destructible_v<{native}>, "Container value temporary destruction must not throw"); %}}'''


def _handle_instance(instance: Instance, owner_policy: str) -> list[str]:
    native, handle, element = instance.cpp_type, instance.binding_type, instance.element
    lines = [registry_typemaps(handle, owner_policy), f"%extend {handle} {{",
             constructor(handle, owner_policy, "handle"),
             constructor(handle, owner_policy, "handle", f"const {handle}& other", "other"), destructor("handle"),
             f"  {handle} Share() const {{ return *$self; }}",
             f"  bool IsSameHandle(const {handle}& other) const {{ return *$self == other; }}",
             "  opencascade::handle<Standard_Transient> AsStandard_Transient() const { return opencascade::handle<Standard_Transient>(*$self); }",
             f"  static {handle} DownCast(const opencascade::handle<Standard_Transient>& other) {{ return {handle}::DownCast(other); }}",
             f"  static {handle} Create(const {instance.backing}& values) {{ return {handle}(new {native}(values)); }}"]
    guard = 'if ($self->IsNull()) throw OCCTBinding::GuardNullObject("Null OCCT Handle container"); '

    def method(result: str, name: str, parameters: str = "", arguments: str = "", const: bool = True):
        target = f"static_cast<const {native}&>(**$self)." if const else "(*$self)->"
        lines.append(f"  {result} {name}({parameters})" + (" const" if const else "") + " { " + guard
                     + ("return " if result != "void" else "") + target + name + "(" + arguments + "); }")

    if instance.family == "NCollection_HArray1":
        lines.append(f"  static {handle} Create(int lower, int upper) {{ return {handle}(new {native}(lower, upper)); }}")
        for name in ("Lower", "Upper", "Length"):
            method("int", name)
        method(element, "Value", "int index", "index")
        method("void", "SetValue", f"int index, const {element}& value", "index, value", False)
        method(instance.backing, "Array1")
    elif instance.family == "NCollection_HArray2":
        lines.append(f"  static {handle} Create(int lowerRow, int upperRow, int lowerColumn, int upperColumn) {{ return {handle}(new {native}(lowerRow, upperRow, lowerColumn, upperColumn)); }}")
        for name in ("LowerRow", "UpperRow", "LowerCol", "UpperCol", "NbRows", "NbColumns", "Length"):
            method("int", name)
        method(element, "Value", "int row, int column", "row, column")
        method("void", "SetValue", f"int row, int column, const {element}& value", "row, column, value", False)
        method(instance.backing, "Array2")
    else:
        lines.append(f"  static {handle} Create() {{ return {handle}(new {native}()); }}")
        method("int", "Length")
        method("bool", "IsEmpty")
        method(element, "Value", "int index", "index")
        method("void", "SetValue", f"int index, const {element}& value", "index, value", False)
        for name in ("Append", "Prepend"):
            method("void", name, f"const {element}& value", "value", False)
        method("void", "Remove", "int index", "index", False)
        method("void", "Clear", const=False)
        method(instance.backing, "Sequence")
    lines += ["}", f"%template({instance.name}) {handle};"]
    return lines
