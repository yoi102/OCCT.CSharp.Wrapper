"""Qualify the explicit per-member index protocol; no C# acceptance is claimed."""
from pathlib import Path
import argparse
import copy
import os
import re
import sys
from types import SimpleNamespace

workspace = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(workspace/'generator'))
from occtwrap.model import Header, read_json, write_json, sha256
from occtwrap.workspace_config import resolve_cache_root
from occtwrap.provenance import inventory, source_inventory, now, tool_environment, verify_tools, run_logged
from occtwrap.clang_index import compiler_flags, probe_traits
from occtwrap.concrete_templates import probe, qualify
from occtwrap.inline_template_storage import SCALARS, validate_recipe
from occtwrap.linkage import verify_linkage
from occtwrap.toolchain_migration import verify_native_input_lock
from occtwrap.emit import emit
from occtwrap.__main__ import generate
from occtwrap.member_evidence import native, managed

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--descriptor', type=Path, required=True)
parser.add_argument('--sdk-run', type=Path, required=True)
parser.add_argument('--type', action='append', required=True, dest='types')
parser.add_argument('--output', type=Path, required=True)
parser.add_argument('--generate', action='store_true', help='Also perform actual SWIG generation; native/managed/runtime remain separate')
parser.add_argument('--build', action='store_true', help='Also build and attribute the generated native bridge and managed assembly; no runtime acceptance')
parser.add_argument('--unsigned-abs', action='store_true', help='Qualify explicitly reviewed unsigned abs identity mappings; retain original warned/failed bodies')
parser.add_argument('--conversions', action='store_true', help='Instantiate all reviewed cross-element constructor pairs within the selected dimensions')
args = parser.parse_args()
allowed = resolve_cache_root(workspace)
root = args.output.resolve()
if not workspace.is_relative_to(allowed) or not root.is_relative_to(allowed) or root == allowed:
    raise ValueError('Use an isolated configured cache source workspace and a new output directory')
root.mkdir(exist_ok=False)
state = {'status': 'in_progress', 'started_at': now(), 'source_fingerprint': source_inventory(workspace)['fingerprint'],
         'scope': 'Explicit class declaration plus every original non-template member body; no SWIG, product native/managed, runtime or NuGet acceptance'}
write_json(root/'checks.json', state)
try:
    sdk_run = args.sdk_run.resolve(strict=True)
    origin = sdk_run.parents[2]
    production = read_json(sdk_run/'production-config.json')
    install = origin/production['install_root']
    sdk = read_json(sdk_run/'occt-install-inventory.json')
    if sdk['status'] != 'built_installed_and_inventory_captured' or inventory(install) != sdk['inventory']:
        raise ValueError('SDK inventory differs from the original successful build')
    for label in ('occt-build', 'occt-install'):
        if read_json(sdk_run/(label+'.command.json'))['exit_code'] != 0:
            raise ValueError('SDK build/install source is not successful')
    lock = workspace/'versions/production/win-x64.lock.json'
    state['sdk_input_qualification'] = verify_native_input_lock(workspace, lock, sha256(sdk_run/'production-toolchain.lock.json'))
    state['sdk_inventory'] = {'path': str(sdk_run/'occt-install-inventory.json'), 'sha256': sha256(sdk_run/'occt-install-inventory.json')}
    descriptor = read_json(args.descriptor)
    environment = tool_environment(descriptor)
    for key, name in (('TEMP', 'temp'), ('TMP', 'temp'), ('DOTNET_CLI_HOME', 'dotnet-home'), ('NUGET_PACKAGES', 'nuget-cache')):
        (root/name).mkdir(exist_ok=True)
        environment[key] = str(root/name)
    os.environ.update(environment)
    verify_tools(descriptor, read_json(lock), workspace, root/'observed-tools.json')
    rows = read_json(workspace/'generator/config/inline-template-storage.json')['win-x64']
    requested = []
    if len(set(args.types)) != len(args.types):
        raise ValueError('Repeated requested concrete type')
    for name in args.types:
        match = re.fullmatch(r'(NCollection_Vec[234])<([^<>]+)>', name)
        if not match or match[2] not in SCALARS:
            raise ValueError('Requested type has no reviewed scalar-family rule: '+name)
        base = next(row for row in rows if row['template'] == match[1])
        row = {**base, 'type': name, 'element': match[2]}
        validate_recipe(row)
        requested.append(row)
    config = read_json(workspace/'generator/config/production.json')
    config.update(concrete_template_types=args.types, concrete_template_member_types=args.types,
                  inline_template_contracts=requested, enable_concrete_template_conversions=args.conversions,
                  enable_unsigned_vector_abs=args.unsigned_abs)
    headers = []
    for row in requested:
        header = origin/production['source_root']/'src/FoundationClasses/TKernel/NCollection'/row['header']
        value = Header(str(header), row['header'], 'TKernel', 'NCollection', 'Foundation', sha256(header))
        if value not in headers:
            headers.append(value)
    discovery = {'headers': [header.__dict__ for header in headers], 'modules': config['modules']}
    flags = {'TKernel': compiler_flags(origin/production['compile_commands'], install, True, 'TKernel')}
    fragments = probe(config, discovery, install, descriptor['tools']['clang']['path'], flags, root/'index')
    records = {record['qualified_name']: record for fragment in fragments for record in fragment['records']}
    scopes = {}
    for fragment in fragments:
        for scope in fragment['scopes']:
            scopes.setdefault(scope['name'], {**scope, 'methods': []})['methods'].extend(scope['methods'])
    probe_traits(records, descriptor['tools']['clang']['path'], flags['TKernel'], root/'index')
    verify_linkage(install, 'win-x64', {'TKernel': 'Foundation', 'TKMath': 'Foundation'}, records, scopes, root/'index')
    index = {'status': 'indexed_not_generated_or_compiled', 'records': list(records.values()),
             'scopes': list(scopes.values()), 'enums': [], 'aliases': []}
    qualified = qualify(index, discovery, config)
    # Reject a changed body claim even when the declaration identity is intact.
    tampered = copy.deepcopy(index)
    method = next(method for record in tampered['records'] for method in record['methods'] if method['definition_available'])
    method['definition_available'] = False
    try:
        qualify(tampered, discovery, config)
    except ValueError:
        pass
    else:
        raise ValueError('Changed member-body claim was accepted')
    write_json(root/'actual-index.json', index)
    state.update(status='passed_explicit_member_index_protocol_only', qualified=qualified,
                 type_counts={name: {'declared_members': len(record['methods']),
                                    'proven_body_members': sum(bool(method['definition_available']) for method in record['methods']),
                                    'remaining': [method['signature'] for method in record['methods'] if not method['definition_available']]}
                              for name, record in records.items()}, changed_body_rejected=True)
    if args.generate or args.build:
        config.pop('required_surface', None)
        config.update(type_owner_overrides={}, source_fingerprint=state['source_fingerprint'],
                      require_inline_template_storage=False, require_buffer_contracts=False, require_argument_contracts=False)
        config['modules'] = [module for module in config['modules'] if module['name'] in ('Foundation', 'All')]
        for module in config['modules']:
            module['depends_on'] = [] if module['name'] == 'Foundation' else ['Foundation']
        discovery['modules'] = config['modules']
        discovery['toolkit_owners'] = {'TKernel': 'Foundation', 'TKMath': 'Foundation'}
        discovery['toolkit_kinds'] = {'TKernel': 'library', 'TKMath': 'library'}
        plan = emit(workspace, config, discovery, index, root/'bindings')
        generate(workspace, root/'bindings', config, discovery, plan,
                 SimpleNamespace(swig=descriptor['tools']['swig']['path'], swig_lib=descriptor['swig_library'],
                                 swig_jobs=1, publish='generated/production', diagnostic_swig_xml=False))
        state.update(status='passed_explicit_member_index_and_swig_only',
                     generated_members=len(plan['members']), generated_variants=sum(len(row['variants']) for row in plan['members']),
                     remaining_declarations=plan['excluded'], generated_root=str(workspace/'generated/production'),
                     scope='Explicit member body protocol and real SWIG generation; no product native/managed/runtime/NuGet acceptance')
    if args.build:
        tools = {name: Path(value['path']).as_posix() for name, value in descriptor['tools'].items()}
        state['commands'] = []
        def run(command, label):
            print(label, flush=True)
            state['commands'].append(run_logged(command, workspace, environment, root, label))
            write_json(root/'checks.json', state)
        generated = workspace/'generated/production'
        run([tools['cmake'], '-S', str(workspace), '-B', str(root/'native'), '-G', 'Ninja', '-DCMAKE_BUILD_TYPE=Release',
             '-DCMAKE_PREFIX_PATH='+install.as_posix(), '-DOpenCASCADE_DIR='+(install/'lib/cmake/opencascade').as_posix(),
             '-DCMAKE_FIND_USE_PACKAGE_REGISTRY=OFF', '-DCMAKE_FIND_USE_SYSTEM_PACKAGE_REGISTRY=OFF',
             '-DWRAPPER_OCCT_COMPONENTS=FoundationClasses', '-DWRAPPER_GENERATED_ROOT='+generated.as_posix(),
             *['-D'+variable+'='+tools[key] for variable, key in (('CMAKE_MAKE_PROGRAM', 'ninja'), ('CMAKE_CXX_COMPILER', 'cxx'),
                 ('CMAKE_LINKER', 'linker'), ('CMAKE_RC_COMPILER', 'rc'), ('CMAKE_MT', 'mt'))]], 'native-configure')
        run([tools['cmake'], '--build', str(root/'native'), '--parallel', '2'], 'native-build')
        state['native_warnings'] = re.findall(r'(?m)^([^\r\n]+): warning (C\d+): ([^\r\n]+)',
                                            (root/'native-build.log').read_text(encoding='utf-8', errors='replace'))
        # The first build keeps every native diagnostic for explicit review;
        # a successful compiler exit does not silently approve warnings.
        if state['native_warnings']:
            raise RuntimeError('Native diagnostic requires explicit review: '+str(root/'native-build.log'))
        run([tools['dotnet'], 'build', 'tests/ConcreteTemplateFixture/Managed/OCCT.Wrapper.Foundation.csproj', '-c', 'Release',
             '--nologo', '-p:ConcreteTemplateGeneratedRoot='+str(generated), '-p:WrapperArtifactsRoot='+str(root/'managed'),
             '-p:UseSharedCompilation=false', '-nr:false'], 'managed-build')
        if re.search(r'\bwarning CS\d+', (root/'managed-build.log').read_text(encoding='utf-8', errors='replace')):
            raise RuntimeError('Managed diagnostic requires explicit review')
        run([tools['dotnet'], 'build', 'tools/ManagedContract/ManagedContract.csproj', '-c', 'Release', '--nologo',
             '-p:WrapperArtifactsRoot='+str(root/'contract'), '-p:UseSharedCompilation=false', '-nr:false'], 'metadata-build')
        assembly = root/'managed/OCCT.Wrapper.Foundation/bin/Release/net10.0/OCCT.Wrapper.Foundation.dll'
        run([tools['dotnet'], str(root/'contract/ManagedContract/bin/Release/net10.0/ManagedContract.dll'),
             str(root/'managed-contract.json'), str(assembly)], 'metadata')
        generated_members = read_json(root/'bindings/generated-members.json')
        nr = native(plan, generated_members, {'Foundation': root/'native/bin/OCCT.Wrapper.Foundation.Native.dll'}, 'win-x64')
        mr = managed(plan, generated_members, read_json(root/'managed-contract.json'), {'OCCT.Wrapper.Foundation': assembly})
        write_json(root/'native-members.json', nr)
        write_json(root/'managed-members.json', mr)
        if (sum(row['complete_members'] for row in nr['counts'].values()) != len(plan['members'])
                or sum(row['complete_members'] for row in mr['counts'].values()) != len(plan['members'])
                or sum(row['complete_variants'] for row in nr['counts'].values()) != sum(len(row['variants']) for row in plan['members'])
                or sum(row['complete_variants'] for row in mr['counts'].values()) != sum(len(row['variants']) for row in plan['members'])):
            raise ValueError('Not every generated native and managed member was attributed')
        state.update(status='passed_explicit_member_swig_native_managed_only', native_counts=nr['counts'], managed_counts=mr['counts'],
                     scope='Explicit native member body protocol, SWIG and two-sided compile attribution; runtime, lifecycle and NuGet not run')
except BaseException as error:
    state.update(status='failed', error=type(error).__name__+': '+str(error))
    raise
finally:
    state['finished_at'] = now()
    write_json(root/'checks.json', state)
