"""Observe a whole owning-field C-string category without wrapper compilation."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import gzip
import json
import subprocess

from .model import read_json, write_json, sha256
from .provenance import now
from .clang_index import AstReader
from .concrete_templates import roots
from .owned_cstrings import candidates, declaration, observation


def probe(workspace, config, discovery, index, clang, output, bindings=None, reuse=None,
          *, candidate_factory=None, observer=None, reuse_commands=None, category='owned',pending_observer=None):
    output.mkdir(parents=True, exist_ok=False)
    wanted = (candidate_factory or candidates)(index)
    observe = observer or observation
    headers = {row['include']: row for row in discovery['headers']}
    state = {'status': 'in_progress', 'started_at': now(), 'subjects': len(wanted),
             'candidate_methods': sum(len(row['methods']) for row in wanted.values()),
             'new_compiler_invocations': 0, 'scope': 'Original source semantic indexing only; no wrapper/objects/binaries/runtime',
             'batches': [], 'failures': [], 'category':category}
    write_json(output / 'checks.json', state)
    cxx, remaining = [], set(wanted)
    for name, subject in wanted.items():
        header = headers[subject['record']['header']]
        if sha256(Path(header['path'])) != header['sha256']:
            raise ValueError('Original owning string declaration header changed')
        source = Path(header['path']).with_suffix('.cxx')
        if source.is_file() and any(not method.get('definition_available') for method in subject['methods'].values()):
            cxx.append((name, subject, source, header['toolkit']))
            remaining.remove(name)

    def extract(trees, reader, subjects):
        qualified, rejected, seen, observed,unqualified = [], [], set(), set(),[]
        symbols = {symbol: (subject['record'], method) for subject in subjects
                   for symbol, method in subject['methods'].items()}
        for tree in trees:
            reader.prepare_locations(tree)
            pending = [tree]
            while pending:
                node = pending.pop()
                symbol = node.get('mangledName')
                if symbol in symbols and any(child.get('kind') == 'CompoundStmt' for child in node.get('inner', [])):
                    observed.add(symbol)
                    record, method = symbols[symbol]
                    try:
                        proof = observe(node, reader, record, method, discovery)
                    except ValueError as error:
                        rejected.append({'signature': method['signature'], 'reason': str(error)})
                        if pending_observer:
                            try:unqualified.append(pending_observer(node,reader,record,method,discovery))
                            except ValueError:pass
                    else:
                        if symbol not in seen:
                            qualified.append(proof)
                            seen.add(symbol)
                pending.extend(node.get('inner', []))
        for symbol in symbols.keys()-observed:
            rejected.append({'signature':symbols[symbol][1]['signature'],'reason':'No actual body observed in original source AST'})
        return qualified, rejected,unqualified

    def inspect_source(item):
        name, subject, source, toolkit = item
        directory = output / name
        directory.mkdir()
        command = [clang, *index['toolkit_flags'][toolkit], '-fsyntax-only', '-fno-color-diagnostics',
                   '-Xclang', '-ast-dump=json', '-Xclang', '-ast-dump-filter=' + name, str(source)]
        receipt_path = directory / 'command.json'
        receipt = {'command': command, 'working_directory': str(workspace), 'started_at': now(),
                   'source_sha256': sha256(source), 'execution': 'original_source_semantic_index_only'}
        old_path = Path(reuse_commands[name]) if reuse_commands and name in reuse_commands else reuse / name / 'command.json' if reuse else None
        if old_path and old_path.is_file():
            old = read_json(old_path)
            ast, diagnostics = Path(old['ast']), Path(old['diagnostics'])
            if (old.get('exit_code') != 0 or old['command'] != command or old['source_sha256'] != sha256(source)
                    or sha256(ast) != old['ast_sha256'] or sha256(diagnostics) != old['diagnostics_sha256']):
                raise ValueError('Original successful C-string source observation changed: ' + name)
            receipt.update(old, execution='replayed_identical_source_AST_no_compiler', replay_source=str(old_path))
        else:
            ast, diagnostics = directory / 'ast.jsons', directory / 'diagnostics.log'
            with ast.open('xb') as stdout, diagnostics.open('xb') as stderr:
                process = subprocess.run(command, cwd=workspace, stdout=stdout, stderr=stderr, check=False)
            receipt.update(exit_code=process.returncode, finished_at=now(), ast=str(ast), ast_sha256=sha256(ast),
                           diagnostics=str(diagnostics), diagnostics_sha256=sha256(diagnostics), diagnostic_bytes=diagnostics.stat().st_size)
        write_json(receipt_path, receipt)
        reviewed=[]
        if receipt['exit_code']==0:
            from .semantic_diagnostics import review
            try:reviewed=review(workspace,config,name,command,diagnostics)
            except ValueError:
                return {'subject':name,'error':'Original source AST has unreviewed diagnostics',
                        'command':{'path':str(receipt_path),'sha256':sha256(receipt_path)}}
        if receipt['exit_code'] != 0:
            return {'subject': name, 'error': 'Original source AST failed or emitted unreviewed diagnostics',
                    'command': {'path': str(receipt_path), 'sha256': sha256(receipt_path)}}
        qualified, rejected,unqualified = extract(roots(ast.read_text(encoding='utf-8')), AstReader({}), [subject])
        print('owned-CString-source-' + name + ' qualified=' + str(len(qualified)), flush=True)
        return {'subject': name, 'execution': receipt['execution'],
                'command': {'path': str(receipt_path), 'sha256': sha256(receipt_path)},
                'ast': {'path': str(ast), 'sha256': sha256(ast)},
                'diagnostics': {'path': str(diagnostics), 'sha256': sha256(diagnostics)},
                'observations': qualified, 'pending': rejected,'reviewed_diagnostics':reviewed,
                **({'unqualified':unqualified} if pending_observer else {})}

    # Each original source is necessary for out-of-line bodies. The filtered
    # AST also carries its header definitions; no extra header parse is started.
    with ThreadPoolExecutor(max_workers=2) as executor:
        for batch in executor.map(inspect_source, cxx):
            if 'error' in batch:
                state['failures'].append(batch)
            else:
                state['batches'].append(batch)
                state['new_compiler_invocations'] += batch['execution'] == 'original_source_semantic_index_only'
            write_json(output / 'checks.json', state)

    # Inline-only subjects reuse the successful production header ASTs.
    available = []
    for path in (bindings or output.parent).glob('translation-units/*/command.json'):
        receipt = read_json(path)
        if receipt.get('exit_code') != 0:
            continue
        covered = {name for name in remaining if wanted[name]['record']['header'] in {row['include'] for row in receipt['headers']}}
        if covered:
            available.append((path, receipt, covered))
    while remaining:
        best = max(available, key=lambda item: len(item[2] & remaining), default=None)
        if not best or not best[2] & remaining:
            raise ValueError('Original successful header AST coverage is missing for owning C strings: ' + str(sorted(remaining)))
        path, receipt, covered = best
        covered &= remaining
        available.remove(best)
        ast, diagnostics = path.parent / receipt['ast'], path.parent / 'diagnostics.log'
        if sha256(ast) != receipt['ast_sha256']:
            raise ValueError('Original header AST changed')
        for header in receipt['headers']:
            if sha256(Path(header['path'])) != header['sha256']:
                raise ValueError('Original header AST source changed')
        with gzip.open(ast, 'rt', encoding='utf-8') as stream:
            tree = json.load(stream)
        qualified, rejected,unqualified = extract([tree], AstReader({}), [wanted[name] for name in covered])
        directory = output / ('header-' + str(len(state['batches'])))
        directory.mkdir()
        normalized = {**receipt, 'execution': 'replayed_original_header_AST_no_compiler',
                      'original_command': {'path': str(path), 'sha256': sha256(path)}, 'diagnostic_bytes': diagnostics.stat().st_size}
        write_json(directory / 'command.json', normalized)
        state['batches'].append({'subjects': sorted(covered), 'execution': normalized['execution'],
            'command': {'path': str(directory / 'command.json'), 'sha256': sha256(directory / 'command.json')},
            'ast': {'path': str(ast), 'sha256': sha256(ast)},
            'diagnostics': {'path': str(diagnostics), 'sha256': sha256(diagnostics)}, 'observations': qualified, 'pending': rejected,
            **({'unqualified':unqualified} if pending_observer else {})})
        remaining -= covered
        del tree
        write_json(output / 'checks.json', state)
    if state['failures']:
        state.update(status='failed_original_source_AST_observations', finished_at=now())
        write_json(output / 'checks.json', state)
        raise ValueError('Owning C-string source AST observations have failures; preserve successful batches for replay')
    bundle = {'status': 'source_AST_return_category_observed_not_compiled_or_runtime_tested',
              'toolchain_fingerprint': config['production_toolchain']['fingerprint'],
              'candidate_declarations': {name: {symbol: declaration(method) for symbol, method in subject['methods'].items()}
                                         for name, subject in wanted.items()}, 'batches': state['batches']}
    write_json(output / 'observations.json', bundle)
    state.update(status='passed_original_'+category+'_CString_AST_observations_only', finished_at=now(),
                 qualified_methods=sum(len(batch['observations']) for batch in state['batches']),
                 observations={'path': str(output / 'observations.json'), 'sha256': sha256(output / 'observations.json')})
    write_json(output / 'checks.json', state)
    return bundle
