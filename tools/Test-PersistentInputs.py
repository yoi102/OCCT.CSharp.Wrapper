"""Admit source-qualified persistent projections and generate the OCAF category.

No wrapper/native/managed compiler, runtime loop, or package consumer is started.
"""
from pathlib import Path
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
from occtwrap.persistent_admission import qualify, PROTOCOL_SOURCES
from occtwrap.emit import emit
from occtwrap.member_evidence import generated, variants
from occtwrap.surface import opaque_generated_types
from occtwrap.projects import emit_native_plan

parser = argparse.ArgumentParser(description=__doc__)
for name in ('descriptor', 'base-inputs', 'contract-inputs', 'output'):
    parser.add_argument('--' + name, type=Path, required=True)
parser.add_argument('--emit-only', action='store_true')
args = parser.parse_args()
allowed = resolve_cache_root(workspace)
root = args.output.resolve()
if not workspace.is_relative_to(allowed) or not root.is_relative_to(allowed) or root == allowed:
    raise ValueError('Use a fresh isolated configured cache source/output workspace')
root.mkdir(exist_ok=False)
state = {'status': 'in_progress', 'started_at': now(), 'source_fingerprint': source_inventory(workspace)['fingerprint'],
         'scope': 'Persistent source/owner/linkage input eligibility and OCAF SWIG only',
         'wrapper_syntax_compile': 'not_run', 'native_compile': 'not_run', 'managed_compile': 'not_run',
         'runtime': 'not_run', 'packages': 'not_run'}
write_json(root / 'checks.json', state)
try:
    inputs = args.base_inputs.resolve(strict=True)
    index, discovery = read_json(inputs / 'index.json'), read_json(inputs / 'discovery.json')
    config = cumulative_config(read_json(workspace / 'generator/config/production.json'),
                               read_json(inputs / 'config.json'), read_json(inputs.parent / 'checks.json'))
    config['source_fingerprint'] = state['source_fingerprint']
    descriptor = read_json(args.descriptor)
    lock = read_json(workspace / 'versions/production/win-x64.lock.json')
    if (config['production_toolchain']['fingerprint'] != lock['fingerprint']
            or sha256(Path(descriptor['tools']['swig']['path'])) != lock['identity']['tools']['swig']['sha256']
            or sdk_inventory(Path(descriptor['swig_library'])) != lock['identity']['tools']['swig_library']):
        raise ValueError('Frozen production SWIG/toolchain changed')
    paths = read_json(args.contract_inputs)
    manifest = {'schema_version': 1, 'scope': 'persistent_generation_source_contract',
                'toolchain_fingerprint': lock['fingerprint'],
                'protocol_sources': {name: sha256(workspace / name) for name in PROTOCOL_SOURCES},
                'inputs': {key: {'path': str(Path(value).resolve(strict=True)), 'sha256': sha256(Path(value))}
                           for key, value in paths.items()}}
    manifest_path = root / 'persistent-source-contract.json'
    write_json(manifest_path, manifest)
    config['persistent_template_qualification'] = {'path': str(manifest_path), 'sha256': sha256(manifest_path)}
    print('requalify-public-inheritance-traits-fields-readers-and-native-export-eligibility', flush=True)
    bundle = qualify(workspace, index, discovery, config)
    qualified = bundle['records']
    old = {row['qualified_name']: row for row in index['records']}
    index['records'] = [row for row in index['records'] if row['qualified_name'] not in qualified]
    index['records'] += list(qualified.values())
    write_json(root / 'persistent-qualification.json', bundle['report'])
    print('emit-cumulative-inputs-with-qualified-persistent-Handle-owner-protocol', flush=True)
    plan = emit(workspace, config, discovery, index, root / 'inputs')
    missing = sorted(qualified.keys() - plan['type_owners'].keys())
    if missing:
        raise ValueError('Qualified persistent public Handle subjects were not admitted: ' + ', '.join(missing))
    for name, value in [('index', index), ('config', config), ('discovery', discovery)]:
        write_json(root / 'inputs' / (name + '.json'), value)
    previous = read_json(inputs / 'binding-plan.json')
    before, after = variants(previous), variants(plan)
    lost = sorted(before.keys() - after.keys())
    write_json(root / 'call-identity-comparison.json', {'original_forms': len(before), 'current_forms': len(after),
        'preserved_forms': len(before.keys() & after.keys()), 'lost_forms': lost,
        'new_forms': sorted(after.keys() - before.keys())})
    if lost:
        raise ValueError('Persistent admission lost existing API call IDs')
    if any(old.get(name) != row for name, row in ((r['qualified_name'], r) for r in index['records'])
           if name not in qualified):
        raise ValueError('Persistent admission changed unrelated original native declarations')
    state.update(public_subjects=len(qualified), new_concrete_records=len(qualified.keys() - old.keys()),
                 original_call_forms_preserved=len(before), current_call_forms=len(after),
                 input_members=plan['coverage']['emitted_members'], denominator=plan['coverage']['candidate_public_members'],
                 new_input_slots=plan['coverage']['emitted_members'] - previous['coverage']['emitted_members'],
                 denominator_additions=plan['coverage']['candidate_public_members'] - previous['coverage']['candidate_public_members'],
                 native_linkage_unavailable=len(bundle['report']['linkage']['unavailable_declarations']),
                 status='persistent_inputs_emitted_not_SWIG_generated_or_compiled')
    write_json(root / 'checks.json', state)
    if not args.emit_only:
        module = next(row for row in plan['modules'] if row['name'] == 'OCAF')
        stage = root / 'generated'
        cs, cpp = stage / 'csharp/OCAF', stage / 'cpp/OCAF'
        cs.mkdir(parents=True)
        cpp.mkdir(parents=True)
        environment = tool_environment(descriptor)
        environment['SWIG_LIB'] = descriptor['swig_library']
        os.environ.update(environment)
        print('SWIG-OCAF-category-once-no-native-or-managed-build', flush=True)
        run_logged([descriptor['tools']['swig']['path'], '-c++', '-csharp', '-Igenerator/interfaces',
                    '-I' + str(root / 'inputs/interfaces'), '-namespace', config['namespace'],
                    '-dllimport', module['bridge'], '-outdir', str(cs), '-o', str(cpp / 'OCAF_wrap.cxx'),
                    module['interface']], workspace, environment, root, 'swig-OCAF')
        if re.search(r'\bWarning\s+\d+:', (root / 'swig-OCAF.log').read_text(encoding='utf-8', errors='replace')):
            raise ValueError('OCAF SWIG emitted unreviewed warnings')
        if opaque_generated_types(cs):
            raise ValueError('OCAF SWIG emitted an opaque public type')
        focused = {'modules': [module], 'members': [row for row in plan['members'] if row['owner'] == 'OCAF']}
        attribution = generated(focused, stage, root)
        write_json(root / 'generated-members.json', attribution)
        if attribution['status'] != 'generated_members_attributed':
            raise ValueError('OCAF admitted member action/PInvoke/CSharp attribution is incomplete')
        emit_native_plan(stage / 'modules.cmake', plan, discovery)
        state.update(status='passed_persistent_inputs_and_OCAF_SWIG_only',
                     SWIG_modules=['OCAF'], OCAF_members=len(focused['members']), OCAF_forms=len(variants(focused)),
                     attribution={'path': str(root / 'generated-members.json'), 'sha256': sha256(root / 'generated-members.json')},
                     staged_owner_header={'path': str(stage / 'native-includes/OCCTPersistentOwners.hxx'),
                                          'sha256': sha256(stage / 'native-includes/OCCTPersistentOwners.hxx')})
except BaseException as error:
    state.update(status='failed', error=type(error).__name__ + ': ' + str(error))
    raise
finally:
    state['finished_at'] = now()
    write_json(root / 'checks.json', state)
print({key: state.get(key) for key in ('status', 'public_subjects', 'input_members', 'denominator', 'new_input_slots')})
