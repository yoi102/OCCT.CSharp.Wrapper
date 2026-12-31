"""Native-host production build driver; invoked only after validation resumes."""
from __future__ import annotations

from pathlib import Path
import argparse
import hashlib
import json
import os
import re
import shutil
import sys
import tarfile

from .delivery import inspect_feed
from .frameworks import contract_filename, managed_members_filename, package_frameworks
from .model import confined, read_json, sha256, write_json
from .provenance import host_rid, install_inventory, inventory, now, run_logged, source_inventory, tool_environment, verify_tools
from .member_evidence import apply_counts, managed as managed_members, native as native_members
from .packaging import native_name
from .versioning import validate_version
from .occt_features import resolve_build_profile, verify_configured_profile
from .source_overrides import prepare as prepare_source_overrides, verify_application as verify_source_overrides, require_sdk_identity


def verify_occt_source(workspace: Path, config: dict, tool_lock: dict) -> None:
    upstream = read_json(workspace / config["source_lock"])
    download = next(item for item in upstream["downloads"] if item["id"] == "occt")
    archive = confined(workspace, download["archive"])
    if sha256(archive) != download["sha256"]:
        raise ValueError("OCCT archive does not match its frozen official download hash.")
    current = inventory(confined(workspace, config["source_root"]))
    if current != tool_lock["source_inventory"]:
        raise ValueError("OCCT source differs from the captured production source inventory.")
    # Hash archive members without extracting or executing upstream content.
    members = {}
    with tarfile.open(archive, "r:gz") as stream:
        for member in stream:
            if member.isdir():
                continue
            parts = Path(member.name).parts
            if not member.isfile() or len(parts) < 2 or ".." in parts:
                raise ValueError("Unsupported OCCT archive entry: " + member.name)
            name = Path(*parts[1:]).as_posix()
            if name in members:
                raise ValueError("Duplicate OCCT archive member: " + name)
            extracted = stream.extractfile(member)
            if extracted is None:
                raise ValueError("Unreadable OCCT archive member.")
            digest = hashlib.sha256()
            with extracted:
                for block in iter(lambda: extracted.read(1024 * 1024), b""):
                    digest.update(block)
            members[name] = digest.hexdigest().upper()
    if members != {row["path"]: row["sha256"] for row in current["files"]}:
        raise ValueError("OCCT source tree differs from its official frozen archive. Keep patches separate.")


def linux_toolchain_options(abi: dict, descriptor: dict | None) -> list[str]:
    """Pin the captured sysroot, linker and archiver; never fall back to host /usr tools."""
    options = []
    root_name = abi.get("sysroot")
    if root_name is not None:
        roots = (descriptor or {}).get("sdk_roots", {})
        if root_name not in roots:
            raise ValueError("The Linux ABI names a sysroot that is not a captured SDK root.")
        options.append("-DCMAKE_SYSROOT=" + Path(roots[root_name]).as_posix())
    linker = abi.get("linker")
    if linker is not None:
        if linker != "lld" or abi.get("compiler_family") != "Clang":
            raise ValueError("Only the captured Clang/LLD linker is supported on Linux.")
        compiler = Path((descriptor or {}).get("tools", {}).get("cxx", {}).get("path", ""))
        archiver, ranlib = compiler.with_name("llvm-ar"), compiler.with_name("llvm-ranlib")
        if not archiver.is_file() or not ranlib.is_file():
            raise ValueError("LLD builds require llvm-ar/llvm-ranlib beside the captured compiler.")
        options += ["-DCMAKE_LINKER_TYPE=LLD", "-DCMAKE_AR=" + archiver.as_posix(), "-DCMAKE_RANLIB=" + ranlib.as_posix()]
    return options


def platform_options(rid: str, abi: dict, descriptor: dict | None = None) -> list[str]:
    if abi.get("cpp_standard") != 17 or abi.get("configuration") != "Release":
        raise ValueError("Production profiles require C++17 / Release.")
    if rid.startswith("win-"):
        if rid != "win-x64" or abi.get("crt") != "MultiThreadedDLL":
            raise ValueError("Windows currently requires win-x64 / Release dynamic CRT.")
        return ["-DCMAKE_POLICY_DEFAULT_CMP0091=NEW", "-DCMAKE_MSVC_RUNTIME_LIBRARY=MultiThreadedDLL",
                "-DCMAKE_OBJECT_PATH_MAX=240",
                "-DCMAKE_C_FLAGS_RELEASE=/O2 /Ob2 /DNDEBUG", "-DCMAKE_CXX_FLAGS_RELEASE=/O2 /Ob2 /DNDEBUG"]
    if rid.startswith("linux-"):
        if not re.fullmatch(r"\d+\.\d+(?:\.\d+)?", abi.get("glibc_baseline", "")) or not abi.get("distribution"):
            raise ValueError("Declare the actual Linux build distribution and glibc baseline before freezing tools.")
        return ["-DCMAKE_BUILD_WITH_INSTALL_RPATH=ON", "-DCMAKE_INSTALL_RPATH=$ORIGIN", "-DCMAKE_INSTALL_RPATH_USE_LINK_PATH=OFF",
                *linux_toolchain_options(abi, descriptor)]
    if rid.startswith("osx-"):
        target = abi.get("macos_deployment_target")
        if not target or not re.fullmatch(r"\d+\.\d+(?:\.\d+)?", target):
            raise ValueError("Freeze a concrete macOS deployment target.")
        return ["-DCMAKE_BUILD_WITH_INSTALL_RPATH=ON", "-DCMAKE_INSTALL_RPATH=@loader_path",
                "-DCMAKE_INSTALL_RPATH_USE_LINK_PATH=OFF", "-DCMAKE_INSTALL_NAME_DIR=@rpath", "-DINSTALL_NAME_DIR=@rpath",
                "-DCMAKE_OSX_ARCHITECTURES=" + ("arm64" if rid.endswith("arm64") else "x86_64"),
                "-DCMAKE_OSX_DEPLOYMENT_TARGET=" + target]
    raise ValueError("No platform options for " + rid)


def occt_configuration(command: list[str]) -> list[str]:
    """Compare build options independently of the isolated source/output paths."""
    normalized = []
    skip = False
    for item in command:
        if skip:
            normalized.append("<isolated-path>")
            skip = False
        elif item in ("-S", "-B"):
            normalized.append(item)
            skip = True
        elif item.startswith("-DINSTALL_DIR="):
            normalized.append("-DINSTALL_DIR=<isolated-path>")
        elif item.startswith('-DCMAKE_PROJECT_TOP_LEVEL_INCLUDES='):
            normalized.append('-DCMAKE_PROJECT_TOP_LEVEL_INCLUDES=<source-override-hook>')
        else:
            normalized.append(item)
    return normalized


def reuse_occt(previous_run: Path, tool_lock: Path, configuration: list[str], install: Path, run: Path,
               feature_fingerprint: str | None = None, workspace: Path | None = None,
               source_override_fingerprint: str | None = None) -> dict:
    """Reuse only an inventoried successful upstream install, never wrapper outputs."""
    previous_run = previous_run.resolve(strict=True)
    manifest_path = previous_run / "occt-install-inventory.json"
    manifest = read_json(manifest_path)
    require_sdk_identity(manifest, source_override_fingerprint)
    if manifest["status"] != "built_installed_and_inventory_captured":
        raise ValueError("Upstream reuse requires an inventoried successful OCCT installation.")
    if manifest.get("feature_fingerprint") != feature_fingerprint:
        raise ValueError("Reused OCCT feature/dependency identity differs.")
    if manifest["tool_lock_sha256"] != sha256(previous_run / "production-toolchain.lock.json"):
        raise ValueError("Reused OCCT toolchain/source lock differs from the current verified lock.")
    from .toolchain_migration import verify_native_input_lock
    qualification = verify_native_input_lock(workspace or run.parents[2], tool_lock, manifest['tool_lock_sha256'])
    if manifest["source_input_sha256"] != sha256(previous_run / "source-inputs.json"):
        raise ValueError("Reused OCCT source evidence changed.")
    for name in ("occt-configure", "occt-build", "occt-install"):
        record = read_json(previous_run / (name + ".command.json"))
        if record != manifest["commands"][name] or record["exit_code"] != 0:
            raise ValueError("Reused OCCT must have successful unchanged command evidence: " + name)
    if occt_configuration(manifest["commands"]["occt-configure"]["command"]) != occt_configuration(configuration):
        raise ValueError("Reused OCCT was built with different CMake options.")
    original = Path(manifest["install_root"]).resolve(strict=True)
    original_workspace = Path(manifest["commands"]["occt-install"]["working_directory"]).resolve(strict=True)
    original_config = read_json(previous_run / "production-config.json")
    if original != confined(original_workspace, original_config["install_root"]):
        raise ValueError("Reused OCCT install is not the recorded production input.")
    if install_inventory(original) != manifest["inventory"]:
        raise ValueError("Reused OCCT installed files changed after successful compilation.")
    shutil.copytree(original, install, symlinks=os.name != "nt")
    if install_inventory(install) != manifest["inventory"]:
        raise ValueError("Reused OCCT copy differs from the successful installation.")
    record = {"status": "verified_successful_upstream_install_reused", "source_run": str(previous_run),
              "manifest_sha256": sha256(manifest_path), "installed_fingerprint": manifest["inventory"]["fingerprint"],
              "wrapper_generation_and_build": "not_reused", "copied_at": now(),
              'native_input_lock_qualification': qualification}
    write_json(run / "occt-reuse.json", record)
    return record


WINDOWS_MAX_PATH = 260


def check_object_path_length(source: Path, occt_build: Path) -> None:
    """MSVC cannot write an object path of MAX_PATH or more (C1083 '' Invalid argument).

    Ninja names OCCT objects <build>/src/<Module>/<TK>/CMakeFiles/<TK>.dir/<Package>/<file>.obj.
    Fail before configuring instead of after an hour of compilation.
    """
    longest = None
    for path in (source / "src").glob("*/*/*/*.cxx"):
        module_toolkit = path.parents[1].relative_to(source)
        relative = (module_toolkit / "CMakeFiles" / (path.parents[1].name + ".dir") / path.parent.name / (path.name + ".obj"))
        candidate = str(occt_build.resolve() / relative)
        if longest is None or len(candidate) > len(longest):
            longest = candidate
    if longest is not None and len(longest) >= WINDOWS_MAX_PATH:
        raise ValueError(f"OCCT object path would be {len(longest)} characters (MSVC limit {WINDOWS_MAX_PATH - 1}); "
                         f"use a shorter workspace directory or run ID: {longest}")


def build(arguments) -> None:
    workspace = arguments.workspace.resolve()
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,95}", arguments.run_id):
        raise ValueError("Run ID must be a single portable directory name.")
    descriptor = read_json(arguments.descriptor)
    lock = read_json(arguments.tool_lock)
    rid = descriptor["rid"]
    if rid not in ("win-x64", "linux-x64", "linux-arm64", "osx-x64", "osx-arm64") or rid != host_rid():
        raise ValueError("Use a listed profile on its actual target host; cross compilation is not enabled.")
    run = confined(workspace, "reports/runs/" + arguments.run_id)
    artifact = confined(workspace, f"artifacts/production/{rid}/{arguments.run_id}")
    run.mkdir(parents=True, exist_ok=False)
    state = {"schema_version": 1, "run_id": arguments.run_id, "action": arguments.action, "rid": rid,
             "configuration": "Release", "status": "started", "started_at": now(), "commands": [],
             "runtime": "not_run", "consumer_matrix": "not_run", "clean_system": "not_run", "public_release": "not_authorized"}
    # Generation publishes a single tree. Refuse concurrent production writers.
    guard = confined(workspace, "artifacts/production-write.lock")
    guard.parent.mkdir(parents=True, exist_ok=True)
    owns_guard = False
    write_json(run / "production-build.json", state)
    try:
        with guard.open("x", encoding="utf-8") as stream:
            stream.write(json.dumps({"pid": os.getpid(), "run": arguments.run_id, "started_at": state["started_at"]}))
        owns_guard = True
        artifact.mkdir(parents=True, exist_ok=False)
        input_config = confined(workspace, arguments.config)
        config = read_json(input_config)
        state['input_config'] = input_config.relative_to(workspace).as_posix()
        validate_version(config, read_json(workspace / config["source_lock"]))
        observed = verify_tools(descriptor, lock, workspace, run / "observed-tools.json")
        write_json(run / "verified-tools.json", observed)
        # Byte copy: later stages compare this copy's SHA-256 with the frozen lock
        # (OCCT reuse, AST replay, candidates); re-serializing can change the bytes.
        shutil.copyfile(arguments.tool_lock, run / "production-toolchain.lock.json")
        if sha256(run / "production-toolchain.lock.json") != sha256(arguments.tool_lock):
            raise ValueError("Run copy of the production tool lock differs from the frozen lock.")
        verify_occt_source(workspace, config, lock)
        inputs = source_inventory(workspace)
        write_json(run / "source-inputs.json", inputs)
        state["source_fingerprint"] = inputs["fingerprint"]
        environment = tool_environment(descriptor)
        if os.environ.get("OCCTWRAP_LOCK_HISTORY_DIR"):
            environment["OCCTWRAP_LOCK_HISTORY_DIR"] = os.environ["OCCTWRAP_LOCK_HISTORY_DIR"]
        environment["PYTHONPATH"] = str(workspace / "generator")
        environment["NUGET_PACKAGES"] = str(artifact / "nuget-cache")
        environment["NUGET_HTTP_CACHE_PATH"] = str(artifact / "nuget-http-cache")
        environment["DOTNET_CLI_HOME"] = str(artifact / "dotnet-home")
        # A private compiler temp directory per run keeps concurrent runs apart.
        (artifact / "temp").mkdir()
        for key in ("TEMP", "TMP", "TMPDIR"):
            environment[key] = str(artifact / "temp")
        # CMake persists RC/MT paths in CMake source. Backslashes in an untyped
        # -D value can become invalid escape sequences (for example \P).
        # On Unix the driver name selects the language mode (clang++ links the C++
        # runtime, clang-22 does not), so keep the descriptor's own link name there.
        tools = {name: (Path(item["path"]).resolve() if os.name == "nt" else Path(item["path"])).as_posix()
                 for name, item in descriptor["tools"].items()}
        # Fail before CMake if global.json or the declared upstream tool drifts.
        sdk = read_json(workspace / "global.json")["sdk"]["version"]
        if observed["identity"]["tools"]["dotnet"]["version_output"].strip() != sdk:
            raise ValueError("dotnet SDK differs from global.json.")
        if arguments.targeting_pack_receipt:
            # Only an explicitly supplied, fully re-verified official pack root
            # replaces the frozen SDK's own packs directory for MSBuild.
            from .targeting_pack import verify as verify_targeting_pack
            state["targeting_pack"] = verify_targeting_pack(arguments.targeting_pack_receipt.resolve(strict=True),
                                                            Path(descriptor["tools"]["dotnet"]["path"]), sdk)
            environment["NetCoreTargetingPackRoot"] = state["targeting_pack"]["packs_root"]
            write_json(run / "production-build.json", state)
        swig_version = next(item["version"] for item in read_json(workspace / config["source_lock"])["downloads"] if item["id"] == "swig")
        if not re.search(r"SWIG Version " + re.escape(swig_version) + r"(?:\s|$)", observed["identity"]["tools"]["swig"]["version_output"]):
            raise ValueError("SWIG version differs from the frozen upstream group.")
        options = platform_options(rid, descriptor["abi"], descriptor)
        features = resolve_build_profile(workspace, config, descriptor, arguments.tool_lock)
        write_json(run / "occt-feature-inputs.json", features)
        source = confined(workspace, config["source_root"])
        source_overrides = prepare_source_overrides(workspace, {**config,'rid':rid}, source, artifact/'occt-source-overrides')
        source_override_fingerprint = source_overrides['fingerprint'] if source_overrides else None
        state['source_overrides'] = source_overrides
        occt_build, install = artifact / "occt-build", artifact / "occt-install"
        if rid.startswith("win-"):
            check_object_path_length(source, occt_build)
        native_build, bindings = artifact / "native-build", artifact / "bindings"
        managed, generated = artifact / "managed", artifact / "generated"
        feed, packaging = artifact / "feed", artifact / "packaging"
        common = ["-G", "Ninja", "-DCMAKE_BUILD_TYPE=Release", "-DCMAKE_MAKE_PROGRAM=" + tools["ninja"],
                  "-DCMAKE_CXX_COMPILER=" + tools["cxx"], *options]
        if "cc" in tools:
            common += ["-DCMAKE_C_COMPILER=" + tools["cc"]]
        elif rid.startswith("win-"):
            # Clang is on PATH for indexing. Pin C to the same MSVC executable
            # as C++ so CMake cannot accidentally choose clang.exe for C.
            common += ["-DCMAKE_C_COMPILER=" + tools["cxx"]]
        if rid.startswith("win-"):
            common += ["-DCMAKE_LINKER=" + tools["linker"], "-DCMAKE_RC_COMPILER=" + tools["rc"], "-DCMAKE_MT=" + tools["mt"]]

        def invoke(command: list[str], label: str) -> None:
            state["commands"].append(run_logged(command, workspace, environment, run, label))
            write_json(run / "production-build.json", state)

        occt_command = [tools["cmake"], "-S", str(source), "-B", str(occt_build), *common,
                "-DINSTALL_DIR=" + install.as_posix(), "-DINSTALL_DIR_LAYOUT=Unix", "-DCMAKE_EXPORT_COMPILE_COMMANDS=ON",
                "-DBUILD_CPP_STANDARD=C++17", "-DBUILD_LIBRARY_TYPE=Shared",
                *features["cmake_options"],
                "-DBUILD_RELEASE_DISABLE_EXCEPTIONS=OFF", "-DBUILD_DOC_Overview=OFF", "-DINSTALL_TEST_CASES=OFF"]
        if source_overrides:
            occt_command += ['-DCMAKE_PROJECT_TOP_LEVEL_INCLUDES='+source_overrides['hook']]
        invoke(occt_command, "occt-configure")
        verify_configured_profile(occt_build / "CMakeCache.txt", features)
        state['source_override_application'] = verify_source_overrides(source_overrides, config)
        if arguments.reuse_occt_run:
            state["reused_occt"] = reuse_occt(arguments.reuse_occt_run, arguments.tool_lock, occt_command, install, run,
                                               features["fingerprint"], workspace, source_override_fingerprint)
        else:
            invoke([tools["cmake"], "--build", str(occt_build), "--parallel", str(arguments.jobs)], "occt-build")
            invoke([tools["cmake"], "--install", str(occt_build)], "occt-install")
            write_json(run / "occt-install-inventory.json", {"captured_at": now(),
                       "status": "built_installed_and_inventory_captured", "install_root": str(install),
                       "feature_fingerprint": features["fingerprint"],
                       "source_override_fingerprint": source_override_fingerprint,
                       "source_overrides": source_overrides,
                       "inventory": install_inventory(install),
                       "commands": {name: read_json(run / (name + ".command.json")) for name in ("occt-configure", "occt-build", "occt-install")},
                       "source_input_sha256": sha256(run / "source-inputs.json"), "tool_lock_sha256": sha256(arguments.tool_lock)})
        config.update(rid=rid, install_root=install.relative_to(workspace).as_posix(),
                      managed_root=managed.relative_to(workspace).as_posix(),
                      compile_commands=(occt_build / "compile_commands.json").relative_to(workspace).as_posix(),
                      source_fingerprint=inputs["fingerprint"], production_toolchain=observed,
                      occt_feature_inputs=features,
                      production_tool_lock=(run / 'production-toolchain.lock.json').relative_to(workspace).as_posix())
        if arguments.replay_ast_run:
            config["replay_ast_run"] = str(arguments.replay_ast_run.resolve(strict=True))
        config_path = run / "production-config.json"
        write_json(config_path, config)
        invoke([tools["python"], "-m", "occtwrap", "all", "--workspace", str(workspace), "--config", str(config_path),
                "--output", str(bindings), "--clang", tools["clang"], "--swig", tools["swig"],
                "--swig-lib", descriptor["swig_library"], "--jobs", str(arguments.jobs),
                "--swig-jobs", str(getattr(arguments, 'swig_jobs', 1))], "generation")
        shutil.copytree(workspace / "generated/production", generated)
        shutil.copyfile(bindings / "binding-plan.json", run / "binding-plan.json")
        shutil.copyfile(bindings / "generation.json", run / "production-generation.json")
        for report in ("coverage.json", "required-surface.json", "excluded-apis.json", "type-traits.json", "enum-storage.json", "copy-traits.json", "native-linkage.json", "generated-surface.json", "generated-members.json"):
            shutil.copyfile(bindings / report, run / report)
        for xml in bindings.glob("swig-*.xml"):
            shutil.copyfile(xml, run / xml.name)
        write_json(run / "generated-files.json", inventory(generated))
        state["generated_snapshot"] = generated.relative_to(workspace).as_posix()
        state["status"] = "generated"
        if arguments.action != "Generate":
            invoke([tools["cmake"], "-S", str(workspace), "-B", str(native_build), *common,
                    "-DCMAKE_PREFIX_PATH=" + install.as_posix(), *features['native_cmake_options'],
                    "-DWRAPPER_PROFILE=Production", "-DWRAPPER_GENERATED_ROOT=" + generated.as_posix(),
                    "-DWRAPPER_OCCT_INSTALL_ROOT=" + install.as_posix(),
                    "-DWRAPPER_OCCT_BUILD_ROOT=" + occt_build.as_posix()], "native-configure")
            invoke([tools["cmake"], "--build", str(native_build), "--parallel", str(arguments.jobs)], "native-build")
            plan = read_json(run / "binding-plan.json")
            native_report = native_members(plan, read_json(run / "generated-members.json"),
                                            {module["name"]: native_build / "bin" / native_name(module["bridge"], rid) for module in plan["modules"]}, rid)
            write_json(run / "native-members.json", native_report)
            if native_report["status"] != "native_members_attributed":
                raise ValueError("Compiled native member attribution failed; see native-members.json.")
            coverage = read_json(run / "coverage.json")
            apply_counts(coverage, native_report, "native_compiled_members")
            write_json(run / "coverage.json", coverage)
            frameworks = package_frameworks(config)
            primary_framework = frameworks[0]
            msbuild = ["-p:WrapperProfile=Production", "-p:WrapperRid=" + rid, "-p:WrapperVersion=" + config["wrapper_version"],
                       "-p:WrapperTargetFramework=" + primary_framework,
                       "-p:WrapperTargetFrameworks=" + "+".join(frameworks),
                       "-p:WrapperArtifactsRoot=" + str(managed), "-p:WrapperGeneratedRoot=" + str(generated), "-p:UseSharedCompilation=false", "-nr:false"]
            # The generated All graph is the exact selected profile. An authored
            # solution can also contain projects for another rendering backend.
            invoke([tools["dotnet"], "build", "managed/OCCT.Wrapper.All/OCCT.Wrapper.All.csproj", "-c", "Release", "--nologo", *msbuild], "managed-build")
            contract_artifacts = artifact / "contract-tool"
            invoke([tools["dotnet"], "build", "tools/ManagedContract/ManagedContract.csproj", "-c", "Release", "--nologo",
                    "-p:WrapperArtifactsRoot=" + str(contract_artifacts), "-p:UseSharedCompilation=false", "-nr:false"], "contract-tool-build")
            plan = read_json(run / "binding-plan.json")
            generated_members = read_json(run / "generated-members.json")
            coverage = read_json(run / "coverage.json")
            for fw in frameworks:
                assemblies = [str(managed / f"OCCT.Wrapper.{module['name']}" / "bin/Release" / fw / f"OCCT.Wrapper.{module['name']}.dll")
                              for module in plan["modules"]]
                contract_file = run / contract_filename(fw, primary_framework)
                label = "managed-contract" if fw == primary_framework else f"managed-contract-{fw}"
                invoke([tools["dotnet"], str(contract_artifacts / "ManagedContract/bin/Release/net10.0/ManagedContract.dll"),
                        "--framework", fw, str(contract_file), *assemblies], label)
                member_report = managed_members(plan, generated_members,
                                                read_json(contract_file), {Path(path).stem: Path(path) for path in assemblies})
                write_json(run / managed_members_filename(fw, primary_framework), member_report)
                if member_report["status"] != "managed_members_attributed":
                    raise ValueError(f"Compiled member attribution failed for {fw}; see {managed_members_filename(fw, primary_framework)}.")
                if fw == primary_framework:
                    apply_counts(coverage, member_report, "managed_compiled_members")
            write_json(run / "coverage.json", coverage)
            state["status"] = "built"
            if arguments.action == "Pack":
                invoke([tools["python"], "-m", "occtwrap", "package", "--workspace", str(workspace), "--config", str(config_path),
                        "--output", str(bindings), "--native-root", str(native_build), "--package-output", str(packaging), "--rid", rid], "prepare-packages")
                package_plan = read_json(packaging / "packaging-plan.json")
                # One nupkg per package group, packed through the project of its lead module.
                for package in package_plan["packages"]:
                    invoke([tools["dotnet"], "pack", package["project"],
                            "-c", "Release", "--no-build", *msbuild, "-p:NuspecFile=" + package["nuspec"], "-o", str(feed)], "pack-" + package["package"])
                write_json(run / "package-inspection.json", inspect_feed(feed, config, read_json(run / "binding-plan.json"), rid))
                for name in ("packaging-plan.json", "native-dependencies.json"):
                    shutil.copyfile(packaging / name, run / name)
                state.update(status="packed", feed=feed.relative_to(workspace).as_posix())
        if source_inventory(workspace) != inputs:
            raise ValueError("Authored source changed during the build; this run cannot become a candidate.")
        if resolve_build_profile(workspace, config, descriptor, arguments.tool_lock) != features:
            raise ValueError("Third-party inputs changed during the build.")
        verify_source_overrides(source_overrides, config)
    except BaseException as error:
        state.update(status="failed", error=str(error))
        raise
    finally:
        state["finished_at"] = now()
        write_json(run / "production-build.json", state)
        if owns_guard:
            guard.unlink()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--config", default="generator/config/production.json", help="Workspace-relative frozen production profile.")
    parser.add_argument("--descriptor", type=Path, required=True)
    parser.add_argument("--tool-lock", type=Path, required=True)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--action", choices=("Generate", "Build", "Pack"), default="Build")
    parser.add_argument("--jobs", type=int, choices=range(1, 9), default=2)
    parser.add_argument("--swig-jobs", type=int, choices=(1, 2), default=1,
                        help="Bound independent SWIG processes separately from Clang/native jobs")
    parser.add_argument("--reuse-occt-run", type=Path, help="Verified successful upstream install to copy; wrapper outputs are always rebuilt.")
    parser.add_argument("--replay-ast-run", type=Path, help="Reparse lossless AST evidence after verifying identical compiler inputs; failed TUs rerun Clang.")
    parser.add_argument("--targeting-pack-receipt", type=Path,
                        help="Signature-verified private targeting pack (tools/Prepare-TargetingPack.py) for an incomplete SDK packs directory.")
    build(parser.parse_args())
    return 0
