"""Qualify reviewed owned OCCT string storage in actual and synthetic nested values."""
from pathlib import Path
from types import SimpleNamespace
import argparse,copy,os,re,shutil,sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'generator'))
from occtwrap.model import Header,read_json,write_json,sha256
from occtwrap.workspace_config import resolve_cache_root
from occtwrap.provenance import inventory,source_inventory,now,tool_environment,run_logged
from occtwrap.emit import emit
from occtwrap.clang_index import compiler_flags,index_batch,probe_traits
from occtwrap.field_traits import probe_fields
from occtwrap.__main__ import generate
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
       'scope':'Exact reviewed OCCT Ascii/Extended string owned storage embedded in actual Graphic3d shader variable and synthetic nested value, with cross-module SWIG/native/managed/IL/runtime and wrapper allocation faults; no blanket raw pointers/full production/package acceptance'}
write_json(root/'checks.json',state)
try:
    sdk_run=args.sdk_run.resolve(strict=True);origin=sdk_run.parents[2];original_config=read_json(sdk_run/'production-config.json')
    install=origin/original_config['install_root'];sdk=read_json(sdk_run/'occt-install-inventory.json')
    assert sdk['status']=='built_installed_and_inventory_captured' and inventory(install)==sdk['inventory']
    for label in ('occt-build','occt-install'):assert read_json(sdk_run/(label+'.command.json'))['exit_code']==0
    state['sdk_inventory']={'path':str(sdk_run/'occt-install-inventory.json'),'sha256':sha256(sdk_run/'occt-install-inventory.json')}
    bindings=install.parent/'bindings';actual=read_json(bindings/'index.json')
    names=('TCollection_AsciiString','TCollection_ExtendedString','Graphic3d_ShaderObject::ShaderVariable')
    records={name:copy.deepcopy(next(r for r in actual['records'] if r['qualified_name']==name)) for name in names}
    ascii_signatures={'TCollection_AsciiString::TCollection_AsciiString()',
                      'TCollection_AsciiString::TCollection_AsciiString(const char *const)',
                      'TCollection_AsciiString::TCollection_AsciiString(const TCollection_AsciiString &)',
                      'TCollection_AsciiString::~TCollection_AsciiString()', 'TCollection_AsciiString::Clear()',
                      'TCollection_AsciiString::Length() const','TCollection_AsciiString::IsEqual(const TCollection_AsciiString &) const'}
    wide_signatures={'TCollection_ExtendedString::TCollection_ExtendedString()',
                     'TCollection_ExtendedString::TCollection_ExtendedString(const char *const,const bool)',
                     'TCollection_ExtendedString::TCollection_ExtendedString(const TCollection_ExtendedString &)',
                     'TCollection_ExtendedString::~TCollection_ExtendedString()', 'TCollection_ExtendedString::Clear()',
                     'TCollection_ExtendedString::Length() const','TCollection_ExtendedString::IsEqual(const TCollection_ExtendedString &) const'}
    for name,signatures in (('TCollection_AsciiString',ascii_signatures),('TCollection_ExtendedString',wide_signatures)):
        records[name]['methods']=[m for m in records[name]['methods'] if m['signature'] in signatures]
        assert {m['signature'] for m in records[name]['methods']}==signatures
    shader=records[names[2]];shader['methods']=[m for m in shader['methods'] if m['kind'] in ('CXXConstructorDecl','CXXDestructorDecl')]
    fixture=workspace/'tests/OwnedStringFixture'
    index={'status':'indexed_not_generated_or_compiled','records':list(records.values()),'enums':[],'aliases':[],'scopes':[]}
    state['actual_index']={'path':str(bindings/'index.json'),'sha256':sha256(bindings/'index.json')}
    original=read_json(bindings/'discovery.json');headers=[]
    for name in ('TCollection_AsciiString.hxx','TCollection_ExtendedString.hxx','Graphic3d_ShaderObject.hxx'):
        header=copy.deepcopy(next(h for h in original['headers'] if h['include']==name))
        assert sha256(Path(header['path']))==header['sha256'] and sha256(install/'include/opencascade'/name)==header['sha256']
        headers.append(header)
    headers.append({'path':str(fixture/'Fixture.hxx'),'include':'Fixture.hxx','toolkit':'TKService','package':'OwnedStringFixture','module':'Visualization','sha256':sha256(fixture/'Fixture.hxx')})
    config=read_json(workspace/'generator/config/production.json');config['concrete_template_types']=[]; config['concrete_template_member_types'] = [];config.pop('required_surface');config['type_owner_overrides']={}
    config['modules']=[m for m in config['modules'] if m['name'] in ('Foundation','Visualization','All')]
    for m in config['modules']:
        m['depends_on']=[] if m['name']=='Foundation' else ['Visualization'] if m['name']=='All' else ['Foundation']
        if m['name']=='Visualization':m['toolkits']=['TKService']
    discovery={'modules':config['modules'],'headers':headers,'toolkit_kinds':original['toolkit_kinds']}
    descriptor=read_json(args.descriptor);tools={k:Path(v['path']).as_posix() for k,v in descriptor['tools'].items()};environment=tool_environment(descriptor)
    for key,name in (('TEMP','temp'),('TMP','temp'),('DOTNET_CLI_HOME','dotnet-home'),('NUGET_PACKAGES','nuget-cache')):
        (root/name).mkdir(exist_ok=True);environment[key]=str(root/name)
    def run(command,label):
        print(label,flush=True);state['commands'].append(run_logged(command,workspace,environment,root,label));write_json(root/'checks.json',state)
    os.environ.update(environment)
    fixture_header=Header(str(fixture/'Fixture.hxx'),'Fixture.hxx','TKService','OwnedStringFixture','Visualization',sha256(fixture/'Fixture.hxx'))
    flags=compiler_flags(origin/original_config['compile_commands'],install,True,'TKService')+['-I'+str(fixture)]
    print('actual-clang-fixture-index',flush=True)
    fragment=index_batch([fixture_header],{str(Path(fixture_header.path).resolve()):fixture_header},tools['clang'],flags,root/'index')
    selected={'OwnedStringFixture','OwnedStringFixture::Box','OwnedStringFixture::Borrowed'}
    fixture_records={r['qualified_name']:r for r in fragment['records'] if r['qualified_name'] in selected}
    assert fixture_records.keys()==selected
    probe_traits(fixture_records,tools['clang'],flags,root/'index');probe_fields(fixture_records,tools['clang'],flags,root/'index')
    index['records']+=list(fixture_records.values());write_json(root/'actual-index.json',index)
    output=root/'bindings';plan=emit(workspace,config,discovery,index,output)
    assert {r['type'] for r in plan['owned_storage_contracts']}=={'TCollection_AsciiString','TCollection_ExtendedString'}
    assert 'Graphic3d_ShaderObject::ShaderVariable' in plan['type_owners'] and 'OwnedStringFixture::Box' in plan['type_owners']
    assert 'OwnedStringFixture::Borrowed' not in plan['type_owners']
    for m in plan['modules']:m.setdefault('native_compilation',{}).setdefault('include_directories',[]).append(str(fixture))
    state['owned_storage_contracts']=plan['owned_storage_contracts']
    generate(workspace,output,config,discovery,plan,SimpleNamespace(swig=tools['swig'],swig_lib=descriptor['swig_library'],swig_jobs=1,publish='generated/production',diagnostic_swig_xml=False))
    generated=workspace/'generated/production'
    run([tools['cmake'],'-S',str(workspace),'-B',str(root/'native'),'-G','Ninja','-DCMAKE_BUILD_TYPE=Release',
         '-DCMAKE_PROJECT_INCLUDE='+str(fixture/'AllocatorPlan.cmake'),
         '-DCMAKE_PREFIX_PATH='+install.as_posix(),'-DOpenCASCADE_DIR='+(install/'lib/cmake/opencascade').as_posix(),
         '-DCMAKE_FIND_USE_PACKAGE_REGISTRY=OFF','-DCMAKE_FIND_USE_SYSTEM_PACKAGE_REGISTRY=OFF',
         '-DWRAPPER_OCCT_COMPONENTS=FoundationClasses;ModelingData;ModelingAlgorithms;Visualization',
         '-DWRAPPER_GENERATED_ROOT='+generated.as_posix(),
         *['-D'+var+'='+tools[key] for var,key in [('CMAKE_MAKE_PROGRAM','ninja'),('CMAKE_CXX_COMPILER','cxx'),('CMAKE_LINKER','linker'),('CMAKE_RC_COMPILER','rc'),('CMAKE_MT','mt')]]],'native-configure')
    run([tools['cmake'],'--build',str(root/'native'),'--parallel','2'],'native-build')
    run([tools['dotnet'],'build','tests/OwnedStringFixture/OwnedStringFixture.csproj','-c','Release','--nologo','-p:OwnedStringGeneratedRoot='+str(generated),
         '-p:WrapperArtifactsRoot='+str(root/'managed'),'-p:UseSharedCompilation=false','-nr:false'],'managed-build')
    app=root/'managed/OwnedStringFixture/bin/Release/net10.0'
    binaries={p.name.casefold():p for p in (install/'bin').glob('*.dll')};binaries.update({p.name.casefold():p for p in (root/'native/bin').glob('*.dll')})
    for dependency in original_config['occt_feature_inputs']['dependencies']:
        for asset in dependency['native_assets']:
            p=Path(dependency['install_root'])/asset['path']
            assert sha256(p)==next(row['sha256'] for row in dependency['inventory']['files'] if row['path']==asset['path'])
            assert p.name.casefold() not in binaries;binaries[p.name.casefold()]=p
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
    run([tools['dotnet'],str(app/'OwnedStringFixture.dll'),str(root/'runtime.json'),str(root/'loaded.json'),plan['abi_fingerprint']],'runtime')
    loaded=read_json(root/'loaded.json')
    assert {r['file'].casefold() for r in loaded['modules']}==set(copied)
    for row in loaded['modules']:assert row['sha256']==copied[row['file'].casefold()]['sha256'] and Path(row['path']).resolve()==(app/row['file']).resolve()
    run([tools['dotnet'],'build','tools/ManagedContract/ManagedContract.csproj','-c','Release','--nologo','-p:WrapperArtifactsRoot='+str(root/'contract'),'-p:UseSharedCompilation=false','-nr:false'],'metadata-build')
    assemblies={'OCCT.Wrapper.'+m['name']:app/('OCCT.Wrapper.'+m['name']+'.dll') for m in plan['modules']}
    run([tools['dotnet'],str(root/'contract/ManagedContract/bin/Release/net10.0/ManagedContract.dll'),str(root/'managed-contract.json'),*[str(p) for p in assemblies.values()]],'metadata')
    source=read_json(output/'generated-members.json');nr=native(plan,source,{m['name']:app/(m['bridge']+'.dll') for m in plan['modules']},'win-x64')
    mr=managed(plan,source,read_json(root/'managed-contract.json'),assemblies);rr=runtime(plan,nr,mr,read_json(root/'runtime.json'),loaded)
    for name,result in (('native',nr),('managed',mr),('runtime',rr)):write_json(root/(name+'-members.json'),result)
    assert not rr['scenario_failures'] and sum(c['complete_members'] for c in rr['counts'].values())==len(plan['members'])
    state.update(status='passed_owned_string_nested_category_only',runtime_counts=rr['counts'],iterations=10000,loaded_native=len(loaded['modules']),
                 outstanding_allocations=0,actual_allocator_faults=read_json(root/'runtime.json')['allocator_faults'],packages='not_run')
except BaseException as error:
    state.update(status='failed',error=type(error).__name__+': '+str(error));raise
finally:
    state['finished_at']=now();write_json(root/'checks.json',state)
