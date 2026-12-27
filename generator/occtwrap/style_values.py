"""Source-qualified presentation values with independently retained OCAF owners.

Material attributes are identity pins, so later mutations through another Handle
refresh the same dependency. Explorer copies rebind their root cursor to their
own copied sequence; retaining the original managed proxy would be insufficient.
"""
from pathlib import Path
from .model import read_json, sha256
from .collection_iterators import declaration
from .source import cmake_list

OWNERS = {
    'XCAFPrs_Style': ([], ['myMaterial']),
    'XCAFPrs_DocumentNode': (['Label', 'RefLabel', 'Style', 'ChildIter'], []),
    'XCAFPrs_DocumentExplorer': (['myRoots', 'myNodeStack', 'myDefStyle', 'myCurrent'], ['myColorTool', 'myVisMatTool']),
    'RWMesh_NodeAttributes': (['Style'], ['NamedData']),
}


def qualify(index, discovery, config):
    if not config.get('mesh_iterator_values'):
        return []
    manifest = config.get('style_value_manifest')
    if manifest is None:
        manifest = read_json(Path(__file__).resolve().parents[1] / 'config/style-values.json')
    records = {row['qualified_name']: row for row in index['records']}
    headers = {row['include']: row for row in discovery['headers']}
    result, seen = [], set()
    for recipe in manifest[config['rid']]:
        native = recipe['type']
        if native not in records:
            continue
        record = records[native]
        header = headers.get(recipe['header'])
        if (native in seen or not header or record['module'] != recipe['module']
                or record['header'] != recipe['header'] or header['sha256'] != recipe['header_sha256']
                or sha256(Path(header['path'])) != recipe['header_sha256']):
            raise ValueError('Presentation owner declaration changed: ' + native)
        sources = [*recipe['sources'], *[source for source in manifest['dependencies']
                                       if source['header'] in recipe['dependencies']]]
        if set(recipe['dependencies']) != {s['header'] for s in sources if s in manifest['dependencies']}:
            raise ValueError('Presentation owner dependency inventory incomplete')
        for source in sources:
            origin = headers.get(source.get('header', recipe['header']))
            if not origin or Path(source['file']).name != source['file']:
                raise ValueError('Presentation owner source origin absent')
            path = Path(origin['path']).with_name(source['file'])
            if (path.is_symlink() or source['file'] not in cmake_list(path.parent / 'FILES.cmake',
                    'OCCT_' + origin['package'] + '_FILES') or sha256(path) != source['sha256']):
                raise ValueError('Presentation owner source changed: ' + source['file'])
        fields = record.get('storage_fields', [])
        if (not record.get('storage_complete') or record.get('bases') or record.get('storage_bases')
                or record.get('transient') or record.get('template') or record.get('nested') or record.get('abstract')
                or not all(record.get(key) is True for key in ('traits_measured', 'copyable', 'copy_assignable',
                    'public_destructor', 'heap_deletable', 'nothrow_destructible'))
                or len(fields) != len(recipe['fields'])
                or {f['name']: f.get('canonical_type') for f in fields} != recipe['fields']
                or any(f.get('static') or f.get('bitfield') or not f.get('canonical_type')
                       or '*' in f['canonical_type'] or '&' in f['canonical_type'] for f in fields)):
            raise ValueError('Presentation owner complete storage/traits changed: ' + native)
        if sorted((declaration(m) for m in record['methods']), key=lambda m: m['signature']) != recipe['declarations']:
            raise ValueError('Presentation owner callable inventory changed: ' + native)
        if ((recipe['owner_fields'], recipe['attribute_fields']) != OWNERS.get(native)
                or set(recipe['owner_fields']) & set(recipe['attribute_fields'])
                or not set([*recipe['owner_fields'], *recipe['attribute_fields']]) <= recipe['fields'].keys()
                or any(not recipe['fields'][field].startswith('opencascade::handle<') for field in recipe['attribute_fields'])
                or recipe.get('copy_factory') not in (None, 'OCCTBinding::PresentationStorage::CopyDocumentExplorer')
                or bool(recipe.get('copy_factory')) != (native == 'XCAFPrs_DocumentExplorer')):
            raise ValueError('Presentation owner traversal/copy rule changed')
        seen.add(native)
        result.append({**recipe, 'verification': 'complete_source_storage_and_callables_not_compiled_or_runtime_tested'})
    return result


def native_traits(contracts, headers, document_cursor_traits=False):
    from .owned_iterators import accessor, native_traits as storage_traits
    rows = [row for row in contracts if row['header'] in headers]
    if not rows:
        return []
    # Reuse only the exact compiler-typed private readers. Attribute pins and
    # nested presentation storage require their own traversal below.
    readers = storage_traits(rows, headers, readers_only=True)
    result = ['#include "BindingOwnerTraversal.hxx"', '#include <memory>',
              '#include <Standard_DomainError.hxx>', *readers]
    if not document_cursor_traits and any('ChildIter' in row['fields'] for row in rows):
        result += ['template<> struct OCCTBinding::ValueOwnerTraits<TDF_ChildIterator> {',
                   'template<class Policy> static OCCTBinding::OwnerSnapshot Acquire(const TDF_ChildIterator& value) {',
                   'return Policy::Acquire(value.Value()); } };']
    for row in rows:
        native = row['type']
        if native == 'XCAFPrs_DocumentExplorer':
            result += ['template<> struct OCCTBinding::ValueOwnerTraits<NCollection_DynamicArray<XCAFPrs_DocumentNode>> {',
                       'template<class Policy> static OCCTBinding::OwnerSnapshot Acquire(const NCollection_DynamicArray<XCAFPrs_DocumentNode>& value) {',
                       'OCCTBinding::OwnerSnapshot result{{}, true};',
                       'for (const auto& node : value) { auto item = Policy::Acquire(node);',
                       'OCCTBinding::MergeOwners(result.owners, item.owners); result.authoritative &= item.authoritative; }',
                       'return result; } };']
        result += [f'template<> struct OCCTBinding::ValueOwnerTraits<{native}> {{',
                   f'template<class Policy> static OCCTBinding::OwnerSnapshot Acquire(const {native}& value) {{',
                   'OCCTBinding::OwnerTraversal walk(OCCTBinding::OwnersForIdentity(&value).owners);']
        for field in row['attribute_fields']:
            result += ['walk.Attribute(' + accessor(native, field, 'value') + ', [](const auto& attribute) {',
                       'return Policy::AcquireAttribute(attribute); });']
        for field in row['owner_fields']:
            result.append('walk.Merge(Policy::Acquire(' + accessor(native, field, 'value') + '));')
        result += ['return std::move(walk).Finish(); } };']
    if any(row.get('copy_factory') for row in rows):
        native = 'XCAFPrs_DocumentExplorer'
        roots = accessor(native, 'myRoots', 'source')
        original = accessor(native, 'myRootIter', 'source')
        copied_roots = accessor(native, 'myRoots', '*proxy')
        copied_cursor = accessor(native, 'myRootIter', '*proxy')
        result += ['namespace OCCTBinding::PresentationStorage {',
                   'inline XCAFPrs_DocumentExplorer* CopyDocumentExplorer(const XCAFPrs_DocumentExplorer& source) {',
                   'auto proxy = std::make_unique<XCAFPrs_DocumentExplorer>(source);',
                   f'NCollection_Sequence<TDF_Label>::Iterator original({roots}), copied({copied_roots});',
                   f'while (original.More() && !original.IsEqual({original})) {{ original.Next(); copied.Next(); }}',
                   f'if (!original.IsEqual({original})) throw OCCTBinding::GuardDomainError("Explorer root cursor does not belong to its sequence");',
                   f'const_cast<NCollection_Sequence<TDF_Label>::Iterator&>({copied_cursor}) = copied;',
                   'return proxy.release(); } }']
    return result


def required_headers(contracts, headers):
    """Close native storage traits without creating extra managed type owners."""
    selected = set(headers)
    changed = True
    while changed:
        before = set(selected)
        for row in contracts:
            if row['header'] in selected:
                selected.update(row['owner_headers'])
        changed = selected != before
    return selected
