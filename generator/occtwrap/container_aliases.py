"""Compiler-observed external scalar aliases for unique container identities.

These are support observations, not extra OCCT declarations. Indexed API types
and call IDs stay unchanged; only equivalent container instantiations converge.
"""
from pathlib import Path
from .model import REVIEWED_64BIT_RIDS,read_json,write_json,sha256
from .system_includes import explicit_dirs,first_match,search_dirs
from .canonical_types import canonical_results,sdk_library

SOURCE='''#include <cstdint>
struct OCCTContainerAliasProbe {
  uint8_t GlobalUInt8;
  std::uint8_t StdUInt8;
  unsigned char NativeByte;
};
'''
FIELDS={'GlobalUInt8':'uint8_t','StdUInt8':'std::uint8_t','NativeByte':'unsigned char'}


def headers(flags,rid='win-x64',clang=None):
    result=[]
    if rid.startswith('win-'):
        directories=explicit_dirs(flags)
        for name in ('cstdint','stdint.h'):
            matches=[p/name for p in directories if (p/name).is_file()]
            if len(matches)!=1:raise ValueError('The frozen scalar alias header context is ambiguous: '+name)
            result.append({'path':str(matches[0]),'sha256':sha256(matches[0])})
        return result
    # Sysroot builds: the first header on the compiler's own search list is the
    # one the preprocessor includes (libstdc++ cstdint, then Clang's stdint.h).
    directories=search_dirs(clang,flags)
    for name in ('cstdint','stdint.h'):
        path=first_match(directories,name)
        result.append({'path':str(path),'sha256':sha256(path)})
    return result


def probe(config,index,clang,root):
    if config['rid'] not in REVIEWED_64BIT_RIDS:raise ValueError('Container aliases require their measured target ABI')
    if sha256(Path(clang))!=config['production_toolchain']['identity']['tools']['clang']['sha256']:
        raise ValueError('Container alias compiler differs from the frozen toolchain')
    root.mkdir(exist_ok=False)
    source=root/'aliases.cxx'
    source.write_text(SOURCE,encoding='utf-8')
    flags=index['toolkit_flags']['TKernel']
    inputs=headers(flags,config['rid'],clang)
    record={'qualified_name':'OCCTContainerAliasProbe','methods':[],
        'field_declarations':[{'name':n,'type':t} for n,t in FIELDS.items()]}
    report=canonical_results(clang,source,flags,{str(source.resolve()):None},[record],[],root)
    if {report['fields']['OCCTContainerAliasProbe::'+name] for name in FIELDS}!={'unsigned char'}:
        raise ValueError('Observed uint8 aliases do not match the native byte type')
    def ref(p):return {'path':str(p),'sha256':sha256(p)}
    result={'kind':'compiler_observed_container_uint8_aliases','rid':config['rid'],
        'toolchain_fingerprint':config['production_toolchain']['fingerprint'],
        'compiler':ref(Path(clang)),'library':ref(sdk_library(clang)),
        'flags':flags,'headers':inputs,'source':ref(source),'report':ref(root/'canonical-results.json'),
        'aliases':{'uint8_t':'unsigned char','std::uint8_t':'unsigned char'},
        'native_compile':'not_run','managed_compile':'not_run','runtime':'not_run'}
    write_json(root/'container-aliases.json',result)
    return result


def qualify(index,config):
    bundle=index.get('container_type_aliases')
    if not bundle:
        if config.get('canonical_container_aliases') and 'production_toolchain' in config:
            raise ValueError('Actual compiler container-alias observations are required')
        return {}
    if (bundle.get('kind')!='compiler_observed_container_uint8_aliases' or bundle.get('rid')!=config['rid']
            or bundle['flags']!=index['toolkit_flags']['TKernel']
            or bundle['aliases']!={'uint8_t':'unsigned char','std::uint8_t':'unsigned char'}
            or bundle['toolchain_fingerprint']!=config['production_toolchain']['fingerprint']
            or bundle['compiler']['sha256']!=config['production_toolchain']['identity']['tools']['clang']['sha256']):
        raise ValueError('Container alias target/compiler/semantic identity changed')
    for key in ('compiler','library','source','report'):
        if sha256(Path(bundle[key]['path']))!=bundle[key]['sha256']:
            raise ValueError('Container alias evidence changed: '+key)
    if (Path(bundle['library']['path']).resolve()!=sdk_library(bundle['compiler']['path'])
            or Path(bundle['source']['path']).read_text(encoding='utf-8')!=SOURCE
            or bundle['headers']!=headers(bundle['flags'],config['rid'],bundle['compiler']['path'])):
        raise ValueError('Container alias source/library/header context changed')
    report=read_json(Path(bundle['report']['path']))
    expected={'OCCTContainerAliasProbe::'+name:'unsigned char' for name in FIELDS}
    if (report['status']!='canonical_returns_observed' or report['fields']!=expected
            or report['flags']!=bundle['flags'] or report['library_sha256']!=bundle['library']['sha256']
            or Path(report['source']).resolve()!=Path(bundle['source']['path']).resolve()
            or report.get('parse_error_code')!=0 or any(d['severity']>=3 for d in report['diagnostics'])):
        raise ValueError('Container aliases lack the exact successful compiler observation')
    return bundle['aliases']
