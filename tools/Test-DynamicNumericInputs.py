"""Index exact dynamic numeric template instances and optionally emit SWIG inputs.

Only Clang syntax/declaration/body checks are run: no object/DLL/managed binary,
OCCT execution or package consumption. Preserve every member diagnostic.
"""
from pathlib import Path
import argparse
import copy
import os
import sys

workspace = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(workspace/'generator'))
from occtwrap.model import read_json, write_json, sha256
from occtwrap.workspace_config import resolve_cache_root
from occtwrap.provenance import now, source_inventory, tool_environment, inventory
from occtwrap.concrete_templates import probe, qualify
from occtwrap.dynamic_numeric_storage import recipes
from occtwrap.clang_index import probe_traits, merge_fragments
from occtwrap.field_traits import probe_fields
from occtwrap.linkage import verify_linkage
from occtwrap.emit import emit
from occtwrap.canonical_types import canonical_results
from occtwrap.header_context import prerequisites, ordered_headers

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--descriptor', type=Path, required=True)
parser.add_argument('--sdk-run', type=Path, required=True)
parser.add_argument('--base-inputs', type=Path, required=True)
parser.add_argument('--output', type=Path, required=True)
parser.add_argument('--emit', action='store_true')
parser.add_argument('--reuse-declarations', type=Path, help='Requalify exact previous explicit declaration AST and member-body manifests; do not repeat those compiler calls')
args = parser.parse_args()
allowed = resolve_cache_root(workspace)
root = args.output.resolve()
if not workspace.is_relative_to(allowed) or not root.is_relative_to(allowed) or root == allowed:
    raise ValueError('Use a fresh isolated configured cache source/output workspace')
root.mkdir(exist_ok=False)
state = {'status': 'in_progress', 'started_at': now(), 'source_fingerprint': source_inventory(workspace)['fingerprint'],
         'scope': 'Exact math_VectorBase<int/double> declarations, original member-body diagnostics, storage source and source-only combined qualification',
         'native_compile': 'not_run', 'managed_compile': 'not_run', 'runtime': 'not_run', 'swig': 'not_run'}
write_json(root/'checks.json', state)
try:
    config = read_json(workspace/'generator/config/production.json')
    inputs = args.base_inputs.resolve(strict=True)
    index, discovery = read_json(inputs/'index.json'), read_json(inputs/'discovery.json')
    sdk_run = args.sdk_run.resolve(strict=True)
    original, previous = sdk_run.parents[2], read_json(sdk_run/'production-config.json')
    sdk = read_json(sdk_run/'occt-install-inventory.json')
    install = original/previous['install_root']
    if (index['status'] != 'indexed_not_generated_or_compiled'
            or sdk['status'] != 'built_installed_and_inventory_captured' or inventory(install) != sdk['inventory']):
        raise ValueError('Complete canonical index and original full SDK inventory required')
    descriptor = read_json(args.descriptor)
    lock = read_json(workspace/'versions/production/win-x64.lock.json')
    clang = Path(descriptor['tools']['clang']['path'])
    if sha256(clang) != lock['identity']['tools']['clang']['sha256']:
        raise ValueError('Frozen Clang frontend changed')
    os.environ.update(tool_environment(descriptor))
    config.update(production_toolchain=previous['production_toolchain'], occt_feature_inputs=previous['occt_feature_inputs'],
                  source_fingerprint=state['source_fingerprint'])
    dynamic = recipes(config)
    names = [row['type'] for row in dynamic]
    focused = {**config, 'inline_template_contracts': [], 'dynamic_numeric_contracts': dynamic,
               'concrete_template_types': names, 'concrete_template_member_types': names,
               'enable_concrete_template_conversions': False, 'enable_unsigned_vector_abs': False}
    print('actual-dynamic-numeric-declarations-and-member-bodies', flush=True)
    if args.reuse_declarations:
        fragments_path = args.reuse_declarations/'concrete-templates.json'
        reused = read_json(fragments_path)
        if reused['status'] != 'explicit_instances_indexed_not_swig_generated':
            raise ValueError('Previous explicit member declarations are incomplete')
        fragments = reused['fragments']
        if {r['qualified_name'] for fragment in fragments for r in fragment['records']} != set(names):
            raise ValueError('Previous explicit template selection differs')
        state['reused_declarations'] = {'path': str(fragments_path), 'sha256': sha256(fragments_path),
                                        'policy': 'Full original AST/member-body qualification is repeated before emission; no proof flags are changed'}
        write_json(root/'checks.json', state)
    else:
        fragments = probe(focused, discovery, install, str(clang), index['toolkit_flags'], root/'index')
    records, enums, aliases, scopes, conflicts = merge_fragments(fragments)
    if conflicts or enums:
        raise ValueError('Unexpected dynamic numeric declaration conflict or enum')
    print('actual-dynamic-numeric-traits-and-linkage', flush=True)
    flags = index['toolkit_flags']['TKMath']
    probe_traits(records, str(clang), flags, root/'index')
    probe_fields(records, str(clang), flags, root/'index')
    library_owners = {name: owner for name, owner in discovery['toolkit_owners'].items()
                      if discovery.get('toolkit_kinds', {}).get(name, 'library') == 'library'}
    verify_linkage(install, 'win-x64', library_owners, records, scopes, root/'index')
    focused_index = {'status': 'indexed_not_generated_or_compiled', 'records': list(records.values()),
                     'enums': [], 'aliases': [], 'scopes': list(scopes.values()), 'toolkit_flags': index['toolkit_flags']}
    qualify(focused_index, discovery, focused)
    write_json(root/'actual-index.json', focused_index)
    index['records'] = [r for r in index['records'] if r['qualified_name'] not in names]+list(records.values())
    for scope in index['scopes']:
        scope['methods'] = [m for m in scope['methods'] if m.get('friend_owner') not in names]
    for incoming in scopes.values():
        scope = next((row for row in index['scopes'] if row['name'] == incoming['name'] and row['module'] == incoming['module']), None)
        if scope is None:
            index['scopes'].append(incoming)
        else:
            scope['methods'] += incoming['methods']
            scope['headers'] = sorted(set(scope['headers']) | set(incoming['headers']))
    # Older canonical printer output omitted actual default type arguments.
    # Re-read only affected declarations through CXType, retaining the raw old
    # index and every new semantic report. No lexical alias guess or full AST
    # indexing/build is needed for this repair.
    affected = [row for row in index['records'] if not row.get('template') and not row.get('concrete_template')
                and (any('<>' in (m.get('canonical_result') or '') for m in row['methods'])
                     or any('<>' in (f.get('canonical_type') or '')
                            for f in [*row.get('field_declarations', []), *row.get('storage_fields', [])]))]
    headers_by_name = {h['include']: h for h in discovery['headers']}
    groups = {}
    for row in affected:
        toolkit = headers_by_name[row['header']]['toolkit']
        group = groups.setdefault(toolkit, {'records': [], 'scopes': [], 'headers': set()})
        group['records'].append(row)
        group['headers'].add(row['header'])
    for scope in index['scopes']:
        methods = [m for m in scope['methods'] if '<>' in (m.get('canonical_result') or '')]
        if not methods:
            continue
        toolkits = {headers_by_name[name]['toolkit'] for name in scope['headers']}
        if len(toolkits) != 1:
            raise ValueError('Canonical free-function refresh requires an unambiguous toolkit context')
        group = groups.setdefault(next(iter(toolkits)), {'records': [], 'scopes': [], 'headers': set()})
        group['scopes'].append({**scope, 'methods': methods})
        group['headers'].update(scope['headers'])
    state['semantic_default_refresh'] = []
    for toolkit, group in sorted(groups.items()):
        print('semantic-default-type-arguments:'+toolkit, flush=True)
        directory = root/'semantic-defaults'/toolkit
        directory.mkdir(parents=True, exist_ok=False)
        includes = ordered_headers(sorted(group['headers']), prerequisites(config, discovery))
        source = directory/'index.cxx'
        source.write_text(''.join(f'#include <{name}>\n' for name in includes), encoding='utf-8')
        known = {str(install/'include/opencascade'/name): headers_by_name[name] for name in includes}
        report = canonical_results(str(clang), source, index['toolkit_flags'][toolkit], known, group['records'], group['scopes'], directory)
        state['semantic_default_refresh'].append({'toolkit': toolkit, 'records': len(group['records']),
            'expansions': len(report['explicit_template_arguments']),
            'report': {'path': str(directory/'canonical-results.json'), 'sha256': sha256(directory/'canonical-results.json')},
            'source': {'path': str(source), 'sha256': sha256(source)}})
    config['concrete_template_types'] = [*config['concrete_template_types'], *[name for name in names if name not in config['concrete_template_types']]]
    config['concrete_template_member_types'] = [*config['concrete_template_member_types'], *[name for name in names if name not in config['concrete_template_member_types']]]
    qualify(index, discovery, config)
    state.update(status='passed_dynamic_numeric_declarations_only', types=names,
                 declaration_counts={name: len(row['methods']) for name, row in records.items()},
                 proven_member_counts={name: sum(bool(m['definition_available']) for m in row['methods']) for name, row in records.items()})
    if args.emit:
        print('combined-input-qualification-and-emission', flush=True)
        plan = emit(workspace, config, discovery, index, root/'inputs')
        write_json(root/'inputs/index.json', index)
        write_json(root/'inputs/discovery.json', discovery)
        write_json(root/'inputs/config.json', config)
        state.update(status='passed_dynamic_numeric_inputs_only', emitted_members=plan['coverage']['emitted_members'],
                     denominator=plan['coverage']['candidate_public_members'],
                     exclusions=plan['excluded'], constructors_with_defined_initialization=[r['signature'] for r in plan['members']
                         if r.get('initialization_policy')])
except BaseException as error:
    state.update(status='failed', error=type(error).__name__+': '+str(error))
    raise
finally:
    state['finished_at'] = now()
    write_json(root/'checks.json', state)
