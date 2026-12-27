"""Rebuild missing win-x64 dependencies in a new physical G-drive run.

Emits candidate locks only. The author locks are never overwritten by this tool;
runtime qualification and strict resolve_build_profile must precede promotion.
"""
from pathlib import Path
import argparse
import copy
import shutil
import sys
import tarfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "generator"))
from occtwrap.model import read_json, sha256, write_json
from occtwrap.provenance import inventory, now, run_logged, tool_environment, verify_tools
from occtwrap.toolchain_migration import verify_native_input_lock


def extract_source(dependency, output):
    archive = Path(dependency["source"]["archive"])
    if sha256(archive) != dependency["source"]["sha256"]:
        raise ValueError("Frozen source archive changed: " + dependency["id"])
    target = output / "src" / dependency["id"]
    target.mkdir(parents=True, exist_ok=False)
    names = set()
    archive_root = None
    with tarfile.open(archive, "r:gz") as stream:
        for member in stream:
            parts = Path(member.name).parts
            if (len(parts) < 1 or Path(member.name).is_absolute() or ".." in parts
                    or not (member.isfile() or member.isdir())):
                raise ValueError("Unsupported source member: " + member.name)
            if archive_root is None:
                archive_root = parts[0]
            elif parts[0] != archive_root:
                raise ValueError("Source archive has multiple roots")
            if len(parts) == 1:
                if not member.isdir():
                    raise ValueError("Archive root must be a directory")
                continue
            relative = Path(*parts[1:])
            if relative.as_posix().casefold() in names:
                raise ValueError("Duplicate source member: " + member.name)
            names.add(relative.as_posix().casefold())
            path = target / relative
            if member.isdir():
                path.mkdir(parents=True, exist_ok=True)
            else:
                path.parent.mkdir(parents=True, exist_ok=True)
                with stream.extractfile(member) as source, path.open("xb") as destination:
                    shutil.copyfileobj(source, destination)
    write_json(output / "logs" / dependency["id"] / "pristine-source.json", {
        "archive": str(archive), "sha256": sha256(archive), "inventory": inventory(target)})
    return target


def preserve_licenses(dependency, source, install):
    for relative in dependency["licenses"]:
        if relative.startswith("licenses/"):
            native_relative = relative[len("licenses/"):]
        else:
            native_relative = relative
        source_file = source / native_relative
        target = install / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        if not target.exists():
            shutil.copy2(source_file, target)


def build_nmake(dependency, source, output, descriptor, environment, tcl_source=None):
    name = dependency["id"]
    install = output / "install" / name
    install.mkdir(parents=True, exist_ok=False)
    nmake = Path(descriptor["tools"]["cxx"]["path"]).parent / "nmake.exe"
    if not nmake.is_file():
        raise FileNotFoundError(nmake)
    # GitHub archives have no .git directory. Supply the makefile's generated
    # version metadata from the hash-bound upstream commit, never an unrelated
    # checkout's HEAD. The pristine source inventory remains unchanged.
    manifest = source / "manifest.uuid"
    if manifest.exists():
        raise ValueError("Unexpected pre-existing generated source manifest")
    manifest.write_bytes((source / "win/gitmanifest.in").read_bytes()
                         + dependency["source"]["commit"].encode("ascii") + b"\n")
    metadata = output / "logs" / name / "generated-version-metadata.json"
    write_json(metadata, {"scope": "Generated build version metadata for a verified official source archive",
        "commit": dependency["source"]["commit"], "path": str(manifest), "sha256": sha256(manifest)})
    args = [str(nmake), "/nologo", "/f", "makefile.vc", "MACHINE=AMD64", "OPTS=msvcrt",
            "WINDOWSSDKDIR=" + descriptor["sdk_roots"]["windows_sdk"],
            "INSTALLDIR=" + str(install)]
    if tcl_source is not None:
        # Tk requires Tcl's private source headers and the matching built
        # source tree; its makefile does not support installed Tcl alone.
        args.append("TCLDIR=" + str(tcl_source))
    commands = [run_logged([*args, action], source / "win", environment, output / "logs" / name, action)
                for action in ("release", "install")]
    preserve_licenses(dependency, source, install)
    dependency["install_root"] = str(install)
    dependency["build"] = {
        "status": "built_installed", "abi": descriptor["abi"],
        "source_root": str(source),
        "tool_lock_sha256": sha256(output / "toolchain.lock.json"),
        "commands": [{"path": str(output / "logs" / name / (action + ".command.json")),
                      "sha256": sha256(output / "logs" / name / (action + ".command.json"))}
                     for action in ("release", "install")],
        "input_records": [{"path": str(output / "logs" / name / "pristine-source.json"),
                           "sha256": sha256(output / "logs" / name / "pristine-source.json")},
                          {"path": str(metadata), "sha256": sha256(metadata)}],
        "nmake_sha256": sha256(nmake)}
    dependency["inventory"] = inventory(install)
    # A changed Tcl/Tk binary needs a fresh qualification, never the old one.
    dependency.pop("qualifications", None)
    return commands


def build_freetype(dependency, source, output, descriptor, environment):
    install, build = output / "install/freetype", output / "build/freetype"
    cmake = descriptor["tools"]["cmake"]["path"]
    configure = [cmake, "-S", str(source), "-B", str(build), "-G", "Ninja",
                 "-DCMAKE_MAKE_PROGRAM=" + Path(descriptor["tools"]["ninja"]["path"]).as_posix(),
                 "-DCMAKE_BUILD_TYPE=Release", "-DCMAKE_POLICY_DEFAULT_CMP0091=NEW",
                 "-DCMAKE_MSVC_RUNTIME_LIBRARY=MultiThreadedDLL", "-DBUILD_SHARED_LIBS=ON",
                 "-DCMAKE_INSTALL_PREFIX=" + install.as_posix(),
                 "-DCMAKE_FIND_USE_PACKAGE_REGISTRY=OFF", "-DCMAKE_FIND_USE_SYSTEM_PACKAGE_REGISTRY=OFF"]
    for key, tool in [("C", "cxx"), ("CXX", "cxx"), ("LINKER", "linker"), ("RC", "rc"), ("MT", "mt")]:
        variable = "CMAKE_" + key + ("_COMPILER" if key in ("C", "CXX", "RC") else "")
        configure.append("-D" + variable + "=" + Path(descriptor["tools"][tool]["path"]).as_posix())
    configure.extend("-DFT_DISABLE_" + name + "=ON" for name in ("ZLIB", "BZIP2", "PNG", "HARFBUZZ", "BROTLI"))
    actions = [("configure", configure), ("build", [cmake, "--build", str(build), "--parallel", "2"]),
               ("install", [cmake, "--install", str(build)])]
    commands = [run_logged(command, output, environment, output / "logs/freetype", name)
                for name, command in actions]
    preserve_licenses(dependency, source, install)
    dependency["install_root"] = str(install)
    dependency["build"] = {"status": "built_installed", "abi": descriptor["abi"],
        "tool_lock_sha256": sha256(output / "toolchain.lock.json"),
        "commands": [{"path": str(output / "logs/freetype" / (name + ".command.json")),
                      "sha256": sha256(output / "logs/freetype" / (name + ".command.json"))} for name, _ in actions],
        "input_records": [{"path": str(output / "logs/freetype/pristine-source.json"),
                           "sha256": sha256(output / "logs/freetype/pristine-source.json")} ]}
    dependency["inventory"] = inventory(install)
    dependency.pop("qualifications", None)
    return commands


def recover_vtk(dependency, output):
    build = dependency["build"]
    relocation_keys = {"original_install_root", "original_inventory"}
    relocation = bool(relocation_keys & build.keys())
    if relocation and not relocation_keys <= build.keys():
        raise ValueError("Incomplete historical VTK relocation identity")
    original = Path(build["original_install_root"] if relocation else dependency["install_root"])
    expected = build["original_inventory"] if relocation else dependency["inventory"]
    if inventory(original) != expected:
        raise ValueError("Retained original VTK installation differs from frozen inventory")
    native_lock = None
    if not relocation:
        if build["status"] != "built_installed" or not build["commands"]:
            raise ValueError("Retained VTK requires actual successful build commands")
        native_lock = verify_native_input_lock(Path(__file__).resolve().parents[1],
                                               output / "toolchain.lock.json", build["tool_lock_sha256"])
        for reference in build.get("input_records", []):
            if sha256(Path(reference["path"])) != reference["sha256"]:
                raise ValueError("Retained VTK build input receipt is missing or changed")
    logs = []
    for row in build["commands"]:
        path = Path(row["path"])
        command = read_json(path)
        if sha256(path) != row["sha256"] or command["exit_code"] != 0 or not Path(command["log"]).is_file():
            raise ValueError("Original VTK build receipt/log is missing or changed")
        logs.append({"path": command["log"], "sha256": sha256(Path(command["log"]))})
    archive = Path(dependency["source"]["archive"])
    if sha256(archive) != dependency["source"]["sha256"]:
        raise ValueError("VTK frozen source archive changed")
    target = output / "install/vtk" if relocation else original
    if relocation:
        shutil.copytree(original, target)
    if inventory(target) != expected:
        raise ValueError("Relocated VTK installation changed during copy")
    receipt = output / "logs/vtk/recovery.json"
    write_json(receipt, {"status": "passed", "observed_at": now(),
        "scope": "Exact original VTK install and successful original build receipts; no rebuild claimed",
        "archive_sha256": sha256(archive), "original_install_root": str(original),
        "install_root": str(target), "installed_fingerprint": expected["fingerprint"],
        "files": len(expected["files"]), "original_commands": build["commands"],
        "original_logs": logs, "native_tool_qualification": native_lock,
        "retained_without_copy": not relocation})
    dependency["install_root"] = str(target)
    dependency["inventory"] = inventory(target)
    build.setdefault("input_records", []).append({"path": str(receipt), "sha256": sha256(receipt)})
    dependency.pop("qualifications", None)
    return ("original_install_and_build_receipts_verified_and_copied" if relocation
            else "current_install_and_build_receipts_verified_without_copy")


def reuse_completed(dependency, previous, output, descriptor):
    path = previous / "logs" / dependency["id"] / "dependency.json"
    if not path.exists():
        return None
    measured = read_json(path)
    for key in ("id", "version", "kind", "source", "cmake_paths", "native_assets", "licenses", "license_owners", "depends_on"):
        if measured.get(key) != dependency.get(key):
            raise ValueError("Completed dependency inputs differ: " + dependency["id"] + ":" + key)
    if sha256(Path(measured["source"]["archive"])) != measured["source"]["sha256"]:
        raise ValueError("Completed dependency archive changed")
    if inventory(Path(measured["install_root"])) != measured["inventory"]:
        raise ValueError("Completed dependency installation changed")
    logs = []
    if measured["kind"] == "shared":
        build = measured["build"]
        if (build["status"] != "built_installed" or build["abi"] != descriptor["abi"]
                or build["tool_lock_sha256"] != sha256(output / "toolchain.lock.json") or not build["commands"]):
            raise ValueError("Completed dependency tool/ABI/build differs")
        for row in build["commands"]:
            command_path = Path(row["path"])
            command = read_json(command_path)
            if sha256(command_path) != row["sha256"] or command["exit_code"] != 0:
                raise ValueError("Completed dependency command did not pass or changed")
            logs.append({"path": command["log"], "sha256": sha256(Path(command["log"]))})
        for row in build.get("input_records", []):
            if sha256(Path(row["path"])) != row["sha256"]:
                raise ValueError("Completed dependency build input receipt changed")
    receipt = output / "logs" / dependency["id"] / "reuse.json"
    write_json(receipt, {"status": "passed", "observed_at": now(), "scope":
        "Individually completed dependency only; aggregate prior run may have failed later",
        "previous_dependency": {"path": str(path), "sha256": sha256(path)}, "command_logs": logs,
        "installed_fingerprint": measured["inventory"]["fingerprint"]})
    if measured["kind"] == "shared":
        measured["build"].setdefault("input_records", []).append({"path": str(receipt), "sha256": sha256(receipt)})
    return measured


def completed_tcl_source(dependency):
    records = {Path(row["path"]).name: row for row in dependency["build"]["input_records"]}
    metadata = read_json(Path(records["generated-version-metadata.json"]["path"]))
    manifest = Path(metadata["path"])
    if sha256(manifest) != metadata["sha256"]:
        raise ValueError("Retained Tcl source version metadata changed")
    source = manifest.parent
    pristine = read_json(Path(records["pristine-source.json"]["path"]))["inventory"]
    for row in pristine["files"]:
        if sha256(source / row["path"]) != row["sha256"]:
            raise ValueError("Retained Tcl private source input changed: " + row["path"])
    return source


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--descriptor", type=Path, required=True)
    parser.add_argument("--tool-lock", type=Path, default=Path("versions/production/win-x64.lock.json"))
    parser.add_argument("--reuse-completed", type=Path, help="Strictly verify individually completed dependencies; never reuse failed steps")
    parser.add_argument("--defer-retained", action="store_true",
                        help="Original VTK/zlib/ANGLE installs are absent: leave their rows for fresh Rebuild-RemainingDependencies runs and Merge-FreshDependencyCandidates")
    args = parser.parse_args()
    workspace = Path(__file__).resolve().parents[1]
    output = args.output.resolve()
    allowed = Path("G:/proCache/OCCT.CSharp.Wrapper").resolve(strict=True)
    if output == allowed or not output.is_relative_to(allowed) or output.is_relative_to(workspace):
        raise ValueError("Use a new child directory under G:/proCache/OCCT.CSharp.Wrapper")
    output.mkdir(exist_ok=False)
    state = {"status": "in_progress", "started_at": now(), "commands": [], "steps": {}}
    write_json(output / "rebuild.json", state)
    try:
        descriptor = read_json(args.descriptor)
        if descriptor["rid"] != "win-x64":
            raise ValueError("Dependency rebuild currently supports only win-x64")
        tool_lock = args.tool_lock.resolve(strict=True)
        shutil.copy2(tool_lock, output / "toolchain.lock.json")
        verify_tools(descriptor, read_json(tool_lock), workspace, output / "observed-tools.json")
        state["steps"]["tool_identity"] = "passed"
        write_json(output / "rebuild.json", state)
        environment = tool_environment(descriptor)
        desktop = read_json(workspace / "versions/production/third-party-win-x64.lock.json")
        dependencies = {d["id"]: d for d in desktop["dependencies"]}
        for name in ("rapidjson", "tcl", "tk", "freetype"):
            retained = reuse_completed(dependencies[name], args.reuse_completed.resolve(strict=True), output, descriptor) if args.reuse_completed else None
            if retained is not None:
                dependencies[name].clear()
                dependencies[name].update(retained)
                state["steps"][name] = "individually_completed_dependency_reverified_runtime_not_run"
                write_json(output / "logs" / name / "dependency.json", retained)
                write_json(output / "rebuild.json", state)
                continue
            source = extract_source(dependencies[name], output)
            if name == "rapidjson":
                install = output / "install/rapidjson"
                shutil.copytree(source / "include", install / "include")
                preserve_licenses(dependencies[name], source, install)
                dependencies[name]["install_root"] = str(install)
                dependencies[name]["inventory"] = inventory(install)
            elif name == "freetype":
                state["commands"].extend(build_freetype(dependencies[name], source, output, descriptor, environment))
            else:
                state["commands"].extend(build_nmake(dependencies[name], source, output, descriptor, environment,
                    completed_tcl_source(dependencies["tcl"]) if name == "tk" else None))
            state["steps"][name] = "built_or_staged_runtime_not_run"
            write_json(output / "logs" / name / "dependency.json", dependencies[name])
            write_json(output / "rebuild.json", state)
        if args.defer_retained:
            # No retained install is claimed; Merge-FreshDependencyCandidates must
            # replace each of these rows with a fresh current-lock build.
            for name in ("vtk", "zlib", "gles2"):
                state["steps"][name] = "deferred_to_fresh_build_not_retained"
        else:
            state["steps"]["vtk"] = recover_vtk(dependencies["vtk"], output)
            # Preserve and reverify independent existing zlib/ANGLE qualifications.
            for row in desktop["dependencies"]:
                if row["id"] == "zlib" and inventory(Path(row["install_root"])) != row["inventory"]:
                    raise ValueError("Retained zlib installation changed")
        write_json(output / "third-party-win-x64.candidate.json", desktop)
        gles = read_json(workspace / "versions/production/third-party-gles-win-x64.lock.json")
        for index, row in enumerate(gles["dependencies"]):
            if row["id"] in dependencies:
                gles["dependencies"][index] = copy.deepcopy(dependencies[row["id"]])
            elif not args.defer_retained and inventory(Path(row["install_root"])) != row["inventory"]:
                raise ValueError("Retained GLES dependency installation changed")
        write_json(output / "third-party-gles-win-x64.candidate.json", gles)
        state.update(status="built_and_staged_not_runtime_qualified", runtime="not_run",
                     deferred_rows=["vtk", "zlib", "gles2"] if args.defer_retained else [],
                     author_locks="unchanged", strict_profile_verification="not_run")
    except BaseException as error:
        state.update(status="failed", error=str(error))
        raise
    finally:
        state["finished_at"] = now()
        write_json(output / "rebuild.json", state)
    print(output)


if __name__ == "__main__":
    main()
