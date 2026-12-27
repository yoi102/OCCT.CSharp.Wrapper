"""Configurable local workspace / cache root resolution.

Local build copies, diagnostic outputs, and large intermediate artifacts default
to ``.work/`` inside the repository folder instead of any hardcoded drive path.

Resolution priority (highest to lowest):
1. Explicit CLI override (``override`` / ``--cache-root``).
2. Environment variable ``OCCTWRAP_CACHE_ROOT``.
3. Recorded ``cache_root`` in ``workspace.json`` when running from an isolated
   workspace created by ``tools/New-LocalWorkspace.py``.
4. Local machine override config (``OCCTWRAP_WORKSPACE_CONFIG`` env var, or
   git-ignored ``artifacts/local-workspace.json`` so ``source_inventory`` stays
   unchanged).
5. Checked-in repository default ``generator/config/workspace.json``
   (``{"cache_root": ".work"}``).
6. Fallback ``<repo-root>/.work``.
"""
from __future__ import annotations

from pathlib import Path
import os
import re

from .model import read_json
from .provenance import SOURCE_DIRECTORIES


DEFAULT_CACHE_DIR_NAME = ".work"
ENV_CACHE_ROOT = "OCCTWRAP_CACHE_ROOT"
ENV_WORKSPACE_CONFIG = "OCCTWRAP_WORKSPACE_CONFIG"
DEFAULT_CONFIG_RELATIVE = Path("generator/config/workspace.json")
LOCAL_OVERRIDE_RELATIVE = Path("artifacts/local-workspace.json")
RESERVED_SOURCE_SUBDIRS = frozenset(SOURCE_DIRECTORIES) | {".git", "external", "generated", "reports"}
RUN_ID_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")


def _normalize(path: Path) -> Path:
    resolved = path.resolve()
    text = str(resolved)
    if os.name == "nt" and text.startswith("\\\\?\\"):
        text = "\\\\" + text[8:] if text.startswith("\\\\?\\UNC\\") else text[4:]
        return Path(text)
    return resolved


def _read_cache_root_config(path: Path) -> str | None:
    data = read_json(path)
    if not isinstance(data, dict):
        raise ValueError(f"Workspace config must be a JSON object: {path}")
    raw = data.get("cache_root")
    if raw is None:
        return None
    if not isinstance(raw, str) or not raw.strip():
        raise ValueError(f"Workspace config 'cache_root' must be a non-empty string: {path}")
    return raw.strip()


def _resolve_candidate(raw: str | Path, base: Path) -> Path:
    expanded = Path(os.path.expanduser(str(raw)))
    if not expanded.is_absolute():
        expanded = base / expanded
    return _normalize(expanded)


def _validate_cache_root_against_source(cache_root: Path, source: Path) -> None:
    cache_root = _normalize(cache_root)
    source = _normalize(source)
    if cache_root == source or source.is_relative_to(cache_root):
        raise ValueError(
            f"Local workspace cache root cannot be the repository root or its ancestor: {cache_root}"
        )
    if cache_root.is_relative_to(source):
        relative = cache_root.relative_to(source)
        top = relative.parts[0]
        if top in RESERVED_SOURCE_SUBDIRS:
            raise ValueError(
                f"In-repo workspace cache root cannot reside inside '{top}/': {cache_root}"
            )


def _isolated_workspace_metadata(workspace: Path) -> dict | None:
    marker = workspace.parent / "workspace.json"
    if not marker.is_file():
        return None
    try:
        data = read_json(marker)
    except Exception:
        return None
    if not isinstance(data, dict) or "workspace" not in data:
        return None
    try:
        recorded = _normalize(Path(data["workspace"]))
    except Exception:
        return None
    return data if recorded == _normalize(workspace) else None


def _resolve_from_author_root(author_root: Path) -> Path:
    author_root = _normalize(author_root)
    env_config = os.environ.get(ENV_WORKSPACE_CONFIG, "").strip()
    if env_config:
        config_path = _resolve_candidate(env_config, author_root)
        if not config_path.is_file():
            raise FileNotFoundError(f"{ENV_WORKSPACE_CONFIG} points to a missing file: {config_path}")
        raw = _read_cache_root_config(config_path)
        if raw is not None:
            candidate = _resolve_candidate(raw, author_root)
            _validate_cache_root_against_source(candidate, author_root)
            return candidate
    local_override = author_root / LOCAL_OVERRIDE_RELATIVE
    if local_override.is_file():
        raw = _read_cache_root_config(local_override)
        if raw is not None:
            candidate = _resolve_candidate(raw, author_root)
            _validate_cache_root_against_source(candidate, author_root)
            return candidate
    default_config = author_root / DEFAULT_CONFIG_RELATIVE
    if default_config.is_file():
        raw = _read_cache_root_config(default_config)
        if raw is not None:
            candidate = _resolve_candidate(raw, author_root)
            _validate_cache_root_against_source(candidate, author_root)
            return candidate
    candidate = _normalize(author_root / DEFAULT_CACHE_DIR_NAME)
    _validate_cache_root_against_source(candidate, author_root)
    return candidate


def ensure_cache_root(cache_root: Path, author_root: Path | None = None) -> Path:
    cache_root = _normalize(cache_root)
    cache_root.mkdir(parents=True, exist_ok=True)
    if author_root is not None:
        author_root = _normalize(author_root)
        if cache_root.is_relative_to(author_root):
            # Isolate standalone consumer/sample outputs inside an in-repo cache
            # directory from the repository root's Directory.Build.props/targets.
            for name in ("Directory.Build.props", "Directory.Build.targets"):
                guard = cache_root / name
                if not guard.exists():
                    guard.write_text("<Project />\n", encoding="utf-8")
    return cache_root


def resolve_cache_root(workspace: Path, override: str | Path | None = None, *, ensure: bool = False) -> Path:
    """Resolve the active local workspace cache root for an author repo or copy."""
    workspace = _normalize(workspace)
    metadata = _isolated_workspace_metadata(workspace)
    author_root: Path | None = None
    if metadata is not None:
        raw_source = metadata.get("source")
        if isinstance(raw_source, str) and raw_source.strip():
            candidate_source = Path(raw_source)
            if candidate_source.exists():
                author_root = _normalize(candidate_source)
    else:
        author_root = workspace

    base_for_relative = author_root if author_root is not None else workspace

    if override is not None and str(override).strip():
        resolved = _resolve_candidate(override, base_for_relative)
        if author_root is not None:
            _validate_cache_root_against_source(resolved, author_root)
        return ensure_cache_root(resolved, author_root) if ensure else resolved

    env_value = os.environ.get(ENV_CACHE_ROOT, "").strip()
    if env_value:
        resolved = _resolve_candidate(env_value, base_for_relative)
        if author_root is not None:
            _validate_cache_root_against_source(resolved, author_root)
        return ensure_cache_root(resolved, author_root) if ensure else resolved

    if metadata is not None:
        recorded_root = metadata.get("cache_root")
        if isinstance(recorded_root, str) and recorded_root.strip():
            resolved = _resolve_candidate(recorded_root, base_for_relative)
        elif author_root is not None:
            configured = _resolve_from_author_root(author_root)
            resolved = configured if workspace.is_relative_to(configured) else _normalize(workspace.parent.parent)
        else:
            resolved = _normalize(workspace.parent.parent)
        if author_root is not None:
            _validate_cache_root_against_source(resolved, author_root)
        return ensure_cache_root(resolved, author_root) if ensure else resolved

    resolved = _resolve_from_author_root(workspace)
    return ensure_cache_root(resolved, workspace) if ensure else resolved


def validate_new_workspace_output(source: Path, output: Path, cache_root: Path) -> Path:
    """Ensure a new workspace copy never overlaps authored source directories."""
    source = _normalize(source)
    output = _normalize(output)
    cache_root = _normalize(cache_root)
    if output == source or source.is_relative_to(output):
        raise ValueError("The build copy must be outside and disjoint from the source workspace root.")
    if output.is_relative_to(source):
        _validate_cache_root_against_source(cache_root, source)
        if not cache_root.is_relative_to(source) or output == cache_root or not output.is_relative_to(cache_root):
            raise ValueError(
                "An in-repo build copy must be a child directory under the configured cache root "
                f"({cache_root}), never inside authored source directories."
            )
    return output


def require_isolated_workspace_and_output(
    workspace: Path,
    output: Path,
    *extra_paths: Path,
    cache_root: str | Path | None = None,
) -> Path:
    """Guard diagnostic/test tools so they run from an isolated workspace copy and
    write outputs under the configured local workspace cache root."""
    workspace = _normalize(workspace)
    output = _normalize(output)
    allowed = resolve_cache_root(workspace, override=cache_root)
    if workspace == allowed or not workspace.is_relative_to(allowed):
        raise ValueError(
            "Run this tool from an isolated workspace created by tools/New-LocalWorkspace.py "
            f"under the configured cache root ({allowed}). "
            f"Configure {ENV_CACHE_ROOT}, {LOCAL_OVERRIDE_RELATIVE.as_posix()}, or {DEFAULT_CONFIG_RELATIVE.as_posix()} if needed."
        )
    if output == allowed or not output.is_relative_to(allowed):
        raise ValueError(
            f"Output path must be a new child directory under the configured cache root ({allowed}): {output}"
        )
    for path in extra_paths:
        resolved = _normalize(path)
        if resolved == allowed or not resolved.is_relative_to(allowed):
            raise ValueError(
                f"Path must be inside the configured cache root ({allowed}): {resolved}"
            )
    return allowed


def require_cache_output(
    workspace: Path,
    output: Path,
    *,
    require_isolated_workspace: bool = False,
    cache_root: str | Path | None = None,
) -> Path:
    """Guard dependency/qualification tools that write a new child directory under
    the configured cache root (from either an author repo or an isolated copy)."""
    workspace = _normalize(workspace)
    output = _normalize(output)
    allowed = resolve_cache_root(workspace, override=cache_root, ensure=True)
    if require_isolated_workspace and (workspace == allowed or not workspace.is_relative_to(allowed)):
        raise ValueError(
            "Run this tool from an isolated workspace created by tools/New-LocalWorkspace.py "
            f"under the configured cache root ({allowed})."
        )
    if output == allowed or not output.is_relative_to(allowed):
        raise ValueError(
            f"Use a new child directory under the configured cache root ({allowed}): {output}"
        )
    if not allowed.is_relative_to(workspace):
        if output == workspace or output.is_relative_to(workspace) or workspace.is_relative_to(output):
            raise ValueError(
                f"Output directory must be disjoint from the active workspace ({workspace}): {output}"
            )
    return allowed
