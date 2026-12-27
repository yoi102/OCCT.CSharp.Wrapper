"""Qualify mesh/presentation or TDF cursor input and batch affected SWIG modules.

Inputs and SWIG are separate steps, so reviewing a successful emission never
requires repeating it. No Clang commands, wrapper builds or runtime are started.
"""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import argparse
import os
import re
import sys

workspace = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(workspace / 'generator'))
from occtwrap.model import read_json, write_json, sha256
from occtwrap.workspace_config import resolve_cache_root
from occtwrap.provenance import now, source_inventory, tool_environment, sdk_inventory, run_logged
from occtwrap.source_batches import cumulative_config
from occtwrap.emit import emit
from occtwrap.member_evidence import generated, variants
from occtwrap.surface import opaque_generated_types
from occtwrap.projects import emit_native_plan

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--category', choices=('mesh', 'document'), default='mesh')
for name in ('descriptor', 'base-inputs', 'output'):
    parser.add_argument('--' + name, type=Path, required=True)
mode = parser.add_mutually_exclusive_group()
mode.add_argument('--emit-only', action='store_true')
mode.add_argument('--generate-only', action='store_true')
args = parser.parse_args()
category = 'document_cursor' if args.category == 'document' else 'mesh_iterator'
input_status = 'passed_' + category + '_inputs_only'
generated_status = 'passed_' + category + '_inputs_and_affected_SWIG_only'
allowed = resolve_cache_root(workspace)
root = args.output.resolve()
if not workspace.is_relative_to(allowed) or not root.is_relative_to(allowed) or root == allowed:
    raise ValueError('Use a fresh isolated configured cache source/output workspace')
fingerprint = source_inventory(workspace)['fingerprint']
if args.generate_only:
    state = read_json(root / 'checks.json')
    if state['status'] != input_status or state['source_fingerprint'] != fingerprint:
        raise ValueError('SWIG requires the unchanged, successful source input receipt')
    state['SWIG_started_at'] = now()
else:
    root.mkdir(parents=True, exist_ok=False)
    state = {'status': 'in_progress', 'started_at': now(), 'source_fingerprint': fingerprint,
             'scope': category + '; inputs and affected SWIG only',
             'Clang_invocations': 0, 'wrapper_syntax_compile': 'not_run', 'native_compile': 'not_run',
             'managed_compile': 'not_run', 'runtime': 'not_run', 'packages': 'not_run'}
write_json(root / 'checks.json', state)
try:
    inputs = args.base_inputs.resolve(strict=True)
    descriptor = read_json(args.descriptor)
    lock = read_json(workspace / 'versions/production/win-x64.lock.json')
    if args.generate_only:
        plan, config = read_json(root / 'inputs/binding-plan.json'), read_json(root / 'inputs/config.json')
        discovery = read_json(root / 'inputs/discovery.json')
        for name in ('binding-plan', 'config', 'discovery', 'index'):
            if sha256(root / 'inputs' / (name + '.json')) != state['input_hashes'][name]:
                raise ValueError('Successful input changed before SWIG: ' + name)
    else:
        index, discovery = read_json(inputs / 'index.json'), read_json(inputs / 'discovery.json')
        config = cumulative_config(read_json(workspace / 'generator/config/production.json'),
                                   read_json(inputs / 'config.json'), read_json(inputs.parent / 'checks.json'))
        config['source_fingerprint'] = fingerprint
    if (config['production_toolchain']['fingerprint'] != lock['fingerprint']
            or sha256(Path(descriptor['tools']['swig']['path'])) != lock['identity']['tools']['swig']['sha256']
            or sdk_inventory(Path(descriptor['swig_library'])) != lock['identity']['tools']['swig_library']):
        raise ValueError('Frozen production SWIG/toolchain changed')
    if not args.generate_only:
        print('emit-' + category + '-category-no-compilation', flush=True)
        plan = emit(workspace, config, discovery, index, root / 'inputs')
        for name, value in [('index', index), ('config', config), ('discovery', discovery)]:
            write_json(root / 'inputs' / (name + '.json'), value)
        old = read_json(inputs / 'binding-plan.json')
        if not variants(old).keys() <= variants(plan).keys():
            raise ValueError('An existing original native call form disappeared')
        if plan['coverage']['candidate_public_members'] != old['coverage']['candidate_public_members']:
            raise ValueError('Iterator helpers changed the original public declaration denominator')
        manifest = 'document-cursors.json' if args.category == 'document' else 'mesh-iterators.json'
        wanted = {row['type'] for row in read_json(workspace / 'generator/config' / manifest)[config['rid']]}
        if not wanted <= plan['type_owners'].keys():
            raise ValueError('A reviewed iterator is absent from the actual surface')
        old_ids = {row['member_id'] for row in old['members']}
        added = [row for row in plan['members'] if row['member_id'] not in old_ids]
        dependent_slots = {'XCAFPrs_DocumentNode::ChildIter [get]', 'XCAFPrs_DocumentNode::ChildIter [set]'} if args.category == 'document' else set()
        if not added or any(row['receiver'] not in wanted and row['signature'] not in dependent_slots for row in added):
            raise ValueError('New slots are absent or outside the reviewed iterator family')
        def interface_text(path):
            return '\n'.join(line for line in Path(path).read_text(encoding='utf-8').splitlines()
                             if 'OcctWrapperAbiFingerprint()' not in line)
        previous_modules = {row['name']: row for row in old['modules']}
        changed = {row['name'] for row in plan['modules']
                   if interface_text(row['interface']) != interface_text(previous_modules[row['name']]['interface'])}
        names = changed | {row['owner'] for row in added}
        write_json(root / 'new-members.json', added)
        state.update(status=input_status, public_subjects=sorted(wanted),
                     new_input_slots=len(added), input_members=plan['coverage']['emitted_members'],
                     denominator=plan['coverage']['candidate_public_members'], forms=len(variants(plan)),
                     previous_forms_preserved=len(variants(old)), SWIG_modules=sorted(names),
                     interface_comparison='all module interface content except source ABI fingerprint line; adds ownership-changed modules even without new slots',
                     qualified_contracts=[row for row in plan['owned_iterator_contracts'] if row['type'] in wanted],
                     retained_style_values=plan['retained_style_value_contracts'],
                     input_hashes={name: sha256(root / 'inputs' / (name + '.json')) for name in ('binding-plan', 'config', 'discovery', 'index')})
        write_json(root / 'checks.json', state)
        print({key: state[key] for key in ('status', 'new_input_slots', 'input_members', 'denominator', 'SWIG_modules')}, flush=True)
    if not args.emit_only:
        names = set(state['SWIG_modules'])
        modules = [row for row in plan['modules'] if row['name'] in names]
        stage = root / 'generated'
        environment = tool_environment(descriptor)
        environment['SWIG_LIB'] = descriptor['swig_library']
        os.environ.update(environment)
        def generate_module(module):
            name = module['name']
            cs, cpp = stage / 'csharp' / name, stage / 'cpp' / name
            cs.mkdir(parents=True)
            cpp.mkdir(parents=True)
            print('SWIG-' + name + '-' + category + '-batch-no-compilation', flush=True)
            run_logged([descriptor['tools']['swig']['path'], '-c++', '-csharp', '-Igenerator/interfaces',
                        '-I' + str(root / 'inputs/interfaces'), '-namespace', config['namespace'],
                        '-dllimport', module['bridge'], '-outdir', str(cs), '-o', str(cpp / (name + '_wrap.cxx')),
                        module['interface']], workspace, environment, root, 'swig-' + name)
            if re.search(r'\bWarning\s+\d+:', (root / ('swig-' + name + '.log')).read_text(encoding='utf-8', errors='replace')):
                raise ValueError(name + ' SWIG emitted unreviewed warnings')
            if opaque_generated_types(cs):
                raise ValueError(name + ' SWIG emitted opaque public types')
        with ThreadPoolExecutor(max_workers=2) as executor:
            list(executor.map(generate_module, modules))
        focused = {'modules': modules, 'members': [row for row in plan['members'] if row['owner'] in names]}
        attribution = generated(focused, stage, root)
        write_json(root / 'generated-members.json', attribution)
        if attribution['status'] != 'generated_members_attributed':
            raise ValueError('Actual native/PInvoke/CSharp attribution incomplete')
        emit_native_plan(stage / 'modules.cmake', plan, discovery)
        state.update(status=generated_status,
                     generated_members=len(focused['members']), generated_forms=len(variants(focused)),
                     attribution={'path': str(root / 'generated-members.json'), 'sha256': sha256(root / 'generated-members.json')})
except BaseException as error:
    state.update(status='failed', error=type(error).__name__ + ': ' + str(error))
    raise
finally:
    state['finished_at'] = now()
    write_json(root / 'checks.json', state)
print({key: state.get(key) for key in ('status', 'new_input_slots', 'input_members', 'denominator', 'SWIG_modules')})
