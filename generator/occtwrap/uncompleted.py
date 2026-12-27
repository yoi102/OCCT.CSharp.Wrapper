"""Why a binding that no sweep target ran stays without runtime evidence: constructor reasons and reviewed rules.

tools/Classify-UncompletedBindings.py gives each such binding a disposition from its best outcome. Two sources add to it:
  constructor_reasons()   for a class without an object, what the generator recorded for each native constructor it left out
                          (excluded-apis.json: abstract, not exported, no vtable, ...);
  Reviews                 rules a person wrote after reading the OCCT source (tools/uncompleted-bindings-reviewed.json). A rule names
                          a category and a reason, and matches by class, member, disposition and detail. It closes a binding in the
                          account only: the binding keeps its state, and no runtime count changes.
"""
import collections
import json
import re

# Dispositions that need no rule: the platform or OCCT itself decides them.
CLOSED = ('platform_window_system', 'occt_not_implemented', 'occt_always_throws')
CATEGORIES = {
    'manual_lifetime': 'the wrapper refuses it unless the proxy holds the only native reference',
    'cpp_subclass_only': 'an object exists only when a C++ program derives a class',
    'internal_object': 'OCCT keeps every object of the class (or every valid argument) inside one algorithm or program',
    'occt_not_implemented': 'OCCT throws Standard_NotImplemented, or never defined it',
    'wrapper_gap': 'C# lacks a class or form that a C++ program has; registered for the final review',
    'other_kind': 'throws by contract: the member belongs to another kind of object',
    'occt_defect': 'a defect of OCCT 8.0.1 ends or breaks the call',
    'device': 'needs a device that the test machine lacks',
    'never_returns': 'a program entry point or event loop that does not return',
    'no_known_model': 'no model is known that brings OCCT into the state that the call needs',
}


def bare(type_name):
    return (type_name or '').removeprefix('Handle_')


def constructor_reasons(excluded):
    """Distinct reasons of the native constructors that were left out, by class."""
    found = collections.defaultdict(list)
    for row in excluded:
        owner, name = row.get('receiver'), (row.get('identity') or '').split('(')[0].rsplit('::', 1)
        if row.get('kind') == 'method' and owner and len(name) == 2 and name[1] == re.split(r'::|<', owner)[-1 if '<' not in owner else 0]:
            if row['reason'] not in found[owner]:
                found[owner].append(row['reason'])
    return dict(found)


class Reviews:
    def __init__(self, data):
        self.rules, self.used = [], collections.Counter()
        for rule in data['rules']:
            unknown = set(rule) - {'category', 'type', 'member', 'detail', 'dispositions', 'reason'}
            if unknown or rule['category'] not in CATEGORIES or len(rule.get('reason', '')) < 20:
                raise ValueError(f'Bad rule: {rule}')
            self.rules.append((rule, re.compile(rule['type']), re.compile(rule.get('member', '')), re.compile(rule.get('detail', ''))))

    @classmethod
    def read(cls, path):
        with open(path, encoding='utf-8') as stream:
            return cls(json.load(stream))

    def match(self, row):
        """The index of the first rule for a row of the report, or None."""
        for index, (rule, types, member, detail) in enumerate(self.rules):
            if types.fullmatch(bare(row['type'])) and member.search(row['signature'] or '') and detail.search(row['detail'] or '') \
                    and row['disposition'] in rule.get('dispositions', (row['disposition'],)):
                self.used[index] += 1
                return index
        return None

    def apply(self, rows):
        """Give every row its account (a closed disposition, a rule's category, or 'open') and summarize."""
        for row in rows:
            index = None if row['disposition'] in CLOSED else self.match(row)
            row['account'] = row['disposition'] if row['disposition'] in CLOSED else 'open' if index is None else self.rules[index][0]['category']
            if index is not None:
                row['rule'] = index
        opened = collections.defaultdict(collections.Counter)
        for row in rows:
            if row['account'] == 'open':
                opened[row['module']][row['disposition']] += 1
        return {'by_account': dict(collections.Counter(r['account'] for r in rows).most_common()),
                'open': sum(r['account'] == 'open' for r in rows),
                'open_by_module': {m: dict(c.most_common()) for m, c in sorted(opened.items(), key=lambda x: -sum(x[1].values()))},
                'rules': [{**rule, 'bindings': self.used[i]} for i, (rule, *_) in enumerate(self.rules)],
                'unused_rules': [i for i in range(len(self.rules)) if not self.used[i]]}
