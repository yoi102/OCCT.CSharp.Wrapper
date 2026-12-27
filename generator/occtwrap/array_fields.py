"""Recognize fixed array dimensions from Clang's canonical type spelling."""
import re


def fixed_array(spelling: str) -> tuple[str, list[int]] | None:
    match = re.fullmatch(r'(.+?)((?:\s*\[\s*\d+\s*\])+)', spelling.strip())
    if not match:
        return None
    element = match[1].strip()
    dimensions = [int(value) for value in re.findall(r'\[\s*(\d+)\s*\]', match[2])]
    if any(token in element for token in ('*', '&', '(', ')', '[', ']')):
        return None
    if any(value <= 0 or value > 2**63-1 for value in dimensions):
        return None
    return element, dimensions


def extent_name(field: str) -> str:
    return 'GetField_' + field + 'Extent'
