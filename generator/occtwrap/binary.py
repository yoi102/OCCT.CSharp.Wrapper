"""Read dynamic dependencies without loading or executing a native library.

Only PE, ELF64 little endian, and thin Mach-O64 little endian are supported.
Unsupported encodings fail closed; universal Mach-O needs separate RID slices.
"""
from __future__ import annotations

from pathlib import Path
import re
import struct

from .model import sha256


class Binary:
    def __init__(self, data: bytes):
        self.data = data

    def unpack(self, fmt: str, offset: int) -> tuple:
        size = struct.calcsize(fmt)
        if offset < 0 or offset + size > len(self.data):
            raise ValueError("Native image contains an out-of-bounds structure.")
        return struct.unpack_from(fmt, self.data, offset)

    def string(self, offset: int, limit: int | None = None) -> str:
        end = min(len(self.data), offset + limit) if limit is not None else len(self.data)
        if offset < 0 or offset >= end:
            raise ValueError("Native image contains an invalid string offset.")
        terminator = self.data.find(b"\0", offset, end)
        if terminator < 0:
            raise ValueError("Native image contains an unterminated string.")
        return self.data[offset:terminator].decode("utf-8", errors="strict")


def inspect(path: Path, image_kind: str = 'library') -> dict:
    if image_kind not in ('library', 'executable'):
        raise ValueError('Unknown native image kind: ' + image_kind)
    binary = Binary(path.read_bytes())
    if binary.data.startswith(b"MZ"):
        result = pe(binary, image_kind)
    elif binary.data.startswith(b"\x7fELF"):
        result = elf(binary, image_kind)
    elif image_kind == 'executable':
        raise ValueError('Executable inspection supports PE and ELF images only.')
    elif binary.data.startswith(b"\xcf\xfa\xed\xfe"):
        result = macho(binary)
    else:
        raise ValueError("Unsupported native image (including universal Mach-O): " + str(path))
    return {"file": path.name, "sha256": sha256(path), **result}


def pe(binary: Binary, image_kind: str = 'library') -> dict:
    base, = binary.unpack("<I", 0x3C)
    if binary.unpack("<4s", base)[0] != b"PE\0\0":
        raise ValueError("Invalid PE signature.")
    machine, sections, _, _, _, optional_size, characteristics = binary.unpack("<HHIIIHH", base + 4)
    if image_kind == 'library' and not characteristics & 0x2000:
        raise ValueError("Packaged PE native asset must be a DLL.")
    if image_kind == 'executable' and (characteristics & 0x2000 or not characteristics & 0x0002):
        raise ValueError('Packaged PE executable must be an executable image, not a DLL.')
    optional = base + 24
    magic, = binary.unpack("<H", optional)
    if magic not in (0x10B, 0x20B):
        raise ValueError("Unknown PE optional header.")
    directory_start = optional + (112 if magic == 0x20B else 96)
    count, = binary.unpack("<I", directory_start - 4)
    if directory_start + min(count, 16) * 8 > optional + optional_size:
        raise ValueError("Truncated PE data directories.")
    regions = []
    for index in range(sections):
        section = optional + optional_size + index * 40
        virtual_size, rva, raw_size, raw = binary.unpack("<IIII", section + 8)
        regions.append((rva, raw_size, raw))

    def offset(rva: int) -> int:
        for address, length, raw in regions:
            if address <= rva < address + length:
                return raw + rva - address
        raise ValueError(f"PE RVA is not backed by file data: {rva:x}")

    dependencies = set()
    for index, stride, name_index in ((1, 20, 3), (13, 32, 1)):
        if count <= index:
            continue
        rva, size = binary.unpack("<II", directory_start + index * 8)
        if not rva:
            continue
        terminated = False
        for position in range(0, size, stride):
            fields = binary.unpack("<" + "I" * (stride // 4), offset(rva + position))
            if not any(fields):
                terminated = True
                break
            if index == 13 and fields[0] != 1:
                raise ValueError("Legacy VA-based PE delay imports require an explicit scanner extension.")
            dependencies.add(binary.string(offset(fields[name_index])))
        if not terminated:
            raise ValueError("PE import descriptors are not terminated.")
    architecture = {0x8664: "x64", 0xAA64: "arm64", 0x14C: "x86"}.get(machine)
    if not architecture:
        raise ValueError(f"Unknown PE machine {machine:x}.")
    return {"format": "PE", "architecture": architecture, "dependencies": sorted(dependencies), "rpaths": [], "soname": None}


def elf(binary: Binary, image_kind: str = 'library') -> dict:
    if binary.data[4:6] != b"\x02\x01":
        raise ValueError("Only little-endian ELF64 is supported.")
    kind, machine = binary.unpack("<HH", 16)
    # Libraries are ET_DYN; executables are ET_EXEC or position-independent ET_DYN.
    if kind != 3 and not (image_kind == 'executable' and kind == 2):
        raise ValueError("Native ELF asset must have ET_DYN type.")
    program_offset, = binary.unpack("<Q", 32)
    program_size, count = binary.unpack("<HH", 54)
    if program_size < 56 or count == 0xFFFF:
        raise ValueError("Unsupported ELF program header layout.")
    loads, dynamic, interpreter = [], None, None
    for index in range(count):
        values = binary.unpack("<IIQQQQQQ", program_offset + index * program_size)
        kind, _, offset, virtual, _, file_size, _, _ = values
        if kind == 1:
            loads.append((virtual, file_size, offset))
        elif kind == 2:
            dynamic = (offset, file_size)
        elif kind == 3:
            interpreter = binary.string(offset, file_size)
    if image_kind == 'executable' and interpreter is None:
        raise ValueError("Packaged ELF executable must be dynamically linked with a program interpreter.")
    if dynamic is None:
        raise ValueError("ELF library has no dynamic section.")
    tags = []
    for position in range(dynamic[0], dynamic[0] + dynamic[1], 16):
        tag, value = binary.unpack("<qQ", position)
        if tag == 0:
            break
        tags.append((tag, value))
    else:
        raise ValueError("ELF dynamic section is not terminated.")
    table_address = next((value for tag, value in tags if tag == 5), None)
    table_size = next((value for tag, value in tags if tag == 10), None)
    if table_address is None or table_size is None:
        raise ValueError("Missing ELF dynamic string table.")
    table = next((offset + table_address - virtual for virtual, size, offset in loads
                  if virtual <= table_address and table_address + table_size <= virtual + size), None)
    if table is None:
        raise ValueError("ELF string table is not file-backed.")

    def string(value: int) -> str:
        return binary.string(table + value, table_size - value)

    architecture = {62: "x64", 183: "arm64"}.get(machine)
    if architecture is None:
        raise ValueError("Unsupported ELF machine.")
    return {"format": "ELF", "architecture": architecture,
            "dependencies": sorted({string(value) for tag, value in tags if tag == 1}),
            "rpaths": [entry for tag, value in tags if tag in (15, 29) for entry in string(value).split(":")],
            "soname": next((string(value) for tag, value in tags if tag == 14), None),
            "interpreter": interpreter}


def macho(binary: Binary) -> dict:
    _, cpu, _, filetype, count, command_size, _, _ = binary.unpack("<IIIIIIII", 0)
    if filetype != 6:
        raise ValueError("Native Mach-O asset must be MH_DYLIB.")
    architecture = {0x1000007: "x64", 0x100000C: "arm64"}.get(cpu)
    if architecture is None:
        raise ValueError("Unsupported Mach-O CPU.")
    cursor, dependencies, rpaths, soname = 32, [], [], None
    for _ in range(count):
        command, size = binary.unpack("<II", cursor)
        if size < 8 or cursor + size > 32 + command_size or cursor + size > len(binary.data):
            raise ValueError("Invalid Mach-O load command.")
        if command in (0xC, 0xD, 0x80000018, 0x8000001F, 0x20, 0x80000023, 0x8000001C):
            relative, = binary.unpack("<I", cursor + 8)
            if relative < 12 or relative >= size:
                raise ValueError("Invalid Mach-O load name.")
            name = binary.string(cursor + relative, size - relative)
            if command == 0xD:
                soname = name
            elif command == 0x8000001C:
                rpaths.append(name)
            else:
                dependencies.append(name)
        cursor += size
    if cursor != 32 + command_size:
        raise ValueError("Mach-O command sizes do not match header.")
    return {"format": "Mach-O", "architecture": architecture, "dependencies": sorted(set(dependencies)), "rpaths": rpaths, "soname": soname}


WINDOWS_SYSTEM = {"kernel32.dll", "advapi32.dll", "user32.dll", "gdi32.dll", "winspool.drv", "shell32.dll", "ole32.dll", "oleaut32.dll", "uuid.dll", "comdlg32.dll", "ws2_32.dll", "wsock32.dll", "psapi.dll", "ntdll.dll", "bcrypt.dll", "secur32.dll", "version.dll", "winmm.dll", "shlwapi.dll", "ucrtbase.dll"}
# Actual p17 upstream/third-party imports, verified against Windows System32
# component metadata. Keep exact names; unknown DLLs never fall back to PATH.
WINDOWS_SYSTEM |= {"opengl32.dll", "d3d9.dll", "netapi32.dll", "userenv.dll", "msvcrt.dll",
                   "comctl32.dll", "imm32.dll", "d3d11.dll", "dxgi.dll", "dbghelp.dll"}
WINDOWS_CRT = {"msvcp140.dll", "msvcp140_1.dll", "msvcp140_2.dll", "msvcp140_atomic_wait.dll", "msvcp140_codecvt_ids.dll", "vcruntime140.dll", "vcruntime140_1.dll", "concrt140.dll"}
LINUX_SYSTEM = {"libc.so.6", "libm.so.6", "libdl.so.2", "libpthread.so.0", "librt.so.1", "libstdc++.so.6", "libgcc_s.so.1", "ld-linux-x86-64.so.2", "ld-linux-aarch64.so.1"}
# Desktop OS libraries imported by the linux-x64 OCCT, Tcl/Tk and VTK builds. They
# come from the distribution, never from the package; exact names only.
LINUX_DESKTOP = {"libz.so.1": "zlib", "libX11.so.6": "X11 client library (libX11)", "libXext.so.6": "X11 client library (libXext)",
                 "libXi.so.6": "X11 client library (libXi)", "libXmu.so.6": "X11 client library (libXmu)",
                 "libGL.so.1": "OpenGL (GLVND libGL)", "libGLX.so.0": "OpenGL (GLVND libGLX)",
                 "libOpenGL.so.0": "OpenGL (GLVND libOpenGL)", "libEGL.so.1": "EGL (GLVND libEGL)",
                 "libfontconfig.so.1": "fontconfig", "libexpat.so.1": "expat (XML parser used by OCCT TKService and fontconfig)"}


def dependency_closure(assets: dict[str, list[dict]], modules: list[dict], rid: str) -> dict:
    windows = rid.startswith("win-")
    expected_format = "PE" if windows else "Mach-O" if rid.startswith("osx-") else "ELF"
    expected_architecture = rid.split("-")[1]
    key = str.casefold if windows else str
    graph = {module["name"]: set(module["depends_on"]) for module in modules}
    rows, by_file = [], {}
    for owner, items in assets.items():
        for item in items:
            if item["kind"] not in ("toolkit", "bridge", "third_party", "executable"):
                continue
            row = {"owner": owner, **inspect(Path(item["source"]), 'executable' if item['kind'] == 'executable' else 'library')}
            if row["format"] != expected_format or row["architecture"] != expected_architecture:
                raise ValueError(f"Actual binary architecture/format differs from {rid}: {row['file']}")
            if key(row["file"]) in by_file:
                raise ValueError("Duplicate native file: " + row["file"])
            by_file[key(row["file"])] = row
            rows.append(row)

    def reachable(source: str) -> set[str]:
        visited, pending = {source}, [source]
        while pending:
            for target in graph[pending.pop()]:
                if target not in visited:
                    visited.add(target)
                    pending.append(target)
        return visited

    prerequisites = set()
    edges = []
    for row in rows:
        if expected_format == "ELF" and (set(row["rpaths"]) - {"$ORIGIN"}):
            raise ValueError("Non-relocatable ELF search paths: " + row["file"])
        if expected_format == "Mach-O":
            if set(row["rpaths"]) - {"@loader_path"}:
                raise ValueError("Non-relocatable Mach-O search paths: " + row["file"])
            if not row["soname"] or not row["soname"].startswith("@rpath/"):
                raise ValueError("Packaged Mach-O install name must use @rpath: " + row["file"])
        for dependency in row["dependencies"]:
            basename = dependency.rsplit("/", 1)[-1]
            target = by_file.get(key(basename))
            if target:
                if target["owner"] not in reachable(row["owner"]):
                    raise ValueError(f"Package graph omits native dependency: {row['file']} -> {dependency}")
                if expected_format == "ELF" and ("/" in dependency or "$ORIGIN" not in row["rpaths"]):
                    raise ValueError("ELF packaged dependency requires a local SONAME and $ORIGIN: " + dependency)
                if expected_format == "Mach-O":
                    if dependency not in ("@rpath/" + basename, "@loader_path/" + basename):
                        raise ValueError("Absolute/development Mach-O dependency: " + dependency)
                    if dependency.startswith("@rpath/") and "@loader_path" not in row["rpaths"]:
                        raise ValueError("Mach-O @rpath dependency lacks @loader_path RPATH.")
                category = "packaged"
            elif windows and key(dependency) in WINDOWS_CRT:
                prerequisites.add("Microsoft Visual C++ v14 Release runtime, matching RID and toolset or compatible newer version")
                category = "external_prerequisite"
            elif windows and (key(dependency) in WINDOWS_SYSTEM or re.fullmatch(r"(?:api|ext)-ms-[a-z0-9-]+\.dll", key(dependency))):
                category = "os"
            elif expected_format == "ELF" and dependency in LINUX_SYSTEM:
                category = "os_baseline_requires_runtime_validation"
            elif expected_format == "ELF" and dependency in LINUX_DESKTOP:
                prerequisites.add("Linux desktop library: " + LINUX_DESKTOP[dependency])
                category = "external_prerequisite"
            elif expected_format == "Mach-O" and dependency.startswith(("/usr/lib/", "/System/Library/Frameworks/")):
                category = "os"
            else:
                raise ValueError(f"Unowned native dependency: {row['file']} -> {dependency}. Declare/package it with its license or document an explicit system prerequisite.")
            edges.append({"from": row["file"], "to": dependency, "category": category})
    return {"schema_version": 1, "status": "static_dependency_closure_checked", "rid": rid, "files": rows, "edges": edges,
            "external_prerequisites": sorted(prerequisites), "loaded_modules": "not_run", "minimum_os_and_symbol_versions": "not_validated"}
