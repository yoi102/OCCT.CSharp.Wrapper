"""Reviewed identity mapping for unsigned abs bodies with retained diagnostics.

The original declaration remains unchanged and its failed body probe stays in
the ledger. This mapping is an explicit equivalent C# operation, not evidence
that the original std::abs(unsigned) body became callable.
"""
from pathlib import Path
import re

from .model import read_json, sha256
from .inline_template_storage import recipes, validate_recipe


def qualify(index: dict, discovery: dict, config: dict) -> list[dict]:
    if not config.get('enable_unsigned_vector_abs'):
        return []
    contracts = read_json(Path(__file__).resolve().parents[1]/'config/unsigned-vector-abs.json').get(config['rid'], [])
    records = {record['qualified_name']: record for record in index['records']}
    storage = {row['type']: row for row in recipes(config)}
    selected = []
    for rule in contracts:
        record = records.get(rule['type'])
        if record is None:
            continue
        shape = storage.get(rule['type'])
        if shape is None:
            raise ValueError('Unsigned abs mapping requires reviewed independent storage')
        validate_recipe(shape)
        proof = record.get('concrete_template', {})
        headers = [header for header in discovery['headers'] if header['include'] == rule['header']]
        methods = [method for method in record['methods'] if method['signature'] == rule['signature']]
        if (len(headers) != 1 or len(methods) != 1 or record['module'] != rule['module']
                or proof.get('instantiation_mode') != 'members' or proof.get('element') != rule['element']
                or rule['element'] not in ('unsigned int', 'unsigned long long', 'unsigned char', 'bool')
                or shape['extent'] != rule['extent']
                or any(shape[key] != rule[key] for key in ('header', 'header_sha256', 'field'))
                or headers[0]['sha256'] != rule['header_sha256']
                or sha256(Path(headers[0]['path'])) != rule['header_sha256']
                or record.get('transient') or not all(record.get(key) is True for key in
                    ('traits_measured', 'copyable', 'public_destructor', 'heap_deletable', 'nothrow_destructible'))):
            raise ValueError('Unsigned abs source/storage/owner requires review: '+rule['type'])
        method = methods[0]
        if (method['name'] != 'cwiseAbs' or method['kind'] != 'CXXMethodDecl' or not method.get('const')
                or method['result'] != rule['type'] or method['parameters'] or method.get('access') != 'public'
                or method.get('static') or method.get('template') or method.get('deleted')
                or method.get('definition_available') or method.get('linkage') != 'missing_native_definition'
                or not method.get('native_symbol')):
            raise ValueError('Unsigned abs original declaration/body identity changed')
        manifest_path = Path(proof['member_body_manifest'])
        if sha256(manifest_path) != proof['member_body_manifest_sha256']:
            raise ValueError('Unsigned abs body manifest changed')
        manifest = read_json(manifest_path)
        failures = [row for row in manifest['members'] if row['signature'] == rule['signature']]
        if len(failures) != 1:
            raise ValueError('Unsigned abs requires one retained original body failure')
        failure = failures[0]
        log = Path(failure['log'])
        if failure['eligible'] or sha256(log) != failure['log_sha256']:
            raise ValueError('Unsigned abs original diagnostic is not proven')
        diagnostic = log.read_text(encoding='utf-8', errors='replace')
        if rule['element'] in ('unsigned int', 'unsigned long long'):
            if (failure['exit_code'] == 0 or failure['warnings']
                    or "error: call to 'abs' is ambiguous" not in diagnostic):
                raise ValueError('Unsigned abs original ambiguity is not proven')
            original_body = 'not_callable_original_instantiation_failed'
        else:
            # bool and byte promote to int. The original body is legal and
            # equivalent to a copy, but Clang warns once per component. Keep
            # that fact distinct from the ill-formed uint/UInt64 overload.
            warnings = re.findall(r'(?m)^(.+):(\d+):(\d+): warning: ([^\r\n]+)', diagnostic)
            expected = ("taking the absolute value of unsigned type 'const " + rule['element']
                        + "' has no effect [-Wabsolute-value]")
            if (failure['exit_code'] != 0 or not failure['warnings']
                    or len(warnings) != rule['extent'] or re.search(r'\berror:', diagnostic)
                    or diagnostic.count('warning:') != len(warnings)
                    or any(Path(path).resolve() != Path(proof['primary_header_path']).resolve()
                           or int(line) != rule['body_line'] or message != expected
                           for path, line, column, message in warnings)):
                raise ValueError('Unsigned abs promoted-body warnings require exact review')
            original_body = 'callable_original_instantiation_warned_not_admitted'
        selected.append({**rule, 'mapping': 'unsigned_component_absolute_value_is_identity',
                         'original_native_body': original_body,
                         'native_symbol': method['native_symbol'], 'failure_log': str(log),
                         'failure_log_sha256': sha256(log)})
    return selected


def forward(record, rule: dict) -> str:
    if (rule['mapping'] != 'unsigned_component_absolute_value_is_identity'
            or rule['type'] != record.qualified_name or record.transient):
        raise ValueError('Unsupported unsigned abs mapping')
    return ('static_assert(std::is_unsigned_v<decltype($self->x())>); '
            'static_assert('+record.qualified_name+'::Length() == '+str(rule['extent'])+'); '
            'return '+record.qualified_name+'(*$self);')
