"""Verify the raw-storage native core; SWIG/C#/production remain separate."""
from pathlib import Path
import argparse
import os
import re
import shutil
import sys

workspace = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(workspace/'generator'))
from occtwrap.model import read_json, write_json, sha256
from occtwrap.workspace_config import resolve_cache_root
from occtwrap.provenance import inventory, source_inventory, now, tool_environment, verify_tools, run_logged
from occtwrap.toolchain_migration import verify_native_input_lock
from occtwrap.binary import inspect, WINDOWS_SYSTEM, WINDOWS_CRT

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--descriptor', type=Path, required=True)
parser.add_argument('--sdk-run', type=Path, required=True)
parser.add_argument('--output', type=Path, required=True)
args = parser.parse_args()
allowed = resolve_cache_root(workspace)
root = args.output.resolve()
if not workspace.is_relative_to(allowed) or not root.is_relative_to(allowed) or root == allowed:
    raise ValueError('Use a fresh isolated configured cache source/output workspace')
root.mkdir(exist_ok=False)
state = {'status': 'in_progress', 'started_at': now(), 'source_fingerprint': source_inventory(workspace)['fingerprint'],
         'scope': 'Native raw-storage core with actual frozen OCCT allocation functions; no SWIG/C#/public API admission',
         'commands': [], 'production_selected': False, 'swig': 'not_run', 'managed': 'not_run', 'packages': 'not_run'}
write_json(root/'checks.json', state)
try:
    sdk_run = args.sdk_run.resolve(strict=True)
    origin = sdk_run.parents[2]
    original = read_json(sdk_run/'production-config.json')
    install = origin/original['install_root']
    sdk = read_json(sdk_run/'occt-install-inventory.json')
    if sdk['status'] != 'built_installed_and_inventory_captured' or inventory(install) != sdk['inventory']:
        raise ValueError('Installed SDK differs from its original complete inventory')
    if any(read_json(sdk_run/(label+'.command.json'))['exit_code'] != 0 for label in ('occt-build', 'occt-install')):
        raise ValueError('SDK build/install commands were not successful')
    lock = workspace/'versions/production/win-x64.lock.json'
    state['sdk_input_qualification'] = verify_native_input_lock(workspace, lock, sha256(sdk_run/'production-toolchain.lock.json'))
    descriptor = read_json(args.descriptor)
    if descriptor['rid'] != 'win-x64':
        raise ValueError('This initial native core qualification is win-x64 only')
    tools = {key: Path(value['path']).as_posix() for key, value in descriptor['tools'].items()}
    environment = tool_environment(descriptor)
    for key, name in (('TEMP', 'temp'), ('TMP', 'temp'), ('DOTNET_CLI_HOME', 'dotnet-home'), ('NUGET_PACKAGES', 'nuget-cache')):
        (root/name).mkdir(exist_ok=True); environment[key] = str(root/name)
    if environment.get('DOTNET_ADD_GLOBAL_TOOLS_TO_PATH') != '0':
        raise ValueError('Isolated tool environment did not explicitly disable persistent PATH additions')
    os.environ.update(environment)
    verify_tools(descriptor, read_json(lock), workspace, root/'observed-tools.json')
    def run(command, label):
        print(label, flush=True)
        state['commands'].append(run_logged(command, workspace, environment, root, label))
        write_json(root/'checks.json', state)
    run([tools['cmake'], '-S', str(workspace/'tests/RawStorageFixture'), '-B', str(root/'native'), '-G', 'Ninja',
         '-DCMAKE_BUILD_TYPE=Release', '-DCMAKE_PREFIX_PATH='+install.as_posix(),
         '-DOpenCASCADE_DIR='+(install/'lib/cmake/opencascade').as_posix(),
         '-DCMAKE_FIND_USE_PACKAGE_REGISTRY=OFF', '-DCMAKE_FIND_USE_SYSTEM_PACKAGE_REGISTRY=OFF',
         *['-D'+variable+'='+tools[key] for variable, key in (('CMAKE_MAKE_PROGRAM', 'ninja'), ('CMAKE_CXX_COMPILER', 'cxx'),
             ('CMAKE_LINKER', 'linker'), ('CMAKE_RC_COMPILER', 'rc'), ('CMAKE_MT', 'mt'))]], 'native-configure')
    run([tools['cmake'], '--build', str(root/'native'), '--parallel', '2'], 'native-build')
    text = (root/'native-build.log').read_text(encoding='utf-8', errors='replace')
    if re.search(r'\bwarning (?:C|LNK)\d+', text):
        raise ValueError('Native core diagnostic requires explicit review: '+str(root/'native-build.log'))
    app = root/'native/bin'
    binaries = {path.name.casefold(): path for path in (install/'bin').glob('*.dll')}
    binaries.update({path.name.casefold(): path for path in app.glob('*.dll')})
    queue, copied = [app/'RawStorageFixture.exe'], {}
    while queue:
        binary = queue.pop()
        if binary.name.casefold() in copied: continue
        destination = app/binary.name
        if binary.resolve() != destination.resolve(): shutil.copyfile(binary, destination)
        copied[binary.name.casefold()] = {'file': binary.name, 'source': str(binary), 'deployed': str(destination), 'sha256': sha256(binary)}
        for dependency in inspect(binary, 'executable' if binary.suffix.casefold() == '.exe' else 'library')['dependencies']:
            key = dependency.casefold()
            if key in binaries: queue.append(binaries[key])
            elif key not in WINDOWS_SYSTEM | WINDOWS_CRT and not re.fullmatch(r'(?:api|ext)-ms-[a-z0-9-]+\.dll', key):
                raise ValueError('Unowned native fixture dependency: '+dependency)
    write_json(root/'deployment.json', {'files': list(copied.values())})
    run([str(app/'RawStorageFixture.exe'), str(root/'runtime.json')], 'runtime')
    result = read_json(root/'runtime.json')
    if result['status'] != 'passed_native_raw_storage_core_only' or result['iterations'] != 10000 or not result['real_occt_oom']:
        raise ValueError('Native core did not meet its actual behavior/iteration requirements')
    for key, file in (('loaded_kernel', 'TKernel.dll'), ('loaded_allocator', 'OCCT.RawStorageAllocator.Native.dll'), ('loaded_executable', 'RawStorageFixture.exe')):
        actual = Path(result[key]).resolve(strict=True)
        if actual != (app/file).resolve() or sha256(actual) != copied[file.casefold()]['sha256']:
            raise ValueError('Native fixture loaded an unexpected source: '+file)
    for category in ('single', 'array', 'placement'):
        if result[category+'_calls'] != result[category+'_releases']:
            raise ValueError('Original raw allocation/release pairing differs')
    state.update(status='passed_native_raw_storage_core_only', result=result, runtime= 'passed',
                 warnings=[], sdk_inventory={'path': str(sdk_run/'occt-install-inventory.json'), 'sha256': sha256(sdk_run/'occt-install-inventory.json')},
                 allocation_scope='Arm>0 ordinary C++ allocation points plus one original OCCT impossible-extent OOM; not every OCCT allocator path')
except BaseException as error:
    state.update(status='failed', error=type(error).__name__+': '+str(error))
    raise
finally:
    state['finished_at'] = now()
    write_json(root/'checks.json', state)
