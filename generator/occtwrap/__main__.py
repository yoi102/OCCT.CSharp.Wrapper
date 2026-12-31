from __future__ import annotations

import argparse
from datetime import datetime, timezone
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import subprocess
import sys
import uuid

from .clang_index import build_index
from .emit import emit
from .model import confined, read_json, sha256, write_json
from .projects import author_projects, emit_managed_plan, emit_native_plan
from .source import discover
from .packaging import prepare
from .surface import opaque_generated_types
from .member_evidence import apply_counts, generated as generated_members
from .versioning import validate_version


def main() -> int:
    parser = argparse.ArgumentParser(description="OCCT source metadata + Clang AST -> SWIG C# bindings")
    parser.add_argument("action", choices=("projects", "discover", "index", "emit", "generate", "all", "package"))
    parser.add_argument("--workspace", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--config", default="generator/config/production.json")
    parser.add_argument("--output", required=True)
    parser.add_argument("--clang", default="clang++")
    parser.add_argument("--swig")
    parser.add_argument("--swig-lib")
    parser.add_argument("--diagnostic-swig-xml", action="store_true", help="Retain the very large post-backend XML and cross-check it against generated export action IDs")
    parser.add_argument("--jobs", type=int, default=1)
    parser.add_argument("--swig-jobs", type=int, choices=(1, 2), default=1,
                        help="Independent SWIG processes; keep separate from Clang/native jobs and budget peak memory")
    parser.add_argument("--publish", default="generated/production")
    parser.add_argument("--native-root")
    parser.add_argument("--package-output")
    parser.add_argument("--rid", default="win-x64")
    parser.add_argument("--configuration", default="Release")
    arguments = parser.parse_args()
    workspace = arguments.workspace.resolve()
    output = confined(workspace, arguments.output)
    config = read_json(confined(workspace, arguments.config))
    validate_version(config, read_json(confined(workspace, config["source_lock"])))
    output.mkdir(parents=True, exist_ok=True)
    if arguments.action == "projects":
        written = author_projects(workspace, config)
        write_json(output / "project-authoring.json", {"development_status": "authored_not_compiled", "files": written, "verification": "not_run_by_user_instruction"})
        return 0
    discovery_path = output / "discovery.json"
    discovery = discover(workspace, config, discovery_path) if arguments.action in ("discover", "all") else read_json(discovery_path)
    if arguments.action == "discover":
        return 0
    if arguments.action == "package":
        if not arguments.native_root or not arguments.package_output:
            raise ValueError("Packaging requires --native-root and --package-output.")
        prepare(workspace, config, discovery, read_json(output / "binding-plan.json"),
                confined(workspace, arguments.native_root), arguments.rid, arguments.configuration,
                confined(workspace, arguments.package_output))
        return 0
    index_path = output / "index.json"
    index = build_index(workspace, config, discovery, arguments.clang, output, arguments.jobs) if arguments.action in ("index", "all") else read_json(index_path)
    if arguments.action == "index":
        return 0
    plan_path = output / "binding-plan.json"
    plan = emit(workspace, config, discovery, index, output) if arguments.action in ("emit", "all") else read_json(plan_path)
    if arguments.action == "emit":
        return 0
    if not arguments.swig or not arguments.swig_lib:
        raise ValueError("Generation requires an explicit locked --swig executable and --swig-lib directory.")
    generate(workspace, output, config, discovery, plan, arguments)
    return 0


def apply_netstandard_dllimport(cs_dir: Path, namespace: str, module_name: str, bridge: str) -> None:
    """Use explicit .dll suffix under NETSTANDARD2_0 so .NET Framework LoadLibrary
    resolves dotted bridge names (Win32 does not append .dll when a name has dots),
    while keeping the bare bridge name on net6.0+ for Windows/Linux/macOS CoreCLR."""
    pinvoke_path = cs_dir / f"{namespace}{module_name}PINVOKE.cs"
    if not pinvoke_path.is_file():
        raise FileNotFoundError(f"Expected SWIG PINVOKE file is missing: {pinvoke_path}")
    text = pinvoke_path.read_text(encoding="utf-8")
    anchor = f"class {namespace}{module_name}PINVOKE {{"
    if anchor not in text:
        raise ValueError(f"Unexpected SWIG PINVOKE class header in {pinvoke_path}")
    const_block = (
        f"\n#if NETSTANDARD2_0\n"
        f"  internal const string NativeLibraryName = \"{bridge}.dll\";\n"
        f"#else\n"
        f"  internal const string NativeLibraryName = \"{bridge}\";\n"
        f"#endif\n"
    )
    needle = f'DllImport("{bridge}",'
    if needle not in text:
        raise ValueError(f"Expected DllImport(\"{bridge}\", ...) entries missing in {pinvoke_path}")
    updated = text.replace(anchor, anchor + const_block, 1).replace(needle, "DllImport(NativeLibraryName,")
    pinvoke_path.write_text(updated, encoding="utf-8", newline="\n")


def generate(workspace: Path, output: Path, config: dict, discovery: dict, plan: dict, arguments) -> None:
    import os
    workers = getattr(arguments, 'swig_jobs', 1)
    if workers not in (1, 2):
        raise ValueError('SWIG process count must be 1 or 2.')
    names = [module['name'] for module in plan['modules']]
    if len(names) != len(set(names)):
        raise ValueError('SWIG modules require unique output directories.')
    target = confined(workspace, getattr(arguments, 'publish', 'generated/production'))
    if target != workspace / 'generated' / 'production':
        raise ValueError('Production output must be generated/production.')
    stage = confined(workspace, "artifacts/production-generation/stage-" + uuid.uuid4().hex)
    stage.mkdir(parents=True)
    environment = {**os.environ, "SWIG_LIB": str(Path(arguments.swig_lib).resolve())}
    # Imports read emitted .i files, never another process's generated output.
    # Each process owns its C#/C++/XML/log/receipt paths. Publication and complete
    # attribution remain single-threaded after every process has terminated.
    def run_module(module):
        name = module["name"]
        cs = stage / "csharp" / name
        cpp = stage / "cpp" / name
        cs.mkdir(parents=True)
        cpp.mkdir(parents=True)
        command = [str(Path(arguments.swig).resolve()), "-c++", "-csharp"]
        if not config.get("rid", "win-x64").startswith("win-"):
            command.append("-DOCCT_LP64")  # Scalars.i: size_t/ptrdiff_t spelled as on LP64 RIDs
        if getattr(arguments, "diagnostic_swig_xml", False):
            command += ["-xmlout", str(output / f"swig-{name}.xml")]
        # SWIG records macro source paths inside generated C++ comments. Use a
        # stable path relative to cwd so isolated workspaces produce exact bytes.
        command += ["-Igenerator/interfaces", "-I" + str(output / "interfaces"), "-namespace", config["namespace"], "-dllimport", module["bridge"], "-outdir", str(cs), "-o", str(cpp / f"{name}_wrap.cxx"), module["interface"]]
        log = output / f"swig-{name}.log"
        started = datetime.now(timezone.utc).isoformat()
        error, code = None, None
        try:
            with log.open("wb") as stream:
                process = subprocess.run(command, cwd=workspace, env=environment, stdout=stream, stderr=subprocess.STDOUT, check=False)
            code = process.returncode
            if code == 0:
                apply_netstandard_dllimport(cs, config["namespace"], name, module["bridge"])
        except OSError as failure:
            error = str(failure)
        record = {"command": command, "working_directory": str(workspace), "started_at": started, "finished_at": datetime.now(timezone.utc).isoformat(), "exit_code": code, "log": str(log)}
        if error is not None:
            record['error'] = error
        write_json(output / f"swig-{name}.command.json", record)
        return record

    if workers == 1:
        commands = []
        for module in plan['modules']:
            record = run_module(module)
            commands.append(record)
            if record['exit_code'] != 0:
                break
    else:
        # map preserves plan order in receipts even when processes finish out
        # of order. The context waits for all launched work before failing.
        with ThreadPoolExecutor(max_workers=workers) as executor:
            commands = list(executor.map(run_module, plan['modules']))
    failed = [module['name'] for module, record in zip(plan['modules'], commands) if record['exit_code'] != 0]
    if failed:
        write_json(output / "generation-failure.json", {"stage": str(stage), "failed_module": failed[0],
                   "failed_modules": failed, "commands": commands, "swig_jobs": workers, "active_output_replaced": False})
        raise RuntimeError(f"SWIG failed for {', '.join(failed)}; active generated output was preserved.")
    opaque = opaque_generated_types(stage / "csharp")
    write_json(output / "generated-surface.json", {"status": "opaque_types_rejected" if opaque else "no_opaque_placeholders_found",
                                                  "findings": opaque, "compilation": "not_checked", "runtime": "not_checked"})
    if opaque:
        write_json(output / "generation-failure.json", {"stage": str(stage), "reason": "SWIG opaque placeholders are not usable product APIs",
                                                        "commands": commands, "active_output_replaced": False})
        raise ValueError("Opaque SWIG types were generated; see generated-surface.json. Active output was preserved.")
    try:
        attribution = generated_members(plan, stage, output)
        write_json(output / "generated-members.json", attribution)
        if attribution["status"] != "generated_members_attributed":
            raise ValueError("Some admitted member variants are absent from SWIG output; see generated-members.json.")
        coverage = read_json(output / "coverage.json")
        apply_counts(coverage, attribution, "swig_generated_members")
        write_json(output / "coverage.json", coverage)
    except Exception as error:
        write_json(output / "generation-failure.json", {"stage": str(stage), "reason": str(error),
                                                        "commands": commands, "active_output_replaced": False})
        raise
    write_json(stage / "binding-plan.json", plan)
    emit_native_plan(stage / "modules.cmake", plan, discovery, workspace=workspace, config=config)
    emit_managed_plan(stage / "managed", config, plan)
    previous = confined(workspace, "artifacts/production-generation/previous-" + uuid.uuid4().hex)
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        target.rename(previous)
    try:
        stage.rename(target)
    except BaseException:
        if previous.exists():
            previous.rename(target)
        raise
    write_json(output / "generation.json", {"status": "swig_generated_not_compiled", "commands": commands, "swig_jobs": workers, "output": str(target), "previous": str(previous), "swig_sha256": sha256(Path(arguments.swig)), "authored_projects_modified": False, "files": [{"path": str(path.relative_to(target)), "sha256": sha256(path)} for path in sorted(target.rglob("*")) if path.is_file()]})


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as error:
        print(str(error), file=sys.stderr)
        raise SystemExit(1)
