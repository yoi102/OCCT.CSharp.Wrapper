"""Qualify one whole exception family using source checks and focused SWIG only.

No object files, DLLs, managed assemblies, runtime loops or packages are built.
"""
from pathlib import Path
import argparse
import os
import re
import sys

workspace = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(workspace/'generator'))
from occtwrap.model import Record, read_json, write_json, sha256
from occtwrap.workspace_config import resolve_cache_root
from occtwrap.provenance import now, source_inventory, tool_environment, sdk_inventory, run_logged
from occtwrap.source_batches import cumulative_config
from occtwrap.support_bases import qualify as qualify_bases, emit as emit_base
from occtwrap.exception_storage import qualify as qualify_storage, native_wrappers
from occtwrap.type_names import normalize_index_types, assign_type_owners
from occtwrap.policy import Policy
from occtwrap.emit import emit, _value, _handle
from occtwrap.source import topological_order
from occtwrap.ownership import owner_policy
from occtwrap.surface import opaque_generated_types
from occtwrap.member_evidence import generated
from occtwrap.exception_diagnostics import review as review_diagnostics
from occtwrap.exception_cstrings import probe as probe_cstrings, qualify as qualify_cstrings

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--descriptor', type=Path, required=True)
parser.add_argument('--base-inputs', type=Path, required=True)
parser.add_argument('--output', type=Path, required=True)
args = parser.parse_args()
allowed = resolve_cache_root(workspace)
root = args.output.resolve()
if not workspace.is_relative_to(allowed) or not root.is_relative_to(allowed) or root == allowed:
    raise ValueError('Use a fresh isolated configured cache source/output workspace')
root.mkdir(exist_ok=False)
state = {'status': 'in_progress', 'started_at': now(), 'source_fingerprint': source_inventory(workspace)['fingerprint'],
    'scope': 'Complete116 original exception string getters, virtual dispatch and guarded independent UTF8 result; source/focused SWIG only',
    'native_compile': 'not_run', 'managed_compile': 'not_run', 'runtime': 'not_run', 'packages': 'not_run'}
write_json(root/'checks.json', state)
try:
    inputs = args.base_inputs.resolve(strict=True)
    index, discovery = read_json(inputs/'index.json'), read_json(inputs/'discovery.json')
    original_record_count = len(index['records'])
    config = cumulative_config(read_json(workspace/'generator/config/production.json'), read_json(inputs/'config.json'), read_json(inputs.parent/'checks.json'))
    config['source_fingerprint'] = state['source_fingerprint']
    descriptor = read_json(args.descriptor)
    lock = read_json(workspace/'versions/production/win-x64.lock.json')
    if config['production_toolchain']['fingerprint'] != lock['fingerprint']: raise ValueError('Frozen toolchain changed')
    for name in ('clang', 'swig'):
        if sha256(Path(descriptor['tools'][name]['path'])) != lock['identity']['tools'][name]['sha256']:
            raise ValueError('Frozen generation tool changed: '+name)
    if sdk_inventory(Path(descriptor['swig_library'])) != lock['identity']['tools']['swig_library']:
        raise ValueError('Frozen SWIG library changed')
    environment = tool_environment(descriptor)
    os.environ.update(environment)
    bases = qualify_bases(index, config)
    contracts = qualify_storage(index, discovery, config)
    names = {row['type'] for row in contracts}
    print('index-all-original-exception-type-name-literals-once', flush=True)
    index['exception_cstring_literals'] = probe_cstrings(workspace, config, discovery, index, descriptor['tools']['clang']['path'], root/'literal-index', environment)
    cstrings = qualify_cstrings(index, discovery, config, contracts)
    if len(cstrings) != 116: raise ValueError('Complete original 116-getter exception string category required')
    print('requalify-and-emit-complete-cumulative-inputs', flush=True)
    plan = emit(workspace, config, discovery, index, root/'inputs')
    if len(index['records']) != original_record_count: raise ValueError('External support polluted original OCCT inventory')
    for name, value in [('index', index), ('config', config), ('discovery', discovery)]: write_json(root/'inputs'/(name+'.json'), value)
    guarded = [m for m in plan['members'] if m.get('exception_storage_guard')]
    prior = read_json(inputs/'binding-plan.json')
    prior_ids = {m['member_id'] for m in prior['members']}
    added = [m for m in plan['members'] if m['member_id'] not in prior_ids]
    if any(m['member_id'] not in {r['member_id'] for r in guarded} for m in added):
        raise ValueError('An unrelated input category changed in this focused batch')
    state.update(exception_types=len(names), original_record_count=original_record_count,
        external_OCCT_denominator_addition=0, added_original_members=len(added), guarded_original_members=len(guarded),
        input_members=plan['coverage']['emitted_members'], denominator=plan['coverage']['candidate_public_members'],
        exception_cstring_getters=len(cstrings), literal_bundle={'path': str(root/'literal-index/exception-cstring-literals.json'), 'sha256': sha256(root/'literal-index/exception-cstring-literals.json')})
    write_json(root/'checks.json', state)
    normalized = normalize_index_types(index)
    normalized['records'] += bases
    assign_type_owners(normalized, config)
    settings = {**config, 'qualified_exception_storage': names,
        'retained_value_owners': {**config.get('retained_value_owners', {}), **{name: 'serialized_exception_value' for name in names}}}
    policy = Policy(settings, [Record.from_json(row) for row in normalized['records']], normalized['enums'])
    policy.exception_storage_types = names | {'std::exception'}
    policy.exception_cstrings = cstrings
    receivers = {m['receiver'] for m in guarded}
    selected_names = receivers | names | {'std::exception'}
    while True:
        closure = selected_names | {base for name in selected_names for base in policy.records[name].bases}
        if closure == selected_names: break
        selected_names = closure
    selected = {name: policy.records[name] for name in selected_names}
    graph = {m['name']: set(m['depends_on']) for m in plan['modules']}
    module_names = {r.module for r in selected.values()}
    module_order = [m['name'] for m in plan['modules'] if m['name'] in module_names]
    wanted = {(m['receiver'], m['signature']) for m in guarded}
    focused, modules = [], []
    stage = root/'generated'
    interfaces = root/'interfaces'
    interfaces.mkdir()
    print('focused-SWIG-whole-exception-family', flush=True)
    for module in module_order:
        own = {name: r for name, r in selected.items() if r.module == module}
        # Imported declarations do not inject C++ includes or template specializations.
        closure = set(own) | {base for r in own.values() for base in r.bases}
        if any(name in receivers and name not in names for name in own): closure |= names
        headers = sorted({selected[name].header for name in closure})
        lines = [f'%module OCCT{module}', '%include "common/AutoSafety.i"', '%include "common/Handle.i"',
            '%include "common/Utf8.i"', '%include "common/Scalars.i"', '%include "common/Containers.i"',
            '%{', '#include <sstream>',
            *(['#include "OcafBindingOwners.hxx"'] if owner_policy(module, graph) == 'OCCTBinding::OcafOwnerPolicy' else []),
            *['#include <'+header+'>' for header in headers],
            *native_wrappers(closure & names), '%}', '%nodefaultctor;', '%nodefaultdtor;', '%include "common/ExceptionStorage.i"']
        for dependency in module_order:
            if dependency in graph[module]: lines.append('%import "'+dependency+'.i"')
        if 'std::exception' in own: lines.append('%rename(std_exception) std::exception;')
        class_order = topological_order({name: {base for base in r.bases if base in own} for name, r in own.items()})
        for name in class_order:
            record = own[name]
            if record.support_kind:
                lines += emit_base(record)
                continue
            methods = policy.visible_methods(record) if record.transient else policy.declared_methods(record)
            bindings = [policy.method(record, m) for m in methods if (name, m.signature) in wanted]
            if any(b.reason for b in bindings): raise ValueError('Focused source binding changed: '+name)
            lifetime_policy = owner_policy(module, graph)
            lines += (_handle(record, bindings, policy, focused, lifetime_policy) if record.transient else
                      _value(record, bindings, settings, focused, lifetime_policy, enums=policy.enums))
        interface = interfaces/(module+'.i')
        interface.write_text('\n'.join(lines)+'\n', encoding='utf-8')
        cs, cpp = stage/'csharp'/module, stage/'cpp'/module
        cs.mkdir(parents=True); cpp.mkdir(parents=True)
        run_logged([descriptor['tools']['swig']['path'], '-c++', '-csharp', '-I'+str(workspace/'generator/interfaces'),
            '-I'+str(interfaces), '-namespace', 'OCCT', '-dllimport', 'ExceptionSupportProbe.'+module+'.Native',
            '-outdir', str(cs), '-o', str(cpp/(module+'_wrap.cxx')), str(interface)], workspace, environment, root, 'swig-'+module)
        if opaque_generated_types(cs) or re.search(r'\bWarning\s+\d+:', (root/('swig-'+module+'.log')).read_text(encoding='utf-8', errors='replace')):
            raise ValueError('Opaque placeholder or unreviewed SWIG diagnostic in '+module)
        modules.append({'name': module, 'bridge': 'ExceptionSupportProbe.'+module+'.Native'})
    if {m['member_id'] for m in focused} != {m['member_id'] for m in guarded}:
        raise ValueError('Focused SWIG input did not include the whole admitted exception surface')
    attribution = generated({'members': focused, 'modules': modules}, stage, root)
    write_json(root/'generated-members.json', attribution)
    if attribution['status'] != 'generated_members_attributed': raise ValueError('Exception action/PInvoke/CSharp attribution failed')
    print('syntax-only-core-and-actual-generated-exception-sources', flush=True)
    flags = [*index['toolkit_flags']['TKernel'], '-I'+str(workspace/'native/common'), '-fsyntax-only', '-fno-color-diagnostics']
    sources = [('syntax-core', workspace/'native/common/BindingExceptionStorage.cxx')]
    sources += [('syntax-'+module, stage/'cpp'/module/(module+'_wrap.cxx')) for module in module_order]
    diagnostics = []
    for label, source in sources:
        export = ['-DOCCT_WRAPPER_FOUNDATION_EXPORTS'] if label in ('syntax-core', 'syntax-Foundation') else []
        run_logged([descriptor['tools']['clang']['path'], *flags, *export, str(source)], workspace, environment, root, label)
        diagnostics += [{'check': label, **row} for row in review_diagnostics((root/(label+'.log')).read_text(encoding='utf-8', errors='replace'), discovery)]
    for name in names:
        text = (stage/'csharp'/policy.records[name].module/(name+'.cs')).read_text(encoding='utf-8')
        if 'internal '+name+'(global::System.IntPtr' not in text or 'ObjectDisposedException' not in text or 'SWIGPendingException' not in text:
            raise ValueError('Exception proxy lacks internal pointer/disposal/pending source protection: '+name)
    for (native, signature), contract in cstrings.items():
        getter = signature.split('::')[-1].split('(')[0]
        text = (stage/'csharp'/policy.records[native].module/(native+'.cs')).read_text(encoding='utf-8')
        if not re.search(r'public (?:new )?string '+re.escape(getter)+r'\(', text):
            raise ValueError('Original exception getter has no public CSharp string result: '+signature)
    state.update(status='passed_exception_cstring_inputs_and_focused_SWIG_only', focused_modules=len(modules),
        focused_swig='passed', syntax_only='passed_with_reviewed_upstream_diagnostics', reviewed_diagnostics=diagnostics,
        attribution={'path': str(root/'generated-members.json'), 'sha256': sha256(root/'generated-members.json')},
        cumulative_SWIG='not_run')
except BaseException as error:
    state.update(status='failed', error=type(error).__name__+': '+str(error))
    raise
finally:
    state['finished_at'] = now()
    write_json(root/'checks.json', state)
