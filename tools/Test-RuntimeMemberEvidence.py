from pathlib import Path
import argparse,os,sys,shutil
parser=argparse.ArgumentParser(description='Build and run a real SWIG/native/managed member evidence fixture; not production API coverage.')
parser.add_argument('--descriptor',type=Path,required=True)
parser.add_argument('--occt-install',type=Path,required=True)
parser.add_argument('--enum-abi-index',type=Path,required=True,help='Actual Clang index with measured bool/char/default enum ABI records')
parser.add_argument('--field-index',type=Path,required=True,help='Actual Clang index with canonical field declarations and measured read/write expressions')
parser.add_argument('--output',type=Path,required=True)
args=parser.parse_args()
workspace=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(workspace/'generator'))
from occtwrap.provenance import run_logged, tool_environment, now
from occtwrap.model import read_json,write_json,sha256
from occtwrap.member_evidence import native,managed,runtime
root=args.output.resolve()
root.mkdir(parents=True,exist_ok=False)
descriptor=read_json(args.descriptor)
if descriptor['rid']!='win-x64':raise ValueError('This fixture entry is qualified only for win-x64.')
install=args.occt_install.resolve(strict=True)
cmake_config=install/'lib/cmake/opencascade/OpenCASCADEConfig.cmake'
if not cmake_config.is_file():raise FileNotFoundError('Select an existing installed OCCT SDK: '+str(cmake_config))
enum_index=args.enum_abi_index.resolve(strict=True)
field_index=args.field_index.resolve(strict=True)
env=tool_environment(descriptor)
for key,name in [('TMP','temp'),('TEMP','temp'),('DOTNET_CLI_HOME','dotnet-home'),('NUGET_PACKAGES','nuget-cache')]:
 (root/name).mkdir(exist_ok=True); env[key]=str(root/name)
tools={name:Path(item['path']).as_posix() for name,item in descriptor['tools'].items()}
state={'status':'running','started_at':now(),'commands':[],'scope':'Synthetic SWIG category fixture with selected real OCCT calls; not production API coverage','selected_sdk':str(install),'enum_abi_index':str(enum_index),'enum_abi_index_sha256':sha256(enum_index),'field_index':str(field_index),'field_index_sha256':sha256(field_index)}
def run(command,label):
 print(label,flush=True)
 state['commands'].append(run_logged(command,workspace,env,root,label))
 write_json(root/'checks.json',state)
try:
 run([tools['python'],'-B','-m','unittest','discover','-s','tests/Generator.Tests','-v'],'generator-tests')
 run([tools['python'],'-B','tools/Test-SwigMemberEvidence.py','--swig',tools['swig'],'--swig-lib',descriptor['swig_library'],'--enum-abi-index',str(enum_index),'--field-index',str(field_index),'--output',str(root/'swig')],'swig')
 run([tools['cmake'],'-S',str(workspace/'tests/SwigMemberFixture'),'-B',str(root/'native'),'-G','Ninja','-DCMAKE_BUILD_TYPE=Release','-DCMAKE_PREFIX_PATH='+install.as_posix(),'-DOpenCASCADE_DIR='+cmake_config.parent.as_posix(),'-DCMAKE_FIND_USE_PACKAGE_REGISTRY=OFF','-DCMAKE_FIND_USE_SYSTEM_PACKAGE_REGISTRY=OFF','-DSWIG_FIXTURE_ROOT='+(root/'swig').as_posix(), *['-D'+var+'='+tools[name] for var,name in [('CMAKE_MAKE_PROGRAM','ninja'),('CMAKE_CXX_COMPILER','cxx'),('CMAKE_LINKER','linker'),('CMAKE_RC_COMPILER','rc'),('CMAKE_MT','mt')]]] ,'native-configure')
 run([tools['cmake'],'--build',str(root/'native'),'--parallel','1'],'native-build')
 run([tools['dotnet'],'build','tests/SwigMemberFixture/SwigMemberFixture.csproj','-c','Release','--nologo','-p:SwigFixtureRoot='+(root/'swig').as_posix(),'-p:WrapperArtifactsRoot='+(root/'managed').as_posix(),'-p:UseSharedCompilation=false','-nr:false'],'managed-build')
 app=root/'managed/SwigMemberFixture/bin/Release/net10.0'
 kernels=['TKernel.dll','TKMath.dll','TKG2d.dll','TKG3d.dll','TKGeomBase.dll']
 for path in [*list((root/'native/bin').glob('*.dll')),*[install/'bin'/name for name in kernels]]:
  shutil.copyfile(path,app/path.name)
 run([tools['dotnet'],str(app/'SwigMemberFixture.dll'),str(root/'runtime.json'),str(root/'loaded.json')],'runtime')
 run([tools['dotnet'],'build','tools/ManagedContract/ManagedContract.csproj','-c','Release','--nologo','-p:WrapperArtifactsRoot='+(root/'contract').as_posix(),'-p:UseSharedCompilation=false','-nr:false'],'metadata-build')
 assemblies={f'OCCT.Wrapper.{name}':app/f'OCCT.Wrapper.{name}.dll' for name in ('Foundation','Geometry')}
 run([tools['dotnet'],str(root/'contract/ManagedContract/bin/Release/net10.0/ManagedContract.dll'),str(root/'managed-contract.json'),*[str(p) for p in assemblies.values()]],'metadata')
 plan=read_json(root/'swig/binding-plan.json'); source=read_json(root/'swig/generated-members.json')
 n=native(plan,source,{name:app/f'OCCT.Wrapper.{name}.Native.dll' for name in ('Foundation','Geometry')},'win-x64')
 m=managed(plan,source,read_json(root/'managed-contract.json'),assemblies)
 write_json(root/'native-members.json',n);write_json(root/'managed-members.json',m)
 r=runtime(plan,n,m,read_json(root/'runtime.json'),read_json(root/'loaded.json'))
 write_json(root/'runtime-members.json',r)
 expected_members=len(plan['members']);expected_variants=sum(len(row['variants']) for row in plan['members'])
 if expected_members<111 or expected_variants<112:raise ValueError('Current fixture lost previously required members or variants.')
 if sum(x['complete_members'] for x in r['counts'].values())!=expected_members or sum(x['complete_variants'] for x in r['counts'].values())!=expected_variants: raise ValueError('Not every fixture variant was observed; acceptance counts are not reduced.')
 actual_kernels=[row for row in read_json(root/'loaded.json')['modules'] if row['file'] in kernels]
 if {row['file'] for row in actual_kernels}!=set(kernels) or any(row['sha256']!=sha256(install/'bin'/row['file']) for row in actual_kernels):raise ValueError('Actual Toolkit loads do not match all five selected SDK files.')
 write_json(root/'kernel-loads.json',{'status':'passed','selected_sdk':str(install),'modules':actual_kernels})
 state.update(status='passed',runtime_counts=r['counts'],expected_members=expected_members,expected_variants=expected_variants)
except BaseException as error:
 state.update(status='failed',error=str(error));raise
finally:
 state['finished_at']=now();write_json(root/'checks.json',state)


