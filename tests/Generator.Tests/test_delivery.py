"""Delivery source fixtures. These tests have not been executed for production."""
from pathlib import Path
import struct
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "generator"))
from occtwrap.binary import inspect, dependency_closure
from occtwrap.delivery import compare_generated
from occtwrap.provenance import inventory, sdk_inventory, source_inventory, version_query_succeeded
from occtwrap.packaging import toolkit_asset


def pe_image(machine=0x8664, dependency="KERNEL32.dll", delay=False):
    data = bytearray(1024)
    data[:2] = b"MZ"
    struct.pack_into("<I", data, 0x3C, 128)
    data[128:132] = b"PE\0\0"
    struct.pack_into("<HHIIIHH", data, 132, machine, 1, 0, 0, 0, 240, 0x2000)
    optional = 152
    struct.pack_into("<H", data, optional, 0x20B)
    struct.pack_into("<I", data, optional + 108, 16)
    struct.pack_into("<IIII", data, optional + 240 + 8, 512, 4096, 512, 512)
    if dependency:
        index, stride = (13, 32) if delay else (1, 20)
        struct.pack_into("<II", data, optional + 112 + index * 8, 4096, stride * 2)
        if delay:
            struct.pack_into("<II", data, 512, 1, 4224)
        else:
            struct.pack_into("<I", data, 524, 4224)
        name = dependency.encode("ascii") + b"\0"
        data[640:640 + len(name)] = name
    return data


def elf_image(dependency="libc.so.6", rpath="$ORIGIN", machine=62):
    data = bytearray(1024)
    data[:6] = b"\x7fELF\x02\x01"
    struct.pack_into("<HH", data, 16, 3, machine)
    struct.pack_into("<Q", data, 32, 64)
    struct.pack_into("<HH", data, 54, 56, 2)
    struct.pack_into("<IIQQQQQQ", data, 64, 1, 0, 0, 4096, 0, len(data), len(data), 8)
    struct.pack_into("<IIQQQQQQ", data, 120, 2, 0, 256, 4352, 0, 80, 80, 8)
    strings = b"\0" + dependency.encode() + b"\0" + rpath.encode() + b"\0"
    data[512:512 + len(strings)] = strings
    for index, item in enumerate(((5, 4608), (10, len(strings)), (1, 1), (29, len(dependency) + 2), (0, 0))):
        struct.pack_into("<qQ", data, 256 + 16 * index, *item)
    return data


class DeliveryFixtures(unittest.TestCase):
    def test_reviewed_windows_component_names_do_not_create_a_general_loader_fallback(self):
        with tempfile.TemporaryDirectory() as root:
            path=Path(root)/'bridge.dll'
            assets={'Foundation':[{'source':str(path),'kind':'bridge'}]}
            modules=[{'name':'Foundation','depends_on':[]}]
            for name in ('OPENGL32.dll','d3d9.dll','NETAPI32.dll','USERENV.dll','msvcrt.dll',
                         'COMCTL32.dll','IMM32.dll','d3d11.dll','dxgi.dll','dbghelp.dll'):
                path.write_bytes(pe_image(dependency=name))
                report=dependency_closure(assets,modules,'win-x64')
                self.assertEqual('os',report['edges'][0]['category'])
            for name in ('occt-opengl32.dll','d3d9-helper.dll'):
                path.write_bytes(pe_image(dependency=name))
                with self.assertRaisesRegex(ValueError,'Unowned native dependency'):
                    dependency_closure(assets,modules,'win-x64')

    def test_executable_image_is_explicit_and_its_imports_are_checked(self):
        with tempfile.TemporaryDirectory() as root:
            root = Path(root)
            path = root / 'DRAWEXE.exe'
            image = pe_image(dependency='TKDraw.dll')
            struct.pack_into('<H', image, 150, 0x0002)
            path.write_bytes(image)
            with self.assertRaisesRegex(ValueError, 'must be a DLL'):
                inspect(path)
            self.assertEqual(['TKDraw.dll'], inspect(path, 'executable')['dependencies'])
            assets = {'Draw': [{'source': str(path), 'kind': 'executable'}]}
            modules = [{'name': 'Draw', 'depends_on': []}]
            with self.assertRaisesRegex(ValueError, 'Unowned native dependency'):
                dependency_closure(assets, modules, 'win-x64')
            dll = root / 'TKDraw.dll'
            dll.write_bytes(pe_image())
            assets['Draw'].append({'source': str(dll), 'kind': 'toolkit'})
            report = dependency_closure(assets, modules, 'win-x64')
            self.assertIn({'from': 'DRAWEXE.exe', 'to': 'TKDraw.dll', 'category': 'packaged'}, report['edges'])
            with self.assertRaisesRegex(ValueError, 'executable image'):
                inspect(dll, 'executable')

    def test_executable_asset_uses_real_exe_path_and_no_untested_platform_fallback(self):
        path, kind = toolkit_asset(Path('install'), 'DRAWEXE', 'executable', 'win-x64')
        self.assertEqual(Path('install/bin/DRAWEXE.exe'), path)
        self.assertEqual('executable', kind)
        self.assertEqual((Path('install/bin/DRAWEXE'), 'executable'),
                         toolkit_asset(Path('install'), 'DRAWEXE', 'executable', 'linux-x64'))
        with self.assertRaisesRegex(ValueError, 'linux-x64 only'):
            toolkit_asset(Path('install'), 'DRAWEXE', 'executable', 'osx-arm64')

    def test_msvc_help_exit_does_not_hide_build_or_query_failures(self):
        banner = "Microsoft (R) Incremental Linker Version 14.44.35229.0\nusage: LINK [options]"
        self.assertTrue(version_query_succeeded("linker", Path("link.exe"), ["/?"], 1100, banner))
        for name, path, args, code, output in (
            ("linker", "link.exe", ["input.obj"], 1100, banner),
            ("linker", "link.exe", ["/?"], 1, banner),
            ("linker", "link.exe", ["/?"], 1100, banner + "\nfatal error LNK1104"),
            ("linker", "other.exe", ["/?"], 1100, banner),
            ("clang", "link.exe", ["/?"], 1100, banner),
            ("linker", "link.exe", ["/?"], 1100, "missing file"),
            ("linker", "link.exe", ["/?"], 0, ""),
        ):
            with self.subTest(name=name, path=path, args=args, code=code, output=output):
                self.assertFalse(version_query_succeeded(name, Path(path), args, code, output))

    def test_pe_normal_and_delay_imports_are_both_dependencies(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "bridge.dll"
            for delay in (False, True):
                path.write_bytes(pe_image(delay=delay))
                result = inspect(path)
                self.assertEqual("x64", result["architecture"])
                self.assertEqual(["KERNEL32.dll"], result["dependencies"])

    def test_actual_wrong_architecture_fails_even_with_correct_filename(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "bridge.dll"
            path.write_bytes(pe_image(machine=0xAA64))
            with self.assertRaisesRegex(ValueError, "architecture"):
                dependency_closure({"Foundation": [{"source": str(path), "kind": "bridge"}]},
                                   [{"name": "Foundation", "depends_on": []}], "win-x64")

    def test_unowned_third_party_is_not_resolved_through_the_host_path(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "bridge.dll"
            path.write_bytes(pe_image(dependency="unowned-third-party.dll"))
            with self.assertRaisesRegex(ValueError, "Unowned"):
                dependency_closure({"Foundation": [{"source": str(path), "kind": "bridge"}]},
                                   [{"name": "Foundation", "depends_on": []}], "win-x64")

    def test_legacy_windows_socket_import_is_an_explicit_os_dependency(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "TKernel.dll"
            path.write_bytes(pe_image(dependency="WSOCK32.dll"))
            result = dependency_closure({"Foundation": [{"source": str(path), "kind": "toolkit"}]},
                                        [{"name": "Foundation", "depends_on": []}], "win-x64")
            self.assertEqual([{"from": "TKernel.dll", "to": "WSOCK32.dll", "category": "os"}], result["edges"])

    def test_native_dependency_must_also_exist_in_package_graph(self):
        with tempfile.TemporaryDirectory() as root:
            first, second = Path(root) / "first.dll", Path(root) / "second.dll"
            first.write_bytes(pe_image(dependency="second.dll"))
            second.write_bytes(pe_image())
            assets = {"First": [{"source": str(first), "kind": "bridge"}], "Second": [{"source": str(second), "kind": "toolkit"}]}
            with self.assertRaisesRegex(ValueError, "Package graph omits"):
                dependency_closure(assets, [{"name": "First", "depends_on": []}, {"name": "Second", "depends_on": []}], "win-x64")
            result = dependency_closure(assets, [{"name": "First", "depends_on": ["Second"]}, {"name": "Second", "depends_on": []}], "win-x64")
            self.assertEqual("not_run", result["loaded_modules"])

    def test_elf_search_path_cannot_point_to_developer_install(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "libbridge.so"
            path.write_bytes(elf_image(rpath="/developer/occt/lib"))
            self.assertEqual(["libc.so.6"], inspect(path)["dependencies"])
            with self.assertRaisesRegex(ValueError, "Non-relocatable"):
                dependency_closure({"Foundation": [{"source": str(path), "kind": "bridge"}]},
                                   [{"name": "Foundation", "depends_on": []}], "linux-x64")

    def test_truncated_binary_and_universal_macho_are_rejected(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "broken"
            for image in (b"MZ", b"\xca\xfe\xba\xbe", b"\x7fELF\x02\x01"):
                path.write_bytes(image)
                with self.assertRaises(ValueError):
                    inspect(path)

    def test_sdk_bin_is_in_identity_but_authored_bin_is_excluded(self):
        with tempfile.TemporaryDirectory() as root:
            root = Path(root)
            (root / "managed/bin").mkdir(parents=True)
            binary = root / "managed/bin/tool.dll"
            binary.write_bytes(b"first")
            first = sdk_inventory(root)
            source = source_inventory(root)
            binary.write_bytes(b"second")
            self.assertNotEqual(first["fingerprint"], sdk_inventory(root)["fingerprint"])
            self.assertEqual(source, source_inventory(root))
            self.assertEqual(1, len(inventory(root)["files"]))

    def test_generation_comparison_keeps_changed_file_and_does_not_overwrite(self):
        with tempfile.TemporaryDirectory() as root:
            root = Path(root)
            left, right = root / "left", root / "right"
            for path in (left, right):
                path.mkdir()
                (path / "binding.cs").write_text("class Example {}", encoding="utf-8")
                (path / "binding.cxx").write_text("int result = 1;", encoding="utf-8")
            (right / "binding.cxx").write_text("int result = 2;", encoding="utf-8")
            self.assertFalse(compare_generated(left, right, root / "comparison"))
            self.assertTrue((root / "comparison/comparison.json").is_file())
            with self.assertRaises(FileExistsError):
                compare_generated(left, right, root / "comparison")


if __name__ == "__main__":
    unittest.main()
