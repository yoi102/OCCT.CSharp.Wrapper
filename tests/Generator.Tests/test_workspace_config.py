"""Tests for configurable local workspace / cache root resolution."""
from pathlib import Path
import json
import os
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "generator"))

from occtwrap.provenance import source_inventory
from occtwrap.workspace_config import (
    DEFAULT_CACHE_DIR_NAME,
    ENV_CACHE_ROOT,
    ENV_WORKSPACE_CONFIG,
    ensure_cache_root,
    require_cache_output,
    require_isolated_workspace_and_output,
    resolve_cache_root,
    validate_new_workspace_output,
)


def make_mini_repo(root: Path) -> Path:
    (root / "generator/config").mkdir(parents=True)
    (root / "generator/config/workspace.json").write_text(
        json.dumps({"schema_version": 1, "cache_root": ".work"}, indent=2) + "\n",
        encoding="utf-8",
    )
    (root / "README.md").write_text("# Fixture\n", encoding="utf-8")
    return root


class WorkspaceConfigTests(unittest.TestCase):
    def test_defaults_to_dot_work_inside_repo_without_procache(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {}, clear=False):
            os.environ.pop(ENV_CACHE_ROOT, None)
            os.environ.pop(ENV_WORKSPACE_CONFIG, None)
            repo = make_mini_repo(Path(tmp) / "repo")
            resolved = resolve_cache_root(repo)
            self.assertEqual((repo / DEFAULT_CACHE_DIR_NAME).resolve(), resolved)
            self.assertNotIn("procache", str(resolved).lower())

    def test_precedence_cli_over_env_over_local_override_over_repo_default(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {}, clear=False):
            os.environ.pop(ENV_CACHE_ROOT, None)
            os.environ.pop(ENV_WORKSPACE_CONFIG, None)
            base = Path(tmp)
            repo = make_mini_repo(base / "repo")
            local_target = (base / "local-cfg-cache").resolve()
            env_cfg_target = (base / "env-cfg-cache").resolve()
            env_target = (base / "env-cache").resolve()
            cli_target = (base / "cli-cache").resolve()

            # 1. Repo default
            self.assertEqual((repo / ".work").resolve(), resolve_cache_root(repo))

            # 2. Local git-ignored override file in artifacts/local-workspace.json
            (repo / "artifacts").mkdir()
            (repo / "artifacts/local-workspace.json").write_text(
                json.dumps({"cache_root": str(local_target)}), encoding="utf-8"
            )
            self.assertEqual(local_target, resolve_cache_root(repo))

            # 3. OCCTWRAP_WORKSPACE_CONFIG overrides artifacts/local-workspace.json
            custom_cfg = base / "custom-workspace.json"
            custom_cfg.write_text(json.dumps({"cache_root": str(env_cfg_target)}), encoding="utf-8")
            os.environ[ENV_WORKSPACE_CONFIG] = str(custom_cfg)
            self.assertEqual(env_cfg_target, resolve_cache_root(repo))

            # 4. OCCTWRAP_CACHE_ROOT overrides config files
            os.environ[ENV_CACHE_ROOT] = str(env_target)
            self.assertEqual(env_target, resolve_cache_root(repo))

            # 5. Explicit CLI override wins over everything
            self.assertEqual(cli_target, resolve_cache_root(repo, override=cli_target))

    def test_in_repo_cache_does_not_alter_source_inventory_and_adds_msbuild_guards(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {}, clear=False):
            os.environ.pop(ENV_CACHE_ROOT, None)
            os.environ.pop(ENV_WORKSPACE_CONFIG, None)
            repo = make_mini_repo(Path(tmp) / "repo")
            before = source_inventory(repo)
            cache = ensure_cache_root(resolve_cache_root(repo), repo)
            self.assertTrue((cache / "Directory.Build.props").is_file())
            self.assertTrue((cache / "Directory.Build.targets").is_file())
            (cache / "run-01").mkdir()
            (cache / "run-01/dummy.txt").write_text("hi", encoding="utf-8")
            self.assertEqual(before, source_inventory(repo))

    def test_rejects_cache_root_inside_authored_source_directories_or_repo_ancestor(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {}, clear=False):
            os.environ.pop(ENV_CACHE_ROOT, None)
            os.environ.pop(ENV_WORKSPACE_CONFIG, None)
            base = Path(tmp)
            repo = make_mini_repo(base / "repo")
            for bad in (repo, base, repo / "generator/cache", repo / "external/work", repo / "docs/work"):
                with self.subTest(bad=bad), self.assertRaises(ValueError):
                    resolve_cache_root(repo, override=bad)

    def test_validate_new_workspace_output_allows_in_repo_cache_and_external_rejects_source_dirs(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            repo = make_mini_repo(base / "repo")
            cache = (repo / ".work").resolve()
            self.assertEqual((cache / "w1").resolve(), validate_new_workspace_output(repo, cache / "w1", cache))
            self.assertEqual((base / "ext-w1").resolve(), validate_new_workspace_output(repo, base / "ext-w1", cache))
            for bad in (repo, base, cache, repo / "w1", repo / "docs/w1"):
                with self.subTest(bad=bad), self.assertRaises(ValueError):
                    validate_new_workspace_output(repo, bad, cache)

    def test_isolated_workspace_metadata_guides_tools_without_env_var(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {}, clear=False):
            os.environ.pop(ENV_CACHE_ROOT, None)
            os.environ.pop(ENV_WORKSPACE_CONFIG, None)
            repo = make_mini_repo(Path(tmp) / "repo")
            cache = ensure_cache_root(resolve_cache_root(repo), repo)
            copy_dir = cache / "w01"
            ws = copy_dir / "workspace"
            ws.mkdir(parents=True)
            (copy_dir / "workspace.json").write_text(
                json.dumps({"source": str(repo), "cache_root": str(cache), "workspace": str(ws)}),
                encoding="utf-8",
            )
            out = cache / "diag-01"
            # Running from author repo must be rejected by require_isolated_workspace_and_output
            with self.assertRaises(ValueError):
                require_isolated_workspace_and_output(repo, out)
            # Running from isolated copy succeeds and resolves to repo/.work
            self.assertEqual(cache, require_isolated_workspace_and_output(ws, out))
            # require_cache_output works from both author repo (in-repo .work) and isolated copy
            self.assertEqual(cache, require_cache_output(repo, out))
            self.assertEqual(cache, require_cache_output(ws, out, require_isolated_workspace=True))
            # Cannot write inside the active isolated workspace copy
            with self.assertRaises(ValueError):
                require_cache_output(ws, ws / "nested", require_isolated_workspace=True)

    def test_new_local_workspace_cli_defaults_to_repo_dot_work_and_respects_cache_root(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            env = {k: v for k, v in os.environ.items() if k not in (ENV_CACHE_ROOT, ENV_WORKSPACE_CONFIG)}
            env["PYTHONDONTWRITEBYTECODE"] = "1"
            custom_cache = base / "custom-cache"
            result = subprocess.run(
                [
                    sys.executable,
                    str(ROOT / "tools/New-LocalWorkspace.py"),
                    "--cache-root",
                    str(custom_cache),
                    "--run-id",
                    "smoke-01",
                    "--source-only",
                ],
                cwd=ROOT,
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(0, result.returncode, result.stderr + result.stdout)
            ws = Path(result.stdout.strip()).resolve()
            self.assertEqual((custom_cache / "smoke-01/workspace").resolve(), ws)
            meta = json.loads((custom_cache / "smoke-01/workspace.json").read_text(encoding="utf-8"))
            self.assertEqual("prepared", meta["status"])
            self.assertEqual(str(custom_cache.resolve()), meta["cache_root"])
            self.assertEqual(custom_cache.resolve(), resolve_cache_root(ws))


if __name__ == "__main__":
    unittest.main()
