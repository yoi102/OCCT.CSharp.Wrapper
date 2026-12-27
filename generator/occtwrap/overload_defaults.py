"""Compiler-proven literal defaults for otherwise ambiguous native call arities."""
from pathlib import Path
import re
import subprocess
from .model import read_json, write_json, sha256


def targets(index, discovery, config):
    if not config.get('preserve_native_overloads'): return []
    # Rows are per RID: each binds the platform's own mangled native symbol.
    recipes = read_json(Path(__file__).resolve().parents[1]/'config/overload-defaults.json').get(config['rid'].replace('-', '_'))
    if recipes is None: raise ValueError('Overload default ABI requires its reviewed platform')
    records = {r['qualified_name']: r for r in index['records']}
    headers = {r['include']: r for r in discovery['headers']}
    result = []
    for rule in recipes:
        record = records.get(rule['type'])
        if record is None: continue
        methods = [m for m in record['methods'] if m['signature'] == rule['signature']]
        header = headers[rule['header']]
        if len(methods) != 1 or header['sha256'] != rule['header_sha256'] or sha256(Path(header['path'])) != rule['header_sha256']:
            raise ValueError('Original native overload/default header changed')
        method = methods[0]
        if (method['native_symbol'] != rule['native_symbol'] or method['result'] != rule['result']
                or method['kind'] != 'CXXMethodDecl' or method['static'] or not method['const']
                or method['access'] != 'public' or method.get('deleted') or method.get('template')
                or method.get('linkage') == 'missing_native_definition'
                or method['parameters'][rule['parameter_index']]['type'] != rule['parameter_type']
                or method['parameters'][rule['parameter_index']]['default'] is None):
            raise ValueError('Original native overload/default declaration changed')
        result.append((rule, header, method))
    return result


def extract(raw, rule):
    from .concrete_templates import roots
    from .clang_index import AstReader
    nodes = roots(raw)
    reader = AstReader({})
    reader.prepare_locations({'inner': nodes})
    candidates = [n for n in nodes if n.get('kind') == 'CXXMethodDecl' and n.get('mangledName') == rule['native_symbol']]
    if len(candidates) != 1: raise ValueError('Actual native default declaration is absent/ambiguous')
    node = candidates[0]
    actual = reader.method(node, 'public', rule['type'])
    if actual.signature != rule['signature'] or actual.static or not actual.const:
        raise ValueError('Actual native default declaration identity changed')
    parameters = [n for n in node.get('inner', []) if n.get('kind') == 'ParmVarDecl']
    parameter = parameters[rule['parameter_index']]
    expressions = [n for n in parameter.get('inner', []) if n.get('kind') not in ('AnnotateAttr',)]
    if not parameter.get('init') or len(expressions) != 1:
        raise ValueError('Native default is not a single measured literal')
    value = expressions[0]
    while value.get('kind') in ('ImplicitCastExpr', 'ConstantExpr', 'ParenExpr') and len(value.get('inner', [])) == 1:
        value = value['inner'][0]
    if (value.get('kind') != rule['kind'] or value.get('type', {}).get('qualType') != rule['literal_type']
            or not re.fullmatch(r'\d+', value.get('value', '')) or not 0 <= int(value['value']) <= 2147483647):
        raise ValueError('Native default requires a separate typed expression contract')
    point = reader.spelling_location(value['range']['begin'])
    if not point or Path(point['file']).name != rule['header'] or sha256(Path(point['file'])) != rule['header_sha256']:
        raise ValueError('Native default literal is outside its original header')
    return {'signature': rule['signature'], 'native_symbol': rule['native_symbol'], 'parameter_index': rule['parameter_index'],
            'value': int(value['value']), 'expression': 'static_cast<int>('+value['value']+')', 'origin': point}


def probe(workspace, config, discovery, index, clang, output, environment=None):
    selected = targets(index, discovery, config)
    if not selected: return []
    if sha256(Path(clang)) != config['production_toolchain']['identity']['tools']['clang']['sha256']:
        raise ValueError('Default literal compiler changed')
    from .header_context import prerequisites, ordered_headers
    evidence = []
    output.mkdir(exist_ok=False)
    for position, (rule, header, method) in enumerate(selected):
        root = output/str(position)
        root.mkdir()
        source = root/'default.cxx'
        names = ordered_headers([rule['header']], prerequisites(config, discovery))
        source.write_text(''.join('#include <'+name+'>\n' for name in names), encoding='utf-8')
        flags = index['toolkit_flags'][header['toolkit']]
        command = [str(clang), *flags, '-fsyntax-only', '-fno-color-diagnostics', '-Xclang', '-ast-dump=json',
                   '-Xclang', '-ast-dump-filter='+rule['type']+'::'+method['name'], str(source)]
        with (root/'ast.json').open('xb') as out, (root/'diagnostics.log').open('xb') as err:
            process = subprocess.run(command, cwd=workspace, env=environment, stdout=out, stderr=err, check=False)
        write_json(root/'command.json', {'command': command, 'exit_code': process.returncode})
        if process.returncode or re.search(r'\bwarning:', (root/'diagnostics.log').read_text(encoding='utf-8', errors='replace')):
            raise ValueError('Native default AST failed/emitted an unreviewed diagnostic; retain '+str(root))
        observed = extract((root/'ast.json').read_text(encoding='utf-8'), rule)
        def ref(path): return {'path': str(path), 'sha256': sha256(path)}
        evidence.append({**observed, 'toolchain_fingerprint': config['production_toolchain']['fingerprint'],
            'header': {'include': header['include'], **ref(Path(header['path']))}, 'AST': ref(root/'ast.json'),
            'command': ref(root/'command.json'), 'source': ref(source), 'diagnostics': ref(root/'diagnostics.log')})
    write_json(output/'defaults.json', evidence)
    return evidence


def qualify(index, discovery, config):
    selected = targets(index, discovery, config)
    if not selected: return {}
    evidence = index.get('overload_default_arguments', [])
    if len(evidence) != len(selected): raise ValueError('Measured native overload default arguments are required')
    result = {}
    for (rule, header, method), row in zip(selected, evidence):
        for key in ('AST', 'command', 'source', 'diagnostics', 'header'):
            if sha256(Path(row[key]['path'])) != row[key]['sha256']: raise ValueError('Native default evidence changed')
        command = read_json(Path(row['command']['path']))
        flags = index['toolkit_flags'][header['toolkit']]
        if (row['toolchain_fingerprint'] != config['production_toolchain']['fingerprint'] or command['exit_code'] != 0
                or command['command'][1:1+len(flags)] != flags or command['command'][-1] != row['source']['path']
                or sha256(Path(command['command'][0])) != config['production_toolchain']['identity']['tools']['clang']['sha256']):
            raise ValueError('Native default compiler context changed')
        from .header_context import prerequisites, ordered_headers
        expected_source = ''.join('#include <'+name+'>\n' for name in ordered_headers([rule['header']], prerequisites(config, discovery)))
        if Path(row['source']['path']).read_text(encoding='utf-8') != expected_source or Path(row['diagnostics']['path']).read_text(encoding='utf-8').strip():
            raise ValueError('Native default source/diagnostics changed')
        actual = extract(Path(row['AST']['path']).read_text(encoding='utf-8'), rule)
        if any(row.get(key) != value for key, value in actual.items()): raise ValueError('Measured native default value changed')
        result.setdefault(method['signature'], {})[row['parameter_index']] = row['expression']
    return result
