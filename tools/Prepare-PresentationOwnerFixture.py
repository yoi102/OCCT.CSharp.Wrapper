"""Export the qualified production owner traits for later native lifecycle tests.

This emits fixture input only. It does not compile or execute the fixture.
"""
from pathlib import Path
import argparse
import sys

workspace = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(workspace / 'generator'))
from occtwrap.model import read_json, write_json, sha256
from occtwrap.workspace_config import resolve_cache_root
from occtwrap.type_names import normalize_index_types
from occtwrap.style_values import qualify, native_traits, required_headers
from occtwrap.document_cursors import qualify as qualify_cursors
from occtwrap.owned_iterators import native_traits as cursor_traits, required_headers as cursor_headers

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--inputs', type=Path, required=True)
parser.add_argument('--output', type=Path, required=True)
args = parser.parse_args()
allowed = resolve_cache_root(workspace)
root = args.output.resolve()
if not workspace.is_relative_to(allowed) or not root.is_relative_to(allowed) or root == allowed:
    raise ValueError('Use an isolated configured cache source and output directory')
inputs = args.inputs.resolve(strict=True)
plan = read_json(inputs / 'binding-plan.json')
index = normalize_index_types(read_json(inputs / 'index.json'))
discovery, config = read_json(inputs / 'discovery.json'), read_json(inputs / 'config.json')
rows = qualify(index, discovery, config)
documents = qualify_cursors(index, discovery, config)
if rows != plan['retained_style_value_contracts'] or len(rows) != 4:
    raise ValueError('Fixture needs the unchanged complete production presentation contracts')
headers = sorted(required_headers(rows, [row['header'] for row in rows]))
headers = sorted(cursor_headers(documents, headers))
root.mkdir(parents=True, exist_ok=False)
header = root / 'OCCTPresentationOwnerFixtureTraits.hxx'
header.write_text('\n'.join(['#pragma once', '#include "OcafBindingOwners.hxx"',
    *['#include <' + name + '>' for name in headers], *cursor_traits(documents, headers),
    *native_traits(rows, headers, document_cursor_traits=bool(documents))]) + '\n', encoding='utf-8')
write_json(root / 'checks.json', {'status': 'prepared_not_compiled_or_executed',
    'source': str(workspace), 'inputs': str(inputs), 'contracts': len(rows),
    'header': {'path': str(header), 'sha256': sha256(header)},
    'native_compile': 'not_run', 'runtime': 'not_run'})
print(header)
