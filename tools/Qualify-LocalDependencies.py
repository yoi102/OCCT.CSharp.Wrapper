"""Compile/run a new dependency candidate with isolated files and loaded hashes.

This qualifies the selected native dependency paths, not OCCT or wrapper APIs.
No author lock is changed. Candidate locks get a receipt only after actual runtime.
"""
from pathlib import Path
import argparse
import copy
import os
import shutil
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "generator"))
from occtwrap.model import read_json, sha256, write_json
from occtwrap.provenance import inventory, now, run_logged, tool_environment


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--descriptor", type=Path, required=True)
    args = parser.parse_args()
    workspace = Path(__file__).resolve().parents[1]
    root = args.candidate.resolve(strict=True)
    output = args.output.resolve()
    allowed = Path("G:/proCache/OCCT.CSharp.Wrapper").resolve(strict=True)
    if output == allowed or not output.is_relative_to(allowed) or output.is_relative_to(workspace):
        raise ValueError("Use a new child directory under the G-drive cache")
    output.mkdir(exist_ok=False)
    report = {"status": "in_progress", "started_at": now(), "commands": [], "scope":
              "Native dependency lifecycle/data/loading qualification; not OCCT API coverage or physical rendering"}
    write_json(output / "qualification.json", report)
    try:
        descriptor = read_json(args.descriptor)
        if descriptor["rid"] != "win-x64":
            raise ValueError("This fixture currently supports only win-x64")
        desktop = read_json(root / "third-party-win-x64.candidate.json")
        dependencies = {row["id"]: row for row in desktop["dependencies"]}
        for row in dependencies.values():
            if inventory(Path(row["install_root"])) != row["inventory"]:
                raise ValueError("Dependency candidate changed: " + row["id"])
        environment = tool_environment(descriptor)
        cmake = descriptor["tools"]["cmake"]["path"]
        native = output / "native"
        command = [cmake, "-S", str(workspace / "tests/DependencyQualification"), "-B", str(native), "-G", "Ninja",
                   "-DCMAKE_BUILD_TYPE=Release", "-DCMAKE_POLICY_DEFAULT_CMP0091=NEW",
                   "-DCMAKE_MSVC_RUNTIME_LIBRARY=MultiThreadedDLL",
                   "-DCMAKE_FIND_USE_PACKAGE_REGISTRY=OFF", "-DCMAKE_FIND_USE_SYSTEM_PACKAGE_REGISTRY=OFF",
                   "-DCMAKE_MAKE_PROGRAM=" + Path(descriptor["tools"]["ninja"]["path"]).as_posix()]
        for key, tool in [("CXX", "cxx"), ("LINKER", "linker"), ("RC", "rc"), ("MT", "mt")]:
            variable = "CMAKE_" + key + ("_COMPILER" if key in ("CXX", "RC") else "")
            command.append("-D" + variable + "=" + Path(descriptor["tools"][tool]["path"]).as_posix())
        command.append("-DVTK_DIR=" + (Path(dependencies["vtk"]["install_root"]) / "lib/cmake/vtk-9.3").as_posix())
        for name in ("tcl", "tk", "freetype"):
            command.append("-DDEPENDENCY_" + name.upper() + "=" + Path(dependencies[name]["install_root"]).as_posix())
        report["commands"].append(run_logged(command, workspace, environment, output, "configure"))
        report["commands"].append(run_logged([cmake, "--build", str(native), "--parallel", "2"],
                                              workspace, environment, output, "build"))
        runtime = output / "runtime"
        runtime.mkdir()
        manifest = {}
        for row in dependencies.values():
            install = Path(row["install_root"])
            for asset in row["native_assets"]:
                source = install / asset["path"]
                name = source.name.casefold()
                if name in manifest:
                    raise ValueError("Duplicate dependency runtime asset: " + source.name)
                shutil.copy2(source, runtime / source.name)
                manifest[name] = {"id": row["id"], "path": str(runtime / source.name), "source": str(source),
                                  "sha256": sha256(source)}
        # Script resources accompany the exact Tcl/Tk DLLs, with isolated search paths.
        for name, version in (("tcl", "tcl8.6"), ("tk", "tk8.6")):
            shutil.copytree(Path(dependencies[name]["install_root"]) / "lib" / version, runtime / "lib" / version)
        exe = runtime / "DependencyQualification.exe"
        shutil.copy2(native / exe.name, exe)
        environment["PATH"] = str(runtime) + os.pathsep + environment["PATH"]
        environment["TCL_LIBRARY"] = str(runtime / "lib/tcl8.6")
        environment["TK_LIBRARY"] = str(runtime / "lib/tk8.6")
        report["commands"].append(run_logged([str(exe), str(output / "loaded.json")], runtime, environment, output, "runtime"))
        loaded = read_json(output / "loaded.json")
        if loaded["status"] != "passed":
            raise ValueError("Dependency runtime failed")
        modules = []
        observed = set()
        for name in loaded["modules"]:
            path = Path(name).resolve(strict=True)
            asset = manifest.get(path.name.casefold())
            if asset:
                if path != Path(asset["path"]).resolve() or sha256(path) != asset["sha256"]:
                    raise ValueError("Dependency loaded from wrong source: " + str(path))
                observed.add(asset["id"])
                modules.append({**asset, "loaded_path": str(path)})
            elif path.name.casefold().startswith(("vtk", "freetype", "tcl", "tk", "zlib")):
                raise ValueError("Undeclared dependency image: " + str(path))
        if observed != {"tcl", "tk", "freetype", "vtk", "zlib"}:
            raise ValueError("Missing actual loaded dependency families: " + str(observed))
        report.update(status="passed", finished_at=now(), loaded_dependencies=modules,
                      deployed_inventory=inventory(runtime), copied_native_assets=len(manifest))
        write_json(output / "qualification.json", report)
        receipt = {"path": str(output / "qualification.json"), "sha256": sha256(output / "qualification.json")}
        for row in desktop["dependencies"]:
            if row["id"] in observed:
                row.setdefault("qualifications", []).append(receipt)
        write_json(output / "third-party-win-x64.qualified.json", desktop)
        # A desktop-only merge has no GLES candidate; never fabricate one.
        if (root / "third-party-gles-win-x64.candidate.json").exists():
            gles = read_json(root / "third-party-gles-win-x64.candidate.json")
            for index, row in enumerate(gles["dependencies"]):
                if row["id"] in dependencies:
                    gles["dependencies"][index] = copy.deepcopy(dependencies[row["id"]])
            write_json(output / "third-party-gles-win-x64.qualified.json", gles)
    except BaseException as error:
        report.update(status="failed", error=str(error), finished_at=now())
        write_json(output / "qualification.json", report)
        raise
    print(output)


if __name__ == "__main__":
    main()
