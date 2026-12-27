"""Prepare the Foundation helper for the loaded original OCCT complete-version export."""
from pathlib import Path
import argparse
import sys

workspace = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(workspace / 'generator'))
from occtwrap.model import read_json, write_json, sha256
from occtwrap.workspace_config import resolve_cache_root
from occtwrap.provenance import now, source_inventory
from occtwrap.source_batches import cumulative_config
from occtwrap.member_evidence import variants
from occtwrap.emit import emit

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--base-inputs', type=Path, required=True)
parser.add_argument('--output', type=Path, required=True)
args = parser.parse_args()
allowed = resolve_cache_root(workspace)
root = args.output.resolve()
if not workspace.is_relative_to(allowed) or not root.is_relative_to(allowed) or root == allowed:
    raise ValueError('Use an isolated configured cache source/output workspace')
root.mkdir(parents=True, exist_ok=False)
state = dict(status='in_progress', started_at=now(), source_workspace=str(workspace),
             source_fingerprint=source_inventory(workspace)['fingerprint'], Clang_invocations=0,
             SWIG='not_run', wrapper_syntax_compile='not_run', native_compile='not_run',
             managed_compile='not_run', unit_tests='not_run', runtime='not_run', packages='not_run')
write_json(root / 'checks.json', state)
try:
    base = args.base_inputs.resolve(strict=True)
    index, discovery, old, prior = [read_json(base / (name + '.json'))
        for name in ('index', 'discovery', 'binding-plan', 'config')]
    config = cumulative_config(read_json(workspace / 'generator/config/production.json'), prior,
                               read_json(base.parent / 'checks.json'))
    config['source_fingerprint'] = state['source_fingerprint']
    plan = emit(workspace, config, discovery, index, root / 'inputs')
    # Compare the same serialized representation on both sides. Existing
    # default-argument maps use integer keys that JSON stores as strings.
    plan = read_json(root / 'inputs/binding-plan.json')
    for name, data in (('index', index), ('config', config), ('discovery', discovery)):
        write_json(root / 'inputs' / (name + '.json'), data)
    previous, forms = variants(old), variants(plan)
    if previous.keys() != forms.keys() or old['coverage'] != plan['coverage']:
        raise ValueError('Version helper changed original public slots/forms or denominator')
    for key in ('members', 'handle_owners', 'type_owners', 'support_type_owners', 'surface_property_contract',
                'exact_native_type_contract', 'call_borrowed_transient_contracts'):
        if old[key] != plan[key]:
            raise ValueError('Version helper changed a prior member/ownership/source contract: ' + key)
    changed = []
    old_modules = {row['name']: row for row in old['modules']}
    for module in plan['modules']:
        before = Path(old_modules[module['name']]['interface']).read_text(encoding='utf-8').replace(old['abi_fingerprint'], '<ABI>')
        after = Path(module['interface']).read_text(encoding='utf-8').replace(plan['abi_fingerprint'], '<ABI>')
        if before != after:
            changed.append(module['name'])
        if module['name'] == 'Foundation':
            if (after.count('std::string OcctVersion() {') != 1
                    or after.count('const char* version = ::OCCT_Version_String_Complete();') != 1
                    or '#include <Standard_VersionInfo.hxx>' not in after
                    or 'return std::string(version);' not in after):
                raise ValueError('Actual version input lacks original export call and independent string copy')
        elif 'std::string OcctVersion() {' in after:
            raise ValueError('Runtime version helper must have a unique Foundation owner')
    if changed != ['Foundation'] or not plan['runtime_version_contract']:
        raise ValueError('Runtime version helper changed unrelated module inputs')
    state.update(status='passed_native_version_inputs_only', input_members=plan['coverage']['emitted_members'],
                 denominator=plan['coverage']['candidate_public_members'], forms=len(forms),
                 previous_forms_preserved=len(previous), new_slots=0, new_forms=0, auxiliary_actions=1,
                 contract=plan['runtime_version_contract'], affected_input_modules=changed,
                 input_hashes={name: sha256(root / 'inputs' / (name + '.json'))
                               for name in ('index', 'discovery', 'config', 'binding-plan')})
    write_json(root / 'consumption-contract.json', state['contract'])
except BaseException as error:
    state.update(status='failed', error=type(error).__name__ + ': ' + str(error))
    raise
finally:
    state['finished_at'] = now()
    write_json(root / 'checks.json', state)
print({name: state.get(name) for name in ('status', 'input_members', 'denominator', 'forms', 'auxiliary_actions')})
