"""Strictly verify qualified desktop/GLES dependency candidates before promotion.

Uses a new isolated metadata workspace and an explicitly measured upstream source.
This checks build inputs, not generation, compilation, packaging or runtime APIs.
"""
from pathlib import Path
import argparse
import shutil
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "generator"))
from occtwrap.model import read_json, sha256, write_json
from occtwrap.occt_features import resolve_build_profile
from occtwrap.provenance import inventory, now


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--qualified", type=Path, required=True)
    parser.add_argument("--occt-source", type=Path, required=True)
    parser.add_argument("--descriptor", type=Path, required=True)
    parser.add_argument("--tool-lock", type=Path, help="Explicit current candidate lock; copied only into isolated metadata")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--profiles", nargs="+", choices=("desktop", "gles"), default=["desktop", "gles"])
    args = parser.parse_args()
    workspace = Path(__file__).resolve().parents[1]
    output = args.output.resolve()
    allowed = Path("G:/proCache/OCCT.CSharp.Wrapper").resolve(strict=True)
    if output == allowed or not output.is_relative_to(allowed) or output.is_relative_to(workspace):
        raise ValueError("Use a new child directory under the G-drive cache")
    output.mkdir(exist_ok=False)
    report = {"status": "in_progress", "started_at": now(), "scope": "Strict candidate input verification only"}
    write_json(output / "verification.json", report)
    try:
        qualified = args.qualified.resolve(strict=True)
        qualification = qualified / "qualification.json"
        if read_json(qualification)["status"] != "passed":
            raise ValueError("Actual dependency runtime qualification is required")
        descriptor = read_json(args.descriptor)
        metadata = output / "profile-inputs"
        shutil.copytree(workspace / "versions", metadata / "versions")
        tool_lock = metadata / "versions/production/win-x64.lock.json"
        if args.tool_lock:
            shutil.copyfile(args.tool_lock.resolve(strict=True), tool_lock)
        source = args.occt_source.resolve(strict=True)
        if inventory(source) != read_json(tool_lock)["source_inventory"]:
            raise ValueError("Explicit upstream source differs from the frozen production source inventory")
        profiles = {}
        for profile, config_name, lock_name in (
                ("desktop", "production.json", "third-party-win-x64"),
                ("gles", "production-gles.json", "third-party-gles-win-x64")):
            if profile not in args.profiles:
                continue
            candidate = qualified / (lock_name + ".qualified.json")
            target = metadata / "versions/production" / (lock_name + ".lock.json")
            shutil.copy2(candidate, target)
            config = read_json(workspace / "generator/config" / config_name)
            config["source_root"] = str(source)
            result = resolve_build_profile(metadata, config, descriptor, tool_lock)
            write_json(output / (profile + "-profile.json"), result)
            profiles[profile] = {"status": result["status"], "feature_fingerprint": result["fingerprint"],
                                 "candidate_lock_sha256": sha256(candidate)}
        report.update(status="passed", profiles=profiles, upstream_source=str(source),
                      source_inventory_fingerprint=read_json(tool_lock)["source_inventory"]["fingerprint"],
                      runtime_qualification={"path": str(qualification), "sha256": sha256(qualification)},
                      author_dependency_locks="unchanged", full_production="not_run")
        report["tool_lock"] = {"path": str(tool_lock), "sha256": sha256(tool_lock)}
    except BaseException as error:
        report.update(status="failed", error=str(error))
        raise
    finally:
        report["finished_at"] = now()
        write_json(output / "verification.json", report)
    print(output)


if __name__ == "__main__":
    main()
