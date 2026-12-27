"""Classify the bindings of a consumer matrix that have no runtime evidence.

Reads the framework-dependent scenario of a finished consumer matrix: runtime-members.json (bindings not_observed),
the construct-dispose sweep's bindings-not-completed.tsv (the best outcome of every binding that no child traced, with
the target that gave it), sweep.jsonl (that target's exception) and sweep.json (types without an object). The binding plan
names each binding's type and signature; the OCCT source names the OCCT exception class that throws each message.

Each binding gets one disposition (the first that applies):
  platform_window_system   a window class of another platform (Cocoa_, Xw_ on Windows; Cocoa_, WNT_, D3DHost_ on Linux)
  no_object                no target: the sweep made no object of its type
  not_targeted             no target although its type has an object (an argument the sweep cannot make)
  wrapper_refused_input    the wrapper refused an argument or receiver before OCCT ran (null handle, manual lifetime)
  occt_not_implemented     OCCT threw Standard_NotImplemented (or said it is not implemented) for that message
  occt_always_throws       OCCT threw, and the function that objects of this class run always throws, whatever the input is, as that of
                           every derived class does (occtwrap/occt_throws.py)
  occt_assert              an OCCT assertion failed
  receiver_not_made        the receiver could not be made (its own construction threw)
  occt_exception           OCCT threw another exception with the synthesized inputs (detail: OCCT class and message)
  process_ended, hung, memory_limit, not_run   the target's process ended, it was stopped, or it did not run
Where the class's own function always throws but that of a derived class does not, other_receivers names those classes.
With --excluded-apis, a binding without an object gets the generator's reasons for the native constructors it left out (constructors_left_out).
Its account is then closed by its disposition (platform_window_system, occt_not_implemented, occt_always_throws), closed by a reviewed rule
(uncompleted-bindings-reviewed.json: category and reason), or open: nothing explains it yet but the state of the objects that it got.
This is an account of what has not run, not evidence: it changes no runtime count.
"""
import argparse
import collections
import gzip
import hashlib
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'generator'))
from occtwrap.occt_throws import Source
from occtwrap.uncompleted import Reviews, bare, constructor_reasons

WRAPPER_MESSAGES = (
    'Null OCCT Handle', 'Manual lifetime requires the sole native reference', 'Manual lifetime receiver type mismatch',
    'Manual lifetime transfer requires its exact dynamic type', 'Returned object is not managed by a Handle',
    'The native object already belongs to another native object.', 'Native UTF-8 strings cannot contain embedded NUL characters.',
    'Fixed array length must be',
)
WINDOW_PREFIXES = {'win-x64': ('Cocoa_', 'Xw_'), 'linux-x64': ('Cocoa_', 'WNT_', 'D3DHost_')}
THROW = re.compile(r'(?:throw\s+(Standard_\w+|\w+_\w+)\s*\(|(Standard_\w+)::Raise\s*\(|(Standard_\w+)_Raise_if\s*\([^,;]*,)\s*"((?:[^"\\]|\\.)*)"')


def sha256(path):
    digest = hashlib.sha256()
    with open(path, 'rb') as stream:
        for block in iter(lambda: stream.read(1 << 20), b''):
            digest.update(block)
    return digest.hexdigest()


def occt_messages(source):
    """OCCT exception classes by the literal message they are thrown with."""
    found = collections.defaultdict(set)
    for path in Path(source).rglob('*'):
        if path.suffix not in ('.cxx', '.hxx', '.lxx', '.gxx', '.pxx') or not path.is_file():
            continue
        text = path.read_text(encoding='utf-8', errors='replace')
        for match in THROW.finditer(text):
            found[match.group(4)].add(match.group(1) or match.group(2) or match.group(3))
    return found


def plan_index(path):
    plan = json.load(open(path, encoding='utf-8'))
    index = {}

    def walk(node):
        if isinstance(node, dict):
            if isinstance(node.get('variants'), list) and 'signature' in node:
                for variant in node['variants']:
                    if isinstance(variant, dict) and 'binding_id' in variant:
                        index[variant['binding_id']] = (node.get('type'), node.get('signature'), node.get('kind'))
            for value in node.values():
                if isinstance(value, (dict, list)):
                    walk(value)
        elif isinstance(node, list):
            for value in node:
                walk(value)

    walk(plan)
    return index


def main():
    parser = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    parser.add_argument('--matrix', required=True, help='consumer-matrix directory of a finished matrix')
    parser.add_argument('--binding-plan', required=True)
    parser.add_argument('--occt-source', required=True, help='the OCCT src directory the packages were built from')
    parser.add_argument('--excluded-apis', help='excluded-apis.json of the production run')
    parser.add_argument('--reviewed', default=str(Path(__file__).with_name('uncompleted-bindings-reviewed.json')))
    parser.add_argument('--output', required=True, help='new report (.json or .json.gz)')
    arguments = parser.parse_args()
    matrix = Path(arguments.matrix)
    output = Path(arguments.output)
    if output.exists():
        raise SystemExit('Use a new report path.')
    evidence = matrix / 'framework-dependent.member-evidence' / 'runtime-members.json'
    sweep_dir = matrix / 'framework-dependent.work' / 'construct-dispose-sweep'
    rid = json.load(open(matrix / 'build-evidence' / 'production-build.json', encoding='utf-8'))['rid']
    members = json.load(open(evidence, encoding='utf-8'))['members']
    missing = {m['binding_id']: m for m in members if m['status'] == 'not_observed'}
    best = {}
    for line in open(sweep_dir / 'bindings-not-completed.tsv', encoding='utf-8'):
        binding, state, key = line.rstrip('\n').split('\t', 2)
        best[binding] = (state, key)
    sweep = json.load(open(sweep_dir / 'sweep.json', encoding='utf-8'))
    open_types = {name.removeprefix('OCCT.') for name in sweep['types_without_object']}
    wanted = {best[b][1] for b in missing if b in best and best[b][0] in ('exception', 'receiver_exception')}
    errors = {}
    for line in open(sweep_dir / 'sweep.jsonl', encoding='utf-8'):
        if '"error"' not in line:
            continue
        row = json.loads(line)
        if row.get('key') in wanted and row.get('error') and row['state'] in ('exception', 'receiver_exception'):
            errors.setdefault(row['key'], row['error'])
    thrown = occt_messages(arguments.occt_source)
    source = Source(arguments.occt_source)
    index = plan_index(arguments.binding_plan)
    windows = WINDOW_PREFIXES.get(rid, ())
    reviews = Reviews.read(arguments.reviewed)
    constructors = constructor_reasons(json.load(open(arguments.excluded_apis, encoding='utf-8'))['excluded']) if arguments.excluded_apis else {}

    rows = []
    for binding, member in sorted(missing.items()):
        type_name, signature, kind = index.get(binding, (None, None, None))
        state, key = best.get(binding, ('not_targeted', None))
        class_name = bare(type_name)
        detail = None
        judged = source.judge(class_name, signature)
        if class_name.startswith(windows):
            disposition = 'platform_window_system'
        elif state == 'not_targeted':
            disposition = 'no_object' if type_name in open_types else 'not_targeted'
            detail = kind
        elif state in ('exception', 'receiver_exception'):
            error = errors.get(key, '')
            exception, _, message = error.partition(': ')
            # .NET appends the parameter name to an ArgumentException's message.
            message = re.sub(r"\s*\(Parameter '[^']*'\)$", '', message.strip())
            classes = sorted(thrown.get(message, ())) if message else []
            detail = (exception.removeprefix('System.') + ': ' + message)[:200]
            if any(message.startswith(text) for text in WRAPPER_MESSAGES):
                disposition = 'wrapper_refused_input'
            elif 'Standard_NotImplemented' in classes or re.search(r'not implemented|should be redefined', message, re.IGNORECASE):
                disposition = 'occt_not_implemented'
            elif state == 'exception' and judged and judged[0] == 'always':
                disposition = 'occt_always_throws'
            elif message.startswith('*** ERROR: ASSERT'):
                disposition = 'occt_assert'
            elif state == 'receiver_exception':
                disposition = 'receiver_not_made'
            else:
                disposition = 'occt_exception'
            if classes:
                detail = '/'.join(classes) + ': ' + message[:180]
        elif state in ('process_ended', 'hung', 'memory_limit'):
            disposition = state
        else:
            disposition = 'not_run'
        row = {'binding': binding, 'module': member.get('owner'), 'type': type_name, 'signature': signature,
               'state': state, 'disposition': disposition, 'detail': detail, 'target': key}
        if judged and judged[0] == 'other_receiver':
            row['other_receivers'] = judged[2]
        if disposition == 'no_object' and class_name in constructors:
            row['constructors_left_out'] = constructors[class_name]
        rows.append(row)

    account = reviews.apply(rows)
    by_disposition = collections.Counter(r['disposition'] for r in rows)
    by_module = collections.defaultdict(collections.Counter)
    top_types = collections.defaultdict(collections.Counter)
    top_details = collections.defaultdict(collections.Counter)
    for r in rows:
        by_module[r['module']][r['disposition']] += 1
        top_types[r['disposition']][r['type']] += 1
        if r['detail']:
            top_details[r['disposition']][re.sub(r'\d+', 'N', r['detail'])[:120]] += 1
    report = {
        'schema_version': 2,
        'scope': 'bindings without runtime evidence in the framework-dependent scenario of one consumer matrix, by the best sweep outcome',
        'evidence': 'none: an account of what has not run; it changes no runtime count',
        'rid': rid,
        'inputs': {'runtime_members': {'path': str(evidence), 'sha256': sha256(evidence)},
                   'bindings_not_completed': {'path': str(sweep_dir / 'bindings-not-completed.tsv'), 'sha256': sha256(sweep_dir / 'bindings-not-completed.tsv')},
                   'sweep_schema_version': sweep.get('schema_version'),
                   'binding_plan': {'path': arguments.binding_plan, 'sha256': sha256(arguments.binding_plan)},
                   'occt_source': arguments.occt_source,
                   'reviewed': {'path': arguments.reviewed, 'sha256': sha256(arguments.reviewed)},
                   'excluded_apis': arguments.excluded_apis and {'path': arguments.excluded_apis, 'sha256': sha256(arguments.excluded_apis)}},
        'bindings': len(members),
        'not_observed': len(rows),
        'by_disposition': dict(by_disposition.most_common()),
        'account': account,
        'by_module': {m: dict(c.most_common()) for m, c in sorted(by_module.items(), key=lambda x: -sum(x[1].values()))},
        'top_types': {d: c.most_common(25) for d, c in top_types.items()},
        'top_details': {d: c.most_common(25) for d, c in top_details.items()},
        'rows': rows,
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    opener = gzip.open if output.suffix == '.gz' else open
    with opener(output, 'wt', encoding='utf-8') as stream:
        json.dump(report, stream, ensure_ascii=False, indent=1)
    print(json.dumps({'not_observed': len(rows), 'by_disposition': report['by_disposition'], 'by_account': account['by_account'],
                      'unused_rules': account['unused_rules']}, ensure_ascii=False))


if __name__ == '__main__':
    main()
