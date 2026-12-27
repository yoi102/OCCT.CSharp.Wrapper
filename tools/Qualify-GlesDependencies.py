"""Qualify fresh ANGLE ES3/WARP pixel/lifecycle and Tcl/zlib compatibility locally."""
from pathlib import Path
import argparse
import os
import shutil
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "generator"))
from occtwrap.model import read_json, write_json, sha256
from occtwrap.provenance import inventory, now, run_logged, source_inventory, tool_environment, verify_tools
from occtwrap.toolchain_migration import verify_native_input_lock


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate", type=Path, required=True)
    parser.add_argument("--descriptor", type=Path, required=True)
    parser.add_argument("--tool-lock", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    workspace = Path(__file__).resolve().parents[1]
    allowed = Path("G:/proCache/OCCT.CSharp.Wrapper").resolve(strict=True)
    output = args.output.resolve()
    if not workspace.is_relative_to(allowed) or output == allowed or not output.is_relative_to(allowed) or output.is_relative_to(workspace):
        raise ValueError("Use an independent G-drive source workspace and new output directory")
    output.mkdir(parents=True, exist_ok=False)
    report = {"status": "in_progress", "started_at": now(), "commands": [],
              "source_fingerprint": source_inventory(workspace)["fingerprint"],
              "scope": "Fresh dependency qualification: explicit ANGLE ES3 D3D11 WARP pbuffer pixel/lifecycle and Tcl/zlib; OCCT GLES wrapper and physical GPU not measured"}
    write_json(output / "qualification.json", report)
    try:
        descriptor = read_json(args.descriptor)
        verify_tools(descriptor, read_json(args.tool_lock), workspace, output / "observed-tools.json")
        if descriptor["rid"] != "win-x64":
            raise ValueError("This fixture currently requires win-x64")
        candidate = read_json(args.candidate / "third-party-gles-win-x64.candidate.json")
        dependencies = {row["id"]: row for row in candidate["dependencies"]}
        selected = [dependencies[name] for name in ("tcl", "zlib", "gles2")]
        native_locks = {}
        for dependency in selected:
            if inventory(Path(dependency["install_root"])) != dependency["inventory"]:
                raise ValueError("Fresh dependency inventory differs: " + dependency["id"])
            native_locks[dependency["id"]] = verify_native_input_lock(
                workspace, args.tool_lock, dependency["build"]["tool_lock_sha256"])
        report["native_input_lock_qualifications"] = native_locks
        environment = tool_environment(descriptor)
        (output / "temp").mkdir()
        environment.update(TEMP=str(output / "temp"), TMP=str(output / "temp"))
        tools = {key: Path(value["path"]).as_posix() for key, value in descriptor["tools"].items()}
        native = output / "native"
        command = [tools["cmake"], "-S", str(workspace / "tests/GlesDependencyQualification"), "-B", str(native),
                   "-G", "Ninja", "-DCMAKE_BUILD_TYPE=Release", "-DCMAKE_POLICY_DEFAULT_CMP0091=NEW",
                   "-DCMAKE_MSVC_RUNTIME_LIBRARY=MultiThreadedDLL",
                   *["-D" + key + "=" + tools[tool] for key, tool in (
                       ("CMAKE_MAKE_PROGRAM", "ninja"), ("CMAKE_CXX_COMPILER", "cxx"), ("CMAKE_LINKER", "linker"),
                       ("CMAKE_RC_COMPILER", "rc"), ("CMAKE_MT", "mt"))],
                   *["-DDEPENDENCY_" + key + "=" + Path(dependencies[name]["install_root"]).as_posix()
                     for key, name in (("TCL", "tcl"), ("ZLIB", "zlib"), ("GLES", "gles2"))]]
        report["commands"].append(run_logged(command, workspace, environment, output, "configure"))
        report["commands"].append(run_logged([tools["cmake"], "--build", str(native), "--parallel", "2"],
                                              workspace, environment, output, "build"))
        runtime = output / "runtime"
        runtime.mkdir()
        manifest = {}
        for dependency in selected:
            for asset in dependency["native_assets"]:
                source = Path(dependency["install_root"]) / asset["path"]
                name = source.name.casefold()
                if name in manifest:
                    raise ValueError("Duplicate runtime image: " + name)
                shutil.copyfile(source, runtime / source.name)
                manifest[name] = {"dependency": dependency["id"], "source": str(source),
                                  "path": str(runtime / source.name), "sha256": sha256(source)}
        shutil.copytree(Path(dependencies["tcl"]["install_root"]) / "lib/tcl8.6", runtime / "lib/tcl8.6")
        exe = runtime / "GlesDependencyQualification.exe"
        shutil.copyfile(native / exe.name, exe)
        environment["PATH"] = str(runtime) + os.pathsep + environment["PATH"]
        environment["TCL_LIBRARY"] = str(runtime / "lib/tcl8.6")
        report["commands"].append(run_logged([str(exe), str(output / "loaded.json")], runtime, environment, output, "runtime"))
        loaded = read_json(output / "loaded.json")
        if loaded["status"] != "passed" or loaded["backend"] != "D3D11_WARP" or loaded["iterations"] != 100:
            raise ValueError("Required ES3/WARP runtime did not complete")
        observed = {}
        for filename in loaded["modules"]:
            path = Path(filename).resolve(strict=True)
            name = path.name.casefold()
            if name in manifest:
                expected = manifest[name]
                if path != Path(expected["path"]).resolve() or sha256(path) != expected["sha256"]:
                    raise ValueError("Dependency loaded from another candidate: " + name)
                observed[name] = {**expected, "loaded_path": str(path)}
            elif name.startswith(("libegl", "libgles", "zlib", "tcl")):
                raise ValueError("Undeclared dependency image: " + name)
        if set(observed) != set(manifest):
            raise ValueError("Some fresh dependency images were not actually loaded")
        report.update(status="passed", finished_at=now(), backend=loaded["backend"], iterations=loaded["iterations"],
                      renderer=loaded["renderer"], version=loaded["version"], loaded_dependencies=list(observed.values()),
                      deployed_inventory=inventory(runtime))
        write_json(output / "qualification.json", report)
        receipt = {"path": str(output / "qualification.json"), "sha256": sha256(output / "qualification.json")}
        for dependency in selected:
            dependency.setdefault("qualifications", []).append(receipt)
        write_json(output / "third-party-gles-win-x64.qualified.json", candidate)
    except BaseException as error:
        report.update(status="failed", error=type(error).__name__ + ": " + str(error), finished_at=now())
        write_json(output / "qualification.json", report)
        raise


if __name__ == "__main__":
    main()
