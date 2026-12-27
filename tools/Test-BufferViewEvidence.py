"""Qualify real gp_XYZ and owner-checked scalar buffer views via SWIG."""
from pathlib import Path
from types import SimpleNamespace
import argparse,copy,os,re,shutil,sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'generator'))
from occtwrap.model import Header,Record,read_json,write_json,sha256
from occtwrap.workspace_config import resolve_cache_root
from occtwrap.provenance import inventory,source_inventory,now,tool_environment,run_logged
from occtwrap.clang_index import compiler_flags,index_batch,probe_traits
from occtwrap.linkage import verify_linkage
from occtwrap.emit import emit
from occtwrap.__main__ import generate
from occtwrap.buffer_views import lifetime_traits,VIEW_TYPES
from occtwrap.member_evidence import native,managed,runtime
from occtwrap.binary import inspect,WINDOWS_SYSTEM,WINDOWS_CRT

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--descriptor',type=Path,required=True)
parser.add_argument('--sdk-run',type=Path,required=True)
parser.add_argument('--output',type=Path,required=True)
args=parser.parse_args();workspace=Path(__file__).resolve().parents[1];root=args.output.resolve()
allowed=resolve_cache_root(workspace)
if not workspace.is_relative_to(allowed) or not root.is_relative_to(allowed) or root==allowed:raise ValueError('Use a new configured cache workspace/output')
root.mkdir(exist_ok=False)
state={'status':'in_progress','started_at':now(),'commands':[],'source_fingerprint':source_inventory(workspace)['fingerprint'],
       'scope':'Reviewed scalar pointer-return views with actual gp_XYZ, source-indexed dynamic/read-only/derived/native address-reuse fixtures and real allocation faults; not all pointers, callbacks, production or NuGet acceptance'}
write_json(root/'checks.json',state)
try:
    sdk_run=args.sdk_run.resolve(strict=True);origin=sdk_run.parents[2];production=read_json(sdk_run/'production-config.json')
    install=origin/production['install_root'];sdk=read_json(sdk_run/'occt-install-inventory.json')
    assert sdk['status']=='built_installed_and_inventory_captured' and inventory(install)==sdk['inventory']
    for label in ('occt-build','occt-install'):assert read_json(sdk_run/(label+'.command.json'))['exit_code']==0
    state['sdk_inventory']={'path':str(sdk_run/'occt-install-inventory.json'),'sha256':sha256(sdk_run/'occt-install-inventory.json')}
    bindings=install.parent/'bindings';actual=read_json(bindings/'index.json')
    original=read_json(bindings/'discovery.json');gp=copy.deepcopy(next(r for r in actual['records'] if r['qualified_name']=='gp_XYZ'))
    gp['methods']=[m for m in gp['methods'] if m['name'] in ('gp_XYZ','GetData','ChangeData','X','SetX') and all(p['type']!='const gp_Pnt &' for p in m['parameters'])]
    gp['fields']=[];gp['field_declarations']=[]
    gp_header=copy.deepcopy(next(h for h in original['headers'] if h['include']=='gp_XYZ.hxx'));assert sha256(Path(gp_header['path']))==gp_header['sha256']
    fixture=workspace/'tests/BufferViewFixture';fixture_header=Header(str(fixture/'Fixture.hxx'),'Fixture.hxx','TKGeomBase','BufferViewFixture','Geometry',sha256(fixture/'Fixture.hxx'))
    descriptor=read_json(args.descriptor);tools={k:Path(v['path']).as_posix() for k,v in descriptor['tools'].items()};environment=tool_environment(descriptor)
    for key,name in (('TEMP','temp'),('TMP','temp'),('DOTNET_CLI_HOME','dotnet-home'),('NUGET_PACKAGES','nuget-cache')):
        (root/name).mkdir(exist_ok=True);environment[key]=str(root/name)
    def run(command,label):
        print(label,flush=True);state['commands'].append(run_logged(command,workspace,environment,root,label));write_json(root/'checks.json',state)
    os.environ.update(environment)
    flags=compiler_flags(origin/production['compile_commands'],install,True,'TKGeomBase')+['-I'+str(fixture),'-I'+str(workspace/'native/common')]
    print('actual-clang-index',flush=True)
    fragment=index_batch([fixture_header],{str(Path(fixture_header.path).resolve()):fixture_header},tools['clang'],flags,root/'index')
    scalar_owners={'Int16Owner':'short','UInt32Owner':'unsigned int','UInt8Owner':'unsigned char','BooleanOwner':'bool'}
    names={'BufferOwner','DerivedOwner','UIntOwner','NullOwner','SignedOwner','ArenaOwner','OffsetPrefix','OffsetDerived','BufferViewFixture',*scalar_owners}
    records={r['qualified_name']:r for r in fragment['records'] if r['qualified_name'] in names};assert records.keys()==names
    traits=probe_traits(records,tools['clang'],flags,root/'index')
    verify_linkage(install,'win-x64',{'TKernel':'Foundation','TKMath':'Foundation','TKGeomBase':'Geometry'},records,{},root/'index')
    # This test-only helper is compiled by the explicit diagnostic target plan,
    # not claimed as an installed OCCT export. Keep its source provenance.
    offset_method=next(m for m in records['BufferViewFixture']['methods'] if m['name']=='VerifyOffsetLifetime')
    offset_method.update(definition_available=True,linkage='bridge_fixture_definition',linkage_reason='Diagnostic Fixture.cxx from exact current source')
    state['diagnostic_native_source']={'path':str(fixture/'Fixture.cxx'),'sha256':sha256(fixture/'Fixture.cxx')}
    raw=copy.deepcopy(records)
    filters={'BufferOwner':{'BufferOwner','Read','Write','Size','Resize'},'DerivedOwner':{'DerivedOwner'},'UIntOwner':{'UIntOwner','Read','Write'},
             'NullOwner':{'NullOwner','Read'},'SignedOwner':{'SignedOwner','Read','Size'},'ArenaOwner':{'ArenaOwner','operator new','operator delete'}}
    filters.update({name:{name,'Read','Write'} for name in scalar_owners})
    for name,r in records.items():
        r['fields']=[];r['field_declarations']=[]
        if name in filters:r['methods']=[m for m in r['methods'] if m['name'] in filters[name]]
    public=[r for name,r in records.items() if name not in ('OffsetPrefix','OffsetDerived')]
    index={'status':'indexed_not_generated_or_compiled','records':[gp,*public],'enums':[],'aliases':fragment['aliases'],'scopes':[],'type_traits':traits}
    config=read_json(workspace/'generator/config/production.json');config['concrete_template_types']=[]; config['concrete_template_member_types'] = [];config.pop('required_surface');config['type_owner_overrides']={}
    config['source_fingerprint']=state['source_fingerprint'];config['require_buffer_contracts']=False
    config['modules']=[m for m in config['modules'] if m['name'] in ('Foundation','Geometry','All')]
    for m in config['modules']:m['depends_on']=[] if m['name']=='Foundation' else ['Geometry'] if m['name']=='All' else ['Foundation']
    contracts=read_json(workspace/'generator/config/buffer-views.json')['win-x64']
    for name in ('BufferOwner','UIntOwner','NullOwner','SignedOwner',*scalar_owners):
        record=records[name];rules=[]
        for method in record['methods']:
            if method['name'] not in ('Read','Write'):continue
            length={'fixed':2 if name=='UIntOwner' or name in scalar_owners else 1}
            if name in ('BufferOwner','SignedOwner'):
                m=next(m for m in record['methods'] if m['name']=='Size')
                length={'signature':m['signature'],'native_symbol':m['native_symbol']}
            rules.append({'signature':method['signature'],'native_symbol':method['native_symbol'],'element':scalar_owners.get(name,'unsigned long long' if name=='UIntOwner' else 'double'),
                          'mode':'read_only' if method['name']=='Read' else 'mutable','length':length})
        contracts.append({'type':name,'module':'Geometry','header':'Fixture.hxx','header_sha256':fixture_header.sha256,'methods':rules})
    config['buffer_view_contracts']=contracts
    discovery={'modules':config['modules'],'headers':[gp_header,fixture_header.__dict__]}
    write_json(root/'index/index.json',index);write_json(root/'buffer-contracts.json',contracts)
    plan=emit(workspace,config,discovery,index,root/'bindings')
    for module in plan['modules']:module.setdefault('native_compilation',{})['include_directories']=[str(fixture)]
    diagnostic=root/'diagnostic-inputs';diagnostic.mkdir()
    targets={c['type'] for c in contracts};models={name:Record.from_json(r) for name,r in raw.items()}
    (diagnostic/'BufferDiagnosticTraits.hxx').write_text('\n'.join(lifetime_traits(models,targets,[models['OffsetDerived']]))+'\n',encoding='utf-8')
    generate(workspace,root/'bindings',config,discovery,plan,SimpleNamespace(swig=tools['swig'],swig_lib=descriptor['swig_library'],swig_jobs=1,publish='generated/production',diagnostic_swig_xml=False))
    generated=workspace/'generated/production'
    for name in VIEW_TYPES.values():
        assert [p.parent.name for p in (generated/'csharp').glob('*/'+name+'.cs')]==['Foundation']
    run([tools['cmake'],'-S',str(workspace),'-B',str(root/'native'),'-G','Ninja','-DCMAKE_BUILD_TYPE=Release',
         '-DCMAKE_PROJECT_INCLUDE='+str(fixture/'AllocatorPlan.cmake'),'-DBUFFER_VIEW_DIAGNOSTIC_TRAITS='+str(diagnostic),
         '-DCMAKE_PREFIX_PATH='+install.as_posix(),'-DOpenCASCADE_DIR='+(install/'lib/cmake/opencascade').as_posix(),
         '-DCMAKE_FIND_USE_PACKAGE_REGISTRY=OFF','-DCMAKE_FIND_USE_SYSTEM_PACKAGE_REGISTRY=OFF',
         '-DWRAPPER_OCCT_COMPONENTS=FoundationClasses;ModelingData','-DWRAPPER_GENERATED_ROOT='+generated.as_posix(),
         *['-D'+var+'='+tools[key] for var,key in [('CMAKE_MAKE_PROGRAM','ninja'),('CMAKE_CXX_COMPILER','cxx'),('CMAKE_LINKER','linker'),('CMAKE_RC_COMPILER','rc'),('CMAKE_MT','mt')]]],'native-configure')
    run([tools['cmake'],'--build',str(root/'native'),'--parallel','2'],'native-build')
    run([tools['dotnet'],'build','tests/BufferViewFixture/BufferViewFixture.csproj','-c','Release','--nologo','-p:BufferViewGeneratedRoot='+str(generated),
         '-p:WrapperArtifactsRoot='+str(root/'managed'),'-p:UseSharedCompilation=false','-nr:false'],'managed-build')
    app=root/'managed/BufferViewFixture/bin/Release/net10.0'
    binaries={p.name.casefold():p for p in (install/'bin').glob('*.dll')};binaries.update({p.name.casefold():p for p in (root/'native/bin').glob('*.dll')})
    pending=[m['bridge'].casefold()+'.dll' for m in plan['modules']];copied={}
    while pending:
        name=pending.pop()
        if name in copied:continue
        source=binaries[name];shutil.copyfile(source,app/source.name);copied[name]={'file':source.name,'source':str(source),'sha256':sha256(source)}
        for dependency in inspect(source)['dependencies']:
            key=dependency.casefold()
            if key in binaries:pending.append(key)
            elif key not in WINDOWS_SYSTEM|WINDOWS_CRT and not re.fullmatch(r'(?:api|ext)-ms-[a-z0-9-]+\.dll',key):raise ValueError('Unowned dependency: '+dependency)
    write_json(root/'deployment.json',{'files':list(copied.values())})
    run([tools['dotnet'],str(app/'BufferViewFixture.dll'),str(root/'runtime.json'),str(root/'loaded.json'),plan['abi_fingerprint']],'runtime')
    loaded=read_json(root/'loaded.json');assert {r['file'].casefold() for r in loaded['modules']}==set(copied)
    for row in loaded['modules']:assert row['sha256']==copied[row['file'].casefold()]['sha256'] and Path(row['path']).resolve()==(app/row['file']).resolve()
    run([tools['dotnet'],'build','tools/ManagedContract/ManagedContract.csproj','-c','Release','--nologo','-p:WrapperArtifactsRoot='+str(root/'contract'),'-p:UseSharedCompilation=false','-nr:false'],'metadata-build')
    assemblies={'OCCT.Wrapper.'+m['name']:app/('OCCT.Wrapper.'+m['name']+'.dll') for m in plan['modules']}
    run([tools['dotnet'],str(root/'contract/ManagedContract/bin/Release/net10.0/ManagedContract.dll'),str(root/'managed-contract.json'),*[str(p) for p in assemblies.values()]],'metadata')
    source=read_json(root/'bindings/generated-members.json');nr=native(plan,source,{m['name']:app/(m['bridge']+'.dll') for m in plan['modules']},'win-x64')
    mr=managed(plan,source,read_json(root/'managed-contract.json'),assemblies);rr=runtime(plan,nr,mr,read_json(root/'runtime.json'),loaded)
    for name,result in (('native',nr),('managed',mr),('runtime',rr)):write_json(root/(name+'-members.json'),result)
    assert not rr['scenario_failures'] and sum(c['complete_members'] for c in rr['counts'].values())==len(plan['members'])
    state.update(status='passed_buffer_view_category_only',runtime_counts=rr['counts'],iterations=10000,loaded_native=len(loaded['modules']),
                 allocation_faults=read_json(root/'runtime.json')['allocation_faults'],packages='not_run',full_production='not_claimed')
except BaseException as error:
    state.update(status='failed',error=type(error).__name__+': '+str(error));raise
finally:
    state['finished_at']=now();write_json(root/'checks.json',state)
