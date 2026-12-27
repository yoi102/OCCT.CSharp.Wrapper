"""Prepare the owning native GeomLProp_SLProps alias parser view without SWIG or compilation."""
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
    for name, data in (('index', index), ('config', config), ('discovery', discovery)):
        write_json(root / 'inputs' / (name + '.json'), data)
    previous, forms = variants(old), variants(plan)
    if (previous.keys() != forms.keys() or old['coverage'] != plan['coverage']
            or old['type_owners'] != plan['type_owners'] or old['handle_owners'] != plan['handle_owners']
            or plan['support_type_owners'] != {**old['support_type_owners'], 'GeomLProp_SLProps': 'Geometry'}):
        raise ValueError('Alias parser view changed original slots, forms, denominator or existing owners')
    contract = plan['surface_property_contract']
    if not contract or contract['actions'] != 23 or len(contract['pending']) != 1:
        raise ValueError('Expected two owning constructors and all21 original ordinary methods')
    module = next(row for row in plan['modules'] if row['name'] == 'Geometry')
    text = Path(module['interface']).read_text(encoding='utf-8')
    if ('#include <GeomLProp_SLProps.hxx>' not in text or 'class GeomLProp_SLProps {};' not in text
            or 'new GeomLProp_SLProps(S, U, V, N, Resolution)' not in text
            or 'new GeomLProp_SLProps(S, N, Resolution)' not in text
            or text.count('if (S.IsNull()) throw OCCTBinding::GuardNullObject("Null surface Handle");') != 3
            or 'OCCTBinding::TrackProxy<GeomLProp_SLProps, OCCTBinding::DefaultOwnerPolicy>' not in text
            or 'OCCT_AUTO_CONSTRUCTOR_EXCEPTION(;)' not in text):
        raise ValueError('Actual alias input lacks original constructor, surface invariant or ownership/exception guards')
    for method in contract['methods']:
        if method['kind'] == 'CXXConstructorDecl':
            continue
        call = '$self->' + method['name'] + '(' + ', '.join(parameter['name'] for parameter in method['parameters']) + ')'
        alias_start = text.index('%extend GeomLProp_SLProps {')
        alias_text = text[alias_start:text.index('\n}', alias_start)]
        if alias_text.count(call) != 1:
            raise ValueError('Alias method must call the original native method once: ' + method['signature'])
    state.update(status='passed_surface_property_alias_inputs_only', input_members=plan['coverage']['emitted_members'],
                 denominator=plan['coverage']['candidate_public_members'], forms=len(forms),
                 previous_forms_preserved=len(previous), new_slots=0, new_forms=0, alias_actions=23,
                 contract=contract, concrete_template_AST='not_run',
                 input_hashes={name: sha256(root / 'inputs' / (name + '.json'))
                               for name in ('index', 'discovery', 'config', 'binding-plan')})
    write_json(root / 'consumption-contract.json', contract)
except BaseException as error:
    state.update(status='failed', error=type(error).__name__ + ': ' + str(error))
    raise
finally:
    state['finished_at'] = now()
    write_json(root / 'checks.json', state)
print({name: state.get(name) for name in ('status', 'input_members', 'denominator', 'forms', 'alias_actions')})
