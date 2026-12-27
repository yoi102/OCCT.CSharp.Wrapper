"""Synthetic binary export attribution cases; no native images are loaded."""
from pathlib import Path
import struct
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "generator"))
from occtwrap.binary import Binary
from occtwrap.native_symbols import elf, functions, macho, pe


def pe_image():
    data = bytearray(2048)
    data[:2] = b"MZ"
    struct.pack_into("<I", data, 0x3c, 128)
    data[128:132] = b"PE\0\0"
    struct.pack_into("<HHIIIHH", data, 132, 0x8664, 2, 0, 0, 0, 240, 0x2000)
    struct.pack_into("<H", data, 152, 0x20b)
    struct.pack_into("<I", data, 260, 16)
    struct.pack_into("<II", data, 264, 4096, 200)
    for index, (rva, raw, flags) in enumerate(((4096, 512, 0x40000040), (8192, 1024, 0x60000020))):
        struct.pack_into("<IIII", data, 400 + index * 40, 512, rva, 512, raw)
        struct.pack_into("<I", data, 428 + index * 40, flags)
    # Three entries: local code, a forwarder and a data address.
    struct.pack_into("<IIHHIIIIIII", data, 512, 0, 0, 0, 0, 0, 1, 3, 3, 4144, 4156, 4168)
    struct.pack_into("<III", data, 560, 8192, 4246, 4496)
    struct.pack_into("<HHH", data, 584, 0, 1, 2)
    cursor = 610
    for index, name in enumerate((b"CSharp_Call\0", b"CSharp_Forward\0", b"CSharp_Data\0")):
        struct.pack_into("<I", data, 572 + index * 4, 4096 + cursor - 512)
        data[cursor:cursor + len(name)] = name
        cursor += len(name)
    data[662:674] = b"foreign.Call"
    return data


def elf_image():
    data = bytearray(2048)
    data[:6] = b"\x7fELF\x02\x01"
    struct.pack_into("<HH", data, 16, 3, 62)
    struct.pack_into("<QQ", data, 32, 64, 1024)
    struct.pack_into("<HHHH", data, 54, 56, 2, 64, 4)
    struct.pack_into("<IIQQQQQQ", data, 64, 1, 0, 0, 4096, 0, len(data), len(data), 8)
    struct.pack_into("<IIQQQQQQ", data, 120, 2, 0, 256, 4352, 0, 48, 48, 8)
    strings = b"\0CSharp_Call\0Undefined\0Hidden\0Data\0"
    data[512:512 + len(strings)] = strings
    for index, item in enumerate(((5, 4608), (10, len(strings)), (0, 0))):
        struct.pack_into("<qQ", data, 256 + 16 * index, *item)
    sections = ((0, 11, 0, 4736, 640, 120, 2, 0, 8, 24),
                (0, 3, 0, 4608, 512, len(strings), 0, 0, 1, 0),
                (0, 1, 6, 4996, 900, 100, 0, 0, 16, 0))
    for index, values in enumerate(sections, 1):
        struct.pack_into("<IIQQQQIIQQ", data, 1024 + index * 64, *values)
    for index, values in enumerate(((1, 0x12, 0, 3, 5000, 1),
                                     (13, 0x12, 0, 0, 0, 0),
                                     (23, 0x12, 2, 3, 5001, 1),
                                     (30, 0x11, 0, 3, 5002, 1)), 1):
        struct.pack_into("<IBBHQQ", data, 640 + index * 24, *values)
    return data


def macho_image(flags=0, address=512):
    def uleb(value):
        result = bytearray()
        while value >= 128:
            result.append((value & 127) | 128)
            value >>= 7
        result.append(value)
        return result
    data = bytearray(2048)
    struct.pack_into("<IIIIIIII", data, 0, 0xfeedfacf, 0x100000c, 0, 6, 2, 168, 0, 0)
    struct.pack_into("<II16sQQQQIIII", data, 32, 0x19, 152, b"__TEXT", 0x100000000, 2048, 0, 2048, 7, 5, 1, 0)
    struct.pack_into("<16s16sQQIIIIIIII", data, 104, b"__text", b"__TEXT", 0x100000200, 64, 512, 4, 0, 0, 0x80000400, 0, 0, 0)
    edge = b"_CSharp_Call\0"
    root = bytearray([0, 1]) + edge + bytes([2 + len(edge) + 1])
    terminal = uleb(flags) + uleb(address)
    trie = root + uleb(len(terminal)) + terminal + b"\0"
    struct.pack_into("<IIII", data, 184, 0x80000033, 16, 1024, len(trie))
    data[1024:1024 + len(trie)] = trie
    return data


class NativeSymbols(unittest.TestCase):
    def test_pe_excludes_forwarders_and_non_executable_addresses(self):
        self.assertEqual({"CSharp_Call"}, pe(Binary(pe_image())))
        self.assertEqual({"CSharp_Call", "CSharp_Data"}, pe(Binary(pe_image()), include_data=True))
        data = pe_image()
        struct.pack_into("<H", data, 584, 9)
        with self.assertRaisesRegex(ValueError, "ordinal"):
            pe(Binary(data))

    def test_elf_requires_defined_visible_function_in_executable_section(self):
        self.assertEqual({"CSharp_Call"}, elf(Binary(elf_image())))
        data = elf_image()
        struct.pack_into("<Q", data, 40, 0)
        with self.assertRaisesRegex(ValueError, "section headers"):
            elf(Binary(data))

    def test_macho_regular_and_weak_code_exports_are_supported(self):
        for flags in (0, 4):
            self.assertEqual({"CSharp_Call"}, macho(Binary(macho_image(flags))))
        self.assertEqual(set(), macho(Binary(macho_image(address=256))))
        self.assertEqual(set(), macho(Binary(macho_image(flags=0x10))))
        data = macho_image()
        data[1039] = 0  # root edge points back to the root
        with self.assertRaisesRegex(ValueError, "Cyclic"):
            macho(Binary(data))

    def test_report_reads_actual_format_architecture_and_function_names(self):
        with tempfile.TemporaryDirectory() as directory:
            for name, data, expected_format, architecture in (("bridge.dll", pe_image(), "PE", "x64"),
                                                             ("libbridge.so", elf_image(), "ELF", "x64"),
                                                             ("libbridge.dylib", macho_image(), "Mach-O", "arm64")):
                path = Path(directory) / name
                path.write_bytes(data)
                report = functions(path)
                self.assertEqual(expected_format, report["format"])
                self.assertEqual(architecture, report["architecture"])
                self.assertEqual(["CSharp_Call"], report["functions"])
                self.assertEqual(64, len(report["sha256"]))


if __name__ == "__main__":
    unittest.main()
