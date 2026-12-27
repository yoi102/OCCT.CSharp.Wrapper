"""A source-bound SWIG parser view of the real owning GeomLProp_SLProps alias."""
from pathlib import Path

from .collection_iterators import declaration
from .model import Method, Parameter, Record, read_json, sha256, platform_config
from .ownership import constructor, destructor, registry_typemaps
from .policy import BindingMethod, bare
from .source import cmake_list

NAME = 'GeomLProp_SLProps'
PRIMARY = 'GeomLProp_SLPropsBase'
SURFACE = 'opencascade::handle<Geom_Surface>'


def snapshot(record):
    return {'bases': record['bases'], 'template': record['template'],
            'methods': [declaration(method) for method in record['methods']],
            'fields': {field['name']: field['type'] for field in record['storage_fields']}}


def qualify(index, discovery, config):
    if not config.get('owning_surface_properties'):
        return None
    records = {record['qualified_name']: record for record in index['records']}
    if PRIMARY not in records:
        return None
    recipe = read_json(platform_config('surface-properties.json', config.get('rid', 'win-x64')))
    aliases = [row for row in index['aliases'] if row['name'] == NAME]
    if len(aliases) != 1 or aliases[0] != recipe['alias'] or snapshot(records[PRIMARY]) != recipe['primary']:
        raise ValueError('Original surface properties alias/primary declaration/storage changed')
    if recipe['primary']['fields'].get('mySurf') != 'SurfaceType':
        raise ValueError('Original surface storage must be a by-value owning Handle specialization')
    headers = {row['include']: row for row in discovery['headers']}
    for source in recipe['sources']:
        header = headers.get(source['header'])
        if not header or Path(source['file']).name != source['file']:
            raise ValueError('Surface property source identity missing')
        path = Path(header['path']).with_name(source['file'])
        if (path.is_symlink() or source['file'] not in cmake_list(path.parent / 'FILES.cmake', 'OCCT_' + header['package'] + '_FILES')
                or sha256(path) != source['sha256']):
            raise ValueError('Original surface property source changed: ' + source['file'])
    methods, pending = [], []
    for original in records[PRIMARY]['methods']:
        if original['access'] != 'public' or original['name'].startswith('operator'):
            continue
        if original['deleted'] or original['template'] or original['variadic']:
            raise ValueError('Unreviewed surface property member category')
        if original['kind'] == 'CXXConstructorDecl' and original['parameters'][0]['type'] != 'const SurfaceType &':
            pending.append({'signature': original['signature'], 'reason': 'surface-unset construction needs a separate deferred-initialization guard contract'})
            continue
        # Substitute only the exact primary AST parameter spelling. Native C++
        # compiles the original alias, including its default DirectAccess policy.
        parameters = [{**parameter, 'type': 'const ' + SURFACE + ' &' if parameter['type'] == 'const SurfaceType &' else parameter['type']}
                      for parameter in original['parameters']]
        if any(parameter['type'] not in ('const ' + SURFACE + ' &', 'const double', 'const int', 'gp_Dir &') for parameter in parameters):
            raise ValueError('Unreviewed parameter in surface property parser view')
        if original['result'] not in ('', 'void', 'bool', 'double', 'const gp_Pnt &', 'const gp_Vec &', 'const gp_Dir &'):
            raise ValueError('Unreviewed result in surface property parser view')
        methods.append({**original, 'parameters': parameters})
    if len(methods) != 23 or len(pending) != 1:
        raise ValueError('Complete reviewed surface property member inventory required')
    return {'managed_type': NAME, 'native_alias': recipe['alias']['type'], 'owner': 'Geometry',
            'source_primary': PRIMARY, 'methods': methods, 'pending': pending, 'sources': recipe['sources'],
            'ownership': 'native_alias_value_owns_its_surface_Handle_field',
            'input_invariant': 'construction_and_SetSurface_require_nonempty_Handle',
            'return_policy': 'original_gp_reference_results_copied_to_independent_values',
            'actions': len(methods), 'original_slot_addition': 0,
            'counting': 'parser_view_actions_separate_until_concrete_template_AST_qualification',
            'traits': 'no_new_trait_measurement_or_synthetic_concrete_AST_record', 'verification': 'source_inputs_only'}


def interface(contract):
    from .emit import _forward, parameter_text

    policy = 'OCCTBinding::DefaultOwnerPolicy'
    lines = [registry_typemaps(NAME, policy, copyable=False), f'class {NAME} {{}};', f'%extend {NAME} {{', destructor(NAME)]
    receiver = Record(NAME, NAME, 'GeomLProp_SLProps.hxx', 'Geometry')
    for data in contract['methods']:
        method = Method(**{**data, 'parameters': [Parameter(**parameter) for parameter in data['parameters']]})
        required = [parameter.name for parameter in method.parameters if parameter.type == 'const ' + SURFACE + ' &']
        before = ' '.join('if (' + name + '.IsNull()) throw OCCTBinding::GuardNullObject("Null surface Handle");' for name in required)
        if method.kind == 'CXXConstructorDecl':
            lines.append(constructor(NAME, policy, NAME, parameter_text(method.parameters),
                                     ', '.join(parameter.name for parameter in method.parameters), before))
        else:
            binding = BindingMethod(method, bare(method.result), method.parameters)
            action = _forward(receiver, binding, method.parameters, method.name)
            if before:
                action = action.replace('{ ', '{ ' + before + ' ', 1)
            lines.append(action)
    lines.append('}')
    return lines
