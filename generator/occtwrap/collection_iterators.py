"""Source-qualified iterators whose cursor storage owns values and Handles.

Complete callable inventories and source hashes bind each reviewed operation.
An owning container never licenses a borrowed iterator into another container.
"""
from pathlib import Path
import re

from .model import read_json, sha256
from .policy import bare, handle_target
from .source import cmake_list
from .containers import template_parts


DECLARATION_KEYS = ('signature', 'native_symbol', 'kind', 'result', 'parameters',
                    'static', 'const', 'access', 'deleted', 'template', 'variadic',
                    'ref_qualifier', 'linkage', 'definition_available')


def declaration(method):
    return {key: method.get(key) for key in DECLARATION_KEYS}


def qualify(index, discovery, config):
    recipes = config.get('collection_iterator_contracts')
    if recipes is None:
        recipes = read_json(Path(__file__).resolve().parents[1] / 'config/collection-iterators.json').get(config['rid'], [])
    records = {row['qualified_name']: row for row in index['records']}
    headers = {row['include']: row for row in discovery['headers']}
    owned = None
    result, seen = [], set()

    def transient(name, active=()):
        row = records.get(name)
        return bool(row and name not in active and not row.get('template') and (
            name == 'Standard_Transient' or row.get('transient') or any(
                transient(base, (*active, name)) for base in row.get('bases', []))))

    for recipe in recipes:
        native = recipe['type']
        record = records.get(native)
        if record is None:
            continue
        header = headers.get(recipe['header'])
        if (native in seen or not re.fullmatch(r'[A-Za-z_]\w*', native)
                or not header or record['module'] != recipe['module'] or record['header'] != recipe['header']
                or header['sha256'] != recipe['header_sha256']
                or sha256(Path(header['path'])) != recipe['header_sha256']):
            raise ValueError('Collection iterator owner/header changed: ' + native)
        for source in recipe['sources']:
            path = Path(header['path']).with_name(source['file'])
            if (Path(source['file']).name != source['file'] or path.is_symlink()
                    or source['file'] not in cmake_list(path.parent / 'FILES.cmake', 'OCCT_' + header['package'] + '_FILES')
                    or sha256(path) != source['sha256']):
                raise ValueError('Collection iterator reviewed source changed: ' + source['file'])
        if recipe['header'] not in {row['file'] for row in recipe['sources']}:
            raise ValueError('Collection iterator declaration source is not bound')
        fields = record.get('storage_fields', [])
        actual = {field['name']: field.get('canonical_type') for field in fields}
        if (not record.get('storage_complete') or record.get('storage_bases') or record.get('bases')
                or record.get('transient') or record.get('template') or record.get('nested') or record.get('abstract')
                or not all(record.get(key) is True for key in ('traits_measured', 'copyable', 'copy_assignable',
                    'public_destructor', 'heap_deletable', 'nothrow_destructible'))
                or len(fields) != len(recipe['fields']) or actual != recipe['fields']
                or any(field.get('static') or field.get('bitfield') for field in fields)
                or any(not re.fullmatch(r'[A-Za-z_]\w*', name) for name in actual)):
            raise ValueError('Collection iterator complete storage/traits changed: ' + native)
        observed = sorted((declaration(method) for method in record['methods']), key=lambda row: row['signature'])
        if observed != recipe['declarations']:
            raise ValueError('Collection iterator complete callable inventory changed: ' + native)
        owner_fields = []
        for name, value in actual.items():
            if not value or '*' in value or '&' in value:
                raise ValueError('Collection iterator storage borrows an external pointer/reference')
            if value == 'int':
                continue
            target = handle_target(value)
            parts = template_parts(value)
            if target:
                if not transient(target) and not (parts := template_parts(target)):
                    raise ValueError('Collection iterator Handle target is not measured transient storage')
                # HSequence is an actual intrusive Handle owner, already handled
                # by the existing collection owner policy. No arbitrary template.
                if not transient(target):
                    if parts[0] != 'NCollection_HSequence' or len(parts[1]) != 1:
                        raise ValueError('Unreviewed collection iterator Handle template')
                    element = parts[1][0]
                    if element != 'int' and not (handle_target(element) and transient(handle_target(element))):
                        raise ValueError('Unreviewed collection iterator Handle element')
                owner_fields.append(name)
            elif parts and parts[0] in ('NCollection_Array1', 'NCollection_IndexedMap') and len(parts[1]) == 1:
                element = handle_target(parts[1][0])
                if not element or not transient(element):
                    raise ValueError('Collection iterator requires owned Handle elements')
                owner_fields.append(name)
            else:
                if owned is None:
                    from .owned_storage import qualify as qualify_owned
                    owned = {row['type'] for row in qualify_owned(index, discovery, config)}
                if value not in owned:
                    raise ValueError('Collection iterator field is not an independently owned value: ' + value)
        methods = {method['signature']: method for method in record['methods']}
        guarded = set()
        for guard in recipe['guards']:
            method = methods.get(guard['signature'])
            if (not method or method.get('native_symbol') != guard['native_symbol']
                    or method.get('access') != 'public' or method.get('static') or method.get('deleted')
                    or method.get('template') or guard['role'] != 'owned_collection_checks'
                    or guard['signature'] in guarded or not guard['checks']):
                raise ValueError('Collection iterator guarded callable changed')
            for check in guard['checks']:
                validate_check(check, method, actual, native)
            guarded.add(guard['signature'])
        seen.add(native)
        result.append({**recipe, 'owner_fields': owner_fields,
                       'verification': 'complete_source_storage_and_callables_qualified_not_compiled_or_runtime_tested'})
    return result


def validate_check(check, method, fields, native):
    role, field = check['role'], check.get('field')
    value = fields.get(field)
    if 'parameter' in check and role not in ('nonnull_parameter', 'distinct_lists'):
        position = check['parameter']
        if (type(position) is not int or not 0 <= position < len(method['parameters'])
                or bare(method['parameters'][position]['type']) != native):
            raise ValueError('Iterator peer-state guard requires a same-type iterator')
    if role == 'nonnull_parameter':
        position = check.get('parameter')
        if (type(position) is not int or not 0 <= position < len(method['parameters'])
                or not handle_target(method['parameters'][position]['type'])):
            raise ValueError('Iterator nonnull parameter is not an actual Handle')
    elif role == 'nonnull_field':
        if not value or not handle_target(value):
            raise ValueError('Iterator null guard requires actual Handle storage')
    elif role == 'int_max':
        if value != 'int':
            raise ValueError('Iterator overflow guard requires int storage')
    elif role == 'handle_cursor_max':
        if value != 'opencascade::handle<Interface_IntVal>':
            raise ValueError('Iterator shared cursor requires exact Interface_IntVal storage')
    elif role == 'nonnull_items':
        target = handle_target(value or '')
        parts = template_parts(target or '')
        if not parts or parts[0] != 'NCollection_HSequence' or len(parts[1]) != 1 or not handle_target(parts[1][0]):
            raise ValueError('Iterator item guard requires a Handle sequence of Handles')
    elif role == 'distinct_lists':
        position = check.get('parameter')
        if (not handle_target(value or '') or type(position) is not int
                or not 0 <= position < len(method['parameters'])
                or bare(method['parameters'][position]['type']) != native):
            raise ValueError('Iterator alias guard requires same-type iterator and Handle storage')
    elif role == 'range_extent':
        if fields.get(check.get('lower')) != 'int' or fields.get(check.get('upper')) != 'int':
            raise ValueError('Iterator extent requires two actual int bounds')
    else:
        raise ValueError('Unreviewed collection iterator check')


def guards(binding, record, parameters, receiver='$self'):
    from .owned_iterators import accessor
    native = record.qualified_name
    result = []
    for position, check in enumerate(binding.iterator_guard['checks']):
        role = check['role']
        subject = (parameters[check['parameter']].name if 'parameter' in check
                   and role not in ('nonnull_parameter', 'distinct_lists') else '*' + receiver)
        field = lambda name: accessor(native, name, subject)
        value = field(check['field']) if 'field' in check else None
        if role == 'nonnull_parameter':
            result.append(f'if ({parameters[check["parameter"]].name}.IsNull()) throw OCCTBinding::GuardNullObject("Null iterator input Handle");')
        elif role == 'nonnull_field':
            result.append(f'if ({value}.IsNull()) throw OCCTBinding::GuardNoSuchObject("Released iterator cursor");')
        elif role == 'int_max':
            result.append(f'if ({value} == (std::numeric_limits<int>::max)()) throw OCCTBinding::GuardOutOfRange("Iterator cursor overflow");')
        elif role == 'handle_cursor_max':
            result.append(f'if ({value}.IsNull()) throw OCCTBinding::GuardNoSuchObject("Released iterator cursor"); '
                          f'if ({value}->Value() == (std::numeric_limits<int>::max)()) throw OCCTBinding::GuardOutOfRange("Iterator cursor overflow");')
        elif role == 'nonnull_items':
            result.append(f'if (!{value}.IsNull()) {{ const auto bindingLength{position} = {value}->Length(); '
                          f'if (bindingLength{position} == (std::numeric_limits<int>::max)()) throw OCCTBinding::GuardOutOfRange("Iterator length overflow"); '
                          f'for (int bindingIndex{position}=1; bindingIndex{position}<=bindingLength{position}; ++bindingIndex{position}) '
                          f'if ({value}->Value(bindingIndex{position}).IsNull()) throw OCCTBinding::GuardNullObject("Null iterator item"); }}')
        elif role == 'distinct_lists':
            other = accessor(native, check['field'], parameters[check['parameter']].name)
            result.append(f'if ({value}.get() == {other}.get()) throw OCCTBinding::GuardDomainError("Aliased iterator merge");')
        elif role == 'range_extent':
            lower, upper = field(check['lower']), field(check['upper'])
            result.append(f'if ({lower} != 0) {{ const auto bindingDifference = static_cast<long long>({upper}) - static_cast<long long>({lower}); '
                          'if (bindingDifference < (std::numeric_limits<int>::min)() || bindingDifference >= (std::numeric_limits<int>::max)()) '
                          'throw OCCTBinding::GuardOutOfRange("Iterator extent overflow"); }')
    return ' '.join(result)
