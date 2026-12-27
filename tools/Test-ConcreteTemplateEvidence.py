"""Qualify reviewed concrete template APIs through actual SWIG and two bridges."""
from pathlib import Path
from types import SimpleNamespace
import argparse
import copy
import os
import re
import shutil
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'generator'))
from occtwrap.model import Header, read_json, write_json, sha256
from occtwrap.workspace_config import resolve_cache_root
from occtwrap.provenance import inventory, source_inventory, now, tool_environment, run_logged
from occtwrap.clang_index import compiler_flags, index_batch, merge_fragments, probe_traits
from occtwrap.concrete_templates import probe
from occtwrap.field_traits import probe_fields
from occtwrap.linkage import verify_linkage
from occtwrap.emit import emit
from occtwrap.__main__ import generate
from occtwrap.member_evidence import native, managed, runtime, variants
from occtwrap.binary import inspect, WINDOWS_SYSTEM, WINDOWS_CRT

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--descriptor', type=Path, required=True)
parser.add_argument('--sdk-run', type=Path, required=True)
parser.add_argument('--output', type=Path, required=True)
parser.add_argument('--unsigned-pair', action='store_true', help='Qualify the separately selected original Vec2<uint> member-body subset; missing cwiseAbs and generic constructors remain open')
parser.add_argument('--unsigned-abs', action='store_true', help='Additionally qualify the reviewed unsigned cwiseAbs equivalent mapping, preserving the original failed native body')
parser.add_argument('--with-unsigned-conversions', action='store_true', help='Keep all ten previous concrete types and qualify Vec2<uint> with the eight newly closed cross-element constructor instances')
parser.add_argument('--with-scalar-domains', action='store_true', help='Keep all eleven existing types and close bool/byte/UInt64 Vec2/3/4 dimensions, constructors, equivalent abs, lifecycle and runtime cases')
args = parser.parse_args()
if args.with_scalar_domains:
    args.with_unsigned_conversions = True
if args.unsigned_abs and not (args.unsigned_pair or args.with_unsigned_conversions):
    parser.error('--unsigned-abs requires --unsigned-pair')
if args.unsigned_pair and args.with_unsigned_conversions:
    parser.error('Select the standalone unsigned subset or the full eleven-type closure')
workspace, root = Path(__file__).resolve().parents[1], args.output.resolve()
allowed = resolve_cache_root(workspace)
if not workspace.is_relative_to(allowed) or not root.is_relative_to(allowed) or root == allowed:
    raise ValueError('Use a new configured cache workspace/output')
root.mkdir(exist_ok=False)
state = {'status': 'in_progress', 'started_at': now(), 'commands': [], 'source_fingerprint': source_inventory(workspace)['fingerprint'],
         'scope': 'Explicit Vec2/Vec3/Vec4<int/float/double> plus Vec2<short> APIs including retained pointer/scalar-reference views, exact conversion constructors, hidden friend/default forms, two actual assemblies/bridges, all admitted forms and allocation faults; not full production or package acceptance'}
write_json(root/'checks.json', state)
try:
    sdk_run = args.sdk_run.resolve(strict=True)
    origin, original_config = sdk_run.parents[2], read_json(sdk_run/'production-config.json')
    install = origin/original_config['install_root']
    sdk = read_json(sdk_run/'occt-install-inventory.json')
    assert sdk['status'] == 'built_installed_and_inventory_captured' and inventory(install) == sdk['inventory']
    for label in ('occt-build', 'occt-install'):
        assert read_json(sdk_run/(label+'.command.json'))['exit_code'] == 0
    from occtwrap.toolchain_migration import verify_native_input_lock
    from occtwrap.provenance import verify_tools
    current_lock_path = workspace/'versions/production/win-x64.lock.json'
    state['sdk_tool_qualification'] = verify_native_input_lock(workspace, current_lock_path, sha256(sdk_run/'production-toolchain.lock.json'))
    observed_tools = verify_tools(read_json(args.descriptor), read_json(current_lock_path), workspace, root/'observed-tools.json')
    state['current_tool_lock'] = {'path': str(current_lock_path), 'sha256': sha256(current_lock_path)}
    state['sdk_inventory'] = {'path': str(sdk_run/'occt-install-inventory.json'), 'sha256': sha256(sdk_run/'occt-install-inventory.json')}
    state['sdk_tool_lock'] = {'path': str(sdk_run/'production-toolchain.lock.json'), 'sha256': sha256(sdk_run/'production-toolchain.lock.json')}
    fixture = workspace/'tests/ConcreteTemplateFixture'
    config = read_json(workspace/'generator/config/production.json')
    config.pop('required_surface')
    config['type_owner_overrides'] = {}
    config['require_inline_template_storage'] = False
    config['require_buffer_contracts'] = False
    config['require_argument_contracts'] = False
    config['concrete_template_types'] = [f'NCollection_Vec{dimension}<{element}>'
                                         for dimension in (2, 3, 4) for element in ('int', 'float', 'double')]
    config['concrete_template_types'].append('NCollection_Vec2<short>')
    config['concrete_template_member_types'] = []  # This fixture replaces the production type selection below.
    config['enable_inline_template_views'] = True
    config['enable_concrete_template_conversions'] = True
    if args.unsigned_pair or args.with_unsigned_conversions:
        from occtwrap.inline_template_storage import recipes
        contracts = copy.deepcopy(recipes(config))
        contract = copy.deepcopy(next(row for row in contracts if row['type'] == 'NCollection_Vec2<int>'))
        contract.update(type='NCollection_Vec2<unsigned int>', element='unsigned int')
        if contract['type'] not in {row['type'] for row in contracts}:
            contracts.append(contract)
        selected = [*config['concrete_template_types'], contract['type']] if args.with_unsigned_conversions else [contract['type']]
        config.update(concrete_template_types=selected, concrete_template_member_types=[contract['type']],
                      inline_template_contracts=contracts, enable_concrete_template_conversions=args.with_unsigned_conversions)
        config['enable_unsigned_vector_abs'] = args.unsigned_abs or args.with_unsigned_conversions
        state['scope'] = ('Original Vec2<uint> explicit-member body subset with pointer/reference views, cross-assembly copies, '
                          'all admitted forms, 10000 loops and allocation faults; original ill-formed cwiseAbs and generic constructors remain open')
        if args.unsigned_abs:
            state['scope'] = ('Original Vec2<uint> body-qualified members plus explicitly reviewed equivalent unsigned cwiseAbs, '
                              'cross-assembly ownership and all variants; failed original abs body preserved, generic constructors still open')
        if args.with_unsigned_conversions:
            state['scope'] = ('Full eleven-type closure including every original ten-type scenario, original uint member bodies, '
                              'explicit equivalent abs, 32 closed constructor instances, two assemblies and full runtime/fault attribution; '
                              'arbitrary generic constructors and remaining OCCT API stay open')
    if args.with_scalar_domains:
        contracts = copy.deepcopy(config['inline_template_contracts'])
        for dimension in (2, 3, 4):
            base = next(row for row in contracts if row['type'] == f'NCollection_Vec{dimension}<int>')
            for element in ('bool', 'unsigned char', 'unsigned long long'):
                name = f'NCollection_Vec{dimension}<{element}>'
                contracts.append({**base, 'type': name, 'element': element})
                config['concrete_template_types'].append(name)
                config['concrete_template_member_types'].append(name)
        config['inline_template_contracts'] = contracts
        state['scope'] = ('Twenty explicitly selected scalar-array types, preserving all eleven-type scenarios; '
                          '116 actual cross-element constructor instances, nine new bool/byte/UInt64 dimension identities, '
                          'retained warned/failed abs bodies and equivalent owning copies; not full OCCT production or NuGet acceptance')
    state['selected_types'] = config['concrete_template_types']
    config['source_fingerprint'] = state['source_fingerprint']
    config['production_toolchain'] = observed_tools
    config['occt_feature_inputs'] = copy.deepcopy(original_config['occt_feature_inputs'])
    config['modules'] = [module for module in config['modules'] if module['name'] in ('Foundation', 'Geometry', 'All')]
    for module in config['modules']:
        name = module['name']
        module['depends_on'] = [] if name == 'Foundation' else ['Geometry'] if name == 'All' else ['Foundation']
        if name != 'All':
            module['toolkits'] = ['TKernel', 'TKMath'] if name == 'Foundation' else []
    source = origin/original_config['source_root']/'src/FoundationClasses/TKernel/NCollection'
    headers = [Header(str(source/name), name, 'TKernel', 'NCollection', 'Foundation', sha256(source/name))
               for name in ('NCollection_Vec2.hxx', 'NCollection_Vec3.hxx', 'NCollection_Vec4.hxx')]
    for header in headers:
        assert sha256(install/'include/opencascade'/header.include) == header.sha256
    fixture_header = Header(str(fixture/'Fixture.hxx'), 'Fixture.hxx', 'TKMath', 'ConcreteTemplateFixture', 'Geometry', sha256(fixture/'Fixture.hxx'))
    headers.append(fixture_header)
    discovery = {'headers': [header.__dict__ for header in headers], 'modules': config['modules'],
                 'toolkit_owners': {'TKernel': 'Foundation', 'TKMath': 'Foundation'}, 'toolkit_kinds': {'TKernel': 'library', 'TKMath': 'library'}}
    descriptor = read_json(args.descriptor)
    tools = {key: Path(value['path']).as_posix() for key, value in descriptor['tools'].items()}
    environment = tool_environment(descriptor)
    for key, name in (('TEMP', 'temp'), ('TMP', 'temp'), ('DOTNET_CLI_HOME', 'dotnet-home'), ('NUGET_PACKAGES', 'nuget-cache')):
        (root/name).mkdir(exist_ok=True)
        environment[key] = str(root/name)
    def run(command, label):
        print(label, flush=True)
        state['commands'].append(run_logged(command, workspace, environment, root, label))
        write_json(root/'checks.json', state)
    os.environ.update(environment)
    flags = {toolkit: compiler_flags(origin/original_config['compile_commands'], install, True, toolkit) for toolkit in ('TKernel', 'TKMath')}
    flags['TKMath'].append('-I'+str(fixture))
    print('actual-clang-concrete-template-index', flush=True)
    fragments = probe(config, discovery, install, tools['clang'], flags, root/'index')
    fragment = index_batch([fixture_header], {str(Path(fixture_header.path).resolve()): fixture_header}, tools['clang'], flags['TKMath'], root/'index')
    assert {row['qualified_name'] for row in fragment['records']} == {'ConcreteTemplateFixture'}
    fragments.append(fragment)
    records, enums, aliases, scopes, conflicts = merge_fragments(fragments)
    assert not conflicts and not enums
    probe_traits(records, tools['clang'], flags['TKernel'], root/'index', flags_by_header={header.include: flags[header.toolkit] for header in headers})
    probe_fields(records, tools['clang'], flags['TKernel'], root/'index')
    verify_linkage(install, 'win-x64', discovery['toolkit_owners'], records, scopes, root/'index')
    index = {'status': 'indexed_not_generated_or_compiled', 'records': list(records.values()), 'enums': list(enums.values()),
             'aliases': list(aliases.values()), 'scopes': list(scopes.values()), 'toolkit_flags': flags}
    write_json(root/'actual-index.json', index)
    output = root/'bindings'
    plan = emit(workspace, config, discovery, index, output)
    assert all(plan['type_owners'].get(name) == 'Foundation' for name in config['concrete_template_types'])
    assert next(module for module in plan['modules'] if module['name'] == 'Geometry')['depends_on'] == ['Foundation']
    generate(workspace, output, config, discovery, plan, SimpleNamespace(swig=tools['swig'], swig_lib=descriptor['swig_library'], swig_jobs=1, publish='generated/production', diagnostic_swig_xml=False))
    for module in plan['modules']:
        if re.search(r'\bWarning\s+\d+:', (output/('swig-'+module['name']+'.log')).read_text(encoding='utf-8', errors='replace')):
            raise RuntimeError('Unexpected SWIG warning: '+module['name'])
    generated = workspace/'generated/production'
    run([tools['cmake'], '-S', str(workspace), '-B', str(root/'native'), '-G', 'Ninja', '-DCMAKE_BUILD_TYPE=Release',
         '-DCMAKE_PROJECT_INCLUDE='+str(fixture/'AllocatorPlan.cmake'), '-DCMAKE_PREFIX_PATH='+install.as_posix(),
         '-DOpenCASCADE_DIR='+(install/'lib/cmake/opencascade').as_posix(), '-DCMAKE_FIND_USE_PACKAGE_REGISTRY=OFF', '-DCMAKE_FIND_USE_SYSTEM_PACKAGE_REGISTRY=OFF',
         '-DWRAPPER_OCCT_COMPONENTS=FoundationClasses', '-DWRAPPER_GENERATED_ROOT='+generated.as_posix(),
         *['-D'+variable+'='+tools[key] for variable, key in [('CMAKE_MAKE_PROGRAM', 'ninja'), ('CMAKE_CXX_COMPILER', 'cxx'), ('CMAKE_LINKER', 'linker'), ('CMAKE_RC_COMPILER', 'rc'), ('CMAKE_MT', 'mt')]]], 'native-configure')
    run([tools['cmake'], '--build', str(root/'native'), '--parallel', '2'], 'native-build')
    warning_rows = re.findall(r'(?m)^([^\r\n]+): warning (C\d+): ([^\r\n]+)', (root/'native-build.log').read_text(encoding='utf-8', errors='replace'))
    state['native_warnings'] = [{'source': source, 'code': code, 'message': message} for source, code, message in warning_rows]
    # Keep the original OCCT integer sqrt conversion visible and test its
    # truncation behavior. Any other warning needs investigation.
    reviewed_narrowing = {(directory/header).resolve(): line
                         for directory in (source, install/'include/opencascade')
                         for header, line in (('NCollection_Vec2.hxx', '258'), ('NCollection_Vec3.hxx', '349'))}
    # cwiseAbs promotes short to int before the original short constructor.
    # Keep this exact source diagnostic visible and verify both normal abs
    # and the MSVC signed-minimum narrowing behavior in ShortCases.Edges.
    short_abs_locations = {(directory/'NCollection_Vec2.hxx').resolve()
                           for directory in (source, install/'include/opencascade')}
    for location, code, message in warning_rows:
        match = re.fullmatch(r'(.+)\((\d+)\)', location)
        sqrt_narrowing = (match and reviewed_narrowing.get(Path(match[1]).resolve()) == match[2]
                          and message == "'return': conversion from 'double' to 'Element_t', possible loss of data")
        short_abs = (match and Path(match[1]).resolve() in short_abs_locations and match[2] == '200'
                     and message == "'argument': conversion from 'int' to 'const Element_t', possible loss of data"
                     and re.search(re.escape(location+': warning '+code+': '+message)
                                   + r'\s+with\s+\[\s+Element_t=short\s+\]',
                                   (root/'native-build.log').read_text(encoding='utf-8', errors='replace')))
        unsigned_negation = ((args.unsigned_pair or args.with_unsigned_conversions) and match and Path(match[1]).resolve() in short_abs_locations
                             and match[2] == '153' and code == 'C4146'
                             and message == 'unary minus operator applied to unsigned type, result still unsigned')
        scalar_arithmetic = False
        if args.with_scalar_domains:
            from occtwrap.vector_diagnostics import reviewed
            scalar_arithmetic = reviewed(location, code, message, config, source, install)
        if not (code == 'C4244' and (sqrt_narrowing or short_abs) or unsigned_negation or scalar_arithmetic):
            raise RuntimeError('Unreviewed native warning; inspect native-build.log')
    fixture_app = 'ConcreteMemberFixture' if args.unsigned_pair else 'ConcreteTemplateFixture'
    run([tools['dotnet'], 'build', f'tests/{fixture_app}/{fixture_app}.csproj', '-c', 'Release', '--nologo',
         '-p:ConcreteTemplateGeneratedRoot='+str(generated), '-p:WrapperArtifactsRoot='+str(root/'managed'),
         '-p:UnsignedAbsEvidence='+str(args.unsigned_abs).lower(),
         '-p:AdditionalScalarEvidence='+str(args.with_scalar_domains).lower(),
         '-p:UnsignedConversionsEvidence='+str(args.with_unsigned_conversions).lower(), '-p:UseSharedCompilation=false', '-nr:false'], 'managed-build')
    if re.search(r'\bwarning CS\d+', (root/'managed-build.log').read_text(encoding='utf-8', errors='replace')):
        raise RuntimeError('Unexpected managed warning; inspect managed-build.log')
    app = root/f'managed/{fixture_app}/bin/Release/net10.0'
    binaries = {path.name.casefold(): path for path in (install/'bin').glob('*.dll')}
    binaries.update({path.name.casefold(): path for path in (root/'native/bin').glob('*.dll')})
    pending, copied = [module['bridge'].casefold()+'.dll' for module in plan['modules']], {}
    while pending:
        name = pending.pop()
        if name in copied:
            continue
        source = binaries[name]
        shutil.copyfile(source, app/source.name)
        copied[name] = {'file': source.name, 'source': str(source), 'sha256': sha256(source)}
        for dependency in inspect(source)['dependencies']:
            key = dependency.casefold()
            if key in binaries:
                pending.append(key)
            elif key not in WINDOWS_SYSTEM | WINDOWS_CRT and not re.fullmatch(r'(?:api|ext)-ms-[a-z0-9-]+\.dll', key):
                raise ValueError('Unowned dependency: '+dependency)
    write_json(root/'deployment.json', {'files': list(copied.values())})
    run([tools['dotnet'], str(app/(fixture_app+'.dll')), str(root/'runtime.json'), str(root/'loaded.json'), plan['abi_fingerprint']], 'runtime')
    loaded = read_json(root/'loaded.json')
    assert {row['file'].casefold() for row in loaded['modules']} == set(copied)
    for row in loaded['modules']:
        assert row['sha256'] == copied[row['file'].casefold()]['sha256'] and Path(row['path']).resolve() == (app/row['file']).resolve()
    run([tools['dotnet'], 'build', 'tools/ManagedContract/ManagedContract.csproj', '-c', 'Release', '--nologo', '-p:WrapperArtifactsRoot='+str(root/'contract'), '-p:UseSharedCompilation=false', '-nr:false'], 'metadata-build')
    assemblies = {'OCCT.Wrapper.'+module['name']: app/('OCCT.Wrapper.'+module['name']+'.dll') for module in plan['modules']}
    run([tools['dotnet'], str(root/'contract/ManagedContract/bin/Release/net10.0/ManagedContract.dll'), str(root/'managed-contract.json'), *[str(path) for path in assemblies.values()]], 'metadata')
    source = read_json(output/'generated-members.json')
    nr = native(plan, source, {module['name']: app/(module['bridge']+'.dll') for module in plan['modules']}, 'win-x64')
    mr = managed(plan, source, read_json(root/'managed-contract.json'), assemblies)
    rr = runtime(plan, nr, mr, read_json(root/'runtime.json'), loaded)
    for name, result in (('native', nr), ('managed', mr), ('runtime', rr)):
        write_json(root/(name+'-members.json'), result)
    assert not rr['scenario_failures'] and sum(count['complete_members'] for count in rr['counts'].values()) == len(plan['members'])
    assert sum(count['complete_variants'] for count in rr['counts'].values()) == len(variants(plan))
    state.update(status='passed_reviewed_concrete_template_api_category_only', runtime_counts=rr['counts'], iterations=10000,
                 loaded_native=len(loaded['modules']), allocator_faults=read_json(root/'runtime.json')['allocator_faults'],
                 outstanding_allocations=0, remaining_declarations=plan['excluded'], packages='not_run')
    state['semantic_adapter_members'] = [row for row in plan['members'] if row.get('semantic_adapter')]
except BaseException as error:
    state.update(status='failed', error=type(error).__name__+': '+str(error))
    raise
finally:
    state['finished_at'] = now()
    write_json(root/'checks.json', state)
