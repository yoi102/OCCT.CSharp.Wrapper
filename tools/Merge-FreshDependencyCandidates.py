"""Combine independently rebuilt current-toolchain dependency records for qualification.

The combined locks are candidates. No author lock is overwritten and no runtime
qualification is inferred from successful compilation or installation.
"""
from pathlib import Path
import argparse
import copy
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "generator"))
from occtwrap.model import read_json, write_json, sha256
from occtwrap.provenance import inventory, now


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", type=Path, required=True, help="Completed Tcl/Tk/FreeType staging run")
    parser.add_argument("--vtk", type=Path, required=True, help="Fresh VTK build run")
    parser.add_argument("--graphics", type=Path, required=True, help="Fresh zlib/ANGLE build run (zlib only with --desktop-only)")
    parser.add_argument("--desktop-only", action="store_true",
                        help="Merge only the desktop profile; no GLES candidate is written while ANGLE has no fresh build")
    parser.add_argument("--tool-lock", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    allowed = Path("G:/proCache/OCCT.CSharp.Wrapper").resolve(strict=True)
    output = args.output.resolve()
    if output == allowed or not output.is_relative_to(allowed):
        raise ValueError("Use a new directory inside the G-drive project cache")
    output.mkdir(parents=True, exist_ok=False)
    state = {"status": "in_progress", "started_at": now(), "runtime": "not_run", "author_locks": "unchanged"}
    write_json(output / "merge.json", state)
    try:
        inputs = [args.base.resolve(strict=True), args.vtk.resolve(strict=True), args.graphics.resolve(strict=True)]
        statuses = [read_json(root / "rebuild.json") for root in inputs]
        if (statuses[0]["status"] != "built_and_staged_not_runtime_qualified"
                or any(row["status"] != "built_installed_not_runtime_qualified" for row in statuses[1:])):
            raise ValueError("All required independent build runs must have successful terminal receipts")
        lock_hash = sha256(args.tool_lock)
        if any(sha256(root / "toolchain.lock.json") != lock_hash for root in inputs):
            raise ValueError("Dependency build runs used different frozen tool locks")
        desktop = read_json(inputs[0] / "third-party-win-x64.candidate.json")
        gles = read_json(inputs[0] / "third-party-gles-win-x64.candidate.json")
        replacements = {"vtk": read_json(inputs[1] / "vtk.dependency.json"),
                        "zlib": read_json(inputs[2] / "zlib.dependency.json"),
                        **({} if args.desktop_only else {"gles2": read_json(inputs[2] / "gles2.dependency.json")})}
        checked = {}
        profiles = [("third-party-win-x64", desktop)] + ([] if args.desktop_only else [("third-party-gles-win-x64", gles)])
        for name, candidate in profiles:
            for index, original in enumerate(candidate["dependencies"]):
                dependency = copy.deepcopy(replacements.get(original["id"], original))
                for key in ("id", "version", "kind", "source", "native_assets", "licenses", "license_owners", "cmake_paths"):
                    if dependency[key] != original[key]:
                        raise ValueError("Dependency identity/ownership changed while merging: " + original["id"] + ":" + key)
                if inventory(Path(dependency["install_root"])) != dependency["inventory"]:
                    raise ValueError("Fresh dependency install differs from its inventory: " + dependency["id"])
                if dependency["kind"] == "shared":
                    build = dependency["build"]
                    if build["status"] != "built_installed" or build["tool_lock_sha256"] != lock_hash:
                        raise ValueError("Dependency is not freshly built with the current tool lock: " + dependency["id"])
                    if not build["commands"]:
                        raise ValueError("Missing actual build commands")
                    for reference in build["commands"]:
                        path = Path(reference["path"])
                        if sha256(path) != reference["sha256"] or read_json(path)["exit_code"] != 0:
                            raise ValueError("Fresh dependency command evidence changed")
                candidate["dependencies"][index] = dependency
                checked[dependency["id"]] = dependency["inventory"]["fingerprint"]
            write_json(output / (name + ".candidate.json"), candidate)
        state.update(status="merged_fresh_builds_not_runtime_qualified", dependencies=checked,
                     profiles=[name for name, _ in profiles],
                     tool_lock_sha256=lock_hash,
                     inputs=[{"path": str(root / "rebuild.json"), "sha256": sha256(root / "rebuild.json")} for root in inputs])
    except BaseException as error:
        state.update(status="failed", error=type(error).__name__ + ": " + str(error))
        raise
    finally:
        state["finished_at"] = now()
        write_json(output / "merge.json", state)


if __name__ == "__main__":
    main()
