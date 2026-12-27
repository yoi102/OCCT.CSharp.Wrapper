"""Measure complete frozen OCCT module selection, without invoking a compiler."""
from pathlib import Path
import argparse
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "generator"))
from occtwrap.model import read_json, write_json
from occtwrap.source import toolkit_inventory


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--config", type=Path, default=Path("generator/config/production.json"))
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--require-complete", action="store_true")
    args = parser.parse_args()
    if args.output.exists():
        raise ValueError("Choose a new inventory output; evidence is immutable.")
    config = read_json(args.workspace / args.config)
    report = toolkit_inventory(args.workspace / config["source_root"], config)
    write_json(args.output, report)
    print(f"{report['selected_toolkit_count']}/{report['toolkit_count']} source toolkits selected; "
          f"{len(report['missing_toolkits'])} missing; generation/runtime not measured")
    return 1 if args.require_complete and report["missing_toolkits"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
