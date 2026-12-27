"""Qualify allocator source/storage inputs and focused SWIG sources, never build.

Reuse exact prior canonical declarations and captured original allocation AST
origins. Compile only two syntax-only source probes; no binaries or execution.
"""
from pathlib import Path
from copy import deepcopy
import argparse
import os
import re
import sys

workspace = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(workspace/'generator'))
from occtwrap.model import read_json, write_json, sha256, Record, Header
from occtwrap.workspace_config import resolve_cache_root
from occtwrap.provenance import now, source_inventory, tool_environment, sdk_inventory, inventory, run_logged
from occtwrap.concrete_templates import extract, selected_recipes
from occtwrap.allocator_storage import qualify
from occtwrap.policy import Policy
from occtwrap.type_names import normalize_index_types
from occtwrap.raw_allocations import qualify as raw_qualify, emit as raw_emit, ALLOCATOR_ROLES
from occtwrap.emit import emit, _handle
from occtwrap.ownership import registry_typemaps
from occtwrap.surface import opaque_generated_types
from occtwrap.header_context import prerequisites, ordered_headers
from occtwrap.member_evidence import generated

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--descriptor', type=Path, required=True)
parser.add_argument('--sdk-run', type=Path, required=True)
parser.add_argument('--base-inputs', type=Path, required=True)
parser.add_argument('--origins', type=Path, required=True)
parser.add_argument('--output', type=Path, required=True)
args = parser.parse_args()
allowed = resolve_cache_root(workspace)
root = args.output.resolve()
if not workspace.is_relative_to(allowed) or not root.is_relative_to(allowed) or root == allowed:
    raise ValueError('Use a fresh isolated configured cache source/output workspace')
root.mkdir(exist_ok=False)
state = {'status': 'in_progress', 'started_at': now(), 'source_fingerprint': source_inventory(workspace)['fingerprint'],
    'scope': 'Exact allocator family, original macro declarations, syntax-only core/adapters, focused SWIG and combined inputs',
    'native_compile': 'not_run', 'managed_compile': 'not_run', 'runtime': 'not_run', 'packages': 'not_run'}
write_json(root/'checks.json', state)
try:
    inputs = args.base_inputs.resolve(strict=True)
    index, discovery = read_json(inputs/'index.json'), read_json(inputs/'discovery.json')
    if index['status'] != 'indexed_not_generated_or_compiled': raise ValueError('Complete canonical source index required')
    config, prior = read_json(workspace/'generator/config/production.json'), read_json(inputs/'config.json')
    # Explicit candidate selections are requalified by emit; they are not
    # silently promoted to the production profile before generation/runtime.
    for key in ('concrete_template_types', 'concrete_template_member_types'):
        config[key] = list(dict.fromkeys([*config[key], *prior[key]]))
    sdk_run = args.sdk_run.resolve(strict=True)
    original, old_config = sdk_run.parents[2], read_json(sdk_run/'production-config.json')
    sdk = read_json(sdk_run/'occt-install-inventory.json')
    install = original/old_config['install_root']
    if sdk['status'] != 'built_installed_and_inventory_captured' or inventory(install) != sdk['inventory']:
        raise ValueError('Complete original SDK inventory changed')
    descriptor = read_json(args.descriptor)
    lock = read_json(workspace/'versions/production/win-x64.lock.json')
    for name in ('clang', 'swig'):
        if sha256(Path(descriptor['tools'][name]['path'])) != lock['identity']['tools'][name]['sha256']:
            raise ValueError('Frozen source generation tool changed: '+name)
    if sdk_inventory(Path(descriptor['swig_library'])) != lock['identity']['tools']['swig_library']:
        raise ValueError('Frozen SWIG library changed')
    environment = tool_environment(descriptor)
    environment['SWIG_LIB'] = descriptor['swig_library']
    os.environ.update(environment)
    config.update(production_toolchain=old_config['production_toolchain'], occt_feature_inputs=old_config['occt_feature_inputs'],
                  source_fingerprint=state['source_fingerprint'])
    origins = read_json(args.origins)
    if origins['status'] != 'reparsed_original_allocator_macros_only': raise ValueError('Original allocation AST proof incomplete')
    for proof in origins['proofs']:
        for item in proof.values():
            if sha256(Path(item['path'])) != item['sha256']: raise ValueError('Original allocation AST evidence changed')
        command = read_json(Path(proof['command']['path']))
        if command['exit_code'] or Path(command['command'][0]).resolve() != Path(descriptor['tools']['clang']['path']).resolve():
            raise ValueError('Original allocation AST compiler command changed')
    methods = {m['native_symbol']: m for row in index['records'] if not row.get('template') and not row.get('concrete_template')
               for m in row['methods'] if m.get('native_symbol')}
    for row in origins['members']:
        method = methods.get(row['native_symbol'])
        if method is None or method['signature'] != row['signature']: raise ValueError('Original allocation declaration identity changed')
        method['allocation_origin'] = row['allocation_origin']
    # The concrete math family already has exact original AST/member manifests.
    # Re-read its original AST with the new second-macro source recorder only.
    recipes = {row['type']: row for row in selected_recipes(config)}
    for record in index['records']:
        proof = record.get('concrete_template')
        if not proof or proof['template'] != 'math_VectorBase': continue
        if sha256(Path(proof['ast_path'])) != proof['ast_sha256']: raise ValueError('Concrete original AST changed')
        header = next(h for h in discovery['headers'] if h['include'] == record['header'])
        actual = extract(Path(proof['ast_path']).read_text(encoding='utf-8'), recipes[record['qualified_name']],
                         Header(proof['primary_header_path'], header['include'], header['toolkit'], header['package'], header['module'], header['sha256']))
        actual_methods = {m['native_symbol']: m for m in actual['records'][0]['methods'] if m.get('native_symbol')}
        for method in record['methods']:
            incoming = actual_methods.get(method.get('native_symbol'))
            if incoming and incoming.get('allocation_origin'):
                if incoming['signature'] != method['signature']: raise ValueError('Concrete allocation declaration changed')
                method['allocation_origin'] = incoming['allocation_origin']
    normalized = normalize_index_types(index)
    policy = Policy(config, [Record.from_json(r) for r in normalized['records']], normalized['enums'])
    allocators = qualify(policy, discovery, config)
    policy.allocator_lease_types = {row['type'] for row in allocators}
    contracts = raw_qualify(policy, discovery, config)
    selected = [{**row, 'methods': {name: method for name, method in row['methods'].items() if name in ALLOCATOR_ROLES}}
                for row in contracts if any(name in ALLOCATOR_ROLES for name in row['methods'])]
    if len(allocators) != 6 or not selected: raise ValueError('Actual allocator classes or macro family are absent')
    state.update(allocator_types=len(allocators), allocator_macro_receivers=len(selected),
        allocator_original_slots=sum(len(row['methods']) for row in selected),
        origin_receipt={'path': str(args.origins), 'sha256': sha256(args.origins)})
    print('syntax-only-allocator-core-and-original-operator-adapters', flush=True)
    names = ordered_headers(sorted({row['record'].header for row in selected}), prerequisites(config, discovery))
    source = root/'allocator-adapters.cxx'
    lines = ['#include "BindingRawStorage.hxx"', *['#include <'+name+'>' for name in names]]
    for i, row in enumerate(selected):
        native = row['record'].qualified_name
        lines += [f'OCCTBinding::RawStorage ProbeAllocate_{i}(std::size_t n, const OCCTBinding::AllocatorLease& a) {{ return OCCTBinding::StandardRawAllocation<{native}>::AllocateWithAllocator(n,a,"{native}"); }}']
    for i, row in enumerate(allocators):
        native = row['type']
        lines += [f'#include <{native}.hxx>', f'OCCTBinding::AllocatorLease ProbeTransfer_{i}(occ::handle<{native}>& source) {{ return OCCTBinding::AllocatorLease::Take(source); }}']
    source.write_text('\n'.join(lines)+'\n', encoding='utf-8')
    flags = [*index['toolkit_flags']['TKernel'], '-I'+str(workspace/'native/common'), '-fsyntax-only', '-fno-color-diagnostics']
    for label, path in [('syntax-core', workspace/'native/common/BindingRawStorage.cxx'), ('syntax-adapters', source)]:
        run_logged([descriptor['tools']['clang']['path'], *flags, *(['-DOCCT_WRAPPER_FOUNDATION_EXPORTS'] if label == 'syntax-core' else []), str(path)], workspace, environment, root, label)
        if re.search(r'\bwarning:', (root/(label+'.log')).read_text(encoding='utf-8', errors='replace')):
            raise ValueError('Unreviewed allocator syntax diagnostic: '+label)
    print('focused-SWIG-all-allocator-original-slots', flush=True)
    stage, support = root/'generated', []
    modules = sorted({row['record'].module for row in selected} | {'Foundation'}, key=lambda name: (name != 'Foundation', name))
    interfaces = root/'focused-interfaces'
    interfaces.mkdir()
    for module in modules:
        lines = ['%module OCCT'+module, '%include "common/AutoSafety.i"', '%include "common/Handle.i"',
                 '%include "common/Utf8.i"', '%include "common/Scalars.i"', '%include "common/Containers.i"',
                 '%nodefaultctor;', '%nodefaultdtor;', '%{', '#include "BindingRawStorage.hxx"',
                 *['#include <'+name+'>' for name in names], *['#include <'+row['type']+'.hxx>' for row in allocators], '%}']
        if module == 'Foundation':
            lines += ['%include "common/RawStorage.i"', registry_typemaps('OCCTBinding::AllocatorLease', 'OCCTBinding::DefaultOwnerPolicy', 'AllocatorLease'),
                      '%include "common/AllocatorLease.i"']
            records = [policy.records[name] for name in ['Standard_Transient', *[r['type'] for r in allocators]]]
            lines += ['class '+row.qualified_name+';' for row in records]
            for row in records: lines += _handle(row, [], policy, [], 'OCCTBinding::DefaultOwnerPolicy')
        else: lines += ['%import "Foundation.i"']
        for row in selected:
            if row['record'].module == module: lines += raw_emit(row, support)
        interface = interfaces/(module+'.i')
        interface.write_text('\n'.join(lines)+'\n', encoding='utf-8')
        cs, cpp = stage/'csharp'/module, stage/'cpp'/module
        cs.mkdir(parents=True); cpp.mkdir(parents=True)
        run_logged([descriptor['tools']['swig']['path'], '-c++', '-csharp', '-I'+str(interfaces), '-I'+str(workspace/'generator/interfaces'),
                    '-namespace', 'OCCT', '-dllimport', 'AllocatorProbe.'+module+'.Native', '-outdir', str(cs),
                    '-o', str(cpp/(module+'_wrap.cxx')), str(interface)], workspace, environment, root, 'swig-'+module)
        if opaque_generated_types(cs) or re.search(r'\bWarning\s+\d+:', (root/('swig-'+module+'.log')).read_text(encoding='utf-8', errors='replace')):
            raise ValueError('Focused allocator source has opaque types or an unreviewed SWIG warning')
    plan = {'members': support, 'modules': [{'name': name, 'bridge': 'AllocatorProbe.'+name+'.Native'} for name in modules]}
    attribution = generated(plan, stage, root)
    write_json(root/'generated-members.json', attribution)
    if attribution['status'] != 'generated_members_attributed': raise ValueError('Original allocator member attribution missing')
    lease_text = (stage/'csharp/Foundation/NativeAllocator.cs').read_text(encoding='utf-8')
    if (re.search(r'public\s+NativeAllocator\([^)]*IntPtr', lease_text) or 'ObjectDisposedException' not in lease_text
            or 'SWIGPendingException' not in lease_text): raise ValueError('Unsafe generated allocator proxy source shape')
    state.update(focused_swig='passed', focused_modules=modules,
                 attribution={'path': str(root/'generated-members.json'), 'sha256': sha256(root/'generated-members.json')})
    write_json(root/'checks.json', state)
    print('combined-cumulative-input-qualification-and-emission', flush=True)
    plan = emit(workspace, config, discovery, index, root/'inputs')
    for name, value in [('index', index), ('config', config), ('discovery', discovery)]: write_json(root/'inputs'/(name+'.json'), value)
    state.update(status='passed_allocator_inputs_and_focused_SWIG_only', input_members=plan['coverage']['emitted_members'],
                 denominator=plan['coverage']['candidate_public_members'], cumulative_SWIG='not_run')
except BaseException as error:
    state.update(status='failed', error=type(error).__name__+': '+str(error))
    raise
finally:
    state['finished_at'] = now()
    write_json(root/'checks.json', state)
