"""Replace temporary CString inputs only for reviewed retained-pointer APIs.

Utf8Symbol has explicit process duration. It does not infer native-object
reachability from binding proxy counts or silently intern ordinary strings.
"""
from pathlib import Path
from dataclasses import asdict
from .model import read_json, sha256
from .collection_iterators import declaration
from .policy import bare

NATIVE_TYPE = 'OCCTBinding::Utf8Symbol'
UNSIGNED_EXTENT = ('unsigned long long', 'unsigned long')


def symbol_parameter(binding, index):
    """Whether the original parameter at ``index`` is passed as an explicit symbol."""
    return bool(binding.retained_cstring) and index in binding.retained_cstring['parameter_indexes']


def pointer_storage(recipe, root):
    """The reviewed place that keeps the address: a direct field, or storage outside the receiver.

    ``retained_in`` names a process-wide container or an object reached through the receiver; the
    reviewed original sources (pinned by hash) are its evidence, as no receiver field holds it."""
    if recipe.get('field') is None:
        if not isinstance(recipe.get('retained_in'), str) or not recipe['retained_in'].strip():
            raise ValueError('Retained CString storage outside the receiver must be named')
        return
    fields = {field.name: field.canonical_type or field.type for field in root.storage_fields}  # Template instances spell the substituted type.
    field_type = recipe.get('field_type', 'const char *')
    if field_type not in ('const char *', 'char *') or not root.storage_complete or fields.get(recipe['field']) != field_type:
        raise ValueError('Retained CString pointer field identity changed')


def parameter_indexes(recipe, method):
    """Reviewed indexes of the retained parameters; a C++ default stays an omitted trailing argument."""
    if 'parameter_indexes' in recipe and 'parameter_index' in recipe:
        raise ValueError('Retained CString parameter indexes are ambiguous')
    indexes = recipe.get('parameter_indexes', [recipe.get('parameter_index', 0)])
    if (type(indexes) is not list or not indexes or len(set(map(repr, indexes))) != len(indexes)
            or any(type(i) is not int or not 0 <= i < len(method.parameters) for i in indexes)
            or any(method.parameters[i].type != 'const char *' for i in indexes)
            or type(recipe.get('omitted_default', False)) is not bool
            or recipe.get('omitted_default', False) and recipe.get('allow_null', True) is not True  # No argument to check.
            or any(method.parameters[i].default is not None and not recipe.get('omitted_default', False) for i in indexes)):
        raise ValueError('Retained CString original callable declaration changed')
    return indexes


def qualify(policy, discovery, config):
    if not config.get('retained_cstring_inputs'):
        return {}
    recipes = config.get('retained_cstring_contracts')
    if recipes is None:
        recipes = read_json(Path(__file__).resolve().parents[1]/'config/retained-cstrings.json').get(config['rid'], [])
    headers = {row['include']: row for row in discovery['headers']}
    result = {}
    for recipe in recipes:
        root = policy.records.get(recipe['type'])
        if root is None:
            continue
        header = headers.get(recipe['header'])
        if (not header or root.module != recipe['module'] or root.header != recipe['header']
                or header['sha256'] != recipe['header_sha256'] or sha256(Path(header['path'])) != recipe['header_sha256']):
            raise ValueError('Retained CString root owner/header changed')
        pointer_storage(recipe, root)
        retention_path = recipe.get('retention_path')
        if retention_path:
            for step in retention_path:
                record = policy.records.get(step['type'])
                if (record is None or not record.storage_complete
                        or {f.name:f.canonical_type for f in record.storage_fields}.get(step['field']) != step['canonical_type']):
                    raise ValueError('Retained CString indirect storage path changed')
        required_override = recipe.get('source_override_fingerprint')
        if required_override:
            from .source_overrides import identity
            current = identity(Path(__file__).resolve().parents[2], config)
            if not current or current['fingerprint'] != required_override:
                raise ValueError('Retained CString requires its exact OCCT source override identity')
        for source in recipe['sources']:
            from .source import cmake_list
            path = Path(header['path']).with_name(source['file'])
            if (Path(source['file']).name != source['file'] or path.is_symlink()
                    or source['file'] not in cmake_list(path.parent/'FILES.cmake', 'OCCT_'+header['package']+'_FILES')
                    or sha256(path) != source['sha256']):
                raise ValueError('Retained CString original lifetime source changed')
        methods = [method for method in root.methods if method.signature == recipe['declaration']['signature']]
        if len(methods) != 1:
            raise ValueError('Retained CString original callable is absent or ambiguous')
        method = methods[0]
        indexes = parameter_indexes(recipe, method)
        parameter_index = indexes[0]
        static_method = recipe.get('static_method', False)
        constructor = method.kind == 'CXXConstructorDecl'
        if (declaration(asdict(method)) != recipe['declaration']
                or type(recipe.get('allow_null', True)) is not bool
                or method.virtual_method != recipe.get('virtual_method', True) or method.const
                or type(static_method) is not bool or method.static != static_method or static_method and recipe.get('field') is not None
                or constructor and (method.result != '' or static_method)
                or method.kind not in ('CXXMethodDecl', 'CXXConstructorDecl') or method.ref_qualifier
                or method.template or method.deleted or method.variadic or method.access != 'public'):
            raise ValueError('Retained CString original callable declaration changed')
        length_index = recipe.get('length_parameter_index')
        if length_index is not None and (type(length_index) is not int or not 0 <= length_index < len(method.parameters)
                or length_index == parameter_index or bare(method.parameters[length_index].type) != 'int'
                or method.parameters[length_index].default is not None
                or not required_override or not retention_path):
            raise ValueError('Counted retained CString length/storage/override contract changed')
        extent_index = recipe.get('extent_parameter_index')
        if extent_index is not None and (type(extent_index) is not int or not 0 <= extent_index < len(method.parameters)
                or extent_index in indexes or len(indexes) != 1 or length_index is not None
                or bare(method.parameters[extent_index].type) not in UNSIGNED_EXTENT
                or method.parameters[extent_index].default is not None):
            raise ValueError('Retained CString byte extent contract changed')
        for receiver in policy.records.values():
            if constructor and receiver is not root:
                continue  # Excluded receivers stay: a later admission rule may still bring the type back.
            for visible in ([method] if constructor else policy.visible_methods(receiver)):
                if visible.signature == method.signature and visible.access == 'public':
                    if visible.native_symbol != method.native_symbol:
                        raise ValueError('Retained CString inherited native identity changed')
                    key = (receiver.qualified_name, method.signature)
                    if key in result:
                        raise ValueError('Duplicate retained CString callable contract')
                    result[key] = {
                        'root_type': root.qualified_name, 'signature': method.signature, 'native_symbol': method.native_symbol,
                        'parameter_index': parameter_index, 'parameter_indexes': indexes, 'native_type': NATIVE_TYPE, 'mapped_type': 'const '+NATIVE_TYPE+' &',
                        'lifetime': 'explicit_process_lifetime_immutable_symbol',
                        'original_dispatch': ('unchanged_native_constructor' if constructor else
                                              'unchanged_native_static_call' if static_method else
                                              'unchanged_native_virtual_call' if method.virtual_method else 'unchanged_native_member_call'),
                        'allow_null': recipe.get('allow_null', True), 'source_header_sha256': recipe['header_sha256'],
                        'native_pointer_field': recipe.get('field'), 'storage_reclamation': 'process_termination_not_proxy_Dispose'}
                    if length_index is not None:
                        result[key].update(length_parameter_index=length_index,retention_path=retention_path,
                            required_source_override_fingerprint=required_override,
                            input_modes='negative_length_stable_borrow_nonnegative_checked_prefix_copy')
                    if recipe.get('field') is None:
                        result[key]['retained_in'] = recipe['retained_in']
                    if extent_index is not None:
                        result[key].update(extent_parameter_index=extent_index,
                                           input_modes='stable_borrow_of_checked_byte_extent')
    return result


def guards(binding):
    contract = binding.retained_cstring
    if not contract:
        return ''
    parameter = binding.method.parameters[contract['parameter_index']]
    statements = []
    if not contract.get('allow_null', True):
        statements += [f'if ({binding.method.parameters[i].name}.IsNull()) throw OCCTBinding::GuardNullObject("Null retained CString argument");'
                       for i in contract['parameter_indexes']]
    if 'extent_parameter_index' in contract:
        extent = binding.method.parameters[contract['extent_parameter_index']].name
        statements.append(f'if (static_cast<unsigned long long>({extent}) > {parameter.name}.ByteLength()) '
                          'throw OCCTBinding::GuardOutOfRange("Byte extent exceeds symbol bytes");')
    if 'length_parameter_index' in contract:
        length = binding.method.parameters[contract['length_parameter_index']].name
        statements.append(f'if ({length} >= 0 && static_cast<unsigned long long>({length}) > {parameter.name}.ByteLength()) '
                          'throw OCCTBinding::GuardOutOfRange("Counted CString exceeds symbol bytes");')
    return ' '.join(statements)


def constructor_arguments(binding, parameters):
    method = binding.method
    if any(i >= len(parameters) and method.parameters[i].default is None for i in binding.retained_cstring['parameter_indexes']):
        raise ValueError('Required retained CString constructor argument is absent')
    return ', '.join(p.name + ('.CString()' if symbol_parameter(binding, i) else '') for i, p in enumerate(parameters))
