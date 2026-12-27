"""D190: an object as one of its C++ base classes that its C# proxy does not derive from (`auto_base_views`).

A C# class has one base, so three kinds of objects could not be passed where OCCT takes the base class:

* a container proxy (NCollection_List<int>) as NCollection_BaseList, NCollection_BaseSequence or NCollection_BaseMap;
* a reference-counted object as a base that is not reference counted (Graphic3d_MediaTextureSet as Media_IFrameQueue);
* a list as the argument of NCollection_TListIterator<T>, whose constructor takes any NCollection_BaseList.

The first two get a method ``As<Base>()``. It returns a view: the proxy does not own the object, and depends on the
proxy it came from. The iterator's constructor takes NCollection_List<T>, the only list whose elements it can read.
"""
from .containers import template_parts

CONTAINER_BASES = {'NCollection_List': 'NCollection_BaseList', 'NCollection_Sequence': 'NCollection_BaseSequence',
                   'NCollection_Map': 'NCollection_BaseMap', 'NCollection_IndexedMap': 'NCollection_BaseMap',
                   'NCollection_DataMap': 'NCollection_BaseMap', 'NCollection_IndexedDataMap': 'NCollection_BaseMap'}
LIST_ITERATOR, ANY_LIST = 'NCollection_TListIterator', 'const NCollection_BaseList &'
NULL_HANDLE = 'if ($self->IsNull()) throw OCCTBinding::GuardNullObject("Null OCCT Handle"); '


def type_list_iterators(policy) -> list:
    """Before the container discovery, which then finds the lists. Returns what `confirm` may take back."""
    typed = []
    for record in policy.records.values():
        parts = template_parts(record.qualified_name)
        if not parts or parts[0] != LIST_ITERATOR or len(parts[1]) != 1 or '*' in parts[1][0] or '&' in parts[1][0]:
            continue  # A list of pointers has no proxy.
        for method in record.methods:
            for parameter in method.parameters:
                if method.kind == 'CXXConstructorDecl' and parameter.type == ANY_LIST:
                    parameter.type = f'const NCollection_List<{parts[1][0]}> &'
                    typed.append((record, parameter))
    return typed


def confirm(policy, typed) -> list[str]:
    """After the discovery: an iterator whose list has no proxy keeps OCCT's own parameter type."""
    accepted = []
    for record, parameter in typed:
        if policy.container(parameter.type):
            accepted.append(record.qualified_name)
        else:
            parameter.type = ANY_LIST
    # A copy of the base class shares the nodes of the list it was copied from.
    if 'NCollection_BaseList' in policy.records:
        policy.records['NCollection_BaseList'].copy_shares_addresses = True
    return accepted


def viewable(policy, accepted) -> set[str]:
    """Classes with a proxy whose objects are not reference counted."""
    return {name for name in accepted if name in policy.records and name not in policy.excluded_types
            and not policy.records[name].transient}


def container_base(family, bases) -> str | None:
    base = CONTAINER_BASES.get(family)
    return base if base in bases else None


def handle_bases(record, policy, bases) -> list[str]:
    """Direct bases only: an ancestor's own bases are reached through the ancestor's Handle."""
    return [base for base in record.bases if base in bases] if record.transient else []


def view(native, base, name, expression, guard='') -> tuple[list[str], str]:
    """The typemap that registers the view with the proxy it came from, and the %extend member."""
    method = 'As' + name
    return [f'%typemap(csout, excode=SWIGEXCODE) {base} & {native}::{method} {{',
            '    $csclassname ret = new $csclassname($imcall, false);$excode',
            '    return global::OCCT.BorrowedDependents.Register(this, ret);', '  }'], \
        f'  {base} & {method}() {{ {guard}return static_cast<{base} &>({expression}); }}'
