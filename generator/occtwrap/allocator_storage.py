"""Exact allocator implementations eligible for address-free allocation leases.

Global Base/Heap allocators have no bulk reset. Other exact frozen families
transfer their sole Handle; they cannot restore it while any raw block lives.
Unknown overrides and custom source remain pending, never assumed nonthrowing.
"""
from pathlib import Path
from .model import REVIEWED_64BIT_RIDS, read_json, sha256, platform_config


def qualify(policy, discovery, config):
    if not config.get('allocator_raw_storage'):
        return []
    recipe = read_json(platform_config('allocator-storage.json', config.get('rid', 'win-x64')))
    names = {row['type'] for row in recipe['types']}
    if not names & policy.records.keys():
        return []  # A fixture cannot invent original allocator classes.
    if config['rid'] not in REVIEWED_64BIT_RIDS or not names <= policy.records.keys():
        raise ValueError('Complete allocator source family on a reviewed 64-bit RID is required')
    headers = {row['include']: row for row in discovery['headers']}
    for row in recipe['types']:
        name = row['type']
        record = policy.records[name]
        if (not record.transient or record.template or name in policy.excluded_types
                or record.header != name+'.hxx'
                or record.bases != (['Standard_Transient'] if name == 'NCollection_BaseAllocator' else ['NCollection_BaseAllocator'])):
            raise ValueError('Allocator original type identity changed: '+name)
        header = headers.get(record.header)
        if not header or header['toolkit'] != 'TKernel' or header['module'] != 'Foundation':
            raise ValueError('Allocator original module ownership changed: '+name)
        for source in row['sources']:
            path = Path(header['path']).with_name(source['file'])
            if sha256(path) != source['sha256']:
                raise ValueError('Allocator implementation requires review: '+str(path))
        if header['sha256'] != row['sources'][0]['sha256']:
            raise ValueError('Allocator discovery header differs from frozen implementation')
        for field in row.get('fields', []):
            actual = [f for f in record.storage_fields if f.name == field['name']]
            if len(actual) != 1 or actual[0].canonical_type != field['type']:
                raise ValueError('Allocator typed private field identity changed: '+name+'::'+field['name'])
        if any(m.name == 'BeginAllocatorStorage' for m in policy.visible_methods(record)):
            raise ValueError('Allocator transfer helper conflicts with original API')
    return recipe['types']


def begin(record):
    return ('  OCCTBinding::AllocatorLease BeginAllocatorStorage() { return '
            'OCCTBinding::AllocatorLease::Take(*$self); }')
