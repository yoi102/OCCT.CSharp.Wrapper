"""Source-reviewed strings owned by a transient descriptor's tail allocation."""
from pathlib import Path

from .collection_iterators import declaration
from .model import read_json, sha256, platform_config
from .source import cmake_list


def qualify(index,discovery,config):
    if not config.get('descriptor_owned_cstring_returns'):
        return {}
    records = {row['qualified_name']:row for row in index['records']}
    record = records.get('Standard_Type')
    if not record:
        return {}
    recipe = read_json(platform_config('descriptor-strings.json', config.get('rid', 'win-x64')))
    methods = [row for row in record['methods'] if row['signature'] == recipe['declaration']['signature']]
    if (len(methods) != 1 or declaration(methods[0]) != recipe['declaration'] or record['module'] != 'Foundation'
            or record['bases'] != ['Standard_Transient']
            or {row['name']:row['type'] for row in record['storage_fields']} != recipe['storage_fields']):
        raise ValueError('Original Standard_Type descriptor/string declaration or storage changed')
    headers = {row['include']:row for row in discovery['headers']}
    for source in recipe['sources']:
        header = headers.get(source['header'])
        if not header or Path(source['file']).name != source['file']:
            raise ValueError('Descriptor string original source identity absent')
        path = Path(header['path']).with_name(source['file'])
        if (path.is_symlink() or source['file'] not in cmake_list(path.parent / 'FILES.cmake','OCCT_' + header['package'] + '_FILES')
                or sha256(path) != source['sha256']):
            raise ValueError('Descriptor string allocation/lifetime source changed')
    method = methods[0]
    return {method['signature']:{'native_symbol':method['native_symbol'],'nonnull':True,'source_family':'descriptor_owned_tail_allocation',
        'lifetime':'Handle_owns_Standard_Type_and_original_nonnull_deep_copied_Name_until_copy_finishes',
        'native_result_policy':'original_call_once_independent_nonnull_UTF8_string_copy','sources':recipe['sources']}}
