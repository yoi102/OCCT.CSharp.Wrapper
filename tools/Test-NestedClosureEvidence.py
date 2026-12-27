"""Qualify a pristine private nested destructor needed by the public OCCT copy."""
from pathlib import Path
from types import SimpleNamespace
import argparse, json, os, re, shutil, sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'generator'))
from occtwrap.model import Header, read_json, write_json, sha256
from occtwrap.workspace_config import resolve_cache_root
from occtwrap.provenance import inventory, source_inventory, now, tool_environment, run_logged
from occtwrap.emit import emit
from occtwrap.clang_index import compiler_flags,index_batch,probe_traits
from occtwrap.linkage import verify_linkage
from occtwrap.__main__ import generate
from occtwrap.member_evidence import native, managed, runtime
from occtwrap.binary import inspect, WINDOWS_SYSTEM, WINDOWS_CRT
from occtwrap.native_symbols import functions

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
         'scope':'Real OpenGl_GraduatedTrihedron public copy and private defaulted Axis destructor via actual Clang source/header evidence and production emit/SWIG/native/managed/IL/runtime; no GL resources, full production or packages'}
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
    original_config=config
    fixture=workspace/'tests/NestedClosureFixture'
    original = read_json(bindings / 'discovery.json')
    header = next(h for h in original['headers'] if h['include'] == 'OpenGl_GraduatedTrihedron.hxx')
    own_header = Path(header['path']).resolve(strict=True)
    assert own_header.is_relative_to((origin / config['source_root']).resolve(strict=True))
    assert sha256(own_header) == header['sha256']
    header['path'] = str(own_header)
    base_header = next(h for h in original['headers'] if h['include'] == 'OpenGl_Element.hxx')
    config = read_json(workspace / 'generator/config/production.json')
    config['concrete_template_types'] = []; config['concrete_template_member_types'] = []  # This diagnostic uses its own bounded declaration index.
    config.pop('required_surface')
    config['type_owner_overrides'] = {}
    config['modules'] = [m for m in config['modules'] if m['name'] in ('Foundation','Rendering','D3DHost','All')]
    for module in config['modules']:
        module['depends_on'] = {'Foundation':[],'Rendering':['Foundation'],'D3DHost':['Rendering'],'All':['D3DHost']}[module['name']]
    discovery = {'modules':config['modules'],'headers':[base_header,header,{'path':str(fixture/'Fixture.hxx'),'include':'Fixture.hxx',
                 'toolkit':'TKD3DHost','package':'NestedClosureFixture','module':'D3DHost','sha256':sha256(fixture/'Fixture.hxx')}]}
    descriptor = read_json(args.descriptor)
    tools = {k:Path(v['path']).as_posix() for k,v in descriptor['tools'].items()}
    environment = tool_environment(descriptor)
    for key,name in (('TEMP','temp'),('TMP','temp'),('DOTNET_CLI_HOME','dotnet-home'),('NUGET_PACKAGES','nuget-cache')):
        (root/name).mkdir(exist_ok=True);environment[key]=str(root/name)
    def run(command,label):
        print(label,flush=True)
        state['commands'].append(run_logged(command,workspace,environment,root,label))
        write_json(root/'checks.json',state)
    os.environ.update(environment)
    flags={toolkit:compiler_flags(origin/original_config['compile_commands'],install,True,toolkit) for toolkit in ('TKernel','TKMath','TKOpenGl','TKD3DHost')}
    actual_header=Header(str(install/'include/opencascade'/header['include']),header['include'],'TKOpenGl',header['package'],'Rendering',header['sha256'])
    actual_base=Header(str(install/'include/opencascade'/base_header['include']),base_header['include'],'TKOpenGl',base_header['package'],'Rendering',base_header['sha256'])
    fixture_header=Header(str(fixture/'Fixture.hxx'),'Fixture.hxx','TKD3DHost','NestedClosureFixture','D3DHost',sha256(fixture/'Fixture.hxx'))
    assert sha256(Path(actual_header.path))==header['sha256']
    print('actual-clang-header-index',flush=True)
    fragment=index_batch([actual_base,actual_header,fixture_header],{str(Path(h.path).resolve()):h for h in (actual_base,actual_header,fixture_header)},tools['clang'],flags['TKOpenGl']+['-I'+str(fixture)],root/'index')
    records={r['qualified_name']:r for r in fragment['records'] if r['qualified_name'] in ('OpenGl_Element','OpenGl_GraduatedTrihedron','TrihedronFixture')}
    assert len(records)==3 and sha256(Path(actual_base.path))==base_header['sha256']
    traits=probe_traits(records,tools['clang'],flags['TKOpenGl']+['-I'+str(fixture)],root/'index')
    implementation={r['qualified_name']:r for r in fragment['implementation_records']}
    verify_linkage(install,'win-x64',{'TKernel':'Foundation','TKMath':'Foundation','TKOpenGl':'Rendering'},records,{},root/'index',implementation_records=implementation)
    records['OpenGl_GraduatedTrihedron']['methods']=[m for m in records['OpenGl_GraduatedTrihedron']['methods'] if m['kind'] in ('CXXConstructorDecl','CXXDestructorDecl')]
    records['OpenGl_Element']['methods']=[m for m in records['OpenGl_Element']['methods'] if m['kind']=='CXXDestructorDecl' or m['name'] in ('IsFillDrawMode','EstimatedDataSize','SynchronizeAspects')]
    index={'status':'indexed_not_generated_or_compiled','records':list(records.values()),'enums':[],'aliases':[], 'scopes':[],
           'implementation_records':list(implementation.values()),'toolkit_flags':flags,'type_traits':traits}
    write_json(root/'actual-index.json',index)
    source=own_header.with_suffix('.cxx')
    run([tools['clang'],*flags['TKOpenGl'],'-fsyntax-only','-fno-color-diagnostics','-Xclang','-ast-dump=json','-Xclang',
         '-ast-dump-filter=OpenGl_GraduatedTrihedron::Axis::~Axis',str(source)],'axis-source-ast')
    raw=(root/'axis-source-ast.log').read_text(encoding='utf-8');decoder=json.JSONDecoder();nodes=[]
    while raw.strip():
        raw=raw.lstrip();node,end=decoder.raw_decode(raw);nodes.append(node);raw=raw[end:]
    definitions=[n for n in nodes if n.get('explicitlyDefaulted')=='default' and Path(n['loc']['file']).resolve()==source.resolve()]
    assert len(definitions)==1
    definition=definitions[0];data=source.read_bytes();begin=definition['range']['begin']['offset']
    clang_end=definition['range']['end']['offset']+definition['range']['end']['tokLen'];end=data.index(b';',clang_end)+1
    assert data[clang_end:end].strip()==b'= default;'
    recipe=next(r for r in read_json(workspace/'generator/config/native-definitions.json')['win-x64'] if r['type']=='OpenGl_GraduatedTrihedron')
    selected=next(f for f in recipe['fragments'] if f['kind']=='private_nested_destructor')
    assert selected['begin']==begin and selected['end']==end and selected['clang_kind']==definition['kind']
    assert selected['native_symbol']==definition['mangledName'] and selected['explicitly_defaulted']==definition['explicitlyDefaulted']
    state['actual_source_ast']={'path':str(root/'axis-source-ast.log'),'sha256':sha256(root/'axis-source-ast.log'),'begin':begin,'end':end,
                                'source_sha256':sha256(source),'definition':data[begin:end].decode('utf-8')}
    output = root/'bindings'
    plan = emit(workspace,config,discovery,index,output)
    # The implicit copy is a generated helper, not an indexed explicit OCCT
    # declaration. Test it directly without adding a fabricated API member.
    assert 'OpenGl_GraduatedTrihedron(const OpenGl_GraduatedTrihedron& other);' in (output/'interfaces/Rendering.i').read_text(encoding='utf-8')
    definitions = next(m for m in plan['modules'] if m['name']=='Rendering')['native_definitions']
    assert len(definitions)==1 and len(definitions[0]['methods'])==1
    for module in plan['modules']:
        module.setdefault('native_compilation',{}).setdefault('include_directories',[]).append(str(fixture))
    # No generated output edits: the plan and source inputs go through the normal
    # production generation/publication and native target authoring functions.
    generate(workspace,output,config,discovery,plan,SimpleNamespace(swig=tools['swig'],swig_lib=descriptor['swig_library'],
             swig_jobs=1,publish='generated/production',diagnostic_swig_xml=False))
    generated=workspace/'generated/production'
    state['native_definitions']=definitions
    run([tools['cmake'],'-S',str(workspace),'-B',str(root/'native'),'-G','Ninja','-DCMAKE_BUILD_TYPE=Release',
         '-DCMAKE_PREFIX_PATH='+install.as_posix(),'-DOpenCASCADE_DIR='+(install/'lib/cmake/opencascade').as_posix(),
         '-DCMAKE_FIND_USE_PACKAGE_REGISTRY=OFF','-DCMAKE_FIND_USE_SYSTEM_PACKAGE_REGISTRY=OFF',
         '-DWRAPPER_OCCT_COMPONENTS=FoundationClasses;ModelingData;ModelingAlgorithms;Visualization','-DWRAPPER_GENERATED_ROOT='+generated.as_posix(),
         *['-D'+var+'='+tools[name] for var,name in [('CMAKE_MAKE_PROGRAM','ninja'),('CMAKE_CXX_COMPILER','cxx'),('CMAKE_LINKER','linker'),('CMAKE_RC_COMPILER','rc'),('CMAKE_MT','mt')]]],'native-configure')
    run([tools['cmake'],'--build',str(root/'native'),'--parallel','2'],'native-build')
    objects=list((root/'native').rglob('OpenGl_GraduatedTrihedron_closure.cxx.obj'))
    assert len(objects)==1
    run([tools['linker'],'/dump','/symbols',str(objects[0])],'closure-object-symbols')
    defined=[]
    for line in (root/'closure-object-symbols.log').read_text(encoding='utf-8').splitlines():
        if 'UNDEF' not in line and 'External' in line and ' | ' in line:
            symbol=line.split(' | ',1)[1].split()[0]
            if 'OpenGl_GraduatedTrihedron' in symbol:defined.append(symbol)
    assert defined and all('Axis@OpenGl_GraduatedTrihedron' in symbol and symbol.startswith(('??1','??_D')) for symbol in defined),defined
    state['closure_defined_owner_symbols']=defined
    image=root/'native/bin/OCCT.Wrapper.Rendering.Native.dll'
    user=root/'native/bin/OCCT.Wrapper.D3DHost.Native.dll'
    symbol='??1Axis@OpenGl_GraduatedTrihedron@@QEAA@XZ'
    assert symbol in functions(image)['functions'] and symbol not in functions(user)['functions']
    assert 'occt.wrapper.rendering.native.dll' in {name.casefold() for name in inspect(user)['dependencies']}
    run([tools['linker'],'/dump','/imports',str(user)],'dependent-native-imports')
    assert symbol in (root/'dependent-native-imports.log').read_text(encoding='utf-8')
    state['cross_bridge_symbol']={'symbol':symbol,'unique_owner':str(image),'consumer':str(user),'actual_import':'passed'}
    state['implicit_copy_helper']='Actual C# constructor executed; not counted as an explicit indexed native declaration'
    run([tools['dotnet'],'build','tests/NestedClosureFixture/NestedClosureFixture.csproj','-c','Release','--nologo',
         '-p:NestedClosureGeneratedRoot='+str(generated),'-p:WrapperArtifactsRoot='+str(root/'managed'),'-p:UseSharedCompilation=false','-nr:false'],'managed-build')
    app=root/'managed/NestedClosureFixture/bin/Release/net10.0'
    binaries={p.name.casefold():p for p in (install/'bin').glob('*.dll')}
    binaries.update({p.name.casefold():p for p in (root/'native/bin').glob('*.dll')})
    for dependency in original_config['occt_feature_inputs']['dependencies']:
        for asset in dependency['native_assets']:
            path=Path(dependency['install_root'])/asset['path']
            assert sha256(path)==next(r['sha256'] for r in dependency['inventory']['files'] if r['path']==asset['path'])
            assert path.name.casefold() not in binaries;binaries[path.name.casefold()]=path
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
    run([tools['dotnet'],str(app/'NestedClosureFixture.dll'),str(root/'runtime.json'),str(root/'loaded.json'),plan['abi_fingerprint'],str(root/'deployment.json')],'runtime')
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
    state.update(status='passed_private_nested_destructor_copy_only',runtime_counts=rr['counts'],iterations=10000,loaded_native=len(loaded['modules']),packages='not_run')
except BaseException as error:
    state.update(status='failed',error=type(error).__name__+': '+str(error));raise
finally:
    state['finished_at']=now();write_json(root/'checks.json',state)
