"""Exact TDF cursor storage contracts, independent of managed parent lifetimes.

Label cursors retain their actual Data. Attribute cursors additionally pin the
current intrusive Handle, since removal from a label can release the raw field.
No arbitrary pointer constructor or pointer result is enabled by this contract.
"""
from pathlib import Path
from .model import read_json, sha256
from .collection_iterators import declaration
from .source import cmake_list


FIELDS = {
    'TDF_ChildIterator': {'myNode': 'TDF_LabelNode *', 'myFirstLevel': 'int'},
    'TDF_ChildIDIterator': {'myID': 'Standard_GUID', 'myItr': 'TDF_ChildIterator',
                            'myAtt': 'opencascade::handle<TDF_Attribute>'},
    'TDF_AttributeIterator': {'myValue': 'TDF_Attribute *', 'myWithoutForgotten': 'bool'},
}
DEPENDENCIES = {native + suffix for native in ('TDF_Label', 'TDF_LabelNode', 'TDF_Attribute', 'TDF_Data')
                for suffix in ('.hxx', '.cxx')}


def qualify(index, discovery, config):
    if not config.get('document_cursor_values'):
        return []
    manifest = config.get('document_cursor_manifest')
    if manifest is None:
        manifest = read_json(Path(__file__).resolve().parents[1] / 'config/document-cursors.json')
    records = {row['qualified_name']: row for row in index['records']}
    headers = {row['include']: row for row in discovery['headers']}
    recipes = manifest[config['rid']]
    if len({row['type'] for row in recipes}) != len(recipes) or {row['type'] for row in recipes} != FIELDS.keys():
        raise ValueError('Document cursor contract family is incomplete or duplicated')
    if not any(native in records for native in FIELDS):
        return []
    if not FIELDS.keys() <= records.keys():
        raise ValueError('Document cursor compiler inventory is incomplete')
    if {row['file'] for row in manifest['dependencies']} != DEPENDENCIES or len(manifest['dependencies']) != len(DEPENDENCIES):
        raise ValueError('Document cursor lifetime dependency inventory is incomplete')
    attribute = records.get('TDF_Attribute')
    if (not attribute or not attribute.get('storage_complete')
            or [(field['name'], field.get('canonical_type')) for field in attribute.get('storage_fields', [])
                if field['name'] == 'myNext'] != [('myNext', 'opencascade::handle<TDF_Attribute>')]):
        raise ValueError('Document cursor attribute chain layout is not indexed')
    for source in manifest['dependencies']:
        header = headers.get(source['header'])
        if not header or Path(source['file']).name != source['file']:
            raise ValueError('Document cursor dependency origin absent')
        path = Path(header['path']).with_name(source['file'])
        if (path.is_symlink() or source['file'] not in cmake_list(path.parent / 'FILES.cmake', 'OCCT_' + header['package'] + '_FILES')
                or sha256(path) != source['sha256']):
            raise ValueError('Document cursor dependency changed: ' + source['file'])
    result = []
    for recipe in recipes:
        native = recipe['type']
        record = records[native]
        header = headers.get(recipe['header'])
        if (not header or record['module'] != 'OCAF' or recipe['module'] != 'OCAF'
                or record['header'] != recipe['header'] or header['sha256'] != recipe['header_sha256']
                or sha256(Path(header['path'])) != recipe['header_sha256']):
            raise ValueError('Document cursor declaration owner changed: ' + native)
        required = {native + '.hxx', native + '.cxx'}
        if native != 'TDF_AttributeIterator':
            required.add(native + '.lxx')
        if {row['file'] for row in recipe['sources']} != required or len(recipe['sources']) != len(required):
            raise ValueError('Document cursor source inventory is incomplete')
        for source in recipe['sources']:
            path = Path(header['path']).with_name(source['file'])
            if (path.is_symlink() or source['file'] not in cmake_list(path.parent / 'FILES.cmake', 'OCCT_' + header['package'] + '_FILES')
                    or sha256(path) != source['sha256']):
                raise ValueError('Document cursor original source changed: ' + source['file'])
        fields = record.get('storage_fields', [])
        if (not record.get('storage_complete') or record.get('bases') or record.get('storage_bases')
                or any(record.get(key) for key in ('transient', 'nested', 'template', 'abstract'))
                or not all(record.get(key) is True for key in ('traits_measured', 'copyable', 'copy_assignable',
                    'public_destructor', 'heap_deletable', 'nothrow_destructible'))
                or len(fields) != len(FIELDS[native]) or recipe['fields'] != FIELDS[native]
                or {field['name']: field.get('canonical_type') for field in fields} != FIELDS[native]
                or any(field.get('static') or field.get('bitfield') for field in fields)):
            raise ValueError('Document cursor complete storage/traits changed: ' + native)
        if sorted((declaration(method) for method in record['methods']), key=lambda row: row['signature']) != recipe['declarations']:
            raise ValueError('Document cursor original callable inventory changed: ' + native)
        expected = {}
        for method in record['methods']:
            if method['access'] != 'public':
                continue
            if method['name'] in (native, 'Initialize') and method['parameters'] and method['parameters'][0]['type'] == 'const TDF_Label &':
                expected[method['signature']] = 'nonnull_label'
            elif native == 'TDF_ChildIterator' and method['name'] in ('Next', 'NextBrother'):
                expected[method['signature']] = 'current_child'
        if (len(recipe['guards']) != len(expected)
                or {row['signature']: row['check'] for row in recipe['guards']} != expected):
            raise ValueError('Document cursor guard inventory is incomplete')
        methods = {row['signature']: row for row in record['methods']}
        for guard in recipe['guards']:
            method = methods[guard['signature']]
            if (guard['role'] != 'document_cursor_checks' or guard['native_symbol'] != method.get('native_symbol')
                    or method.get('static') or method.get('template') or method.get('deleted') or method.get('variadic')
                    or method.get('linkage') not in ('installed_native_export', 'visible_definition')):
                raise ValueError('Document cursor guarded native declaration changed')
        result.append({**recipe, 'category': 'document_cursor',
                       'verification': 'complete_source_storage_and_callables_only_not_compiled_or_runtime_tested'})
    return result


def required_headers(contracts, headers):
    selected = set(headers)
    if any(row.get('category') == 'document_cursor' and row['header'] in selected for row in contracts):
        selected.add('TDF_ChildIterator.hxx')
    return selected


def owner_traits(rows):
    from .owned_iterators import accessor, native_traits
    selected = {row['type'] for row in rows if row.get('category') == 'document_cursor'}
    if not selected:
        return []
    result = ['#include "BindingOwnerTraversal.hxx"', '#include <Standard_NullObject.hxx>']
    if 'TDF_AttributeIterator' in selected:
        result += native_traits([{'type': 'TDF_Attribute', 'header': 'TDF_Attribute.hxx',
                                  'fields': {'myNext': 'opencascade::handle<TDF_Attribute>'}}],
                                ['TDF_Attribute.hxx'], readers_only=True)
    for native in FIELDS:  # Child trait precedes the embedded ChildID cursor.
        if native not in selected:
            continue
        result += [f'template<> struct OCCTBinding::ValueOwnerTraits<{native}> {{',
                   f'template<class Policy> static OCCTBinding::OwnerSnapshot Acquire(const {native}& value) {{']
        if native == 'TDF_ChildIterator':
            result.append('return Policy::Acquire(value.Value());')
        else:
            result.append('OCCTBinding::OwnerTraversal walk(OCCTBinding::OwnersForIdentity(&value).owners);')
            if native == 'TDF_ChildIDIterator':
                result.append('walk.Merge(Policy::Acquire(' + accessor(native, 'myItr', 'value') + '));')
                result.append('walk.Attribute(value.Value(), [](const auto& attribute) { return Policy::AcquireAttribute(attribute); });')
            else:
                # Removing an attribute deliberately keeps its myNext Handle.
                # Pin every actual tail identity: detaching/reassociating the
                # first attribute must not release another tail label's Data.
                result += ['std::unordered_set<const TDF_Attribute*> visited;',
                           'for (auto attribute = value.Value(); !attribute.IsNull() && visited.insert(attribute.get()).second;',
                           '     attribute = ' + accessor('TDF_Attribute', 'myNext', '*attribute') + ') {',
                           'walk.Attribute(attribute, [](const auto& item) { return Policy::AcquireAttribute(item); }); }']
            result.append('return std::move(walk).Finish();')
        result.append('} };')
    return result


def guards(binding, record, parameters, receiver='$self'):
    check = binding.iterator_guard['check']
    if check == 'nonnull_label':
        return f'if ({parameters[0].name}.IsNull()) throw OCCTBinding::GuardNullObject("Null document cursor label");'
    if check == 'current_child' and record.qualified_name == 'TDF_ChildIterator':
        return f'if (!{receiver}->More()) throw OCCTBinding::GuardNoMoreObject("No current child label");'
    raise ValueError('Unknown document cursor check')
