"""D193 (FULL-05 #5): source-verified non-template instantiations of OCCT member function templates."""
from __future__ import annotations

from pathlib import Path

from .model import read_json, sha256
from .source import cmake_list


def qualify(index: dict, discovery: dict, config: dict) -> list[dict]:
    if not config.get('reviewed_member_templates'):
        return []
    manifest = read_json(Path(__file__).resolve().parents[1] / 'config/reviewed-member-templates.json')
    if manifest.get('schema_version') != 1:
        raise ValueError('Unsupported reviewed member template manifest.')
    records = {row['qualified_name']: row for row in index['records']}
    headers = {row['include']: row for row in discovery['headers']}
    qualified = []
    for entry in manifest.get('members', []):
        owner = entry['type']
        if owner not in records:
            continue
        record = records[owner]
        if record['module'] != entry['module']:
            raise ValueError(f"Reviewed member template owner module changed: {owner} ({record['module']})")
        for required in entry.get('required_records', ()):
            if required not in records:
                raise ValueError(f'Reviewed member template required record absent: {required}')
        templates = [m for m in record.get('methods', []) if m['signature'] == entry['template_signature']]
        if len(templates) != 1 or not templates[0].get('template') or templates[0].get('access', 'public') != 'public':
            raise ValueError('Reviewed member template declaration changed: ' + entry['template_signature'])
        if any(m['name'] == entry['managed_name'] and not m.get('template') for m in record.get('methods', [])):
            raise ValueError('Reviewed member template helper collides with non-template member: ' + entry['managed_name'])
        for source in entry['sources']:
            header = headers.get(source['header'])
            if not header or Path(source['file']).name != source['file']:
                raise ValueError('Reviewed member template source header absent: ' + source['header'])
            path = Path(header['path']).with_name(source['file'])
            if (path.is_symlink()
                    or source['file'] not in cmake_list(path.parent / 'FILES.cmake', 'OCCT_' + header['package'] + '_FILES')
                    or sha256(path) != source['sha256']):
                raise ValueError('Reviewed member template source changed: ' + source['file'])
        qualified.append({
            **entry,
            'original_slot_addition': 0,
            'verification': 'source_inputs_only',
        })
    return qualified


def extend(contracts: list[dict], record_name: str) -> list[str]:
    matched = [row for row in contracts if row['type'] == record_name]
    if not matched:
        return []
    lines = [f'%extend {record_name} {{']
    for row in matched:
        params = ', '.join(f"{p['type']} {p['name']}" for p in row['parameters'])
        lines.append(f"  {row['result']} {row['managed_name']}({params}) {{ {row['body']} }}")
    lines.append('}')
    return lines
