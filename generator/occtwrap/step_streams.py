"""Hash-bound STEP stream parsing with reviewed virtual work-library dispatch."""
from pathlib import Path

from .collection_iterators import declaration
from .model import read_json, sha256, platform_config
from .source import cmake_list


def qualify(index, discovery, config):
    if not config.get('step_memory_streams'):
        return {}
    records = {row['qualified_name']: row for row in index['records']}
    record = records.get('STEPControl_Reader')
    if not record:
        return {}
    manifest = read_json(platform_config('step-streams.json', config.get('rid', 'win-x64')))
    headers = {row['include']: row for row in discovery['headers']}
    for source in manifest['sources']:
        header = headers.get(source['header'])
        if not header or Path(source['file']).name != source['file']:
            raise ValueError('STEP stream original source identity missing')
        path = Path(header['path']).with_name(source['file'])
        if (path.is_symlink() or source['file'] not in cmake_list(path.parent / 'FILES.cmake', 'OCCT_' + header['package'] + '_FILES')
                or sha256(path) != source['sha256']):
            raise ValueError('STEP stream original call graph changed: ' + source['file'])
    methods = {row['signature']: row for row in record['methods']}
    result = {}
    for rule in manifest['methods']:
        method = methods.get(rule['signature'])
        if not method or {**declaration(method), 'virtual_method': method['virtual_method']} != rule:
            raise ValueError('Original STEP ReadStream declaration changed')
        if record['module'] != 'STEP' or record['header'] != 'STEPControl_Reader.hxx':
            raise ValueError('STEP stream receiver owner changed')
        parameters = [{'index': position, 'direction': 'input'} for position, parameter in enumerate(method['parameters'])
                      if parameter['type'] == 'std::istream &']
        if len(parameters) != 1:
            raise ValueError('STEP stream needs exactly one original input reference')
        result[method['signature']] = {'signature': method['signature'], 'native_symbol': method['native_symbol'],
            'parameters': parameters, 'return_alias_parameters': [], 'return_kind': None,
            'source_family': 'reviewed_STEP_reader_native_dispatch',
            'lifetime': 'call_scoped_under_exact_reader_and_work_library_checks',
            'sources': manifest['sources'], 'original_result': 'preserved_IFSelect_ReturnStatus',
            'original_path': 'unchanged_theName_passed_to_original_then_SetLoadedFile_after_success',
            'native_stream_default_overloads_pending': []}
    return result
