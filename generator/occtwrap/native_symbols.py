"""Read defined exported bridge functions without loading native code.

PE exports, ELF64 dynsym and thin Mach-O64 export tries are supported. Forwarded,
undefined, hidden, data and resolver symbols do not prove a compiled bridge body.
Unsupported/stripped metadata layouts fail explicitly instead of reporting zero.
"""
from __future__ import annotations

from pathlib import Path

from .binary import Binary, inspect


def functions(path: Path) -> dict:
    metadata = inspect(path)
    binary = Binary(path.read_bytes())
    reader = {"PE": pe, "ELF": elf, "Mach-O": macho}[metadata["format"]]
    return {"path": str(path), "sha256": metadata["sha256"], "format": metadata["format"],
            "architecture": metadata["architecture"], "functions": sorted(reader(binary))}


def pe(binary: Binary, *, include_data: bool = False) -> set[str]:
    base, = binary.unpack("<I", 0x3c)
    sections, = binary.unpack("<H", base + 6)
    optional_size, = binary.unpack("<H", base + 20)
    optional = base + 24
    magic, = binary.unpack("<H", optional)
    directory = optional + (112 if magic == 0x20b else 96)
    count, = binary.unpack("<I", directory - 4)
    if not count:
        raise ValueError("Bridge PE has no export directory.")
    export_rva, export_size = binary.unpack("<II", directory)
    if not export_rva or export_size < 40:
        raise ValueError("Bridge PE has no complete export table.")
    regions = []
    for index in range(sections):
        start = optional + optional_size + index * 40
        _, address, size, offset = binary.unpack("<IIII", start + 8)
        flags, = binary.unpack("<I", start + 36)
        regions.append((address, size, offset, bool(flags & 0x20000000)))

    def offset(address, length=1):
        for start, size, raw, _ in regions:
            if start <= address and address + length <= start + size:
                return raw + address - start
        raise ValueError("Export PE RVA is not file-backed.")

    values = binary.unpack("<IIHHIIIIIII", offset(export_rva, 40))
    function_count, name_count, addresses, names, ordinals = values[6:]
    address_offset = offset(addresses, function_count * 4)
    name_offset = offset(names, name_count * 4)
    ordinal_offset = offset(ordinals, name_count * 2)
    result = set()
    for index in range(name_count):
        name_rva, = binary.unpack("<I", name_offset + 4 * index)
        ordinal, = binary.unpack("<H", ordinal_offset + 2 * index)
        if ordinal >= function_count:
            raise ValueError("Invalid PE export ordinal.")
        address, = binary.unpack("<I", address_offset + ordinal * 4)
        if not address or export_rva <= address < export_rva + export_size:
            continue  # absent body or forwarded into another DLL
        if not any((include_data or executable) and start <= address < start + size for start, size, _, executable in regions):
            continue
        result.add(binary.string(offset(name_rva)))
    return result


def elf(binary: Binary) -> set[str]:
    section_offset, = binary.unpack("<Q", 40)
    stride, count = binary.unpack("<HH", 58)
    if not section_offset or stride < 64 or not count:
        raise ValueError("ELF bridge export inspection requires ordinary section headers and dynsym.")
    sections = [binary.unpack("<IIQQQQIIQQ", section_offset + index * stride) for index in range(count)]
    dynamic = [section for section in sections if section[1] == 11]
    if len(dynamic) != 1:
        raise ValueError("ELF bridge requires one dynamic symbol table.")
    symbols = dynamic[0]
    if symbols[9] != 24 or symbols[5] % 24 or symbols[6] >= count:
        raise ValueError("Invalid ELF dynamic symbol table layout.")
    strings = sections[symbols[6]]
    if strings[1] != 3:
        raise ValueError("ELF dynsym link is not a string table.")
    result = set()
    for position in range(symbols[4], symbols[4] + symbols[5], 24):
        name, info, other, section_index, value, _ = binary.unpack("<IBBHQQ", position)
        if info & 15 != 2 or info >> 4 not in (1, 2) or other & 3 not in (0, 3):
            continue  # Only defined global/weak STT_FUNC with default/protected visibility.
        if section_index == 0:
            continue
        if section_index >= count:
            raise ValueError("ELF function uses an unsupported special/extended section index.")
        section = sections[section_index]
        if not section[2] & 4 or not section[3] <= value < section[3] + section[5]:
            continue
        if not 0 < name < strings[5]:
            raise ValueError("Invalid ELF exported function name.")
        result.add(binary.string(strings[4] + name, strings[5] - name))
    return result


def macho(binary: Binary) -> set[str]:
    count, command_size = binary.unpack("<II", 16)
    cursor, trie, base = 32, None, None
    code = []
    for _ in range(count):
        command, size = binary.unpack("<II", cursor)
        if size < 8 or cursor + size > 32 + command_size:
            raise ValueError("Invalid Mach-O export load command.")
        if command == 0x19:  # LC_SEGMENT_64
            name, vmaddr, _, fileoff, filesize, _, _, nsects, _ = binary.unpack("<16sQQQQIIII", cursor + 8)
            if fileoff == 0 and filesize and name.rstrip(b"\0") == b"__TEXT":
                base = vmaddr
            if 72 + nsects * 80 > size:
                raise ValueError("Truncated Mach-O section list.")
            for index in range(nsects):
                section = cursor + 72 + index * 80
                address, length = binary.unpack("<QQ", section + 32)
                flags, = binary.unpack("<I", section + 64)
                if flags & (0x80000000 | 0x400):
                    code.append((address, address + length))
        elif command in (0x22, 0x80000022):  # LC_DYLD_INFO[_ONLY]
            if size < 48:
                raise ValueError("Truncated Mach-O dyld info.")
            candidate = binary.unpack("<II", cursor + 40)
            if candidate[1]:
                if trie and trie != candidate:
                    raise ValueError("Conflicting Mach-O export tries.")
                trie = candidate
        elif command == 0x80000033:  # LC_DYLD_EXPORTS_TRIE
            if size < 16:
                raise ValueError("Truncated Mach-O export command.")
            candidate = binary.unpack("<II", cursor + 8)
            if trie and trie != candidate:
                raise ValueError("Conflicting Mach-O export tries.")
            trie = candidate
        cursor += size
    if base is None or trie is None or not trie[1] or not code:
        raise ValueError("Mach-O bridge requires an export trie and instruction sections.")
    offset, length = trie
    if offset < 0 or offset + length > len(binary.data):
        raise ValueError("Mach-O export trie is outside the file.")
    data = binary.data[offset:offset + length]

    def uleb(position, limit):
        value = 0
        for shift in range(0, 70, 7):
            if position >= limit:
                raise ValueError("Truncated Mach-O export ULEB.")
            byte = data[position]
            position += 1
            if shift == 63 and byte > 1:
                raise ValueError("Oversized Mach-O export ULEB.")
            value |= (byte & 127) << shift
            if not byte & 128:
                return value, position
        raise ValueError("Invalid Mach-O export ULEB.")

    result, visited, pending = set(), set(), [(0, "")]
    while pending:
        position, prefix = pending.pop()
        if position in visited or position >= len(data):
            raise ValueError("Cyclic/shared or out-of-range Mach-O export trie node.")
        visited.add(position)
        terminal_size, cursor = uleb(position, len(data))
        end = cursor + terminal_size
        if end >= len(data):
            raise ValueError("Truncated Mach-O export terminal/children.")
        if terminal_size:
            flags, field = uleb(cursor, end)
            if flags & ~0x3f:
                raise ValueError("Unknown Mach-O export flags.")
            # Regular local definitions only: no reexport, TLS, absolute, stub,
            # resolver or static-resolver address may count as a bridge body.
            if flags & ~0x04 == 0:  # weak definition is allowed
                address, field = uleb(field, end)
                if field != end:
                    raise ValueError("Unexpected Mach-O export terminal payload.")
                if any(start <= base + address < stop for start, stop in code):
                    if not prefix.startswith("_"):
                        raise ValueError("Expected Mach-O C symbol underscore prefix.")
                    result.add(prefix[1:])
        children, = data[end:end + 1]
        cursor = end + 1
        for _ in range(children):
            terminator = data.find(b"\0", cursor)
            if terminator < 0 or terminator == cursor:
                raise ValueError("Invalid Mach-O export trie edge.")
            edge = data[cursor:terminator].decode("utf-8", errors="strict")
            child, cursor = uleb(terminator + 1, len(data))
            pending.append((child, prefix + edge))
    return result
