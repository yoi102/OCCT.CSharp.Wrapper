from pathlib import Path
from types import SimpleNamespace
import argparse, os, re, shutil, sys, traceback

parser = argparse.ArgumentParser(description='Qualify nested values/Handles, fixed-array fields, actual AIS options and BOPAlgo parameters; not full production or NuGet acceptance.')
parser.add_argument('--descriptor', type=Path, required=True)
parser.add_argument('--sdk-run', type=Path, required=True, help='Self-contained successful upstream SDK production run with original inventory/config/discovery')
parser.add_argument('--output', type=Path, required=True, help='New result directory on G:/proCache')
args = parser.parse_args()
workspace = Path(__file__).resolve().parents[1]
if not workspace.is_relative_to(Path('G:/proCache').resolve()) or not args.output.resolve().is_relative_to(Path('G:/proCache').resolve()):
    raise ValueError('Run this test from a New-LocalWorkspace.py G-drive snapshot and write results on G:/proCache.')
sys.path.insert(0,str(workspace / 'generator'))
from occtwrap.model import Header, read_json, write_json, sha256
from occtwrap.clang_index import compiler_flags, index_batch, probe_traits, probe_enum_storage
from occtwrap.field_traits import probe_fields
from occtwrap.linkage import verify_linkage
from occtwrap.emit import emit
from occtwrap.__main__ import generate
from occtwrap.provenance import tool_environment, run_logged, now, inventory
from occtwrap.binary import inspect, WINDOWS_SYSTEM, WINDOWS_CRT
from occtwrap.member_evidence import native, managed, runtime

root = args.output.resolve()
root.mkdir(exist_ok=False)
sdk_run = args.sdk_run.resolve(strict=True)
origin = sdk_run.parents[2]
original_config = read_json(sdk_run / 'production-config.json')
install = origin / original_config['install_root']
sdk_inventory = read_json(sdk_run / 'occt-install-inventory.json')
assert sdk_inventory['status'] == 'built_installed_and_inventory_captured'
assert inventory(install) == sdk_inventory['inventory']
assert read_json(workspace.parent / 'workspace.json')['status'] == 'prepared'
descriptor = read_json(args.descriptor.resolve(strict=True))
assert descriptor['rid'] == 'win-x64'
environment = tool_environment(descriptor)
for variable,folder in [('TMP','temp'),('TEMP','temp'),('DOTNET_CLI_HOME','dotnet-home'),('NUGET_PACKAGES','nuget-cache')]:
    (root / folder).mkdir(exist_ok=True)
    environment[variable] = str(root / folder)
tools = {name:Path(row['path']).as_posix() for name,row in descriptor['tools'].items()}
state = {'status':'started','started_at':now(),'commands':[],
    'source_fingerprint':read_json(workspace.parent / 'workspace.json')['source_fingerprint'],
    'sdk_inventory':str(sdk_run / 'occt-install-inventory.json'), 'sdk_inventory_sha256':sha256(sdk_run / 'occt-install-inventory.json'),
    'descriptor_sha256':sha256(args.descriptor),
    'scope':'Actual Clang-indexed nested value/Handle and fixed-array fixture, two AIS option types and BOPAlgo periodicity parameters through production emit/SWIG/native/managed/IL/runtime; not full public API or package consumption.'}

def run(command,label):
    print(label,flush=True)
    state['commands'].append(run_logged(command,workspace,environment,root,label))
    write_json(root / 'checks.json',state)

try:
    os.environ.clear(); os.environ.update(environment); os.chdir(workspace)
    directory = workspace / 'tests/NestedRecordFixture'
    headers = [Header(str(directory / name),name,'TKernel' if name == 'Fixture.hxx' else 'TKGeomBase','NestedFixture',
                      'Foundation' if name == 'Fixture.hxx' else 'Geometry',sha256(directory / name)) for name in ('Fixture.hxx','Consumer.hxx')]
    discovery = read_json(sdk_run / 'production-build.json')
    assert discovery['status'] in ('started','in_progress','failed','generated','built','packed')
    # Upstream SDK completion is independent of the enclosing wrapper run.
    # An active index/generation stage is allowed only after actual successful
    # upstream build/install receipts and the full verified SDK inventory.
    for stage in ('occt-build', 'occt-install'):
        receipt = read_json(sdk_run / (stage + '.command.json'))
        assert receipt['exit_code'] == 0
        assert Path(receipt['log']).is_file()
    discovery = read_json(origin / original_config['install_root'].rsplit('/',1)[0] / 'bindings/discovery.json')
    for name in ('Standard_Transient.hxx','AIS_Manipulator.hxx','BOPAlgo_MakePeriodic.hxx'):
        header = Header(**next(row for row in discovery['headers'] if row['include'] == name))
        header.module = 'Foundation' if name == 'Standard_Transient.hxx' else 'Geometry'
        assert sha256(install / 'include/opencascade' / name) == header.sha256
        headers.append(header)
    by_path = {str(Path(h.path).resolve()):h for h in headers}
    by_path.update({str((install / 'include/opencascade' / h.include).resolve()):h for h in headers[2:]})
    flags = compiler_flags(origin / original_config['compile_commands'],install,True,'TKV3d') + ['-I'+str(directory)]
    print('actual-clang-index',flush=True)
    fragment = index_batch(headers,by_path,tools['clang'],flags,root / 'index')
    selected_names = {'Standard_Transient','NestedFixture::Outer::Value','NestedFixture::Outer::Level::Value',
        'NestedFixture::Outer::Borrowed','NestedFixture::Outer::Node','NestedFixture::Other::Value',
        'NestedFixture::Consumer','NestedFixture::Consumer::Derived',
        'AIS_Manipulator::OptionsForAttach','AIS_Manipulator::BehaviorOnTransform'}
    selected_names.add('BOPAlgo_MakePeriodic::PeriodicityParams')
    selected_names.add('NestedFixture::FaultValue')
    records = {row['qualified_name']:row for row in fragment['records'] if row['qualified_name'] in selected_names}
    assert records.keys() == selected_names
    traits = probe_traits(records,tools['clang'],flags,root / 'index')
    fields = probe_fields(records,tools['clang'],flags,root / 'index')
    enums = {row['name']:row for row in fragment['enums']}
    assert 'NestedFixture::Outer::Value::Mode' in enums
    probe_enum_storage(enums,tools['clang'],flags,root / 'index')
    verify_linkage(install,'win-x64',{'TKernel':'Foundation','TKMath':'Foundation','TKV3d':'Geometry'},records,{},root / 'index')
    index = {'status':'indexed_not_generated_or_compiled','records':list(records.values()),'aliases':fragment['aliases'],'enums':list(enums.values()),'scopes':[],
        'scope':state['scope'],'type_traits':traits,'field_traits':fields,'source_headers':[h.__dict__ for h in headers]}
    write_json(root / 'index/index.json',index)
    config = read_json(workspace / 'generator/config/production.json')
    config['concrete_template_types'] = []; config['concrete_template_member_types'] = []  # This diagnostic uses its own bounded declaration index.
    config.pop('required_surface')
    config['type_owner_overrides'] = {}
    config['source_fingerprint'] = read_json(workspace.parent / 'workspace.json')['source_fingerprint']
    config['modules'] = [m for m in config['modules'] if m['name'] in ('Foundation','Geometry','All')]
    next(m for m in config['modules'] if m['name'] == 'All')['depends_on'] = ['Foundation','Geometry']
    discovery = {'modules':config['modules'],'headers':[h.__dict__ for h in headers]}
    plan = emit(workspace,config,discovery,index,root / 'bindings')
    assert 'NestedFixture::Outer::Borrowed' not in plan['type_owners']
    assert 'NestedFixture::Outer::Borrowed' in plan['static_class_owners']
    assert selected_names - {'NestedFixture::Outer::Borrowed'} <= plan['type_owners'].keys()
    print('SWIG',flush=True)
    generate(workspace,root / 'bindings',config,discovery,plan,SimpleNamespace(swig=tools['swig'],swig_lib=descriptor['swig_library'],
        swig_jobs=1,diagnostic_swig_xml=False,publish='generated/production'))
    assert not list((workspace / 'generated/production/csharp').glob('**/OCCTNested_*.cs')), 'Internal native alias leaked into public managed types'
    run([tools['cmake'],'-S',str(workspace),'-B',str(root / 'native'),'-G','Ninja','-DCMAKE_BUILD_TYPE=Release',
        '-DOpenCASCADE_DIR='+(install / 'lib/cmake/opencascade').as_posix(),'-DCMAKE_PREFIX_PATH='+install.as_posix(),
        '-DCMAKE_FIND_USE_PACKAGE_REGISTRY=OFF','-DCMAKE_FIND_USE_SYSTEM_PACKAGE_REGISTRY=OFF',
        '-DWRAPPER_PROFILE=Production','-DWRAPPER_GENERATED_ROOT='+(workspace / 'generated/production').as_posix(),
        '-DCMAKE_CXX_FLAGS=/I'+directory.as_posix(),*original_config['occt_feature_inputs']['native_cmake_options'],
        *['-D'+var+'='+tools[key] for var,key in [('CMAKE_MAKE_PROGRAM','ninja'),('CMAKE_CXX_COMPILER','cxx'),('CMAKE_LINKER','linker'),('CMAKE_RC_COMPILER','rc'),('CMAKE_MT','mt')]]], 'native-configure')
    run([tools['cmake'],'--build',str(root / 'native'),'--parallel','1'],'native-build')
    source = read_json(root / 'bindings/generated-members.json')
    nr = native(plan,source,{m['name']:root / 'native/bin' / (m['bridge']+'.dll') for m in plan['modules']},'win-x64')
    assert nr['status'] == 'native_members_attributed'
    write_json(root / 'native-members.json',nr)
    run([tools['dotnet'],'build','managed/OCCT.Wrapper.Geometry/OCCT.Wrapper.Geometry.csproj','-c','Release','--nologo',
        '-p:WrapperProfile=Production','-p:WrapperGeneratedRoot='+str(workspace / 'generated/production'),
        '-p:WrapperArtifactsRoot='+str(root / 'managed'),'-p:UseSharedCompilation=false','-nr:false'],'managed-build')
    run([tools['dotnet'],'build','tests/NestedRecordFixture/NestedRecordFixture.csproj','-c','Release','--nologo',
        '-p:NestedArtifactsRoot='+str(root / 'managed'),'-p:WrapperArtifactsRoot='+str(root / 'consumer'),
        '-p:UseSharedCompilation=false','-nr:false'],'consumer-build')
    app = root / 'consumer/NestedRecordFixture/bin/Release/net10.0'
    binaries = {p.name.casefold():p for p in (root / 'native/bin').glob('*.dll')}
    binaries.update({p.name.casefold():p for p in (install / 'bin').glob('*.dll')})
    for dependency in original_config['occt_feature_inputs']['dependencies']:
        for asset in dependency['native_assets']:
            p = Path(dependency['install_root']) / asset['path']
            assert sha256(p) == next(row['sha256'] for row in dependency['inventory']['files'] if row['path'] == asset['path'])
            assert p.name.casefold() not in binaries
            binaries[p.name.casefold()] = p
    pending,copied,system = ['occt.wrapper.foundation.native.dll','occt.wrapper.geometry.native.dll'],{},set()
    while pending:
        name = pending.pop()
        if name in copied: continue
        p = binaries[name]
        metadata = inspect(p)
        assert metadata['architecture'] == 'x64'
        shutil.copyfile(p,app / p.name)
        copied[name] = {'file':p.name,'source':str(p),'sha256':sha256(p),'dependencies':metadata['dependencies']}
        for dependency in metadata['dependencies']:
            key = dependency.casefold()
            if key in binaries: pending.append(key)
            elif key in WINDOWS_SYSTEM | WINDOWS_CRT or re.fullmatch(r'(?:api|ext)-ms-[a-z0-9-]+\.dll',key): system.add(key)
            else: raise ValueError('Unowned native dependency: '+p.name+' -> '+dependency)
    write_json(root / 'deployment.json',{'files':list(copied.values()),'system_prerequisites':sorted(system)})
    run([tools['dotnet'],str(app / 'NestedRecordFixture.dll'),str(root / 'runtime.json'),str(root / 'loaded.json'),plan['abi_fingerprint']],'runtime')
    loaded = read_json(root / 'loaded.json')
    for row in loaded['modules']:
        assert row['sha256'] == copied[row['file'].casefold()]['sha256']
        assert Path(row['path']).resolve() == (app / row['file']).resolve()
    run([tools['dotnet'],'build','tools/ManagedContract/ManagedContract.csproj','-c','Release','--nologo',
        '-p:WrapperArtifactsRoot='+str(root / 'contract'),'-p:UseSharedCompilation=false','-nr:false'],'metadata-build')
    assemblies = {'OCCT.Wrapper.'+m['name']:app / ('OCCT.Wrapper.'+m['name']+'.dll') for m in plan['modules']}
    run([tools['dotnet'],str(root / 'contract/ManagedContract/bin/Release/net10.0/ManagedContract.dll'),str(root / 'managed-contract.json'),*[str(p) for p in assemblies.values()]],'metadata')
    mr = managed(plan,source,read_json(root / 'managed-contract.json'),assemblies)
    assert mr['status'] == 'managed_members_attributed'
    write_json(root / 'managed-members.json',mr)
    rr = runtime(plan,nr,mr,read_json(root / 'runtime.json'),loaded)
    assert not rr['scenario_failures']
    write_json(root / 'runtime-members.json',rr)
    observed = {row['binding_id'] for row in rr['members'] if row['status'] == 'runtime_member_observed'}
    # Only native Standard_Transient methods not used by this focused scenario
    # may be unobserved; every selected nested/consumer native variant must run.
    required = {v['binding_id'] for row in plan['members'] if row['receiver'] != 'Standard_Transient' for v in row['variants']}
    assert required <= observed, 'Unexecuted focused variants: '+str(len(required-observed))
    state.update(status='passed_nested_category_only',native_counts=nr['counts'],managed_counts=mr['counts'],runtime_counts=rr['counts'],
        selected_nested_types=len(plan['nested_record_adapters']),observed_required_variants=len(required),loaded_native_count=len(loaded['modules']),
        packages='not_run',full_production='not_claimed')
    run([tools['dotnet'],'build','tests/MarshallingFaultFixture/MarshallingFaultFixture.csproj','-c','Release','--nologo',
        '-p:FaultArtifactsRoot='+str(root / 'managed'),'-p:WrapperArtifactsRoot='+str(root / 'fault-consumer'),
        '-p:UseSharedCompilation=false','-nr:false'],'fault-consumer-build')
    fault_app = root / 'fault-consumer/MarshallingFaultFixture/bin/Release/net10.0'
    for row in copied.values():
        shutil.copyfile(app / row['file'],fault_app / row['file'])
    fault_results = []
    for mode in ('output','input','default','allocation'):
        label = 'fault-runtime-' + mode
        try:
            run([tools['dotnet'],str(fault_app / 'MarshallingFaultFixture.dll'),mode,str(root / (label+'.json')),
                str(root / (label+'-loaded.json')),plan['abi_fingerprint']],label)
        except RuntimeError:
            fault_results.append({'mode':mode,'status':'failed','command':read_json(root / (label+'.command.json'))})
            continue
        fault_loaded = read_json(root / (label+'-loaded.json'))
        for row in fault_loaded['modules']:
            assert row['sha256'] == copied[row['file'].casefold()]['sha256']
            assert Path(row['path']).resolve() == (fault_app / row['file']).resolve()
        fault_report = runtime(plan,nr,mr,read_json(root / (label+'.json')),fault_loaded)
        assert not fault_report['scenario_failures']
        write_json(root / (label+'-members.json'),fault_report)
        fault_results.append({'mode':mode,'status':'passed'})
    state['marshalling_faults'] = fault_results
    if any(row['status'] != 'passed' for row in fault_results):
        raise RuntimeError('Native value-marshalling fault/recovery tests failed; preserve each isolated child result.')
except BaseException as failure:
    state.update(status='failed',error=type(failure).__name__+': '+str(failure))
    with (root / 'failure.log').open('w', encoding='utf-8') as log:
        traceback.print_exc(file=log)
    raise
finally:
    state['finished_at'] = now()
    write_json(root / 'checks.json',state)
