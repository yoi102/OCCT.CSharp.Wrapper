"""Exact source/AST contract for OCCT's inline-buffered numeric vector family.

This proves class identity/storage only. Body instantiation, unsafe constructor
inputs, raw borrowed buffers and mutable references retain their own policies.
"""
from pathlib import Path
import json
from .model import read_json, sha256

SEMANTICS = 'owned_numeric_array_with_inline_buffer'


def recipes(config):
    rows = config.get('dynamic_numeric_contracts')
    return rows if rows is not None else read_json(
        Path(__file__).resolve().parents[1]/'config/dynamic-numeric-storage.json').get(config['rid'], [])


def constructor_body(record, method, parameters, declaration_name):
    """Call the original ctor, then define previously uninitialized bytes."""
    source = ', '.join(p.name for p in parameters)
    body = []
    scalar = record.concrete_template['element']
    if len(parameters) in (2, 3) and [p.type.replace('const ', '').strip() for p in parameters[:2]] == ['int', 'int']:
        lower, upper = parameters[0].name, parameters[1].name
        body += [f'const long long length = static_cast<long long>({upper}) - {lower} + 1;',
                 f'if (length <= 0 || length > 2147483647LL || {upper} == 2147483647) '
                 'throw OCCTBinding::GuardOutOfRange("Numeric vector bounds overflow or invalid range");']
    if len(parameters) == 1 and parameters[0].type.replace('const ', '').replace(' ', '') in ('gp_XY&', 'gp_XYZ&'):
        for axis in ('X', 'Y', 'Z') if 'XYZ' in parameters[0].type else ('X', 'Y'):
            body.append(f'OCCTBinding::RequireDefinedScalarConversion<{scalar}>({parameters[0].name}.{axis}());')
    body += [f'std::unique_ptr<{record.qualified_name}> value(new {record.qualified_name}({source}));']
    if len(parameters) == 2:
        body += [f'value->Init({scalar}{{}});']
    body += ['return value.release();']
    return '  '+declaration_name+'('+', '.join(p.type+' '+p.name for p in parameters)+') { '+' '.join(body)+' }'


def resize_body(record, parameters, name):
    size = parameters[0].name
    scalar = record.concrete_template['element']
    return (f'  void {name}({parameters[0].type} {size}) {{ '
            f'const long long upper = static_cast<long long>($self->Lower()) + {size} - 1; '
            f'if ({size} <= 0 || upper >= 2147483647LL) throw OCCTBinding::GuardOutOfRange("Numeric vector resize bounds"); '
            f'const int oldLength = $self->Length(); $self->Resize({size}); '
            f'for (int offset=oldLength; offset<{size}; ++offset) $self->Value($self->Lower()+offset) = {scalar}{{}}; }}')


def set_lower_body(parameters, name):
    lower = parameters[0].name
    return (f'  void {name}({parameters[0].type} {lower}) {{ '
            f'const long long upper = static_cast<long long>({lower}) + $self->Length() - 1; '
            f'if (upper >= 2147483647LL) throw OCCTBinding::GuardOutOfRange("Numeric vector lower bound overflow"); '
            f'$self->SetLower({lower}); }}')


def validate_recipe(row):
    if (row.get('semantics') != SEMANTICS or row.get('template') != 'math_VectorBase'
            or row.get('element') not in ('int', 'double') or row.get('capacity') != 32
            or row.get('header') != 'math_VectorBase.hxx' or row.get('implementation') != 'math_VectorBase.lxx'
            or row.get('type') != row['template']+'<'+row['element']+'>'):
        raise ValueError('Dynamic numeric storage requires the exact reviewed vector family')


def inspect_ast(raw, row):
    validate_recipe(row)
    decoder, roots = json.JSONDecoder(), []
    while raw.strip():
        raw = raw.lstrip()
        value, end = decoder.raw_decode(raw)
        roots.append(value); raw = raw[end:]
    def walk(node):
        if isinstance(node, dict):
            yield node
            for child in node.get('inner', []): yield from walk(child)
    found = []
    for root in roots:
        for node in walk(root):
            if (node.get('kind') != 'ClassTemplateSpecializationDecl' or node.get('name') != row['template']
                    or not node.get('completeDefinition') or [x.get('type', {}).get('qualType')
                    for x in node.get('inner', []) if x.get('kind') == 'TemplateArgument'] != [row['element']]):
                continue
            fields = [{'name': item.get('name'), 'type': ''.join(item.get('type', {}).get('desugaredQualType',
                       item.get('type', {}).get('qualType', '')).split())}
                      for item in node.get('inner', []) if item.get('kind') == 'FieldDecl']
            expected = [{'name': 'myBuffer', 'type': 'std::array<'+row['element']+',32>'},
                        {'name': 'Array', 'type': 'NCollection_Array1<'+row['element']+'>'}]
            if fields != expected or node.get('bases'):
                raise ValueError('Actual dynamic numeric storage fields/bases changed')
            found.append({'type': row['type'], 'fields': fields, 'bases': [], 'semantics': SEMANTICS})
    if not found or any(value != found[0] for value in found):
        raise ValueError('Explicit dynamic numeric specialization storage is absent/ambiguous')
    return found[0]


def verify_source(row, header_path):
    validate_recipe(row)
    header = Path(header_path)
    implementation = header.parent/row['implementation']
    if (sha256(header) != row['header_sha256'] or sha256(implementation) != row['implementation_sha256']):
        raise ValueError('Dynamic numeric original header/implementation changed')
    return {'header': str(header), 'header_sha256': row['header_sha256'],
            'implementation': str(implementation), 'implementation_sha256': row['implementation_sha256']}
