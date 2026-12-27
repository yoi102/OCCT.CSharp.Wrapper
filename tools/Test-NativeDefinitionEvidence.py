"""Qualify a real unexported OCCT implementation through production SWIG rules."""
from pathlib import Path
from types import SimpleNamespace
import argparse, re, shutil, sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'generator'))
from occtwrap.model import Method, Parameter, Record, read_json, write_json, sha256
from occtwrap.workspace_config import resolve_cache_root
from occtwrap.provenance import inventory, source_inventory, now, tool_environment, run_logged
from occtwrap.emit import emit
from occtwrap.__main__ import generate
from occtwrap.member_evidence import native, managed, runtime
from occtwrap.binary import inspect, WINDOWS_SYSTEM, WINDOWS_CRT

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--descriptor', type=Path, required=True)
parser.add_argument('--sdk-run', type=Path, required=True)
parser.add_argument('--output', type=Path, required=True)
args = parser.parse_args()
workspace = Path(__file__).resolve().parents[1]
root = args.output.resolve()
allowed = resolve_cache_root(workspace)
if not workspace.is_relative_to(allowed) or not root.is_relative_to(allowed) or root == allowed:
    raise ValueError('Use a new configured cache diagnostic workspace and output')
root.mkdir(exist_ok=False)
state = {'status':'in_progress','started_at':now(),'commands':[],'source_fingerprint':source_inventory(workspace)['fingerprint'],
         'scope':'Real BRepGraph_UsagePath comparisons/hash via pristine upstream source and production emit/SWIG/native/managed/IL/runtime; synthetic fixture only supplies populated paths; not full production or packages'}
write_json(root / 'checks.json', state)
try:
    sdk_run = args.sdk_run.resolve(strict=True)
    origin = sdk_run.parents[2]
    sdk = read_json(sdk_run / 'occt-install-inventory.json')
    config = read_json(sdk_run / 'production-config.json')
    install = origin / config['install_root']
    assert sdk['status'] == 'built_installed_and_inventory_captured' and inventory(install) == sdk['inventory']
    for stage in ('occt-build','occt-install'):
        assert read_json(sdk_run / (stage+'.command.json'))['exit_code'] == 0
    state['sdk_inventory'] = {'path':str(sdk_run / 'occt-install-inventory.json'),'sha256':sha256(sdk_run / 'occt-install-inventory.json')}
    bindings = origin / config['install_root'].rsplit('/',1)[0] / 'bindings'
    index_path = bindings / 'index.json'
    index = read_json(index_path)
    record = next(r for r in index['records'] if r['qualified_name'] == 'BRepGraph_UsagePath')
    record['methods'] = [m for m in record['methods'] if m['name'] in ('BRepGraph_UsagePath','Size','IsEmpty','Clear','IsEqual','operator==','HashCode')]
    state['actual_index'] = {'path':str(index_path),'sha256':sha256(index_path)}
    fixture = workspace / 'tests/NativeDefinitionFixture'
    helper = Record('UsagePathFixture','UsagePathFixture','Fixture.hxx','Topology',public_destructor=False,copyable=False,
                    methods=[Method('Make','CXXMethodDecl','BRepGraph_UsagePath',[Parameter('first','int'),Parameter('second','int')],
                                    'UsagePathFixture::Make(int,int)',static=True,definition_available=True)])
    index = {'status':'indexed_not_generated_or_compiled','records':[record,helper.json()],'enums':[],'aliases':[],'scopes':[]}
    original = read_json(bindings / 'discovery.json')
    header = next(h for h in original['headers'] if h['include'] == 'BRepGraph_UsagePath.hxx')
    own_header = Path(header['path']).resolve(strict=True)
    assert own_header.is_relative_to((origin / config['source_root']).resolve(strict=True))
    assert sha256(own_header) == header['sha256']
    header['path'] = str(own_header)
    config = read_json(workspace / 'generator/config/production.json')
    config['concrete_template_types'] = []; config['concrete_template_member_types'] = []  # This diagnostic uses its own bounded declaration index.
    config.pop('required_surface')
    config['type_owner_overrides'] = {}
    config['modules'] = [m for m in config['modules'] if m['name'] in ('Foundation','Topology','All')]
    for module in config['modules']:
        module['depends_on'] = [] if module['name'] == 'Foundation' else ['Topology'] if module['name'] == 'All' else ['Foundation']
    discovery = {'modules':config['modules'],'headers':[header,{'path':str(fixture/'Fixture.hxx'),'include':'Fixture.hxx',
                 'toolkit':'TKBRep','package':'NativeDefinitionFixture','module':'Topology','sha256':sha256(fixture/'Fixture.hxx')}]}
    descriptor = read_json(args.descriptor)
    tools = {k:Path(v['path']).as_posix() for k,v in descriptor['tools'].items()}
    environment = tool_environment(descriptor)
    for key,name in (('TEMP','temp'),('TMP','temp'),('DOTNET_CLI_HOME','dotnet-home'),('NUGET_PACKAGES','nuget-cache')):
        (root/name).mkdir(exist_ok=True);environment[key]=str(root/name)
    def run(command,label):
        print(label,flush=True)
        state['commands'].append(run_logged(command,workspace,environment,root,label))
        write_json(root/'checks.json',state)
    output = root/'bindings'
    plan = emit(workspace,config,discovery,index,output)
    definitions = next(m for m in plan['modules'] if m['name']=='Topology')['native_definitions']
    assert len(definitions)==1 and len(definitions[0]['methods'])==2
    for module in plan['modules']:
        module.setdefault('native_compilation',{})['include_directories']=[str(fixture)]
    # No generated output edits: the plan and source inputs go through the normal
    # production generation/publication and native target authoring functions.
    generate(workspace,output,config,discovery,plan,SimpleNamespace(swig=tools['swig'],swig_lib=descriptor['swig_library'],
             swig_jobs=1,publish='generated/production',diagnostic_swig_xml=False))
    generated=workspace/'generated/production'
    state['native_definitions']=definitions
    run([tools['cmake'],'-S',str(workspace),'-B',str(root/'native'),'-G','Ninja','-DCMAKE_BUILD_TYPE=Release',
         '-DCMAKE_PREFIX_PATH='+install.as_posix(),'-DOpenCASCADE_DIR='+(install/'lib/cmake/opencascade').as_posix(),
         '-DCMAKE_FIND_USE_PACKAGE_REGISTRY=OFF','-DCMAKE_FIND_USE_SYSTEM_PACKAGE_REGISTRY=OFF',
         '-DWRAPPER_OCCT_COMPONENTS=FoundationClasses;ModelingData','-DWRAPPER_GENERATED_ROOT='+generated.as_posix(),
         *['-D'+var+'='+tools[name] for var,name in [('CMAKE_MAKE_PROGRAM','ninja'),('CMAKE_CXX_COMPILER','cxx'),('CMAKE_LINKER','linker'),('CMAKE_RC_COMPILER','rc'),('CMAKE_MT','mt')]]],'native-configure')
    run([tools['cmake'],'--build',str(root/'native'),'--parallel','2'],'native-build')
    run([tools['dotnet'],'build','tests/NativeDefinitionFixture/NativeDefinitionFixture.csproj','-c','Release','--nologo',
         '-p:NativeDefinitionGeneratedRoot='+str(generated),'-p:WrapperArtifactsRoot='+str(root/'managed'),'-p:UseSharedCompilation=false','-nr:false'],'managed-build')
    app=root/'managed/NativeDefinitionFixture/bin/Release/net10.0'
    binaries={p.name.casefold():p for p in (install/'bin').glob('*.dll')}
    binaries.update({p.name.casefold():p for p in (root/'native/bin').glob('*.dll')})
    pending=[m['bridge'].casefold()+'.dll' for m in plan['modules']];copied={}
    while pending:
        name=pending.pop()
        if name in copied:continue
        source=binaries[name];shutil.copyfile(source,app/source.name)
        copied[name]={'file':source.name,'source':str(source),'sha256':sha256(source)}
        for dependency in inspect(source)['dependencies']:
            key=dependency.casefold()
            if key in binaries:pending.append(key)
            elif key not in WINDOWS_SYSTEM|WINDOWS_CRT and not re.fullmatch(r'(?:api|ext)-ms-[a-z0-9-]+\.dll',key):
                raise ValueError('Unowned native dependency: '+dependency)
    write_json(root/'deployment.json',{'files':list(copied.values())})
    run([tools['dotnet'],str(app/'NativeDefinitionFixture.dll'),str(root/'runtime.json'),str(root/'loaded.json'),plan['abi_fingerprint']],'runtime')
    loaded=read_json(root/'loaded.json')
    assert {r['file'].casefold() for r in loaded['modules']}==set(copied)
    for row in loaded['modules']:
        assert row['sha256']==copied[row['file'].casefold()]['sha256'] and Path(row['path']).resolve()==(app/row['file']).resolve()
    run([tools['dotnet'],'build','tools/ManagedContract/ManagedContract.csproj','-c','Release','--nologo',
         '-p:WrapperArtifactsRoot='+str(root/'contract'),'-p:UseSharedCompilation=false','-nr:false'],'metadata-build')
    assemblies={'OCCT.Wrapper.'+m['name']:app/('OCCT.Wrapper.'+m['name']+'.dll') for m in plan['modules']}
    run([tools['dotnet'],str(root/'contract/ManagedContract/bin/Release/net10.0/ManagedContract.dll'),str(root/'managed-contract.json'),*[str(p) for p in assemblies.values()]],'metadata')
    source=read_json(output/'generated-members.json')
    nr=native(plan,source,{m['name']:app/(m['bridge']+'.dll') for m in plan['modules']},'win-x64')
    mr=managed(plan,source,read_json(root/'managed-contract.json'),assemblies)
    rr=runtime(plan,nr,mr,read_json(root/'runtime.json'),loaded)
    for name,report in (('native',nr),('managed',mr),('runtime',rr)):write_json(root/(name+'-members.json'),report)
    assert not rr['scenario_failures'] and sum(r['complete_members'] for r in rr['counts'].values())==len(plan['members'])
    assert sha256(Path(definitions[0]['path']))==definitions[0]['sha256']
    state.update(status='passed_category_only',runtime_counts=rr['counts'],iterations=10000,loaded_native=len(loaded['modules']),packages='not_run')
except BaseException as error:
    state.update(status='failed',error=type(error).__name__+': '+str(error));raise
finally:
    state['finished_at']=now();write_json(root/'checks.json',state)
