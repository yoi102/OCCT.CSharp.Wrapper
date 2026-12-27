"""Build UTF-8 protocol/fault probes through the production typemaps."""
from pathlib import Path
import argparse, shutil, sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'generator'))
from occtwrap.model import Record, Method, Parameter, read_json, write_json, sha256
from occtwrap.workspace_config import resolve_cache_root
from occtwrap.provenance import inventory, source_inventory, now, tool_environment, run_logged
from occtwrap.emit import _value, _namespace
from occtwrap.policy import Policy
from occtwrap.member_evidence import generated as generated_members, native, managed, runtime

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--descriptor',type=Path,required=True)
parser.add_argument('--sdk-run',type=Path,required=True)
parser.add_argument('--output',type=Path,required=True)
parser.add_argument('--repro',action='store_true',help='Build only the original truncation/replacement/input regression probes')
args=parser.parse_args();workspace=Path(__file__).resolve().parents[1];root=args.output.resolve()
allowed=resolve_cache_root(workspace)
if not workspace.is_relative_to(allowed) or not root.is_relative_to(allowed) or root==allowed:raise ValueError('Use an isolated new configured cache workspace/output')
root.mkdir(exist_ok=False)
state={'status':'started','started_at':now(),'commands':[],'modes':[],'source_fingerprint':source_inventory(workspace)['fingerprint'],
       'scope':'UTF-8 protocol and allocation/exception fixture through actual SWIG/native/managed, plus selected real OCCT string adapters; not full API or package acceptance'}
write_json(root/'checks.json',state)
try:
    sdk_run=args.sdk_run.resolve(strict=True);origin=sdk_run.parents[2];config=read_json(sdk_run/'production-config.json');install=origin/config['install_root']
    sdk=read_json(sdk_run/'occt-install-inventory.json')
    assert sdk['status']=='built_installed_and_inventory_captured' and inventory(install)==sdk['inventory']
    for stage in ('occt-build','occt-install'):assert read_json(sdk_run/(stage+'.command.json'))['exit_code']==0
    state['sdk_inventory']={'path':str(sdk_run/'occt-install-inventory.json'),'sha256':sha256(sdk_run/'occt-install-inventory.json')}
    descriptor=read_json(args.descriptor);assert descriptor['rid']=='win-x64'
    tools={k:Path(v['path']).as_posix() for k,v in descriptor['tools'].items()};environment=tool_environment(descriptor)
    for key,name in (('TEMP','temp'),('TMP','temp'),('DOTNET_CLI_HOME','dotnet-home'),('NUGET_PACKAGES','nuget-cache')):
        (root/name).mkdir(exist_ok=True);environment[key]=str(root/name)
    def run(command,label):
        print(label,flush=True);state['commands'].append(run_logged(command,workspace,environment,root,label));write_json(root/'checks.json',state)
    owner=Record('Utf8Owner','Utf8Owner','Fixture.hxx','Foundation',copyable=True,nothrow_destructible=True)
    methods=[Method(name,'FunctionDecl',result,parameters,'Utf8Fixture::'+name+'('+','.join(p.type for p in parameters)+')',static=True)
             for name,result,parameters in [('EchoValue','std::string',[Parameter('text','std::string')]),
                 ('EchoReference','std::string',[Parameter('text','const std::string &')]),
                 ('BorrowReference','const std::string &',[Parameter('text','const std::string &')]),
                 ('Embedded','std::string',[]),('Malformed','std::string',[]),('MalformedVariant','std::string',[Parameter('index','int')]),('CString','std::string',[Parameter('text','const char *')]),
                 ('Fail','std::string',[Parameter('fail','bool')])]]
    owner_methods=[Method('Utf8Owner','CXXConstructorDecl','',[Parameter('text','std::string')],'Utf8Owner::Utf8Owner(std::string)'),
                   Method('Value','CXXMethodDecl','std::string',[],'Utf8Owner::Value() const',const=True),
                   Method('Text','CXXMethodDecl','const std::string &',[],'Utf8Owner::Text() const',const=True)]
    records=[owner]
    if args.repro:methods=[m for m in methods if m.name in ('EchoValue','Embedded','Malformed')]
    else:
        index_path=origin/config['install_root'].rsplit('/',1)[0]/'bindings/index.json'
        actual=read_json(index_path)
        for name in ('TCollection_ExtendedString','TCollection_AsciiString'):
            record=next(r for r in actual['records'] if r['qualified_name']==name)
            record['methods']=[m for m in record['methods'] if m['name']=='Length'];records.append(Record.from_json(record))
        state['actual_index']={'path':str(index_path),'sha256':sha256(index_path)}
    policy=Policy({'exclude_types':[],'type_policy':{'transient_root':'Standard_Transient'}},records,[])
    support=[];lines=['%module OCCTFoundation','%include "common/AutoSafety.i"','%include "common/Scalars.i"','%include "common/Utf8.i"','%{','#include "Fixture.hxx"','%}','%nodefaultctor;','%nodefaultdtor;']
    bindings=[policy.method(None,m) for m in methods]
    if any(b.reason for b in bindings):raise ValueError('UTF-8 fixture methods were rejected: '+str([b.reason for b in bindings]))
    lines+=_namespace({'name':'Utf8Fixture','module':'Foundation'},bindings,support)
    if not args.repro:
        bindings=[policy.method(owner,m) for m in owner_methods]
        if any(b.reason for b in bindings):raise ValueError('UTF-8 owner methods were rejected: '+str([b.reason for b in bindings]))
        lines+=_value(owner,bindings,{},support,'OCCTBinding::DefaultOwnerPolicy')
        for record in records[1:]:
            bindings=[policy.method(record,m) for m in record.methods]
            assert all(b.reason is None for b in bindings)
            lines+=_value(record,bindings,{},support,'OCCTBinding::DefaultOwnerPolicy')
        lines+=['%include "common/Strings.i"','%{','#include "FixtureAllocator.hxx"','%}',
                '%inline %{ void Utf8InstallAllocator() { FixtureAllocator::Install(); } void Utf8ArmNewFault(int index) { FixtureAllocator::ArmNew(index); } '
                'void Utf8ArmMallocFault(int index) { FixtureAllocator::ArmMalloc(index); } '
                'int Utf8NewCalls() { return FixtureAllocator::NewCalls(); } int Utf8MallocCalls() { return FixtureAllocator::MallocCalls(); } '
                'int Utf8TrackedNewLive() { return FixtureAllocator::TrackedNewLive(); } int Utf8MallocLive() { return FixtureAllocator::MallocLive(); } '
                'int Utf8AnsiCodePage() { return FixtureAllocator::AnsiCodePage(); } '
                'void Utf8ArgumentDiagnostic() { SWIG_CSharpSetPendingExceptionArgument(SWIG_CSharpArgumentException, Utf8Fixture::ArgumentMessage(), Utf8Fixture::ArgumentName()); } '
                'int Utf8BodyCalls() { return Utf8Fixture::calls.load(); } int Utf8Owners() { return Utf8Fixture::owners.load(); } %}']
    abi=state['source_fingerprint']
    lines+=['%inline %{ void OcctWrapperBeginMemberTrace() { OCCTBinding::BeginMemberTrace(); } '
            'std::string OcctWrapperEndMemberTrace() { return OCCTBinding::EndMemberTrace(); } std::string Utf8FixtureAbi() { return "'+abi+'"; } %}']
    generated=root/'generated';(generated/'cpp/Foundation').mkdir(parents=True);(generated/'csharp/Foundation').mkdir(parents=True)
    interface=root/'Utf8.i';interface.write_text('\n'.join(lines)+'\n',encoding='utf-8')
    plan={'abi_fingerprint':abi,'scope':state['scope'],'members':support,'modules':[{'name':'Foundation','bridge':'OCCT.Wrapper.Foundation.Native'}]}
    write_json(root/'binding-plan.json',plan)
    run([tools['swig'],'-c++','-csharp','-namespace','OCCT','-dllimport','OCCT.Wrapper.Foundation.Native',
         '-I'+str(workspace/'generator/interfaces'),'-outdir',str(generated/'csharp/Foundation'),'-o',str(generated/'cpp/Foundation/Foundation_wrap.cxx'),str(interface)],'swig')
    source=generated_members(plan,generated,root);assert source['status']=='generated_members_attributed';write_json(root/'generated-members.json',source)
    run([tools['cmake'],'-S',str(workspace/'tests/Utf8FaultFixture'),'-B',str(root/'native'),'-G','Ninja','-DCMAKE_BUILD_TYPE=Release',
         '-DCMAKE_POLICY_DEFAULT_CMP0091=NEW','-DCMAKE_MSVC_RUNTIME_LIBRARY=MultiThreadedDLL','-DUTF8_FAULT_GENERATED='+generated.as_posix(),
         '-DUTF8_FAULT_OCCT_INCLUDE='+(install/'include/opencascade').as_posix(),'-DUTF8_FAULT_TKERNEL='+(install/'lib/TKernel.lib').as_posix(),
         '-DUTF8_FAULT_REPRO='+('ON' if args.repro else 'OFF'),
         *['-D'+var+'='+tools[key] for var,key in [('CMAKE_MAKE_PROGRAM','ninja'),('CMAKE_CXX_COMPILER','cxx'),('CMAKE_LINKER','linker'),('CMAKE_RC_COMPILER','rc'),('CMAKE_MT','mt')]]],'native-configure')
    run([tools['cmake'],'--build',str(root/'native'),'--parallel','1'],'native-build')
    run([tools['dotnet'],'build','tests/Utf8FaultFixture/Utf8FaultFixture.csproj','-c','Release','--nologo','-p:Utf8FaultGeneratedRoot='+str(generated),
         '-p:Utf8FaultRepro='+str(args.repro).lower(),'-p:WrapperArtifactsRoot='+str(root/'managed'),'-p:UseSharedCompilation=false','-nr:false'],'managed-build')
    app=root/'managed/Utf8FaultFixture/bin/Release/net10.0'
    for p in (root/'native/bin/OCCT.Wrapper.Foundation.Native.dll',install/'bin/TKernel.dll'):shutil.copyfile(p,app/p.name)
    if args.repro:
        for mode in ('embedded-output','embedded-input','malformed-output'):
            try:run([tools['dotnet'],str(app/'Utf8FaultFixture.dll'),mode,str(root/(mode+'.json'))],mode)
            except RuntimeError:
                state['commands'].append(read_json(root/(mode+'.command.json')))
            state['modes'].append(read_json(root/(mode+'.json')))
        state['status']='passed' if all(m['status']=='passed' for m in state['modes']) else 'failed'
    else:
        run([tools['dotnet'],'build','tools/ManagedContract/ManagedContract.csproj','-c','Release','--nologo','-p:WrapperArtifactsRoot='+str(root/'contract'),'-p:UseSharedCompilation=false','-nr:false'],'metadata-build')
        assemblies={'OCCT.Wrapper.Foundation':app/'OCCT.Wrapper.Foundation.dll'}
        run([tools['dotnet'],str(root/'contract/ManagedContract/bin/Release/net10.0/ManagedContract.dll'),str(root/'managed-contract.json'),*[str(p) for p in assemblies.values()]],'metadata')
        nr=native(plan,source,{'Foundation':app/'OCCT.Wrapper.Foundation.Native.dll'},'win-x64');mr=managed(plan,source,read_json(root/'managed-contract.json'),assemblies)
        write_json(root/'native-members.json',nr);write_json(root/'managed-members.json',mr)
        modes=('normal','input-value','input-reference','value-copy','reference-copy','borrowed-copy','constructor-input','constructor-object','constructor-copy','owner-result','malloc-value','malloc-reference')
        for mode in modes:
            run([tools['dotnet'],str(app/'Utf8FaultFixture.dll'),mode,str(root/(mode+'.json')),str(root/(mode+'-loaded.json')),abi],mode)
            result=read_json(root/(mode+'.json'));loaded=read_json(root/(mode+'-loaded.json'))
            for row in loaded['modules']:
                assert Path(row['path']).resolve()==(app/row['file']).resolve() and row['sha256']==sha256(app/row['file'])
            rr=runtime(plan,nr,mr,result,loaded);write_json(root/(mode+'-members.json'),rr)
            assert not rr['scenario_failures'] and sum(c['complete_members'] for c in rr['counts'].values())==len(support)
            state['modes'].append({'mode':mode,'status':'passed','iterations':result['iterations']})
        state.update(status='passed_category_only',compiled_counts=nr['counts'],loaded_native=2)
except BaseException as error:
    state.update(status='failed',error=type(error).__name__+': '+str(error));raise
finally:
    state['finished_at']=now();write_json(root/'checks.json',state)
raise SystemExit(0 if state['status'] in ('passed','passed_category_only') else 1)
