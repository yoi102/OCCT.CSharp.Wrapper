"""Measure native inheritance and storage without publishing implementation types.

USR edges, including default template arguments, come from CXType declarations.
Printed names are descriptive: they never establish an edge or access permission.
This graph is input evidence, not a substitute for traits or owner contracts.
"""
from __future__ import annotations

import ctypes as c
from pathlib import Path

from .model import sha256


def validate(graph: dict, require_complete: bool = True) -> dict:
    records, roots = graph['records'], graph['roots']
    if not roots or not records or len(set(roots)) != len(roots):
        raise ValueError('Native record graph has no measured roots')
    for usr, row in records.items():
        if (row.get('usr') != usr or not usr or not row.get('definition')
                or not row.get('source', {}).get('sha256') or not row.get('canonical_type')):
            raise ValueError('Native record declaration/definition is incomplete: '+usr)
        if require_complete and not row.get('children_complete'):
            raise ValueError('Native record children are not proven complete: '+usr)
        for base in row['bases']:
            if base.get('target_usr') not in records or base.get('access') not in (1, 2, 3):
                raise ValueError('Native base edge is unmeasured: '+usr)
    active, done = set(), set()

    def walk(usr):
        if usr in active:
            raise ValueError('Cyclic native base graph: '+usr)
        if usr in done:
            return
        if usr not in records:
            raise ValueError('Native root declaration is absent: '+usr)
        active.add(usr)
        for edge in records[usr]['bases']:
            walk(edge['target_usr'])
        active.remove(usr)
        done.add(usr)

    for usr in roots.values():
        walk(usr)
    if done != records.keys():
        raise ValueError('Native record graph contains disconnected declarations')
    return {'roots': len(roots), 'records': len(records),
            'base_edges': sum(len(row['bases']) for row in records.values()),
            'fields': sum(len(row['fields']) for row in records.values()),
            'methods': sum(len(row['methods']) for row in records.values())}


def public_frontier(graph: dict, usr: str, accessible: set[str]) -> list[dict]:
    """Describe public inheritance through unpublishable implementation records.

    The caller must separately prove which declarations are name-accessible.
    Unspecified specialization access (0) never grants public access here.
    No index, method, proxy, or original base declaration is changed.
    """
    validate(graph)
    result = []

    def walk(current, path):
        for edge in graph['records'][current]['bases']:
            if edge['access'] != 1:
                continue
            target = edge['target_usr']
            following = [*path, edge]
            if target in accessible:
                result.append({'target_usr': target, 'path': following})
            else:
                walk(target, following)

    walk(usr, [])
    # Keep multiple paths: ambiguity and virtual-base sharing need their own
    # native conversion checks, not a guessed deduplication by printed name.
    return result


def collect(dll, root_cursors: dict) -> dict:
    from .canonical_types import Cursor, Type, String, Location, Visitor

    def bind(name, result, arguments):
        function = getattr(dll, name)
        function.restype, function.argtypes = result, arguments
        return function

    visit = bind('clang_visitChildren', c.c_uint, [Cursor, Visitor, c.c_void_p])
    cursor_type = bind('clang_getCursorType', Type, [Cursor])
    canonical_type = bind('clang_getCanonicalType', Type, [Type])
    declaration = bind('clang_getTypeDeclaration', Cursor, [Type])
    definition = bind('clang_getCursorDefinition', Cursor, [Cursor])
    is_definition = bind('clang_isCursorDefinition', c.c_uint, [Cursor])
    specialized = bind('clang_getSpecializedCursorTemplate', Cursor, [Cursor])
    usr_of = bind('clang_getCursorUSR', String, [Cursor])
    spelling = bind('clang_getCursorSpelling', String, [Cursor])
    display = bind('clang_getCursorDisplayName', String, [Cursor])
    type_spelling = bind('clang_getTypeSpelling', String, [Type])
    access = bind('clang_getCXXAccessSpecifier', c.c_uint, [Cursor])
    virtual_base = bind('clang_isVirtualBase', c.c_uint, [Cursor])
    parent = bind('clang_getCursorSemanticParent', Cursor, [Cursor])
    location = bind('clang_getCursorLocation', Location, [Cursor])
    file_location = bind('clang_getSpellingLocation', None,
                         [Location, c.POINTER(c.c_void_p), c.POINTER(c.c_uint), c.POINTER(c.c_uint), c.POINTER(c.c_uint)])
    filename = bind('clang_getFileName', String, [c.c_void_p])
    characters = bind('clang_getCString', c.c_char_p, [String])
    dispose_string = bind('clang_disposeString', None, [String])
    argument_count = bind('clang_Type_getNumTemplateArguments', c.c_int, [Type])
    argument_type = bind('clang_Type_getTemplateArgumentAsType', Type, [Type, c.c_uint])
    result_type = bind('clang_getCursorResultType', Type, [Cursor])
    num_parameters = bind('clang_Cursor_getNumArguments', c.c_int, [Cursor])
    parameter = bind('clang_Cursor_getArgument', Cursor, [Cursor, c.c_uint])
    is_static = bind('clang_CXXMethod_isStatic', c.c_uint, [Cursor])
    is_const = bind('clang_CXXMethod_isConst', c.c_uint, [Cursor])
    is_virtual = bind('clang_CXXMethod_isVirtual', c.c_uint, [Cursor])
    is_pure = bind('clang_CXXMethod_isPureVirtual', c.c_uint, [Cursor])
    mangling = bind('clang_Cursor_getMangling', String, [Cursor])
    records, roots, pending, hashes = {}, {}, [], {}

    def text(value):
        try:
            return (characters(value) or b'').decode('utf-8')
        finally:
            dispose_string(value)

    def source(cursor):
        file, line, column, offset = c.c_void_p(), c.c_uint(), c.c_uint(), c.c_uint()
        file_location(location(cursor), c.byref(file), c.byref(line), c.byref(column), c.byref(offset))
        if not file.value:
            return None
        path = Path(text(filename(file))).resolve(strict=True)
        if str(path) not in hashes:
            hashes[str(path)] = sha256(path)
        return {'path': str(path), 'sha256': hashes[str(path)], 'line': line.value,
                'column': column.value, 'offset': offset.value}

    def declaration_ref(cursor):
        if not cursor.kind or cursor.kind >= 70:  # invalid and non-declaration cursors
            return None
        return {'usr': text(usr_of(cursor)), 'kind': cursor.kind, 'name': text(spelling(cursor)),
                'display_name': text(display(cursor)), 'access': access(cursor), 'source': source(cursor)}

    def type_info(value, depth=0):
        canonical = canonical_type(value)
        row = {'written_type': text(type_spelling(value)), 'canonical_type': text(type_spelling(canonical)),
               'type_kind': canonical.kind}
        target = declaration(canonical)
        row['declaration_usr'] = text(usr_of(target)) if target.kind in (2, 4) else None
        count = argument_count(canonical)
        row['template_argument_count'] = count
        if count > 0:
            if depth >= 64:
                raise ValueError('Native type argument recursion limit')
            arguments = [argument_type(canonical, number) for number in range(count)]
            # A non-type argument is left visibly unresolved, never parsed from
            # a USR or manufactured from a default parameter's source text.
            row['template_arguments'] = [type_info(arg, depth+1) if arg.kind else None for arg in arguments]
        return row

    def enqueue(cursor):
        actual = definition(cursor)
        if actual.kind not in (2, 4) or not is_definition(actual):
            raise ValueError('Native base has no concrete definition: '+text(display(cursor)))
        usr = text(usr_of(actual))
        if not usr:
            raise ValueError('Native base has no semantic identity')
        if usr not in records:
            # Reserve before visiting: inherited template contexts may refer
            # back to the same semantic specialization through several paths.
            records[usr] = None
            pending.append(Cursor.from_buffer_copy(actual))
        return usr

    for name, cursor in sorted(root_cursors.items()):
        roots[name] = enqueue(cursor)
    while pending:
        cursor = pending.pop()
        usr = text(usr_of(cursor))
        row = {**declaration_ref(cursor), 'definition': True,
               **type_info(cursor_type(cursor)), 'bases': [], 'fields': [], 'methods': [], 'member_templates': []}
        row['specialized_template'] = declaration_ref(specialized(cursor))
        # CIndex deliberately omits children of implicit class-template
        # specializations. A definition cursor with zero visited children is
        # not evidence for an empty class or a complete inheritance closure.
        row['children_complete'] = not row['specialized_template'] or row['specialized_template']['kind'] != 31
        row['semantic_parent'] = declaration_ref(parent(cursor))
        failures = []

        @Visitor
        def child_visitor(child, _, __):
            try:
                if child.kind == 44:  # CXXBaseSpecifier
                    info = type_info(cursor_type(child))
                    info.update(target_usr=enqueue(declaration(canonical_type(cursor_type(child)))),
                                access=access(child), virtual=bool(virtual_base(child)))
                    row['bases'].append(info)
                elif child.kind == 6:  # FieldDecl, including private storage
                    row['fields'].append({**declaration_ref(child), **type_info(cursor_type(child))})
                elif child.kind in (21, 24, 25, 26):  # method / ctor / dtor / conversion
                    parameters = [parameter(child, position) for position in range(max(0, num_parameters(child)))]
                    row['methods'].append({**declaration_ref(child), 'native_symbol': text(mangling(child)),
                        'result': type_info(result_type(child)) if child.kind in (21, 26) else None,
                        'parameters': [{'name': text(spelling(p)), **type_info(cursor_type(p))} for p in parameters],
                        'static': bool(is_static(child)), 'const': bool(is_const(child)),
                        'virtual': bool(is_virtual(child)), 'pure_virtual': bool(is_pure(child)),
                        'definition_available': bool(is_definition(definition(child)))})
                elif child.kind == 30:  # FunctionTemplate; not a concrete callable
                    row['member_templates'].append(declaration_ref(child))
                return 1
            except BaseException as error:
                failures.append(str(error))
                return 0

        visit(cursor, child_visitor, None)
        if failures:
            raise ValueError('; '.join(failures))
        records[usr] = row
    graph = {'schema_version': 1, 'algorithm': 'libclang_USR_base_closure_with_semantic_type_arguments_v1',
             'scope': 'native_declaration_evidence_not_proxy_or_ownership_qualification',
             'roots': roots, 'records': dict(sorted(records.items()))}
    graph['summary'] = validate(graph, require_complete=False)
    graph['unmeasured_definition_children'] = sorted(usr for usr, row in records.items() if not row['children_complete'])
    return graph
