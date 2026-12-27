"""Create a new, isolated local build workspace; never overwrite or move sources."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
import argparse
import shutil
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "generator"))
from occtwrap.model import confined, read_json, sha256, write_json
from occtwrap.provenance import inventory, now, source_inventory
from occtwrap.workspace_config import (
    RUN_ID_PATTERN,
    ensure_cache_root,
    resolve_cache_root,
    validate_new_workspace_output,
)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument(
        "--cache-root",
        type=Path,
        default=None,
        help="Override the workspace cache root (default: OCCTWRAP_CACHE_ROOT, artifacts/local-workspace.json, or generator/config/workspace.json -> .work/)",
    )
    target = parser.add_mutually_exclusive_group()
    target.add_argument(
        "--output",
        type=Path,
        help="Explicit new run directory (must stay outside authored source directories)",
    )
    target.add_argument(
        "--run-id",
        type=str,
        help="New run directory name created under the configured workspace cache root (default: timestamped run-YYYYMMDD-HHMMSS)",
    )
    parser.add_argument(
        "--source-only",
        action="store_true",
        help="Authored sources only for isolated diagnostic checks using an explicitly recorded installed SDK; not a production source workspace",
    )
    args = parser.parse_args()
    source = args.source.resolve(strict=True)
    cache_root = resolve_cache_root(source, override=args.cache_root)
    if args.output is not None:
        output = args.output.resolve()
        validate_new_workspace_output(source, output, cache_root)
        if output.is_relative_to(cache_root):
            ensure_cache_root(cache_root, source)
            recorded_cache_root = cache_root
        else:
            recorded_cache_root = output.parent
    else:
        run_id = args.run_id or ("run-" + datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S"))
        if not RUN_ID_PATTERN.fullmatch(run_id):
            raise ValueError(f"Run ID must be a simple directory name: {run_id}")
        ensure_cache_root(cache_root, source)
        output = (cache_root / run_id).resolve()
        validate_new_workspace_output(source, output, cache_root)
        recorded_cache_root = cache_root
    output.mkdir(parents=True, exist_ok=False)
    destination = output / "workspace"
    # Resolve a real root before concurrent file copies create descendants.
    # Windows partial-path resolution can differ while that root is missing.
    destination.mkdir()
    state = {
        "schema_version": 1,
        "status": "started",
        "started_at": now(),
        "source": str(source),
        "cache_root": str(recorded_cache_root),
        "workspace": str(destination),
    }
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
            target_path = confined(destination, row["path"])
            target_path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(confined(source, row["path"]), target_path)
            if sha256(target_path) != row["sha256"]:
                raise ValueError("Source changed during copy: " + row["path"])

        with ThreadPoolExecutor(max_workers=8) as executor:
            list(executor.map(copy_input, rows))
        if source_inventory(source) != snapshot or source_inventory(destination) != snapshot:
            raise ValueError("Authored inputs changed during workspace preparation.")
        write_json(output / "source-inputs.json", snapshot)
        if external is not None:
            write_json(output / "occt-source-inputs.json", external)
        state.update(
            status="prepared",
            source_fingerprint=snapshot["fingerprint"],
            copied_files=len(rows),
            scope="diagnostic_authored_sources_only" if args.source_only else "production_sources_and_upstream",
            validation="not_run",
            note="Independent copy; fixes must be made in the author workspace, then copied to a new run.",
        )
    except BaseException as error:
        state.update(status="failed", error=str(error))
        raise
    finally:
        state["finished_at"] = now()
        write_json(output / "workspace.json", state)
    print(destination)


if __name__ == "__main__":
    main()
