"""Create a new, isolated local build workspace; never overwrite or move sources."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import argparse
import shutil
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "generator"))
from occtwrap.model import confined, read_json, sha256, write_json
from occtwrap.provenance import inventory, now, source_inventory


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--output", type=Path, required=True, help="New run directory, normally under G:/proCache/OCCT.CSharp.Wrapper")
    parser.add_argument("--source-only", action="store_true", help="Authored sources only for isolated diagnostic checks using an explicitly recorded installed SDK; not a production source workspace")
    args = parser.parse_args()
    source, output = args.source.resolve(strict=True), args.output.resolve()
    if output == source or output.is_relative_to(source) or source.is_relative_to(output):
        raise ValueError("The build copy must be outside and disjoint from the source workspace.")
    output.mkdir(parents=True, exist_ok=False)
    destination = output / "workspace"
    # Resolve a real root before concurrent file copies create descendants.
    # Windows partial-path resolution can differ while that root is missing.
    destination.mkdir()
    state = {"schema_version": 1, "status": "started", "started_at": now(),
             "source": str(source), "workspace": str(destination)}
    try:
        snapshot = source_inventory(source)
        rows = list(snapshot["files"])
        external = None
        if not args.source_only:
            config = read_json(source / "generator/config/production.json")
            upstream = read_json(source / config["source_lock"])
            occt = next(item for item in upstream["downloads"] if item["id"] == "occt")
            archive = confined(source, occt["archive"])
            if sha256(archive) != occt["sha256"]:
                raise ValueError("OCCT archive differs from the frozen hash.")
            external = inventory(confined(source, config["source_root"]))
            rows.extend({**row, "path": config["source_root"] + "/" + row["path"]} for row in external["files"])
            rows.append({"path": occt["archive"], "sha256": occt["sha256"]})
        def copy_input(row):
            target = confined(destination, row["path"])
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(confined(source, row["path"]), target)
            if sha256(target) != row["sha256"]:
                raise ValueError("Source changed during copy: " + row["path"])
        with ThreadPoolExecutor(max_workers=8) as executor:
            list(executor.map(copy_input, rows))
        if source_inventory(source) != snapshot or source_inventory(destination) != snapshot:
            raise ValueError("Authored inputs changed during workspace preparation.")
        write_json(output / "source-inputs.json", snapshot)
        if external is not None:
            write_json(output / "occt-source-inputs.json", external)
        state.update(status="prepared", source_fingerprint=snapshot["fingerprint"], copied_files=len(rows),
                     scope="diagnostic_authored_sources_only" if args.source_only else "production_sources_and_upstream",
                     validation="not_run", note="Independent copy; fixes must be made in the author workspace, then copied to a new run.")
    except BaseException as error:
        state.update(status="failed", error=str(error))
        raise
    finally:
        state["finished_at"] = now()
        write_json(output / "workspace.json", state)
    print(destination)


if __name__ == "__main__":
    main()
