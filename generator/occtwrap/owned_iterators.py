"""Qualify owning Handle-backed iterator values and their exact state guards.

Read compiler-typed Handle/int fields without running Content/Start. Native
copying/sharing and valid calls retain their original behavior. Borrowed cursor
types cannot qualify from an Iterator suffix or a copyable trait alone.
"""
from pathlib import Path
import hashlib
import re
from .model import read_json, sha256
from .source import cmake_list


def qualify(index, discovery, config):
    if not config.get('owned_iterator_values'):
        return []
    recipes = config.get('owned_iterator_contracts')
    if recipes is None:
        recipes = read_json(Path(__file__).resolve().parents[1]/'config/owned-iterators.json').get(config['rid'], [])
    records = {r['qualified_name']: r for r in index['records']}
    result, seen = [], set()
    for recipe in recipes:
        record = records.get(recipe['type'])
        if record is None:
            continue
        headers = [h for h in discovery['headers'] if h['include'] == recipe['header']]
        if (len(headers) != 1 or record['module'] != recipe['module'] or record['header'] != recipe['header']
                or headers[0]['sha256'] != recipe['header_sha256'] or sha256(Path(headers[0]['path'])) != recipe['header_sha256']):
            raise ValueError('Owned iterator original header/owner changed: '+recipe['type'])
        header = headers[0]
        source = Path(header['path']).parent/recipe['source']
        if (Path(recipe['source']).name != recipe['source'] or source.is_symlink()
                or recipe['source'] not in cmake_list(source.parent/'FILES.cmake', 'OCCT_'+header['package']+'_FILES')
                or sha256(source) != recipe['source_sha256'] or recipe['type'] in seen):
            raise ValueError('Owned iterator source/manifest changed')
        fields = record.get('storage_fields', [])
        actual = {f['name']: f.get('canonical_type') for f in fields}
        if (not record.get('storage_complete') or record.get('storage_bases') or record.get('bases')
                or record.get('transient') or record.get('template') or record.get('nested')
                or record.get('abstract') or not all(record.get(key) is True for key in
                    ('traits_measured', 'copyable', 'copy_assignable', 'public_destructor', 'heap_deletable', 'nothrow_destructible'))
                or len(fields) != len(recipe['fields']) or actual != recipe['fields']
                or any(f.get('bitfield') or f.get('static') for f in fields)
                or not re.fullmatch(r'[A-Za-z_]\w*', recipe['type'])
                or any(not re.fullmatch(r'[A-Za-z_]\w*', name) for name in actual)
                or any(not value or ('*' in value or '&' in value) or not (
                    value == 'int' or value.startswith('opencascade::handle<')) for value in actual.values())):
            raise ValueError('Owned iterator complete Handle/int storage requires review: '+recipe['type'])
        methods = {m['signature']: m for m in record['methods']}
        guarded = set()
        for guard in recipe['guards']:
            method = methods.get(guard['signature'])
            if (method is None or method.get('native_symbol') != guard['native_symbol']
                    or method.get('access') != 'public' or method.get('static') or method.get('template')
                    or method.get('deleted') or method.get('variadic')
                    or method.get('linkage') not in ('installed_native_export', 'visible_definition', 'virtual_dispatch')
                    or guard['role'] not in ('cursor_value', 'cursor_increment', 'integer_increment', 'nonnull_handle', 'nonnull_items', 'distinct_lists')
                    or guard.get('field') not in actual or guard['signature'] in guarded):
                raise ValueError('Owned iterator exact guarded declaration changed: '+guard['signature'])
            field_type = actual[guard['field']]
            if (guard['role'] in ('cursor_value', 'cursor_increment') and field_type != 'opencascade::handle<Interface_IntVal>'
                    or guard['role'] == 'integer_increment' and field_type != 'int'
                    or guard['role'] in ('nonnull_items', 'distinct_lists') and not field_type.startswith(
                        'opencascade::handle<NCollection_HSequence<opencascade::handle<')):
                raise ValueError('Owned iterator guard storage category changed')
            if guard['role'] in ('nonnull_handle', 'distinct_lists'):
                position = guard.get('parameter')
                if type(position) is not int or position < 0 or position >= len(method['parameters']):
                    raise ValueError('Owned iterator guard argument changed')
                spelling = ''.join(method['parameters'][position]['type'].split())
                if (guard['role'] == 'nonnull_handle' and not spelling.startswith('constopencascade::handle<')
                        or guard['role'] == 'distinct_lists' and spelling != recipe['type']+'&'):
                    raise ValueError('Owned iterator guard argument type changed')
            guarded.add(guard['signature'])
        seen.add(recipe['type'])
        result.append({**recipe, 'verification': 'source_storage_and_declarations_qualified_not_compiled_or_runtime_tested'})
    from .collection_iterators import qualify as qualify_collections
    additional = qualify_collections(index, discovery, config)
    if seen & {row['type'] for row in additional}:
        raise ValueError('Iterator storage has multiple owning source contracts')
    from .mesh_iterators import qualify as qualify_mesh
    mesh=qualify_mesh(index,discovery,config)
    if (seen|{row['type'] for row in additional}) & {row['type'] for row in mesh}:
        raise ValueError('Iterator source categories overlap')
    from .document_cursors import qualify as qualify_documents
    documents = qualify_documents(index, discovery, config)
    if (seen | {row['type'] for row in additional + mesh}) & {row['type'] for row in documents}:
        raise ValueError('Document cursor source categories overlap')
    from .topology_cursors import qualify as qualify_topology
    topology = qualify_topology(index, discovery, config)
    if (seen | {row['type'] for row in additional + mesh + documents}) & {row['type'] for row in topology}:
        raise ValueError('Topology cursor source categories overlap')
    return result + additional + mesh + documents + topology


def field_name(native, field):
    return 'Field_'+hashlib.sha256((native+'::'+field).encode()).hexdigest()[:20]


def accessor(native, field, value):
    return 'OCCTBinding::IteratorStorage::'+field_name(native, field)+'('+value+')'


def required_headers(contracts, headers):
    selected = set(headers)
    by_type = {row['type']: row for row in contracts}
    changed = True
    while changed:
        before = set(selected)
        for row in contracts:
            if row['header'] not in selected:
                continue
            selected.update(by_type[base]['header'] for base in row.get('bases', []) if base in by_type)
            if row.get('category') == 'owning_mesh_iterator':
                selected.add('XCAFPrs_Style.hxx')
        changed = selected != before
    from .document_cursors import required_headers as document_headers
    return document_headers(contracts, selected)


def native_traits(contracts, headers, readers_only=False):
    rows = [r for r in contracts if r['header'] in headers]
    if not rows:
        return []
    result = ['#include "BindingPrivateFields.hxx"']
    if not readers_only:
        result += ['#include <limits>', '#include <Interface_IntVal.hxx>', '#include <IFSelect_Selection.hxx>',
                   '#include <Standard_NoMoreObject.hxx>', '#include <Standard_NoSuchObject.hxx>']
    result.append('namespace OCCTBinding::IteratorStorage {')
    for row in rows:
        native = row['type']
        for field, value_type in row['fields'].items():
            name = field_name(native, field)
            tag = 'Tag_'+name
            result += [f'struct {tag} {{ using Type = {value_type} {native}::*; friend constexpr Type BindingMember({tag}) noexcept; }};',
                       f'template struct FieldAccess<{tag}, &{native}::{field}>;',
                       f'inline decltype(auto) {name}(const {native}& value) noexcept {{ return (value.*BindingMember({tag}{{}})); }}']
    result.append('}')
    if readers_only:
        return result
    for row in rows:
        if row.get('category') in ('document_cursor', 'retained_topology_cursor'):
            continue
        result += [f'template<> struct OCCTBinding::ValueOwnerTraits<{row["type"]}> {{',
                   f'template<class Policy> static OCCTBinding::OwnerSnapshot Acquire(const {row["type"]}& value) {{',
                   'OCCTBinding::OwnerSnapshot result{{}, true};']
        for base in row.get('bases',[]):
            result += [f'{{ auto item = Policy::Acquire(static_cast<const {base}&>(value));',
                       'OCCTBinding::MergeOwners(result.owners, item.owners); result.authoritative &= item.authoritative; }']
        for field, value_type in row['fields'].items():
            if not value_type.startswith('opencascade::handle<') and field not in row.get('owner_fields', []):
                continue
            result += ['{ auto item = Policy::Acquire('+accessor(row['type'], field, 'value')+');',
                       'OCCTBinding::MergeOwners(result.owners, item.owners); result.authoritative &= item.authoritative; }']
        result += ['return result; }', '};']
    from .document_cursors import owner_traits
    if any(row.get('category') == 'retained_topology_cursor' for row in rows):
        result.append('#include "BindingTopologyCursors.hxx"')
    return result + owner_traits(rows)


def guards(binding, record, parameters, receiver='$self'):
    rule = binding.iterator_guard
    if not rule:
        return ''
    if rule['role'] == 'owned_collection_checks':
        from .collection_iterators import guards as collection_guards
        return collection_guards(binding, record, parameters, receiver)
    if rule['role']=='owning_mesh_checks':
        from .mesh_iterators import guards as mesh_guards
        return mesh_guards(binding,record,parameters,receiver)
    if rule['role'] == 'document_cursor_checks':
        from .document_cursors import guards as document_guards
        return document_guards(binding, record, parameters, receiver)
    if rule['role'] == 'retained_topology_checks':
        from .topology_cursors import guards as topology_guards
        return topology_guards(binding, receiver)
    role, native = rule['role'], record.qualified_name
    value = accessor(native, rule['field'], '*'+receiver)
    if role == 'nonnull_handle':
        parameter = parameters[rule['parameter']].name
        return f'if ({parameter}.IsNull()) throw OCCTBinding::GuardNullObject("Null iterator input Handle");'
    if role == 'cursor_value':
        return f'if ({value}.IsNull()) throw OCCTBinding::GuardNoSuchObject("{native}");'
    if role == 'cursor_increment':
        return (f'if ({value}.IsNull()) throw OCCTBinding::GuardNoMoreObject("{native}"); '
                f'if ({value}->Value() == (std::numeric_limits<int>::max)()) throw OCCTBinding::GuardOutOfRange("Iterator cursor overflow");')
    if role == 'integer_increment':
        return f'if ({value} == (std::numeric_limits<int>::max)()) throw OCCTBinding::GuardOutOfRange("Iterator cursor overflow");'
    if role == 'distinct_lists':
        other = parameters[rule['parameter']].name
        return f'if ({value}.get() == {accessor(native, rule["field"], other)}.get()) throw OCCTBinding::GuardDomainError("Aliased iterator append would not terminate");'
    if role == 'nonnull_items':
        return (f'if (!{value}.IsNull()) {{ auto length = {value}->Length(); '
                'if (length == (std::numeric_limits<int>::max)()) throw OCCTBinding::GuardOutOfRange("Iterator length overflow"); '
                f'for (int item=1; item<=length; ++item) if ({value}->Value(item).IsNull()) '
                'throw OCCTBinding::GuardNullObject("Null iterator entity"); }')
    raise ValueError('Unrecognized iterator guard')
