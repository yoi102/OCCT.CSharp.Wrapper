"""Match individually reviewed diagnostics without suppressing compiler output."""
from pathlib import Path
import re

from .model import read_json, sha256


def reviewed(location: str, code: str, message: str, config: dict, source: Path, install: Path) -> bool:
    match = re.fullmatch(r'(.+)\((\d+)\)', location)
    if not match:
        return False
    path, line = Path(match[1]).resolve(), int(match[2])
    rules = read_json(Path(__file__).resolve().parents[1]/'config/vector-native-diagnostics.json').get(config['rid'], [])
    for header in rules:
        permitted = {(source/header['header']).resolve(), (install/'include/opencascade'/header['header']).resolve()}
        if path not in permitted:
            continue
        if any(sha256(candidate) != header['header_sha256'] for candidate in permitted):
            raise ValueError('Reviewed vector native warning source changed: '+header['header'])
        dimension = header['header'].removeprefix('NCollection_Vec').removesuffix('.hxx')
        return any(rule['line'] == line and rule['code'] == code and rule['message'] == message
                   and any(f'NCollection_Vec{dimension}<{element}>' in config.get('concrete_template_types', [])
                           for element in rule['selected_elements'])
                   for rule in header['rules'])
    return False
