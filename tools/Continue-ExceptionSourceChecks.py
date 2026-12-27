"""Finish source checks without repeating an unchanged exception-family SWIG run."""
from pathlib import Path
import argparse
import os
import shutil
import sys

workspace = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(workspace/'generator'))
from occtwrap.model import read_json, write_json, sha256
from occtwrap.workspace_config import resolve_cache_root
from occtwrap.provenance import now, source_inventory, tool_environment, sdk_inventory, run_logged, inventory
from occtwrap.member_evidence import generated
from occtwrap.exception_diagnostics import review

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--descriptor', type=Path, required=True)
parser.add_argument('--qualification', type=Path, required=True)
parser.add_argument('--output', type=Path, required=True)
args = parser.parse_args()
allowed = resolve_cache_root(workspace)
root, prior = args.output.resolve(), args.qualification.resolve(strict=True)
if not workspace.is_relative_to(allowed) or not root.is_relative_to(allowed) or root == allowed or not prior.is_relative_to(allowed):
    raise ValueError('Use an isolated configured cache source and fresh output directory')
root.mkdir(exist_ok=False)
state = {'status': 'in_progress', 'started_at': now(), 'source_fingerprint': source_inventory(workspace)['fingerprint'],
         'scope': 'Unchanged focused SWIG evidence, reviewed upstream deprecation and remaining source-only syntax checks',
         'native_compile': 'not_run', 'managed_compile': 'not_run', 'runtime': 'not_run', 'packages': 'not_run'}
write_json(root/'checks.json', state)
try:
    old = read_json(prior/'checks.json')
    cstring_batch = old.get('exception_cstring_getters') == 116
    expected_error = ('ValueError: Unreviewed exception source diagnostic or changed upstream declaration' if cstring_batch else
                      'ValueError: Unreviewed source syntax diagnostic in syntax-DataExchange')
    if old.get('status') != 'failed' or old.get('error') != expected_error:
        raise ValueError('Continuation requires the exact retained diagnostic-only failure')
    previous = Path(read_json(prior/'syntax-core.command.json')['working_directory'])
    snapshot = read_json(previous.parent/'source-inputs.json')
    if snapshot['fingerprint'] != old['source_fingerprint'] or source_inventory(previous) != snapshot:
        raise ValueError('Original generation source snapshot changed')
    rows = [row for row in snapshot['files'] if row['path'].startswith(('generator/', 'native/', 'versions/'))
            and row['path'] != 'generator/occtwrap/exception_diagnostics.py']
    for row in rows:
        if sha256(workspace/row['path']) != row['sha256']:
            raise ValueError('Existing generation or native input changed: '+row['path'])
    # The added diagnostic classifier is not used by emit and changes no .i or native code.
    descriptor = read_json(args.descriptor)
    lock = read_json(workspace/'versions/production/win-x64.lock.json')
    for name in ('clang', 'swig'):
        if sha256(Path(descriptor['tools'][name]['path'])) != lock['identity']['tools'][name]['sha256']:
            raise ValueError('Frozen generation tool changed')
    if sdk_inventory(Path(descriptor['swig_library'])) != lock['identity']['tools']['swig_library']:
        raise ValueError('Frozen SWIG library changed')
    environment = tool_environment(descriptor)
    os.environ.update(environment)
    discovery, index = read_json(prior/'inputs/discovery.json'), read_json(prior/'inputs/index.json')
    plan = read_json(prior/'inputs/binding-plan.json')
    members = [row for row in plan['members'] if row.get('exception_storage_guard')]
    stage = prior/'generated'
    modules = [{'name': path.name, 'bridge': 'ExceptionSupportProbe.'+path.name+'.Native'} for path in sorted((stage/'cpp').iterdir())]
    focused_plan = {'members': members, 'modules': modules}
    attribution = generated(focused_plan, stage, root)
    previous_attribution = read_json(prior/'generated-members.json')
    attribution['members'].sort(key=lambda row: row['binding_id'])
    previous_attribution['members'].sort(key=lambda row: row['binding_id'])
    if attribution != previous_attribution or attribution['status'] != 'generated_members_attributed':
        raise ValueError('Original whole-family action/PInvoke/CSharp attribution changed')
    checks, diagnostics = [], []
    sources = [('syntax-core', previous/'native/common/BindingExceptionStorage.cxx')]
    sources += [('syntax-'+m['name'], stage/'cpp'/m['name']/(m['name']+'_wrap.cxx')) for m in modules]
    for label, source in sources:
        old_command = prior/(label+'.command.json')
        if old_command.is_file():
            command = read_json(old_command)
            if command['exit_code'] != 0 or Path(command['command'][-1]).resolve() != source.resolve():
                raise ValueError('A failed/different compiler command cannot be reused: '+label)
            log, evidence = prior/(label+'.log'), old_command
        else:
            flags = [*index['toolkit_flags']['TKernel'], '-I'+str(workspace/'native/common'), '-fsyntax-only', '-fno-color-diagnostics']
            if label in ('syntax-core', 'syntax-Foundation'): flags.append('-DOCCT_WRAPPER_FOUNDATION_EXPORTS')
            run_logged([descriptor['tools']['clang']['path'], *flags, str(source)], workspace, environment, root, label)
            log, evidence = root/(label+'.log'), root/(label+'.command.json')
        diagnostics += [{'check': label, **row} for row in review(log.read_text(encoding='utf-8', errors='replace'), discovery)]
        checks.append({'check': label, 'command': str(evidence), 'command_sha256': sha256(evidence), 'log': str(log), 'log_sha256': sha256(log)})
    for row in plan['exception_storage_contracts']:
        name = row['type']
        text = (stage/'csharp'/row['module']/(name+'.cs')).read_text(encoding='utf-8')
        if 'internal '+name+'(global::System.IntPtr' not in text or 'ObjectDisposedException' not in text or 'SWIGPendingException' not in text:
            raise ValueError('Missing internal pointer/disposal/pending source protection: '+name)
    if cstring_batch:
        import re
        if len(plan.get('exception_cstring_contracts', [])) != 116:
            raise ValueError('Original exception string input category is incomplete')
        for row in plan['exception_cstring_contracts']:
            name, getter = row['type'], row['signature'].split('::')[-1].split('(')[0]
            text = (stage/'csharp'/plan['type_owners'][name]/(name+'.cs')).read_text(encoding='utf-8')
            if not re.search(r'public (?:new )?string '+re.escape(getter)+r'\(', text):
                raise ValueError('Exception getter has no public CSharp string result: '+row['signature'])
    write_json(root/'generated-members.json', attribution)
    write_json(root/'reused-source-inventory.json', {'source_workspace': str(previous), 'verified_existing_generation_inputs': rows,
        'generated_sources': inventory(stage), 'interfaces': inventory(prior/'interfaces'),
        'diagnostic_classifier_change_only': {'path': 'generator/occtwrap/exception_diagnostics.py',
            'previous_sha256': sha256(previous/'generator/occtwrap/exception_diagnostics.py'),
            'current_sha256': sha256(workspace/'generator/occtwrap/exception_diagnostics.py'),
            'effect': 'classify retained original warning; no generation rule or native code change'}})
    shutil.copytree(prior/'inputs', root/'inputs')
    state.update({key: value for key, value in old.items() if key in ('exception_types','original_record_count','external_OCCT_denominator_addition',
        'added_original_members','guarded_original_members','input_members','denominator','support_bundle','exception_cstring_getters','literal_bundle')})
    state.update(status='passed_exception_cstring_inputs_and_focused_SWIG_only' if cstring_batch else 'passed_exception_support_inputs_and_focused_SWIG_only', focused_modules=len(modules),
        focused_swig='passed_reused_unchanged_generation', generation_source_workspace=str(previous),
        generation_source_fingerprint=old['source_fingerprint'], syntax_only='passed_with_reviewed_upstream_diagnostics',
        reviewed_diagnostics=diagnostics, syntax_checks=checks, cumulative_SWIG='not_run',
        retained_failure={'path': str(prior/'checks.json'), 'sha256': sha256(prior/'checks.json')},
        attribution={'path': str(root/'generated-members.json'), 'sha256': sha256(root/'generated-members.json')})
except BaseException as error:
    state.update(status='failed', error=type(error).__name__+': '+str(error))
    raise
finally:
    state['finished_at'] = now()
    write_json(root/'checks.json', state)
