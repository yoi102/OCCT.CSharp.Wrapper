"""Hash-bound virtual stream call family, with runtime dispatch qualification."""
from pathlib import Path

from .collection_iterators import declaration
from .model import read_json, sha256, platform_config
from .source import cmake_list


def snapshot(record):
    return {'bases': record['bases'], 'storage_bases': record['storage_bases'],
            'storage_complete': record['storage_complete'],
            'fields': {row['name']: row['canonical_type'] for row in record['storage_fields']},
            'methods': sorted(({**declaration(row), 'virtual_method': row['virtual_method']} for row in record['methods']),
                              key=lambda row: row['signature'])}


def qualify(index, discovery, config):
    if not config.get('shape_set_memory_streams'):
        return {}
    records = {row['qualified_name']: row for row in index['records']}
    if 'TopTools_ShapeSet' not in records:
        return {}
    manifest = read_json(platform_config('shape-set-streams.json', config.get('rid', 'win-x64')))
    headers = {row['include']: row for row in discovery['headers']}
    family = {'TopTools_ShapeSet'}
    while True:
        descendants = {name for name, row in records.items() if set(row['bases']) & family}
        if descendants <= family:
            break
        family |= descendants
    if family != {'TopTools_ShapeSet', 'BRepTools_ShapeSet'}:
        raise ValueError('ShapeSet virtual stream receiver family changed')
    for name, expected in manifest['records'].items():
        if name not in records or snapshot(records[name]) != expected:
            raise ValueError('ShapeSet stream call family declarations or storage changed: ' + name)
    for source in manifest['sources']:
        header = headers.get(source['header'])
        if not header or Path(source['file']).name != source['file']:
            raise ValueError('ShapeSet stream source origin absent')
        path = Path(header['path']).with_name(source['file'])
        if (path.is_symlink() or source['file'] not in cmake_list(path.parent / 'FILES.cmake', 'OCCT_' + header['package'] + '_FILES')
                or sha256(path) != source['sha256']):
            raise ValueError('ShapeSet stream source call family changed: ' + source['file'])
    methods = {row['signature']: row for row in records['TopTools_ShapeSet']['methods']}
    result = {}
    for contract in manifest['methods']:
        method = methods.get(contract['signature'])
        if not method or method['access'] != 'public' or method['result'] != 'void' or method['native_symbol'] != contract['native_symbol']:
            raise ValueError('Original ShapeSet Read signature changed')
        result[method['signature']] = {**contract, 'parameters': [{'index': contract['stream_parameter'], 'direction': 'input'}],
            'return_alias_parameters': [], 'return_kind': None,
            'source_family': 'reviewed_shape_set_native_dispatch',
            'lifetime': 'call_scoped_under_runtime_receiver_and_default_geometry_handler_checks',
            'sources': manifest['sources'], 'original_result': 'preserved_void',
            'native_stream_default_overloads_pending': []}
    return result
