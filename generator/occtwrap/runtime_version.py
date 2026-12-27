"""Foundation helper reading the original loaded TKernel version export."""
from pathlib import Path

from .collection_iterators import declaration
from .model import read_json, sha256
from .source import cmake_list


def qualify(index, discovery, config):
    if not config.get('native_occt_version'):
        return None
    recipe = read_json(Path(__file__).resolve().parents[1] / 'config/runtime-version.json')
    methods = [method for scope in index['scopes'] if scope['name'] == '' and scope['module'] == 'Foundation'
               for method in scope['methods'] if method['signature'] == '::OCCT_Version_String_Complete()']
    if not methods:
        if config.get('production_toolchain'):
            raise ValueError('Original OCCT runtime version export required')
        return None
    if len(methods) != 1 or declaration(methods[0]) != recipe['declaration']:
        raise ValueError('Original OCCT version export declaration changed')
    headers = {row['include']: row for row in discovery['headers']}
    for source in recipe['sources']:
        header = headers.get(source['header'])
        if not header or Path(source['file']).name != source['file']:
            raise ValueError('Runtime version original source identity absent')
        path = Path(header['path']).with_name(source['file'])
        if (source['file'] not in cmake_list(path.parent / 'FILES.cmake', 'OCCT_' + header['package'] + '_FILES')
                or sha256(path) != source['sha256']):
            raise ValueError('Runtime version original source changed: ' + source['file'])
    if any(method['name'] == 'OcctVersion' for scope in index['scopes'] if scope['name'] == ''
           for method in scope['methods']):
        raise ValueError('Runtime version helper collides with an original global function')
    return {'managed_type': 'OCCT.OCCTFoundation', 'method': 'public static string OcctVersion();',
            'owner': 'Foundation', 'native_export': 'OCCT_Version_String_Complete',
            'native_source': 'Standard_VersionInfo.cxx returns OCC_VERSION_COMPLETE from Standard_Version.hxx',
            'value_source': 'loaded_TKernel_original_export', 'result': 'independent_managed_string',
            'sources': recipe['sources'], 'actions': 1, 'original_slot_addition': 0,
            'verification': 'source_inputs_only'}


def interface():
    return ['%inline %{', 'std::string OcctVersion() {',
            '  const char* version = ::OCCT_Version_String_Complete();',
            '  if (!version) throw OCCTBinding::GuardProgramError("Null original OCCT version string");',
            '  return std::string(version);', '}','%}']
