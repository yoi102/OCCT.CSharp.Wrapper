"""D181: a constructor that takes ownership of its raw object pointer receives an independent heap copy.

``NCollection_Handle<T>(T *theObject)`` stores the pointer in its reference-counted ``Ptr`` and deletes it
with the last handle (NCollection_Handle.hxx: ``Ptr::~Ptr`` deletes ``myPtr``). A managed proxy also owns
and deletes its object, so passing the proxy's own object made two owners: alone, 11 of 12 runs of the
DynamicArray form ended the process, and a passing run corrupted the heap for a later target (cp96-06).

As for ``T &&`` (D179), the callee receives an independent copy and the caller's proxy keeps its own
object: the managed parameter is ``const T &`` and the native argument is ``OCCTBinding::AdoptedCopy(x)``
(BindingOwners.hxx), a heap copy that the constructor adopts. If the full-expression ends by an exception,
the copy is deleted with the temporary; NCollection_Handle adopts the pointer in its last throwing step
(``new Ptr``), so it is never deleted twice. Changes to the caller's object after construction are not seen
through the handle, which differs from C++, where the caller hands over the object itself.
"""
import re

TEMPLATE = re.compile(r'NCollection_Handle<(?P<element>.+)>')
POLICY = 'independent_heap_copy_adopted_by_callee_D181'
NO_COPY = 'constructor adopts its raw pointer argument; the argument type has no copy to hand over'


def _spelling(text):
    return re.sub(r'\s+', '', text)


def qualify(policy, record, method):
    """(index, element type) of the adopted pointer parameter, a pending reason, or None."""
    if not policy.config.get('auto_adopted_pointer_copies') or record is None or method.kind != 'CXXConstructorDecl':
        return None
    match = TEMPLATE.fullmatch(_spelling(record.qualified_name))
    if not match or len(method.parameters) != 1:
        return None
    parameter = method.parameters[0]
    pointer = re.fullmatch(r'(?P<pointee>[^*&]+?)\s*\*\s*(?:const)?', parameter.type.strip())
    if not pointer or pointer.group('pointee').strip().startswith('const ') or _spelling(pointer.group('pointee')) != match.group('element'):
        return None
    element = pointer.group('pointee').strip()
    target = policy.records.get(element)
    if target is not None and (target.transient or target.abstract or not target.copyable or not target.public_destructor):
        return NO_COPY
    if policy.type_reason('const ' + element + ' &', parameter=True) is not None:
        return NO_COPY
    return 0, element
