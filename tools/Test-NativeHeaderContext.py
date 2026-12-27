"""Compile original WNT/OpenGl headers through product configure_bridge."""
from pathlib import Path
import argparse,re,sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'generator'))
from occtwrap.model import read_json,write_json,sha256
from occtwrap.workspace_config import resolve_cache_root
from occtwrap.provenance import tool_environment,run_logged,source_inventory,now

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--descriptor',type=Path,required=True)
parser.add_argument('--occt-install',type=Path,required=True)
parser.add_argument('--output',type=Path,required=True)
parser.add_argument('--cmake-source',type=Path,help='Optional preserved pre-fix source snapshot for reproduction')
parser.add_argument('--expect-redefinition',action='store_true')
args=parser.parse_args();workspace=Path(__file__).resolve().parents[1];root=args.output.resolve()
source=(args.cmake_source or workspace).resolve(strict=True)
allowed=resolve_cache_root(workspace)
if not all(p.is_relative_to(allowed) and p!=allowed for p in (workspace,root,source)):
    raise ValueError('Use configured cache source snapshots and output')
root.mkdir(exist_ok=False);descriptor=read_json(args.descriptor)
tools={key:Path(value['path']).as_posix() for key,value in descriptor['tools'].items()}
environment=tool_environment(descriptor)
fixture=workspace/'tests/NativeHeaderContext'
state={'status':'in_progress','started_at':now(),'scope':'Actual product configure_bridge and unmodified WNT/OpenGl header compilation only; no SWIG/API runtime or package claim',
       'commands':[],'source_fingerprint':source_inventory(workspace)['fingerprint'],
       'cmake_source':str(source),'cmake_sha256':sha256(source/'CMakeLists.txt'),
       'fixture_inputs':[{'path':str(p),'sha256':sha256(p)} for p in sorted(fixture.iterdir()) if p.is_file()]}
write_json(root/'checks.json',state)
def run(command,label):
    print(label,flush=True);state['commands'].append(run_logged(command,workspace,environment,root,label));write_json(root/'checks.json',state)
try:
    install=args.occt_install.resolve(strict=True)
    discovery_path=install.parent/'bindings/discovery.json'
    headers=[h for h in read_json(discovery_path)['headers'] if h['include'] in ('WNT_Dword.hxx','OpenGl_GlTypes.hxx')]
    assert len(headers)==2
    for header in headers:assert sha256(Path(header['path']))==header['sha256']
    state['original_headers']=headers
    directories=';'.join(str(Path(h['path']).parent).replace('\\','/') for h in headers)
    run([tools['cmake'],'-S',str(source),'-B',str(root/'native'),'-G','Ninja','-DCMAKE_BUILD_TYPE=Release',
         '-DCMAKE_PREFIX_PATH='+install.as_posix(),'-DOpenCASCADE_DIR='+(install/'lib/cmake/opencascade').as_posix(),
         '-DCMAKE_FIND_USE_PACKAGE_REGISTRY=OFF','-DCMAKE_FIND_USE_SYSTEM_PACKAGE_REGISTRY=OFF','-DCMAKE_EXPORT_COMPILE_COMMANDS=ON',
         '-DWRAPPER_OCCT_COMPONENTS=FoundationClasses;ModelingData;ModelingAlgorithms;Visualization','-DWRAPPER_GENERATED_ROOT='+fixture.as_posix(),
         '-DHEADER_CONTEXT_INCLUDE_DIRS='+directories,
         *['-D'+var+'='+tools[key] for var,key in [('CMAKE_MAKE_PROGRAM','ninja'),('CMAKE_CXX_COMPILER','cxx'),('CMAKE_LINKER','linker'),('CMAKE_RC_COMPILER','rc'),('CMAKE_MT','mt')]]],'configure')
    run([tools['cmake'],'--build',str(root/'native'),'--parallel','2'],'build')
    warnings=re.findall(r'warning (C\d+)',(root/'build.log').read_text(encoding='utf-8-sig'))
    if args.expect_redefinition:
        assert warnings==['C4005','C4005'],warnings
    else:assert not warnings,warnings
    state.update(status='passed_reproduction_only' if args.expect_redefinition else 'passed_header_context_only',warnings=warnings,
                 compile_commands={'path':str(root/'native/compile_commands.json'),'sha256':sha256(root/'native/compile_commands.json')})
except BaseException as error:
    state.update(status='failed',error=type(error).__name__+': '+str(error));raise
finally:
    state['finished_at']=now();write_json(root/'checks.json',state)
