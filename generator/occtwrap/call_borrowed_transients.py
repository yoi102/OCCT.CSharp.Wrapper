"""Source-reviewed synchronous transient references passed through owning Handles."""
from pathlib import Path

from .collection_iterators import declaration
from .model import read_json, sha256, platform_config
from .source import cmake_list


def method_identity(method):
    return {**declaration(method), **{key: method.get(key) for key in
        ('abstract', 'deleted', 'variadic', 'template', 'friend_owner', 'virtual_method',
         'ref_qualifier', 'linkage', 'linkage_symbol', 'native_toolkits')}}


def qualify(index, discovery, config):
    if not config.get('call_borrowed_transient_parameters'):
        return {}
    manifest = read_json(platform_config('call-borrowed-transients.json', config.get('rid', 'win-x64')))
    records = {row['qualified_name']: row for row in index['records']}
    headers = {row['include']: row for row in discovery['headers']}
    result = {}
    for recipe in manifest['recipes']:
        if recipe.get('implicit_copy_constructor'):
            continue  # qualified by qualify_implicit_copies; not a declared member slot
        record = records.get(recipe['type'])
        if record is None:
            continue
        methods = {method['signature']: method for method in record['methods']}
        rules = [rule for rule in recipe['methods'] if rule['signature'] in methods]
        if not rules and not config.get('production_toolchain'):
            continue
        if len(rules) != len(recipe['methods']):
            raise ValueError('Complete original call-borrowed declarations required: ' + recipe['type'])
        if (record['module'] != recipe['module'] or record['header'] != recipe['header']
                or recipe['lifetime'] not in ('synchronous_scalar_return_no_reference_escape',
                                              'synchronous_state_call_no_reference_escape',
                                              'copy_constructor_owned_result_no_source_reference_escape')):
            raise ValueError('Call-borrowed receiver or lifetime contract changed')
        for name, bases in recipe['inheritance'].items():
            if name not in records or records[name]['bases'] != bases:
                raise ValueError('Call-borrowed transient inheritance changed: ' + name)
        if recipe.get('storage_fields') is not None:
            fields = {row['name']: row['type'] for row in record['storage_fields']}
            if fields != recipe['storage_fields']:
                raise ValueError('Call-borrowed result state storage changed')
        for source in recipe['sources']:
            header = headers.get(source['header'])
            if not header or Path(source['file']).name != source['file']:
                raise ValueError('Call-borrowed source identity missing')
            path = Path(header['path']).with_name(source['file'])
            if (path.is_symlink() or source['file'] not in cmake_list(path.parent / 'FILES.cmake', 'OCCT_' + header['package'] + '_FILES')
                    or sha256(path) != source['sha256']):
                raise ValueError('Call-borrowed original source changed: ' + source['file'])
            if source['file'] == source['header'] and header['sha256'] != source['sha256']:
                raise ValueError('Call-borrowed discovery header identity changed')
        for rule in rules:
            method = methods[rule['signature']]
            if method_identity(method) != rule:
                raise ValueError('Call-borrowed original declaration changed: ' + rule['signature'])
            if (method['access'] != 'public' or method['deleted'] or method['template'] or method['variadic']
                    or method['virtual_method'] or method['friend_owner']):
                raise ValueError('Call-borrowed callable category changed')
            if recipe['lifetime'] == 'synchronous_scalar_return_no_reference_escape':
                if not method['static'] or method['result'] != 'double' or method['kind'] != 'CXXMethodDecl':
                    raise ValueError('Call-borrowed recipe requires a synchronous static scalar call')
            elif recipe['lifetime'] == 'copy_constructor_owned_result_no_source_reference_escape':
                if (method['static'] or method['result'] or method['kind'] != 'CXXConstructorDecl'
                        or method['name'] != record['name'] or len(method['parameters']) != 1
                        or method['parameters'][0]['type'] != 'const ' + record['qualified_name'] + ' &'
                        or recipe['parameter_types'] != {'const ' + record['qualified_name'] + ' &': record['qualified_name']}
                        or record['abstract'] or not all(record.get(key) is True for key in
                            ('traits_measured', 'copyable', 'public_destructor', 'heap_deletable', 'nothrow_destructible'))):
                    raise ValueError('Owning copy factory requires the original public native copy constructor')
            elif (method['static'] or method['const'] or method['kind'] not in ('CXXConstructorDecl', 'CXXMethodDecl')
                    or method['kind'] == 'CXXConstructorDecl' and (method['result'] or method['name'] != record['name'])
                    or method['kind'] == 'CXXMethodDecl' and (method['result'] != 'void' or method['name'] != 'Initialize')):
                raise ValueError('Call-borrowed state recipe requires its original constructor or Initialize')
            parameters = []
            for position, parameter in enumerate(method['parameters']):
                target = recipe['parameter_types'].get(parameter['type'])
                if target:
                    local = 'OCCT_callBorrowed_' + str(position)
                    if parameter['default'] is not None or any(p['name'] == local for p in method['parameters']):
                        raise ValueError('Call-borrowed default or local name requires a separate contract')
                    parameters.append({'index': position, 'name': parameter['name'],
                        'native_type': parameter['type'], 'target': target,
                        'mapped_type': 'const opencascade::handle<' + target + '> &', 'local': local})
                else:
                    state_call = recipe['lifetime'] == 'synchronous_state_call_no_reference_escape'
                    allowed_types = ('const double', 'const int') if state_call else ('const double',)
                    if parameter['type'] not in allowed_types or (parameter['default'] is not None and not (
                            state_call and position == len(method['parameters']) - 1
                            and parameter['type'] == 'const double' and parameter['default'] == '<native-default>')):
                        raise ValueError('Unreviewed parameter in call-borrowed recipe')
            if len(parameters) != 1:
                raise ValueError('Call-borrowed recipe requires one reviewed adaptor reference')
            result[(record['qualified_name'], method['signature'])] = {
                'type': record['qualified_name'], 'module': record['module'], 'signature': method['signature'],
                'native_symbol': method['native_symbol'], 'parameters': parameters,
                'lifetime': recipe['lifetime'], 'pin': 'independent_local_Handle_copy',
                'dispatch': 'original_const_reference_to_same_dynamic_object', 'sources': recipe['sources']}
    return result


COPY_TRAITS = ('traits_measured', 'copyable', 'public_destructor', 'heap_deletable', 'nothrow_destructible')


def _declares_copy(record):
    qualified = record['qualified_name']
    return any(method['kind'] == 'CXXConstructorDecl' and len(method['parameters']) == 1
               and method['parameters'][0]['type'].replace('const ', '').rstrip(' &') in (record['name'], qualified)
               or method['name'] == 'operator=' for method in record['methods'])


def qualify_implicit_copies(index, discovery, config):
    """Reviewed transients copied through their implicit copy constructor (W4).

    Clang lists no declaration, so there is no member slot: like the implicit
    value copy category, the owning Handle factory is outside the denominator.
    """
    if not config.get('call_borrowed_transient_parameters'):
        return {}
    manifest = read_json(platform_config('call-borrowed-transients.json', config.get('rid', 'win-x64')))
    records = {row['qualified_name']: row for row in index['records']}
    headers = {row['include']: row for row in discovery['headers']}
    result = {}
    for recipe in manifest['recipes']:
        if not recipe.get('implicit_copy_constructor'):
            continue
        record = records.get(recipe['type'])
        if record is None:
            continue
        name = record['qualified_name']
        if (record['module'] != recipe['module'] or record['header'] != recipe['header'] or recipe['methods']
                or recipe['lifetime'] != 'copy_constructor_owned_result_no_source_reference_escape'
                or recipe['parameter_types'] != {'const ' + name + ' &': name}):
            raise ValueError('Implicit copy recipe identity changed: ' + name)
        if record['abstract'] or record['template'] or not all(record.get(key) is True for key in COPY_TRAITS):
            raise ValueError('Implicit copy requires measured public copy construction and deletion: ' + name)
        chain = list(recipe['inheritance'])
        for item, bases in recipe['inheritance'].items():
            if item not in records or records[item]['bases'] != bases:
                raise ValueError('Implicit copy inheritance changed: ' + item)
        if chain[-1] != 'Standard_Transient' or chain[0] != name:
            raise ValueError('Implicit copy chain must run from the type to Standard_Transient: ' + name)
        for item in chain[:-1]:
            if _declares_copy(records[item]):
                raise ValueError('Implicit copy type declares its own copy operation: ' + item)
        root = {method['signature']: method for method in records['Standard_Transient']['methods']}
        copy = root.get('Standard_Transient::Standard_Transient(const Standard_Transient &)')
        if not copy or copy['access'] != 'public' or copy['deleted']:
            raise ValueError('Standard_Transient copy constructor must stay public and reviewed')
        storage = {item: {row['name']: row['type'] for row in records[item]['storage_fields']} for item in recipe['base_storage_fields']}
        own = {row['name']: row['type'] for row in record['storage_fields']}
        if storage != recipe['base_storage_fields'] or own != recipe['storage_fields']:
            raise ValueError('Implicit copy member storage changed: ' + name)
        if any('*' in kind or '&' in kind for fields in [own, *storage.values()] for kind in fields.values()):
            raise ValueError('Implicit copy of raw pointer or reference members requires a separate contract: ' + name)
        for source in recipe['sources']:
            header = headers.get(source['header'])
            if not header or Path(source['file']).name != source['file']:
                raise ValueError('Implicit copy source identity missing')
            path = Path(header['path']).with_name(source['file'])
            if (path.is_symlink() or source['file'] not in cmake_list(path.parent / 'FILES.cmake', 'OCCT_' + header['package'] + '_FILES')
                    or sha256(path) != source['sha256']):
                raise ValueError('Implicit copy original source changed: ' + source['file'])
        result[name] = {'type': name, 'module': record['module'],
                        'signature': name + '::' + record['name'] + '(const ' + name + ' &)',
                        'lifetime': recipe['lifetime'], 'pin': 'independent_local_Handle_copy',
                        'native_result_policy': 'independent_Handle_of_original_implicit_native_copy_constructor',
                        'denominator': 'implicit_copy_construction_excluded', 'sources': recipe['sources'],
                        'reason': recipe['reason']}
    return result


def implicit_copy_factory(contract, handle):
    native = contract['type']
    pin = 'OCCT_callBorrowed_0'
    return (f'  static {handle} Create(const {handle}& theOther) {{ const {handle} {pin}(theOther); '
            f'if ({pin}.IsNull()) throw OCCTBinding::GuardNullObject("Null OCCT Handle parameter theOther"); '
            f'return {handle}(new {native}(static_cast<const {native}&>(*{pin}))); }}')


def pin_statements(contract):
    statements = []
    for parameter in contract['parameters']:
        name, local, target = parameter['name'], parameter['local'], parameter['target']
        statements.append(f'const opencascade::handle<{target}> {local}({name});')
        if parameter.get('pointer'):
            continue  # D179: a null Handle is the original null pointer.
        statements.append(f'if ({local}.IsNull()) throw OCCTBinding::GuardNullObject("Null OCCT Handle parameter {name}");')
    return statements


def native_argument(parameter):
    # Reviewed recipes are all const references; automatic ones (D179) keep the original constness.
    constant = 'const ' if parameter.get('const', True) else ''
    if parameter.get('pointer'):
        return 'static_cast<' + constant + parameter['target'] + '*>(' + parameter['local'] + '.get())'
    return 'static_cast<' + constant + parameter['target'] + '&>(*' + parameter['local'] + ')'


def constructor_arguments(binding, parameters):
    borrowed = {row['index']: row for row in binding.call_borrowed_transients['parameters']}
    from .raw_pointers import argument
    raw = binding.raw_pointers or {}
    return ', '.join(native_argument(borrowed[index]) if index in borrowed else
                     argument(raw[index], parameter.name) if index in raw else parameter.name
                     for index, parameter in enumerate(parameters))
