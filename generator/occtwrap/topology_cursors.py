"""Qualify cursors retaining a source graph outside their original C++ storage."""
from pathlib import Path

from .collection_iterators import declaration
from .model import read_json, sha256, platform_config
from .source import cmake_list


NATIVE = 'TopoDS_Iterator'
FIELDS = {'myShape': 'TopoDS_Shape', 'myIterator': 'NCollection_TListIterator<TopoDS_Shape>',
          'myOrientation': 'TopAbs_Orientation', 'myLocation': 'TopLoc_Location'}


def qualify(index, discovery, config):
    if not config.get('topology_cursor_values'):
        return []
    record = next((row for row in index['records'] if row['qualified_name'] == NATIVE), None)
    if record is None:
        return []
    manifest = read_json(platform_config('topology-cursors.json', config.get('rid', 'win-x64')))
    headers = {row['include']: row for row in discovery['headers']}
    if (record['module'] != 'Topology' or record['header'] != NATIVE + '.hxx'
            or record['bases'] or record['storage_bases'] or not record['storage_complete']
            or any(record[key] for key in ('transient', 'nested', 'template', 'abstract'))
            or not all(record[key] for key in ('traits_measured', 'copyable', 'copy_assignable',
                                             'public_destructor', 'heap_deletable', 'nothrow_destructible'))
            or {row['name']: row['canonical_type'] for row in record['storage_fields']} != FIELDS
            or any(row.get('static') or row.get('bitfield') for row in record['storage_fields'])
            or sorted((declaration(row) for row in record['methods']), key=lambda row: row['signature']) != manifest['declarations']):
        raise ValueError('Retained topology cursor storage or original declarations changed')
    for source in manifest['sources']:
        header = headers.get(source['header'])
        if not header or Path(source['file']).name != source['file']:
            raise ValueError('Topology cursor source identity absent')
        path = Path(header['path']).with_name(source['file'])
        if (path.is_symlink() or source['file'] not in cmake_list(path.parent / 'FILES.cmake', 'OCCT_' + header['package'] + '_FILES')
                or sha256(path) != source['sha256']):
            raise ValueError('Topology cursor lifecycle source changed: ' + source['file'])
    methods = {row['name']: row for row in record['methods']}
    return [{'type': NATIVE, 'module': 'Topology', 'header': NATIVE + '.hxx', 'fields': {},
             'category': 'retained_topology_cursor', 'sources': manifest['sources'],
             'constructor_factory': 'OCCTBinding::TopologyCursorStorage::Create',
             'copy_factory': 'OCCTBinding::TopologyCursorStorage::Copy',
             'guards': [{'signature': methods[name]['signature'], 'native_symbol': methods[name]['native_symbol'],
                         'role': 'retained_topology_checks', 'operation': name} for name in ('Initialize', 'Next', 'Value')],
             'ownership': 'independent_native_root_TShape_Handle_in_proxy_registry',
             'mutation_contract': 'source_child_list_structural_mutation_invalidates_original_cursor; synchronize_and_reinitialize_all_cursor_copies',
             'verification': 'source_inputs_only'}]


def guards(binding, receiver):
    operation = binding.iterator_guard['operation']
    if operation in ('Next', 'Value'):
        failure = 'GuardNoMoreObject' if operation == 'Next' else 'GuardNoSuchObject'
        return f'if (!{receiver}->More()) throw OCCTBinding::{failure}("No current direct child shape");'
    return ''
