"""Report class/member stages without mutating immutable build evidence."""
from pathlib import Path
import argparse
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "generator"))
from occtwrap.class_evidence import summarize
from occtwrap.managed_contracts import independent_output
from occtwrap.model import confined, read_json, sha256, write_json
from occtwrap.provenance import inventory


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build-run", type=Path, required=True)
    parser.add_argument("--runtime-members", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    run = args.build_run.resolve(strict=True)
    build = read_json(run / "production-build.json")
    if build["status"] not in ("generated", "built", "packed"):
        raise ValueError("A successful generated snapshot is required.")
    workspace = Path(build["commands"][0]["working_directory"]).resolve(strict=True)
    if run != confined(workspace, "reports/runs/" + build["run_id"]):
        raise ValueError("Build is outside its recorded workspace.")
    generated = confined(workspace, build["generated_snapshot"])
    independent_output([run, generated], args.output)
    args.output.mkdir(parents=True, exist_ok=False)
    inputs = {}
    def read(path):
        data = read_json(path)
        inputs[str(path.resolve())] = sha256(path)
        return data
    try:
        if inventory(generated) != read(run / "generated-files.json"):
            raise ValueError("Generated snapshot changed after generation.")
        plan, config, coverage = (read(run / name) for name in ("binding-plan.json", "production-config.json", "coverage.json"))
        native, managed, contract = (read(run / name) if (run / name).is_file() else None
                                     for name in ("native-members.json", "managed-members.json", "managed-contract.json"))
        for report in (native, managed):
            if report is not None:
                for item in report["files"].values():
                    if sha256(Path(item["path"])) != item["sha256"]:
                        raise ValueError("Compiled member artifact changed: " + item["path"])
        if managed is not None:
            for name, item in managed["files"].items():
                if contract["assemblies"][name]["sha256"] != item["sha256"]:
                    raise ValueError("Managed type and member evidence use different assemblies.")
        runtime = read(args.runtime_members) if args.runtime_members else None
        if runtime is not None:
            for name, item in runtime["inputs"].items():
                path = Path(item["path"])
                if sha256(path) != item["sha256"]:
                    raise ValueError("Runtime attribution input changed: " + name)
                if name in ("binding-plan.json", "native-members.json", "managed-members.json", "coverage.json") and path.resolve() != (run / name).resolve():
                    raise ValueError("Runtime attribution belongs to another build.")
        report = summarize(plan, coverage, generated, config["namespace"], native, managed, contract, runtime)
        report.update(build_run=str(run), source_fingerprint=build["source_fingerprint"], inputs=inputs)
        write_json(args.output / "class-coverage.json", report)
        members = {key: value for key, value in coverage.items() if key not in ("members", "modules")}
        members["modules"] = [{key: value for key, value in row.items() if key != "omission_reasons"} for row in coverage["modules"]]
        if runtime is not None:
            for row in members["modules"]:
                row["runtime_tested_members"] = runtime["counts"][row["module"]]["complete_members"]
            members["runtime_tested_members"] = sum(row["runtime_tested_members"] for row in members["modules"])
        write_json(args.output / "member-summary.json", members)
    except Exception as error:
        write_json(args.output / "failure.json", dict(status="failed", error=repr(error), inputs=inputs))
        raise


if __name__ == "__main__":
    main()
