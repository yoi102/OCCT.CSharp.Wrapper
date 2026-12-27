"""Reparse a method category with the original successful Clang TU contexts.

This produces declarations only (-fsyntax-only), never object files. Original
index membership/mangled symbols constrain the replay; declarations cannot be
created merely from a name filter. Keep stdout AST and stderr diagnostics apart.
"""
from pathlib import Path
import subprocess
from .model import read_json, write_json, sha256
from .clang_index import AstReader
from .concrete_templates import roots
from .provenance import now


def replay(index, bindings, clang, workspace, environment, output, name, predicate, reuse=None):
    wanted, by_header = {}, {}
    for record in index['records']:
        if record.get('template'):
            continue
        for method in record['methods']:
            if not predicate(method) or not method.get('native_symbol'):
                continue
            symbol = method['native_symbol']
            wanted.setdefault(symbol, []).append(method)
            by_header.setdefault(record['header'], set()).add(symbol)
    remaining = set(wanted)
    candidates = []
    for path in sorted((bindings/'translation-units').glob('*/command.json')):
        receipt = read_json(path)
        if receipt.get('exit_code') != 0:
            continue
        symbols = set().union(*(by_header.get(h['include'], set()) for h in receipt['headers']))
        if symbols:
            candidates.append((path, receipt, symbols))
    chosen = []
    while remaining:
        candidate = max(candidates, key=lambda item: len(item[2] & remaining), default=None)
        if candidate is None or not candidate[2] & remaining:
            raise ValueError('Original successful Clang TU coverage is incomplete: ' + name)
        chosen.append(candidate)
        remaining -= candidate[2]
        candidates.remove(candidate)
    state = {'status': 'in_progress', 'filter': name, 'unique_symbols': len(wanted), 'batches_planned': len(chosen),
             'symbols_reparsed': 0, 'commands': [], 'native_compile': 'not_run'}
    output.mkdir(exist_ok=False)
    write_json(output/'replay.json', state)
    seen = set()
    for position, (original_path, old, symbols) in enumerate(chosen):
        if symbols <= seen:
            continue
        command = old['command']
        if (Path(command[0]).resolve(strict=True) != Path(clang).resolve(strict=True)
                or '-fsyntax-only' not in command or '-ast-dump=json' not in command):
            raise ValueError('Method replay needs the original frozen syntax-only Clang driver')
        for header in old['headers']:
            if sha256(Path(header['path'])) != header['sha256']:
                raise ValueError('Original method TU header changed: ' + header['include'])
        command = [*command[:-1], '-Xclang', '-ast-dump-filter='+name, command[-1]]
        prefix = output/str(position).zfill(3)
        ast, diagnostics = prefix.with_suffix('.jsons'), prefix.with_suffix('.log')
        row = {'command': command, 'working_directory': str(workspace), 'started_at': now(),
               'original_command': str(original_path), 'original_command_sha256': sha256(original_path)}
        if reuse is not None:
            reused_path = reuse/prefix.with_suffix('.command.json').name
            reused = read_json(reused_path)
            ast, diagnostics = Path(reused['ast']), Path(reused['diagnostics'])
            if (reused['command'] != command or reused['exit_code'] != 0
                    or reused['original_command_sha256'] != row['original_command_sha256']
                    or sha256(ast) != reused['ast_sha256'] or sha256(diagnostics) != reused['diagnostics_sha256']):
                raise ValueError('Filtered method AST reuse identity changed: ' + str(reused_path))
            row = {**reused, 'reuse_source': str(reused_path), 'reuse_source_sha256': sha256(reused_path),
                   'execution': 'not_run_reparsed_exact_prior_AST', 'reparsed_at': now()}
        else:
            write_json(prefix.with_suffix('.command.json'), row)
            with ast.open('xb') as stdout, diagnostics.open('xb') as stderr:
                process = subprocess.run(command, cwd=workspace, env=environment, stdout=stdout, stderr=stderr, check=False)
            row.update(exit_code=process.returncode, finished_at=now(), ast=str(ast), ast_sha256=sha256(ast),
                       diagnostics=str(diagnostics), diagnostics_sha256=sha256(diagnostics))
        write_json(prefix.with_suffix('.command.json'), row)
        state['commands'].append(row)
        if row['exit_code']:
            raise RuntimeError('Filtered method indexing failed: ' + str(diagnostics))
        reader = AstReader({})
        for node in roots(ast.read_text(encoding='utf-8')):
            reader.prepare_locations(node)
            symbol = node.get('mangledName')
            if symbol not in wanted or symbol in seen:
                continue
            for method in wanted[symbol]:
                owner = method['signature'].rsplit('::'+method['name'], 1)[0]
                actual = reader.method(node, method.get('access', 'public'), owner)
                if (actual.signature != method['signature'] or actual.kind != method['kind']
                        or actual.static != method.get('static', False)
                        or ''.join(actual.result.split()) != ''.join(method['result'].split())):
                    raise ValueError('Filtered method differs from canonical declaration: ' + method['signature'])
                method['immutable_cstring_origin'] = actual.immutable_cstring_origin
            seen.add(symbol)
        state.update(symbols_reparsed=len(seen), last_batch=position, last_original_command=str(original_path))
        write_json(output/'replay.json', state)
        print(f'{name}-batches={position+1}/{len(chosen)} symbols={len(seen)}/{len(wanted)}', flush=True)
    if set(wanted)-seen:
        raise ValueError('Filtered AST did not reproduce all requested native symbols')
    state['status'] = 'passed_declaration_replay_only'
    write_json(output/'replay.json', state)
    return state
