"""Run independent Windows deployment, loader and scalar fixtures in a new directory."""
from pathlib import Path
import argparse
import os
import re
import shutil
import sys

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--workspace', type=Path, default=Path(__file__).resolve().parents[1])
parser.add_argument('--descriptor', type=Path, required=True)
parser.add_argument('--output', type=Path, required=True)
parser.add_argument('--occt-install', type=Path)
parser.add_argument('--ownership-tests', metavar='REGEX',
                    help='Run only the native-ownership CTest cases matching REGEX (ctest -R). The runner stages only '
                         'TKernel/TKMath/TKLCAF and their dependencies; fixtures needing other toolkits are not staged.')
parser.add_argument('--ctest-timeout', type=int, default=900,
                    help='Per-test CTest timeout in seconds, so a fixture whose DLLs are not staged fails instead of waiting.')
parser.add_argument('--checks', nargs='+', choices=('deployment-manifest', 'loaded-modules', 'native-scalars', 'wrong-architecture', 'native-ownership'),
                    default=['deployment-manifest', 'loaded-modules', 'native-scalars', 'wrong-architecture'])
args = parser.parse_args()
workspace = args.workspace.resolve(strict=True)
sys.path.insert(0, str(workspace / 'generator'))
from occtwrap.model import read_json, write_json, sha256
from occtwrap.provenance import tool_environment, run_logged, source_inventory, now
from occtwrap.binary import inspect

descriptor = read_json(args.descriptor)
if os.name != 'nt' or descriptor['rid'] != 'win-x64':
    raise ValueError('This runner requires a Windows x64 host and descriptor.')
root = args.output.resolve()
root.mkdir(parents=True, exist_ok=False)
environment = tool_environment(descriptor)
for variable, name in [('TMP', 'temp'), ('TEMP', 'temp'), ('DOTNET_CLI_HOME', 'dotnet-home'),
                       ('NUGET_PACKAGES', 'nuget-cache'), ('NUGET_HTTP_CACHE_PATH', 'http-cache')]:
    (root / name).mkdir(exist_ok=True)
    environment[variable] = str(root / name)
environment['SWIG_LIB'] = descriptor['swig_library']
tools = {name: Path(item['path']).as_posix() for name, item in descriptor['tools'].items()}
inputs = source_inventory(workspace)
write_json(root / 'source-inputs.json', inputs)
state = {'status': 'running', 'started_at': now(), 'source_fingerprint': inputs['fingerprint'],
         'runner': str(Path(__file__).resolve()), 'runner_sha256': sha256(Path(__file__)),
         'commands': [], 'checks': [], 'scope': 'Infrastructure fixtures only; no production API or package validation'}

def run(command, label, env=None):
    print(label, flush=True)
    state['commands'].append(run_logged(command, workspace, env or environment, root, label))
    write_json(root / 'checks.json', state)

def managed(name, properties=(), result_arguments=()):
    run([tools['dotnet'], 'build', f'tests/{name}/{name}.csproj', '-c', 'Release', '--nologo',
         '-p:WrapperArtifactsRoot=' + (root / 'managed').as_posix(), '-p:UseSharedCompilation=false',
         '-nr:false', *properties], name + '-build')
    run([tools['dotnet'], str(root / f'managed/{name}/bin/Release/net10.0/{name}.dll'),
         *result_arguments], name + '-run')

def scalar():
    generated = root / 'scalar-generated'
    generated.mkdir()
    run([tools['swig'], '-c++', '-csharp', '-namespace', 'ScalarChecks', '-dllimport', 'OCCT.ScalarFixture',
         '-Igenerator/interfaces', '-outdir', str(generated), '-o', str(generated / 'Scalars_wrap.cxx'),
         'tests/NativeScalars/Scalars.i'], 'scalar-swig')
    native = root / 'scalar-native'
    run([tools['cmake'], '-S', 'tests/NativeScalars', '-B', str(native), '-G', 'Ninja',
         '-DCMAKE_BUILD_TYPE=Release', '-DSCALAR_GENERATED_ROOT=' + generated.as_posix(),
         *['-D' + var + '=' + tools[name] for var, name in [('CMAKE_MAKE_PROGRAM', 'ninja'),
          ('CMAKE_CXX_COMPILER', 'cxx'), ('CMAKE_LINKER', 'linker'), ('CMAKE_RC_COMPILER', 'rc'), ('CMAKE_MT', 'mt')]]],
         'scalar-configure')
    run([tools['cmake'], '--build', str(native), '--parallel', '2'], 'scalar-native-build')
    managed('NativeScalars', ['-p:ScalarGeneratedRoot=' + generated.as_posix(),
                             '-p:ScalarNativeRoot=' + (native / 'bin').as_posix()])

def wrong_architecture():
    msvc = Path(descriptor['sdk_roots']['msvc'])
    compiler, linker = msvc / 'bin/Hostx64/x86/cl.exe', msvc / 'bin/Hostx64/x86/link.exe'
    env = dict(environment)
    candidates = [Path(path).parent / 'x86' if Path(path).name.lower() == 'x64' else Path(path)
                  for path in env['LIB'].split(';')]
    libraries = [path for path in candidates if path.is_dir()]
    # An x64-only SDK supplement has no x86 counterpart. Use the actual x86
    # SDK already installed, recording precisely which directories were used.
    env['LIB'] = ';'.join(str(path) for path in libraries)
    write_json(root / 'wrong-architecture-inputs.json', {'library_directories': [str(p) for p in libraries],
               'unavailable_counterparts': [str(p) for p in candidates if p not in libraries]})
    if not compiler.is_file() or not linker.is_file() or not any((p / 'kernel32.lib').is_file() for p in libraries):
        raise ValueError('Actual x86 compiler and SDK libraries are required.')
    env['PATH'] = str(compiler.parent) + os.pathsep + env['PATH']
    native = root / 'wrong-architecture'
    run([tools['cmake'], '-S', 'tests/WrongArchitectureProbe', '-B', str(native), '-G', 'Ninja',
         '-DCMAKE_BUILD_TYPE=Release', '-DCMAKE_MAKE_PROGRAM=' + tools['ninja'],
         '-DCMAKE_CXX_COMPILER=' + compiler.as_posix(), '-DCMAKE_LINKER=' + linker.as_posix(),
         '-DCMAKE_RC_COMPILER=' + tools['rc'], '-DCMAKE_MT=' + tools['mt']], 'wrong-architecture-configure', env)
    run([tools['cmake'], '--build', str(native)], 'wrong-architecture-build', env)
    binary = native / 'OCCT.WrongArchitectureProbe.dll'
    info = inspect(binary)
    write_json(root / 'wrong-architecture.json', {'path': str(binary), 'sha256': sha256(binary),
               'inspection': info, 'compiler': str(compiler), 'compiler_sha256': sha256(compiler),
               'linker': str(linker), 'linker_sha256': sha256(linker)})
    if info['architecture'] != 'x86':
        raise ValueError('The separately compiled negative fixture is not an x86 binary.')

def ownership():
    if not args.occt_install:
        raise ValueError('Pass the actual candidate OCCT installation through --occt-install.')
    install = args.occt_install.resolve(strict=True)
    native = root / 'ownership-native'
    run([tools['cmake'], '-S', 'tests/NativeOwnership', '-B', str(native), '-G', 'Ninja',
         '-DCMAKE_BUILD_TYPE=Release', '-DCMAKE_PREFIX_PATH=' + install.as_posix(),
         *['-D' + var + '=' + tools[name] for var, name in [('CMAKE_MAKE_PROGRAM', 'ninja'),
          ('CMAKE_CXX_COMPILER', 'cxx'), ('CMAKE_LINKER', 'linker'), ('CMAKE_RC_COMPILER', 'rc'), ('CMAKE_MT', 'mt')]]],
         'ownership-configure')
    run([tools['cmake'], '--build', str(native), '--parallel', '2'], 'ownership-build')
    # These are the fixture's explicit target_link_libraries entries. The
    # package scanner intentionally accepts shared libraries only, not EXEs.
    pending = []
    copied = {}
    for name in ('TKernel.dll', 'TKMath.dll', 'TKLCAF.dll'):
        source, target = install / 'bin' / name, native / name
        shutil.copyfile(source, target)
        copied[name] = {'source': str(source), 'sha256': sha256(target)}
        pending.append(target)
    while pending:
        for dependency in inspect(pending.pop())['dependencies']:
            source = install / 'bin' / dependency
            if not source.is_file() or dependency in copied:
                continue
            target = native / dependency
            shutil.copyfile(source, target)
            copied[dependency] = {'source': str(source), 'sha256': sha256(target)}
            pending.append(target)
    write_json(root / 'ownership-native-inputs.json', {'occt_install': str(install), 'libraries': copied})
    selection = ['-R', args.ownership_tests] if args.ownership_tests else []
    state['native_ownership_selection'] = {'regex': args.ownership_tests, 'ctest_timeout_seconds': args.ctest_timeout}
    run([str(Path(tools['cmake']).with_name('ctest.exe')), '--test-dir', str(native),
         '-C', 'Release', '--output-on-failure', '--timeout', str(args.ctest_timeout), *selection], 'ownership-run')
    allocator = native / 'OCCTBindingAllocationCases.exe'
    if allocator.is_file():
        run([str(allocator), '0'], 'ownership-bootstrap-measure')
        text = (root / 'ownership-bootstrap-measure.log').read_text(encoding='utf-8')
        match = re.search(r'^registry-bootstrap: passed; requested=0; bootstrap_allocations=(\d+)\s*$', text, re.M)
        if not match or not 1 <= int(match[1]) <= 64:
            raise ValueError('No actual bounded registry-bootstrap allocation measurement.')
        count = int(match[1])
        for point in range(1, count + 1):
            run([str(allocator), str(point)], 'ownership-bootstrap-fault-' + str(point))
        state['native_allocator_bootstrap_points'] = count

try:
    for name, action in [('deployment-manifest', lambda: managed('DeploymentManifest')),
                         ('loaded-modules', lambda: managed('LoadedModuleCollection', result_arguments=[str(root / 'loaded-modules.json')])),
                         ('native-scalars', scalar), ('wrong-architecture', wrong_architecture), ('native-ownership', ownership)]:
        if name not in args.checks:
            continue
        try:
            action()
            state['checks'].append({'id': name, 'status': 'passed'})
        except Exception as error:
            state['checks'].append({'id': name, 'status': 'failed', 'error': str(error)})
        write_json(root / 'checks.json', state)
    if source_inventory(workspace) != inputs:
        raise ValueError('Authored fixture inputs changed during validation.')
    state['status'] = 'passed' if all(check['status'] == 'passed' for check in state['checks']) else 'failed'
finally:
    state['finished_at'] = now()
    write_json(root / 'checks.json', state)
raise SystemExit(0 if state['status'] == 'passed' else 1)
