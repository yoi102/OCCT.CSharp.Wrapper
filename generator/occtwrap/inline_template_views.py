"""Retained owner views for explicitly reviewed inline template accessors.

Source hashes fix the accessor semantics (pointer to owned v[], or reference to
one of its scalar elements). A matching scalar shape alone never authorizes an
unreviewed member. The concrete declaration/traits proof is separately reparsed
before this qualifier runs; its observed native symbols are not guessed here.
"""
from pathlib import Path
import re

from .buffer_views import VIEW_TYPES
from .inline_template_storage import recipes as storage_recipes, validate_recipe
from .model import read_json, sha256


def qualify(index: dict, discovery: dict, config: dict) -> list[dict]:
    if not config.get('enable_inline_template_views'):
        return []
    families = config.get('inline_template_view_contracts')
    if families is None:
        families = read_json(Path(__file__).resolve().parents[1]/'config/inline-template-views.json').get(config['rid'], [])
    by_template = {row['template']: row for row in families}
    if len(by_template) != len(families):
        raise ValueError('Repeated inline template view family')
    storage = {row['type']: row for row in storage_recipes(config)}
    selected = []
    for record in index['records']:
        proof = record.get('concrete_template')
        if not proof:
            continue
        family = by_template.get(proof['template'])
        if family is None:
            continue  # Other concrete families retain the ordinary pointer policy.
        native, element = record['qualified_name'], proof['element']
        shape = storage.get(native)
        if shape is None:
            raise ValueError('Inline view lacks reviewed storage: '+native)
        validate_recipe(shape)
        headers = [header for header in discovery['headers'] if header['include'] == family['header']]
        if (element not in VIEW_TYPES or record['module'] != family['module'] or record['header'] != family['header']
                or len(headers) != 1 or headers[0]['sha256'] != family['header_sha256']
                or sha256(Path(headers[0]['path'])) != family['header_sha256']
                or any(shape[key] != family[key] for key in ('header', 'header_sha256', 'field', 'extent'))
                or not record.get('traits_measured') or not record.get('copyable') or not record.get('public_destructor')
                or not record.get('heap_deletable') or not record.get('nothrow_destructible')):
            raise ValueError('Inline template view owner/storage requires review: '+native)
        references = family['mutable_references']
        if any(not re.fullmatch(r'[A-Za-z_]\w*', name) or type(position) is not int or not 0 <= position < shape['extent']
               for name, position in references.items()):
            raise ValueError('Invalid reviewed scalar reference member')
        specs = [('GetData', True, 'CXXMethodDecl', 'const '+element+' *', 'read_only', 'pointer', None),
                 ('ChangeData', False, 'CXXMethodDecl', element+' *', 'mutable', 'pointer', None),
                 ('operator const '+element+' *', True, 'CXXConversionDecl', 'const '+element+' *', 'read_only', 'pointer', 'AsReadOnlyBuffer'),
                 ('operator '+element+' *', False, 'CXXConversionDecl', element+' *', 'mutable', 'pointer', 'AsMutableBuffer')]
        specs += [(name, False, 'CXXMethodDecl', element+' &', 'mutable', 'scalar_reference', name+'Reference') for name in references]
        for name, constant, kind, result, mode, access_shape, managed_name in specs:
            matches = [method for method in record['methods'] if method['name'] == name and method.get('const') == constant
                       and method['kind'] == kind and not method['parameters']]
            if len(matches) != 1:
                raise ValueError('Reviewed inline accessor declaration is absent or ambiguous: '+native+'::'+name)
            method = matches[0]
            signature = native+'::'+name+'()'+(' const' if constant else '')
            if (method['signature'] != signature or method['result'] != result or method.get('access') != 'public' or not method.get('native_symbol')
                    or method.get('static') or method.get('deleted') or method.get('template')
                    or not method.get('definition_available') or method.get('linkage') == 'missing_native_definition'):
                raise ValueError('Reviewed inline accessor native identity changed: '+method['signature'])
            selected.append({'type': native, 'module': record['module'], 'header': family['header'],
                'header_sha256': family['header_sha256'], 'signature': method['signature'], 'native_symbol': method['native_symbol'],
                'method_name': name, 'element': element, 'mode': mode, 'access_shape': access_shape,
                'managed_name': managed_name, 'length': {'fixed': 1 if access_shape == 'scalar_reference' else shape['extent']},
                'length_method': None, 'proxy': VIEW_TYPES[element], 'native_type': 'OCCTBinding::BufferView<'+element+'>',
                'reviewed_storage_field': shape['field'], 'reviewed_element_index': references.get(name) if access_shape == 'scalar_reference' else None})
    return selected
