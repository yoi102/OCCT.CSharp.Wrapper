"""Frozen OCCT replacements compiled from a disjoint source overlay.

Official sources stay pristine. Exact edits and a matching reviewable diff
produce translation units selected by a deferred CMake target hook. Input
identity and configuration do not establish compilation or runtime success.
"""
from pathlib import Path, PurePosixPath
import difflib
import json
import re

from .model import confined, read_json, write_json, sha256
from .provenance import fingerprint


def identity(workspace, config):
    manifest = config.get('occt_source_overrides')
    if not manifest:
        return None
    path = confined(workspace, manifest)
    value = read_json(path)
    if value.get('schema_version') != 1 or value.get('rid') != config['rid']:
        raise ValueError('OCCT source override schema/RID differs')
    rows, seen = value['replacements'], set()
    for row in rows:
        name = row['source']
        relative = PurePosixPath(name)
        if (relative.is_absolute() or relative.as_posix() != name or '..' in relative.parts
                or relative.suffix != '.cxx' or not name.startswith('src/')
                or not re.fullmatch(r'TK[A-Za-z0-9_]+', row['target']) or name in seen
                or not re.fullmatch(r'[a-z0-9-]+', row['id'])):
            raise ValueError('Invalid or duplicate OCCT source override target/path')
        seen.add(name)
        for key in ('payload', 'patch'):
            source = confined(workspace, row[key])
            if source.is_symlink() or sha256(source) != row[key+'_sha256']:
                raise ValueError('OCCT source override payload/diff changed')
    if not rows or len({row['id'] for row in rows}) != len(rows):
        raise ValueError('OCCT source override inventory is empty or ambiguous')
    return {'manifest': manifest, 'manifest_sha256': sha256(path),
            'fingerprint': fingerprint({'rid': config['rid'], 'replacements': rows}), 'replacements': rows}


def apply_edits(original, payload):
    result = original
    if not payload.get('edits'):
        raise ValueError('OCCT source override has no exact edits')
    for edit in payload['edits']:
        before, after = edit['before'].encode('utf-8'), edit['after'].encode('utf-8')
        if not before or before == after or result.count(before) != 1:
            raise ValueError('OCCT source override edit is missing or ambiguous')
        result = result.replace(before, after, 1)
    return result


def _quote(path):
    value = str(path).replace('\\', '/')
    if any(c in value for c in ('"', '$', ';', '\n', '\r', '|')):
        raise ValueError('OCCT source override path is not CMake-safe')
    return '"'+value+'"'


def prepare(workspace, config, source_root, output):
    contract = identity(workspace, config)
    if contract is None:
        return None
    source_root, output = source_root.resolve(strict=True), output.resolve()
    if output == source_root or output.is_relative_to(source_root) or source_root.is_relative_to(output):
        raise ValueError('OCCT source overlay must be disjoint from official sources')
    output.mkdir(parents=True, exist_ok=False)
    records = []
    for row in contract['replacements']:
        original = confined(source_root, row['source'])
        if original.is_symlink() or sha256(original) != row['source_sha256']:
            raise ValueError('Official OCCT translation unit changed before overlay')
        for header in row['headers']:
            if sha256(confined(source_root, header['path'])) != header['sha256']:
                raise ValueError('OCCT override declaration/storage header changed')
        before = original.read_bytes()
        after = apply_edits(before, read_json(confined(workspace, row['payload'])))
        diff = ''.join(difflib.unified_diff(before.decode('utf-8').splitlines(True), after.decode('utf-8').splitlines(True),
                                          fromfile='a/'+row['source'], tofile='b/'+row['source']))
        if diff.encode('utf-8') != confined(workspace, row['patch']).read_bytes():
            raise ValueError('Reviewed OCCT diff differs from exact source edits')
        replacement = output/row['source']
        replacement.parent.mkdir(parents=True, exist_ok=True)
        replacement.write_bytes(after)
        if sha256(replacement) != row['result_sha256'] or sha256(original) != row['source_sha256']:
            raise ValueError('OCCT overlay result or official source identity differs')
        records.append({**row, 'original':str(original), 'replacement':str(replacement)})
    hook, receipt = output/'targets.cmake', output/'application.txt'
    lines = ['include_guard(GLOBAL)', 'function(_occt_wrapper_apply_source_overrides)',
             '  file(WRITE '+_quote(receipt)+' "")']
    for row in records:
        target, original, replacement = row['target'], _quote(row['original']), _quote(row['replacement'])
        lines += [f'  if(TARGET {target})', f'    get_target_property(_ocw_sources {target} SOURCES)',
                  f'    get_target_property(_ocw_directory {target} SOURCE_DIR)', '    set(_ocw_result)', '    set(_ocw_matches 0)',
                  '    foreach(_ocw_source IN LISTS _ocw_sources)',
                  '      cmake_path(ABSOLUTE_PATH _ocw_source BASE_DIRECTORY "${_ocw_directory}" NORMALIZE OUTPUT_VARIABLE _ocw_absolute)',
                  f'      if(_ocw_absolute STREQUAL {original})', f'        list(APPEND _ocw_result {replacement})',
                  '        math(EXPR _ocw_matches "${_ocw_matches}+1")', '      else()',
                  '        list(APPEND _ocw_result "${_ocw_source}")', '      endif()', '    endforeach()',
                  '    if(NOT _ocw_matches EQUAL 1)',
                  f'      message(FATAL_ERROR "OCCT source override {row["id"]}: expected exactly one original source")',
                  '    endif()', f'    set_property(TARGET {target} PROPERTY SOURCES "${{_ocw_result}}")',
                  '    file(APPEND '+_quote(receipt)+' '+json.dumps(row['id']+'=1\n')+')', '  else()',
                  '    file(APPEND '+_quote(receipt)+' '+json.dumps(row['id']+'=0\n')+')', '  endif()']
    lines += ['endfunction()', 'cmake_language(DEFER CALL _occt_wrapper_apply_source_overrides)', '']
    hook.write_text('\n'.join(lines), encoding='utf-8')
    result = {**contract, 'status':'prepared_not_configured_or_compiled', 'records':records,
              'hook':str(hook), 'hook_sha256':sha256(hook), 'receipt':str(receipt)}
    write_json(output/'source-overrides.json', result)
    return result


def verify_application(prepared, config):
    if prepared is None:
        return None
    if sha256(Path(prepared['hook'])) != prepared['hook_sha256']:
        raise ValueError('OCCT source replacement hook changed')
    selected = {name for module in config['modules'] for name in module['toolkits']}
    lines = Path(prepared['receipt']).read_text(encoding='utf-8').splitlines()
    if len(lines) != len(prepared['records']) or len(set(lines)) != len(lines):
        raise ValueError('OCCT source replacement receipt is incomplete or ambiguous')
    for row in prepared['records']:
        if (row['id']+'=1') not in lines and not (row['target'] not in selected and row['id']+'=0' in lines):
            raise ValueError('Required OCCT source replacement was not selected')
        if (sha256(Path(row['original'])) != row['source_sha256']
                or sha256(Path(row['replacement'])) != row['result_sha256']):
            raise ValueError('OCCT original/replacement changed after configuration')
    return {'status':'configured_sources_verified_not_runtime_tested', 'fingerprint':prepared['fingerprint'],
            'receipt_sha256':sha256(Path(prepared['receipt'])), 'applied':lines}


def require_sdk_identity(manifest, expected):
    if manifest.get('source_override_fingerprint') != expected:
        raise ValueError('Reused OCCT SDK source override identity differs; rebuild the upstream SDK')
