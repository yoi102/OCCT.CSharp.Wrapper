"""Check exclusive transient-lifetime source syntax and emit combined inputs.

No native/managed build, object output, OCCT execution or package consumption.
"""
from pathlib import Path
import argparse
import os
import sys

workspace = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(workspace/'generator'))
from occtwrap.model import Record, read_json, write_json, sha256
from occtwrap.workspace_config import resolve_cache_root
from occtwrap.provenance import now, source_inventory, tool_environment, inventory, run_logged
from occtwrap.policy import Policy
from occtwrap.manual_lifetimes import qualify, native_traits, begin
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
         'scope': 'Exclusive manual transient lifecycle source syntax and combined generator inputs only',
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
    policy = Policy(config, [Record.from_json(r) for r in index['records']], index['enums'])
    contracts = qualify(policy, discovery, config)
    sample = [r for r in contracts if r['record'].qualified_name in ('Standard_Transient', 'Geom_CartesianPoint')]
    if len(sample) != 2:
        raise ValueError('Actual base and cross-module transient source samples required')
    headers = [r['record'].header for r in sample]
    lines = ['#include "BindingManualLifetime.hxx"', *['#include <'+h+'>' for h in headers],
             *native_traits(sample, headers)]
    for i, row in enumerate(sample):
        record = row['record']
        handle = 'opencascade::handle<'+record.qualified_name+'>'
        lines += [f'OCCTBinding::ManualLifetime ProbeTake_{i}({handle}* self) {{',
                  begin(record).split('{ return ', 1)[1].rsplit(' }', 1)[0].replace('*$self', '*self').replace('OCCTBinding::ManualLifetime::TakeExact', 'return OCCTBinding::ManualLifetime::TakeExact'),
                  '}']
        for name in ('Increment', 'Decrement', 'Delete'):
            lines += [f'void Probe{name}_{i}(const OCCTBinding::ManualLifetime& value) {{ (void)value.{name}<{record.qualified_name}>(); }}']
    source = root/'manual-fields.cxx'
    source.write_text('\n'.join(lines)+'\n', encoding='utf-8')
    flags = [*index['toolkit_flags']['TKernel'], '-I'+str(workspace/'native/common'), '-fsyntax-only', '-fno-color-diagnostics']
    for label, path in [('syntax-core', workspace/'native/common/BindingManualLifetime.cxx'), ('syntax-adapters', source)]:
        export_flags = ['-DOCCT_WRAPPER_FOUNDATION_EXPORTS'] if label == 'syntax-core' else []
        run_logged([str(clang), *flags, *export_flags, str(path)], workspace, environment, root, label)
        if 'warning:' in (root/(label+'.log')).read_text(encoding='utf-8', errors='replace'):
            raise ValueError('Unreviewed manual lifecycle syntax warning: '+label)
    state.update(status='passed_actual_clang_syntax_only', family_receivers=len(contracts), original_slots=3*len(contracts),
                 source={'path': str(source), 'sha256': sha256(source)}, input_index={'path': str(inputs/'index.json'), 'sha256': sha256(inputs/'index.json')})
    if args.emit:
        output = root/'inputs'
        plan = emit(workspace, config, discovery, index, output)
        state.update(emitted_members=plan['coverage']['emitted_members'], denominator=plan['coverage']['candidate_public_members'],
                     manual_contracts=len(plan['manual_lifetime_contracts']), status='passed_syntax_and_inputs_only')
        write_json(output/'index.json', index)
        write_json(output/'discovery.json', discovery)
        write_json(output/'config.json', config)
    state['finished_at'] = now()
except BaseException as error:
    state.update(status='failed', error=type(error).__name__+': '+str(error))
    raise
finally:
    state['finished_at'] = now()
    write_json(root/'checks.json', state)
