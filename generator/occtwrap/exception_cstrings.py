"""Original exception C strings copied while the shared message guard is held."""
from pathlib import Path
import subprocess

from .model import REVIEWED_64BIT_RIDS, read_json, write_json, sha256, platform_config


def recipe(rid='win-x64'):
    return read_json(platform_config('exception-cstrings.json', rid))


def family(index):
    records = {row['qualified_name']: row for row in index['records']}
    if 'Standard_Failure' not in records: return {}
    names = {'Standard_Failure'}
    while True:
        extended = names | {name for name, row in records.items() if any(base in names for base in row['bases'])}
        if extended == names: break
        names = extended
    result = {name: records[name] for name in sorted(names)}
    # The generated value constructor/result-copy boundary never publishes an
    # arbitrary native derived exception pointer. Every known inheritance view
    # refers to one of these exact owning values, not an opaque plug-in subclass.
    for name, row in result.items():
        if row.get('transient') or row.get('abstract') or not row.get('copyable') or not row.get('public_destructor'):
            raise ValueError('Exception C strings require owning copyable value provenance: '+name)
    return result


def source_inputs(discovery, rid='win-x64'):
    headers = {row['include']: row for row in discovery['headers']}
    anchor = headers.get('Standard_Failure.hxx')
    if not anchor: raise ValueError('Original exception source owner is absent')
    result = []
    for row in recipe(rid)['sources']:
        path = Path(anchor['path']).with_name(row['file'])
        if sha256(path) != row['sha256']:
            raise ValueError('Original exception string extent/lifetime implementation changed: '+row['file'])
        if row['file'].endswith('.hxx') and headers.get(row['file'], {}).get('sha256') != row['sha256']:
            raise ValueError('Exception string discovered header changed')
        result.append({'path': str(path), 'sha256': row['sha256']})
    return result


def literal_methods(records):
    result = {}
    for name, record in records.items():
        methods = [m for m in record['methods'] if m['name'] == 'ExceptionType' and m['access'] == 'public']
        if len(methods) != 1:
            raise ValueError('Every known exception needs one original type-name implementation: '+name)
        method = methods[0]
        if (method['kind'] != 'CXXMethodDecl' or method['parameters'] or method.get('static') or not method.get('const')
                or not method.get('virtual_method') or not method.get('definition_available') or not method.get('native_symbol')
                or ''.join(method['result'].split()) != 'constchar*' or method.get('deleted') or method.get('template')):
            raise ValueError('Original exception virtual type-name declaration changed: '+name)
        result[method['native_symbol']] = (name, method)
    if len(result) != len(records): raise ValueError('Repeated exception type-name symbol')
    return result


def header_selection(records, config=None, discovery=None):
    names = sorted({row['header'] for row in records.values()})
    if discovery is None: return names
    from .header_context import prerequisites, ordered_headers
    return ordered_headers(names, prerequisites(config or {}, discovery))


def source_text(records, config=None, discovery=None):
    return ''.join('#include <'+header+'>\n' for header in header_selection(records, config, discovery))


def extract(raw, records):
    from .clang_index import AstReader
    from .concrete_templates import roots
    wanted = literal_methods(records)
    nodes = roots(raw)
    reader = AstReader({})
    reader.prepare_locations({'inner': nodes})
    result = {}
    for node in nodes:
        symbol = node.get('mangledName')
        if symbol not in wanted or node.get('kind') != 'CXXMethodDecl': continue
        name, method = wanted[symbol]
        actual = reader.method(node, 'public', name)
        origin = reader.immutable_cstring_origin(node, actual.result, allow_instance=True)
        if (actual.signature != method['signature'] or actual.static != method['static'] or actual.const != method['const']
                or actual.virtual_method != method['virtual_method'] or actual.parameters or not origin
                or origin['literal_ascii'] != name or ''.join(actual.result.split()) != 'constchar*'):
            raise ValueError('Actual virtual exception type-name literal is unproven: '+name)
        row = {'type': name, 'signature': method['signature'], 'native_symbol': symbol, 'origin': origin}
        if symbol in result and result[symbol] != row:
            raise ValueError('Conflicting original exception type-name definitions')
        result[symbol] = row
    if result.keys() != wanted.keys():
        raise ValueError('Filtered AST omitted original exception type-name definitions')
    return [result[key] for key in sorted(result)]


def probe(workspace, config, discovery, index, clang, root, environment=None):
    from .provenance import now
    from .exception_diagnostics import review
    records = family(index)
    if not records: return None
    source_inputs(discovery, config.get('rid', 'win-x64'))
    if config['rid'] not in REVIEWED_64BIT_RIDS or sha256(Path(clang)) != config['production_toolchain']['identity']['tools']['clang']['sha256']:
        raise ValueError('Frozen exception string compiler context is required')
    root.mkdir(exist_ok=False)
    source = root/'exception-type-names.cxx'
    source.write_text(source_text(records, config, discovery), encoding='utf-8')
    flags = index['toolkit_flags']['TKernel']
    command = [str(clang), *flags, '-fsyntax-only', '-fno-color-diagnostics', '-Xclang', '-ast-dump=json',
               '-Xclang', '-ast-dump-filter=ExceptionType', str(source)]
    state = {'command': command, 'working_directory': str(workspace), 'started_at': now()}
    with (root/'ast.json').open('xb') as out, (root/'diagnostics.log').open('xb') as err:
        process = subprocess.run(command, cwd=workspace, env=environment, stdout=out, stderr=err, check=False)
    state.update(exit_code=process.returncode, finished_at=now())
    write_json(root/'command.json', state)
    if process.returncode: raise ValueError('Exception type-name AST failed; preserve '+str(root))
    diagnostics = review((root/'diagnostics.log').read_text(encoding='utf-8', errors='replace'), discovery)
    literals = extract((root/'ast.json').read_text(encoding='utf-8'), records)
    headers = {row['include']: row for row in discovery['headers']}
    def ref(path): return {'path': str(path), 'sha256': sha256(path)}
    bundle = {'kind': 'complete_exception_virtual_type_name_literals', 'literals': literals,
        'toolchain_fingerprint': config['production_toolchain']['fingerprint'],
        'headers': [{'include': header, 'path': headers[header]['path'], 'sha256': headers[header]['sha256']}
                    for header in header_selection(records, config, discovery)],
        'ast': ref(root/'ast.json'), 'source': ref(source), 'command': ref(root/'command.json'),
        'diagnostics': ref(root/'diagnostics.log'), 'reviewed_diagnostics': diagnostics}
    write_json(root/'exception-cstring-literals.json', bundle)
    return bundle


def qualify(index, discovery, config, storage_contracts):
    if not config.get('exception_cstring_returns'): return {}
    if config.get('rid') not in REVIEWED_64BIT_RIDS:
        raise ValueError('Exception string declarations and ABI require a reviewed 64-bit RID')
    records = family(index)
    if not records: return {}
    if {row['type'] for row in storage_contracts} != records.keys():
        raise ValueError('Exception strings require the complete shared-storage guard contract')
    source_inputs(discovery, config.get('rid', 'win-x64'))
    bundle = index.get('exception_cstring_literals')
    if not bundle or bundle.get('kind') != 'complete_exception_virtual_type_name_literals':
        raise ValueError('Actual complete virtual exception type-name AST evidence is required')
    lock = config['production_toolchain']
    if bundle['toolchain_fingerprint'] != lock['fingerprint']:
        raise ValueError('Exception string compiler identity changed')
    for key in ('ast', 'source', 'command', 'diagnostics'):
        row = bundle[key]
        if sha256(Path(row['path'])) != row['sha256']:
            raise ValueError('Original exception string AST/evidence changed: '+key)
    if Path(bundle['source']['path']).read_text(encoding='utf-8') != source_text(records, config, discovery):
        raise ValueError('Exception string source/header selection changed')
    headers = {row['include']: row for row in discovery['headers']}
    if {row['include'] for row in bundle['headers']} != set(header_selection(records, config, discovery)):
        raise ValueError('Original exception string header inventory is incomplete')
    for row in bundle['headers']:
        actual = headers.get(row['include'], {})
        if actual.get('sha256') != row['sha256'] or sha256(Path(row['path'])) != row['sha256'] or sha256(Path(actual['path'])) != row['sha256']:
            raise ValueError('Original exception string class header changed')
    command = read_json(Path(bundle['command']['path']))
    flags = index['toolkit_flags']['TKernel']
    expected_command = [command['command'][0], *flags, '-fsyntax-only', '-fno-color-diagnostics', '-Xclang', '-ast-dump=json',
                        '-Xclang', '-ast-dump-filter=ExceptionType', bundle['source']['path']]
    if command['exit_code'] != 0 or command['command'] != expected_command or sha256(Path(command['command'][0])) != lock['identity']['tools']['clang']['sha256']:
        raise ValueError('Original exception string compiler command changed')
    observed = extract(Path(bundle['ast']['path']).read_text(encoding='utf-8'), records)
    if observed != bundle['literals']:
        raise ValueError('Original exception string literal declaration/proof changed')
    from .exception_diagnostics import review
    if review(Path(bundle['diagnostics']['path']).read_text(encoding='utf-8', errors='replace'), discovery) != bundle['reviewed_diagnostics']:
        raise ValueError('Exception literal diagnostics changed')
    result = {}
    for row in observed:
        result[(row['type'], row['signature'])] = {'native_symbol': row['native_symbol'], 'extent': 'static_ASCII_literal_with_language_terminator',
            'literal': row['origin'], 'dispatch': 'original_virtual_call', 'return_policy': 'independent_UTF8_copy_under_exception_storage_guard'}
    expected_dynamic = {(row['type'], row['method']['signature']): row for row in recipe(config.get('rid', 'win-x64'))['dynamic_methods']}
    for name, record in records.items():
        for method in record['methods']:
            if method['access'] != 'public' or ''.join(method['result'].split()) != 'constchar*' or method['name'] == 'ExceptionType': continue
            expected = expected_dynamic.get((name, method['signature']))
            if (not expected or any(method.get(key) != value for key, value in expected['method'].items())
                    or method.get('template') or method.get('deleted')):
                raise ValueError('Unreviewed dynamic exception string getter: '+method['signature'])
            result[(name, method['signature'])] = {'native_symbol': method['native_symbol'],
                'extent': 'owned_StringRef_or_null_terminated_inline_buffer_from_locked_original_sources',
                'dispatch': 'original_virtual_call' if method['virtual_method'] else 'original_instance_call',
                'return_policy': 'independent_UTF8_copy_under_exception_storage_guard'}
    if not expected_dynamic.keys() <= result.keys():
        raise ValueError('Original dynamic exception string declarations are incomplete')
    return result
