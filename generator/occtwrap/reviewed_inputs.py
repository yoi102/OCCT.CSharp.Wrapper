"""Source-reviewed native inputs that the general pointer/type policy rejects.

window_handles (W1): an existing Win32 window handle adopted by OCCT as a
foreign window (WNT_Window never destroys it). Managed form: ``nint``. The
native in typemap requires ``IsWindow`` before any OCCT call; no proxy or
native object address is accepted and nothing is dereferenced by the wrapper.

default_opaque_pointers (W2): a trailing defaulted opaque pointer (an OpenGL
rendering context) whose original C++ default is used by omitting it. The
explicit pointer form stays unmapped.

operation_masks (W5): ``ShapeProcess::OperationsFlags`` (``std::bitset<N>``)
passed by const reference. Managed form: ``ulong`` where bit i is
``ShapeProcess::Operation`` value i. Bits at or above N are rejected.

text_suffixes (D183): an end pointer into the text of another parameter. Two
managed strings are two buffers, so the end is given as the rest of the text;
the bridge checks that and passes the address inside the first buffer.
"""
from pathlib import Path
import re

from .model import read_json, sha256, platform_config
from .source import cmake_list

WINDOW_HANDLE_POLICY = 'existing_Win32_window_validated_by_IsWindow_adopted_as_foreign'
OPERATION_MASK_POLICY = 'ulong_bit_i_is_enum_value_i_bits_at_or_above_N_rejected'
OMITTED_POLICY = 'omit_argument_and_use_original_Cpp_default'
TEXT_SUFFIX_POLICY = 'rest_of_the_begin_text_checked_and_passed_as_address_inside_it'


def by_value(spelling):
    """normalize_index_types drops top-level const of a by-value pointer."""
    return re.sub(r'(\*)\s*const\s*$', r'\1', spelling.strip())


def manifest_path(rid='win-x64'):
    return platform_config('reviewed-inputs.json', rid)


def _sources(rows, headers, label):
    for source in rows:
        header = headers.get(source['header'])
        if not header or Path(source['file']).name != source['file']:
            raise ValueError(label + ' source identity missing: ' + source['file'])
        path = Path(header['path']).with_name(source['file'])
        if (path.is_symlink() or source['file'] not in cmake_list(path.parent / 'FILES.cmake', 'OCCT_' + header['package'] + '_FILES')
                or sha256(path) != source['sha256']):
            raise ValueError(label + ' original source changed: ' + source['file'])


def _method(records, row, label):
    record = records.get(row['type'])
    if record is None:
        return None, None
    if record['module'] != row['module'] or record['header'] != row['header']:
        raise ValueError(label + ' receiver identity changed: ' + row['type'])
    methods = [method for method in record['methods'] if method['signature'] == row['signature']]
    if len(methods) != 1:
        raise ValueError(label + ' original declaration missing: ' + row['signature'])
    method = methods[0]
    if (method['access'] != 'public' or method['deleted'] or method['template'] or method['variadic']
            or method['native_symbol'] != row['native_symbol']):
        raise ValueError(label + ' original declaration changed: ' + row['signature'])
    positions = [index for index, parameter in enumerate(method['parameters']) if parameter['name'] == row['parameter']]
    if len(positions) != 1 or by_value(method['parameters'][positions[0]]['type']) != by_value(row['native_type']):
        raise ValueError(label + ' reviewed parameter changed: ' + row['signature'])
    return method, positions[0]


def qualify(index, discovery, config, manifest=None):
    result = {'window_handles': {}, 'default_opaque_pointers': {}, 'operation_masks': {}, 'text_suffixes': {}}
    if not config.get('reviewed_native_inputs'):
        return result
    rid = config.get('rid', 'win-x64')
    manifest = manifest or read_json(manifest_path(rid))
    records = {row['qualified_name']: row for row in index['records']}
    headers = {row['include']: row for row in discovery['headers']}
    for row in manifest['window_handles']:
        if row['rid'] != rid:
            continue
        method, position = _method(records, row, 'Window handle')
        if method is None:
            continue
        if method['kind'] != 'CXXConstructorDecl' or row['ownership'] != 'foreign_window_adopted_not_destroyed':
            raise ValueError('Window handle input requires the reviewed foreign-window constructor')
        _sources(row['sources'], headers, 'Window handle')
        result['window_handles'][(row['signature'], row['parameter'])] = {
            **{key: row[key] for key in ('type', 'module', 'signature', 'parameter', 'native_type', 'ownership')},
            'bound_type': by_value(row['native_type']), 'index': position, 'policy': WINDOW_HANDLE_POLICY, 'managed_type': 'nint', 'sources': row['sources']}
    for row in manifest['default_opaque_pointers']:
        method, position = _method(records, row, 'Default opaque pointer')
        if method is None:
            continue
        if position != len(method['parameters']) - 1 or method['parameters'][position]['default'] != row['default']:
            raise ValueError('Default opaque pointer must be the original trailing defaulted parameter: ' + row['signature'])
        _sources(row['sources'], headers, 'Default opaque pointer')
        result['default_opaque_pointers'][(row['signature'], row['parameter'])] = {
            **{key: row[key] for key in ('type', 'module', 'signature', 'parameter', 'native_type')},
            'bound_type': by_value(row['native_type']), 'index': position, 'native_default_policy': OMITTED_POLICY, 'explicit_pointer_form': 'not_mapped',
            'sources': row['sources']}
    for row in manifest['text_suffixes']:
        method, position = _method(records, row, 'Text suffix')
        if method is None:
            continue
        begin = [index for index, parameter in enumerate(method['parameters']) if parameter['name'] == row['begin_parameter']]
        if (len(begin) != 1 or begin[0] >= position or by_value(row['native_type']) != 'const char *'
                or by_value(method['parameters'][begin[0]]['type']) != 'const char *'
                or any(method['parameters'][i]['default'] is not None for i in (begin[0], position))):
            raise ValueError('Text suffix requires two original text parameters: ' + row['signature'])
        _sources(row['sources'], headers, 'Text suffix')
        result['text_suffixes'][(row['signature'], row['parameter'])] = {
            **{key: row[key] for key in ('type', 'module', 'signature', 'parameter', 'begin_parameter', 'native_type')},
            'index': position, 'policy': TEXT_SUFFIX_POLICY, 'managed_type': 'string', 'sources': row['sources']}
    enums = {row['name']: row for row in index['enums']}
    for row in manifest['operation_masks']:
        owner = records.get(row['owner'])
        if owner is None:
            continue
        if owner['module'] != row['module'] or owner['header'] != row['header']:
            raise ValueError('Operation mask owner identity changed: ' + row['owner'])
        values = enums.get(row['enum'])
        if values is None:
            raise ValueError('Operation mask enum missing: ' + row['enum'])
        members = {member['name']: member['value'] for member in values['members']}
        distinct = sorted(set(members.values()))
        if (members.get('Last') != row['bits'] - 1 or distinct != list(range(row['bits']))
                or not 0 < row['bits'] <= 64):
            raise ValueError('Operation mask width or enum values changed: ' + row['enum'])
        _sources(row['sources'], headers, 'Operation mask')
        contract = {key: row[key] for key in ('owner', 'module', 'type', 'enum', 'bits')}
        # normalize_index_types resolves the alias to its bitset; the original
        # spelling survives only in the declaration signature, which is checked.
        contract.update(policy=OPERATION_MASK_POLICY, managed_type='ulong', canonical='const ' + row['type'] + ' &',
                        normalized='const std::bitset<' + str(row['bits']) + '> &', spellings=row['spellings'],
                        sources=row['sources'])
        for spelling in (*row['spellings'], contract['normalized']):
            result['operation_masks'][spelling] = contract
    return result


def signature_parameters(signature):
    """Top-level parameter spellings of an indexed declaration signature."""
    text = signature[signature.index('(') + 1:signature.rindex(')')]
    parts, depth, current = [], 0, ''
    for char in text:
        depth += (char in '<([') - (char in '>)]')
        if char == ',' and depth == 0:
            parts.append(current.strip())
            current = ''
        else:
            current += char
    return [*parts, current.strip()] if current.strip() else parts


def apply(binding, record, reviewed):
    """Mark reviewed parameters; returns the names exempt from the general type policy."""
    if not reviewed:
        return set()
    from .model import Parameter
    method = binding.method
    exempt, rows = set(), []
    for position, parameter in enumerate(binding.parameters):
        window = reviewed['window_handles'].get((method.signature, parameter.name))
        mask = reviewed['operation_masks'].get(parameter.type)
        suffix = reviewed['text_suffixes'].get((method.signature, parameter.name))
        if suffix:
            native = [item.name for item in method.parameters].index(parameter.name)
            binding.argument_expressions = {**(binding.argument_expressions or {}),
                                            native: f"OCCTBinding::TextSuffix({suffix['begin_parameter']}, {parameter.name})"}
            rows.append({**suffix, 'index': position, 'name': parameter.name, 'category': 'text_suffix'})
            continue
        if mask:
            declared = signature_parameters(method.signature)
            names = [item.name for item in method.parameters]
            native = names.index(parameter.name) if names.count(parameter.name) == 1 else None
            spelled = declared[native] if native is not None and len(declared) == len(names) else None
            if spelled not in mask['spellings']:
                mask = None  # a bitset that is not the reviewed alias keeps its exclusion
            elif spelled != mask['canonical'] and not (record and record.qualified_name == mask['owner']):
                mask = None  # an unqualified alias spelling is only the owner's own scope
        if window and by_value(parameter.type) != window['bound_type']:
            raise ValueError('Reviewed window handle parameter type changed: ' + method.signature)
        if window:
            exempt.add(parameter.name)
            rows.append({'index': position, 'name': parameter.name, 'category': 'window_handle', **window})
        elif mask:
            # Same C++ type; the qualified spelling is what the typemaps bind.
            binding.parameters[position] = Parameter(parameter.name, mask['canonical'], parameter.default)
            exempt.add(parameter.name)
            rows.append({'index': position, 'name': parameter.name, 'category': 'operation_mask', **mask})
    if rows:
        binding.reviewed_inputs = rows
    return exempt
