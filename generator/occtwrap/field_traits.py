"""Probe actual public-field read/copy and assignment expressions with Clang."""
from pathlib import Path
import subprocess

from .clang_index import context_batches, read_trait_values
from .header_context import ordered_headers
from .model import read_json, write_json
from .array_fields import fixed_array


def probe_fields(records: dict, clang: str, flags: list[str], output: Path, context=None,
                 flags_by_header: dict | None = None) -> dict:
    subjects = [{'owner': name, 'header': row['header'], 'field': item}
                for name, row in sorted(records.items()) if not row['template'] and (not row['nested'] or row.get('nested_public'))
                for item in row.get('field_declarations', [])]
    report = {'status': 'started', 'fields': [], 'failures': []}
    for number, (batch, chosen_flags) in enumerate(context_batches(subjects, flags, flags_by_header, size=48)):
        directory = output / 'field-traits' / str(number)
        directory.mkdir(parents=True, exist_ok=True)
        namespace = 'OCCTWrapperFieldTraits_' + str(number)
        lines = ['#include <type_traits>', '#include <utility>',
                 *[f'#include <{name}>' for name in ordered_headers(sorted({row['header'] for row in batch}), context or {})],
                 'namespace ' + namespace + ' {']
        for index, row in enumerate(batch):
            name = row['field']['name']
            array = fixed_array(row['field'].get('canonical_type') or row['field']['type'])
            suffix = '[0]' * len(array[1]) if array else ''
            row['array_extents'] = array[1] if array else None
            if array:
                array_type = f'std::remove_reference_t<decltype(std::declval<::{row["owner"]}&>().{name})>'
                lines.append(f'static_assert(std::rank_v<{array_type}> == {len(array[1])});')
                lines += [f'static_assert(std::extent_v<{array_type}, {axis}> == {extent}ULL);'
                          for axis, extent in enumerate(array[1])]
            lines += [
                f'template<class T> using Value_{index} = std::remove_cv_t<std::remove_reference_t<decltype(std::declval<T&>().{name}{suffix})>>;',
                f'template<class T, class = void> struct Read_{index} : std::false_type {{}};',
                f'template<class T> struct Read_{index}<T, std::void_t<decltype(Value_{index}<T>(std::declval<const T&>().{name}{suffix}))>> : std::true_type {{}};',
                f'template<class T, class = void> struct Write_{index} : std::false_type {{}};',
                f'template<class T> struct Write_{index}<T, std::void_t<decltype(std::declval<T&>().{name}{suffix} = std::declval<const Value_{index}<T>&>())>> : std::true_type {{}};',
            ]
        lines += ['enum Values {', *[f'{operation}_{index} = {trait}_{index}<::{row["owner"]}>::value,'
                   for index, row in enumerate(batch) for operation, trait in (('read', 'Read'), ('write', 'Write'))], '}; }']
        source, ast = directory / 'fields.cxx', directory / 'ast.json'
        source.write_text('\n'.join(lines) + '\n', encoding='utf-8')
        command = [clang, *chosen_flags, '-fsyntax-only', '-fno-color-diagnostics', '-Xclang', '-ast-dump=json',
                   '-Xclang', '-ast-dump-filter', '-Xclang', namespace, str(source)]
        with ast.open('wb') as stdout, (directory / 'diagnostics.log').open('wb') as stderr:
            result = subprocess.run(command, stdout=stdout, stderr=stderr, check=False)
        write_json(directory / 'command.json', {'command': command, 'exit_code': result.returncode,
                   'subjects': [row['owner'] + '::' + row['field']['name'] for row in batch]})
        if result.returncode:
            report['failures'].append({'batch': number, 'diagnostics': str(directory / 'diagnostics.log')})
            continue
        values = read_trait_values(read_json(ast), namespace)
        expected = {f'{operation}_{index}' for operation in ('read', 'write') for index in range(len(batch))}
        if set(values) != expected:
            raise ValueError('Clang field traits omitted expected evaluated expressions.')
        for index, row in enumerate(batch):
            item = row['field']
            item.update(readable=values[f'read_{index}'], writable=values[f'write_{index}'], array_extents=row['array_extents'])
            report['fields'].append({'identity': row['owner'] + '::' + item['name'],
                                     'readable': item['readable'], 'writable': item['writable'],
                                     'array_extents': item['array_extents'], 'access': 'element' if item['array_extents'] else 'whole_value'})
    report['status'] = 'failed' if report['failures'] else 'clang_field_expressions_observed_not_generated'
    write_json(output / 'field-traits.json', report)
    if report['failures']:
        raise RuntimeError('Clang field expression probes failed; see ' + str(output / 'field-traits.json'))
    return report
