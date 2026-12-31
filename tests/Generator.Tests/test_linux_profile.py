"""linux-x64 production inputs (D176): shared wrapper categories, explicit platform differences."""
from pathlib import Path
from unittest.mock import patch
import json
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "generator"))
from occtwrap.production import linux_toolchain_options, platform_options
from occtwrap import system_includes

CONFIG = ROOT / "generator" / "config"
# Keys that may differ from the desktop win-x64 profile, and why:
PLATFORM_KEYS = {
    "rid", "install_root", "compile_commands",  # nominal; the run overwrites them
    "occt_build",  # no Direct3D, Xlib on, Linux third-party lock
    "modules",  # D3DHost and TKD3DHostTest exist only on Windows
    "occt_source_overrides",  # same replacements, manifest bound to linux-x64
    "semantic_diagnostic_reviews",  # reviews bind the platform's own Clang commands
    "stream_callee_library",  # libclang.so of the linux-x64 lock
    "package_id_prefix",  # distinct NuGet.org package ID namespace (OCCT.Wrapper.Linux.*)
}


def load(name):
    return json.loads((CONFIG / name).read_text(encoding="utf-8"))


class LinuxProfile(unittest.TestCase):
    def test_linux_profile_shares_every_wrapper_category(self):
        desktop, linux = load("production.json"), load("production-linux-x64.json")
        self.assertEqual({"stream_msvc_include"}, set(desktop) - set(linux))
        self.assertEqual({"stream_standard_include"}, set(linux) - set(desktop))
        differing = {key for key in desktop if key in linux and desktop[key] != linux[key]}
        self.assertLessEqual(differing, PLATFORM_KEYS)

    def test_linux_profile_uses_distinct_nuget_package_id_prefix(self):
        self.assertEqual("OCCT.Wrapper.Linux", load("production-linux-x64.json")["package_id_prefix"])

    def test_only_direct3d_is_removed_from_the_module_graph(self):
        desktop, linux = load("production.json"), load("production-linux-x64.json")
        self.assertEqual({m["name"] for m in desktop["modules"]} - {"D3DHost"}, {m["name"] for m in linux["modules"]})
        for module in linux["modules"]:
            self.assertNotIn("D3DHost", module["depends_on"])
            self.assertNotIn("TKD3DHostTest", module["toolkits"])
        features = linux["occt_build"]["features"]
        self.assertFalse(features["USE_D3D"])
        self.assertTrue(features["USE_XLIB"])
        expected = dict(desktop["occt_build"]["features"], USE_D3D=False, USE_XLIB=True)
        self.assertEqual(expected, features)
        self.assertEqual(desktop["occt_build"]["modules"], linux["occt_build"]["modules"])

    def test_source_overrides_are_the_same_replacements(self):
        desktop = load("occt-source-overrides.json")
        linux = load("occt-source-overrides-linux-x64.json")
        self.assertEqual("linux-x64", linux["rid"])
        self.assertEqual({k: v for k, v in desktop.items() if k != "rid"}, {k: v for k, v in linux.items() if k != "rid"})

    def test_overload_defaults_bind_each_platform_symbol(self):
        rows = load("overload-defaults.json")
        self.assertEqual(len(rows["win_x64"]), len(rows["linux_x64"]))
        for windows, linux in zip(rows["win_x64"], rows["linux_x64"]):
            self.assertEqual({k: v for k, v in windows.items() if k != "native_symbol"},
                             {k: v for k, v in linux.items() if k != "native_symbol"})
            self.assertTrue(linux["native_symbol"].startswith("_Z"))

    def test_linux_options_pin_sysroot_lld_and_llvm_archiver(self):
        abi = {"cpp_standard": 17, "configuration": "Release", "compiler_family": "Clang", "distribution": "Ubuntu 24.04.5 LTS",
               "glibc_baseline": "2.39", "sysroot": "platform_sdk", "linker": "lld"}
        descriptor = {"sdk_roots": {"platform_sdk": "/opt/sysroot"}, "tools": {"cxx": {"path": "/opt/llvm/bin/clang++"}}}
        with patch("pathlib.Path.is_file", return_value=True):
            options = platform_options("linux-x64", abi, descriptor)
        self.assertIn("-DCMAKE_INSTALL_RPATH=$ORIGIN", options)
        self.assertIn("-DCMAKE_SYSROOT=/opt/sysroot", options)
        self.assertIn("-DCMAKE_LINKER_TYPE=LLD", options)
        self.assertIn("-DCMAKE_AR=/opt/llvm/bin/llvm-ar", options)
        with self.assertRaisesRegex(ValueError, "captured SDK root"):
            linux_toolchain_options(dict(abi, sysroot="missing"), descriptor)
        with self.assertRaisesRegex(ValueError, "Clang/LLD"):
            linux_toolchain_options(dict(abi, compiler_family="GCC"), descriptor)
        with self.assertRaisesRegex(ValueError, "glibc baseline"):
            platform_options("linux-x64", dict(abi, glibc_baseline=""), descriptor)

    def test_windows_sdk_headers_are_inactive_only_off_windows(self):
        # Cocoa sources are .mm files built only on macOS; win keeps its historical surface.
        expected = {"Cocoa_LocalPool.hxx": ["win", "osx"], "Cocoa_Window.hxx": ["win", "osx"],
                    "OSD_WNT.hxx": ["win"], "WNT_Dword.hxx": ["win"]}
        for name in ("production.json", "production-gles.json", "production-linux-x64.json"):
            self.assertEqual(expected, load(name)["header_platform_requirements"])
        for header in ("OSD_WNT.hxx", "WNT_Dword.hxx"):
            text = next((ROOT / "external").glob("OCCT-*/src/*/*/*/" + header)).read_text(encoding="utf-8")
            self.assertIn("#include <windows.h>", text)
        cocoa = next((ROOT / "external").glob("OCCT-*/src/Visualization/TKService/Cocoa"))
        self.assertEqual([], sorted(path.name for path in cocoa.glob("*.cxx")))

    def test_libclang_gets_the_single_resource_directory_on_unix(self):
        from occtwrap import canonical_types
        import tempfile
        with tempfile.TemporaryDirectory() as directory:
            library = Path(directory) / "lib" / "libclang.so.22.1.3"
            (library.parent / "clang" / "22" / "include").mkdir(parents=True)
            library.write_bytes(b"")
            (library.parent / "clang" / "22" / "include" / "stddef.h").write_text("")
            self.assertEqual(["-resource-dir", str((library.parent / "clang" / "22").resolve())],
                             canonical_types.resource_arguments(library, windows=False))
            self.assertEqual([], canonical_types.resource_arguments(library, windows=True))
            (library.parent / "clang" / "23" / "include").mkdir(parents=True)
            (library.parent / "clang" / "23" / "include" / "stddef.h").write_text("")
            with self.assertRaisesRegex(FileNotFoundError, "exactly one"):
                canonical_types.resource_arguments(library, windows=False)

    def test_include_search_list_is_read_from_the_compiler(self):
        stderr = ("ignoring nonexistent directory\n#include \"...\" search starts here:\n"
                  "#include <...> search starts here:\n " + str(ROOT) + "\n " + str(ROOT / "generator") + "\n"
                  "End of search list.\n").encode()
        result = subprocess.CompletedProcess([], 0, b"", stderr)
        with patch.object(system_includes.subprocess, "run", return_value=result) as run:
            directories = system_includes.search_dirs("clang++", ["--sysroot=/s"])
        self.assertEqual([ROOT.resolve(), (ROOT / "generator").resolve()], directories)
        self.assertEqual(["clang++", "--sysroot=/s", "-x", "c++", "-E", "-v", "-"], run.call_args[0][0])
        self.assertEqual((ROOT / "generator" / "occtwrap" / "model.py").resolve(),
                         system_includes.first_match([ROOT, ROOT / "generator"], "occtwrap/model.py"))
        with self.assertRaisesRegex(ValueError, "not on the compiler include search list"):
            system_includes.first_match([ROOT], "missing.h")
        with self.assertRaisesRegex(ValueError, "exactly one --sysroot"):
            system_includes.sysroot(["-I/x"])
        failed = subprocess.CompletedProcess([], 1, b"", b"error")
        with patch.object(system_includes.subprocess, "run", return_value=failed):
            with self.assertRaisesRegex(ValueError, "search query failed"):
                system_includes.search_dirs("clang++", [])


if __name__ == "__main__":
    unittest.main()
