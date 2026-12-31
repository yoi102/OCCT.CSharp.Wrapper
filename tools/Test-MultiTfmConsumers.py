"""Run isolated Windows package-consumer verification across:
- Modern .NET: net6.0, net7.0, net8.0, net9.0, net10.0, net11.0 (console + Viewer.Wpf)
- .NET Standard 2.0 class library consumed by both net48 and net10.0 hosts
- .NET Framework: net462, net472, net48, net481 (default no-RID buildTransitive native copy,
  explicit -r win-x64, all 7 negative deployment cases with real x86 binary, and x86 build guard)

Every target runs in its own isolated directory with strict feed/cache/publish provenance.
"""
from __future__ import annotations

from pathlib import Path
from xml.sax.saxutils import escape
import argparse
import os
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "generator"))
from occtwrap.consumer_assets import build_workspace, inspect_consumption, relative_file, select_manifest
from occtwrap.delivery import inspect_feed
from occtwrap.frameworks import SUPPORTED_NET_PACKAGE_FRAMEWORKS, framework_major
from occtwrap.managed_contracts import independent_output
from occtwrap.model import confined, read_json, sha256, write_json
from occtwrap.packages import package_id_prefix
from occtwrap.provenance import host_rid, now, run_logged, source_inventory
from occtwrap.targeting_pack import bundled_version


DEFAULT_NETFX_FRAMEWORKS = ("net462", "net472", "net48", "net481")
NEGATIVES = (
    "missing-bridge",
    "mixed-version",
    "wrong-rid-manifest",
    "changed-file-hash",
    "missing-resource",
    "missing-dependency-manifest",
    "wrong-architecture-binary",
)


def _persistent_path_snapshot() -> dict:
    if os.name != "nt":
        return {"platform": os.name}
    import winreg
    out = {}
    for scope, hive, subkey in (
        ("user", winreg.HKEY_CURRENT_USER, r"Environment"),
        ("machine", winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment"),
    ):
        try:
            with winreg.OpenKey(hive, subkey) as key:
                value, kind = winreg.QueryValueEx(key, "Path")
                out[scope] = {"kind": kind, "length": len(value), "sha256": __import__("hashlib").sha256(value.encode("utf-8")).hexdigest().upper()}
        except FileNotFoundError:
            out[scope] = None
    return out


def _isolated_run_env(out_dir: Path, dotnet: Path, base_env: dict[str, str]) -> dict[str, str]:
    run_env = dict(base_env)
    for name in ("packages", "dotnet-home", "http-cache", "temp"):
        (out_dir / name).mkdir(parents=True, exist_ok=True)
    run_env.update(
        DOTNET_ROOT=str(dotnet.parent),
        DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="0",
        DOTNET_MULTILEVEL_LOOKUP="0",
        DOTNET_CLI_HOME=str(out_dir / "dotnet-home"),
        NUGET_PACKAGES=str(out_dir / "packages"),
        NUGET_HTTP_CACHE_PATH=str(out_dir / "http-cache"),
        DOTNET_CLI_TELEMETRY_OPTOUT="1",
        DOTNET_SKIP_FIRST_TIME_EXPERIENCE="1",
        DOTNET_NOLOGO="1",
        DOTNET_CLI_USE_MSBUILD_SERVER="0",
        MSBUILDDISABLENODEREUSE="1",
        TEMP=str(out_dir / "temp"),
        TMP=str(out_dir / "temp"),
    )
    return run_env


def _write_nuget_config(path: Path, feed: Path, *, include_netstandard_deps: bool = False,
                        pkg_prefix: str = "OCCT.Wrapper") -> None:
    dotnet_patterns = (
        '<package pattern="Microsoft.NETCore.App.*"/>'
        '<package pattern="Microsoft.WindowsDesktop.App.*"/>'
        '<package pattern="Microsoft.AspNetCore.App.*"/>'
    )
    if include_netstandard_deps:
        dotnet_patterns += (
            '<package pattern="System.Memory"/>'
            '<package pattern="System.Buffers"/>'
            '<package pattern="System.Numerics.Vectors"/>'
            '<package pattern="System.Runtime.CompilerServices.Unsafe"/>'
            '<package pattern="NETStandard.Library"/>'
            '<package pattern="Microsoft.NETCore.Platforms"/>'
        )
    path.write_text(
        '<configuration><fallbackPackageFolders><clear/></fallbackPackageFolders>'
        '<packageSources><clear/><add key="candidate" value="' + escape(str(feed), {'"': '&quot;'}) + '"/>'
        '<add key="dotnet" value="https://api.nuget.org/v3/index.json"/></packageSources>'
        f'<packageSourceMapping><clear/><packageSource key="candidate"><package pattern="{pkg_prefix}.*"/></packageSource>'
        f'<packageSource key="dotnet">{dotnet_patterns}</packageSource></packageSourceMapping></configuration>',
        encoding="utf-8",
    )


def _subset_inspection(inspection: dict, project: Path) -> dict:
    pkg_prefix = package_id_prefix(inspection)
    id_prefix = pkg_prefix + "."
    packages = {row["package"]: row["depends_on"] for row in inspection["packages"]}
    direct = set()
    for node in ET.parse(project).iter("PackageReference"):
        include = node.attrib.get("Include", "").replace("$(WrapperPackagePrefix)", pkg_prefix)
        if include.startswith(id_prefix):
            direct.add(include.removeprefix(id_prefix))
    selected, pending = set(), list(direct)
    while pending:
        pkg = pending.pop()
        if pkg in selected:
            continue
        selected.add(pkg)
        pending.extend(packages[pkg])
    return {**inspection, "packages": [row for row in inspection["packages"] if row["package"] in selected]}


def _run_isolated_exe(exe: Path, args: list[str], cwd: Path, dotnet: Path, out_dir: Path, name: str) -> None:
    env = {
        k: v for k, v in os.environ.items()
        if not k.startswith(("CSF_", "OCCT_", "OpenCASCADE_")) and k != "CASROOT"
    }
    sys_root = os.environ["SystemRoot"]
    env["PATH"] = f"{sys_root}\\System32;{sys_root}"
    env["DOTNET_ROOT"] = str(dotnet.parent)
    env["DOTNET_ADD_GLOBAL_TOOLS_TO_PATH"] = "0"
    env["DOTNET_MULTILEVEL_LOOKUP"] = "0"
    run_logged([str(exe), *args], cwd, env, out_dir, name)


def _prepare_negative(directory: Path, scenario: str, wrong_arch: Path) -> tuple[str, str]:
    manifest_path = directory / "occt/manifests" / ("OCAF.json" if scenario == "missing-resource" else "Foundation.json")
    document = read_json(manifest_path)
    manifest = select_manifest(document, "win-x64")
    expected = "InvalidOperationException"
    if scenario == "missing-bridge":
        bridge = next(row for row in manifest["files"] if row["kind"] == "bridge")
        original = relative_file(directory, bridge["runtime_path"])
        original.rename(original.with_name(original.name + ".removed"))
        expected, fragment = "FileNotFoundException", bridge["runtime_path"]
    elif scenario == "mixed-version":
        manifest["version"] = "0.0.0-mixed"
        fragment = "Mixed or duplicate OCCT module"
    elif scenario == "wrong-rid-manifest":
        manifest["rid"] = "win-arm64"
        expected, fragment = "BadImageFormatException", "requires win-x64"
    elif scenario == "changed-file-hash":
        manifest["files"][0]["sha256"] = "0" * 64
        fragment = "differs from its package"
    elif scenario == "missing-resource":
        manifest["resources"][0]["path"] = "occt/nonexistent-resource"
        expected, fragment = "DirectoryNotFoundException", "nonexistent-resource"
    elif scenario == "missing-dependency-manifest":
        path = directory / "occt/manifests/Topology.json"
        path.rename(path.with_suffix(".json.removed"))
        fragment = "requires missing deployment module"
    elif scenario == "wrong-architecture-binary":
        bridge = next(row for row in manifest["files"] if row["kind"] == "bridge")
        target = relative_file(directory, bridge["runtime_path"])
        target.rename(target.with_name(target.name + ".original"))
        shutil.copyfile(wrong_arch, target)
        bridge["sha256"] = sha256(target)
        expected, fragment = "BadImageFormatException", "actual architecture"
    else:
        raise ValueError("Unknown negative scenario: " + scenario)
    write_json(manifest_path, document)
    return expected, fragment


def _verify_wpf_publish(workspace: Path, feed: Path, inspection: dict, dotnet: Path, sdk_version: str,
                        tfm: str, out_dir: Path, env: dict[str, str]) -> dict:
    wpf_tfm = tfm + "-windows"
    out_dir.mkdir(parents=True, exist_ok=False)
    run_env = _isolated_run_env(out_dir, dotnet, env)
    cache = out_dir / "packages"
    copied = out_dir / "source"
    publish = out_dir / "中文 日本語 publish" / "Viewer.Wpf"
    copied.mkdir(parents=True, exist_ok=True)
    write_json(copied / "global.json", {"sdk": {"version": sdk_version, "rollForward": "disable", "allowPrerelease": False}})
    for name in ("Directory.Build.props", "Directory.Build.targets"):
        shutil.copyfile(workspace / name, copied / name)
    for folder in ("Viewer.Wpf", "Common"):
        dest = copied / "samples" / folder
        dest.mkdir(parents=True, exist_ok=True)
        for path in (workspace / "samples" / folder).iterdir():
            if path.is_file() and path.suffix in (".cs", ".csproj", ".xaml"):
                shutil.copyfile(path, dest / path.name)
    pkg_prefix = package_id_prefix(inspection)
    prefix_prop = "-p:WrapperPackagePrefix=" + pkg_prefix
    nuget = out_dir / "NuGet.Config"
    _write_nuget_config(nuget, feed, include_netstandard_deps=False, pkg_prefix=pkg_prefix)
    project = copied / "samples" / "Viewer.Wpf" / "Viewer.Wpf.csproj"
    version_prop = "-p:WrapperVersion=" + inspection["version"]
    tfm_prop = "-p:SampleTargetFramework=" + wpf_tfm
    run_logged(
        [str(dotnet), "restore", str(project), "--configfile", str(nuget), "--packages", str(cache), "--use-lock-file",
         "--no-http-cache", "-r", "win-x64", "-p:SelfContained=false", version_prop, prefix_prop, tfm_prop,
         "-p:RestoreFallbackFolders=", "-p:RestoreAdditionalProjectFallbackFolders="],
        copied, run_env, out_dir, "wpf.restore",
    )
    assets = project.parent / "obj" / "project.assets.json"
    lock = project.parent / "packages.lock.json"
    restored = {str(p): sha256(p) for p in (assets, lock)}
    run_logged(
        [str(dotnet), "publish", str(project), "--no-restore", "-c", "Release", "-r", "win-x64",
         "--self-contained", "false", "-o", str(publish), version_prop, prefix_prop, tfm_prop,
         "-p:UseSharedCompilation=false", "-nr:false", "-p:TreatWarningsAsErrors=true"],
        copied, run_env, out_dir, "wpf.publish",
    )
    if restored != {str(p): sha256(p) for p in (assets, lock)}:
        raise ValueError("Viewer.Wpf publish changed restored assets/lock: " + wpf_tfm)
    provenance = inspect_consumption(feed, _subset_inspection(inspection, project), assets, lock, cache, publish, project, framework=wpf_tfm)
    write_json(out_dir / "wpf.asset-provenance.json", provenance)
    return {
        "framework": wpf_tfm,
        "sdk_version": sdk_version,
        "status": "passed_build_and_provenance",
        "asset_provenance": str(out_dir / "wpf.asset-provenance.json"),
        "ui": "not_run",
    }


def _verify_netframework(workspace: Path, feed: Path, inspection: dict, dotnet: Path, sdk_version: str,
                         tfm: str, wrong_arch: Path, out_dir: Path, base_env: dict[str, str],
                         *, run_negatives_and_rid: bool = False) -> dict:
    out_dir.mkdir(parents=True, exist_ok=False)
    run_env = _isolated_run_env(out_dir, dotnet, base_env)
    pkg_prefix = package_id_prefix(inspection)
    prefix_prop = "-p:WrapperPackagePrefix=" + pkg_prefix
    cache = out_dir / "packages"
    nuget = out_dir / "NuGet.Config"
    _write_nuget_config(nuget, feed, include_netstandard_deps=True, pkg_prefix=pkg_prefix)
    foreign_cwd = out_dir / "foreign-cwd"
    foreign_cwd.mkdir()

    def run_mode(mode_name: str, with_rid: bool) -> dict:
        mode_dir = out_dir / mode_name
        src_dir = mode_dir / "source"
        pub_dir = mode_dir / "中文 日本語 publish" / mode_name
        work_dir = mode_dir / "work"
        src_dir.mkdir(parents=True)
        write_json(src_dir / "global.json", {"sdk": {"version": sdk_version, "rollForward": "disable", "allowPrerelease": False}})
        for name in ("Directory.Build.props", "Directory.Build.targets"):
            (src_dir / name).write_text("<Project />\n", encoding="utf-8")
        for path in (workspace / "tests" / "NetFramework.Consumer").iterdir():
            if path.is_file() and path.suffix in (".cs", ".csproj"):
                shutil.copyfile(path, src_dir / path.name)
        project = src_dir / "NetFramework.Consumer.csproj"
        version_prop = "-p:WrapperVersion=" + inspection["version"]
        tfm_prop = "-p:ConsumerTargetFramework=" + tfm
        rid_args = ["-r", "win-x64"] if with_rid else []
        run_logged(
            [str(dotnet), "restore", str(project), "--configfile", str(nuget), "--packages", str(cache),
             "--no-http-cache", *rid_args, version_prop, prefix_prop, tfm_prop,
             "-p:RestoreFallbackFolders=", "-p:RestoreAdditionalProjectFallbackFolders=", "-nr:false"],
            src_dir, run_env, mode_dir, f"{mode_name}.restore",
        )
        assets = src_dir / "obj" / "project.assets.json"
        lock = src_dir / "packages.lock.json"
        restored = {str(p): sha256(p) for p in (assets, lock)}
        run_logged(
            [str(dotnet), "publish", str(project), "--no-restore", "-c", "Release", *rid_args,
             "-o", str(pub_dir), version_prop, prefix_prop, tfm_prop,
             "-p:UseSharedCompilation=false", "-nr:false"],
            src_dir, run_env, mode_dir, f"{mode_name}.publish",
        )
        if restored != {str(p): sha256(p) for p in (assets, lock)}:
            raise ValueError(f".NET Framework publish changed restored assets/lock: {tfm} ({mode_name})")
        provenance = inspect_consumption(feed, inspection, assets, lock, cache, pub_dir, project, framework=tfm)
        write_json(mode_dir / "asset-provenance.json", provenance)
        res_path = mode_dir / "results.json"
        _run_isolated_exe(pub_dir / "NetFramework.Consumer.exe", [str(res_path), str(work_dir)], foreign_cwd, dotnet, mode_dir, f"{mode_name}.run")
        doc = read_json(res_path)
        if doc.get("status") != "passed" or not str(doc.get("framework", "")).startswith(".NET Framework 4."):
            raise RuntimeError(f".NET Framework consumer failed for {tfm} ({mode_name}): {doc}")
        return {
            "status": "passed",
            "runtime": doc["framework"],
            "is_64bit": doc["is_64bit"],
            "cases": f"{sum(1 for r in doc['results'] if r['status'] == 'passed')}/{len(doc['results'])}",
            "publish_dir": str(pub_dir),
            "asset_provenance": str(mode_dir / "asset-provenance.json"),
            "results_json": str(res_path),
        }

    default_res = run_mode("no-rid-x64", with_rid=False)
    entry: dict = {
        "status": "passed",
        "sdk_version": sdk_version,
        "no_rid_x64": default_res,
    }
    if run_negatives_and_rid:
        entry["explicit_rid_win_x64"] = run_mode("explicit-rid-win-x64", with_rid=True)
        # Verify all 7 negative deployment scenarios on .NET Framework.
        neg_root = out_dir / "negatives"
        neg_passed = 0
        for scenario in NEGATIVES:
            neg_dir = neg_root / scenario
            shutil.copytree(Path(default_res["publish_dir"]), neg_dir)
            exp_type, fragment = _prepare_negative(neg_dir, scenario, wrong_arch)
            neg_res = neg_root / f"{scenario}.results.json"
            _run_isolated_exe(
                neg_dir / "NetFramework.Consumer.exe",
                ["--expect-deployment-error", str(neg_res), exp_type, fragment],
                foreign_cwd, dotnet, neg_root, f"neg.{scenario}",
            )
            if read_json(neg_res).get("status") != "passed":
                raise RuntimeError(f".NET Framework negative scenario failed: {scenario}")
            neg_passed += 1
        entry["negative_cases"] = f"{neg_passed}/{len(NEGATIVES)}"

        # Verify MSBuild CheckOCCTNetFrameworkArchitecture rejects PlatformTarget=x86.
        x86_dir = out_dir / "x86-guard"
        x86_src = x86_dir / "source"
        x86_src.mkdir(parents=True)
        write_json(x86_src / "global.json", {"sdk": {"version": sdk_version, "rollForward": "disable", "allowPrerelease": False}})
        for name in ("Directory.Build.props", "Directory.Build.targets"):
            (x86_src / name).write_text("<Project />\n", encoding="utf-8")
        for path in (workspace / "tests" / "NetFramework.Consumer").iterdir():
            if path.is_file() and path.suffix in (".cs", ".csproj"):
                shutil.copyfile(path, x86_src / path.name)
        x86_proj = x86_src / "NetFramework.Consumer.csproj"
        run_logged(
            [str(dotnet), "restore", str(x86_proj), "--configfile", str(nuget), "--packages", str(cache),
             "--no-http-cache", "-p:WrapperVersion=" + inspection["version"], prefix_prop, "-p:ConsumerTargetFramework=" + tfm,
             "-p:PlatformTarget=x86", "-p:RestoreFallbackFolders=", "-p:RestoreAdditionalProjectFallbackFolders=", "-nr:false"],
            x86_src, run_env, x86_dir, "x86.restore",
        )
        proc = subprocess.run(
            [str(dotnet), "build", str(x86_proj), "--no-restore", "-c", "Release",
             "-p:WrapperVersion=" + inspection["version"], prefix_prop, "-p:ConsumerTargetFramework=" + tfm,
             "-p:PlatformTarget=x86", "-p:UseSharedCompilation=false", "-nr:false"],
            cwd=x86_src, env=run_env, capture_output=True, text=True, check=False,
        )
        combined = proc.stdout + "\n" + proc.stderr
        (x86_dir / "x86-build.log").write_text(combined, encoding="utf-8")
        if proc.returncode == 0 or ("64-bit native binaries only" not in combined and "bundles win-x64 native binaries only" not in combined):
            raise RuntimeError(f"Expected x86 architecture guard error on {tfm}; exit={proc.returncode}")
        entry["x86_build_guard"] = "passed_rejected_x86"
    return entry


def _verify_netstandard20_library(workspace: Path, feed: Path, inspection: dict, dotnet: Path, sdk_version: str,
                                  out_dir: Path, base_env: dict[str, str]) -> dict:
    """Build a netstandard2.0 class library against the feed and run it from both net48 and net10.0 hosts."""
    out_dir.mkdir(parents=True, exist_ok=False)
    run_env = _isolated_run_env(out_dir, dotnet, base_env)
    pkg_prefix = package_id_prefix(inspection)
    prefix_prop = "-p:WrapperPackagePrefix=" + pkg_prefix
    cache = out_dir / "packages"
    nuget = out_dir / "NuGet.Config"
    _write_nuget_config(nuget, feed, include_netstandard_deps=True, pkg_prefix=pkg_prefix)
    src = out_dir / "source"
    lib_dir = src / "NetStandard.Consumer"
    lib_dir.mkdir(parents=True)
    write_json(src / "global.json", {"sdk": {"version": sdk_version, "rollForward": "disable", "allowPrerelease": False}})
    for name in ("Directory.Build.props", "Directory.Build.targets"):
        (src / name).write_text("<Project />\n", encoding="utf-8")
    for path in (workspace / "tests" / "NetStandard.Consumer").iterdir():
        if path.is_file() and path.suffix in (".cs", ".csproj"):
            shutil.copyfile(path, lib_dir / path.name)
    lib_proj = lib_dir / "NetStandard.Consumer.csproj"
    ver_prop = "-p:WrapperVersion=" + inspection["version"]
    run_logged(
        [str(dotnet), "restore", str(lib_proj), "--configfile", str(nuget), "--packages", str(cache),
         "--no-http-cache", ver_prop, prefix_prop, "-p:RestoreFallbackFolders=", "-p:RestoreAdditionalProjectFallbackFolders=", "-nr:false"],
        src, run_env, out_dir, "ns20.restore",
    )
    run_logged(
        [str(dotnet), "build", str(lib_proj), "--no-restore", "-c", "Release", ver_prop, prefix_prop,
         "-p:UseSharedCompilation=false", "-nr:false"],
        src, run_env, out_dir, "ns20.build",
    )
    lib_assets = lib_dir / "obj" / "project.assets.json"
    lib_lock = lib_dir / "packages.lock.json"
    provenance = inspect_consumption(
        feed, _subset_inspection(inspection, lib_proj), lib_assets, lib_lock, cache,
        lib_dir / "bin" / "Release" / "netstandard2.0", lib_proj, framework="netstandard2.0",
    )
    write_json(out_dir / "ns20.asset-provenance.json", provenance)

    hosts = {}
    foreign_cwd = out_dir / "foreign-cwd"
    foreign_cwd.mkdir()
    for host_tfm, extra_props, rid_args, exe_name in (
        ("net48", "<PlatformTarget>x64</PlatformTarget><Prefer32Bit>false</Prefer32Bit>", [], "Host.exe"),
        ("net10.0", "", ["-r", "win-x64"], "Host.exe"),
    ):
        host_dir = src / f"Host.{host_tfm}"
        host_dir.mkdir()
        (host_dir / "Host.csproj").write_text(
            f'<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><OutputType>Exe</OutputType>'
            f'<TargetFramework>{host_tfm}</TargetFramework>{extra_props}<LangVersion>14.0</LangVersion></PropertyGroup>'
            f'<ItemGroup><ProjectReference Include="../NetStandard.Consumer/NetStandard.Consumer.csproj" /></ItemGroup></Project>\n',
            encoding="utf-8",
        )
        (host_dir / "Program.cs").write_text(
            'using System;\nusing System.Runtime.InteropServices;\n'
            'Console.WriteLine("HOST=" + RuntimeInformation.FrameworkDescription + "|" + NetStandardConsumer.OcctNetStandardFacade.RunSmoke(args[0]));\n',
            encoding="utf-8",
        )
        pub = out_dir / f"publish-{host_tfm}"
        run_logged(
            [str(dotnet), "restore", str(host_dir / "Host.csproj"), "--configfile", str(nuget), "--packages", str(cache),
             "--no-http-cache", *rid_args, ver_prop, prefix_prop, "-p:RestoreFallbackFolders=", "-p:RestoreAdditionalProjectFallbackFolders=", "-nr:false"],
            src, run_env, out_dir, f"ns20.{host_tfm}.restore",
        )
        run_logged(
            [str(dotnet), "publish", str(host_dir / "Host.csproj"), "--no-restore", "-c", "Release", *rid_args,
             "-o", str(pub), ver_prop, prefix_prop, "-p:UseSharedCompilation=false", "-nr:false"],
            src, run_env, out_dir, f"ns20.{host_tfm}.publish",
        )
        _run_isolated_exe(pub / exe_name, [str(out_dir / f"work-{host_tfm}")], foreign_cwd, dotnet, out_dir, f"ns20.{host_tfm}.run")
        stdout = (out_dir / f"ns20.{host_tfm}.run.log").read_text(encoding="utf-8").strip()
        if "volume=6000.0;min=5.000000;" not in stdout:
            raise RuntimeError(f"netstandard2.0 library host {host_tfm} output unexpected: {stdout}")
        hosts[host_tfm] = {"status": "passed", "output": stdout}
    return {
        "status": "passed",
        "asset_provenance": str(out_dir / "ns20.asset-provenance.json"),
        "hosts": hosts,
    }


def _incomplete_host_packs(dotnet: Path, sdk_version: str, tfm: str) -> list[str]:
    """Detect broken host targeting-pack directories (e.g. servicing remnants missing FrameworkList.xml)."""
    sdk_dir = dotnet.parent / "sdk" / sdk_version
    packs_dir = dotnet.parent / "packs"
    broken: list[str] = []
    for pack in ("Microsoft.NETCore.App.Ref", "Microsoft.WindowsDesktop.App.Ref"):
        try:
            ver = bundled_version(sdk_dir, pack, tfm)
        except ValueError:
            continue
        pack_path = packs_dir / pack / ver
        if pack_path.is_dir() and not (pack_path / "data" / "FrameworkList.xml").is_file():
            broken.append(f"{pack}/{ver}")
    return broken


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--build-run", type=Path, required=True)
    parser.add_argument("--feed", type=Path, required=True)
    parser.add_argument("--wrong-architecture-binary", type=Path, required=True)
    parser.add_argument("--run-dir", required=True, help="Workspace-relative new run directory under --workspace.")
    parser.add_argument("--pwsh", type=Path, required=True, help="PowerShell 7.4+ executable.")
    parser.add_argument("--dotnet", type=Path, default=Path(r"C:\Program Files\dotnet\dotnet.exe"))
    parser.add_argument("--sdk-10", default="10.0.402", help="Exact SDK used for net6.0..net10.0, netstandard2.0, and net462..net481.")
    parser.add_argument("--sdk-11", default="11.0.101", help="Exact SDK used for net11.0.")
    parser.add_argument("--frameworks", nargs="*", default=list(SUPPORTED_NET_PACKAGE_FRAMEWORKS))
    parser.add_argument("--netfx-frameworks", nargs="*", default=list(DEFAULT_NETFX_FRAMEWORKS))
    parser.add_argument("--skip-wpf", action="store_true")
    parser.add_argument("--skip-netstandard", action="store_true")
    args = parser.parse_args()

    if host_rid() != "win-x64":
        raise ValueError("Multi-TFM Windows consumer verification requires actual win-x64.")
    workspace = args.workspace.resolve(strict=True)
    build_run = args.build_run.resolve(strict=True)
    feed = args.feed.resolve(strict=True)
    wrong_arch = args.wrong_architecture_binary.resolve(strict=True)
    pwsh = args.pwsh.resolve(strict=True)
    dotnet = args.dotnet.resolve(strict=True)
    out = confined(workspace, args.run_dir)
    independent_output([build_run, feed], out)
    out.mkdir(parents=True, exist_ok=False)

    build_workspace(build_run)
    config = read_json(build_run / "production-config.json")
    plan = read_json(build_run / "binding-plan.json")
    inspection = inspect_feed(feed, config, plan, "win-x64")
    if inspection != read_json(build_run / "package-inspection.json"):
        raise ValueError("Supplied feed differs from the build run's package inspection.")

    path_before = _persistent_path_snapshot()
    state = {
        "schema_version": 1,
        "status": "running",
        "started_at": now(),
        "version": config["wrapper_version"],
        "package_framework": inspection["framework"],
        "package_frameworks": inspection.get("frameworks", [inspection["framework"]]),
        "rid": "win-x64",
        "build_run": str(build_run),
        "feed": str(feed),
        "source_fingerprint": source_inventory(workspace)["fingerprint"],
        "sdk_10": args.sdk_10,
        "sdk_11": args.sdk_11,
        "frameworks": {},
        "netframework": {},
        "netstandard20": None,
        "path_before": path_before,
        "clean_machine": "not_run",
        "ci": "not_run",
    }
    summary_path = out / "multi-tfm-summary.json"
    write_json(summary_path, state)

    base_env = {
        k: v for k, v in os.environ.items()
        if not k.startswith(("CSF_", "OCCT_", "OpenCASCADE_")) and k != "CASROOT"
    }
    base_env.update(
        DOTNET_ROOT=str(dotnet.parent),
        DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="0",
        DOTNET_MULTILEVEL_LOOKUP="0",
        DOTNET_CLI_TELEMETRY_OPTOUT="1",
        DOTNET_SKIP_FIRST_TIME_EXPERIENCE="1",
        DOTNET_NOLOGO="1",
        PYTHONDONTWRITEBYTECODE="1",
    )

    try:
        for tfm in args.frameworks:
            major = framework_major(tfm)
            sdk_version = args.sdk_11 if major >= 11 else args.sdk_10
            tfm_dir = out / tfm
            tfm_dir.mkdir(parents=True, exist_ok=False)
            consumer_run_dir = tfm_dir / "consumer-run"
            consumer_run_dir.mkdir()
            consumer_run_rel = consumer_run_dir.relative_to(workspace).as_posix()
            env = dict(base_env)
            env["DOTNET_CLI_HOME"] = str(tfm_dir / "dotnet-home")
            env["NUGET_PACKAGES"] = str(tfm_dir / "nuget-packages")
            env["NUGET_HTTP_CACHE_PATH"] = str(tfm_dir / "http-cache")
            (tfm_dir / "dotnet-home").mkdir()
            (tfm_dir / "nuget-packages").mkdir()
            (tfm_dir / "http-cache").mkdir()
            wpf_env = dict(base_env)
            broken_packs = _incomplete_host_packs(dotnet, sdk_version, tfm)
            if broken_packs:
                empty_packs = tfm_dir / "empty-packs"
                empty_packs.mkdir()
                env["NetCoreTargetingPackRoot"] = str(empty_packs)
                wpf_env["NetCoreTargetingPackRoot"] = str(empty_packs)
                print(f"  [note] Host packs incomplete ({', '.join(broken_packs)}); restoring official Microsoft packs into isolated cache via NetCoreTargetingPackRoot", flush=True)
            cmd = [
                str(pwsh), "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
                str(workspace / "tools" / "Test-ProductionConsumers.ps1"),
                "-RunDir", consumer_run_rel,
                "-BuildRun", str(build_run),
                "-Feed", str(feed),
                "-Python", str(Path(sys.executable).resolve()),
                "-Version", config["wrapper_version"],
                "-Framework", tfm,
                "-SdkVersion", sdk_version,
                "-Dotnet", str(dotnet),
                "-WrongArchitectureBinary", str(wrong_arch),
                "-NoSweep",
            ]
            log_path = tfm_dir / "driver.log"
            print(f"=== Testing {tfm} (SDK {sdk_version}) ===", flush=True)
            with log_path.open("xb") as log_file:
                proc = subprocess.run(cmd, cwd=workspace, env=env, stdout=log_file, stderr=subprocess.STDOUT, check=False)
            matrix_json = consumer_run_dir / "consumer-matrix" / "matrix.json"
            if proc.returncode != 0 or not matrix_json.is_file():
                raise RuntimeError(f"Consumer matrix failed for {tfm} (exit {proc.returncode}); see {log_path}")
            matrix = read_json(matrix_json)
            if matrix.get("status") != "passed_local_tfm_matrix_no_sweep":
                raise RuntimeError(f"Unexpected status for {tfm}: {matrix.get('status')}")
            fdd_res = read_json(consumer_run_dir / "consumer-matrix" / "framework-dependent.results.json")
            scd_res = read_json(consumer_run_dir / "consumer-matrix" / "self-contained.results.json")
            col_res = read_json(consumer_run_dir / "consumer-matrix" / "framework-dependent.collecting.results.json")
            entry = {
                "status": "passed",
                "sdk_version": sdk_version,
                "matrix_status": matrix["status"],
                "fdd_runtime": fdd_res["framework"],
                "scd_runtime": scd_res["framework"],
                "collecting_cases": f"{sum(1 for r in col_res['results'] if r['status'] == 'passed')}/{len(col_res['results'])}",
                "fdd_cases": f"{sum(1 for r in fdd_res['results'] if r['status'] == 'passed')}/{len(fdd_res['results'])}",
                "scd_cases": f"{sum(1 for r in scd_res['results'] if r['status'] == 'passed')}/{len(scd_res['results'])}",
                "negative_cases": f"{sum(1 for c in matrix['cases'] if c['name'] not in ('framework-dependent','framework-dependent.collecting','self-contained') and c['status'] == 'passed')}/7",
                "matrix_json": str(matrix_json),
            }
            if broken_packs:
                entry["isolated_targeting_packs_reason"] = broken_packs
            if not args.skip_wpf:
                print(f"=== Testing Viewer.Wpf publish/provenance on {tfm}-windows (SDK {sdk_version}) ===", flush=True)
                entry["viewer_wpf"] = _verify_wpf_publish(workspace, feed, inspection, dotnet, sdk_version, tfm, tfm_dir / "wpf", wpf_env)
            state["frameworks"][tfm] = entry
            write_json(summary_path, state)

        if not args.skip_netstandard:
            print("=== Testing netstandard2.0 class library (net48 + net10.0 hosts) ===", flush=True)
            state["netstandard20"] = _verify_netstandard20_library(
                workspace, feed, inspection, dotnet, args.sdk_10, out / "netstandard2.0", base_env,
            )
            write_json(summary_path, state)

        for nfx in args.netfx_frameworks:
            print(f"=== Testing .NET Framework {nfx} (SDK {args.sdk_10}) ===", flush=True)
            state["netframework"][nfx] = _verify_netframework(
                workspace, feed, inspection, dotnet, args.sdk_10, nfx, wrong_arch, out / nfx, base_env,
                run_negatives_and_rid=(nfx == "net48"),
            )
            write_json(summary_path, state)

        path_after = _persistent_path_snapshot()
        state["path_after"] = path_after
        state["path_unchanged"] = (path_before == path_after)
        if not state["path_unchanged"]:
            raise RuntimeError("Persistent PATH changed during multi-TFM consumer verification.")
        state["status"] = "passed_local_multi_tfm_matrix"
    except BaseException as error:
        state["path_after"] = _persistent_path_snapshot()
        state["path_unchanged"] = (path_before == state["path_after"])
        state.update(status="failed", error=str(error))
        raise
    finally:
        state["finished_at"] = now()
        write_json(summary_path, state)
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(str(exc), file=sys.stderr)
        raise SystemExit(1)
