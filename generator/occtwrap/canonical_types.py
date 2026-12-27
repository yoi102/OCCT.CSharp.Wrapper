"""Read semantic return identities from the same frozen Clang SDK C API.

JSON's pretty function type can keep an unqualified return name. Looking that
name up after merging headers can bind it to a later, unrelated declaration.
The compiler's canonical type retains the declaration's actual identity.
"""
from __future__ import annotations

import ctypes as c
import os
from pathlib import Path
import re
import sys

from .model import sha256, write_json
from .clang_index import canonical


class Cursor(c.Structure):
    _fields_ = [('kind', c.c_uint), ('xdata', c.c_int), ('data', c.c_void_p * 3)]


class Type(c.Structure):
    _fields_ = [('kind', c.c_int), ('data', c.c_void_p * 2)]


class String(c.Structure):
    _fields_ = [('data', c.c_void_p), ('flags', c.c_uint)]


class Location(c.Structure):
    _fields_ = [('data', c.c_void_p * 2), ('offset', c.c_uint)]


Visitor = c.CFUNCTYPE(c.c_uint, Cursor, Cursor, c.c_void_p)


def sdk_library(clang: str) -> Path:
    binary = Path(clang).resolve(strict=True)
    candidates = ([binary.parent / 'libclang.dll'] if os.name == 'nt' else
                  [binary.parent.parent / 'lib' / ('libclang.dylib' if sys.platform == 'darwin' else 'libclang.so')])
    for path in candidates:
        if path.is_file():
            return path.resolve(strict=True)
    raise FileNotFoundError('Canonical return identities require libclang in the explicitly selected Clang SDK: ' + str(binary))


def resource_arguments(library: Path, windows: bool = os.name == 'nt') -> list[str]:
    """Explicit Clang resource directory for libclang parses on Unix.

    The Windows libclang.dll finds bin/../lib/clang/<N> itself. The Linux
    libclang.so of the frozen LLVM release does not, and then fails on the
    first <stddef.h>; the clang driver of the same root resolves it. Use the
    single versioned resource directory beside the library, inside the
    captured clang SDK root. Recorded flags stay the production flags.
    """
    if windows:
        return []
    candidates = [path for path in sorted((Path(library).parent / 'clang').glob('*'))
                  if (path / 'include' / 'stddef.h').is_file()]
    if len(candidates) != 1:
        raise FileNotFoundError('libclang requires exactly one Clang resource directory beside ' + str(library))
    return ['-resource-dir', str(candidates[0].resolve(strict=True))]


def apply_results(methods: list[dict], results: dict[str, str]) -> None:
    for method in methods:
        symbol = method['native_symbol']
        if symbol not in results or not results[symbol]:
            raise ValueError('Clang canonical return identity was not observed: ' + method['signature'])
        method['canonical_result'] = canonical(results[symbol])


def apply_fields(records: list[dict], results: dict[str, str]) -> None:
    for record in records:
        if record.get('template'):
            continue
        for item in [*record.get('field_declarations', []), *record.get('storage_fields', [])]:
            identity = record['qualified_name'] + '::' + item['name']
            if not results.get(identity):
                raise ValueError('Clang canonical field identity was not observed: ' + identity)
            item['canonical_type'] = canonical(results[identity])


def semantic_field_name(cursor, get_spelling, get_parent) -> str:
    parts = [get_spelling(cursor)]
    parent = get_parent(cursor)
    # Only named declaration scopes form a C++ field identity. The TU cursor's
    # kind number can differ between Clang versions and its spelling is a file
    # path, never a namespace component.
    while parent.kind in (2, 3, 4, 22, 23, 31, 32):
        name = get_spelling(parent)
        if name:
            parts.append(name)
        parent = get_parent(parent)
    return '::'.join(reversed(parts))


def explicit_type_spelling(value, get_spelling, template_count, template_type, pointee, depth=0) -> str:
    """Expand omitted type arguments from CXType, never from an alias lookup.

    The canonical printer can spell math_VectorBase<double> as math_VectorBase<>.
    CXType still carries the actual argument. Preserve unmeasured/non-type
    arguments and unsupported declarators verbatim, leaving them unapproved.
    """
    printed = get_spelling(value)
    if not re.search(r'<\s*>', printed) or depth >= 64:
        return printed
    if value.kind in (101, 103, 104):  # Pointer / LValueReference / RValueReference
        target = pointee(value)
        target_printed = get_spelling(target)
        if not target.kind or not target_printed or not printed.startswith(target_printed):
            return printed
        return explicit_type_spelling(target, get_spelling, template_count, template_type, pointee, depth+1) + printed[len(target_printed):]
    count = template_count(value)
    if count <= 0:
        return printed
    begin = printed.find('<')
    if begin < 0:
        return printed
    nesting, end, arguments, start = 0, None, [], begin+1
    for position in range(begin, len(printed)):
        character = printed[position]
        if character == '<':
            nesting += 1
        elif character == '>':
            nesting -= 1
            if not nesting:
                arguments.append(printed[start:position].strip())
                end = position
                break
        elif character == ',' and nesting == 1:
            arguments.append(printed[start:position].strip())
            start = position+1
    if end is None or printed[end+1:].strip():
        return printed  # A nested declaration after the template needs its own identity.
    expanded = []
    for position in range(count):
        argument = template_type(value, position)
        if argument.kind:
            expanded.append(explicit_type_spelling(argument, get_spelling, template_count, template_type, pointee, depth+1))
        elif position < len(arguments) and arguments[position] and not re.search(r'<\s*>', arguments[position]):
            expanded.append(arguments[position])
        else:
            return printed
    return printed[:begin+1] + ', '.join(expanded) + printed[end:]


def canonical_results(clang: str, source: Path, flags: list[str], headers: dict,
                      records: list[dict], scopes: list[dict], directory: Path, capture_records: bool = False,
                      capture_bases: bool = False, capture_base_closure: bool = False, capture_aliases=(), capture_constants=()) -> dict:
    capture_bases = capture_bases or capture_base_closure
    methods = [method for row in [*records, *scopes] if not row.get('template')
               for method in row['methods'] if method.get('native_symbol') and not method.get('template')
               and method.get('access', 'public') == 'public' and method['kind'] not in ('CXXConstructorDecl', 'CXXDestructorDecl')]
    fields = {row['qualified_name'] + '::' + item['name'] for row in records if not row.get('template')
              for item in [*row.get('field_declarations', []), *row.get('storage_fields', [])]}
    report = {'status': 'not_applicable', 'source': str(source), 'flags': flags, 'results': {}, 'fields': {}}
    if not methods and not fields and not capture_records and not capture_bases and not capture_aliases and not capture_constants:
        write_json(directory / 'canonical-results.json', report)
        return report
    library = sdk_library(clang)
    dll = c.CDLL(str(library))

    def bind(name, result, args):
        function = getattr(dll, name)
        function.restype, function.argtypes = result, args
        return function

    create = bind('clang_createIndex', c.c_void_p, [c.c_int, c.c_int])
    parse = bind('clang_parseTranslationUnit2', c.c_int, [c.c_void_p, c.c_char_p, c.POINTER(c.c_char_p), c.c_int, c.c_void_p, c.c_uint, c.c_uint, c.POINTER(c.c_void_p)])
    root = bind('clang_getTranslationUnitCursor', Cursor, [c.c_void_p])
    visit = bind('clang_visitChildren', c.c_uint, [Cursor, Visitor, c.c_void_p])
    result_type = bind('clang_getCursorResultType', Type, [Cursor])
    cursor_type = bind('clang_getCursorType', Type, [Cursor])
    cursor_spelling = bind('clang_getCursorSpelling', String, [Cursor])
    semantic_parent = bind('clang_getCursorSemanticParent', Cursor, [Cursor])
    canonical_type = bind('clang_getCanonicalType', Type, [Type])
    spelling = bind('clang_getTypeSpelling', String, [Type])
    template_count = bind('clang_Type_getNumTemplateArguments', c.c_int, [Type])
    template_type = bind('clang_Type_getTemplateArgumentAsType', Type, [Type, c.c_uint])
    pointee = bind('clang_getPointeeType', Type, [Type])
    mangling = bind('clang_Cursor_getMangling', String, [Cursor])
    location = bind('clang_getCursorLocation', Location, [Cursor])
    expansion = bind('clang_getExpansionLocation', None, [Location, c.POINTER(c.c_void_p), c.c_void_p, c.c_void_p, c.c_void_p])
    filename = bind('clang_getFileName', String, [c.c_void_p])
    characters = bind('clang_getCString', c.c_char_p, [String])
    dispose_string = bind('clang_disposeString', None, [String])
    count_diagnostics = bind('clang_getNumDiagnostics', c.c_uint, [c.c_void_p])
    diagnostic = bind('clang_getDiagnostic', c.c_void_p, [c.c_void_p, c.c_uint])
    severity = bind('clang_getDiagnosticSeverity', c.c_uint, [c.c_void_p])
    format_diagnostic = bind('clang_formatDiagnostic', String, [c.c_void_p, c.c_uint])
    dispose_diagnostic = bind('clang_disposeDiagnostic', None, [c.c_void_p])
    dispose_tu = bind('clang_disposeTranslationUnit', None, [c.c_void_p])
    dispose_index = bind('clang_disposeIndex', None, [c.c_void_p])
    if capture_bases or capture_aliases:
        type_declaration = bind('clang_getTypeDeclaration', Cursor, [Type])
        cursor_usr = bind('clang_getCursorUSR', String, [Cursor])
    if capture_aliases:
        typedef_type = bind('clang_getTypedefDeclUnderlyingType', Type, [Cursor])
    if capture_constants:
        enum_constant = bind('clang_getEnumConstantDeclValue', c.c_longlong, [Cursor])
    if capture_bases:
        cursor_display = bind('clang_getCursorDisplayName', String, [Cursor])
        cursor_definition = bind('clang_isCursorDefinition', c.c_uint, [Cursor])
        cursor_access = bind('clang_getCXXAccessSpecifier', c.c_uint, [Cursor])
        virtual_base = bind('clang_isVirtualBase', c.c_uint, [Cursor])

    def text(value):
        try:
            return (characters(value) or b'').decode('utf-8')
        finally:
            dispose_string(value)

    known = {os.path.normcase(str(Path(path).resolve())) for path in headers}
    wanted = {method['native_symbol'] for method in methods}
    results, field_results, files, errors, expansions, record_results = {}, {}, {}, [], {}, {}
    base_results, root_cursors, alias_results, constant_results = {}, {}, {}, {}
    record_names = {row['qualified_name'] for row in records}

    def semantic_type(value, identity):
        value = canonical_type(value)
        printed = text(spelling(value))
        expanded = explicit_type_spelling(value, lambda item: text(spelling(item)), template_count, template_type, pointee)
        if expanded != printed:
            expansions[identity] = {'printed': printed, 'semantic': expanded}
        return canonical(expanded)

    def alias_identity(value, identity, depth=0):
        if depth>=64:
            raise ValueError('Semantic alias type argument recursion limit')
        actual=canonical_type(value)
        declaration=type_declaration(actual)
        count=template_count(actual)
        return {'canonical_type':semantic_type(value,identity),'type_kind':actual.kind,
                'declaration_usr':text(cursor_usr(declaration)) if declaration.kind in (2,4) else None,
                'template_argument_count':count,
                'template_arguments':[alias_identity(arg,identity+'<'+str(number)+'>',depth+1) if arg.kind else None
                    for number in range(max(0,count)) for arg in [template_type(actual,number)]]}

    @Visitor
    def visitor(cursor, parent, _):
        try:
            file = c.c_void_p()
            expansion(location(cursor), c.byref(file), None, None, None)
            if file.value not in files:
                files[file.value] = os.path.normcase(str(Path(text(filename(file))).resolve())) if file.value else None
            if files[file.value] not in known:
                return 1
            if capture_constants and cursor.kind == 7:  # EnumConstantDecl
                identity=semantic_field_name(parent,lambda value:text(cursor_spelling(value)),semantic_parent)+'::'+text(cursor_spelling(cursor))
                if identity in capture_constants:
                    observed=enum_constant(cursor)
                    if identity in constant_results and constant_results[identity]!=observed:
                        raise ValueError('Compiler constant identity conflicts: '+identity)
                    constant_results[identity]=observed
                return 1
            if capture_aliases and cursor.kind in (20,36):  # TypedefDecl / TypeAliasDecl
                identity=semantic_field_name(cursor,lambda value:text(cursor_spelling(value)),semantic_parent)
                if identity in capture_aliases:
                    observed=alias_identity(typedef_type(cursor),identity)
                    if identity in alias_results and alias_results[identity]!=observed:
                        raise ValueError('Compiler alias identity conflicts: '+identity)
                    alias_results[identity]=observed
                return 1
            if capture_bases and cursor.kind in (2, 3, 4) and cursor_definition(cursor):
                identity = semantic_field_name(cursor, lambda value: text(cursor_spelling(value)), semantic_parent)
                if identity in record_names:
                    base_results.setdefault(identity, [])
                    if capture_base_closure:
                        root_cursors[identity] = Cursor.from_buffer_copy(cursor)
            if capture_bases and cursor.kind == 44:  # CXXBaseSpecifier, pinned libclang C API
                owner = semantic_field_name(parent, lambda value: text(cursor_spelling(value)), semantic_parent)
                if owner in record_names:
                    native_type = cursor_type(cursor)
                    canonical_value = canonical_type(native_type)
                    declaration = type_declaration(canonical_value)
                    declaration_file = c.c_void_p()
                    expansion(location(declaration), c.byref(declaration_file), None, None, None)
                    declaration_path = Path(text(filename(declaration_file))) if declaration_file.value else None
                    row = {'written_type': canonical(text(spelling(native_type))),
                           'canonical_type': semantic_type(native_type, owner+'::<base>'),
                           'declaration_usr': text(cursor_usr(declaration)),
                           'declaration_name': text(cursor_display(declaration)),
                           'declaration_kind': declaration.kind,
                           'declaration_file': str(declaration_path.resolve()) if declaration_path else None,
                           'declaration_sha256': sha256(declaration_path) if declaration_path and declaration_path.is_file() else None,
                           'base_access': cursor_access(cursor),
                           'declaration_access': cursor_access(declaration),
                           'virtual_base': bool(virtual_base(cursor))}
                    if (not row['declaration_usr'] or not row['canonical_type'] or declaration.kind not in (2, 4)
                            or not row['declaration_sha256']):
                        raise ValueError('Compiler base declaration identity was not observed: '+owner)
                    values = base_results.setdefault(owner, [])
                    if row not in values:
                        values.append(row)
                return 1
            if capture_records and cursor.kind in (2, 3, 4):
                identity = semantic_field_name(cursor, lambda value: text(cursor_spelling(value)), semantic_parent)
                if identity in record_names:
                    value = semantic_type(cursor_type(cursor), identity)
                    if identity in record_results and record_results[identity] != value:
                        raise ValueError('Clang returned conflicting record identities for '+identity)
                    record_results[identity] = value
            if cursor.kind in (6, 9):  # FieldDecl / VarDecl
                identity = semantic_field_name(cursor, lambda value: text(cursor_spelling(value)), semantic_parent)
                if identity in fields:
                    value = semantic_type(cursor_type(cursor), identity)
                    if identity in field_results and field_results[identity] != value:
                        raise ValueError('Clang returned conflicting canonical field identities for ' + identity)
                    field_results[identity] = value
                return 1
            if cursor.kind in (8, 21, 26):  # functions, methods, conversions
                symbol = text(mangling(cursor))
                if symbol in wanted:
                    value = semantic_type(result_type(cursor), symbol)
                    if symbol in results and results[symbol] != value:
                        raise ValueError('Clang returned conflicting canonical identities for ' + symbol)
                    results[symbol] = value
                return 1
            return 2 if cursor.kind in (2, 3, 4, 22, 23, 30, 31, 32) or capture_constants and cursor.kind==5 else 1
        except BaseException as failure:
            errors.append(str(failure))
            return 0

    index, unit = create(0, 0), c.c_void_p()
    report.update(status='started', library=str(library), library_sha256=sha256(library))
    try:
        parse_flags = [*resource_arguments(library), *flags]
        arguments = (c.c_char_p * len(parse_flags))(*(flag.encode('utf-8') for flag in parse_flags))
        code = parse(index, str(source).encode('utf-8'), arguments, len(parse_flags), None, 0, 0, c.byref(unit))
        report['parse_error_code'] = code
        if code or not unit:
            raise RuntimeError('The selected Clang SDK could not parse the canonical-return TU.')
        diagnostics, failed = [], False
        for number in range(count_diagnostics(unit)):
            item = diagnostic(unit, number)
            try:
                level = severity(item)
                diagnostics.append({'severity': level, 'message': text(format_diagnostic(item, 0))})
                failed = failed or level >= 3
            finally:
                dispose_diagnostic(item)
        report['diagnostics'] = diagnostics
        if failed:
            raise RuntimeError('Clang canonical-return TU has errors; do not infer a return identity.')
        visit(root(unit), visitor, None)
        if errors:
            raise RuntimeError('; '.join(errors))
        if capture_records and record_results.keys() != record_names:
            raise ValueError('Compiler semantic record identity was not observed')
        if capture_bases and base_results.keys() != record_names:
            raise ValueError('Compiler base owners were not all defined/observed: '+', '.join(sorted(record_names-base_results.keys())))
        if capture_aliases and alias_results.keys()!=set(capture_aliases):
            raise ValueError('Compiler alias identities were not all observed: '+', '.join(sorted(set(capture_aliases)-alias_results.keys())))
        if capture_constants and constant_results.keys()!=set(capture_constants):
            raise ValueError('Compiler constants were not all observed: '+', '.join(sorted(set(capture_constants)-constant_results.keys())))
        apply_results(methods, results)
        apply_fields(records, field_results)
        report.update(status='canonical_returns_observed', results=results, method_count=len(methods), fields=field_results,
                      explicit_template_arguments=expansions, semantic_type_algorithm='libclang_type_template_arguments_v1')
        if capture_records:
            report['records'] = record_results
        if capture_bases:
            report['bases'] = base_results
            report['base_identity_algorithm'] = 'libclang_canonical_type_declaration_usr_and_access_v1'
        if capture_base_closure:
            from .record_graph import collect
            report['base_closure'] = collect(dll, root_cursors)
        if capture_aliases:
            report['aliases']=alias_results
            report['alias_identity_algorithm']='libclang_actual_alias_CXType_and_type_argument_declarations_v1'
        if capture_constants:
            report['constants']=constant_results
            report['constant_algorithm']='libclang_evaluated_enum_constant_v1'
    except BaseException as failure:
        report.update(status='failed', error=str(failure), results=results, fields=field_results)
        raise
    finally:
        if unit:
            dispose_tu(unit)
        dispose_index(index)
        write_json(directory / 'canonical-results.json', report)
    return report
