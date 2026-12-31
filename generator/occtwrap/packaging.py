"""Prepare per-package nuspecs from actual built files. No implicit global native bundle.

A package groups whole modules (see packages.package_layout); every module
keeps its own assembly, bridge, native owner set and deployment manifest."""
from __future__ import annotations

from pathlib import Path
from xml.sax.saxutils import escape
import json
import struct

from .model import confined, meta_packages, read_json, sha256, write_json
from .frameworks import (
    content_files_include,
    content_prefix,
    extra_package_dependencies,
    has_netstandard,
    lib_prefix,
    package_framework_label,
    package_frameworks,
)

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
MAX_ICON_BYTES = 1024 * 1024


def _verify_icon(path: Path) -> None:
    data = path.read_bytes()
    if len(data) > MAX_ICON_BYTES:
        raise ValueError(f"Package icon exceeds 1 MiB NuGet limit: {path} ({len(data)} bytes)")
    if len(data) < 24 or not data.startswith(PNG_SIGNATURE) or data[12:16] != b"IHDR":
        raise ValueError(f"Package icon must be a valid PNG image: {path}")
    width, height = struct.unpack(">II", data[16:24])
    if (width, height) != (128, 128):
        raise ValueError(f"Package icon must be 128x128 px for NuGet: {path} ({width}x{height})")


from .binary import dependency_closure, inspect
from .versioning import validate_version
from .occt_features import verify_dependency_files
from .packages import DEFAULT_PACKAGE_ID_PREFIX, package_id, package_id_prefix, package_layout


def third_party_assets(dependencies: list[dict], assets: dict, owners: dict, rid: str) -> dict:
    licenses = {owner: [] for owner in assets}
    for dependency in dependencies:
        root = verify_dependency_files(dependency)
        for item in dependency['native_assets']:
            path = confined(root, item['path'])
            owner = item['owner']
            names = {name.casefold() if rid.startswith('win-') else name for name in owners}
            key = path.name.casefold() if rid.startswith('win-') else path.name
            if key in names:
                raise ValueError('Duplicate third-party/OCCT native asset: ' + path.name)
            if owner not in assets:
                raise ValueError('Unknown third-party owner: ' + owner)
            owners[path.name] = owner
            assets[owner].append({'source': str(path), 'package_path': f'native/{rid}/{path.name}',
                                  'sha256': sha256(path), 'kind': 'third_party'})
        for owner in dependency['license_owners']:
            if owner not in licenses:
                raise ValueError('Unknown third-party license owner: ' + owner)
            for relative in dependency['licenses']:
                path = confined(root, relative)
                licenses[owner].append({'source': str(path),
                                        'package_path': 'licenses/' + dependency['id'] + '/' + relative,
                                        'sha256': sha256(path)})
    return licenses


def native_name(toolkit: str, rid: str) -> str:
    return toolkit + ".dll" if rid.startswith("win-") else "lib" + toolkit + (".dylib" if rid.startswith("osx-") else ".so")


def toolkit_asset(install: Path, toolkit: str, kind: str, rid: str) -> tuple[Path, str]:
    if kind == 'executable':
        if rid == 'win-x64':
            return install / 'bin' / (toolkit + '.exe'), 'executable'
        if rid == 'linux-x64':
            return install / 'bin' / toolkit, 'executable'
        raise ValueError('Executable packaging is implemented for win-x64 and linux-x64 only; validate other RIDs independently.')
    if kind != 'library':
        raise ValueError('Unknown upstream target kind: ' + kind)
    return install / ('bin' if rid.startswith('win-') else 'lib') / native_name(toolkit, rid), 'toolkit'


def prepare(workspace: Path, config: dict, discovery: dict, plan: dict, native_root: Path, rid: str, configuration: str, output: Path) -> dict:
    install = workspace / config["install_root"]
    version = validate_version(config, read_json(workspace / config["source_lock"]))
    frameworks = package_frameworks(config)
    primary_framework = frameworks[0]
    content = content_prefix(frameworks)
    content_include = content_files_include(frameworks)
    owners: dict[str, str] = {}
    assets: dict[str, list[dict]] = {module["name"]: [] for module in config["modules"]}
    for toolkit, owner in sorted(discovery["toolkit_owners"].items()):
        path, asset_kind = toolkit_asset(install, toolkit, discovery.get('toolkit_kinds', {}).get(toolkit, 'library'), rid)
        if not path.is_file():
            raise FileNotFoundError(f"Required native toolkit is not installed: {path}")
        paths = [path]
        if rid.startswith("linux-") and asset_kind == 'toolkit':
            # Dependents record the SONAME; Draw plugins load the unversioned
            # name. The fully versioned file is neither, so it is not shipped.
            soname = inspect(path)['soname']
            if soname is None or '/' in soname or not soname.startswith(path.name):
                raise ValueError('Linux toolkit requires a local SONAME: ' + path.name)
            if soname != path.name:
                versioned = path.parent / soname
                if not versioned.is_file():
                    raise FileNotFoundError('SONAME file is not installed: ' + str(versioned))
                paths.append(versioned)
        elif rid.startswith("osx-"):
            paths += sorted(path.parent.glob(path.stem + ".*" + path.suffix))
        for binary in paths:
            if binary.name in owners:
                raise ValueError("Duplicate native asset: " + binary.name)
            owners[binary.name] = owner
            assets[owner].append({"source": str(binary), "package_path": f"native/{rid}/{binary.name}", "sha256": sha256(binary), "kind": asset_kind})
    for module in plan["modules"]:
        name = module["name"]
        path = native_root / "bin" / native_name(f"OCCT.Wrapper.{name}.Native", rid)
        if not path.is_file():
            raise FileNotFoundError("Bridge is not built: " + str(path))
        if path.name in owners:
            raise ValueError("Duplicate native bridge: " + path.name)
        owners[path.name] = name
        assets[name].append({"source": str(path), "package_path": f"native/{rid}/{path.name}", "sha256": sha256(path), "kind": "bridge"})
    licenses = third_party_assets(config.get('occt_feature_inputs', {}).get('dependencies', []), assets, owners, rid)
    # Metadata is not enough: inspect actual PE imports (including delay imports),
    # ELF NEEDED/RPATH, and Mach-O load commands before preparing any package.
    closure = dependency_closure(assets, plan["modules"], rid)
    write_json(output / "native-dependencies.json", closure)
    resources: dict[str, list[dict]] = {module["name"]: [] for module in config["modules"]}
    resource_paths: dict[str, str] = {}
    for item in config["resources"]:
        owner = item.get("shared_owner", item["owner"])
        directory = install / item["source"]
        if not directory.is_dir():
            raise FileNotFoundError("Required OCCT resource directory is missing: " + str(directory))
        resources[owner].append({"path": "occt/" + item["target"], "environment": item["environment"]})
        for path in sorted(directory.rglob("*")):
            if not path.is_file():
                continue
            target = content + "occt/" + item["target"] + "/" + path.relative_to(directory).as_posix()
            if target in resource_paths:
                if resource_paths[target] != owner:
                    raise ValueError("Resource has multiple owners: " + target)
                continue
            resource_paths[target] = owner
            assets[owner].append({"source": str(path), "package_path": target, "sha256": sha256(path), "kind": "resource"})
    modules = {m["name"]: m for m in plan["modules"]}
    meta = meta_packages(config)
    modules.update(meta)
    layout = package_layout(config, plan)
    manifests, packages = [], []
    output.mkdir(parents=True, exist_ok=True)
    # One deployment manifest per module, as before: the runtime and the
    # per-module ownership checks do not depend on how modules are packaged.
    module_files: dict[str, list[dict]] = {}
    for name, module in modules.items():
        files = list(assets[name])
        if name not in meta:
            managed_root = workspace / config.get("managed_root", "managed")
            for fw in frameworks:
                assembly = managed_root / f"OCCT.Wrapper.{name}" / "bin" / configuration / fw / f"OCCT.Wrapper.{name}.dll"
                if not assembly.is_file():
                    raise FileNotFoundError("Managed module is not built: " + str(assembly))
                files.append({
                    "source": str(assembly),
                    "package_path": f"{lib_prefix(fw)}{assembly.name}",
                    "sha256": sha256(assembly),
                    "kind": "managed",
                    "framework": fw,
                })
        deployed = []
        for item in files:
            if item["kind"] == "resource":
                runtime_path = item["package_path"].removeprefix(content)
            elif item["kind"] == "managed":
                runtime_path = Path(item["source"]).name
            else:
                runtime_path = "occt/native/" + Path(item["source"]).name
            entry = {"runtime_path": runtime_path, "sha256": item["sha256"], "kind": item["kind"]}
            if item["kind"] == "managed" and len(frameworks) > 1:
                entry["framework"] = item["framework"]
            deployed.append(entry)
        manifest = {"schema_version": 1, "module": name, "version": version, "rid": rid, "configuration": configuration, "abi_fingerprint": plan["abi_fingerprint"], "files": deployed, "resources": resources[name], "depends_on": module["depends_on"], "runtime_verification": "not_run"}
        manifest_path = output / f"{name}.manifest.json"
        write_json(manifest_path, manifest)
        files.append({"source": str(manifest_path), "package_path": f"{content}occt/manifests/{name}.json"})
        module_files[name] = files
        manifests.append({"module": name, "manifest": str(manifest_path), "package": next(p for p, row in layout.items() if name in row["modules"])})
    include_netfx_build = has_netstandard(frameworks)
    id_prefix = package_id_prefix(config)
    for name, package in layout.items():
        pkg_id = package_id(name, config)
        files = [item for member in package["modules"] for item in module_files[member]]
        target_path = output / f"{pkg_id}.targets"
        target_path.write_text(_targets(frameworks, rid), encoding="utf-8", newline="\n")
        files.append({"source": str(target_path), "package_path": f"buildTransitive/{pkg_id}.targets"})
        if include_netfx_build:
            files.append({"source": str(target_path), "package_path": f"build/{pkg_id}.targets"})
        dep_groups = []
        for fw in frameworks:
            wrapper_deps = "".join(f'<dependency id="{package_id(dependency, config)}" version="[{version}]" />' for dependency in package["depends_on"])
            extra_deps = "".join(
                f'<dependency id="{escape(dep_id)}" version="{escape(dep_ver)}" />'
                for dep_id, dep_ver in sorted(extra_package_dependencies(package["modules"], fw).items())
            )
            dep_groups.append(f'<group targetFramework="{fw}">{wrapper_deps}{extra_deps}</group>')
        dependencies_xml = "".join(dep_groups)
        root_license = workspace / "LICENSE"
        bundled_mit = workspace / "packages" / "licenses" / "LICENSE_MIT.txt"
        if root_license.is_file() and bundled_mit.is_file() and sha256(root_license) != sha256(bundled_mit):
            raise ValueError("Bundled packages/licenses/LICENSE_MIT.txt differs from repository root LICENSE.")
        for path in sorted((workspace / "packages" / "licenses").glob("*")):
            if path.is_file():
                files.append({"source": str(path), "package_path": "licenses/" + path.name})
        third_party = {}
        for member in package["modules"]:
            for item in licenses[member]:
                if third_party.setdefault(item["package_path"], item)["sha256"] != item["sha256"]:
                    raise ValueError("Third-party notice differs between modules of one package: " + item["package_path"])
        files.extend(third_party.values())
        files.append({"source": str(workspace / "packages" / "README.md"), "package_path": "README.md"})
        icon_path = workspace / "packages" / "icon.png"
        if icon_path.is_file():
            _verify_icon(icon_path)
        files.append({"source": str(icon_path), "package_path": "icon.png"})
        paths = [item["package_path"].casefold() for item in files]
        if len(paths) != len(set(paths)):
            raise ValueError("Package would contain duplicate entries: " + name)
        members = "" if package["modules"] == [name] else " (" + ", ".join(package["modules"]) + ")"
        summary = escape(package["description"] or f"SWIG-generated OCCT {name}{members}")
        xml_files = "\n".join(f'    <file src="{escape(item["source"], {chr(34): "&quot;"})}" target="{item["package_path"]}" />' for item in files)
        tags = "occt opencascade cad brep step iges 3d geometry swig csharp dotnet netstandard netframework" if include_netfx_build else "occt opencascade cad brep step iges 3d geometry swig csharp dotnet"
        if config.get("backend_profile") == "gles" or id_prefix.endswith(".GLES"):
            tags += " gles opengles angle"
        elif rid.startswith("linux-") or id_prefix.endswith(".Linux"):
            tags += " linux"
        profile_suffix = "" if id_prefix == DEFAULT_PACKAGE_ID_PREFIX else f" [{id_prefix}]"
        nuspec = f"""<?xml version="1.0" encoding="utf-8"?>
<package xmlns="http://schemas.microsoft.com/packaging/2013/05/nuspec.xsd">
  <metadata>
    <id>{pkg_id}</id><version>{version}</version><authors>OCCT.CSharp.Wrapper contributors</authors>
    <description>{summary}, {escape(package_framework_label(frameworks))}, {rid}{escape(profile_suffix)}. MIT-licensed wrapper bundling OCCT (LGPL-2.1 with OCCT exception); validation is recorded separately.</description>
    <license type="file">licenses/LICENSE_MIT.txt</license>
    <projectUrl>https://github.com/yoi102/OCCT.CSharp.Wrapper</projectUrl>
    <repository type="git" url="https://github.com/yoi102/OCCT.CSharp.Wrapper.git" />
    <icon>icon.png</icon>
    <tags>{tags}</tags>
    <readme>README.md</readme><requireLicenseAcceptance>false</requireLicenseAcceptance>
    <dependencies>{dependencies_xml}</dependencies>
    <contentFiles><files include="{content_include}" buildAction="None" copyToOutput="false" flatten="false" /></contentFiles>
  </metadata>
  <files>
{xml_files}
  </files>
</package>
"""
        (output / f"{name}.nuspec").write_text(nuspec, encoding="utf-8", newline="\n")
        # The package is packed through the project of the module it is named after.
        packages.append({"package": name, "id": pkg_id, "modules": package["modules"], "depends_on": package["depends_on"],
                         "project": f"managed/OCCT.Wrapper.{name}/OCCT.Wrapper.{name}.csproj", "nuspec": str(output / f"{name}.nuspec")})
    report = {"status": "prepared_not_consumption_verified", "framework": primary_framework, "frameworks": list(frameworks), "package_id_prefix": id_prefix, "native_owners": owners, "resource_owners": resource_paths, "packages": packages, "modules": manifests, "native_dependencies": str(output / "native-dependencies.json"), "public_release": "not_authorized", "wrapper_license": "MIT"}
    write_json(output / "packaging-plan.json", report)
    return report


def _targets(frameworks: str | tuple[str, ...] = "net6.0", rid: str = "win-x64") -> str:
    content = content_prefix(frameworks)
    netfx_blocks = ""
    if has_netstandard(frameworks):
        if rid == "win-x64":
            netfx_blocks = """
  <Target Name="CheckOCCTNetFrameworkArchitecture" BeforeTargets="PrepareForBuild" Condition="'$(DesignTimeBuild)' != 'true' and '$(TargetFrameworkIdentifier)' == '.NETFramework'">
    <Error Condition="'$(PlatformTarget)' == 'x86' or '$(Platform)' == 'x86'" Text="OCCT.CSharp.Wrapper bundles 64-bit native binaries only; set PlatformTarget to x64 and Prefer32Bit to false." />
    <Warning Condition="'$(Prefer32Bit)' == 'true' and '$(PlatformTarget)' != 'x64'" Text="OCCT.CSharp.Wrapper requires a 64-bit process on .NET Framework; set PlatformTarget to x64 and Prefer32Bit to false." />
  </Target>"""
        else:
            netfx_blocks = f"""
  <Target Name="CheckOCCTNetFrameworkRid" BeforeTargets="PrepareForBuild" Condition="'$(DesignTimeBuild)' != 'true' and '$(TargetFrameworkIdentifier)' == '.NETFramework'">
    <Error Text="This OCCT.CSharp.Wrapper package bundles {rid} native binaries only and cannot run on .NET Framework (Windows x64 required)." />
  </Target>"""
    return f"""<Project>
  <Target Name="CheckOCCTSingleRid" BeforeTargets="PrepareForBuild" Condition="'$(DesignTimeBuild)' != 'true' and '$(RuntimeIdentifier)' != '' and '$(RuntimeIdentifier)' != '{rid}'">
    <Error Text="This OCCT.CSharp.Wrapper package bundles {rid} native binaries only; requested RuntimeIdentifier '$(RuntimeIdentifier)' is not supported." />
  </Target>{netfx_blocks}
  <ItemGroup Condition="'$(TargetFrameworkIdentifier)' != '.NETStandard'">
    <None Include="$(MSBuildThisFileDirectory)../native/{rid}/**/*">
      <Link>occt/native/%(RecursiveDir)%(Filename)%(Extension)</Link>
      <CopyToOutputDirectory>PreserveNewest</CopyToOutputDirectory>
      <CopyToPublishDirectory>PreserveNewest</CopyToPublishDirectory>
      <Visible>false</Visible>
    </None>
  </ItemGroup>
  <ItemGroup>
    <Content Include="$(MSBuildThisFileDirectory)../{content}occt/**/*">
      <Link>occt/%(RecursiveDir)%(Filename)%(Extension)</Link>
      <CopyToOutputDirectory>PreserveNewest</CopyToOutputDirectory>
      <CopyToPublishDirectory>PreserveNewest</CopyToPublishDirectory>
      <Visible>false</Visible>
    </Content>
  </ItemGroup>
</Project>
"""
