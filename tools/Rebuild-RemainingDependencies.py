"""Fresh current-toolchain VTK/zlib/ANGLE builds; emit records without promoting locks.

ANGLE uses the complete hash-bound prepared source from its original port audit.
Only source/header/license inputs may be retained. No old object, library, DLL,
CMake cache, package binary cache or installed build result enters a new build.
"""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import argparse
import copy
import json
import shutil
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "generator"))
from occtwrap.model import confined, read_json, sha256, write_json
from occtwrap.provenance import inventory, now, run_logged, source_inventory, tool_environment, verify_tools


def load_extractor():
    import importlib.util
    path = Path(__file__).with_name("Rebuild-LocalDependencies.py")
    spec = importlib.util.spec_from_file_location("dependency_source_extractor", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.extract_source


def copy_frozen_files(source, expected, destination):
    """Copy precisely an audited source inventory, checking before and after."""
    if inventory(source) != expected:
        raise ValueError("Prepared source differs from its complete frozen inventory: " + str(source))
    destination.mkdir(parents=True, exist_ok=False)

    def copy_file(row):
        origin = confined(source, row["path"])
        target = confined(destination, row["path"])
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(origin, target)
        if sha256(target) != row["sha256"]:
            raise ValueError("Prepared source changed while copying: " + row["path"])

    with ThreadPoolExecutor(max_workers=8) as pool:
        list(pool.map(copy_file, expected["files"]))
    if inventory(destination) != expected or inventory(source) != expected:
        raise ValueError("Prepared source inventory changed during copy")


# Notices that a plain upstream CMake install does not place where the frozen
# (originally vcpkg-shaped) layout expects them. Only used when the original
# install root no longer exists; the copied bytes must still equal the frozen
# inventory hash, so this cannot introduce a different notice text.
SOURCE_NOTICES = {("zlib", "share/zlib/copyright"): "LICENSE"}


def retain_source_notices(dependency, destination, source_root, record):
    """Fallback when the original install is gone: fresh install or pristine source, hash-bound."""
    expected = {row["path"]: row for row in dependency["inventory"]["files"]}
    retained = []
    for name in sorted(dependency["licenses"]):
        row = expected.get(name)
        if not row:
            raise ValueError("License is not in the frozen inventory: " + name)
        target = confined(destination, name)
        if target.exists():
            if sha256(target) != row["sha256"]:
                raise ValueError("Freshly installed notice differs from the frozen notice: " + name)
            retained.append({"path": name, "source": "fresh_install", "sha256": sha256(target)})
            continue
        relative = SOURCE_NOTICES.get((dependency["id"], name))
        if relative is None:
            raise ValueError("No audited pristine-source origin for missing notice: " + name)
        origin = confined(Path(source_root), relative)
        if sha256(origin) != row["sha256"]:
            raise ValueError("Pristine-source notice differs from the frozen notice: " + name)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(origin, target)
        retained.append({"path": name, "source": str(origin), "sha256": sha256(target)})
    write_json(record, {"scope": "Notices from the fresh install or the hash-verified pristine source; original install root absent",
                        "original_install_root": dependency["install_root"], "files": retained})


REGISTRY_PREFIXES = ("include/GL/", "include/EGL/", "include/KHR/", "include/GLES/", "include/GLES2/", "include/GLES3/")


def recreated_header_origin(name, row, audit, prepared):
    """Find a frozen header in the re-created registry or ANGLE's own include tree, by exact hash."""
    registry = Path(audit["registry_headers"]["root"])
    if inventory(registry) != audit["registry_headers"]["inventory"]:
        raise ValueError("Re-created registry header staging changed")
    relative = name[len("include/"):]
    for origin in (confined(registry, relative), confined(Path(prepared), "include/" + relative)):
        if origin.is_file() and sha256(origin) == row["sha256"]:
            return origin
    raise ValueError("No hash-identical origin for frozen GLES header: " + name)


def retain_angle_notices(dependency, destination, record, prepared, audit, zlib_install):
    """GLES fallback: ANGLE source notices, port copyrights and registry headers, each hash-equal to the frozen row."""
    expected = {row["path"]: row for row in dependency["inventory"]["files"]}
    copyrights = {row["path"]: Path(row["source"]) for row in audit["registry_headers"]["files"] if "source" in row}
    names = set(dependency["licenses"]) | {name for name in expected
                                           if name.startswith(REGISTRY_PREFIXES) and name.endswith((".h", ".inc"))}
    retained = []
    for name in sorted(names):
        row = expected.get(name)
        if not row:
            raise ValueError("Notice/header is not in the frozen inventory: " + name)
        target = confined(destination, name)
        if target.exists():
            # Keep the newly installed file, as the original path does; record its hash.
            retained.append({"path": name, "source": "fresh_install", "sha256": sha256(target),
                             "frozen_hash_equal": sha256(target) == row["sha256"]})
            continue
        if name.startswith("licenses/angle-source/"):
            origin = confined(Path(prepared), name[len("licenses/angle-source/"):])
        elif name == "share/angle/copyright":
            origin = Path(prepared) / "LICENSE"
        elif name == "share/zlib/copyright":
            origin = Path(zlib_install) / "share/zlib/copyright"
        elif name in copyrights:
            origin = copyrights[name]
        elif name.startswith(REGISTRY_PREFIXES):
            origin = recreated_header_origin(name, row, audit, prepared)
        else:
            raise ValueError("No audited origin for GLES notice: " + name)
        if not origin.is_file() or sha256(origin) != row["sha256"]:
            raise ValueError("Re-created GLES notice/header differs from the frozen hash: " + name)
        if name.casefold().endswith((".dll", ".exe", ".lib", ".obj", ".pdb")):
            raise ValueError("A binary cannot be retained as a notice/header")
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(origin, target)
        retained.append({"path": name, "source": str(origin), "sha256": sha256(target)})
    write_json(record, {"scope": "Re-created ANGLE notices/registry headers; every copied file hash-equal to the frozen inventory",
                        "original_install_root": dependency["install_root"], "files": retained})


def retain_text_inputs(dependency, destination, record, source_root=None, angle=None):
    """Retain audited notices and standard registry headers, never compiled files."""
    source = Path(dependency["install_root"])
    if not source.exists() and source_root is not None and dependency["id"] != "gles2":
        return retain_source_notices(dependency, destination, source_root, record)
    if not source.exists() and dependency["id"] == "gles2" and angle is not None:
        return retain_angle_notices(dependency, destination, record, source_root, *angle)
    expected = {row["path"]: row for row in dependency["inventory"]["files"]}
    paths = set(dependency["licenses"])
    if dependency["id"] == "gles2":
        prefixes = ("include/GL/", "include/EGL/", "include/KHR/", "include/GLES/", "include/GLES2/", "include/GLES3/")
        paths.update(name for name in expected if name.startswith(prefixes) and name.endswith((".h", ".inc")))
    retained = []
    for name in sorted(paths):
        original = confined(source, name)
        row = expected.get(name)
        if not row or sha256(original) != row["sha256"]:
            raise ValueError("Frozen notice/registry header changed: " + name)
        target = confined(destination, name)
        if target.exists():
            # Keep the newly installed header/notice if the fresh build produced it.
            continue
        if name.casefold().endswith((".dll", ".exe", ".lib", ".obj", ".pdb")):
            raise ValueError("A binary cannot be retained as a notice/header")
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(original, target)
        retained.append({"path": name, "source": str(original), "sha256": sha256(target)})
    write_json(record, {"scope": "Audited source notices and registry headers only; no compiled inputs", "files": retained})


def prepared_angle(dependency, output, explicit_audit=None):
    audits = []
    if explicit_audit is not None:
        # Re-created by tools/Prepare-AngleSource.py when the original audit is gone.
        candidate = read_json(explicit_audit)
        if candidate.get("status") == "passed" and "patched_source" in candidate and "registry_headers" in candidate:
            audits.append((explicit_audit, candidate))
    else:
        for row in dependency["build"].get("input_records", []):
            path = Path(row["path"])
            if sha256(path) != row["sha256"]:
                raise ValueError("Historical dependency input record changed")
            candidate = read_json(path)
            if candidate.get("status") == "passed" and "patched_source" in candidate:
                audits.append((path, candidate))
    if len(audits) != 1:
        raise ValueError("ANGLE needs one complete, hash-bound original prepared-source audit")
    audit_path, audit = audits[0]
    archive = Path(dependency["source"]["archive"])
    if sha256(archive) != dependency["source"]["sha256"] or audit["source_archive"]["sha256"] != sha256(archive):
        raise ValueError("ANGLE official source archive changed")
    original = Path(audit["patched_source"]["root"])
    target = output / "src/gles2"
    copy_frozen_files(original, audit["patched_source"]["inventory"], target)
    proof = output / "logs/gles2/prepared-source.json"
    write_json(proof, {"scope": "Exact prepared source including the previously audited vcpkg/WebKit recipe; all binaries rebuilt",
                      "audit": {"path": str(audit_path), "sha256": sha256(audit_path)},
                      "archive_sha256": sha256(archive), "source_root": str(target),
                      "inventory": audit["patched_source"]["inventory"]})
    return target, proof, audit


def angle_registry_headers(dependency, output, audit=None, prepared=None):
    """Stage audited Khronos registry headers formerly supplied by vcpkg."""
    original = Path(dependency["install_root"])
    recreated = not original.exists() and audit is not None
    target = output / "registry-headers"
    target.mkdir(exist_ok=False)
    prefixes = REGISTRY_PREFIXES
    rows = []
    for row in dependency["inventory"]["files"]:
        name = row["path"]
        if not name.startswith(prefixes) or not name.endswith((".h", ".inc")):
            continue
        source = recreated_header_origin(name, row, audit, prepared) if recreated else confined(original, name)
        if sha256(source) != row["sha256"]:
            raise ValueError("Audited Khronos registry header changed: " + name)
        destination = confined(target, name[len("include/"):])
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, destination)
        rows.append({"source": str(source), "path": name, "sha256": sha256(destination)})
    if not (target / "GL/wglext.h").is_file() or not (target / "KHR/khrplatform.h").is_file():
        raise ValueError("Complete frozen GL/KHR registry header inputs are required")
    proof = output / "logs/gles2/registry-headers.json"
    write_json(proof, {"scope": "Audited immutable registry headers, no binaries or package build results", "files": rows})
    return target, proof


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--descriptor", type=Path, required=True)
    parser.add_argument("--tool-lock", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--group", choices=("vtk", "graphics", "zlib"), required=True,
                        help="graphics = zlib + ANGLE; zlib alone serves the desktop profile")
    parser.add_argument("--jobs", type=int, choices=range(1, 5), default=2)
    parser.add_argument("--angle-prepared", type=Path,
                        help="prepared-source-audit.json from tools/Prepare-AngleSource.py when the original audit is gone")
    args = parser.parse_args()
    workspace = Path(__file__).resolve().parents[1]
    allowed = Path("G:/proCache/OCCT.CSharp.Wrapper").resolve(strict=True)
    output = args.output.resolve()
    if not workspace.is_relative_to(allowed) or not output.is_relative_to(allowed) or output == allowed or output.is_relative_to(workspace):
        raise ValueError("Use an independent G-drive source workspace and a fresh output directory")
    output.mkdir(parents=True, exist_ok=False)
    state = {"status": "in_progress", "started_at": now(), "group": args.group, "commands": [],
             "source_fingerprint": source_inventory(workspace)["fingerprint"], "runtime": "not_run", "author_locks": "unchanged"}
    write_json(output / "rebuild.json", state)
    try:
        descriptor = read_json(args.descriptor)
        if descriptor["rid"] != "win-x64":
            raise ValueError("This entry currently qualifies only win-x64")
        shutil.copyfile(args.tool_lock, output / "toolchain.lock.json")
        verify_tools(descriptor, read_json(args.tool_lock), workspace, output / "observed-tools.json")
        environment = tool_environment(descriptor)
        for key in ("TEMP", "TMP"):
            (output / "temp").mkdir(exist_ok=True)
            environment[key] = str(output / "temp")
        tools = {key: Path(value["path"]).as_posix() for key, value in descriptor["tools"].items()}
        desktop = read_json(workspace / "versions/production/third-party-win-x64.lock.json")
        gles = read_json(workspace / "versions/production/third-party-gles-win-x64.lock.json")
        dependencies = {row["id"]: copy.deepcopy(row) for row in [*desktop["dependencies"], *gles["dependencies"]]}
        selected = {"vtk": ("vtk",), "zlib": ("zlib",), "graphics": ("zlib", "gles2")}[args.group]
        extract = load_extractor()
        results = []
        for name in selected:
            print("prepare-" + name, flush=True)
            dependency = dependencies[name]
            (output / "logs" / name).mkdir(parents=True, exist_ok=True)
            if name == "gles2":
                explicit = args.angle_prepared.resolve(strict=True) if args.angle_prepared else None
                source, proof, angle_audit = prepared_angle(dependency, output, explicit)
                registry, registry_proof = angle_registry_headers(dependency, output, angle_audit if explicit else None, source)
            else:
                source = extract(dependency, output)
                proof = output / "logs" / name / "pristine-source.json"
            build, install = output / "build" / name, output / "install" / name
            command = [tools["cmake"], "-S", str(source), "-B", str(build), "-G", "Ninja",
                       "-DCMAKE_BUILD_TYPE=Release", "-DCMAKE_POLICY_DEFAULT_CMP0091=NEW",
                       "-DCMAKE_MSVC_RUNTIME_LIBRARY=MultiThreadedDLL", "-DCMAKE_INSTALL_PREFIX=" + install.as_posix(),
                       "-DCMAKE_EXPORT_COMPILE_COMMANDS=ON", "-DBUILD_SHARED_LIBS=ON",
                       "-DCMAKE_FIND_USE_PACKAGE_REGISTRY=OFF", "-DCMAKE_FIND_USE_SYSTEM_PACKAGE_REGISTRY=OFF",
                       *["-D" + key + "=" + tools[tool] for key, tool in (
                           ("CMAKE_MAKE_PROGRAM", "ninja"), ("CMAKE_C_COMPILER", "cxx"), ("CMAKE_CXX_COMPILER", "cxx"),
                           ("CMAKE_LINKER", "linker"), ("CMAKE_RC_COMPILER", "rc"), ("CMAKE_MT", "mt"))]]
            if name == "vtk":
                command += ["-DVTK_BUILD_TESTING=OFF", "-DVTK_BUILD_EXAMPLES=OFF", "-DVTK_WRAP_PYTHON=OFF",
                            "-DVTK_WRAP_JAVA=OFF", "-DVTK_ENABLE_REMOTE_MODULES=OFF", "-DVTK_USE_EXTERNAL=OFF"]
                command += ["-DVTK_GROUP_ENABLE_" + group + "=DONT_WANT" for group in
                            ("StandAlone", "Rendering", "Qt", "MPI", "Web", "Imaging", "Views")]
                command += ["-DVTK_MODULE_ENABLE_VTK_" + module + "=YES" for module in
                            ("CommonCore", "RenderingUI", "RenderingOpenGL2", "RenderingFreeType", "FiltersGeneral", "InteractionStyle")]
            elif name == "zlib":
                command += ["-DZLIB_BUILD_EXAMPLES=OFF"]
            else:
                zlib = output / "install/zlib"
                command += ["-DFETCHCONTENT_FULLY_DISCONNECTED=ON", "-DANGLE_IS_64_BIT_CPU=1", "-DPORT=Win", "-DVCPKG_TARGET_IS_WINDOWS=ON",
                            "-DANGLE_USE_D3D11_COMPOSITOR_NATIVE_WINDOW=ON", "-DUSE_METAL=OFF",
                            '-DCMAKE_C_FLAGS=/DWIN32 /D_WINDOWS /W3 /utf-8 /I"' + registry.as_posix() + '"',
                            '-DCMAKE_CXX_FLAGS=/DWIN32 /D_WINDOWS /W3 /GR /EHsc /utf-8 /I"' + registry.as_posix() + '"',
                            "-DZLIB_ROOT:PATH=" + zlib.as_posix(), "-DZLIB_INCLUDE_DIR:PATH=" + (zlib / "include").as_posix(),
                            "-DZLIB_LIBRARY:FILEPATH=" + (zlib / "lib/zlib.lib").as_posix()]
            commands = []
            for stage, invocation in (("configure", command),
                                      ("build", [tools["cmake"], "--build", str(build), "--parallel", str(args.jobs)]),
                                      ("install", [tools["cmake"], "--install", str(build)])):
                print(name + "-" + stage, flush=True)
                receipt = run_logged(invocation, workspace, environment, output / "logs" / name, stage)
                commands.append(receipt)
                state["commands"].append(receipt)
                write_json(output / "rebuild.json", state)
            if name == "gles2":
                cache = (build / "CMakeCache.txt").read_text(encoding="utf-8")
                if "ZLIB_LIBRARY:FILEPATH=" + (output / "install/zlib/lib/zlib.lib").as_posix() not in cache:
                    raise ValueError("ANGLE did not bind the fresh zlib library")
            notices = output / "logs" / name / "retained-text-inputs.json"
            retain_text_inputs(dependency, install, notices, source,
                               (angle_audit, output / "install/zlib") if name == "gles2" and args.angle_prepared else None)
            for asset in dependency["native_assets"]:
                if not confined(install, asset["path"]).is_file():
                    raise ValueError("Fresh native asset missing: " + asset["path"])
            dependency["install_root"] = str(install)
            dependency["inventory"] = inventory(install)
            dependency["build"] = {"status": "built_installed", "abi": descriptor["abi"],
                                   "source_root": str(source), "tool_lock_sha256": sha256(output / "toolchain.lock.json"),
                                   "commands": [{"path": str(output / "logs" / name / (stage + ".command.json")),
                                                 "sha256": sha256(output / "logs" / name / (stage + ".command.json"))}
                                                for stage in ("configure", "build", "install")],
                                   "input_records": [{"path": str(p), "sha256": sha256(p)} for p in
                                                     ([proof, notices, registry_proof] if name == "gles2" else [proof, notices])]}
            dependency.pop("qualifications", None)
            write_json(output / (name + ".dependency.json"), dependency)
            results.append(name)
            state["completed"] = list(results)
            write_json(output / "rebuild.json", state)
        state.update(status="built_installed_not_runtime_qualified", runtime="not_run", author_locks="unchanged")
    except BaseException as error:
        state.update(status="failed", error=type(error).__name__ + ": " + str(error))
        raise
    finally:
        state["finished_at"] = now()
        write_json(output / "rebuild.json", state)


if __name__ == "__main__":
    main()
