"""Original refcount/delete operations on an exclusive, address-free lifetime.

Ordinary Handle proxies never expose destructive counter mutations. A sole,
exact dynamic instance transfers out of its Handle before manual operations.
Only the frozen default Standard_Transient deletion family is admitted.
"""
from pathlib import Path
import hashlib
from .model import Parameter, sha256
from .member_evidence import member, tag

ROOT_HEADER = '4C334B9C4F991527169E09D02B3063FBCBF1606EADD81D967AF869C1D10067D7'
RULES = {
    'IncrementRefCounter': ('Standard_Transient::IncrementRefCounter()', '?IncrementRefCounter@Standard_Transient@@QEAAXXZ', 'void', False),
    'DecrementRefCounter': ('Standard_Transient::DecrementRefCounter()', '?DecrementRefCounter@Standard_Transient@@QEAAHXZ', 'int', False),
    'Delete': ('Standard_Transient::Delete() const', '?Delete@Standard_Transient@@UEBAXXZ', 'void', True),
}
# The same declarations in the Itanium ABI, as the frozen linux-x64 index records them.
LINUX_SYMBOLS = {'IncrementRefCounter': '_ZN18Standard_Transient19IncrementRefCounterEv',
                 'DecrementRefCounter': '_ZN18Standard_Transient19DecrementRefCounterEv',
                 'Delete': '_ZNK18Standard_Transient6DeleteEv'}


def rid_rules(rid):
    if rid == 'win-x64':
        return RULES
    if rid != 'linux-x64':
        raise ValueError('Manual transient lifetime symbols are reviewed for win-x64 and linux-x64 only')
    return {name: (rule[0], LINUX_SYMBOLS[name], *rule[2:]) for name, rule in RULES.items()}


def qualify(policy, discovery, config):
    RULES = rid_rules(config.get('rid', 'win-x64'))
    if not config.get('manual_transient_lifetime'):
        return []
    root = policy.records.get('Standard_Transient')
    if root is None or not any(m.native_symbol == RULES['Delete'][1] for m in root.methods):
        return []  # A synthetic/partial fixture is not the original source family.
    root_headers = [h for h in discovery['headers'] if h['include'] == 'Standard_Transient.hxx']
    handle_headers = [h for h in discovery['headers'] if h['include'] == 'Standard_Handle.hxx']
    if (len(root_headers) != 1 or len(handle_headers) != 1 or root_headers[0]['sha256'] != ROOT_HEADER
            or sha256(Path(root_headers[0]['path'])) != ROOT_HEADER
            or handle_headers[0]['sha256'] != config.get('manual_handle_header_sha256')
            or sha256(Path(handle_headers[0]['path'])) != config.get('manual_handle_header_sha256')):
        raise ValueError('Manual lifecycle original root/Handle storage source changed')
    originals = {m.signature: m for m in root.methods}
    for name, (signature, symbol, result, const) in RULES.items():
        method = originals.get(signature)
        if (method is None or method.native_symbol != symbol or method.result != result or method.const != const
                or method.parameters or method.kind != 'CXXMethodDecl' or method.access != 'public'
                or method.static or method.template or method.deleted or method.variadic
                or not method.definition_available or method.linkage != 'visible_definition'
                or method.virtual_method != (name == 'Delete')):
            raise ValueError('Manual lifecycle original native operation changed: '+signature)
    result = []
    for record in policy.records.values():
        if (not record.transient or record.template or record.qualified_name in policy.excluded_types
                or record.nested and not record.nested_public):
            continue
        visible = {m.name: m for m in policy.visible_methods(record) if m.name in RULES}
        # A custom hidden/overridden Delete cannot be silently replaced by the
        # qualified base deleter. Exact runtime type checks close derived input.
        if set(visible) != set(RULES) or any(visible[name].signature != rule[0]
                or visible[name].native_symbol != rule[1] or visible[name].access != 'public'
                for name, rule in RULES.items()):
            continue
        if any(m.name == 'BeginManualLifetime' for m in policy.visible_methods(record)):
            raise ValueError('Manual lifetime helper collides with original public method')
        result.append({'record': record, 'methods': visible})
    return result


def public_name(record):
    from .emit import identifier
    return identifier(record.qualified_name)+'ReferenceOperations'


def native_traits(contracts, module_headers):
    selected = [r for r in contracts if r['record'].header in module_headers]
    if not selected:
        return []
    lines = ['#include "BindingPrivateFields.hxx"', '#include "BindingManualLifetime.hxx"',
             'namespace OCCTBinding::IteratorStorage {']
    for row in selected:
        name = row['record'].qualified_name
        tag_name = 'ManualHandle_'+hashlib.sha256(name.encode()).hexdigest()[:20]
        handle = f'opencascade::handle<{name}>'
        lines += [f'struct {tag_name} {{ using Type = Standard_Transient* {handle}::*; friend constexpr Type BindingMember({tag_name}) noexcept; }};',
                  f'template struct FieldAccess<{tag_name}, &{handle}::entity>;']
    lines.append('}')
    return lines


def begin(record):
    name = record.qualified_name
    tag_name = 'ManualHandle_'+hashlib.sha256(name.encode()).hexdigest()[:20]
    return ('  OCCTBinding::ManualLifetime BeginManualLifetime() { return '
            f'OCCTBinding::ManualLifetime::TakeExact<{name}>(*$self, '
            f'BindingMember(OCCTBinding::IteratorStorage::{tag_name}{{}})); }}')


def emit(contract, support):
    from .emit import identifier
    record = contract['record']
    public = public_name(record)
    utility = 'OCCT_ManualLifetime_'+identifier(record.qualified_name)
    features = [f'%rename({public}) {utility};', f'%typemap(csclassmodifiers) {utility} "public static class";',
                *[f'%typemap({kind}) {utility} "";' for kind in ('csbody', 'csinterfaces', 'csdispose', 'csdisposing')]]
    lines = ['%inline %{', f'class {utility} {{', 'public:']
    for name, method in contract['methods'].items():
        params = [Parameter('lifetime', 'const OCCTBinding::ManualLifetime&')]
        operation = {'IncrementRefCounter': 'Increment', 'DecrementRefCounter': 'Decrement', 'Delete': 'Delete'}[name]
        action = f'lifetime.{operation}<{record.qualified_name}>()'
        lines.append(f'  static {method.result} {name}(const OCCTBinding::ManualLifetime& lifetime) {{ '+
                     ('return ' if method.result != 'void' else '')+action+'; }')
        row = member(record.module, record.qualified_name, public, method.signature, 'exclusive_manual_transient_lifetime')
        row.update(native_symbol=method.native_symbol, ownership='exclusive_transfer_from_sole_exact_dynamic_Handle',
                   deletion='qualified_original_default_Delete_only_at_zero',
                   reference_counter='original_native_increment_decrement_with_underflow_overflow_checks',
                   source_header_sha256=ROOT_HEADER)
        features += tag(row, utility+'::'+name, params, method.result)
        support.append(row)
    return [*features, *lines, '};', '%}']
