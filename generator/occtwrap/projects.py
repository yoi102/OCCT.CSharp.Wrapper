"""Author SDK-style projects and bridge targets from the module graph."""
from __future__ import annotations

from pathlib import Path
import uuid

from .model import meta_packages, sha256, write_json
from .source import cmake_list
from .native_definitions import emit_sources
from .packages import package_layout


def bridge_compile_context(toolkits: list[str], toolkit_flags: dict) -> dict:
    includes, definitions = set(), {}
    for toolkit in toolkits:
        flags = iter(toolkit_flags.get(toolkit, []))
        for flag in flags:
            if flag in ('-I', '-isystem', '-imsvc'):
                includes.add(next(flags))
            elif flag.startswith('-I'):
                includes.add(flag[2:])
            elif flag == '-D' or flag.startswith('-D'):
                definition = next(flags) if flag == '-D' else flag[2:]
                name = definition.split('=', 1)[0]
                if name.endswith('_EXPORTS'):
                    continue  # A bridge consumes OCCT/VTK; it does not build their DLLs.
                if name in definitions and definitions[name] != definition:
                    raise ValueError('Conflicting Toolkit header macro in one bridge: ' + name)
                definitions[name] = definition
    return {'include_directories': sorted(includes), 'definitions': sorted(definitions.values())}


def _cmake_escape_literal(value: str) -> str:
    return value.replace('\\', '\\\\').replace('"', '\\"').replace('$', '\\$').replace(';', '\\;')


def cmake_quote(value: str) -> str:
    return '"' + _cmake_escape_literal(value) + '"'


def _native_include_roots(workspace: Path | None, config: dict | None) -> list[tuple[Path, str]]:
    if workspace is None:
        return []
    ws = workspace.resolve(strict=False)
    roots: list[tuple[Path, str]] = []
    if config:
        if config.get('install_root'):
            roots.append(((ws / config['install_root']).resolve(strict=False), '${WRAPPER_OCCT_INSTALL_ROOT}'))
        if config.get('compile_commands'):
            roots.append(((ws / config['compile_commands']).resolve(strict=False).parent, '${WRAPPER_OCCT_BUILD_ROOT}'))
    roots.append((ws, '${CMAKE_SOURCE_DIR}'))
    roots.sort(key=lambda item: -len(item[0].parts))
    return roots


def _format_include_directory(value: str, roots: list[tuple[Path, str]]) -> str:
    if roots:
        candidate = Path(value).resolve(strict=False)
        for root, variable in roots:
            try:
                relative = candidate.relative_to(root).as_posix()
            except ValueError:
                continue
            suffix = '' if relative == '.' else '/' + _cmake_escape_literal(relative)
            return f'"{variable}{suffix}"'
    return cmake_quote(value)


def author_projects(workspace: Path, config: dict, plan: dict | None = None) -> list[str]:
    modules = plan["modules"] if plan else config["modules"]
    by_name = {module["name"]: module for module in modules}
    meta = meta_packages(config)
    for name, module in meta.items():
        by_name.setdefault(name, module)
    configured = {module["name"]: module for module in config["modules"]}
    package_layout(config, plan)  # reject an invalid grouping before writing any project
    names = sorted(by_name)
    written: list[str] = []
    for name in names:
        module = by_name[name]
        directory = workspace / "managed" / f"OCCT.Wrapper.{name}"
        directory.mkdir(parents=True, exist_ok=True)
        references = "\n".join(f'    <ProjectReference Include="../OCCT.Wrapper.{dependency}/OCCT.Wrapper.{dependency}.csproj" />' for dependency in module["depends_on"])
        extra = "\n    <IncludeBuildOutput>false</IncludeBuildOutput>" if name in meta else ""
        if configured.get(name, module).get("nuget_package", name) != name:
            # Shipped inside another package; only the lead module project is packed.
            # The historical Bootstrap profile still packs Foundation on its own.
            extra += "\n    <IsPackable Condition=\"'$(WrapperProfile)' != 'Bootstrap'\">false</IsPackable>"
        netstandard = ""
        if name == "Foundation":
            netstandard = """
  <ItemGroup Condition="'$(WrapperProfile)' != 'Bootstrap' and '$(TargetFramework)' == 'netstandard2.0'">
    <PackageReference Include="System.Memory" Version="4.5.5" />
  </ItemGroup>"""
        bootstrap = ""
        if name == "Foundation":
            bootstrap = """
  <ItemGroup Condition="'$(WrapperProfile)' == 'Bootstrap'">
    <Compile Include="../../generated/bootstrap/csharp/Foundation/*.cs" LinkBase="Generated" />
    <InternalsVisibleTo Include="OCCT.Wrapper.InteropProbe" />
    <None Include="../../packages/README.md" Pack="true" PackagePath="/README.md" />
    <None Include="../../artifacts/win-x64/$(Configuration)/native-build/bin/OCCT.Wrapper.Foundation.Native.dll" Pack="true" PackagePath="runtimes/win-x64/native" />
    <None Include="../../artifacts/win-x64/$(Configuration)/occt-install/bin/TKernel.dll" Pack="true" PackagePath="runtimes/win-x64/native" />
    <None Include="../../artifacts/win-x64/$(Configuration)/occt-install/bin/TKMath.dll" Pack="true" PackagePath="runtimes/win-x64/native" />
    <None Include="../../packages/licenses/*" Pack="true" PackagePath="licenses" />
  </ItemGroup>"""
        # A dependency-only project has no internals to share with packages above it.
        friends = [] if name in meta else [other for other in names if other != name and _depends_on(by_name, other, name)]
        friend_items = "\n".join(f'    <InternalsVisibleTo Include="OCCT.Wrapper.{friend}" />' for friend in friends)
        if name == "Foundation":
            friend_items += '\n    <InternalsVisibleTo Include="OCCT.Wrapper.InteropProbe" />'
        project = f"""<Project Sdk="Microsoft.NET.Sdk">
  <PropertyGroup>
    <WrapperModule>{name}</WrapperModule>
    <PackageId>OCCT.Wrapper.{name}</PackageId>
    <Description>SWIG-generated OCCT {name} bindings for .NET 6+, .NET Standard 2.0, and .NET Framework 4.6.2+.</Description>{extra}
  </PropertyGroup>
  <Import Project="../Module.props" Condition="'$(WrapperProfile)' != 'Bootstrap'" />{netstandard}
  <ItemGroup Condition="'$(WrapperProfile)' != 'Bootstrap' and !Exists('$(WrapperGeneratedRoot)/managed/$(WrapperModule).props')">
{references}
{friend_items}
  </ItemGroup>{bootstrap}
  <Import Project="../Module.targets" Condition="'$(WrapperProfile)' != 'Bootstrap'" />
</Project>
"""
        path = directory / f"OCCT.Wrapper.{name}.csproj"
        path.write_text(project, encoding="utf-8", newline="\n")
        written.append(str(path.relative_to(workspace)))
    _solution(workspace, names)
    written.append("OCCT.CSharp.Wrapper.sln")
    return written


def _depends_on(modules: dict, source: str, target: str, seen: set[str] | None = None) -> bool:
    seen = set() if seen is None else seen
    if source in seen:
        return False
    seen.add(source)
    return any(dependency == target or _depends_on(modules, dependency, target, seen) for dependency in modules[source]["depends_on"])


def _solution(workspace: Path, names: list[str]) -> None:
    existing = workspace / "OCCT.CSharp.Wrapper.sln"
    bootstrap = workspace / "OCCT.CSharp.Wrapper.Bootstrap.sln"
    if existing.exists() and not bootstrap.exists():
        bootstrap.write_bytes(existing.read_bytes())
    project_type = "{FAE04EC0-301F-11D3-BF4B-00C04F79EFBC}"
    lines = ["Microsoft Visual Studio Solution File, Format Version 12.00", "# Visual Studio Version 17"]
    identifiers: list[str] = []
    for name in names:
        project = f"OCCT.Wrapper.{name}"
        identifier = "{" + str(uuid.uuid5(uuid.NAMESPACE_URL, "occtwrap/" + project)).upper() + "}"
        identifiers.append(identifier)
        lines += [f'Project("{project_type}") = "{project}", "managed\\{project}\\{project}.csproj", "{identifier}"', "EndProject"]
    lines += ["Global", "\tGlobalSection(SolutionConfigurationPlatforms) = preSolution", "\t\tRelease|Any CPU = Release|Any CPU", "\t\tDebug|Any CPU = Debug|Any CPU", "\tEndGlobalSection", "\tGlobalSection(ProjectConfigurationPlatforms) = postSolution"]
    for identifier in identifiers:
        for configuration in ("Release", "Debug"):
            lines += [f"\t\t{identifier}.{configuration}|Any CPU.ActiveCfg = {configuration}|Any CPU", f"\t\t{identifier}.{configuration}|Any CPU.Build.0 = {configuration}|Any CPU"]
    lines += ["\tEndGlobalSection", "EndGlobal", ""]
    existing.write_text("\n".join(lines), encoding="utf-8", newline="\n")


def emit_native_plan(path: Path, plan: dict, discovery: dict, *, workspace: Path | None = None, config: dict | None = None) -> None:
    include_roots = _native_include_roots(workspace, config)
    emit_support_headers(path.parent / "native-includes", discovery)
    callback_support = plan.get('scoped_callback_support', {})
    for category, base in (('native_headers', path.parent / 'native-includes'),
                           ('managed_sources', path.parent / 'csharp')):
        for row in callback_support.get(category, []):
            source = Path(row['path'])
            if sha256(source) != row['sha256'] or Path(row['filename']).name != row['filename']:
                raise ValueError('Qualified scoped callback support input changed or has an invalid name')
            if category == 'managed_sources' and row['module'] not in {'Foundation', 'Geometry', 'Modeling', 'OCAF', 'XDE'}:
                raise ValueError('Scoped callback managed support has an invalid owner')
            target = base / row['module'] / row['filename'] if category == 'managed_sources' else base / row['filename']
            target.parent.mkdir(parents=True, exist_ok=True)
            if source.resolve() != target.resolve():
                if target.exists():
                    raise ValueError('Scoped callback staging would overwrite another source')
                target.write_bytes(source.read_bytes())
            if sha256(target) != row['sha256']:
                raise ValueError('Scoped callback staged source differs from qualified input')
    owner_header = plan.get('persistent_template_owner_header')
    if owner_header:
        source = Path(owner_header['path'])
        if sha256(source) != owner_header['sha256']:
            raise ValueError('Qualified persistent owner header changed before staging')
        target = path.parent / 'native-includes' / 'OCCTPersistentOwners.hxx'
        if source.resolve() != target.resolve():
            if target.exists():
                raise ValueError('Persistent owner staging would overwrite another header')
            target.write_bytes(source.read_bytes())
        if sha256(target) != owner_header['sha256']:
            raise ValueError('Persistent owner staged header differs from qualified source')
    lines = ["# Generated module targets; do not hand-edit."]
    headers = discovery["headers"]
    for module in plan["modules"]:
        name = module["name"]
        toolkits = sorted(set(module["toolkits"]) | {h["toolkit"] for h in headers if h["module"] == name})
        toolkits = [name for name in toolkits if discovery.get('toolkit_kinds', {}).get(name, 'library') == 'library']
        quoted = " ".join('"' + toolkit + '"' for toolkit in toolkits)
        lines += [
            f'add_library(OCCT.Wrapper.{name}.Native SHARED "${{WRAPPER_GENERATED_ROOT}}/cpp/{name}/{name}_wrap.cxx")',
            f'configure_bridge(OCCT.Wrapper.{name}.Native)',
            f'target_include_directories(OCCT.Wrapper.{name}.Native PRIVATE "${{WRAPPER_GENERATED_ROOT}}/native-includes")',
            f'target_link_libraries(OCCT.Wrapper.{name}.Native PRIVATE {quoted})',
        ]
        context = module.get('native_compilation', {})
        if module.get('native_definitions'):
            definitions = emit_sources(path.parent / 'native-sources' / name, module['native_definitions'])
            for source in definitions:
                lines.append(f'target_sources(OCCT.Wrapper.{name}.Native PRIVATE "${{WRAPPER_GENERATED_ROOT}}/native-sources/{name}/{source}")')
        for symbol in module.get('native_exports', []):
            lines.append(f'target_link_options(OCCT.Wrapper.{name}.Native PRIVATE '+cmake_quote('/EXPORT:'+symbol)+')')
        for field, command in (('include_directories', 'target_include_directories'), ('definitions', 'target_compile_definitions')):
            if context.get(field):
                if field == 'include_directories':
                    formatted = sorted(dict.fromkeys(_format_include_directory(value, include_roots) for value in context[field]))
                    values = ' '.join(formatted)
                else:
                    values = ' '.join(cmake_quote(value) for value in context[field])
                lines.append(f'{command}(OCCT.Wrapper.{name}.Native PRIVATE {values})')
        if any(row['module'] == name for row in plan.get('reviewed_input_contracts', {}).get('window_handles', [])):
            # IsWindow needs <windows.h> without OCCT's NOUSER; see BindingWin32Window.cxx.
            lines.append(f'target_sources(OCCT.Wrapper.{name}.Native PRIVATE "${{CMAKE_SOURCE_DIR}}/native/common/BindingWin32Window.cxx")')
            lines.append(f'target_link_libraries(OCCT.Wrapper.{name}.Native PRIVATE user32)')
        if name == "Foundation":
            if plan.get('scoped_callback_contracts'):
                lines.append('target_sources(OCCT.Wrapper.Foundation.Native PRIVATE "${CMAKE_SOURCE_DIR}/native/common/ScopedCallbacks.cxx")')
            if plan.get('support_type_owners', {}).get('Utf8Symbol') == 'Foundation':
                lines.append('target_sources(OCCT.Wrapper.Foundation.Native PRIVATE "${CMAKE_SOURCE_DIR}/native/common/Utf8Symbols.cxx")')
            if plan.get('exception_storage_contracts'):
                lines.append('target_sources(OCCT.Wrapper.Foundation.Native PRIVATE "${CMAKE_SOURCE_DIR}/native/common/BindingExceptionStorage.cxx")')
            if plan.get('manual_lifetime_contracts'):
                lines.append('target_sources(OCCT.Wrapper.Foundation.Native PRIVATE "${CMAKE_SOURCE_DIR}/native/common/BindingManualLifetime.cxx")')
            if plan.get('raw_allocation_contracts') or plan.get('allocator_storage_contracts'):
                lines.append('target_sources(OCCT.Wrapper.Foundation.Native PRIVATE "${CMAKE_SOURCE_DIR}/native/common/BindingRawStorage.cxx")')
            lines += [
                'target_sources(OCCT.Wrapper.Foundation.Native PRIVATE "${CMAKE_SOURCE_DIR}/native/common/BindingOwners.cxx")',
                'target_sources(OCCT.Wrapper.Foundation.Native PRIVATE "${CMAKE_SOURCE_DIR}/native/common/BindingTrace.cxx")',
                'target_sources(OCCT.Wrapper.Foundation.Native PRIVATE "${CMAKE_SOURCE_DIR}/native/common/BindingViews.cxx")',
                'target_compile_definitions(OCCT.Wrapper.Foundation.Native PRIVATE OCCT_WRAPPER_FOUNDATION_EXPORTS)',
            ]
        else:
            lines.append(f"target_link_libraries(OCCT.Wrapper.{name}.Native PRIVATE OCCT.Wrapper.Foundation.Native)")
        native_modules={row['name'] for row in plan['modules']}
        for dependency in sorted(set(module.get('depends_on',[]))-{'Foundation'}):
            if dependency not in native_modules or dependency==name:
                raise ValueError('Native bridge dependency is absent or cyclic: '+name+' -> '+dependency)
            lines.append(f'target_link_libraries(OCCT.Wrapper.{name}.Native PRIVATE OCCT.Wrapper.{dependency}.Native)')
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")


def emit_support_headers(root: Path, discovery: dict) -> None:
    """Copy manifest-listed implementation headers omitted by OCCT install.

    These are unchanged build inputs, never separately indexed public APIs.
    Keep their relative source identities and hashes in the generated snapshot.
    """
    packages = {(str(Path(h["path"]).parent), h["toolkit"], h["package"])
                for h in discovery["headers"]}
    inputs = {}
    for directory, toolkit, package in sorted(packages):
        manifest = Path(directory) / "FILES.cmake"
        for name in cmake_list(manifest, f"OCCT_{package}_FILES"):
            if not name.endswith(".pxx"):
                continue
            if Path(name).name != name or "/" in name or "\\" in name:
                raise ValueError("Non-flat implementation header: " + name)
            source = Path(directory) / name
            if name in inputs:
                raise ValueError("Ambiguous implementation header: " + name)
            inputs[name] = (source, dict(source=f"{toolkit}/{package}/{name}", sha256=sha256(source)))
    root.mkdir(parents=True, exist_ok=True)
    for name, (source, row) in sorted(inputs.items()):
        target = root / name
        target.write_bytes(source.read_bytes())
        if sha256(target) != row["sha256"]:
            raise ValueError("Implementation header changed while copying: " + str(source))
    write_json(root / "source-inputs.json", {"scope": "unmodified OCCT implementation headers for bridge compilation only",
               "files": [{"path": name, **row} for name, (_, row) in sorted(inputs.items())]})


def emit_managed_plan(root: Path, config: dict, plan: dict) -> None:
    """Generated dependency/friend graph, without mutating authored projects."""
    modules = {module["name"]: module for module in plan["modules"]}
    meta = meta_packages(config)
    modules.update(meta)
    root.mkdir(parents=True, exist_ok=True)
    for name, module in sorted(modules.items()):
        lines = ["<Project>", "  <ItemGroup>"]
        for dependency in sorted(module["depends_on"]):
            lines.append(f'    <ProjectReference Include="$(MSBuildProjectDirectory)/../OCCT.Wrapper.{dependency}/OCCT.Wrapper.{dependency}.csproj" />')
        for friend in sorted(modules):
            if name not in meta and friend != name and _depends_on(modules, friend, name):
                lines.append(f'    <InternalsVisibleTo Include="OCCT.Wrapper.{friend}" />')
        lines += ["  </ItemGroup>", "</Project>", ""]
        (root / f"{name}.props").write_text("\n".join(lines), encoding="utf-8", newline="\n")
