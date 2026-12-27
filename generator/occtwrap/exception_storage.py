"""Source-locked exception copy-storage guard and SWIG temporary specializations."""
from pathlib import Path
from .model import read_json, sha256
from .policy import references


def qualify(index, discovery, config):
    if not index.get('external_support_bases'):
        return []
    if not config.get('standard_exception_support'):
        raise ValueError('External exception inheritance requires its storage protocol')
    recipe = read_json(Path(__file__).resolve().parents[1]/'config/exception-storage.json')
    runtime = config.get('production_toolchain', {}).get('identity', {}).get('tools', {}).get('swig_library', {})
    locked_runtime = {row['path']: row['sha256'] for row in runtime.get('files', [])}
    if locked_runtime.get(recipe['swig_runtime']['file']) != recipe['swig_runtime']['sha256']:
        raise ValueError('SWIG value temporary runtime requires review')
    headers = {row['include']: row for row in discovery['headers']}
    for source in recipe['sources']:
        header = headers.get('Standard_Failure.hxx')
        if header is None or sha256(Path(header['path']).with_name(source['file'])) != source['sha256']:
            raise ValueError('Original exception message storage needs review')
    by_name = {r['qualified_name']: r for r in index['records']}
    if by_name.get('Standard_Failure', {}).get('bases') != ['std::exception']:
        raise ValueError('Original OCCT exception base changed')
    names = {'Standard_Failure'}
    while True:
        added = names | {name for name, row in by_name.items() if any(base in names for base in row['bases'])}
        if names == added: break
        names = added
    for name in names:
        record = by_name[name]
        if not record.get('traits_measured') or not record.get('nothrow_destructible') or not record.get('public_destructor'):
            raise ValueError('Exception lifetime traits are not measured: '+name)
        fields = {field['name']: field.get('canonical_type') for field in record.get('storage_fields', [])}
        if (not record.get('storage_complete') or record.get('storage_bases') != record['bases']
                or fields != recipe['storage_fields'].get(name, {})):
            raise ValueError('Exception independent/shared value storage changed: '+name)
    return [{'type': name, 'module': by_name[name]['module'], 'storage': 'shared_nonatomic_StringRef',
             'protocol': 'Foundation_recursive_guard_for_actions_conversions_and_native_temporary_destruction',
             'verification': 'source_contract_only'} for name in sorted(names)]


def uses(spellings, names):
    return any(references(spelling, names) for spelling in spellings)


def native_wrappers(names):
    lines = ['#include "BindingExceptionStorage.hxx"'] if names else []
    for name in sorted(names):
        lines += [f'template<> class SwigValueWrapper<::{name}> : public OCCTBinding::LockedExceptionValue<::{name}> {{',
                  f'  using Base = OCCTBinding::LockedExceptionValue<::{name}>;',
                  'public: using Base::operator=;',
                  '  static void reset(SwigValueWrapper& target, '+name+'* value) { Base::reset(target, value); }', '};']
    return lines
