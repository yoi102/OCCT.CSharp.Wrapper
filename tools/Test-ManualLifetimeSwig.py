"""Actual focused SWIG source shape for the exclusive lifecycle category only."""
from pathlib import Path
import argparse
import os
import re
import sys

workspace = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(workspace/'generator'))
from occtwrap.model import read_json, write_json, Record, sha256
from occtwrap.workspace_config import resolve_cache_root
from occtwrap.provenance import now, source_inventory, sdk_inventory, tool_environment, run_logged
from occtwrap.manual_lifetimes import native_traits, begin, emit
from occtwrap.ownership import registry_typemaps, destructor
from occtwrap.surface import opaque_generated_types
from occtwrap.member_evidence import generated

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--descriptor', type=Path, required=True)
parser.add_argument('--inputs', type=Path, required=True)
parser.add_argument('--output', type=Path, required=True)
args = parser.parse_args()
allowed = resolve_cache_root(workspace)
root = args.output.resolve()
if not workspace.is_relative_to(allowed) or not root.is_relative_to(allowed) or root == allowed:
    raise ValueError('Use a fresh isolated configured cache source/output workspace')
root.mkdir(exist_ok=False)
state = {'status': 'in_progress', 'started_at': now(), 'source_fingerprint': source_inventory(workspace)['fingerprint'],
         'scope': 'Two actual transient types: SWIG action/PInvoke/C# source shape only; not compilation or runtime',
         'native_compile': 'not_run', 'managed_compile': 'not_run', 'runtime': 'not_run'}
write_json(root/'checks.json', state)
try:
    descriptor = read_json(args.descriptor)
    lock = read_json(workspace/'versions/production/win-x64.lock.json')
    swig = Path(descriptor['tools']['swig']['path'])
    if sha256(swig) != lock['identity']['tools']['swig']['sha256'] or sdk_inventory(Path(descriptor['swig_library'])) != lock['identity']['tools']['swig_library']:
        raise ValueError('Frozen SWIG identity changed')
    index = read_json(args.inputs/'index.json')
    original_plan = read_json(args.inputs/'binding-plan.json')
    wanted = {'Standard_Transient', 'Geom_CartesianPoint'}
    records = {r['qualified_name']: Record.from_json(r) for r in index['records'] if r['qualified_name'] in wanted}
    contracts = []
    for row in original_plan['manual_lifetime_contracts']:
        if row['type'] not in wanted:
            continue
        record = records[row['type']]
        methods = {m.signature: m for r in records.values() for m in r.methods}
        contracts.append({'record': record, 'methods': {name: methods[signature] for name, signature in row['methods'].items()}})
    if len(contracts) != 2:
        raise ValueError('Actual qualified cross-module type samples are missing')
    lines = ['%module LifetimeProbe', '%include "common/AutoSafety.i"', '%include "common/Handle.i"',
             '%include "common/Utf8.i"', '%include "common/Scalars.i"', '%nodefaultctor;', '%nodefaultdtor;', '%{',
             '#include <Geom_CartesianPoint.hxx>', '#include "BindingManualLifetime.hxx"',
             *native_traits(contracts, [r.header for r in records.values()]), '%}',
             registry_typemaps('OCCTBinding::ManualLifetime', 'OCCTBinding::DefaultOwnerPolicy', 'ManualLifetime'),
             '%include "common/ManualLifetime.i"']
    support = []
    for row in contracts:
        record = row['record']
        native = record.qualified_name
        handle = 'opencascade::handle<'+native+'>'
        lines += ['class '+native+';', registry_typemaps(handle, 'OCCTBinding::DefaultOwnerPolicy'),
                  '%extend '+handle+' {', destructor('handle'), begin(record), '}',
                  f'%template(Handle_{native}) {handle};', *emit(row, support)]
    interface = root/'probe.i'
    interface.write_text('\n'.join(lines)+'\n', encoding='utf-8')
    stage = root/'generated'
    cs, cpp = stage/'csharp/Probe', stage/'cpp/Probe'
    cs.mkdir(parents=True); cpp.mkdir(parents=True)
    environment = tool_environment(descriptor)
    environment['SWIG_LIB'] = descriptor['swig_library']
    run_logged([str(swig), '-c++', '-csharp', '-I'+str(workspace/'generator/interfaces'), '-namespace', 'OCCT',
                '-dllimport', 'LifetimeProbe.Native', '-outdir', str(cs), '-o', str(cpp/'Probe_wrap.cxx'), str(interface)],
               workspace, environment, root, 'swig')
    if opaque_generated_types(cs):
        raise ValueError('Opaque type generated in lifecycle source')
    if re.search(r'\bWarning\s+\d+:', (root/'swig.log').read_text(encoding='utf-8', errors='replace')):
        raise ValueError('Unreviewed focused SWIG warning')
    plan = {'members': [{**row, 'owner': 'Probe'} for row in support],
            'modules': [{'name': 'Probe', 'bridge': 'LifetimeProbe.Native'}]}
    attribution = generated(plan, stage, root)
    write_json(root/'generated-members.json', attribution)
    if attribution['status'] != 'generated_members_attributed':
        raise ValueError('Manual lifetime generated members are missing')
    lifetime = (cs/'NativeTransientLifetime.cs').read_text(encoding='utf-8')
    if (re.search(r'public\s+NativeTransientLifetime\([^)]*IntPtr', lifetime)
            or 'internal NativeTransientLifetime(global::System.IntPtr' not in lifetime
            or 'SWIGPendingException' not in lifetime or 'ObjectDisposedException' not in lifetime):
        raise ValueError('Lifecycle generated pointer visibility/disposal/pending shape is incorrect')
    for name in wanted:
        handle = (cs/('Handle_'+name+'.cs')).read_text(encoding='utf-8')
        operations = (cs/(name+'ReferenceOperations.cs')).read_text(encoding='utf-8')
        if ('NativeTransientLifetime BeginManualLifetime()' not in handle or 'System.IntPtr' not in handle
                or 'NativeTransientLifetime.getCPtr(lifetime)' not in operations):
            raise ValueError('Transfer/operation signature did not use the owning lifetime proxy')
    state.update(status='passed_focused_SWIG_source_only', original_members=6, original_variants=6,
                 types=sorted(wanted), attribution={'path': str(root/'generated-members.json'), 'sha256': sha256(root/'generated-members.json')})
except BaseException as error:
    state.update(status='failed', error=type(error).__name__+': '+str(error))
    raise
finally:
    state['finished_at'] = now()
    write_json(root/'checks.json', state)
