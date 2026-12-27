"""Source and tool identities shared by generation, builds and candidate assembly.

These routines are invoked only by explicit delivery commands. A hash inventory is
not build, behavior, license approval, or clean-system evidence.
"""
from __future__ import annotations

from datetime import datetime, timezone
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import hashlib
import json
import os
import platform
import re
import subprocess
import sys

from .model import confined, read_json, sha256, write_json


SOURCE_DIRECTORIES = (".github", ".doc", "docs", "generator", "managed", "native", "packages", "samples", "tests", "tools", "versions")
IGNORED_PARTS = {".git", ".vs", "bin", "obj", "__pycache__", ".pytest_cache"}
REQUIRED_TOOLS = {"python", "clang", "swig", "cmake", "ninja", "dotnet", "cxx"}
ALLOWED_ENVIRONMENT = {"INCLUDE", "LIB", "LIBPATH", "SDKROOT", "MACOSX_DEPLOYMENT_TARGET", "WindowsSdkDir", "WindowsSDKVersion", "VCToolsInstallDir"}


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def fingerprint(value) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")).hexdigest().upper()


def tree_files(root: Path, ignored_parts=()) -> list[Path]:
    if not root.is_dir():
        raise FileNotFoundError(root)
    paths = []
    for directory, children, files in os.walk(root, followlinks=False):
        children[:] = sorted(name for name in children if name not in ignored_parts)
        current = Path(directory)
        for name in [*children, *files]:
            path = current / name
            if path.is_symlink() or (hasattr(path, "is_junction") and path.is_junction()):
                raise ValueError(f"Identity inputs must not cross links/junctions: {path}")
        paths.extend(current / name for name in sorted(files) if not ignored_parts or not name.endswith((".pyc", ".pyo")))
    return sorted(paths)


def inventory(root: Path, paths: list[Path] | None = None) -> dict:
    def describe(path: Path) -> dict:
        return {"path": path.relative_to(root).as_posix(), "sha256": sha256(path), "size": path.stat().st_size}
    # Independent reads remain sorted. Bounded concurrency avoids serial disk
    # latency across tens of thousands of upstream files without weakening hashes.
    with ThreadPoolExecutor(max_workers=8) as executor:
        rows = list(executor.map(describe, tree_files(root) if paths is None else sorted(paths)))
    return {"fingerprint": fingerprint(rows), "files": rows}


def source_inventory(workspace: Path) -> dict:
    paths = [path for path in workspace.iterdir() if path.is_file() and path.suffix not in (".user", ".suo")]
    for name in SOURCE_DIRECTORIES:
        directory = workspace / name
        if directory.exists():
            paths.extend(tree_files(directory, IGNORED_PARTS))
    for path in paths:
        if path.is_symlink():
            raise ValueError(f"Source snapshot cannot follow a link: {path}")
    result = inventory(workspace, paths)
    result["scope"] = "root files and authored source directories; excludes reports, artifacts, generated, external and build outputs"
    return result


def host_rid() -> str:
    system = {"Windows": "win", "Linux": "linux", "Darwin": "osx"}.get(platform.system())
    architecture = {"amd64": "x64", "x86_64": "x64", "arm64": "arm64", "aarch64": "arm64"}.get(platform.machine().lower())
    if system is None or architecture is None:
        raise ValueError("No production platform profile for this host.")
    return f"{system}-{architecture}"


def tool_environment(descriptor: dict) -> dict[str, str]:
    additions = descriptor.get("environment", {})
    if set(additions) - ALLOWED_ENVIRONMENT:
        raise ValueError("Only documented compiler/SDK environment keys may be captured.")
    keep = {"home", "user", "logname", "lang", "lc_all", "lc_ctype", "tz", "tmpdir", "tmp", "temp",
            "ssl_cert_dir", "ssl_cert_file", "systemroot", "windir", "comspec", "userprofile", "homedrive", "homepath",
            "appdata", "localappdata", "programfiles", "programfiles(x86)", "programw6432", "number_of_processors", "os"}
    environment = {name: value for name, value in os.environ.items() if name.casefold() in keep}
    environment.update(additions)
    # Keep unrelated shell MSBuild properties, startup hooks, compiler flags,
    # custom resolvers and loader paths out of both native and managed builds.
    directories = [str(Path(item["path"]).resolve().parent) for item in descriptor["tools"].values()]
    directories.extend(descriptor.get("path_directories", []))
    if os.name == "nt":
        system_root = os.environ["SystemRoot"]
        directories.extend([str(Path(system_root) / "System32"), system_root])
    else:
        directories.extend(["/usr/bin", "/bin"])
    environment["PATH"] = os.pathsep.join(dict.fromkeys(directories))
    environment["SWIG_LIB"] = str(Path(descriptor["swig_library"]).resolve())
    # Fresh DOTNET_CLI_HOME directories must never append their temporary tools
    # location to the persistent Windows user PATH during SDK first use.
    environment.update(DOTNET_ROOT=str(Path(descriptor["tools"]["dotnet"]["path"]).resolve().parent),
                       DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="0",
                       DOTNET_CLI_TELEMETRY_OPTOUT="1", DOTNET_SKIP_FIRST_TIME_EXPERIENCE="1",
                       DOTNET_GENERATE_ASPNET_CERTIFICATE="false", PYTHONDONTWRITEBYTECODE="1",
                       DOTNET_CLI_USE_MSBUILD_SERVER="0", MSBUILDDISABLENODEREUSE="1")
    return environment


def sdk_inventory(root: Path) -> dict:
    """Include tool binaries and SDK links, without traversing outside a root."""
    if not root.is_dir():
        raise FileNotFoundError(root)
    rows, regular_files = [], []
    for directory, children, files in os.walk(root, followlinks=False):
        current = Path(directory)
        for name in sorted([*children, *files]):
            path = current / name
            link = path.is_symlink() or (hasattr(path, "is_junction") and path.is_junction())
            if link:
                target = path.resolve(strict=True)
                if not target.is_relative_to(root):
                    raise ValueError(f"SDK link escapes its declared root; declare its physical common root: {path}")
                rows.append({"path": path.relative_to(root).as_posix(), "link_target": target.relative_to(root).as_posix()})
            elif path.is_file():
                regular_files.append(path)
        children[:] = sorted(name for name in children if not (current / name).is_symlink()
                             and not (hasattr(current / name, "is_junction") and (current / name).is_junction()))
    def describe(path: Path) -> dict:
        return {"path": path.relative_to(root).as_posix(), "sha256": sha256(path), "size": path.stat().st_size}
    with ThreadPoolExecutor(max_workers=8) as executor:
        rows.extend(executor.map(describe, regular_files))
    rows.sort(key=lambda row: row["path"])
    return {"fingerprint": fingerprint(rows), "files": rows}


def install_inventory(root: Path) -> dict:
    """OCCT install trees. Unix CMake installs SONAME/name links (and the DRAWEXE
    link) inside the tree; record each link and its in-root target. Windows
    installs have no links and keep the original inventory (and fingerprints)."""
    return inventory(root) if os.name == "nt" else sdk_inventory(root)


def version_query_succeeded(name: str, path: Path, arguments: list[str], code: int, output: str) -> bool:
    if not output:
        return False
    if code == 0:
        return True
    # MSVC LINK /? returns 1100 after printing help on this toolchain. This
    # exception applies only to this identity query, never a link/build command.
    return (name == "linker" and path.name.lower() == "link.exe" and arguments == ["/?"]
            and code == 1100
            and re.match(r"Microsoft \(R\) Incremental Linker Version \d+\.\d+\.\d+", output) is not None
            and "usage: LINK" in output and not re.search(r"(?:fatal error|error LNK\d+)", output, re.I))


def capture_tools(descriptor: dict, workspace: Path) -> dict:
    """Observe tools; never fill in a guessed version or silently freeze a build."""
    if descriptor.get("rid") != host_rid():
        raise ValueError("Capture tools on the actual target host; cross compilation is not enabled.")
    required = REQUIRED_TOOLS | ({"linker", "rc", "mt"} if descriptor["rid"].startswith("win-") else {"cc"})
    if required - descriptor.get("tools", {}).keys():
        raise ValueError("Missing required tools: " + ", ".join(sorted(required - descriptor.get("tools", {}).keys())))
    roots = descriptor.get("sdk_roots", {})
    if not roots or not descriptor.get("abi"):
        raise ValueError("Explicit SDK/include/library roots and ABI settings are required.")
    if any(not Path(path).is_absolute() for path in roots.values()):
        raise ValueError("SDK roots must use absolute physical paths.")
    physical_roots = {name: Path(path).resolve(strict=True) for name, path in roots.items()}

    def path_identity(path: str | Path) -> str:
        physical = Path(path).resolve(strict=True)
        for name, root in sorted(physical_roots.items(), key=lambda item: -len(str(item[1]))):
            if physical.is_relative_to(root):
                return "<sdk:" + name + ">/" + physical.relative_to(root).as_posix()
        raise ValueError("Tool/include/library path is outside every captured SDK root: " + str(path))

    def normalized(text: str) -> str:
        for name, root in sorted(physical_roots.items(), key=lambda item: -len(str(item[1]))):
            text = text.replace(str(root), "<sdk:" + name + ">").replace(root.as_posix(), "<sdk:" + name + ">")
        return text.replace(str(workspace), "<workspace>").replace(workspace.as_posix(), "<workspace>")

    captured_environment = {}
    for name, value in sorted(descriptor.get("environment", {}).items()):
        if name in ("INCLUDE", "LIB", "LIBPATH"):
            captured_environment[name] = [path_identity(part) for part in value.split(os.pathsep) if part]
        elif name in ("SDKROOT", "WindowsSdkDir", "VCToolsInstallDir"):
            captured_environment[name] = path_identity(value)
        else:
            captured_environment[name] = value
    identities = {}
    environment = tool_environment(descriptor)
    for name, item in sorted(descriptor["tools"].items()):
        path = Path(item["path"]).resolve(strict=True)
        if not Path(item["path"]).is_absolute() or not path.is_file():
            raise ValueError(f"Use an absolute executable path for {name}.")
        if name == "python" and path != Path(sys.executable).resolve():
            raise ValueError("Run delivery with the same Python executable specified in the descriptor.")
        arguments = item["version_arguments"]
        if not isinstance(arguments, list) or not all(isinstance(a, str) for a in arguments):
            raise ValueError("Version arguments must be an argument array.")
        process = subprocess.run([str(path), *arguments], cwd=workspace, env=environment,
                                 stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=60, check=False)
        output = process.stdout.decode("utf-8", errors="replace").strip()
        if not version_query_succeeded(name, path, arguments, process.returncode, output):
            raise RuntimeError(f"Tool version query failed for {name}: exit {process.returncode}\n{output}")
        identities[name] = {"path": path_identity(path), "sha256": sha256(path), "version_arguments": arguments,
                            "version_exit_code": process.returncode, "version_output": normalized(output)}
    # Record both the frontend and its matching library, not just swig.exe.
    identities["swig_library"] = sdk_inventory(Path(descriptor["swig_library"]).resolve())
    identities["sdk_roots"] = {name: sdk_inventory(path) for name, path in sorted(physical_roots.items())}
    identity = {"schema_version": 1, "rid": descriptor["rid"], "abi": descriptor["abi"], "tools": identities,
                "environment": captured_environment, "path_directories": [path_identity(path) for path in descriptor.get("path_directories", [])]}
    return {"identity": identity, "fingerprint": fingerprint(identity), "captured_at": now(), "status": "observed_not_build_validated"}


def verify_tools(descriptor: dict, lock: dict, workspace: Path, observation: Path | None = None) -> dict:
    if lock.get("status") != "frozen" or not lock.get("source_inventory"):
        raise ValueError("A frozen production tool lock with OCCT source inventory is required; a template/capture is insufficient.")
    actual = capture_tools(descriptor, workspace)
    if observation is not None:
        write_json(observation, actual)
    if actual["identity"] != lock.get("identity") or actual["fingerprint"] != lock.get("fingerprint"):
        raise ValueError("Toolchain differs from its frozen production lock. Capture and review an explicit version migration.")
    return actual


def run_logged(command: list[str], workspace: Path, environment: dict, directory: Path, label: str) -> dict:
    directory.mkdir(parents=True, exist_ok=True)
    log = directory / (label + ".log")
    if log.exists():
        raise FileExistsError(log)
    row = {"command": command, "working_directory": str(workspace), "started_at": now(), "log": str(log), "exit_code": None}
    write_json(directory / (label + ".command.json"), row)
    try:
        with log.open("xb") as stream:
            process = subprocess.run(command, cwd=workspace, env=environment, stdout=stream, stderr=subprocess.STDOUT, check=False)
        row["exit_code"] = process.returncode
    except BaseException as error:
        row["error"] = str(error)
        raise
    finally:
        row["finished_at"] = now()
        write_json(directory / (label + ".command.json"), row)
    if row["exit_code"]:
        raise RuntimeError(f"{label} failed; preserve and inspect {log}")
    return row
