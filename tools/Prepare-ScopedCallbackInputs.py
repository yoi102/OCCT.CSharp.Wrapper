"""Prepare cumulative scoped virtual callback inputs; no SWIG/build/test invocation."""
from pathlib import Path
import argparse
import sys

workspace = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(workspace / 'generator'))
from occtwrap.model import read_json, write_json, sha256
from occtwrap.workspace_config import resolve_cache_root
from occtwrap.provenance import now, source_inventory
from occtwrap.source_batches import cumulative_config
from occtwrap.emit import emit
from occtwrap.member_evidence import variants

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--base-inputs', type=Path, required=True)
parser.add_argument('--output', type=Path, required=True)
args = parser.parse_args()
allowed = resolve_cache_root(workspace)
root = args.output.resolve()
if not workspace.is_relative_to(allowed) or not root.is_relative_to(allowed) or root == allowed:
    raise ValueError('Use an isolated configured cache source/output workspace')
root.mkdir(parents=True, exist_ok=False)
state = {'status': 'in_progress', 'started_at': now(), 'source_workspace': str(workspace),
         'source_fingerprint': source_inventory(workspace)['fingerprint'],
         'scope': 'cumulative scoped native Compute callbacks and protected state inputs',
         'Clang_invocations': 0, 'SWIG': 'not_run', 'wrapper_syntax_compile': 'not_run', 'native_compile': 'not_run',
         'managed_compile': 'not_run', 'unit_tests': 'not_run', 'runtime': 'not_run', 'packages': 'not_run'}
write_json(root / 'checks.json', state)
try:
    base = args.base_inputs.resolve(strict=True)
    index, discovery, old, prior_config = [read_json(base / (name + '.json'))
        for name in ('index', 'discovery', 'binding-plan', 'config')]
    config = cumulative_config(read_json(workspace / 'generator/config/production.json'), prior_config,
                               read_json(base.parent / 'checks.json'))
    config['source_fingerprint'] = state['source_fingerprint']
    plan = emit(workspace, config, discovery, index, root / 'inputs')
    for name, data in (('index', index), ('config', config), ('discovery', discovery)):
        write_json(root / 'inputs' / (name + '.json'), data)
    previous, forms = variants(old), variants(plan)
    if (previous.keys() != forms.keys() or
            {r['member_id'] for r in old['members']} != {r['member_id'] for r in plan['members']} or
            old['coverage']['candidate_public_members'] != plan['coverage']['candidate_public_members']):
        raise ValueError('Callback transport changed original native slots, call forms or denominator')
    contracts = plan['scoped_callback_contracts']
    if len(contracts) != 3:
        raise ValueError('All three qualified ShapeUpgrade callback families are required')
    support = plan['scoped_callback_support']
    for row in [*support['native_headers'], *support['managed_sources']]:
        if sha256(Path(row['path'])) != row['sha256']:
            raise ValueError('Scoped callback payload changed after qualification')
    write_json(root / 'managed-contract.json', plan['scoped_callback_managed_contract'])
    write_json(root / 'exception-origin-contract.json', plan['native_exception_origin_contract'])
    old_modules = {row['name']: row for row in old['modules']}
    def text(path):
        return '\n'.join(line for line in Path(path).read_text(encoding='utf-8').splitlines()
                         if 'OcctWrapperAbiFingerprint()' not in line)
    state.update(status='passed_scoped_callback_inputs_only',
                 input_members=plan['coverage']['emitted_members'], denominator=plan['coverage']['candidate_public_members'],
                 new_native_slots=0, forms=len(forms), previous_forms_preserved=len(previous), new_forms=0,
                 scoped_callback_contracts=contracts, support=support,
                 scoped_callback_managed_contract=plan['scoped_callback_managed_contract'],
                 native_exception_origin_contract=plan['native_exception_origin_contract'],
                 affected_modules=[row['name'] for row in plan['modules']
                                   if text(row['interface']) != text(old_modules[row['name']]['interface'])],
                 input_hashes={name: sha256(root / 'inputs' / (name + '.json'))
                               for name in ('binding-plan', 'config', 'discovery', 'index')})
except BaseException as error:
    state.update(status='failed', error=type(error).__name__ + ': ' + str(error))
    raise
finally:
    state['finished_at'] = now()
    write_json(root / 'checks.json', state)
print({name: state.get(name) for name in ('status', 'input_members', 'denominator', 'new_forms', 'affected_modules')})
