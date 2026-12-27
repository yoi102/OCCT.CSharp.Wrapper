"""Exact C++ dynamic type predicates for every already approved owning Handle."""
from pathlib import Path

from .model import sha256
from .transient_bridges import HEADER, SOURCE


def qualify(policy, discovery, config, accepted):
    if not config.get('exact_native_type_queries'):
        return None
    root = policy.records.get('Standard_Transient')
    headers = [row for row in discovery['headers'] if row['include'] == 'Standard_Transient.hxx']
    if not root or root.qualified_name not in accepted:
        raise ValueError('Exact native type predicates require the owning root Handle')
    if (len(headers) != 1 or headers[0]['sha256'] != HEADER
            or sha256(Path(headers[0]['path'])) != HEADER
            or sha256(Path(headers[0]['path']).with_suffix('.cxx')) != SOURCE):
        raise ValueError('Original polymorphic root type declaration/implementation changed')
    types = []
    for native in sorted(accepted):
        record = policy.records[native]
        if not record.transient:
            continue
        if any(binding.name == 'IsExactNativeType' for binding in accepted[native]):
            raise ValueError('Exact native type helper collides with original member: ' + native)
        types.append({'native_type': native, 'owner': record.module})
    return {'method': 'IsExactNativeType', 'parameter_type': 'Handle_Standard_Transient',
            'types': types, 'actions': len(types), 'original_slot_addition': 0,
            'native_operation': 'typeid(*local_source_Handle.get()) == typeid(declared_native_type)',
            'source_pin': 'independent_local_root_Handle', 'empty_Handle': 'GuardNullObject',
            'source_header_sha256': HEADER, 'source_implementation_sha256': SOURCE,
            'verification': 'source_inputs_only'}


def method(native):
    root = 'opencascade::handle<Standard_Transient>'
    return (f'  static bool IsExactNativeType(const {root}& value) {{ '
            f'const {root} OCCT_exactTypeSource(value); '
            'if (OCCT_exactTypeSource.IsNull()) throw OCCTBinding::GuardNullObject("Null exact-type source Handle"); '
            f'return typeid(*OCCT_exactTypeSource.get()) == typeid({native}); }}')
