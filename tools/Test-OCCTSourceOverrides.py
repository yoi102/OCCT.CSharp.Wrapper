"""Qualify exact source overlays and CMake source selection, with no compiler."""
from pathlib import Path
import argparse
import sys

workspace=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(workspace/'generator'))
from occtwrap.model import read_json,write_json,sha256
from occtwrap.provenance import now,run_logged,tool_environment,source_inventory
from occtwrap.source_overrides import prepare,verify_application,identity
from occtwrap.source_batches import cumulative_config
from occtwrap.emit import emit
from occtwrap.member_evidence import variants
from occtwrap.projects import emit_native_plan

parser=argparse.ArgumentParser(description=__doc__)
for name in ('descriptor','source-root','base-inputs','output'):parser.add_argument('--'+name,type=Path,required=True)
parser.add_argument('--replay-configured',type=Path,help='Verify unchanged earlier CMake fixture evidence, without configuring it again')
parser.add_argument('--fixtures-only',action='store_true',help='Only source/CMake fixtures; let the API category runner emit inputs once')
args=parser.parse_args()
allowed=Path('G:/proCache/OCCT.CSharp.Wrapper').resolve(strict=True)
output=args.output.resolve()
if not workspace.is_relative_to(allowed) or not output.is_relative_to(allowed):
    raise ValueError('Use isolated G-drive source/output paths')
output.mkdir(parents=True,exist_ok=False)
state={'status':'in_progress','started_at':now(),'source_fingerprint':source_inventory(workspace)['fingerprint'],
       'scope':'Frozen source overlay and actual CMake source selection fixture only',
       'upstream_full_configure':'not_run','SWIG':'not_run','native_compile':'not_run','managed_compile':'not_run','runtime':'not_run'}
write_json(output/'checks.json',state)
try:
    config=read_json(workspace/'generator/config/production.json')
    descriptor=read_json(args.descriptor)
    lock=read_json(workspace/'versions/production/win-x64.lock.json')
    for tool in ('cmake','ninja'):
        if sha256(Path(descriptor['tools'][tool]['path']))!=lock['identity']['tools'][tool]['sha256']:
            raise ValueError('Frozen CMake/Ninja tool identity changed')
    environment=tool_environment(descriptor)
    cases=[]
    for case in ('selected','duplicate','not-configured'):
        replay=args.replay_configured/case if args.replay_configured else None
        replayed=bool(replay and (replay/'cmake-configure.command.json').is_file())
        if replayed:
            root=replay.resolve(strict=True)
            if not root.is_relative_to(allowed):raise ValueError('CMake replay must stay in the G-drive evidence root')
            prepared=read_json(root/'overlay/source-overrides.json')
            current=identity(workspace,config)
            if any(prepared[k]!=current[k] for k in ('manifest_sha256','fingerprint','replacements')):
                raise ValueError('CMake replay source contract changed')
            if sha256(Path(prepared['hook']))!=prepared['hook_sha256']:raise ValueError('CMake replay hook changed')
            for row in prepared['records']:
                if (Path(row['original']).resolve()!= (args.source_root/row['source']).resolve()
                        or sha256(Path(row['original']))!=row['source_sha256']
                        or sha256(Path(row['replacement']))!=row['result_sha256']):
                    raise ValueError('CMake replay original/overlay source changed')
        else:
            root=output/case;root.mkdir()
            prepared=prepare(workspace,config,args.source_root,root/'overlay')
        fixture=root/'fixture'
        if not replayed:fixture.mkdir()
        source_paths=[row['original'].replace('\\','/') for row in prepared['records']]
        if case=='duplicate':source_paths.append(source_paths[0])
        lines=['cmake_minimum_required(VERSION 3.24)','project(SourceOverlaySelection NONE)']
        if case!='not-configured':
            lines += ['add_custom_target(TKXSBase SOURCES '+' '.join('"'+p+'"' for p in source_paths)+')',
                      'file(GENERATE OUTPUT "'+(root/'selected-sources.txt').as_posix()+'" CONTENT "$<TARGET_PROPERTY:TKXSBase,SOURCES>")']
        fixture_text='\n'.join(lines)+'\n'
        if replayed:
            if (fixture/'CMakeLists.txt').read_text(encoding='utf-8')!=fixture_text:
                raise ValueError('CMake replay fixture source changed')
        else:(fixture/'CMakeLists.txt').write_text(fixture_text,encoding='utf-8')
        command=[descriptor['tools']['cmake']['path'],'-S',str(fixture),'-B',str(root/'configure'),'-G','Ninja',
                 '-DCMAKE_MAKE_PROGRAM='+descriptor['tools']['ninja']['path'],
                 '-DCMAKE_PROJECT_TOP_LEVEL_INCLUDES='+prepared['hook']]
        rejected=False
        try:
            if replayed:
                observed=read_json(root/'cmake-configure.command.json')
                if observed['command']!=command:raise ValueError('CMake replay command changed')
                if observed['exit_code']!=0:raise RuntimeError('Recorded CMake rejection')
            else:run_logged(command,workspace,environment,root,'cmake-configure')
        except RuntimeError:
            if case!='duplicate':raise
            diagnostic=' '.join((root/'cmake-configure.log').read_text(encoding='utf-8').split())
            if 'expected exactly one original source' not in diagnostic:
                raise ValueError('CMake failed for an unexpected reason')
            rejected=True
        if case=='duplicate':
            if not rejected:raise ValueError('Ambiguous original source was not rejected by actual CMake')
            cases.append({'case':case,'status':'expected_CMake_rejection','native_compile':'not_run','replayed':replayed,
                          'command_evidence':str(root/'cmake-configure.command.json')})
            continue
        if case=='not-configured':
            try:verify_application(prepared,config)
            except ValueError as error:
                if 'Required OCCT source replacement was not selected' not in str(error):raise
            else:raise ValueError('Missing required configured target was not rejected')
            application=verify_application(prepared,{**config,'modules':[]})
            cases.append({'case':case,'status':'required_target_rejected_optional_target_recorded','application':application})
            continue
        application=verify_application(prepared,config)
        actual=(root/'selected-sources.txt').read_text(encoding='utf-8').split(';')
        expected=[row['replacement'].replace('\\','/') for row in prepared['records']]
        if sorted(actual)!=sorted(expected):raise ValueError('Actual CMake target does not contain exactly the overlay units')
        cases.append({'case':case,'status':'actual_CMake_sources_selected','application':application,
                      'selected_sources':actual,'prepared':str(root/'overlay/source-overrides.json'),'replayed':replayed,
                      'command_evidence':str(root/'cmake-configure.command.json')})
    state.update(status='passed_source_overlay_and_CMake_fixture_only',cases=cases,
                 source_override_fingerprint=identity(workspace,config)['fingerprint'],
                 official_source_files_unchanged=True,compilers_invoked=0)
    write_json(output/'checks.json',state)
    if not args.fixtures_only:
        inputs=args.base_inputs.resolve(strict=True)
        config=cumulative_config(config,read_json(inputs/'config.json'),read_json(inputs.parent/'checks.json'))
        config['source_fingerprint']=state['source_fingerprint']
        index,discovery=read_json(inputs/'index.json'),read_json(inputs/'discovery.json')
        previous=read_json(inputs/'binding-plan.json')
        plan=emit(workspace,config,discovery,index,output/'inputs')
        if (variants(plan).keys()!=variants(previous).keys()
                or {r['member_id'] for r in plan['members']}!={r['member_id'] for r in previous['members']}
                or plan['coverage']['candidate_public_members']!=previous['coverage']['candidate_public_members']
                or plan['abi_inputs'].get('occt_source_override_fingerprint')!=state['source_override_fingerprint']):
            raise ValueError('Source override changed unrelated API forms, coverage or required ABI identity')
        for name,value in [('index',index),('discovery',discovery),('config',config)]:write_json(output/'inputs'/(name+'.json'),value)
        emit_native_plan(output/'native-plan/modules.cmake',plan,discovery)
        state.update(status='passed_source_overlay_CMake_and_inputs_only',input_members=plan['coverage']['emitted_members'],
                     denominator=plan['coverage']['candidate_public_members'],forms=len(variants(plan)),
                     all_previous_forms_preserved=True,abi_fingerprint=plan['abi_fingerprint'])
except BaseException as error:
    state.update(status='failed',error=type(error).__name__+': '+str(error))
    raise
finally:
    state['finished_at']=now();write_json(output/'checks.json',state)
print(state['status'])
