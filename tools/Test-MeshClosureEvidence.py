"""Qualify original Mesh inline call operators and their private source closure."""
from pathlib import Path
from types import SimpleNamespace
import argparse, copy, re, shutil, sys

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
         'scope':'Original Mesh public inline call operators and pristine private definitions via production emit/SWIG/native/managed/IL/runtime; diagnostic context setup only, not full production or NuGet consumption'}
write_json(root/'checks.json',state)
try:
    sdk_run=args.sdk_run.resolve(strict=True);origin=sdk_run.parents[2]
    sdk=read_json(sdk_run/'occt-install-inventory.json');production=read_json(sdk_run/'production-config.json')
    install=origin/production['install_root']
    assert sdk['status']=='built_installed_and_inventory_captured' and inventory(install)==sdk['inventory']
    for label in ('occt-build','occt-install'): assert read_json(sdk_run/(label+'.command.json'))['exit_code']==0
    state['sdk_inventory']={'path':str(sdk_run/'occt-install-inventory.json'),'sha256':sha256(sdk_run/'occt-install-inventory.json')}
    bindings=origin/production['install_root'].rsplit('/',1)[0]/'bindings'
    actual=read_json(bindings/'index.json');all_records={r['qualified_name']:r for r in actual['records']}
    selected={};targets=('BRepMesh_EdgeDiscret','BRepMesh_FaceChecker','BRepMesh_ModelHealer')
    def add(name):
        if name in selected:return
        record=copy.deepcopy(all_records[name]);selected[name]=record
        record['methods']=[m for m in record['methods'] if name in targets and (m['name']=='operator()' or m.get('access')=='private')]
        for base in record['bases']:add(base)
    for name in (*targets,'IMeshData_Face'):add(name)
    fixture=workspace/'tests/MeshClosureFixture'
    methods=[]
    def method(name,result,parameters):
        methods.append(Method(name,'CXXMethodDecl',result,[Parameter(n,t) for n,t in parameters],
                              'MeshClosureFixture::'+name+'('+','.join(t for n,t in parameters)+')',static=True,definition_available=True))
    edge='occ::handle<BRepMesh_EdgeDiscret>';checker='occ::handle<BRepMesh_FaceChecker>';healer='occ::handle<BRepMesh_ModelHealer>'
    method('Edge',edge,[]);method('EdgeCorrect','bool',[('tool','const '+edge+' &')])
    method('Checker',checker,[('crossing','bool')]);method('Intersections','size_t',[('tool','const '+checker+' &')])
    method('Healer',healer,[]);method('HealerCorrect','bool',[('tool','const '+healer+' &')])
    method('Face','occ::handle<IMeshData_Face>',[('tool','const '+healer+' &')]);method('LiveContexts','int',[])
    helper=Record('MeshClosureFixture','MeshClosureFixture','Fixture.hxx','Mesh',public_destructor=False,copyable=False,methods=methods)
    index={'status':'indexed_not_generated_or_compiled','records':[*selected.values(),helper.json()],'enums':[],
           'aliases':[a for a in actual['aliases'] if a['name'].startswith('IMeshData::')],'scopes':[]}
    state['actual_index']={'path':str(bindings/'index.json'),'sha256':sha256(bindings/'index.json')}
    original=read_json(bindings/'discovery.json');includes={r['header'] for r in selected.values()}
    headers=[h for h in original['headers'] if h['include'] in includes]
    assert len(headers)==len(includes)
    for h in headers:assert sha256(Path(h['path']))==h['sha256']
    headers.append({'path':str(fixture/'Fixture.hxx'),'include':'Fixture.hxx','toolkit':'TKMesh','package':'MeshClosureFixture','module':'Mesh','sha256':sha256(fixture/'Fixture.hxx')})
    config=read_json(workspace/'generator/config/production.json');config['concrete_template_types']=[]; config['concrete_template_member_types'] = [];config.pop('required_surface');config['type_owner_overrides']={}
    config['modules']=[m for m in config['modules'] if m['name'] in ('Foundation','Mesh','All')]
    for m in config['modules']:m['depends_on']=[] if m['name']=='Foundation' else ['Mesh'] if m['name']=='All' else ['Foundation']
    discovery={'modules':config['modules'],'headers':headers}
    descriptor=read_json(args.descriptor);tools={k:Path(v['path']).as_posix() for k,v in descriptor['tools'].items()}
    environment=tool_environment(descriptor)
    for key,name in (('TEMP','temp'),('TMP','temp'),('DOTNET_CLI_HOME','dotnet-home'),('NUGET_PACKAGES','nuget-cache')):
        (root/name).mkdir(exist_ok=True);environment[key]=str(root/name)
    def run(command,label):
        print(label,flush=True);state['commands'].append(run_logged(command,workspace,environment,root,label));write_json(root/'checks.json',state)
    output=root/'bindings';plan=emit(workspace,config,discovery,index,output)
    definitions=next(m for m in plan['modules'] if m['name']=='Mesh')['native_definitions']
    assert len(definitions)==3 and sum(len(d['methods']) for d in definitions)==11
    for m in plan['modules']:m.setdefault('native_compilation',{})['include_directories']=[str(fixture)]
    state['native_definitions']=definitions
    generate(workspace,output,config,discovery,plan,SimpleNamespace(swig=tools['swig'],swig_lib=descriptor['swig_library'],swig_jobs=1,publish='generated/production',diagnostic_swig_xml=False))
    generated=workspace/'generated/production'
    run([tools['cmake'],'-S',str(workspace),'-B',str(root/'native'),'-G','Ninja','-DCMAKE_BUILD_TYPE=Release',
         '-DCMAKE_PREFIX_PATH='+install.as_posix(),'-DOpenCASCADE_DIR='+(install/'lib/cmake/opencascade').as_posix(),
         '-DCMAKE_FIND_USE_PACKAGE_REGISTRY=OFF','-DCMAKE_FIND_USE_SYSTEM_PACKAGE_REGISTRY=OFF',
         '-DWRAPPER_OCCT_COMPONENTS=FoundationClasses;ModelingData;ModelingAlgorithms','-DWRAPPER_GENERATED_ROOT='+generated.as_posix(),
         *['-D'+var+'='+tools[key] for var,key in [('CMAKE_MAKE_PROGRAM','ninja'),('CMAKE_CXX_COMPILER','cxx'),('CMAKE_LINKER','linker'),('CMAKE_RC_COMPILER','rc'),('CMAKE_MT','mt')]]],'native-configure')
    run([tools['cmake'],'--build',str(root/'native'),'--parallel','2'],'native-build')
    run([tools['dotnet'],'build','tests/MeshClosureFixture/MeshClosureFixture.csproj','-c','Release','--nologo',
         '-p:MeshClosureGeneratedRoot='+str(generated),'-p:WrapperArtifactsRoot='+str(root/'managed'),'-p:UseSharedCompilation=false','-nr:false'],'managed-build')
    app=root/'managed/MeshClosureFixture/bin/Release/net10.0'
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
            elif key not in WINDOWS_SYSTEM|WINDOWS_CRT and not re.fullmatch(r'(?:api|ext)-ms-[a-z0-9-]+\.dll',key):raise ValueError('Unowned dependency: '+dependency)
    write_json(root/'deployment.json',{'files':list(copied.values())})
    run([tools['dotnet'],str(app/'MeshClosureFixture.dll'),str(root/'runtime.json'),str(root/'loaded.json'),plan['abi_fingerprint']],'runtime')
    loaded=read_json(root/'loaded.json');assert {r['file'].casefold() for r in loaded['modules']}==set(copied)
    for row in loaded['modules']:assert row['sha256']==copied[row['file'].casefold()]['sha256'] and Path(row['path']).resolve()==(app/row['file']).resolve()
    run([tools['dotnet'],'build','tools/ManagedContract/ManagedContract.csproj','-c','Release','--nologo','-p:WrapperArtifactsRoot='+str(root/'contract'),'-p:UseSharedCompilation=false','-nr:false'],'metadata-build')
    assemblies={'OCCT.Wrapper.'+m['name']:app/('OCCT.Wrapper.'+m['name']+'.dll') for m in plan['modules']}
    run([tools['dotnet'],str(root/'contract/ManagedContract/bin/Release/net10.0/ManagedContract.dll'),str(root/'managed-contract.json'),*[str(p) for p in assemblies.values()]],'metadata')
    generated_members=read_json(output/'generated-members.json')
    nr=native(plan,generated_members,{m['name']:app/(m['bridge']+'.dll') for m in plan['modules']},'win-x64')
    mr=managed(plan,generated_members,read_json(root/'managed-contract.json'),assemblies)
    rr=runtime(plan,nr,mr,read_json(root/'runtime.json'),loaded)
    for name,result in (('native',nr),('managed',mr),('runtime',rr)):write_json(root/(name+'-members.json'),result)
    assert not rr['scenario_failures'] and sum(r['complete_members'] for r in rr['counts'].values())==len(plan['members'])
    for definition in definitions:assert sha256(Path(definition['path']))==definition['sha256']
    state.update(status='passed_category_only',runtime_counts=rr['counts'],iterations=10000,loaded_native=len(loaded['modules']),live_contexts=0,packages='not_run')
except BaseException as error:
    state.update(status='failed',error=type(error).__name__+': '+str(error));raise
finally:
    state['finished_at']=now();write_json(root/'checks.json',state)
