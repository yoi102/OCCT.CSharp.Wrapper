"""Reusable binding rules: policy is per category, never per migrated class."""
from __future__ import annotations

from dataclasses import dataclass
import fnmatch
import re

from .model import Method, Parameter, Record
from .enum_abi import storage as enum_storage
from .array_fields import fixed_array, extent_name
from . import raw_pointers


PRIMITIVES = {
    "void", "bool", "char", "signed char", "unsigned char", "short", "unsigned short",
    "int", "unsigned int", "long", "unsigned long", "long long", "unsigned long long",
    "float", "double", "size_t", "std::size_t", "ptrdiff_t", "std::ptrdiff_t",
    "int8_t", "uint8_t", "int16_t", "uint16_t", "int32_t", "uint32_t", "int64_t", "uint64_t",
    # D179: one UTF-16 code unit (C# char) and a 32-bit code value (C# uint); NativeUnicodeChar.i.
    "char16_t", "char32_t",
}

OPERATOR_NAMES = {
    'operator()': 'OperatorCall',
    'operator[]': 'OperatorIndex',
    'operator=': 'OperatorAssign', 'operator&': 'OperatorAnd', 'operator&=': 'OperatorAndAssign',
    'operator<<': 'OperatorShiftLeft', 'operator>>': 'OperatorShiftRight',
    'operator<<=': 'OperatorShiftLeftAssign', 'operator>>=': 'OperatorShiftRightAssign',
    'operator++': 'OperatorIncrement', 'operator--': 'OperatorDecrement',
    'operator+': 'OperatorAdd', 'operator-': 'OperatorSubtract',
    'operator*': 'OperatorMultiply', 'operator/': 'OperatorDivide',
    'operator%': 'OperatorRemainder', 'operator==': 'OperatorEqual',
    'operator!=': 'OperatorNotEqual', 'operator<': 'OperatorLess',
    'operator<=': 'OperatorLessOrEqual', 'operator>': 'OperatorGreater',
    'operator>=': 'OperatorGreaterOrEqual', 'operator+=': 'OperatorAddAssign',
    'operator-=': 'OperatorSubtractAssign', 'operator*=': 'OperatorMultiplyAssign',
    'operator/=': 'OperatorDivideAssign', 'operator%=': 'OperatorRemainderAssign',
    'operator!': 'OperatorNot', 'operator~': 'OperatorComplement',
    'operator^': 'OperatorXor', 'operator|': 'OperatorOr',
    'operator^=': 'OperatorXorAssign', 'operator|=': 'OperatorOrAssign',
}


CSHARP_KEYWORDS = {'abstract', 'as', 'base', 'bool', 'break', 'byte', 'case', 'catch', 'char', 'checked', 'class', 'const',
                   'continue', 'decimal', 'default', 'delegate', 'do', 'double', 'else', 'enum', 'event', 'explicit', 'extern',
                   'false', 'finally', 'fixed', 'float', 'for', 'foreach', 'goto', 'if', 'implicit', 'in', 'int', 'interface',
                   'internal', 'is', 'lock', 'long', 'namespace', 'new', 'null', 'object', 'operator', 'out', 'override',
                   'params', 'private', 'protected', 'public', 'readonly', 'ref', 'return', 'sbyte', 'sealed', 'short',
                   'sizeof', 'stackalloc', 'static', 'string', 'struct', 'switch', 'this', 'throw', 'true', 'try', 'typeof',
                   'uint', 'ulong', 'unchecked', 'unsafe', 'ushort', 'using', 'virtual', 'void', 'volatile', 'while'}


# D179 batch 7: C++ variadic calls. The text of a printf-style call is already formatted by the
# caller; counted calls pass the values of one array, 32 at most.
_ITEMS = lambda call: 'OCCTBinding::VariadicCount({name}), ' + ', '.join(f'OCCTBinding::{call}({{name}}, {i})' for i in range(32))
VARIADIC = {'Printf': (0, None, '"%s", {name}'), 'Fprintf': (1, None, '"%s", {name}'), 'Sprintf': (1, None, '"%s", {name}'),
            'DumpRealValues': (1, 'const NCollection_Array1<double> &', _ITEMS('VariadicItem')),
            'DumpCharacterValues': (1, 'const NCollection_Array1<TCollection_AsciiString> &', _ITEMS('VariadicText')),
            'InitRealValues': (2, 'NCollection_Array1<double> &', _ITEMS('VariadicPointer'))}
NO_DESTRUCTOR = ('owning value destructor has no visible definition or installed native export',
                 # Members that need unexported internals are listed one by one in native-linkage.json.
                 'nested template instance of a class with no installed native export; its inline members may call unexported internals',
                 'nested view of a class with no installed native export; its inline helpers may call unexported internals')
NO_DELETE = ('allocator-owned type has no valid ordinary delete expression',)


def bare(spelling: str) -> str:
    # Strip only the outer cv/reference qualifiers. Removing const inside a
    # template would silently turn handle<const T> into mutable handle<T>.
    value = spelling.strip()
    value = re.sub(r"^(?:(?:const|volatile|enum)\s+)+", "", value)
    previous = None
    while value != previous:
        previous = value
        value = re.sub(r"(?:\s*&&?|\s+(?:const|volatile))\s*$", "", value).strip()
    return value


def handle_target(spelling: str) -> str | None:
    value = bare(spelling)
    prefix = "opencascade::handle<"
    return value[len(prefix):-1].strip() if value.startswith(prefix) and value.endswith(">") else None


def references(spelling: str, names: set[str]) -> set[str]:
    # Tokenize a type spelling already produced by Clang. This does not parse source declarations.
    result = set()
    for token in re.finditer(r'[A-Za-z_]\w*(?:::[A-Za-z_]\w*)*', spelling):
        end = token.end()
        if end < len(spelling) and spelling[end] == '<':
            depth = 0
            for position in range(end, len(spelling)):
                if spelling[position] == '<':
                    depth += 1
                elif spelling[position] == '>':
                    depth -= 1
                    if not depth:
                        end = position + 1
                        break
        concrete = spelling[token.start():end]
        if concrete in names:
            result.add(concrete)
        elif token.group() in names:
            result.add(token.group())
    return result


def enum_reason(item: dict, rid: str = 'win-x64') -> str | None:
    if item.get('nested') and '::' not in item['name']:
        return 'nested enum is missing its qualified native owner identity'
    if item.get("template"):
        return "enum in an uninstantiated template needs an explicit concrete instantiation"
    if enum_storage(item, rid) is None:
        return "enum storage width/signedness or constants need a measured supported ABI rule"
    return None


# D187: a member of a class template instance whose body does not compile for that instance
# (IntPolyh_Array<IntPolyh_Edge>::Dump calls the element's Dump() without its argument).
UNINSTANTIABLE_REASON = 'member body does not compile for this class template instance; not callable in C++'


# D179 function-pointer fields (the OpenGl_GlFunctions entry-point table).
FUNCTION_ADDRESS = 'OCCTBinding::FunctionAddress'
FUNCTION_POINTER = re.compile(r'[^()]+\(\*\)\([^()]*\)(?:\s*__attribute__\(\(\w+\)\))?')


@dataclass
class BindingMethod:
    method: Method
    result: str
    parameters: list[Parameter]
    reason: str | None = None
    copy_return: bool = False
    stream_capture: bool = False
    stream_alias: dict | None = None
    stream_arguments: dict | None = None
    parameter_alternatives: list[list[Parameter]] | None = None
    managed_name: str | None = None
    buffer_view: dict | None = None
    argument_vector: dict | None = None
    semantic_adapter: dict | None = None
    transient_bridge: dict | None = None
    immutable_cstring: dict | None = None
    iterator_guard: dict | None = None
    dynamic_numeric: dict | None = None
    exception_storage: bool = False
    exception_cstring: dict | None = None
    overload_aliases: dict | None = None
    native_default_expressions: dict | None = None
    fixed_array_arguments: dict | None = None
    owned_cstring: dict | None = None
    retained_cstring: dict | None = None
    scalar_reference: dict | None = None
    scalar_reference_value: str | None = None
    omitted_default_parameters: list[dict] | None = None
    bounded_stream: str | None = None
    value_reference: dict | None = None
    value_reference_pending: dict | None = None
    handle_reference: dict | None = None
    mutable_view: dict | None = None
    call_borrowed_transients: dict | None = None
    transient_reference_return: dict | None = None
    utf16_arguments: list | None = None
    rvalue_copies: dict | None = None
    moved: list | None = None
    adopted_copies: list | None = None
    argument_expressions: dict | None = None
    result_expression: str | None = None
    reference_result: bool = False
    owned_result: bool = False
    borrowed_result: bool = False
    borrowed_factory: list | None = None
    utf16_return: bool = False
    string_view_arguments: list | None = None
    string_view_return: bool = False
    assignment_copy: dict | None = None
    reviewed_inputs: list | None = None
    function_address: bool = False
    raw_pointers: dict | None = None
    raw_pointer_return: bool = False
    raw_address_field: bool = False
    field_address: bool = False  # the address of a field whose type has no mapping
    retained_shares: list | None = None  # Handle/stream arguments held through shared copies
    retained_parents: list | None = None  # value arguments the receiver depends on
    inherited_parents: list | None = None  # arguments whose own dependencies the receiver takes over (D186)
    result_owners: list | None = None  # arguments of a static method that the result points into (D186)
    transferred: list | None = None  # object pointers the receiver deletes (D186)
    kept_shares: list | None = None  # Handle arguments whose object the receiver points to (D186)
    result_share: bool = False  # the returned object points to the receiver (D186)
    dependent_arguments: list | None = None  # value arguments that point back to the receiver (D186)
    holding_arguments: list | None = None  # Handle arguments whose object points back to the receiver (D186)

    @property
    def name(self) -> str:
        return self.managed_name or self.method.name


# D179 batch 5: containers whose copy duplicates every element (their allocator is shared).
OWNED_ELEMENTS = {'std::optional': 1, 'std::array': 1, 'std::vector': 1, 'std::pair': 2,
                  **{'NCollection_' + name: 1 for name in ('List', 'Sequence', 'DynamicArray', 'LinearVector', 'Array1', 'Array2',
                                                           'Map', 'IndexedMap', 'FlatMap', 'OrderedMap', 'PackedMap')},
                  **{'NCollection_' + name: 2 for name in ('DataMap', 'IndexedDataMap', 'FlatDataMap', 'OrderedDataMap', 'DoubleMap')}}
ITERATOR_STORAGE = re.compile(r'(?:^NCollection_(?:\w*Iterator)<|::(?:\w*Iterator|iterator|const_iterator)(?:<.*>)?$)')
# D179 batch 6: bases outside the OCCT index, whose own members are no OCCT API. A class keeps its
# members without them; only the managed conversion to such a base does not exist.
EXTERNAL_BASE = re.compile(r'(?:vtk\w+|std::.+|rapidjson::.+|stepFlexLexer|(?:BVH|NCollection)_\w+<.*|opencascade::handle<.*|'
                           r'(?:\w+::)?NodeEntry|Standard_ErrorHandler::Callback)')
UNPROVEN_STORAGE = ('complete concrete value storage is not indexed', 'nested storage field lacks a compiler semantic identity',
                    'nested retained-owner subobject needs an explicit recursive ownership mapping')
BORROWED_STORAGE = 'nested pointer/reference/Handle storage requires an explicit retained-owner mapping'


def owned_elements(spelling):
    """Element types of an owning container spelling (hashers and extents dropped), else None."""
    from .containers import template_parts
    parts = template_parts(spelling)
    count = OWNED_ELEMENTS.get(parts[0]) if parts else None
    return parts[1][:count] if count and len(parts[1]) >= count else None


class Policy:
    def __init__(self, config: dict, records: list[Record], enums: list[dict]):
        self.config = config
        self.records = {record.qualified_name: record for record in records}
        self.excluded_enums = {item["name"]: reason for item in enums if (reason := enum_reason(item, config.get('rid', 'win-x64')))}
        self.enums = {item["name"]: item for item in enums if item["name"] not in self.excluded_enums}
        self.excluded_types: dict[str, str] = {}
        self.borrowing_types: set[str] = set()
        self.containers: dict = {}
        self.container_rejections: dict[str, str] = {}
        self.buffer_views: dict[tuple[str,str],dict] = {}
        self.argument_vectors: dict[tuple[str,str],dict] = {}
        self.kept_references = None
        self.transient_bridges: dict[tuple[str,str],dict] = {}
        self.immutable_cstrings: dict[str,dict] = {}
        self.iterator_guards: dict[tuple[str,str],dict] = {}
        # D179 batch 7: a base that is a private member template instance cannot be named. The class
        # keeps its nearest indexed ancestor instead; the bridge's Handle conversion proves it.
        for pattern, ancestor in config.get('base_replacements', {}).items():
            for record in self.records.values():
                if ancestor in self.records:
                    record.bases = [ancestor if base not in self.records and re.fullmatch(pattern, base) else base for base in record.bases]
        self._mark_transients()
        unlinked_copies: set[str] = set()
        for name in config.get('uncopyable_types', {}):
            # D186: the implicit copy constructor copies a pointer that both destructors free.
            if name in self.records:
                self.records[name].copyable = False
                unlinked_copies.add(name)
        for name, record in self.records.items():
            # A declared copy constructor without any reachable body passes is_copy_constructible but cannot link.
            if not record.transient and record.copyable and any(
                    method.kind == 'CXXConstructorDecl' and method.linkage == 'missing_native_definition' and len(method.parameters) == 1
                    and method.parameters[0].type in (f'const {name} &', f'const {record.name} &') for method in record.methods):
                record.copyable = False
                unlinked_copies.add(name)
        # An implicit copy constructor copies every base and member, so it needs their bodies too.
        changed = bool(unlinked_copies) and bool(config.get('auto_rvalue_constructors'))
        while changed:
            changed = False
            for name, record in self.records.items():
                if (record.transient or not record.copyable or any(
                        method.kind == 'CXXConstructorDecl' and len(method.parameters) == 1
                        and method.parameters[0].type in (f'const {name} &', f'const {record.name} &') for method in record.methods)):
                    continue
                parts = [*(record.storage_bases or record.bases), *record.bases,
                         *(re.sub(r'\[\d*\]', '', f.canonical_type or f.type).strip() for f in record.storage_fields if not f.static)]
                if any(part in unlinked_copies for part in parts):
                    record.copyable = False
                    unlinked_copies.add(name)
                    changed = True
        pointer_free = lambda name: False
        if config.get('auto_pointer_free_iterators'):
            # D179: an Iterator/view type whose complete storage holds no pointer or
            # reference to a class object is an ordinary independent value.
            from .auto_borrowed_transients import Storage, _object_pointer_free
            storage = Storage(self)
            pointer_free = lambda name: _object_pointer_free(self, storage, name)
        for name, record in self.records.items():
            record.allocation_reason = self._allocation_reason(record)
            nested_reason = self._nested_reason(record) if record.nested else None
            reason = (
                "explicit infrastructure exclusion" if name in config["exclude_types"] else
                "unapproved class template" if record.template else
                nested_reason if nested_reason else
                "nested template instance of a class with no installed native export; its inline members may call unexported internals"
                    if self._unexported_outer_instance(record) else
                "owning value destructor has no visible definition or installed native export" if not record.transient and record.public_destructor and any(
                    method.kind == "CXXDestructorDecl" and method.linkage == "missing_native_definition" for method in record.methods) else
                "allocator-owned type has no valid ordinary delete expression" if not record.transient and record.public_destructor and not record.heap_deletable else
                "iterator/view requires an explicit retained-owner policy" if record.name.endswith("Iterator")
                    and name not in config.get('qualified_owned_iterators', set())
                    # A reference-counted iterator is an object of its own; its Handle keeps it, and a
                    # constructor argument it depends on is held by that Handle's proxy.
                    and not (record.transient and config.get('auto_retained_parent_values')) and not pointer_free(name) else None
            )
            if (reason and config.get('auto_opaque_values') and record.abstract and not record.transient
                    and reason.startswith('nested pointer/reference/Handle storage requires an explicit retained-owner mapping')):
                reason = None  # D179 batch 7: an abstract class is never constructed or copied through its proxy.
            if (reason and config.get('auto_borrowed_views') and not record.transient and record.public_destructor
                    and not record.abstract and name not in config.get('retained_value_owners', {})
                    and (reason == 'iterator/view requires an explicit retained-owner policy'
                         or reason.startswith('nested pointer/reference/Handle storage requires an explicit retained-owner mapping')
                         # Storage nobody can see may point elsewhere: a view is the conservative reading of it.
                         or config.get('auto_external_bases') and reason.startswith(UNPROVEN_STORAGE)
                         and all(base in self.records or EXTERNAL_BASE.fullmatch(base) for base in record.bases))):
                # D179: a value that points into another object's storage is admitted as a
                # borrowed view; generated code registers it with the proxies it borrows from.
                outer = self.records.get(name.rpartition('::')[0]) if record.nested else None
                reason = (
                    "nested view of a class with no installed native export; its inline helpers may call unexported internals"
                    if outer is not None and outer.methods and not any(m.linkage == 'installed_native_export' for m in outer.methods)
                    and not (config.get('auto_inline_outer_views') and not any(
                        m.linkage == 'missing_native_definition' for row in (outer, record) for m in row.methods)) else
                    "owning value destructor has no visible definition or installed native export" if any(
                        method.kind == "CXXDestructorDecl" and method.linkage == "missing_native_definition" for method in record.methods) else
                    "allocator-owned type has no valid ordinary delete expression" if not record.heap_deletable else None)
                if reason is None:
                    self.borrowing_types.add(name)
            if (config.get('auto_global_lifetimes') and reason in NO_DESTRUCTOR + NO_DELETE and not record.support_kind
                    and name not in config.get('retained_value_owners', {})):
                # No by-value use (public_destructor), but a whole class otherwise.
                record.lifetime = 'global' if reason in NO_DELETE else 'undestroyable'
                record.public_destructor, reason = False, None
            if any(method.kind == 'CXXConstructorDecl' and not method.parameters and method.signature in config.get('defective_members', {})
                   for method in record.methods):
                # D179 batch 9: nor may the implicit-default fallback (a value or Handle Create()) call it.
                record.default_constructible = False
            if name in config.get('scope_bound_types', {}):
                # D179 batch 12: a construction must live in one C++ scope on one thread (Standard_ErrorHandler
                # links itself into a thread_local stack); a proxy's lifetime and finalizer thread cannot keep it.
                record.default_constructible = record.copyable = False
            if reason is None and name in config.get('process_terminating_destructors', {}):
                # D179 batch 8: the destructor ends the process (Draw_Interpretor calls Tcl_Exit(0)), so a
                # proxy never runs it, and no copy can run it either. Each constructed object is kept.
                record.lifetime, record.public_destructor = 'undestroyable', False
                record.copyable = False
            if reason:
                self.excluded_types[name] = reason
        if config.get('auto_handle_bases'):
            # D179 batch 6: opencascade::handle<T> has no inheritable value proxy. A class that only
            # derives from one (Handle_Standard_Type, NCollection_Handle<T>) is an ordinary value
            # owning that reference; AsHandle() returns the Handle itself.
            for record in self.records.values():
                handles = [base for base in record.bases if (target := handle_target(base)) and '*' not in base
                           and target in self.records and self.records[target].transient]
                if handles and not record.transient:
                    record.handle_bases = handles
                    record.bases = [base for base in record.bases if base not in handles]
        changed = True
        while changed:
            # The implicit special members of a derived class use those of its base.
            changed = False
            for record in self.records.values():
                if (not record.lifetime and not record.transient and any(
                        getattr(self.records.get(base), 'lifetime', None) == 'undestroyable' for base in record.bases)
                        and not any(method.kind == 'CXXDestructorDecl' for method in record.methods)):
                    record.lifetime, record.public_destructor, changed = 'undestroyable', False, True
                    record.copyable = record.default_constructible = False
        # A visible class cannot inherit an absent proxy.
        changed = True
        while changed:
            changed = False
            for name, record in self.records.items():
                missing_bases = [base for base in record.bases if base not in self.records or base in self.excluded_types]
                if name not in self.excluded_types and missing_bases:
                    self.excluded_types[name] = "base type is absent or excluded: " + ", ".join(missing_bases)
                    changed = True

    def _allocation_reason(self, record: Record) -> str | None:
        operators = [method for method in record.methods if method.name == "operator new"]
        if operators:
            if any(method.access == "public" and not method.deleted and method.parameters
                   and all(p.default is not None for p in method.parameters[1:]) for method in operators):
                return None
            return "class-specific allocation requires an explicit allocator/retained-owner rule; ordinary new is unavailable"
        return next((reason for base in record.bases if base in self.records
                     if (reason := self._allocation_reason(self.records[base]))), None)

    def can_static_facade(self, record: Record) -> bool:
        # Static calls need no owning instance, allocator or destructor. Keep
        # excluded instance/value types excluded in parameters and results.
        return (record.qualified_name in self.excluded_types and not record.template
                and record.qualified_name not in self.config['exclude_types']
                and (not record.nested or record.nested_public))

    def _uninstantiable(self, method) -> bool:
        """D187: the alias-instance probe recorded the member as one whose body does not compile."""
        members = getattr(self, '_uninstantiable_members', None)
        if members is None:
            members = self._uninstantiable_members = {
                (record.qualified_name, name) for record in self.records.values()
                for name in (record.concrete_template or {}).get('uninstantiable_members', ())}
        end = method.signature.rfind('::' + method.name + '(')
        return bool(members) and end > 0 and (method.signature[:end], method.name) in members

    def _dereference(self, record, method) -> bool:
        """D179 batch 5: an iterator's unary * and -> are ordinary calls. The * result follows the
        reference rules (an independent copy or a Handle); a -> pointer is an address. Dereferencing
        an exhausted or default-constructed iterator is undefined behavior, as in C++."""
        return bool(self.config.get('auto_dereference_operators') and record is not None and not method.static
                    and not method.parameters and method.name in ('operator*', 'operator->'))

    def _unexported_outer_instance(self, record: Record) -> bool:
        """An instance of a member template (step::parser::basic_symbol<by_kind>) whose outer
        class is compiled out of line but not exported: the instance's visible members and
        destructor may call the outer's unexported bodies, and some of its own are absent."""
        if not record.concrete_template or record.transient:
            return False
        from .alias_instances import enclosing_scopes
        scopes = enclosing_scopes(record.qualified_name)
        outer = self.records.get(scopes[1]) if len(scopes) > 1 else None
        if outer is not None and outer.concrete_template:
            return False  # A member of a header-only instance has no unexported outer body to call.
        missing = lambda row: any(m.linkage == 'missing_native_definition' for m in row.methods)
        return bool(outer and missing(outer) and missing(record)
                    and not any(m.linkage == 'installed_native_export' for m in outer.methods))

    def _nested_reason(self, record: Record) -> str | None:
        if not record.nested_public:
            return 'nested record public accessibility chain has not been indexed'
        if not record.traits_measured:
            return 'nested record construction/copy/delete traits have not been measured'
        if record.transient:
            return None  # The normal intrusive Handle/owner-registry rules apply.

        def independent(value: str, active: tuple[str, ...]) -> str | None:
            if value in PRIMITIVES or value in self.enums or value == 'std::string':
                return None
            if value in self.config.get('qualified_inline_template_storage', set()):
                return None
            if self.config.get('auto_nested_container_storage'):
                # D179 batch 5: a deep-copying container owns its elements; an iterator
                # points into one and is admitted only as a borrowed view.
                if active and value not in self.records and ITERATOR_STORAGE.search(value):
                    return BORROWED_STORAGE + ': ' + value
                elements = owned_elements(value)
                if elements is not None:
                    for element in elements:
                        if handle_target(element) and '*' not in element and '&' not in element and self.config.get('auto_nested_handle_storage'):
                            continue
                        if '*' in element or '&' in element or handle_target(element):
                            return BORROWED_STORAGE + ': ' + value
                        if reason := independent(bare(element), (*active, value)):
                            return reason
                    return None
            if value in active:
                return 'recursive value storage identity cannot be established'
            row = self.records.get(value)
            if not row or row.template or not row.storage_complete:
                return 'complete concrete value storage is not indexed: ' + value
            if value in self.config.get('qualified_owned_storage', set()):
                return None
            if value in self.config.get('retained_value_owners', {}) or row.transient:
                return 'nested retained-owner subobject needs an explicit recursive ownership mapping: ' + value
            for base in row.storage_bases:
                if reason := independent(bare(base), (*active, value)):
                    return reason
            for field in row.storage_fields:
                spelling = field.canonical_type
                if spelling is None and self.config.get('auto_nested_container_storage') and (
                        bare(field.type) in PRIMITIVES or '*' in field.type):
                    spelling = field.type  # An instance field without a semantic record, whose spelling needs no lookup.
                if spelling is None:
                    return 'nested storage field lacks a compiler semantic identity: ' + value + '::' + field.name
                if handle_target(spelling) and '*' not in spelling and '&' not in spelling and self.config.get('auto_nested_handle_storage'):
                    continue  # D179: a Handle member owns a reference count, exactly as in a top-level value.
                if '*' in spelling or '&' in spelling or handle_target(spelling):
                    return 'nested pointer/reference/Handle storage requires an explicit retained-owner mapping: ' + value + '::' + field.name
                # Embedded fixed arrays own their elements; this does not add
                # an array field accessor or permit a borrowed array API.
                element = re.sub(r'\[\d+\]', '', spelling)
                if reason := independent(bare(element), (*active, value)):
                    return reason
            return None

        return independent(record.qualified_name, ())

    def visible_fields(self, record: Record) -> list[tuple]:
        result = {}
        if record.transient:
            for base in record.bases:
                if base in self.records:
                    for item, owner in self.visible_fields(self.records[base]):
                        if item.name not in record.hidden_names:
                            result[item.name] = (item, owner)
        for item in record.field_declarations:
            result[item.name] = (item, record.qualified_name)
        return list(result.values())

    def field_methods(self, record: Record) -> list[BindingMethod]:
        bindings = []
        for item, owner in self.visible_fields(record):
            array = fixed_array(item.canonical_type or item.type)
            value = bare(array[0] if array else item.type)
            dimensions = array[1] if array else []
            reason = None
            function_address = bool(self.config.get('auto_function_address_fields') and not array and not item.static
                                    and FUNCTION_POINTER.fullmatch(item.canonical_type or item.type))
            raw_address = not function_address and not array and not item.static and raw_pointers.field(self, item.canonical_type or item.type)
            if (function_address or raw_address) and item.readable and item.writable is not None:
                pass  # Read below as an address; the copy/value rules do not apply to a function pointer.
            elif not value or value == 'void':
                reason = 'field has no usable concrete native value type'
            elif '&' in item.type:
                reason = 'reference field requires an explicit retained-owner/aliasing protocol'
            elif array and item.array_extents != dimensions:
                reason = 'array element expressions and extents have not been measured by the actual compiler'
            elif item.static and not item.definition_available and item.linkage != 'installed_native_export':
                reason = 'static field has no visible inline definition or installed native data export'
            elif item.readable is None or item.writable is None:
                reason = 'field read/write expressions have not been measured by the actual compiler'
            elif not item.readable:
                reason = 'field cannot be read as an independent value by the native copy expression'
            for write in (False, True):
                if write and item.writable is False:
                    continue  # The compiler proves there is no native whole-field assignment operation.
                name = ('SetField_' if write else 'GetField_') + item.name
                if any(method.name == name for method in self.visible_methods(record)):
                    raise ValueError('Native method collides with a generated field accessor: ' + record.qualified_name + '::' + name)
                if dimensions and (any(method.name == extent_name(item.name) for method in self.visible_methods(record)) or
                                   any('GetField_' + other.name == extent_name(item.name) for other, _ in self.visible_fields(record))):
                    raise ValueError('Array extent helper name collides with a native member: ' + record.qualified_name + '::' + extent_name(item.name))
                parameter_type = value if value in PRIMITIVES or value in self.enums else 'const ' + value + ' &'
                indices = [Parameter('index' + str(axis), 'long long') for axis in range(len(dimensions))]
                address = function_address and not dimensions
                if address:
                    parameter_type = FUNCTION_ADDRESS
                elif raw_address:
                    parameter_type = raw_pointers.ADDRESS
                method = Method(name, 'FieldWrite' if write else 'FieldRead',
                    'void' if write else FUNCTION_ADDRESS if address else raw_pointers.ADDRESS if raw_address else value,
                    [*indices, Parameter('value', parameter_type)] if write else indices,
                    record.qualified_name + '::' + item.name + (' [set]' if write else ' [get]'),
                    static=item.static, const=not write and not item.static, definition_available=True,
                    native_toolkits=item.native_toolkits, field_name=item.name, field_owner=owner, field_extents=dimensions)
                binding = self.method(record, method)
                binding.reason = reason or binding.reason
                if address:
                    # D179: a function-pointer field is read and assigned as its entry address
                    # (C# nint). The wrapper never calls through it; an address that is not a
                    # function of exactly this signature is the caller's documented risk.
                    binding.function_address = True
                    binding.reason = reason
                elif raw_address:
                    # D179: a pointer field is read and assigned as a caller-owned address.
                    binding.raw_address_field = True
                    binding.reason = reason
                elif binding.reason and self.config.get('auto_opaque_values') and not array and not item.static and item.writable is not None:
                    self._opaque_field(item, value, method, binding)
                bindings.append(binding)
        return bindings

    def _opaque_field(self, item, value, method, binding) -> None:
        """D179 batch 7: a field no value rule maps. An object with a proxy is read as a non-owning
        proxy of the field itself; anything else is the address of the field (read) or of an
        object of the field's own type (assignment), for which the caller is responsible."""
        write = method.kind == 'FieldWrite'
        reason = re.sub(r'^parameter \w+: ', '', binding.reason)
        viewed = not write and reason in ('reference field requires an explicit retained-owner/aliasing protocol',
                                          'field cannot be read as an independent value by the native copy expression')
        if reason == raw_pointers.FUNCTION_REASON and item.readable:
            binding.function_address, binding.reason = True, None
            binding.result = 'void' if write else FUNCTION_ADDRESS
            if write:
                binding.parameters = [Parameter('value', FUNCTION_ADDRESS)]
            return
        target = self.records.get(value)
        if write and reason == 'reference field requires an explicit retained-owner/aliasing protocol' and item.writable:
            # Assignment goes through the reference to the object it refers to.
            binding.field_address, binding.reason, binding.result = True, None, 'void'
            binding.parameters = [Parameter('value', raw_pointers.ADDRESS)]
            return
        if (viewed and target is not None and value not in self.excluded_types and not target.transient and not target.support_kind
                and value not in self.config.get('retained_value_owners', {})):
            binding.result, binding.reference_result, binding.reason = value + ' &', True, None
        elif viewed or item.readable and reason.startswith('type is not present in the indexed/approved surface: '):
            binding.field_address, binding.reason = True, None
            binding.result = 'void' if write else raw_pointers.ADDRESS
            if write:
                binding.parameters = [Parameter('value', raw_pointers.ADDRESS)]

    def _variadic_parameters(self, method: Method) -> dict[int, tuple[str, str]] | None:
        """The fixed parameters that carry a variadic call's values: index -> (type, argument text)."""
        rule = VARIADIC.get(method.name) if self.config.get('auto_opaque_values') else None
        if rule is None:
            return None
        index, kind, text = rule
        if index >= len(method.parameters):
            return None
        name = method.parameters[index].name
        return {index: (kind or method.parameters[index].type, text.replace('{name}', name))}

    def _mark_transients(self) -> None:
        root = self.config["type_policy"]["transient_root"]
        active: set[str] = set()

        def mark(record: Record) -> bool:
            if record.qualified_name in active:
                raise ValueError("Cyclic C++ inheritance: " + record.qualified_name)
            if record.transient:
                return True
            active.add(record.qualified_name)
            record.transient = record.qualified_name == root or any(base == root or (base in self.records and mark(self.records[base])) for base in record.bases)
            active.remove(record.qualified_name)
            return record.transient

        for record in self.records.values():
            mark(record)

    def transient_ancestors(self, record) -> set[str]:
        """Every direct and indirect transient base a Handle proxy of the record converts to."""
        ancestors: set[str] = set()
        pending = list(record.bases) if record.transient else []
        while pending:
            base = pending.pop()
            if base in ancestors or base not in self.records or not self.records[base].transient:
                continue
            ancestors.add(base)
            pending.extend(self.records[base].bases)
        return ancestors

    def container(self, spelling: str):
        from .containers import key
        return self.containers.get(key(spelling))

    def type_reason(self, spelling: str, parameter: bool = False) -> str | None:
        value = bare(spelling)
        if parameter and value in getattr(self,'fixed_array_types',set()) and spelling.endswith(' &'):
            return None
        if parameter and spelling == 'const OCCTBinding::Utf8Arguments &':
            return None
        if parameter and spelling == 'const OCCTBinding::Utf8Symbol &' and self.config.get('retained_cstring_inputs'):
            return None
        if spelling == 'OCCTBinding::NullableUtf8':
            return 'internal nullable UTF-8 snapshot has no input mapping' if parameter else None
        if spelling == FUNCTION_ADDRESS and self.config.get('auto_function_address_fields'):
            return None
        if value in raw_pointers.TYPES and self.config.get('auto_raw_pointers'):
            return None
        if spelling == 'OCCTBinding::CapturedStreamBytes':
            return 'internal captured stream bytes have no input mapping' if parameter else None
        if value=='OCCTBinding::NativeMemoryStream' and self.config.get('native_memory_streams'):
            return None
        if value == raw_pointers.OBJECT and self.config.get('auto_opaque_values'):
            return None
        if "&&" in spelling:
            return "rvalue reference has no ownership-transfer rule"
        if any(part in spelling for part in ("(*", "(&", "(^", "[", "...")):
            return "function pointer, array extent, or variadic type is not approved"
        if "*" in re.sub(r"<.*>", "", spelling):
            if parameter and re.fullmatch(r"(?:const\s+char|char\s+const)\s*\*", spelling.strip()):
                return None
            return "raw pointer is not approved"
        target = handle_target(spelling)
        if target:
            if self.container(spelling):
                return None
            if target not in self.records or target in self.excluded_types or not self.records[target].transient:
                return "Handle target is absent, excluded, or not reference-counted"
            return None
        if value in PRIMITIVES or value == "std::string" or value in self.enums:
            # Enums use width-specific native temporaries and explicit copy-back;
            # EnumReferences.i supplies the signed-int32 fallback.
            return None
        if value in self.excluded_enums:
            return self.excluded_enums[value]
        if self.container(spelling):
            return None
        from .containers import key
        if key(spelling) in self.container_rejections:
            return self.container_rejections[key(spelling)]
        if value not in self.records:
            return "type is not present in the indexed/approved surface: " + value
        if self.records[value].support_kind and (not parameter or '&' not in spelling):
            return 'external inheritance base has no standalone owning or copy API'
        if value in self.excluded_types:
            return "type is excluded: " + value
        if self.records[value].transient:
            return "raw Standard_Transient object; use its owning Handle proxy"
        if not self.records[value].public_destructor and not ("&" in spelling and (
                parameter or self.records[value].lifetime == 'undestroyable' and '&&' not in spelling)):
            # D179 batch 8: a reference result of a class a proxy never destroys is a non-owning proxy.
            return "inheritance view has an inaccessible destructor; no owning value or copy return"
        if not self.records[value].copyable and "&" not in spelling:
            return "value marshaling requires a verified copy constructor body"
        if (self.records[value].copy_assignable is False and self.records[value].nothrow_destructible is not True
                and (not parameter or '&' not in spelling)):
            return 'nonassignable value needs measured nonthrowing destruction for construction-based temporary marshaling'
        return None

    def method(self, record: Record | None, method: Method) -> BindingMethod:
        binding = BindingMethod(method, method.result, method.parameters[:])
        exception_types = getattr(self, 'exception_storage_types', set())
        binding.exception_storage = bool(record and record.qualified_name in exception_types
            or any(references(spelling, exception_types) for spelling in [method.result, *[p.type for p in method.parameters]]))
        binding.transient_bridge = self.transient_bridges.get((record.qualified_name, method.signature)) if record else None
        binding.immutable_cstring = self.immutable_cstrings.get(method.signature)
        binding.exception_cstring = getattr(self, 'exception_cstrings', {}).get((record.qualified_name, method.signature)) if record else None
        binding.native_default_expressions = getattr(self, 'native_default_arguments', {}).get(method.signature)
        binding.fixed_array_arguments = getattr(self,'fixed_array_arguments',{}).get((record.qualified_name,method.signature)) if record else None
        binding.call_borrowed_transients = getattr(self, 'call_borrowed_transients', {}).get((record.qualified_name, method.signature)) if record else None
        binding.iterator_guard = self.iterator_guards.get((record.qualified_name, method.signature)) if record else None
        binding.owned_cstring = getattr(self, 'owned_cstrings', {}).get(method.signature)
        binding.stream_alias = getattr(self, 'stream_aliases', {}).get(method.signature)
        binding.stream_arguments = getattr(self, 'stream_arguments', {}).get(method.signature)
        binding.retained_cstring = getattr(self, 'retained_cstrings', {}).get((record.qualified_name, method.signature)) if record else None
        if (record and (record.concrete_template or {}).get('storage_semantics') == 'owned_numeric_array_with_inline_buffer'
                and not (self.config.get('auto_opaque_values') and method.kind == 'CXXConstructorDecl'
                         and any('*' in p.type or '&&' in p.type for p in method.parameters))):
            binding.dynamic_numeric = record.concrete_template
        binding.semantic_adapter = self.config.get('qualified_semantic_adapters', {}).get((record.qualified_name, method.signature)) if record else None
        conversion = method.kind == 'CXXConversionDecl'
        if conversion:
            binding.managed_name = 'OperatorConvertTo_' + re.sub(r'[^A-Za-z0-9_]', '_', bare(method.result))
        elif method.name in OPERATOR_NAMES:
            binding.managed_name = OPERATOR_NAMES[method.name]
            # C# has no receiver constness. Keep both native entry points;
            # mutable overloads may have observable behavior before returning.
            if method.name == 'operator[]' and not method.const:
                binding.managed_name = 'OperatorIndexMutable'
            if self._dereference(record, method):
                binding.managed_name = 'OperatorDereference'
        elif self._dereference(record, method):
            binding.managed_name = 'OperatorArrow'
        if method.access != "public":
            binding.reason = "not public"
        elif method.deleted:
            binding.reason = "deleted method; not callable in C++"
        elif self._uninstantiable(method):
            binding.reason = UNINSTANTIABLE_REASON
        elif method.kind == 'CXXConstructorDecl' and record and record.name in self.config.get('scope_bound_types', {}):
            binding.reason = 'OCCT 8.0.1 scope-bound type: ' + self.config['scope_bound_types'][record.name]
        elif method.signature in self.config.get('defective_members', {}):
            # D179 batch 9: every call is undefined behaviour in OCCT itself (found by the FULL-04 sweep).
            binding.reason = 'OCCT 8.0.1 defect: ' + self.config['defective_members'][method.signature]
        elif method.signature in self.config.get('destructor_aliases', {}):
            # D179 batch 11: the destructor calls this member, so Dispose() runs it once; an explicit call
            # runs it twice (HLRBRep_Data and, on Windows, OSD_SharedLibrary free their storage again).
            binding.reason = ('OCCT 8.0.1 destructor alias: the destructor calls it, so Dispose() runs it once ('
                              + self.config['destructor_aliases'][method.signature] + ')')
        elif method.template:
            binding.reason = "unapproved function template"
        elif method.linkage == "missing_native_definition" and not binding.semantic_adapter:
            binding.reason = method.linkage_reason or (
                'hidden friend operator is only callable through argument-dependent lookup'
                if method.friend_owner else
                "declaration has no visible definition, virtual dispatch, or installed native export"
            )
        elif method.friend_owner and (record or method.friend_owner not in self.records or method.friend_owner in self.excluded_types):
            binding.reason = 'hidden friend requires its approved owning type and a free ADL forwarder'
        elif method.variadic and not self._variadic_parameters(method):
            binding.reason = "variadic arguments require an explicit calling protocol"
        elif method.ref_qualifier == '&&':
            binding.reason = 'rvalue-qualified member requires an ownership-transfer protocol'
        elif method.name == 'operator[]' and (not record or method.static or len(method.parameters) != 1):
            binding.reason = 'C++17 subscript requires one indexed member argument and an instance receiver'
        elif conversion and (not record or method.parameters or method.static or not method.name.startswith('operator ')):
            binding.reason = 'conversion operator has an invalid native member identity'
        elif (self.config.get('auto_global_lifetimes') and record and method.name == 'operator delete' and method.static
              and [bare(p.type).replace(' ', '') for p in method.parameters] == ['void*'] and not method.allocation_origin):
            # A class's own deallocation function, with an address the caller is responsible for.
            binding.managed_name = 'OperatorDelete'
            name = method.parameters[0].name or 'address'
            binding.parameters = [Parameter(name, raw_pointers.ADDRESS)]
            binding.argument_expressions = {0: f'reinterpret_cast<void *>({name})'}
        elif method.name.startswith("operator") and method.name not in OPERATOR_NAMES and not conversion and not self._dereference(record, method):
            binding.reason = "operator allocation, indexing, indirection, conversion, or other aliasing category still requires a dedicated safe mapping"
        elif method.name == 'operator*' and len(method.parameters) == (0 if record else 1) and not self._dereference(record, method):
            binding.reason = 'unary pointer/iterator dereference requires a dedicated lifetime mapping'
        elif method.name == 'operator&' and len(method.parameters) == (0 if record else 1):
            binding.reason = 'unary address-of requires a dedicated pointer/lifetime mapping'
        elif record and record.transient and method.name in ("Delete", "IncrementRefCounter", "DecrementRefCounter"):
            binding.reason = "manual transient deletion/refcount mutation would violate Handle ownership"
        elif method.kind == "CXXDestructorDecl":
            binding.reason = "destructor is emitted by the owning proxy rule"
        elif method.kind == "CXXConstructorDecl" and record and record.abstract:
            binding.reason = "abstract type has no direct constructor"
        elif (method.kind == "CXXConstructorDecl" and record and record.allocation_reason
              and record.lifetime != 'global' and not (record.transient and self.config.get('auto_global_lifetimes'))):
            binding.reason = record.allocation_reason
        elif (method.kind == "CXXConstructorDecl" and record and not record.transient and not record.public_destructor
              and not record.lifetime and not self.config.get('auto_global_lifetimes')):
            binding.reason = "inheritance view has no public destructor; no direct owning construction"
        elif (method.kind == "CXXConstructorDecl" and record and not record.copyable
              and len(method.parameters) == 1 and bare(method.parameters[0].type) in (record.name, record.qualified_name)
              and not (self.config.get('auto_rvalue_constructors') and '&&' in method.parameters[0].type)):
            binding.reason = "copy constructor body failed its native instantiation probe"
        else:
            auto_pending = None
            stream_pending = None
            utf16_pending = None
            if not binding.call_borrowed_transients and self.config.get('auto_call_borrowed_transients'):
                from .auto_borrowed_transients import qualify as qualify_auto_borrowed, transient_pointer
                automatic = qualify_auto_borrowed(self, record, method)
                if isinstance(automatic, str):
                    auto_pending = automatic
                elif automatic:
                    binding.call_borrowed_transients = automatic
            if binding.call_borrowed_transients:
                if binding.call_borrowed_transients['native_symbol'] != method.native_symbol:
                    raise ValueError('Call-borrowed transient native symbol changed')
                borrowed = {row['index']: row for row in binding.call_borrowed_transients['parameters']}
                binding.parameters = [Parameter(p.name, borrowed[i]['mapped_type'] if i in borrowed else p.type, p.default)
                                      for i, p in enumerate(binding.parameters)]
            if binding.fixed_array_arguments:
                arrays={r['index']:r for r in binding.fixed_array_arguments['parameters']}
                binding.parameters=[Parameter(p.name,arrays[i]['mapped_type'] if i in arrays else p.type,p.default)
                                    for i,p in enumerate(binding.parameters)]
            if binding.transient_bridge:
                from .transient_bridges import HANDLE
                binding.result = HANDLE
                binding.parameters = [Parameter(p.name, 'const '+HANDLE+' &', p.default) for p in method.parameters]
            if binding.immutable_cstring:
                if binding.immutable_cstring['native_symbol'] != method.native_symbol:
                    raise ValueError('Immutable C-string symbol changed')
                binding.result = 'std::string'
            if binding.exception_cstring:
                if not binding.exception_storage or binding.exception_cstring['native_symbol'] != method.native_symbol:
                    raise ValueError('Exception string requires its original symbol and storage guard')
                binding.result = 'std::string'
            if (not binding.owned_cstring and not binding.immutable_cstring and not binding.exception_cstring
                    and self.config.get('auto_cstring_return_snapshots') and method.kind in ('CXXMethodDecl', 'FunctionDecl')
                    and re.fullmatch(r'const\s+char\s*\*', method.result.strip())):
                # D179: a const C-string result is copied once, immediately, while everything the
                # original call relied on is still alive; null stays distinct from empty. Mutable
                # char * results (possible ownership transfer) are not part of this rule.
                binding.owned_cstring = {'native_symbol': method.native_symbol, 'nonnull': False,
                                         'policy': 'auto_const_cstring_return_snapshot_D179'}
            if (self.config.get('auto_string_views') and method.kind in ('CXXMethodDecl', 'FunctionDecl')
                    and re.fullmatch(r'(?:const\s+)?std::(?:basic_)?string_view(?:<char(?:,\s*std::char_traits<char>)?>)?',
                                     method.result.strip())):
                # D179: a returned string_view is copied into an independent string at once.
                binding.result, binding.string_view_return = 'std::string', True
            if (self.config.get('auto_utf16_strings') and method.kind in ('CXXMethodDecl', 'FunctionDecl')
                    and re.fullmatch(r'const\s+char16_t\s*\*(?:\s*const)?', method.result.strip())):
                # D179: an OCCT UTF-16 result is converted to an independent UTF-8 snapshot at once.
                binding.result, binding.utf16_return = 'OCCTBinding::NullableUtf8', True
            if self.config.get('auto_text_arguments') and method.kind in ('CXXMethodDecl', 'FunctionDecl', 'CXXConversionDecl'):
                # D179 batch 6: text results that only exist as a view or a stream object are copied at once.
                from .auto_borrowed_transients import text_result
                binding.result_expression = text_result(method.result)
                if binding.result_expression:
                    binding.result = 'std::string'
            if (self.config.get('auto_dereference_operators') and record is not None and method.name == 'operator++'
                    and re.fullmatch(r'(?:.*::)?PostfixProxy', method.result.strip())):
                # D179 batch 6: the proxy of a postfix increment only holds the value before the step.
                value = next((m.result for m in record.methods if m.name == 'operator*' and not m.parameters), None)
                if value and (handle_target(value) or bare(value) in self.records or bare(value) in self.enums or bare(value) in PRIMITIVES):
                    binding.result, binding.result_expression = bare(value), 'return *({call});'
            if binding.owned_cstring:
                if binding.owned_cstring['native_symbol'] != method.native_symbol:
                    raise ValueError('Owning C-string original symbol changed')
                binding.result = 'std::string' if binding.owned_cstring.get('nonnull') else 'OCCTBinding::NullableUtf8'
            binding.argument_vector=self.argument_vectors.get((record.qualified_name,method.signature)) if record else None
            if binding.argument_vector:
                binding.parameters=[Parameter(p.name,'const OCCTBinding::Utf8Arguments &' if i==binding.argument_vector['pointer_index'] else p.type,p.default)
                                    for i,p in enumerate(binding.parameters)]
            if binding.retained_cstring:
                binding.parameters=[Parameter(p.name,binding.retained_cstring['mapped_type'] if i in binding.retained_cstring['parameter_indexes'] else p.type,p.default)
                                    for i,p in enumerate(binding.parameters)]
            if not binding.stream_arguments and not binding.stream_alias and self.config.get('auto_stream_arguments'):
                from .auto_borrowed_transients import qualify_streams
                automatic_streams = qualify_streams(self, record, method)
                if isinstance(automatic_streams, str):
                    stream_pending = automatic_streams
                elif automatic_streams:
                    binding.stream_arguments = automatic_streams
            if binding.stream_arguments:
                if binding.stream_arguments['native_symbol']!=method.native_symbol:
                    raise ValueError('Original memory-stream argument declaration changed')
                stream_indices={row['index'] for row in binding.stream_arguments['parameters']}
                binding.parameters=[Parameter(p.name,'const OCCTBinding::NativeMemoryStream &' if i in stream_indices else p.type,None if i in stream_indices else p.default)
                                    for i,p in enumerate(binding.parameters)]
                if binding.stream_arguments['return_alias_parameters']:binding.result='OCCTBinding::NativeMemoryStream'
            stream_parameters = [p for p in method.parameters if bare(p.type) in ("std::ostream", "Standard_OStream") and "&" in p.type and "const" not in p.type]
            if binding.stream_arguments:
                binding.reason=None if method.kind == 'CXXConstructorDecl' else self.type_reason(binding.result)
            elif binding.stream_alias:
                position=binding.stream_alias['parameter_index']
                if (binding.stream_alias['native_symbol']!=method.native_symbol or len(stream_parameters)!=1
                        or method.parameters[position] is not stream_parameters[0]):
                    raise ValueError('Original stream alias declaration changed')
                binding.parameters=[p for i,p in enumerate(binding.parameters) if i!=position]
                binding.result='OCCTBinding::CapturedStreamBytes'
                binding.stream_capture=True
            elif stream_parameters and len(stream_parameters) == 1 and method.result == "void":
                binding.parameters = [p for p in binding.parameters if p.name != stream_parameters[0].name]
                # D189: what a binary writer writes is not text; a string result could only fail to decode.
                binary = any(fnmatch.fnmatchcase(method.signature.split('(')[0], pattern) for pattern in self.config.get('binary_stream_captures', ()))
                binding.result = 'OCCTBinding::CapturedStreamBytes' if binary else 'std::string'
                binding.stream_capture = True
            elif method.kind != "CXXConstructorDecl":
                binding.buffer_view = self.buffer_views.get((record.qualified_name,method.signature)) if record else None
                if binding.buffer_view:
                    binding.result=binding.buffer_view['native_type']
                    binding.managed_name=binding.buffer_view.get('managed_name') or binding.managed_name
                else:
                    binding.reason = self.type_reason(binding.result)
            if (binding.reason in ('raw Standard_Transient object; use its owning Handle proxy', 'raw pointer is not approved')
                    and self.config.get('auto_call_borrowed_transients')):
                from .auto_borrowed_transients import qualify_return as qualify_auto_return
                returned = qualify_auto_return(self, record, method)
                if isinstance(returned, str):
                    binding.reason = returned
                elif returned:
                    binding.reason, binding.result, binding.transient_reference_return = None, returned['result'], returned
                    binding.borrowed_result = bool(returned.get('pinned'))
            if (binding.reason == raw_pointers.RAW_REASON and getattr(record, 'vtk_object', False) and method.name in ('New', 'NewInstance')
                    and bare(method.result.replace('*', '')) == record.qualified_name and method.result.count('*') == 1):
                # D179 batch 6: a VTK object starts with one reference, owned by the new proxy.
                binding.reason, binding.result, binding.owned_result = None, record.qualified_name + ' *', True
                binding.result_expression = 'return {call};'
            if (binding.reason == raw_pointers.RAW_REASON or self.config.get('auto_opaque_values') and binding.reason
                    and binding.reason.startswith('raw transient reference return may refer')) and raw_pointers.result(self, method):
                binding.reason, binding.result, binding.raw_pointer_return = None, raw_pointers.ADDRESS, True
            if binding.reason and method.kind != 'CXXConstructorDecl' and self.config.get('auto_opaque_references'):
                opaque = raw_pointers.opaque_result(self, method, binding.reason)
                if opaque:
                    binding.reason, (binding.result, binding.result_expression) = None, opaque
                    binding.borrowed_result = ((binding.result == raw_pointers.OBJECT or binding.result_expression == raw_pointers.MEMBER_RESULT)
                                               and record is not None and not method.static)
                elif binding.reason == 'value marshaling requires a verified copy constructor body':
                    value = bare(method.result)
                    target = self.records.get(value)
                    if (target is not None and value == method.result.strip() and target.public_destructor and not target.abstract
                            and not target.allocation_reason and value not in self.config.get('retained_value_owners', {})):
                        # D179 batch 6: a move-only value is constructed directly in its own proxy's storage.
                        binding.reason, binding.result, binding.owned_result = None, value + ' *', True
                        binding.result_expression = f'return new {value}({{call}});'
            if self.config.get('omit_default_scalar_pointers'):
                from .default_scalar_pointers import omit as omit_default_scalar_pointers
                omit_default_scalar_pointers(binding, self)
            from .reviewed_inputs import apply as apply_reviewed_inputs
            reviewed_names = apply_reviewed_inputs(binding, record, getattr(self, 'reviewed_inputs', None))
            if self.config.get('auto_utf16_strings'):
                from .auto_borrowed_transients import qualify_utf16_arguments
                utf16 = qualify_utf16_arguments(self, record, method)
                if isinstance(utf16, list) and utf16:
                    names = {method.parameters[i].name for i in utf16}
                    binding.utf16_arguments = utf16
                    binding.parameters = [Parameter(p.name, 'const std::string &', None) if p.name in names else p
                                          for p in binding.parameters]
                elif isinstance(utf16, str):
                    utf16_pending = utf16
            plain_constructor = method.kind == 'CXXConstructorDecl' and self.config.get('auto_rvalue_constructors') and not (
                binding.call_borrowed_transients or binding.stream_arguments or binding.stream_capture or binding.fixed_array_arguments
                or binding.retained_cstring or binding.dynamic_numeric or method.template_specialization or binding.utf16_arguments
                or binding.argument_vector)
            if self.config.get('auto_rvalue_copies') and (method.kind != 'CXXConstructorDecl' or plain_constructor):
                # D179: T && receives an independent temporary copy of the managed argument;
                # whatever the callee moves out is that copy, never the caller's object.
                copies, moved = {}, []
                for position, parameter in enumerate(method.parameters):
                    spelling = parameter.type.strip()
                    if not spelling.endswith('&&') or spelling.startswith('const ') or parameter.default is not None:
                        continue
                    value_type = spelling[:-2].strip()
                    if self.type_reason('const ' + value_type + ' &', parameter=True) is not None:
                        continue
                    target = self.records.get(bare(value_type))
                    if target is not None and (target.transient or not target.copyable or target.abstract):
                        # D179 batch 6: a move-only value has no copy to hand over. The call really moves
                        # out of the caller's object; its borrowed views are invalidated first.
                        if (target.transient or target.abstract or not self.config.get('auto_rvalue_constructors')
                                or bare(value_type) in self.config.get('retained_value_owners', {}) or parameter.name in CSHARP_KEYWORDS):
                            continue
                        moved.append(parameter.name)
                    copies[position] = value_type
                if copies:
                    names = {method.parameters[i].name: v for i, v in copies.items()}
                    binding.rvalue_copies, binding.moved = copies, moved or None
                    binding.parameters = [Parameter(p.name, ('' if p.name in moved else 'const ') + names[p.name] + ' &', p.default)
                                          if p.name in names else p for p in binding.parameters]
            if self.config.get('auto_string_views'):
                from .auto_borrowed_transients import qualify_string_views
                views = qualify_string_views(self, record, method)
                if isinstance(views, list) and views:
                    names = {method.parameters[i].name for i in views}
                    binding.string_view_arguments = views
                    binding.parameters = [Parameter(p.name, 'const std::string &', None) if p.name in names else p
                                          for p in binding.parameters]
                elif isinstance(views, str):
                    utf16_pending = utf16_pending or views
            if self.config.get('auto_text_arguments'):
                from .auto_borrowed_transients import text_arguments
                texts = text_arguments(self, record, method)
                if texts:
                    names = {method.parameters[i].name for i in texts}
                    binding.argument_expressions = texts
                    binding.parameters = [Parameter(p.name, 'const std::string &', None) if p.name in names else p
                                          for p in binding.parameters]
            if method.variadic:
                carried = self._variadic_parameters(method)
                binding.argument_expressions = {**(binding.argument_expressions or {}), **{i: text for i, (_, text) in carried.items()}}
                names = {method.parameters[i].name: kind for i, (kind, _) in carried.items()}
                binding.parameters = [Parameter(p.name, names.get(p.name, p.type), p.default) for p in binding.parameters]
            adopted = None
            if self.config.get('auto_adopted_pointer_copies'):
                from . import adopted_copies
                adopted = adopted_copies.qualify(self, record, method)
                if isinstance(adopted, str):
                    binding.reason = adopted
                elif adopted:
                    # D181: the callee deletes the pointer it is given; it receives an independent copy.
                    index, element = adopted
                    name = method.parameters[index].name
                    binding.adopted_copies = [index]
                    binding.argument_expressions = {**(binding.argument_expressions or {}), index: f'OCCTBinding::AdoptedCopy({name})'}
                    binding.parameters = [Parameter(p.name, 'const ' + element + ' &', p.default) if p.name == name else p
                                          for p in binding.parameters]
            value_pointers = None
            if self.config.get('auto_value_pointer_parameters') and adopted is None:
                from .auto_borrowed_transients import qualify_value_pointers
                value_pointers = qualify_value_pointers(self, record, method)
            pointer_names = ({method.parameters[i].name for i in value_pointers}
                             if isinstance(value_pointers, list) else set())
            raw: dict[int, dict] = {}
            for parameter in [] if isinstance(adopted, str) else binding.parameters:
                if parameter.name in reviewed_names:
                    continue
                reason = self.type_reason(parameter.type, parameter=True)
                if reason and auto_pending and (reason == 'raw Standard_Transient object; use its owning Handle proxy'
                                                or reason == raw_pointers.RAW_REASON and transient_pointer(self, parameter.type)):
                    reason = auto_pending
                if reason == 'raw pointer is not approved' and parameter.name in pointer_names:
                    continue
                if reason == 'raw pointer is not approved' and isinstance(value_pointers, str):
                    reason = value_pointers
                if stream_pending and reason and reason.startswith('type is not present in the indexed/approved surface: std::'):
                    reason = stream_pending
                if utf16_pending and reason in ('raw pointer is not approved', 'type is not present in the indexed/approved surface: char16_t',
                                                'type is not present in the indexed/approved surface: std::string_view'):
                    reason = utf16_pending
                mapping = raw_pointers.qualify(self, record, method, parameter, reason) if reason else None
                if mapping:
                    raw[[p.name for p in method.parameters].index(parameter.name)] = mapping
                    if mapping.get('retained'):
                        binding.retained_parents = [*(binding.retained_parents or []), parameter.name]
                    continue
                if reason:
                    binding.reason = f"parameter {parameter.name}: {reason}"
                    break
            if raw and not binding.reason:
                if method.kind == 'CXXConstructorDecl' and (binding.fixed_array_arguments or binding.retained_cstring
                                                            or binding.dynamic_numeric or method.template_specialization):
                    binding.reason = 'raw pointer constructor argument beside another argument protocol'
                else:
                    binding.raw_pointers = raw
                    names = {method.parameters[i].name: row['mapped_type'] for i, row in raw.items()}
                    binding.parameters = [Parameter(p.name, names.get(p.name, p.type), p.default) for p in binding.parameters]
            if not binding.reason:
                for parameter in binding.parameters:
                    value = bare(parameter.type)
                    if record and method.kind == "CXXConstructorDecl" and value in self.config.get("retained_value_owners", {}) and record.qualified_name not in self.config["retained_value_owners"]:
                        if self.config.get('auto_retained_parent_values') and record.qualified_name in self.borrowing_types:
                            continue  # Its factory registers the argument as an owner.
                        if self.config.get('auto_retained_parent_values'):
                            # D179 batch 6: the new object's proxy keeps the argument's proxy, which keeps
                            # its owner; disposing that argument disposes the dependent object first.
                            binding.retained_parents = [*(binding.retained_parents or []), parameter.name]
                            continue
                        binding.reason = "constructor retains a parent-dependent value; no receiver owner-acquisition rule"
                        break
            if not binding.reason and "&" in binding.result:
                value = bare(binding.result)
                target = handle_target(binding.result)
                if target or value == 'std::string' or value in PRIMITIVES or value in self.enums or self.container(binding.result):
                    binding.result = value
                    binding.copy_return = True
                elif value in self.records and self.records[value].copyable:
                    binding.result = value
                    binding.copy_return = True
                    binding.assignment_copy = getattr(self, 'assignment_copies', {}).get(value)
                elif (self.config.get('auto_rvalue_constructors') and record is not None and method.name == 'operator='
                        and value == record.qualified_name and not method.static):
                    binding.result = 'void'  # A non-copyable object's assignment returns the receiver itself.
                elif (self.config.get('auto_borrowed_references') and value in self.records and value not in self.excluded_types
                        and not self.records[value].transient and not self.records[value].support_kind and '&&' not in binding.result
                        and value not in self.config.get('retained_value_owners', {}) and method.name != 'operator='):
                    # D179 batch 6: an object that cannot be copied is returned as a non-owning proxy of
                    # the original. The receiver's proxy keeps it reachable and invalidates it on Dispose;
                    # another call that replaces or destroys that object natively is the caller's concern.
                    binding.result, binding.reference_result = value + ' &', True
                else:
                    binding.reason = "borrowed return has no proven copy/Handle policy"
        if not binding.reason and self.borrowing_types:
            self._borrowed_view_rules(record, method, binding)
        if self.kept_references is not None:
            self.kept_references.apply(self, record, method, binding)
        shares = [*(binding.call_borrowed_transients or {}).get('retained', []), *(binding.stream_arguments or {}).get('retained', []),
                  *(binding.kept_shares or [])]
        if binding.moved:
            binding.borrowed_factory = None  # The new object takes over what the moved-from proxy depended on.
            if not binding.reason and (binding.borrowed_result or shares or binding.retained_parents or binding.inherited_parents):
                binding.reason = 'moved argument beside a borrowed view registration or a retained argument'
        if (not binding.reason and binding.borrowed_factory and (shares or binding.retained_parents)
                and self.config.get('auto_opaque_values')):
            # D179 batch 7: everything the view's constructor keeps is an owner of the new view.
            owners = [*binding.borrowed_factory, *shares, *(binding.retained_parents or [])]
            if not any(name in CSHARP_KEYWORDS for name in owners):
                binding.borrowed_factory = list(dict.fromkeys(owners))
                shares, binding.retained_parents = [], None
        if not binding.reason and (shares or binding.retained_parents):
            binding.retained_shares = shares or None
            # One method can do both: its result code registers the result after the arguments.
            if binding.borrowed_result and (record is None or not self.kept_references) or binding.borrowed_factory or any(
                    name in CSHARP_KEYWORDS for name in [*shares, *(binding.retained_parents or [])]):
                binding.reason = 'retained argument beside a borrowed view registration or a C# keyword name'
        if self.kept_references is not None:
            self.kept_references.check(self, record, method, binding)
        if self.config.get('scalar_reference_setters'):
            from .scalar_references import qualify as qualify_scalar_reference
            binding.scalar_reference = qualify_scalar_reference(binding, self.enums)
        if self.config.get('value_reference_setters'):
            from .value_references import qualify as qualify_value_reference
            binding.value_reference = qualify_value_reference(binding, self)
        if self.config.get('handle_reference_setters'):
            from .mutable_references import qualify_handle as qualify_handle_reference
            binding.handle_reference = qualify_handle_reference(binding, self)
        if self.config.get('mutable_reference_views'):
            from .mutable_references import qualify_view as qualify_mutable_view
            binding.mutable_view = qualify_mutable_view(binding, self)
        return binding

    def admit_container_bases(self) -> list[str]:
        """D179: after container discovery, a value class whose bases are all present
        records or approved container instances inherits their proxies instead of
        being excluded for an absent base."""
        admitted = []
        changed = True
        while changed:
            changed = False
            for name, reason in sorted(self.excluded_types.items()):
                record = self.records[name]
                if not reason.startswith('base type is absent or excluded: ') or (
                        record.transient and not self.config.get('auto_shared_containers')):
                    continue
                present = lambda base: base in self.records and base not in self.excluded_types or bool(self.container(base))
                if self.config.get('auto_external_bases') and all(
                        present(base) or EXTERNAL_BASE.fullmatch(base) for base in record.bases):
                    if any(base.startswith('vtk') for base in record.bases):
                        record.vtk_object = True  # Created by New(), released by Delete().
                    record.bases = [base for base in record.bases if present(base)]
                if all(present(base) for base in record.bases):
                    record.vtk_object = getattr(record, 'vtk_object', False) or any(
                        getattr(self.records.get(base), 'vtk_object', False) for base in record.bases)
                    del self.excluded_types[name]
                    admitted.append(name)
                    changed = True
        return admitted

    def _borrowed_view_rules(self, record, method, binding):
        """D179: register borrowed views with the proxies they borrow from."""
        result = bare(binding.result) if binding.result else ''
        if binding.borrowed_result or binding.reference_result or binding.owned_result:
            return  # A pinned member Handle already chose its receiver registration.
        if result in self.borrowing_types and '*' not in binding.result:
            if (record is None or method.static) and self.config.get('auto_opaque_references'):
                return  # No receiver proxy exists: what the view refers to must outlive it, as in C++.
            if record is None or method.static:
                binding.reason = ('borrowed view returned without an instance value receiver; '
                                  'no proxy to register it with')
                return
            binding.borrowed_result = True
        if record is not None and method.kind == 'CXXConstructorDecl' and record.qualified_name in self.borrowing_types:
            owners = [p.name for p in binding.parameters if ('&' in p.type or '*' in p.type)
                      and bare(p.type) not in PRIMITIVES and bare(p.type) not in self.enums
                      and bare(p.type) not in ('std::string', 'OCCTBinding::NativeMemoryStream')]
            if owners:
                if any(name in CSHARP_KEYWORDS for name in owners):
                    binding.reason = 'borrowed view constructor parameter name is a C# keyword; registration needs a renamed parameter'
                    return
                binding.borrowed_factory = owners

    def visible_methods(self, record: Record) -> list[Method]:
        result: dict[str, Method] = {}
        own_names = {method.name for method in record.methods} | set(record.hidden_names)
        for base in record.bases:
            if base in self.records:
                for method in self.visible_methods(self.records[base]):
                    if method.name not in own_names and method.kind not in ("CXXConstructorDecl", "CXXDestructorDecl"):
                        result[method.signature] = method
        for method in self.declared_methods(record):
            result[method.signature] = method
        return list(result.values())

    def declared_methods(self, record: Record) -> list[Method]:
        from dataclasses import replace
        result = {method.signature: method for method in record.methods}
        for declaration in record.public_using:
            owner, _, name = declaration.rpartition("::")
            if owner not in self.records:
                continue
            for method in self.visible_methods(self.records[owner]):
                if method.name == name and method.kind not in ("CXXConstructorDecl", "CXXDestructorDecl"):
                    result[method.signature] = replace(method, access="public")
        return list(result.values())
