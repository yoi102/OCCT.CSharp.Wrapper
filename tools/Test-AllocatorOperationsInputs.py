"""Check all original allocator pointer methods through typed storage and SWIG.

Only original input requalification, two syntax-only TUs and focused SWIG run.
No native/managed binaries, OCCT execution, package consumption or long loops.
"""
from pathlib import Path
import argparse
import os
import re
import sys

workspace = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(workspace/'generator'))
from occtwrap.model import read_json, write_json, sha256, Record
from occtwrap.workspace_config import resolve_cache_root
from occtwrap.provenance import now, source_inventory, tool_environment, sdk_inventory, inventory, run_logged
from occtwrap.source_batches import cumulative_config
from occtwrap.allocator_storage import qualify as storage_qualify
from occtwrap.allocator_operations import qualify, emit as emit_operations
from occtwrap.type_names import normalize_index_types
from occtwrap.policy import Policy
from occtwrap.emit import emit, _handle
from occtwrap.ownership import registry_typemaps
from occtwrap.surface import opaque_generated_types
from occtwrap.member_evidence import generated

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--descriptor', type=Path, required=True)
parser.add_argument('--sdk-run', type=Path, required=True)
parser.add_argument('--base-inputs', type=Path, required=True)
parser.add_argument('--macro-adapters', type=Path, required=True)
parser.add_argument('--output', type=Path, required=True)
args = parser.parse_args()
allowed = resolve_cache_root(workspace)
root = args.output.resolve()
if not workspace.is_relative_to(allowed) or not root.is_relative_to(allowed) or root == allowed:
    raise ValueError('Use a fresh isolated configured cache source/output workspace')
root.mkdir(exist_ok=False)
state = {'status': 'in_progress', 'started_at': now(), 'source_fingerprint': source_inventory(workspace)['fingerprint'],
    'scope': 'Original allocator Allocate/AllocateOptimal/Free, typed storage, source and focused SWIG only',
    'native_compile': 'not_run', 'managed_compile': 'not_run', 'runtime': 'not_run', 'packages': 'not_run'}
write_json(root/'checks.json', state)
try:
    inputs = args.base_inputs.resolve(strict=True)
    receipt = read_json(inputs.parent/'checks.json')
    index, discovery = read_json(inputs/'index.json'), read_json(inputs/'discovery.json')
    if index['status'] != 'indexed_not_generated_or_compiled': raise ValueError('Complete canonical source index required')
    config = cumulative_config(read_json(workspace/'generator/config/production.json'), read_json(inputs/'config.json'), receipt)
    config['source_fingerprint'] = state['source_fingerprint']
    sdk_run = args.sdk_run.resolve(strict=True)
    original, prior = sdk_run.parents[2], read_json(sdk_run/'production-config.json')
    sdk, install = read_json(sdk_run/'occt-install-inventory.json'), original/prior['install_root']
    if sdk['status'] != 'built_installed_and_inventory_captured' or inventory(install) != sdk['inventory']:
        raise ValueError('Complete original SDK inventory changed')
    descriptor = read_json(args.descriptor)
    lock = read_json(workspace/'versions/production/win-x64.lock.json')
    if config['production_toolchain']['fingerprint'] != lock['fingerprint']: raise ValueError('Frozen toolchain changed')
    for name in ('clang', 'swig'):
        if sha256(Path(descriptor['tools'][name]['path'])) != lock['identity']['tools'][name]['sha256']:
            raise ValueError('Frozen source generation tool changed: '+name)
    if sdk_inventory(Path(descriptor['swig_library'])) != lock['identity']['tools']['swig_library']:
        raise ValueError('Frozen SWIG library changed')
    environment = tool_environment(descriptor)
    environment['SWIG_LIB'] = descriptor['swig_library']
    os.environ.update(environment)
    normalized = normalize_index_types(index)
    policy = Policy(config, [Record.from_json(r) for r in normalized['records']], normalized['enums'])
    storage = storage_qualify(policy, discovery, config)
    policy.allocator_lease_types = {row['type'] for row in storage}
    contracts = qualify(policy, config)
    if len(contracts) != 6 or sum(len(row['methods']) for row in contracts) != 18:
        raise ValueError('Complete original allocator operation family required')
    state.update(allocator_types=6, original_members=18, original_variants=18,
        source_index={'path': str(inputs/'index.json'), 'sha256': sha256(inputs/'index.json')})
    print('syntax-only-core-and-all-direct-and-macro-operations', flush=True)
    macro_source = args.macro_adapters.resolve(strict=True)
    lines = ['#include "BindingRawStorage.hxx"', '#include "'+macro_source.as_posix()+'"']
    for position, row in enumerate(contracts):
        native = row['record'].qualified_name
        lines += [f'#include <{native}.hxx>',
            f'OCCTBinding::RawStorage Direct_{position}(const OCCTBinding::AllocatorLease& a, std::size_t n) {{ return OCCTBinding::DirectAllocatorOperations<{native}>::Allocate(n,a); }}',
            f'OCCTBinding::RawStorage Optimal_{position}(const OCCTBinding::AllocatorLease& a, std::size_t n) {{ return OCCTBinding::DirectAllocatorOperations<{native}>::AllocateOptimal(n,a); }}',
            f'void Free_{position}(const OCCTBinding::AllocatorLease& a, const OCCTBinding::RawStorage& s) {{ OCCTBinding::DirectAllocatorOperations<{native}>::Free(s,a); }}']
    source = root/'allocator-operations.cxx'
    source.write_text('\n'.join(lines)+'\n', encoding='utf-8')
    state['retained_macro_adapters'] = {'path': str(macro_source), 'sha256': sha256(macro_source)}
    flags = [*index['toolkit_flags']['TKernel'], '-I'+str(workspace/'native/common'), '-fsyntax-only', '-fno-color-diagnostics']
    for label, path in [('syntax-core', workspace/'native/common/BindingRawStorage.cxx'), ('syntax-adapters', source)]:
        run_logged([descriptor['tools']['clang']['path'], *flags, *(['-DOCCT_WRAPPER_FOUNDATION_EXPORTS'] if label == 'syntax-core' else []), str(path)], workspace, environment, root, label)
        if re.search(r'\bwarning:', (root/(label+'.log')).read_text(encoding='utf-8', errors='replace')):
            raise ValueError('Unreviewed allocator syntax diagnostic: '+label)
    print('focused-SWIG-all-eighteen-original-allocator-operations', flush=True)
    lines = ['%module OCCTFoundation', '%include "common/AutoSafety.i"', '%include "common/Handle.i"',
        '%include "common/Utf8.i"', '%include "common/Scalars.i"', '%include "common/Containers.i"',
        '%nodefaultctor;', '%nodefaultdtor;', '%{', '#include "BindingRawStorage.hxx"',
        *['#include <'+row['type']+'.hxx>' for row in storage], '%}', '%include "common/RawStorage.i"',
        registry_typemaps('OCCTBinding::AllocatorLease', 'OCCTBinding::DefaultOwnerPolicy', 'AllocatorLease'),
        '%include "common/AllocatorLease.i"']
    records = [policy.records[name] for name in ['Standard_Transient', *[row['type'] for row in storage]]]
    lines += ['class '+row.qualified_name+';' for row in records]
    for record in records: lines += _handle(record, [], policy, [], 'OCCTBinding::DefaultOwnerPolicy')
    support = []
    for row in contracts: lines += emit_operations(row, support)
    interface = root/'Foundation.i'
    interface.write_text('\n'.join(lines)+'\n', encoding='utf-8')
    stage = root/'generated'
    cs, cpp = stage/'csharp/Foundation', stage/'cpp/Foundation'
    cs.mkdir(parents=True); cpp.mkdir(parents=True)
    run_logged([descriptor['tools']['swig']['path'], '-c++', '-csharp', '-I'+str(workspace/'generator/interfaces'),
        '-namespace', 'OCCT', '-dllimport', 'AllocatorOperationsProbe.Foundation.Native', '-outdir', str(cs),
        '-o', str(cpp/'Foundation_wrap.cxx'), str(interface)], workspace, environment, root, 'swig')
    if opaque_generated_types(cs) or re.search(r'\bWarning\s+\d+:', (root/'swig.log').read_text(encoding='utf-8', errors='replace')):
        raise ValueError('Focused allocator source has opaque types or an unreviewed SWIG warning')
    attribution = generated({'members': support, 'modules': [{'name': 'Foundation', 'bridge': 'AllocatorOperationsProbe.Foundation.Native'}]}, stage, root)
    write_json(root/'generated-members.json', attribution)
    if attribution['status'] != 'generated_members_attributed': raise ValueError('Original allocator member attribution missing')
    for row in contracts:
        name = row['record'].qualified_name+'MemoryOperations'
        text = (cs/(name+'.cs')).read_text(encoding='utf-8')
        if 'NativeAllocator.getCPtr(allocator)' not in text or 'NativeStorage.getCPtr(storage)' not in text or 'SWIGPendingException' not in text:
            raise ValueError('Allocator methods lack owning typed inputs or pending exception source checks')
    state.update(focused_swig='passed', attribution={'path': str(root/'generated-members.json'), 'sha256': sha256(root/'generated-members.json')})
    write_json(root/'checks.json', state)
    print('combined-cumulative-input-qualification-and-emission', flush=True)
    plan = emit(workspace, config, discovery, index, root/'inputs')
    for name, value in [('index', index), ('config', config), ('discovery', discovery)]: write_json(root/'inputs'/(name+'.json'), value)
    state.update(status='passed_allocator_operations_inputs_and_focused_SWIG_only', input_members=plan['coverage']['emitted_members'],
                 denominator=plan['coverage']['candidate_public_members'], cumulative_SWIG='not_run')
except BaseException as error:
    state.update(status='failed', error=type(error).__name__+': '+str(error))
    raise
finally:
    state['finished_at'] = now()
    write_json(root/'checks.json', state)
