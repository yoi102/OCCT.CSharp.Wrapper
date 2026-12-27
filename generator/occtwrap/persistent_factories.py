"""Replay actual new-expression types and complete private factory storage."""
from __future__ import annotations

import hashlib
import re

from .clang_index import canonical
from .persistent_templates import resolve_base
from .policy import bare, handle_target


def record_type_names(tree: dict) -> dict[str, str]:
    """Bind JSON declaration IDs to actual RecordType spellings in that AST.

    Template-template arguments may have no payload in TemplateArgument JSON.
    The compiler's actual RecordType still names the complete specialization;
    a declaration-ID edge supplies identity without guessing template defaults.
    """
    alternatives, stack = {}, [tree]
    while stack:
        node = stack.pop()
        if node.get('kind') == 'RecordType' and node.get('decl', {}).get('id'):
            value = node.get('type', {})
            name = canonical(value.get('desugaredQualType', value.get('qualType', '')))
            identity = node['decl']['id']
            if name:
                alternatives.setdefault(identity, set()).add(name)
        stack.extend(node.get('inner', []))
    # One declaration can be printed with lexical qualification omitted at a
    # use site. Identity is established by the compiler's declaration ID, not
    # by those strings. Keep the most explicit existing compiler spelling;
    # never manufacture a template argument or parse a USR to complete it.
    return {identity: sorted(values, key=lambda value: (-len(value), value))[0]
            for identity, values in alternatives.items()}


def allocated_type(factory: dict) -> str:
    """Read the actual complete constructed type, not an unqualified new spelling."""
    if len(factory.get('template_arguments', [])) != 1:
        raise ValueError('Persistent factory needs one actual template argument')
    allocations, stack = [], [factory['node']]
    while stack:
        node = stack.pop()
        if node.get('kind') == 'CXXNewExpr':
            allocations.append(node)
        stack.extend(node.get('inner', []))
    if len(allocations) != 1:
        raise ValueError('Factory allocation body is absent or ambiguous')
    constructors = [node for node in allocations[0].get('inner', [])
                    if node.get('kind') == 'CXXConstructExpr' and node.get('constructionKind') == 'complete']
    if len(constructors) != 1:
        raise ValueError('Factory allocation lacks an actual complete constructor type')
    native = constructors[0]['type']
    name = canonical(native.get('desugaredQualType', native['qualType']))
    if any(token in name for token in ('*', '&', '<dependent', '<unmeasured')):
        raise ValueError('Factory actual constructor type is unresolved')
    return name


def self_parameter_type(node: dict) -> str | None:
    """Read a specialization's own implicit copy/move parameter type.

    Some template-template arguments are absent even from RecordType nodes.
    Implicitly defaulted copy/move declarations still carry the compiler's
    fully instantiated self type. Both, when present, must agree exactly.
    """
    values = set()
    for child in node.get('inner', []):
        if (child.get('kind') != 'CXXConstructorDecl' or not child.get('isImplicit')
                or child.get('explicitlyDefaulted') != 'default'):
            continue
        parameters = [item for item in child.get('inner', []) if item.get('kind') == 'ParmVarDecl']
        if len(parameters) != 1:
            continue
        value = parameters[0]['type']
        spelling = canonical(value.get('desugaredQualType', value['qualType']))
        if not spelling.rstrip().endswith('&'):
            continue
        native = bare(spelling)
        if native.startswith(node['name'] + '<'):
            values.add(native)
    if len(values) > 1:
        raise ValueError('Implicit copy/move self types disagree')
    return next(iter(values)) if values else None


def storage_plan(batches: list[dict], index: dict, inheritance: dict) -> dict:
    declarations, factories = {}, {}
    for batch in batches:
        for row in batch['records']:
            if not row['node'].get('completeDefinition'):
                raise ValueError('Factory storage record is incomplete')
            name = canonical(row['identity'])
            fields = [child for child in row['node'].get('inner', []) if child.get('kind') == 'FieldDecl']
            shape = [(field.get('name'), field.get('type')) for field in fields]
            if name in declarations:
                previous = declarations[name]
                old = [(field.get('name'), field.get('type')) for field in previous['fields']]
                if shape != old or row['bases'] != previous['original']['bases'] or row['source_sha256'] != previous['original']['source_sha256']:
                    raise ValueError('Actual factory storage differs between original TUs: ' + name)
            declarations[name] = {'original': row, 'fields': fields}
        for factory in batch['factories']:
            target = allocated_type(factory)
            factories.setdefault(target, []).append({'owner': factory['owner'],
                                                    'template_arguments': factory['template_arguments'],
                                                    'factory_node_id': factory['node']['id'],
                                                    'native_symbol': factory['node'].get('mangledName')})

    originals = {row['qualified_name']: row for row in index['records'] if not row.get('template')}
    names = set(declarations) | set(originals)
    aliases = inheritance['semantic_type_spellings']
    closure, active = {}, set()

    def visit(name):
        if name in active:
            raise ValueError('Cyclic actual factory inheritance')
        if name in closure:
            return
        active.add(name)
        if name in declarations:
            row = declarations[name]
            original = row['original']
            bases = [canonical(edge['type'].get('desugaredQualType', edge['type']['qualType'])) for edge in original['bases']]
            fields = [{'name': field.get('name'), 'source_type': canonical(field['type'].get('desugaredQualType', field['type']['qualType'])),
                       'bitfield': bool(field.get('isBitfield')), 'original_node_id': field['id']}
                      for field in row['fields']]
            identity = {'source': original['source'], 'source_sha256': original['source_sha256'],
                        'original_node_id': original['node']['id'],
                        'source_kind': 'original_factory_AST'}
        elif name in originals:
            row = originals[name]
            bases = row.get('storage_bases', row.get('bases', []))
            if not row.get('storage_complete'):
                raise ValueError('Factory base storage is incomplete: ' + name)
            fields = [{'name': field['name'], 'source_type': field.get('canonical_type') or field['type'],
                       'bitfield': field.get('bitfield', False), 'original_node_id': None}
                      for field in row['storage_fields']]
            identity = {'header': row['header'], 'source_kind': 'original_index'}
        else:
            raise ValueError('Factory actual record is absent: ' + name)
        resolved = [resolve_base(base, name, names, aliases) for base in bases]
        for base in resolved:
            visit(base)
        active.remove(name)
        closure[name] = {**identity, 'fields': fields, 'bases': bases, 'resolved_bases': resolved}

    def receiver_fields(target):
        fields = {}

        def collect(name):
            if name != 'Standard_Transient':
                for field in closure[name]['fields']:
                    member = field['name']
                    if member in fields or not re.fullmatch(r'[A-Za-z_]\w*', member or '') or field['bitfield']:
                        raise ValueError('Factory inherited field is ambiguous or unsupported: ' + target)
                    fields[member] = (name, field)
            for base in closure[name]['resolved_bases']:
                collect(base)

        collect(target)
        return fields

    receivers = set(factories)
    queue = sorted(receivers)
    for target in queue:
        visit(target)
        for owner, field in receiver_fields(target).values():
            held = handle_target(canonical(field['source_type']))
            if held in declarations and held not in receivers:
                receivers.add(held)
                queue.append(held)
    result = []
    for target in sorted(receivers):
        digest = hashlib.sha256(target.encode()).hexdigest()[:24]
        alias, tag = 'FactoryType_' + digest, 'FactoryTag_' + digest
        operations = []
        for member, (owner, field) in sorted(receiver_fields(target).items()):
            field_digest = hashlib.sha256((target + '::' + owner + '::' + member).encode()).hexdigest()[:24]
            operations.append({'receiver_canonical_type': target, 'receiver_expression': alias,
                               'declaring_record': owner, 'field': member, 'source_type': field['source_type'],
                               'tag': 'FactoryFieldTag_' + field_digest, 'type_alias': 'FactoryFieldType_' + field_digest,
                               'alias_identity': 'OCCTBinding::OwnerStorage::FactoryFieldType_' + field_digest})
        result.append({'type': target, 'tag': tag, 'type_alias': alias,
                       'alias_identity': 'OCCTBinding::OwnerStorage::' + alias,
                       'factories': factories.get(target, []), 'fields': operations})
    return {'status': 'original_factory_storage_replayed_not_semantically_qualified', 'targets': result,
            'records': closure, 'summary': {'factory_specializations': sum(len(value) for value in factories.values()),
                                           'distinct_factory_types': len(factories), 'reader_receivers': len(result),
                                           'stored_handle_receivers': len(receivers - factories.keys()), 'inheritance_records': len(closure),
                                           'field_accesses': sum(len(row['fields']) for row in result)},
            'new_API_inputs': 0}


def source(plan: dict, headers: list[str]) -> str:
    from .persistent_owners import nested_source
    lines = ['#include "BindingOwnerTypes.hxx"', '#include "BindingOwnerFields.hxx"',
             '#include <type_traits>', '#include <utility>',
             *['#include <' + header + '>' for header in headers],
             'namespace OCCTBinding::OwnerStorage {']
    for row in plan['targets']:
        tag = row['tag']
        lines += [f'struct {tag} {{ friend auto BindingOwnerType({tag}) noexcept; }};',
                  f'template struct TypeAccess<{tag}, ::{row["type"]}>;',
                  f'using {row["type_alias"]} = typename decltype(BindingOwnerType({tag}{{}}))::type;',
                  f'static_assert(std::is_base_of_v<{"StdObjMgt_Persistent" if row["factories"] else "Standard_Transient"}, {row["type_alias"]}>);']
    lines += ['}', nested_source([field for row in plan['targets'] for field in row['fields']], None).rstrip()]
    return '\n'.join(lines) + '\n'
