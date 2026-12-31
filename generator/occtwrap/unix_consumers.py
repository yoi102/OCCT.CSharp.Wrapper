"""Explicit Linux/macOS package-consumer matrix. No build or CI entry invokes it.

Run only after verification is authorized, on the native RID host, against a
successful Pack run. This is local isolation, not clean-machine acceptance.
"""
from __future__ import annotations

from pathlib import Path
import argparse
import os
import shutil
import signal
import subprocess
import sys
from xml.sax.saxutils import escape

from .binary import inspect as inspect_binary
from .consumer_assets import build_workspace, inspect_consumption, relative_file, select_manifest
from .delivery import inspect_feed
from .managed_contracts import independent_output
from .multi_rid import inspect_candidate
from .model import confined, read_json, sha256, write_json
from .packages import package_id_prefix
from .provenance import host_rid, inventory, now


UNIX_RIDS = ("linux-x64", "linux-arm64", "osx-x64", "osx-arm64")
NEGATIVES = ("missing-bridge", "mixed-version", "wrong-rid-manifest", "changed-file-hash", "missing-resource", "missing-dependency-manifest")


def isolated_environment(matrix: Path, dotnet: Path, inherited: dict[str, str], display: str | None = None) -> dict[str, str]:
    # A whitelist prevents loader, startup-hook, MSBuild and NuGet environment
    # overrides from silently finding development-machine dependencies.
    keep = {"HOME", "USER", "LOGNAME", "TMPDIR", "TMP", "TEMP", "LANG", "LC_ALL", "LC_CTYPE", "TZ", "SSL_CERT_DIR", "SSL_CERT_FILE"}
    result = {key: value for key, value in inherited.items() if key in keep}
    result.update({"PATH": "/usr/bin:/bin", "DOTNET_ROOT": str(dotnet.parent), "DOTNET_MULTILEVEL_LOOKUP": "0",
                   "DOTNET_ADD_GLOBAL_TOOLS_TO_PATH": "0",
                   "DOTNET_CLI_HOME": str(matrix / "dotnet-home"), "NUGET_PACKAGES": str(matrix / "packages"),
                   "NUGET_HTTP_CACHE_PATH": str(matrix / "http-cache"), "DOTNET_CLI_TELEMETRY_OPTOUT": "1",
                   "DOTNET_SKIP_FIRST_TIME_EXPERIENCE": "1", "DOTNET_NOLOGO": "1", "DOTNET_CLI_USE_MSBUILD_SERVER": "0",
                   "MSBUILDDISABLENODEREUSE": "1"})
    # Only on request (--display), never inherited: without an X display the view members of the sweep have no receiver.
    if display is not None:
        result["DISPLAY"] = display
    return result


def command(command: list[str], cwd: Path, environment: dict, output: Path, name: str, timeout: int) -> dict:
    """Keep stdout/stderr separate and kill only this invocation's process group."""
    stdout, stderr = output / (name + ".stdout.log"), output / (name + ".stderr.log")
    record = {"name": name, "argv": command, "cwd": str(cwd), "started_at": now(),
              "status": "running", "stdout": str(stdout), "stderr": str(stderr), "timeout_seconds": timeout}
    write_json(output / (name + ".command.json"), record)
    try:
        with stdout.open("xb") as out, stderr.open("xb") as err:
            process = subprocess.Popen(command, cwd=cwd, env=environment, stdout=out, stderr=err, start_new_session=True)
            record["pid"] = process.pid
            write_json(output / (name + ".command.json"), record)
            try:
                code = process.wait(timeout=timeout)
                record.update(exit_code=code, timed_out=False, status="passed" if code == 0 else "failed")
            except subprocess.TimeoutExpired:
                try:
                    os.killpg(process.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                code = process.wait()
                record.update(exit_code=code, timed_out=True, status="failed")
            except BaseException:
                try:
                    os.killpg(process.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                process.wait()
                record.update(exit_code=process.returncode, status="interrupted")
                raise
    except BaseException as error:
        if record["status"] == "running":
            record.update(status="failed_to_start", exit_code=None)
        record["error"] = str(error)
        raise
    finally:
        record["finished_at"] = now()
        write_json(output / (name + ".command.json"), record)
    return record


def wrong_architecture(path: Path, rid: str) -> dict:
    observed = inspect_binary(path)
    expected_format = "ELF" if rid.startswith("linux-") else "Mach-O"
    if observed["format"] != expected_format or observed["architecture"] not in ("x64", "arm64") or observed["architecture"] == rid.split("-")[1]:
        raise ValueError("Supply a separately built shared library for the same OS and the other 64-bit architecture.")
    return {"path": str(path.resolve()), **observed, "execution": "never_loaded_or_called"}


def prepare_negative(directory: Path, scenario: str, rid: str, foreign: Path | None = None) -> tuple[str, str]:
    manifest_path = directory / "occt/manifests" / ("OCAF.json" if scenario == "missing-resource" else "Foundation.json")
    document = read_json(manifest_path)
    manifest = select_manifest(document, rid)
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
        manifest["rid"] = rid.split("-")[0] + ("-arm64" if rid.endswith("-x64") else "-x64")
        expected, fragment = "BadImageFormatException", "requires " + rid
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
        if foreign is None:
            raise ValueError("Wrong-architecture case needs an actual foreign library.")
        wrong_architecture(foreign, rid)
        bridge = next(row for row in manifest["files"] if row["kind"] == "bridge")
        target = relative_file(directory, bridge["runtime_path"])
        target.rename(target.with_name(target.name + ".original"))
        shutil.copyfile(foreign, target)
        bridge["sha256"] = sha256(target)  # Require the architecture check, not a hash mismatch.
        expected, fragment = "BadImageFormatException", "actual architecture"
    else:
        raise ValueError("Unknown negative scenario: " + scenario)
    write_json(manifest_path, document)
    return expected, fragment


def attribution_command(workspace: Path, build_run: Path, matrix: Path, mode: str) -> list[str]:
    """Runtime member attribution of one deployment's run, as Test-ProductionConsumers.ps1 does on Windows."""
    return [sys.executable, "-B", str(workspace / "tools/Attribute-RuntimeMembers.py"), "--build-run", str(build_run),
            "--consumer-report", str(matrix / (mode + ".results.json")),
            "--loaded-report", str(matrix / (mode + ".work") / "loaded-native-modules.json"),
            "--output", str(matrix / (mode + ".member-evidence"))]


def run(arguments) -> None:
    workspace = arguments.workspace.resolve()
    run_dir = confined(workspace, arguments.run_dir)
    matrix = confined(run_dir, "consumer-matrix")
    independent_output([arguments.merged_candidate or arguments.build_run], matrix)
    matrix.mkdir(parents=True, exist_ok=False)
    state = {"schema_version": 1, "status": "running", "started_at": now(), "commands": [], "cases": [],
             "asset_provenance": [], "clean_machine": "not_run", "ci": "not_run", "public_release": "not_authorized"}
    state_path = matrix / "matrix.json"
    write_json(state_path, state)
    try:
        evidence = matrix / "build-evidence"
        evidence.mkdir()
        merged = arguments.merged_candidate.resolve() if arguments.merged_candidate else None
        if merged:
            rid = host_rid()
            if rid not in UNIX_RIDS:
                raise ValueError("Merged consumption requires a Linux/macOS host RID.")
            inspection = inspect_candidate(merged, rid)
            build_run = merged / "evidence" / rid
            original_feed = merged / "feed"
            for name in ("multi-rid-candidate.json", "checksums.json"):
                shutil.copyfile(merged / name, matrix / ("input-" + name))
            state["merged_candidate"] = str(merged)
        else:
            build_run = arguments.build_run.resolve()
            build = read_json(build_run / "production-build.json")
            rid = build["rid"]
            original_feed = confined(build_workspace(build_run), build["feed"])
        for name in ("production-build.json", "production-config.json", "binding-plan.json", "production-toolchain.lock.json", "source-inputs.json"):
            shutil.copyfile(build_run / name, evidence / name)
        write_json(matrix / "build-evidence-files.json", inventory(evidence))
        build = read_json(evidence / "production-build.json")
        if build.get("status") != "packed" or build["rid"] != rid or rid not in UNIX_RIDS or rid != host_rid():
            raise ValueError("A packed production run and matching Linux/macOS host RID are required.")
        dotnet = arguments.dotnet.resolve()
        if not dotnet.is_file() or not os.access(dotnet, os.X_OK):
            raise ValueError("dotnet must be an explicit executable on this host.")
        config = read_json(evidence / "production-config.json")
        plan = read_json(evidence / "binding-plan.json")
        if not merged:
            inspection = inspect_feed(original_feed, config, plan, rid)
            if inspection != read_json(build_run / "package-inspection.json"):
                raise ValueError("Original feed differs from the completed production package inspection.")
        source, feed, foreign_cwd = (matrix / name for name in ("source", "feed", "foreign-working-directory"))
        for directory in (source, feed, foreign_cwd, matrix / "packages", matrix / "dotnet-home", matrix / "http-cache"):
            directory.mkdir()
        for row in inspection["packages"]:
            shutil.copyfile(original_feed / row["path"], feed / row["path"])
        copied = inspect_candidate(merged, rid, feed) if merged else inspect_feed(feed, config, plan, rid)
        if copied != inspection:
            raise ValueError("Copied consumer feed differs from the original candidate.")
        for path in sorted((workspace / "tests/Production.Consumer").iterdir()):
            if path.is_file() and path.suffix in (".cs", ".csproj"):
                shutil.copyfile(path, source / path.name)
        for path in sorted((workspace / "samples/Common").glob("*.cs")):
            if (source / path.name).exists():
                raise ValueError("Duplicate consumer source name: " + path.name)
            shutil.copyfile(path, source / path.name)
        shutil.copyfile(workspace / "global.json", matrix / "global.json")
        for name in ("Directory.Build.props", "Directory.Build.targets"):
            (matrix / name).write_text("<Project />\n", encoding="utf-8")
        write_json(matrix / "consumer-sources.json", inventory(source))
        driver_files = [workspace / "tools/Test-ProductionConsumers.py", workspace / "tools/Attribute-RuntimeMembers.py",
                        *(workspace / "generator/occtwrap" / name for name in ("unix_consumers.py", "consumer_assets.py", "delivery.py", "multi_rid.py", "managed_contracts.py", "binary.py", "model.py", "provenance.py"))]
        write_json(matrix / "driver-sources.json", inventory(workspace, driver_files))
        pkg_prefix = package_id_prefix(config)
        nuget = matrix / "NuGet.Config"
        nuget.write_text(f'''<configuration>
  <fallbackPackageFolders><clear/></fallbackPackageFolders>
  <packageSources><clear/><add key="candidate" value="{escape(str(feed), {chr(34): '&quot;'})}"/><add key="dotnet" value="https://api.nuget.org/v3/index.json"/></packageSources>
  <packageSourceMapping><clear/>
    <packageSource key="candidate"><package pattern="{pkg_prefix}.*"/></packageSource>
    <packageSource key="dotnet"><package pattern="Microsoft.NETCore.App.*"/><package pattern="Microsoft.AspNetCore.App.*"/><package pattern="Microsoft.WindowsDesktop.App.*"/></packageSource>
  </packageSourceMapping>
</configuration>
''', encoding="utf-8")
        environment = isolated_environment(matrix, dotnet, dict(os.environ), arguments.display)
        state.update(rid=rid, framework=arguments.framework, version=config["wrapper_version"], input_build_evidence=str(build_run), source_feed=str(original_feed),
                     local_feed=str(feed), dotnet=str(dotnet), dotnet_sha256=sha256(dotnet), python=str(Path(sys.executable).resolve()),
                     python_version=sys.version, environment=environment, packages=inspection["packages"])

        def invoke(argv: list[str], cwd: Path, name: str, behavior: bool = False) -> None:
            row = command(argv, cwd, environment, matrix, name, arguments.timeout_seconds)
            state["commands"].append(row)
            if behavior:
                state["cases"].append({"name": name, "status": row["status"], "command": name + ".command.json"})
            write_json(state_path, state)
            if row["status"] != "passed":
                raise RuntimeError("Consumer matrix command failed: " + name)

        invoke([str(dotnet), "--version"], source, "sdk-version")
        sdk = (matrix / "sdk-version.stdout.log").read_text(encoding="utf-8-sig").strip()
        if sdk != read_json(matrix / "global.json")["sdk"]["version"]:
            raise ValueError("Consumer SDK differs from global.json.")
        invoke([str(dotnet), "--list-runtimes"], source, "installed-runtimes")
        project = source / "Production.Consumer.csproj"
        version = config["wrapper_version"]
        for mode, self_contained in (("framework-dependent", "false"), ("self-contained", "true")):
            published = matrix / "中文 日本語 publish" / mode
            restore = [str(dotnet), "restore", str(project), "--configfile", str(nuget), "--packages", str(matrix / "packages"),
                       "--no-http-cache", "-r", rid, "-p:WrapperVersion=" + version, "-p:WrapperPackagePrefix=" + pkg_prefix,
                       "-p:ConsumerTargetFramework=" + arguments.framework,
                       "-p:SelfContained=" + self_contained,
                       "-p:RestoreFallbackFolders=", "-p:RestoreAdditionalProjectFallbackFolders=", "-nr:false"]
            if (source / "packages.lock.json").exists():
                restore.append("--locked-mode")
            invoke(restore, source, mode + ".restore")
            assets, lock = matrix / (mode + ".assets.json"), matrix / (mode + ".packages.lock.json")
            shutil.copyfile(source / "obj/project.assets.json", assets)
            shutil.copyfile(source / "packages.lock.json", lock)
            invoke([str(dotnet), "publish", str(project), "--no-restore", "-c", "Release", "-r", rid,
                    "--self-contained", self_contained, "-o", str(published), "-p:WrapperVersion=" + version,
                    "-p:WrapperPackagePrefix=" + pkg_prefix,
                    "-p:ConsumerTargetFramework=" + arguments.framework,
                    "-p:UseSharedCompilation=false", "-nr:false"], source, mode + ".publish")
            if sha256(assets) != sha256(source / "obj/project.assets.json") or sha256(lock) != sha256(source / "packages.lock.json"):
                raise ValueError("Publish changed the restored assets/lock inputs.")
            report = matrix / (mode + ".asset-provenance.json")
            try:
                write_json(report, inspect_consumption(feed, inspection, assets, lock, matrix / "packages", published, project, framework=arguments.framework))
            except Exception as error:
                write_json(report, {"status": "failed", "error": str(error), "runtime": "not_checked"})
                raise
            state["asset_provenance"].append(str(report))
            # The first run takes about a minute: every case but the sweep, while proxies that nothing keeps alive are finalized.
            runs = [(mode + ".collecting", ["--collect-continuously"])] if mode == "framework-dependent" else []
            for name, options in [*runs, (mode, [])]:
                invoke([str(published / "Production.Consumer"), str(matrix / (name + ".results.json")), str(matrix / (name + ".work")), *options],
                       foreign_cwd, name, behavior=True)
                # Exit code 0 alone is not enough: a native destructor run at process exit (Draw's Tcl_Exit(0)) can replace it.
                cases = read_json(matrix / (name + ".results.json")).get("results", [])
                failed_cases = [case.get("name") for case in cases if case.get("status") != "passed"]
                if not cases or failed_cases:
                    state["cases"][-1].update(status="failed", failed_cases=failed_cases)
                    write_json(state_path, state)
                    raise RuntimeError(f"Consumer cases failed in {name}: {', '.join(map(str, failed_cases))}")
            if not merged:
                # lc34-02 was attributed afterwards by hand; the Windows matrix has always done this step.
                invoke(attribution_command(workspace, build_run, matrix, mode), workspace, mode + ".member-evidence")
                state.setdefault("runtime_member_evidence", []).append(str(matrix / (mode + ".member-evidence")))
                write_json(state_path, state)
        scenarios = list(NEGATIVES)
        wrong = arguments.wrong_architecture_binary.resolve() if arguments.wrong_architecture_binary else None
        if wrong:
            state["wrong_architecture_input"] = wrong_architecture(wrong, rid)
            scenarios.append("wrong-architecture-binary")
        else:
            state["cases"].append({"name": "wrong-architecture-binary", "status": "not_run", "reason": "Supply an actual library built for the other architecture; changing the RID manifest is a separate case."})
        positive = matrix / "中文 日本語 publish/self-contained"
        for scenario in scenarios:
            negative = matrix / "negative" / scenario
            shutil.copytree(positive, negative)
            expected_type, fragment = prepare_negative(negative, scenario, rid, wrong)
            invoke([str(negative / "Production.Consumer"), "--expect-deployment-error", str(matrix / (scenario + ".results.json")), expected_type, fragment],
                   foreign_cwd, scenario, behavior=True)
        state["status"] = "passed_local_matrix_only" if wrong else "incomplete_wrong_architecture_not_run"
        state["notes"] = ["One host/RID only. This is not clean-machine, CI, viewer, native leak or public-release evidence.",
                          "Runtime reports record process/OS architecture; host_rid alone does not prove absence of emulation."]
    except BaseException as error:
        state.update(status="failed", error=str(error))
        raise
    finally:
        state["finished_at"] = now()
        write_json(state_path, state)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", type=Path, default=Path(__file__).resolve().parents[2])
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--build-run", type=Path)
    source.add_argument("--merged-candidate", type=Path)
    parser.add_argument("--run-dir", required=True)
    parser.add_argument("--dotnet", type=Path, required=True)
    parser.add_argument("--wrong-architecture-binary", type=Path)
    # The FULL-04 sweep (lc31-03; step 6, batch 14): on Linux each deployment took 8.2-8.3 h even alone (lc31-12).
    parser.add_argument("--display", help="X display for the consumer processes, such as :0 (default: none, a headless matrix)")
    parser.add_argument("--framework", default="net10.0", help="Consumer target framework (net6.0 through net11.0)")
    parser.add_argument("--timeout-seconds", type=int, default=43200)
    arguments = parser.parse_args()
    if not 30 <= arguments.timeout_seconds <= 86400:
        raise ValueError("Timeout must be between 30 and 86400 seconds.")
    run(arguments)
    return 0
