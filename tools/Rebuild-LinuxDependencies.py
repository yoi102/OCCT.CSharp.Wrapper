"""Build the linux-x64 third-party inputs from the same pinned official archives as win-x64.

Emits a candidate lock only; the author lock is written by a reviewer after
strict resolve_build_profile and runtime qualification. Every compiler, linker
and archiver comes from the frozen linux-x64 tool lock and its sysroot.

Linux OS prerequisites (glibc, libstdc++, libz, X11, OpenGL/EGL, fontconfig) are
not rebuilt or packaged; Tcl therefore links the OS libz instead of a packaged zlib.
"""
from pathlib import Path
import argparse
import copy
import os
import shutil
import subprocess
import sys
import tarfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "generator"))
from occtwrap.model import read_json, sha256, write_json
from occtwrap.production import linux_toolchain_options
from occtwrap.provenance import inventory, now, run_logged, tool_environment, verify_tools

ORDER = ("rapidjson", "freetype", "tcl", "tk", "vtk")
VTK_MODULES = ("CommonCore", "RenderingUI", "RenderingOpenGL2", "RenderingFreeType", "FiltersGeneral", "InteractionStyle")


def extract_source(dependency, output):
    archive = Path(dependency["source"]["archive"])
    if sha256(archive) != dependency["source"]["sha256"]:
        raise ValueError("Frozen source archive changed: " + dependency["id"])
    target = output / "src" / dependency["id"]
    target.mkdir(parents=True, exist_ok=False)
    root = None
    with tarfile.open(archive, "r:gz") as stream:
        for member in stream:
            parts = Path(member.name).parts
            if not parts or Path(member.name).is_absolute() or ".." in parts:
                raise ValueError("Unsupported source member: " + member.name)
            if member.issym() or member.islnk():
                continue  # Upstream links are not inputs to these builds; recorded by omission below.
            if not (member.isfile() or member.isdir()):
                raise ValueError("Unsupported source member: " + member.name)
            root = root or parts[0]
            if parts[0] != root:
                raise ValueError("Source archive has multiple roots")
            if len(parts) == 1:
                continue
            path = target.joinpath(*parts[1:])
            if member.isdir():
                path.mkdir(parents=True, exist_ok=True)
            else:
                path.parent.mkdir(parents=True, exist_ok=True)
                with stream.extractfile(member) as source, path.open("xb") as destination:
                    shutil.copyfileobj(source, destination)
                if member.mode & 0o111:
                    path.chmod(0o755)
    proof = output / "logs" / dependency["id"] / "pristine-source.json"
    write_json(proof, {"archive": str(archive), "sha256": sha256(archive), "inventory": inventory(target)})
    return target, proof


def preserve_licenses(dependency, source, install):
    for relative in dependency["licenses"]:
        native_relative = relative[len("licenses/"):] if relative.startswith("licenses/") else relative
        target = install / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        if not target.exists():
            shutil.copy2(source / native_relative, target)


def apply_patches(workspace, dependency, install, logs):
    """Exact, hash-bound edits of staged third-party files (native/third-party-patches)."""
    applied = []
    for path in sorted((workspace / "native/third-party-patches").glob("*.json")):
        patch = read_json(path)
        if patch["dependency"] != dependency["id"] or "linux-x64" not in patch["rids"]:
            continue
        if patch["commit"] != dependency["source"]["commit"]:
            raise ValueError("Third-party patch targets another upstream commit: " + path.name)
        target = install / patch["file"]
        data = target.read_bytes()
        if sha256(target) != patch["source_sha256"] or data.count(patch["replace"].encode()) != 1:
            raise ValueError("Third-party patch source differs: " + path.name)
        target.write_bytes(data.replace(patch["replace"].encode(), patch["with"].encode()))
        if sha256(target) != patch["result_sha256"]:
            raise ValueError("Third-party patch result differs: " + path.name)
        applied.append({"patch": str(path), "patch_sha256": sha256(path), "file": patch["file"],
                        "source_sha256": patch["source_sha256"], "result_sha256": patch["result_sha256"]})
    receipt = logs / "patches.json"
    write_json(receipt, {"scope": "Exact edits applied to staged files after the pristine-source record", "applied": applied})
    return receipt, applied


def dereference_links(install):
    """Inventories refuse links; keep every name the installed CMake files or loader may use."""
    replaced = []
    for directory, children, files in os.walk(install):
        for name in children + files:
            path = Path(directory) / name
            if path.is_symlink():
                target = path.resolve(strict=True)
                if not target.is_relative_to(install.resolve()):
                    raise ValueError("Installed link escapes its root: " + str(path))
                path.unlink()
                if target.is_dir():
                    shutil.copytree(target, path, symlinks=False)
                else:
                    shutil.copy2(target, path)
                replaced.append(path.relative_to(install).as_posix())
    return sorted(replaced)


def soname(path, readelf):
    output = subprocess.run([readelf, "-d", str(path)], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, check=False).stdout.decode()
    for line in output.splitlines():
        if "(SONAME)" in line:
            return line.split("[", 1)[1].split("]", 1)[0]
    return None


def shared_assets(install, readelf, owner):
    """Package the SONAME-named file of every installed shared library.

    A library without SONAME would be recorded by its link-time path in every
    dependent DT_NEEDED entry, so it fails closed instead of being skipped.
    """
    assets, names = [], {}
    for path in sorted((install / "lib").glob("*.so*")):
        if path.is_file():
            names[path.name] = soname(path, readelf)
    for name, value in names.items():
        if value is None:
            raise ValueError("Installed shared library has no SONAME: " + name)
        if value not in names:
            raise ValueError("SONAME file is not installed: " + value)
    for name in sorted(set(names.values())):
        assets.append({"path": "lib/" + name, "owner": owner})
    return assets


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--descriptor", type=Path, required=True)
    parser.add_argument("--tool-lock", type=Path, default=Path("versions/production/linux-x64.lock.json"))
    parser.add_argument("--archives", type=Path, required=True, help="Directory holding <id>-<commit>/source.tar.gz copies of the frozen archives")
    parser.add_argument("--jobs", type=int, default=8)
    args = parser.parse_args()
    workspace = Path(__file__).resolve().parents[1]
    output = args.output.resolve()
    if output.is_relative_to(workspace):
        raise ValueError("Use a new directory outside the workspace")
    output.mkdir(parents=True, exist_ok=False)
    state = {"status": "in_progress", "started_at": now(), "commands": [], "steps": {}}
    write_json(output / "rebuild.json", state)
    try:
        descriptor = read_json(args.descriptor)
        if descriptor["rid"] != "linux-x64":
            raise ValueError("This builder is for linux-x64")
        tool_lock = args.tool_lock.resolve(strict=True)
        shutil.copy2(tool_lock, output / "toolchain.lock.json")
        verify_tools(descriptor, read_json(tool_lock), workspace, output / "observed-tools.json")
        state["steps"]["tool_identity"] = "passed"
        environment = tool_environment(descriptor)
        environment["TMPDIR"] = str(output / "temp")
        (output / "temp").mkdir()
        tools = {key: value["path"] for key, value in descriptor["tools"].items()}
        llvm = Path(tools["cxx"]).parent
        readelf = str(llvm / "llvm-readelf")
        sysroot = descriptor["sdk_roots"][descriptor["abi"]["sysroot"]]
        make = Path(shutil.which("make", path="/usr/bin") or "/usr/bin/make")
        cmake_common = ["-G", "Ninja", "-DCMAKE_BUILD_TYPE=Release", "-DCMAKE_MAKE_PROGRAM=" + tools["ninja"],
                        "-DCMAKE_C_COMPILER=" + tools["cc"], "-DCMAKE_CXX_COMPILER=" + tools["cxx"],
                        "-DBUILD_SHARED_LIBS=ON", "-DCMAKE_FIND_USE_PACKAGE_REGISTRY=OFF",
                        "-DCMAKE_FIND_USE_SYSTEM_PACKAGE_REGISTRY=OFF", "-DCMAKE_EXPORT_COMPILE_COMMANDS=ON",
                        "-DCMAKE_BUILD_WITH_INSTALL_RPATH=ON", "-DCMAKE_INSTALL_RPATH=$ORIGIN",
                        "-DCMAKE_INSTALL_RPATH_USE_LINK_PATH=OFF", "-DCMAKE_INSTALL_LIBDIR=lib",
                        *linux_toolchain_options(descriptor["abi"], descriptor)]
        autotools_env = ["CC=" + tools["cc"] + " --sysroot=" + sysroot, "AR=" + str(llvm / "llvm-ar"),
                         "RANLIB=" + str(llvm / "llvm-ranlib"), "LDFLAGS=-fuse-ld=lld", "CFLAGS=-O2"]
        # No RUNPATH on Tcl/Tk: make would expand $ORIGIN. libtk finds libtcl by its
        # already-loaded SONAME because TKDraw lists both libraries directly.
        windows = read_json(workspace / "versions/production/third-party-win-x64.lock.json")
        dependencies = {}
        for row in windows["dependencies"]:
            if row["id"] not in ORDER:
                continue
            entry = {key: copy.deepcopy(row[key]) for key in ("id", "version", "kind", "source", "licenses", "license_owners")}
            archive = args.archives.resolve(strict=True) / (row["id"] + "-" + row["source"]["commit"]) / "source.tar.gz"
            entry["source"]["archive"] = str(archive)
            dependencies[row["id"]] = entry
        for name in ORDER:
            dependency = dependencies[name]
            logs = output / "logs" / name
            source, proof = extract_source(dependency, output)
            install = output / "install" / name
            records = [proof]
            commands = []
            if name == "rapidjson":
                shutil.copytree(source / "include", install / "include")
                preserve_licenses(dependency, source, install)
                receipt, applied = apply_patches(workspace, dependency, install, logs)
                dependency.update(install_root=str(install), inventory=inventory(install), native_assets=[],
                                  cmake_paths={"3RDPARTY_RAPIDJSON_DIR": ".", "3RDPARTY_RAPIDJSON_INCLUDE_DIR": "include"})
                dependency["staging"] = {"input_records": [{"path": str(p), "sha256": sha256(p)} for p in (proof, receipt)],
                                         "patches": applied}
                state["steps"][name] = "staged"
                write_json(output / (name + ".dependency.json"), dependency)
                continue
            if name in ("freetype", "vtk"):
                build = output / "build" / name
                configure = [tools["cmake"], "-S", str(source), "-B", str(build), *cmake_common,
                             "-DCMAKE_INSTALL_PREFIX=" + install.as_posix()]
                if name == "freetype":
                    configure += ["-DFT_DISABLE_" + item + "=ON" for item in ("ZLIB", "BZIP2", "PNG", "HARFBUZZ", "BROTLI")]
                else:
                    freetype = Path(dependencies["freetype"]["install_root"])
                    configure += ["-DVTK_BUILD_TESTING=OFF", "-DVTK_BUILD_EXAMPLES=OFF", "-DVTK_WRAP_PYTHON=OFF",
                                  "-DVTK_WRAP_JAVA=OFF", "-DVTK_ENABLE_REMOTE_MODULES=OFF", "-DVTK_USE_EXTERNAL=OFF",
                                  "-DVTK_USE_X=ON", "-DVTK_OPENGL_HAS_EGL=OFF",
                                  "-DFREETYPE_INCLUDE_DIR_ft2build=" + (freetype / "include/freetype2").as_posix(),
                                  "-DFREETYPE_INCLUDE_DIR_freetype2=" + (freetype / "include/freetype2").as_posix(),
                                  "-DFREETYPE_LIBRARY_RELEASE=" + (freetype / "lib/libfreetype.so").as_posix()]
                    configure += ["-DVTK_GROUP_ENABLE_" + group + "=DONT_WANT" for group in
                                  ("StandAlone", "Rendering", "Qt", "MPI", "Web", "Imaging", "Views")]
                    configure += ["-DVTK_MODULE_ENABLE_VTK_" + module + "=YES" for module in VTK_MODULES]
                stages = [("configure", configure), ("build", [tools["cmake"], "--build", str(build), "--parallel", str(args.jobs)]),
                          ("install", [tools["cmake"], "--install", str(build)])]
                for stage, command in stages:
                    commands.append(run_logged(command, output, environment, logs, stage))
            else:
                unix = source / "unix"
                # Upstream unix makefiles set no SONAME; give each library its
                # installed file name so dependents record a relocatable name.
                configure = [str(unix / "configure"), "--prefix=" + str(install), "--enable-shared", "--enable-threads",
                             "--enable-64bit", "--disable-rpath",
                             *[item + " -Wl,-soname,lib" + name + "8.6.so" if item.startswith("LDFLAGS=") else item
                               for item in autotools_env]]
                if name == "tk":
                    configure += ["--with-tcl=" + str(Path(dependencies["tcl"]["install_root"]) / "lib"), "--disable-xft", "--disable-xss"]
                build = output / "build" / name
                build.mkdir(parents=True)
                stages = [("configure", configure), ("build", [str(make), "-j" + str(args.jobs)]), ("install", [str(make), "install"])]
                for stage, command in stages:
                    commands.append(run_logged(command, build, environment, logs, stage))
            replaced = dereference_links(install)
            receipt = logs / "dereferenced-links.json"
            write_json(receipt, {"scope": "Installed links replaced by copies of their in-root targets", "paths": replaced})
            records.append(receipt)
            preserve_licenses(dependency, source, install)
            owner = {"freetype": "Visualization", "tcl": "Draw", "tk": "Draw", "vtk": "IVtk"}[name]
            assets = shared_assets(install, readelf, owner)
            if name == "freetype":
                paths = {"3RDPARTY_FREETYPE_DIR": ".", "3RDPARTY_FREETYPE_INCLUDE_DIR_freetype2": "include/freetype2",
                         "3RDPARTY_FREETYPE_INCLUDE_DIR_ft2build": "include/freetype2",
                         "3RDPARTY_FREETYPE_LIBRARY": "lib/libfreetype.so", "3RDPARTY_FREETYPE_LIBRARY_DIR": "lib"}
            elif name in ("tcl", "tk"):
                paths = {"3RDPARTY_" + name.upper() + "_DIR": ".", "3RDPARTY_" + name.upper() + "_INCLUDE_DIR": "include",
                         "3RDPARTY_" + name.upper() + "_LIBRARY": "lib/lib" + name + "8.6.so",
                         "3RDPARTY_" + name.upper() + "_LIBRARY_DIR": "lib"}
            else:
                paths = {"3RDPARTY_VTK_DIR": ".", "3RDPARTY_VTK_INCLUDE_DIR": "include/vtk-9.3", "3RDPARTY_VTK_LIBRARY_DIR": "lib"}
                dependency["package_config_dirs"] = {"VTK_DIR": "lib/cmake/vtk-9.3"}
            if name == "tcl":
                dependency["runtime_zlib"] = "OS prerequisite libz.so.1 from the frozen sysroot; not packaged on linux-x64"
            if name == "tk":
                dependency["depends_on"] = ["tcl"]
            make_identity = {"path": str(make), "sha256": sha256(make)} if name in ("tcl", "tk") else None
            dependency.update(install_root=str(install), cmake_paths=paths, native_assets=assets,
                              inventory=inventory(install))
            dependency["build"] = {"status": "built_installed", "abi": descriptor["abi"], "source_root": str(source),
                                   "tool_lock_sha256": sha256(output / "toolchain.lock.json"),
                                   "commands": [{"path": str(logs / (stage + ".command.json")),
                                                 "sha256": sha256(logs / (stage + ".command.json"))} for stage, _ in stages],
                                   "input_records": [{"path": str(p), "sha256": sha256(p)} for p in records]}
            if make_identity:
                dependency["build"]["host_make"] = make_identity
            state["steps"][name] = "built_installed_runtime_not_run"
            state["commands"].extend(commands)
            write_json(output / (name + ".dependency.json"), dependency)
            write_json(output / "rebuild.json", state)
        write_json(output / "third-party-linux-x64.candidate.json",
                   {"schema_version": 1, "rid": "linux-x64", "dependencies": [dependencies[name] for name in ORDER]})
        state.update(status="built_installed_not_runtime_qualified", runtime="not_run", author_locks="unchanged")
    except BaseException as error:
        state.update(status="failed", error=type(error).__name__ + ": " + str(error))
        raise
    finally:
        state["finished_at"] = now()
        write_json(output / "rebuild.json", state)
    print(output)


if __name__ == "__main__":
    main()
