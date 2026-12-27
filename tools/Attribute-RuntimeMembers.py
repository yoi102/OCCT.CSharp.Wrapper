"""Attribute a production consumer's traces to its exact compiled package inputs."""
from pathlib import Path
import argparse
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "generator"))
from occtwrap.member_evidence import apply_counts, runtime
from occtwrap.model import read_json, sha256, write_json


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build-run", type=Path, required=True)
    parser.add_argument("--consumer-report", type=Path, required=True)
    parser.add_argument("--loaded-report", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    paths = {name: args.build_run / name for name in ("binding-plan.json", "native-members.json", "managed-members.json", "coverage.json")}
    paths.update(consumer=args.consumer_report, loaded=args.loaded_report)
    inputs = {name: read_json(path) for name, path in paths.items()}
    report = runtime(inputs["binding-plan.json"], inputs["native-members.json"], inputs["managed-members.json"], inputs["consumer"], inputs["loaded"])
    report["inputs"] = {name: {"path": str(path.resolve()), "sha256": sha256(path)} for name, path in paths.items()}
    write_json(args.output / "runtime-members.json", report)
    coverage = inputs["coverage.json"]
    apply_counts(coverage, report, "runtime_tested_members")
    write_json(args.output / "coverage.json", coverage)


if __name__ == "__main__":
    main()
