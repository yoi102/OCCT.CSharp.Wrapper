"""Check actual typed iterator field access with Clang; optionally emit inputs.

Syntax-only checks generate no object/DLL/managed binary and execute no OCCT.
"""
from pathlib import Path
import argparse
import os
import sys

workspace = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(workspace/'generator'))
from occtwrap.model import Record, Method, Parameter, read_json, write_json, sha256
from occtwrap.workspace_config import resolve_cache_root
from occtwrap.provenance import now, source_inventory, tool_environment, inventory, run_logged
from occtwrap.owned_iterators import qualify, native_traits, accessor, guards
from occtwrap.policy import BindingMethod
from occtwrap.emit import emit

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--descriptor', type=Path, required=True)
parser.add_argument('--sdk-run', type=Path, required=True)
parser.add_argument('--base-inputs', type=Path, required=True)
parser.add_argument('--output', type=Path, required=True)
parser.add_argument('--emit', action='store_true')
args = parser.parse_args()
allowed = resolve_cache_root(workspace)
root = args.output.resolve()
if not workspace.is_relative_to(allowed) or not root.is_relative_to(allowed) or root == allowed:
    raise ValueError('Use an isolated configured cache source workspace and new output directory')
root.mkdir(exist_ok=False)
state = {'status': 'in_progress', 'started_at': now(), 'source_fingerprint': source_inventory(workspace)['fingerprint'],
         'scope': 'Source qualification and real Clang syntax-only field/guard/owner-policy instantiation; no binary generation/runtime',
         'native_compile': 'not_run', 'managed_compile': 'not_run', 'runtime': 'not_run', 'swig': 'not_run'}
write_json(root/'checks.json', state)
try:
    config = read_json(workspace/'generator/config/production.json')
    inputs = args.base_inputs.resolve(strict=True)
    index, discovery = read_json(inputs/'index.json'), read_json(inputs/'discovery.json')
    if index['status'] != 'indexed_not_generated_or_compiled':
        raise ValueError('Complete canonical source index required')
    sdk_run = args.sdk_run.resolve(strict=True)
    original, original_config = sdk_run.parents[2], read_json(sdk_run/'production-config.json')
    sdk = read_json(sdk_run/'occt-install-inventory.json')
    if sdk['status'] != 'built_installed_and_inventory_captured' or inventory(original/original_config['install_root']) != sdk['inventory']:
        raise ValueError('Original complete SDK inventory changed')
    descriptor = read_json(args.descriptor)
    lock = read_json(workspace/'versions/production/win-x64.lock.json')
    clang = Path(descriptor['tools']['clang']['path'])
    if sha256(clang) != lock['identity']['tools']['clang']['sha256']:
        raise ValueError('Frozen Clang frontend changed')
    environment = tool_environment(descriptor)
    os.environ.update(environment)
    config.update(production_toolchain=original_config['production_toolchain'],
                  occt_feature_inputs=original_config['occt_feature_inputs'], source_fingerprint=state['source_fingerprint'])
    contracts = qualify(index, discovery, config)
    if not contracts:
        raise ValueError('No owning iterator input contracts were qualified')
    lines = ['#include <type_traits>', '#include "BindingOwners.hxx"', '#include "OcafBindingOwners.hxx"',
             *['#include <'+row['header']+'>' for row in contracts], *native_traits(contracts, [r['header'] for r in contracts])]
    records = {r['qualified_name']: r for r in index['records']}
    checked = []
    for row in contracts:
        record = Record.from_json(records[row['type']])
        for field, value_type in row['fields'].items():
            expression = accessor(row['type'], field, 'std::declval<const '+row['type']+'&>()')
            lines.append(f'static_assert(std::is_same_v<decltype({expression}), const {value_type}&>);')
        name = row['type']
        lines += [f'void CheckOwners_{name}(const {name}& value) {{',
                  'auto base = OCCTBinding::DefaultOwnerPolicy::Acquire(value);',
                  'auto ocaf = OCCTBinding::OcafOwnerPolicy::Acquire(value);', '(void)base; (void)ocaf; }']
        methods = {m.signature: m for m in record.methods}
        for i, rule in enumerate(row['guards']):
            method = methods[rule['signature']]
            binding = BindingMethod(method, method.result, method.parameters, iterator_guard=rule)
            arguments = ', '.join(p.type+' '+p.name for p in method.parameters)
            lines += [f'void CheckGuard_{name}_{i}({name}* self'+(', '+arguments if arguments else '')+') {',
                      guards(binding, record, method.parameters, 'self'), '}']
            checked.append(rule['signature'])
    source = root/'iterator-fields.cxx'
    source.write_text('\n'.join(lines)+'\n', encoding='utf-8')
    command = [str(clang), *index['toolkit_flags']['TKernel'], '-I'+str(workspace/'native/common'),
               '-fsyntax-only', '-fno-color-diagnostics', str(source)]
    run_logged(command, workspace, environment, root, 'syntax')
    if 'warning:' in (root/'syntax.log').read_text(encoding='utf-8', errors='replace'):
        raise ValueError('Unreviewed field-access syntax warning')
    state.update(status='passed_actual_clang_syntax_only', types=[r['type'] for r in contracts],
                 guards=checked, source={'path': str(source), 'sha256': sha256(source)},
                 source_index={'path': str(inputs/'index.json'), 'sha256': sha256(inputs/'index.json')})
    if args.emit:
        output = root/'inputs'
        plan = emit(workspace, config, discovery, index, output)
        state.update(emitted_members=plan['coverage']['emitted_members'], denominator=plan['coverage']['candidate_public_members'],
                     iterator_contracts=len(plan['owned_iterator_contracts']), status='passed_syntax_and_inputs_only')
        write_json(output/'index.json', index)
        write_json(output/'discovery.json', discovery)
        write_json(output/'config.json', config)
except BaseException as error:
    state.update(status='failed', error=type(error).__name__+': '+str(error))
    raise
finally:
    state['finished_at'] = now()
    write_json(root/'checks.json', state)
