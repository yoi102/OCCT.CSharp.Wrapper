"""Find the OCCT functions that throw whatever their input is.

A binding names the class that declares a member; an object runs the definition of its own class or of the nearest base
that has one. Source reads every definition of the OCCT source (Class::Member(...) { } and members defined in a class
body), with the types of its parameters and whether it always throws: a throw stands at the outermost level of the body,
not under a condition, and no return stands before it. judge() then says for a receiver class and a member:
  'always'          the definition an object of this class runs always throws, and so does that of every derived class;
  'other_receiver'  it throws, but a derived class has a definition that does not (the third value names those classes);
  None              the definition does not always throw, or was not found (generated or generic code, macros).
Overloads with the same number of parameters are told apart by the names in their parameter types; those that cannot be
are taken together: 'throws' only if all of them do. It reads text, not a
syntax tree, and is an aid for the account of what has not run (tools/Classify-UncompletedBindings.py), not evidence.
"""
import collections
import re
from pathlib import Path

_MASK = re.compile(r'//[^\n]*|/\*.*?\*/|"(?:[^"\\\n]|\\.)*"|\'(?:[^\'\\\n]|\\.)*\'', re.S)
_CLASS = re.compile(r'\b(?:class|struct)\s+(?:Standard_EXPORT\s+)?(\w+)\s*(?:final\s*)?(:[^{;()]*)?\{')
_DEFINED = re.compile(r'\b(\w+)::(~?\w+|operator\s*[^\s\w(]+)\s*\(')
_INLINE = re.compile(r'\b(~?\w+|operator\s*[^\s\w(]+)\s*\(')
_TRAILER = re.compile(r'\s*(?:(?:const|noexcept|override|final|volatile)\b\s*)*\{')
_SIGNATURE = re.compile(r'(?:.*\s)?([\w:<>, ]+)::(~?\w+|operator[^(]+)\((.*)\)')


def _masked(text):
    return _MASK.sub(lambda m: {'"': '""', "'": "' '"}.get(m[0][0], ' '), text)


def _closing(text, at, opening, close):
    depth = 0
    for i in range(at, len(text)):
        if text[i] == opening:
            depth += 1
        elif text[i] == close:
            depth -= 1
            if depth == 0:
                return i
    return -1


def parameters_of(text):
    """The parameters of a declaration as a tuple of their texts."""
    text = text.strip()
    if not text or text == 'void':
        return ()
    found, depth, start = [], 0, 0
    for i, c in enumerate(text):
        if c in '<([{':
            depth += 1
        elif c in '>)]}':
            depth -= 1
        elif c == ',' and depth == 0:
            found.append(text[start:i].strip())
            start = i + 1
    return (*found, text[start:].strip())


def _names(parameter):
    return set(re.findall(r'[A-Za-z_]\w*', parameter)) - {'const', 'opencascade', 'handle', 'Handle', 'std', 'occ'}


def same_types(wanted, declared):
    """Whether a source parameter list has all type names of a binding's (the source also has the parameters' names)."""
    return len(wanted) == len(declared) and all(_names(w) <= _names(d) for w, d in zip(wanted, declared))


def always_throws(body):
    """A throw at the outermost level of a function body, not under a condition, with no return before it."""
    depth, start = 0, 0
    for i, c in enumerate(body):
        if c == '{':
            depth += 1
        elif c == '}':
            depth -= 1
        if depth == 0 and c in ';}':
            if re.match(r'\s*(?:throw\b|Standard_\w+::Raise\s*\()', body[start:i]):
                return not re.search(r'\b(?:return|goto)\b', body[:start])
            start = i + 1
    return False


class Source:
    def __init__(self, root=None):
        self.bases = collections.defaultdict(list)
        self.derived = collections.defaultdict(set)
        self.definitions = collections.defaultdict(list)
        if root is not None:
            for path in sorted(Path(root).rglob('*')):
                if path.suffix in ('.cxx', '.hxx', '.lxx') and path.is_file():
                    self.read(path.read_text(encoding='utf-8', errors='replace'), path.suffix == '.hxx')

    def _add(self, owner, name, text, opening):
        end = _closing(text, opening, '(', ')')
        trailer = _TRAILER.match(text, end + 1) if end > 0 else None
        stop = _closing(text, trailer.end() - 1, '{', '}') if trailer else -1
        if stop < 0:
            return None
        self.definitions[owner, re.sub(r'\s', '', name)].append(
            (parameters_of(text[opening + 1:end]), always_throws(text[trailer.end():stop])))
        return stop

    def read(self, text, header):
        text = _masked(text)
        for m in _DEFINED.finditer(text):
            self._add(m[1], m[2], text, m.end() - 1)
        for m in _CLASS.finditer(text):
            name = m[1]
            for base in re.findall(r'\bpublic\s+(?:virtual\s+)?(\w+)', m[2] or ''):
                if base not in self.bases[name]:
                    self.bases[name].append(base)
                self.derived[base].add(name)
            if not header:
                continue
            end, at = _closing(text, m.end() - 1, '{', '}'), m.end()
            while 0 < at < end:  # The members defined in the class body, at its own depth.
                member, brace = _INLINE.search(text, at, end), text.find('{', at, end)
                if not member:
                    break
                if 0 <= brace < member.start():
                    at = _closing(text, brace, '{', '}') + 1
                    continue
                stop = self._add(name, member[1], text, member.end() - 1)
                if stop is None:
                    stop = _closing(text, member.end() - 1, '(', ')')
                at = stop + 1 if stop > 0 else end

    def resolve(self, owner, name, parameters):
        """The class whose definition an object of exactly this class runs, and whether that always throws."""
        found = [d for d in self.definitions.get((owner, name), ()) if len(d[0]) == len(parameters)]
        if found:
            exact = [d for d in found if same_types(parameters, d[0])]
            return owner, all(throws for _, throws in exact or found)
        for base in self.bases.get(owner, ()):
            if result := self.resolve(base, name, parameters):
                return result
        return None

    def below(self, owner):
        found, todo = set(), [owner]
        while todo:
            for name in self.derived.get(todo.pop(), ()):
                if name not in found:
                    found.add(name)
                    todo.append(name)
        return found

    def judge(self, owner, signature):
        m = _SIGNATURE.match(signature or '')
        if not m:
            return None
        name, parameters = re.sub(r'\s', '', m[2]), parameters_of(m[3])
        own = self.resolve(owner, name, parameters)
        if not own or not own[1]:
            return None
        working = sorted(d for d in self.below(owner) if (r := self.resolve(d, name, parameters)) and not r[1])
        return ('other_receiver', own[0], working) if working else ('always', own[0], [])
