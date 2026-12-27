"""Batch allocation indexing and optional SWIG generation, with no bridge build.

Reuse only the prior canonical index/traits as recorded inputs. Reparse original
successful translation units using Clang's filtered AST dump; each admitted
operator must match its original mangled symbol and exact declaration. Unlike
reloading the huge full ASTs, this keeps the allocation-only dump small.
"""
from pathlib import Path
from types import SimpleNamespace
import argparse
import sys

workspace = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(workspace/'generator'))
from occtwrap.model import read_json, write_json, sha256
from occtwrap.workspace_config import resolve_cache_root
from occtwrap.provenance import inventory, sdk_inventory, source_inventory, tool_environment, run_logged, now
from occtwrap.clang_index import AstReader
from occtwrap.concrete_templates import roots
from occtwrap.raw_allocations import compact
from occtwrap.emit import emit
from occtwrap.__main__ import generate

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--descriptor', type=Path, required=True)
parser.add_argument('--sdk-run', type=Path, required=True)
parser.add_argument('--output', type=Path, required=True)
parser.add_argument('--header', action='append', help='Focused source probe; omitted means every indexed allocation declaration')
parser.add_argument('--generate', action='store_true')
args = parser.parse_args()
allowed = resolve_cache_root(workspace)
output = args.output.resolve()
if not workspace.is_relative_to(allowed) or not output.is_relative_to(allowed) or output == allowed:
    raise ValueError('Use an isolated configured cache source workspace and a fresh output directory')
output.mkdir(exist_ok=False)
state = {'status': 'in_progress', 'started_at': now(), 'source_fingerprint': source_inventory(workspace)['fingerprint'],
         'scope': 'Filtered Clang declaration indexing and optional real SWIG C# source generation only',
         'native_compile': 'not_run', 'managed_compile': 'not_run', 'runtime': 'not_run', 'packages': 'not_run',
         'commands': [], 'batches_completed': 0}
write_json(output/'checks.json', state)
try:
    run = args.sdk_run.resolve(strict=True)
    original_workspace = run.parents[2]
    config = read_json(run/'production-config.json')
    # The production report records the actual bindings root independently of
    # generated publication paths, which are never reused here.
    production = read_json(run/'production-build.json')
    if production.get('bindings'):
        bindings = original_workspace/production['bindings']
    else:
        bindings = original_workspace/'artifacts/production'/config['rid']/run.name/'bindings'
    index_path, discovery_path = bindings/'index.json', bindings/'discovery.json'
    index, discovery = read_json(index_path), read_json(discovery_path)
    if index['status'] != 'indexed_not_generated_or_compiled':
        raise ValueError('A complete canonical index is required')
    sdk = read_json(run/'occt-install-inventory.json')
    install = original_workspace/config['install_root']
    if sdk['status'] != 'built_installed_and_inventory_captured' or inventory(install) != sdk['inventory']:
        raise ValueError('Original SDK inventory changed')
    descriptor = read_json(args.descriptor)
    tool_lock = read_json(workspace/'versions/production/win-x64.lock.json')
    for name in ('clang', 'swig'):
        if sha256(Path(descriptor['tools'][name]['path'])) != tool_lock['identity']['tools'][name]['sha256']:
            raise ValueError('Frozen generation tool changed: ' + name)
    if sdk_inventory(Path(descriptor['swig_library'])) != tool_lock['identity']['tools']['swig_library']:
        raise ValueError('Frozen SWIG library changed')
    environment = tool_environment(descriptor)
    environment['SWIG_LIB'] = descriptor['swig_library']
    wanted = {}
    by_header = {}
    for record in index['records']:
        if record.get('template') or args.header and record['header'] not in args.header:
            continue
        for method in record['methods']:
            symbol = method.get('native_symbol')
            if (method['name'] not in ('operator new', 'operator new[]', 'operator delete', 'operator delete[]')
                    or not symbol or not method.get('definition_available')):
                continue
            wanted.setdefault(symbol, []).append(method)
            by_header.setdefault(record['header'], set()).add(symbol)
    pending = set(wanted)
    candidates = []
    for path in sorted((bindings/'translation-units').glob('*/command.json')):
        command = read_json(path)
        if command.get('exit_code') != 0:
            continue
        symbols = set().union(*(by_header.get(h['include'], set()) for h in command['headers']))
        if symbols:
            candidates.append((path, command, symbols))
    selected = []
    while pending:
        choice = max(candidates, key=lambda row: len(row[2] & pending), default=None)
        if choice is None or not choice[2] & pending:
            raise ValueError('Original successful TU coverage is missing allocation symbols')
        selected.append(choice)
        pending -= choice[2]
        candidates.remove(choice)
    state.update(index={'path': str(index_path), 'sha256': sha256(index_path)},
                 discovery={'path': str(discovery_path), 'sha256': sha256(discovery_path)},
                 unique_symbols=len(wanted), batches_total=len(selected), sdk_inventory_unchanged=True,
                 selected_headers=args.header)
    write_json(output/'checks.json', state)
    found = set()
    for position, (path, old, symbols) in enumerate(selected):
        if symbols <= found:
            continue
        for header in old['headers']:
            if sha256(Path(header['path'])) != header['sha256']:
                raise ValueError('Original TU source header changed: ' + header['include'])
        original_command = old['command']
        if (Path(original_command[0]).resolve(strict=True) != Path(descriptor['tools']['clang']['path']).resolve(strict=True)
                or '-fsyntax-only' not in original_command or '-ast-dump=json' not in original_command):
            raise ValueError('Original Clang command is not the frozen syntax-only AST driver')
        reader = AstReader({})
        for filter_name in ('operator new', 'operator delete'):
            command = [*original_command[:-1], '-Xclang', '-ast-dump-filter='+filter_name, original_command[-1]]
            label = 'batch-'+str(position).zfill(3)+'-'+filter_name.split()[-1]
            record_command = run_logged(command, workspace, environment, output, label)
            state['commands'].append(record_command)
            for node in roots((output/(label+'.log')).read_text(encoding='utf-8')):
                reader.prepare_locations(node)
                symbol = node.get('mangledName')
                if symbol not in wanted or node.get('kind') != 'CXXMethodDecl':
                    continue
                for method in wanted[symbol]:
                    owner = method['signature'].rsplit('::operator', 1)[0]
                    actual = reader.method(node, method.get('access', 'public'), owner)
                    if (actual.signature != method['signature'] or actual.kind != method['kind']
                            or compact(actual.result) != compact(method['result'])
                            or [compact(p.type) for p in actual.parameters] != [compact(p['type']) for p in method['parameters']]):
                        raise ValueError('Reparsed allocation declaration differs from original index: ' + method['signature'])
                    origin = actual.allocation_origin
                    if method.get('allocation_origin') and method['allocation_origin'] != origin:
                        raise ValueError('Conflicting allocation macro origins: ' + method['signature'])
                    method['allocation_origin'] = origin
                    method['static'] = actual.static
                found.add(symbol)
        state.update(batches_completed=position+1, symbols_reparsed=len(found), last_batch=str(path))
        write_json(output/'checks.json', state)
        print(f'allocation-batches={position+1}/{len(selected)} symbols={len(found)}/{len(wanted)}', flush=True)
    if set(wanted) - found:
        raise ValueError('Filtered AST did not reproduce all requested original allocation declarations')
    write_json(output/'index.json', index)
    config.update(raw_allocation_storage=True, source_fingerprint=state['source_fingerprint'])
    plan = emit(workspace, config, discovery, index, output)
    state.update(status='allocation_inputs_emitted_not_compiled',
                 allocation_receivers=len(plan['raw_allocation_contracts']),
                 allocation_members=sum(len(row['methods']) for row in plan['raw_allocation_contracts']),
                 total_input_members=plan['coverage']['emitted_members'],
                 total_candidate_members=plan['coverage']['candidate_public_members'])
    write_json(output/'checks.json', state)
    if args.generate:
        arguments = SimpleNamespace(swig=descriptor['tools']['swig']['path'], swig_lib=descriptor['swig_library'],
                                    swig_jobs=1, publish='generated/production',
                                    diagnostic_swig_xml=False)
        generate(workspace, output, config, discovery, plan, arguments)
        state['status'] = 'passed_generation_only'
except BaseException as error:
    state.update(status='failed', error=type(error).__name__+': '+str(error))
    raise
finally:
    state['finished_at'] = now()
    write_json(output/'checks.json', state)
