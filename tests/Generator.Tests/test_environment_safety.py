"""Isolated SDK processes must not change the host's persistent tool paths."""
from pathlib import Path
import os
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "generator"))
from occtwrap.provenance import tool_environment
from occtwrap.unix_consumers import isolated_environment


class EnvironmentSafety(unittest.TestCase):
    def test_build_environment_forbids_path_registration_even_when_parent_enables_it(self):
        descriptor = {"tools": {"dotnet": {"path": sys.executable}},
                      "swig_library": str(Path(__file__).parent), "environment": {}}
        for parent_value in (None, "1", "true", "0"):
            with self.subTest(parent_value=parent_value), patch.dict(os.environ):
                if parent_value is None:
                    os.environ.pop("DOTNET_ADD_GLOBAL_TOOLS_TO_PATH", None)
                else:
                    os.environ["DOTNET_ADD_GLOBAL_TOOLS_TO_PATH"] = parent_value
                before = dict(os.environ)
                environment = tool_environment(descriptor)
                self.assertEqual("0", environment["DOTNET_ADD_GLOBAL_TOOLS_TO_PATH"])
                self.assertEqual(before, dict(os.environ))

    def test_consumer_environment_forbids_path_registration_without_mutating_parent(self):
        inherited = {"HOME": "/user", "PATH": "/user/tools", "DOTNET_ADD_GLOBAL_TOOLS_TO_PATH": "1"}
        before = dict(inherited)
        environment = isolated_environment(Path("/matrix"), Path("/sdk/dotnet"), inherited)
        self.assertEqual("0", environment["DOTNET_ADD_GLOBAL_TOOLS_TO_PATH"])
        self.assertEqual(before, inherited)


if __name__ == "__main__":
    unittest.main()
