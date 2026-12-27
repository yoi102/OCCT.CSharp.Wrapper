"""Map original Standard_Transient This/assignment to independently owned Handles.

This is not permission to marshal arbitrary transient objects or pointers. The
assignment is the frozen base's no-op, never a derived assignment/rebinding.
"""
from pathlib import Path
from .model import sha256

HEADER = '4C334B9C4F991527169E09D02B3063FBCBF1606EADD81D967AF869C1D10067D7'
SOURCE = 'E25CE7D0780869F13A0C909D4D281BD6EC36813E7BB214F4B4B0BA6A8DA132A0'
HANDLE = 'opencascade::handle<Standard_Transient>'
RULES = {
    'Standard_Transient::This() const': {
        'role': 'checked_this_handle', 'symbol': '?This@Standard_Transient@@QEBAPEAV1@XZ',
        'result': 'Standard_Transient*', 'parameters': [], 'const': True,
        'definition': False, 'linkage': 'installed_native_export'},
    'Standard_Transient::operator=(const Standard_Transient &)': {
        'role': 'base_noop_assignment_handle', 'symbol': '??4Standard_Transient@@QEAAAEAV0@AEBV0@@Z',
        'result': 'Standard_Transient&', 'parameters': ['const Standard_Transient&'], 'const': False,
        'definition': True, 'linkage': 'visible_definition'},
}


# The same declarations in the Itanium ABI, as the frozen linux-x64 index records them.
LINUX_SYMBOLS = {'Standard_Transient::This() const': '_ZNK18Standard_Transient4ThisEv',
                 'Standard_Transient::operator=(const Standard_Transient &)': '_ZN18Standard_TransientaSERKS_'}


def rid_rules(rid):
    if rid == 'win-x64':
        return RULES
    if rid != 'linux-x64':
        raise ValueError('Transient Handle bridge symbols are reviewed for win-x64 and linux-x64 only')
    return {signature: dict(rule, symbol=LINUX_SYMBOLS[signature]) for signature, rule in RULES.items()}


def compact(value):
    return ''.join(value.split())


def qualify(policy, discovery, config):
    if not config.get('transient_handle_bridges') or 'Standard_Transient' not in policy.records:
        return {}
    RULES = rid_rules(config.get('rid', 'win-x64'))
    root = policy.records['Standard_Transient']
    if not any(m.native_symbol in {rule['symbol'] for rule in RULES.values()} for m in root.methods):
        return {}  # A bounded declaration fixture is not the actual root index.
    if root.qualified_name in policy.excluded_types or root.header != 'Standard_Transient.hxx' or root.module != 'Foundation':
        raise ValueError('Transient Handle bridge requires the original Foundation root')
    headers = [h for h in discovery['headers'] if h['include'] == root.header]
    if (len(headers) != 1 or headers[0]['sha256'] != HEADER or sha256(Path(headers[0]['path'])) != HEADER
            or sha256(Path(headers[0]['path']).with_suffix('.cxx')) != SOURCE):
        raise ValueError('Original transient This/assignment source changed')
    originals = {m.signature: m for m in root.methods}
    qualified = {}
    for signature, rule in RULES.items():
        method = originals.get(signature)
        if (method is None or method.native_symbol != rule['symbol'] or method.kind != 'CXXMethodDecl'
                or compact(method.result) != rule['result'] or [compact(p.type) for p in method.parameters] !=
                [compact(t) for t in rule['parameters']] or method.const != rule['const']
                or method.access != 'public' or method.static or method.virtual_method or method.deleted
                or method.template or method.variadic or method.ref_qualifier
                or method.definition_available != rule['definition'] or method.linkage != rule['linkage']
                or any(p.default is not None for p in method.parameters)):
            raise ValueError('Original transient bridge declaration changed: ' + signature)
        for receiver in policy.records.values():
            if not receiver.transient or receiver.qualified_name in policy.excluded_types:
                continue
            for visible in policy.visible_methods(receiver):
                if visible.signature == signature and visible.access == 'public':
                    if visible.native_symbol != method.native_symbol:
                        raise ValueError('Conflicting transient bridge lookup')
                    qualified[(receiver.qualified_name, signature)] = {
                        'role': rule['role'], 'source_header_sha256': HEADER, 'source_sha256': SOURCE,
                        'native_symbol': method.native_symbol, 'original_signature': signature,
                        'return_ownership': 'independent_shared_handle_no_raw_address',
                        'original_operation': 'qualified_Standard_Transient_member',
                    }
    return qualified


def forward(binding):
    if binding.transient_bridge['role'] == 'checked_this_handle':
        return f'return {HANDLE}((*$self)->Standard_Transient::This());'
    argument = binding.parameters[0].name
    return (f'if ({argument}.IsNull()) throw OCCTBinding::GuardNullObject("Null assignment source Handle"); '
            f'auto& original = static_cast<Standard_Transient&>(**$self).Standard_Transient::operator=(*{argument}); '
            f'return {HANDLE}(&original);')
