"""Qualify subscript operators from actual Clang declarations, not SWIG exit alone."""
from pathlib import Path
from types import SimpleNamespace
import argparse, os, re, shutil, sys, traceback

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'generator'))
from occtwrap.model import Header, read_json, write_json, sha256
from occtwrap.workspace_config import resolve_cache_root
from occtwrap.provenance import inventory, source_inventory, now, tool_environment, run_logged
from occtwrap.clang_index import compiler_flags, index_batch, probe_traits, probe_enum_storage
from occtwrap.field_traits import probe_fields
from occtwrap.linkage import verify_linkage
from occtwrap.emit import emit
from occtwrap.__main__ import generate
from occtwrap.member_evidence import native, managed, runtime
from occtwrap.binary import inspect, WINDOWS_SYSTEM, WINDOWS_CRT

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--descriptor',type=Path,required=True)
parser.add_argument('--sdk-run',type=Path,required=True)
parser.add_argument('--output',type=Path,required=True)
args=parser.parse_args()
workspace=Path(__file__).resolve().parents[1]
root=args.output.resolve();allowed=resolve_cache_root(workspace)
if not workspace.is_relative_to(allowed) or root==allowed or not root.is_relative_to(allowed):
    raise ValueError('Use a new configured cache source snapshot/output')
root.mkdir(exist_ok=False)
state={'status':'started','started_at':now(),'commands':[],'source_fingerprint':source_inventory(workspace)['fingerprint'],
       'scope':'Actual Clang-indexed const/mutable subscripts, cross-module copies/shared Handles and real OCCT stats enum overloads; not full API or NuGet acceptance'}
write_json(root/'checks.json',state)
try:
    sdk_run=args.sdk_run.resolve(strict=True);origin=sdk_run.parents[2]
    original_config=read_json(sdk_run/'production-config.json');install=origin/original_config['install_root']
    sdk=read_json(sdk_run/'occt-install-inventory.json')
    assert sdk['status']=='built_installed_and_inventory_captured' and inventory(install)==sdk['inventory']
    for stage in ('occt-build','occt-install'):
        assert read_json(sdk_run/(stage+'.command.json'))['exit_code']==0
    state['sdk_inventory']={'path':str(sdk_run/'occt-install-inventory.json'),'sha256':sha256(sdk_run/'occt-install-inventory.json')}
    descriptor=read_json(args.descriptor);assert descriptor['rid']=='win-x64'
    environment=tool_environment(descriptor)
    for key,name in (('TEMP','temp'),('TMP','temp'),('DOTNET_CLI_HOME','dotnet-home'),('NUGET_PACKAGES','nuget-cache')):
        (root/name).mkdir(exist_ok=True);environment[key]=str(root/name)
    tools={k:Path(v['path']).as_posix() for k,v in descriptor['tools'].items()}
    def run(command,label):
        print(label,flush=True);state['commands'].append(run_logged(command,workspace,environment,root,label));write_json(root/'checks.json',state)
    os.environ.clear();os.environ.update(environment);os.chdir(workspace)
    fixture=workspace/'tests/SubscriptFixture'
    headers=[Header(str(fixture/'Fixture.hxx'),'Fixture.hxx','TKService','SubscriptFixture','Geometry',sha256(fixture/'Fixture.hxx'))]
    discovery=read_json(origin/original_config['install_root'].rsplit('/',1)[0]/'bindings/discovery.json')
    for name in ('Standard_Transient.hxx','Graphic3d_FrameStatsData.hxx','Graphic3d_FrameStatsCounter.hxx','Graphic3d_FrameStatsTimer.hxx'):
        header=Header(**next(h for h in discovery['headers'] if h['include']==name))
        header.module='Foundation' if name=='Standard_Transient.hxx' else 'Geometry'
        assert sha256(install/'include/opencascade'/name)==header.sha256;headers.append(header)
    by_path={str(Path(h.path).resolve()):h for h in headers}
    by_path.update({str((install/'include/opencascade'/h.include).resolve()):h for h in headers[1:]})
    flags=compiler_flags(origin/original_config['compile_commands'],install,True,'TKService')+['-I'+str(fixture)]
    print('actual-clang-index',flush=True)
    fragment=index_batch(headers,by_path,tools['clang'],flags,root/'index')
    names={'Standard_Transient','SubscriptValue','SubscriptBox','SubscriptObject','SubscriptFactory','Graphic3d_FrameStatsData','Graphic3d_FrameStatsDataTmp'}
    records={r['qualified_name']:r for r in fragment['records'] if r['qualified_name'] in names};assert records.keys()==names
    records['SubscriptValue']['module']='Foundation'
    records['Standard_Transient']['methods']=[] # Base ownership only; no base API is claimed as run.
    for name in ('Graphic3d_FrameStatsData','Graphic3d_FrameStatsDataTmp'):
        records[name]['methods']=[m for m in records[name]['methods'] if m['name']=='operator[]' or
            m['name']=='Reset' or m['kind']=='CXXConstructorDecl' and m.get('ref_qualifier')!='&&' and
            not any('&&' in p['type'] for p in m['parameters'])]
    traits=probe_traits(records,tools['clang'],flags,root/'index')
    fields=probe_fields(records,tools['clang'],flags,root/'index')
    enums={e['name']:e for e in fragment['enums'] if e['name'] in ('SubscriptKind','Graphic3d_FrameStatsCounter','Graphic3d_FrameStatsTimer')}
    assert len(enums)==3
    for enum in enums.values():enum['module']='Foundation' if enum['name']=='SubscriptKind' else 'Geometry'
    probe_enum_storage(enums,tools['clang'],flags,root/'index')
    verify_linkage(install,'win-x64',{'TKernel':'Foundation','TKService':'Geometry'},records,{},root/'index')
    index={'status':'indexed_not_generated_or_compiled','records':list(records.values()),'aliases':fragment['aliases'],'enums':list(enums.values()),
           'scopes':[],'source_headers':[h.__dict__ for h in headers],'type_traits':traits,'field_traits':fields}
    write_json(root/'index/index.json',index)
    config=read_json(workspace/'generator/config/production.json');config['concrete_template_types']=[]; config['concrete_template_member_types'] = [];config.pop('required_surface');config['type_owner_overrides']={}
    config['modules']=[m for m in config['modules'] if m['name'] in ('Foundation','Geometry','All')]
    for module in config['modules']:
        module['depends_on']=[] if module['name']=='Foundation' else ['Geometry'] if module['name']=='All' else ['Foundation']
    plan=emit(workspace,config,{'modules':config['modules'],'headers':[h.__dict__ for h in headers]},index,root/'bindings')
    assert names<=plan['type_owners'].keys()|plan['static_class_owners'].keys()
    for module in plan['modules']:module.setdefault('native_compilation',{})['include_directories']=[str(fixture)]
    print('SWIG',flush=True)
    generate(workspace,root/'bindings',config,{'headers':[h.__dict__ for h in headers]},plan,
             SimpleNamespace(swig=tools['swig'],swig_lib=descriptor['swig_library'],swig_jobs=1,diagnostic_swig_xml=False,publish='generated/production'))
    generated=workspace/'generated/production'
    run([tools['cmake'],'-S',str(workspace),'-B',str(root/'native'),'-G','Ninja','-DCMAKE_BUILD_TYPE=Release',
         '-DCMAKE_PREFIX_PATH='+install.as_posix(),'-DOpenCASCADE_DIR='+(install/'lib/cmake/opencascade').as_posix(),
         '-DCMAKE_FIND_USE_PACKAGE_REGISTRY=OFF','-DCMAKE_FIND_USE_SYSTEM_PACKAGE_REGISTRY=OFF',
         '-DWRAPPER_GENERATED_ROOT='+str(generated),*original_config['occt_feature_inputs']['native_cmake_options'],
         *['-D'+var+'='+tools[key] for var,key in [('CMAKE_MAKE_PROGRAM','ninja'),('CMAKE_CXX_COMPILER','cxx'),('CMAKE_LINKER','linker'),('CMAKE_RC_COMPILER','rc'),('CMAKE_MT','mt')]]],'native-configure')
    run([tools['cmake'],'--build',str(root/'native'),'--parallel','1'],'native-build')
    run([tools['dotnet'],'build','managed/OCCT.Wrapper.Geometry/OCCT.Wrapper.Geometry.csproj','-c','Release','--nologo',
         '-p:WrapperProfile=Production','-p:WrapperGeneratedRoot='+str(generated),'-p:WrapperArtifactsRoot='+str(root/'managed'),'-p:UseSharedCompilation=false','-nr:false'],'managed-build')
    run([tools['dotnet'],'build','tests/SubscriptFixture/SubscriptFixture.csproj','-c','Release','--nologo',
         '-p:SubscriptArtifactsRoot='+str(root/'managed'),'-p:WrapperArtifactsRoot='+str(root/'consumer'),'-p:UseSharedCompilation=false','-nr:false'],'consumer-build')
    app=root/'consumer/SubscriptFixture/bin/Release/net10.0'
    binaries={p.name.casefold():p for p in (install/'bin').glob('*.dll')}
    binaries.update({p.name.casefold():p for p in (root/'native/bin').glob('*.dll')})
    for dependency in original_config['occt_feature_inputs']['dependencies']:
        for asset in dependency['native_assets']:
            p=Path(dependency['install_root'])/asset['path']
            assert sha256(p)==next(r['sha256'] for r in dependency['inventory']['files'] if r['path']==asset['path'])
            assert p.name.casefold() not in binaries;binaries[p.name.casefold()]=p
    pending=[m['bridge'].casefold()+'.dll' for m in plan['modules']];copied={}
    while pending:
        name=pending.pop()
        if name in copied:continue
        p=binaries[name];shutil.copyfile(p,app/p.name);copied[name]={'file':p.name,'source':str(p),'sha256':sha256(p)}
        for dependency in inspect(p)['dependencies']:
            key=dependency.casefold()
            if key in binaries:pending.append(key)
            elif key not in WINDOWS_SYSTEM|WINDOWS_CRT and not re.fullmatch(r'(?:api|ext)-ms-[a-z0-9-]+\.dll',key):raise ValueError('Unowned dependency: '+dependency)
    write_json(root/'deployment.json',{'files':list(copied.values())})
    run([tools['dotnet'],str(app/'SubscriptFixture.dll'),str(root/'runtime.json'),str(root/'loaded.json'),plan['abi_fingerprint']],'runtime')
    loaded=read_json(root/'loaded.json')
    for row in loaded['modules']:
        assert row['sha256']==copied[row['file'].casefold()]['sha256'] and Path(row['path']).resolve()==(app/row['file']).resolve()
    run([tools['dotnet'],'build','tools/ManagedContract/ManagedContract.csproj','-c','Release','--nologo',
         '-p:WrapperArtifactsRoot='+str(root/'contract'),'-p:UseSharedCompilation=false','-nr:false'],'metadata-build')
    assemblies={'OCCT.Wrapper.'+m['name']:app/('OCCT.Wrapper.'+m['name']+'.dll') for m in plan['modules']}
    run([tools['dotnet'],str(root/'contract/ManagedContract/bin/Release/net10.0/ManagedContract.dll'),str(root/'managed-contract.json'),*[str(p) for p in assemblies.values()]],'metadata')
    source=read_json(root/'bindings/generated-members.json')
    nr=native(plan,source,{m['name']:app/(m['bridge']+'.dll') for m in plan['modules']},'win-x64')
    mr=managed(plan,source,read_json(root/'managed-contract.json'),assemblies)
    rr=runtime(plan,nr,mr,read_json(root/'runtime.json'),loaded)
    for name,report in (('native',nr),('managed',mr),('runtime',rr)):write_json(root/(name+'-members.json'),report)
    assert not rr['scenario_failures'] and sum(r['complete_members'] for r in rr['counts'].values())==len(plan['members']), 'Some selected native member did not run'
    state.update(status='passed_category_only',native_counts=nr['counts'],runtime_counts=rr['counts'],loaded_native=len(loaded['modules']),iterations=10000,packages='not_run')
except BaseException as error:
    state.update(status='failed',error=type(error).__name__+': '+str(error))
    with (root/'failure.log').open('w',encoding='utf-8') as log:traceback.print_exc(file=log)
    raise
finally:
    state['finished_at']=now();write_json(root/'checks.json',state)
