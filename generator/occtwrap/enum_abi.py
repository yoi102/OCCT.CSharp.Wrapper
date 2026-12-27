"""Width-checked scalar and mutable-reference ABI for public enums."""

import hashlib


def storage(item: dict, rid: str = 'win-x64') -> dict | None:
    underlying = item.get('fixed_underlying_type')
    measured = item.get('measured_abi')
    if underlying is None and measured is None:
        if any(not -(2**31) <= row['value'] < 2**31 for row in item['members']):
            return None  # The compiler-chosen underlying type still needs measurement.
        underlying = 'int'
    widths = {'signed char': (8, True), 'unsigned char': (8, False),
              'short': (16, True), 'short int': (16, True), 'unsigned short': (16, False), 'unsigned short int': (16, False),
              'int': (32, True), 'signed int': (32, True), 'unsigned int': (32, False),
              'long': (32 if rid.startswith('win-') else 64, True),
              'unsigned long': (32 if rid.startswith('win-') else 64, False),
              'long long': (64, True), 'long long int': (64, True),
              'unsigned long long': (64, False), 'unsigned long long int': (64, False)}
    if measured is not None:
        bits, signed = measured.get('bits'), measured.get('signed')
        if type(bits) is not int or bits not in (8, 16, 32, 64) or type(signed) is not bool:
            return None
        if underlying in widths and widths[underlying] != (bits, signed):
            return None
    elif underlying in widths:
        bits, signed = widths[underlying]
    else:
        return None
    minimum, maximum = (-(2**(bits - 1)), 2**(bits - 1) - 1) if signed else (0, 2**bits - 1)
    if any(not minimum <= row['value'] <= maximum for row in item['members']):
        return None
    cpp = {(8, True): 'signed char', (8, False): 'unsigned char', (16, True): 'short', (16, False): 'unsigned short',
           (32, True): 'int', (32, False): 'unsigned int', (64, True): 'long long', (64, False): 'unsigned long long'}[bits, signed]
    managed = {(8, True): 'sbyte', (8, False): 'byte', (16, True): 'short', (16, False): 'ushort',
               (32, True): 'int', (32, False): 'uint', (64, True): 'long', (64, False): 'ulong'}[bits, signed]
    return {'bits': bits, 'signed': signed, 'cpp': cpp, 'managed': managed, 'native_underlying': underlying}


def emit_enum(item: dict, rid: str = 'win-x64') -> list[str]:
    abi = storage(item, rid)
    if abi is None:
        raise ValueError('Enum width/storage is not approved: ' + item['name'])
    if item.get('nested') or item.get('anonymous_typedef'):
        return _nested_enum(item, abi, rid)
    qualified = item['name']
    namespace, _, name = qualified.rpartition('::')
    custom = abi['managed'] != 'int'
    lines = ['%{ #include <type_traits>\nstatic_assert(sizeof(' + qualified + ') == ' + str(abi['bits']//8) +
             ' && std::is_signed<std::underlying_type_t<' + qualified + '>>::value == ' +
             ('true' if abi['signed'] else 'false') + ', "Enum ABI width or signedness mismatch");\n%}']
    if custom:
        cpp, managed = abi['cpp'], abi['managed']
        check = ('static_assert(sizeof(' + qualified + ') == ' + str(abi['bits']//8) +
                 ' && std::is_signed<std::underlying_type_t<' + qualified + '>>::value == ' +
                 ('true' if abi['signed'] else 'false') + ', "Enum ABI width or signedness mismatch");')
        lines += ['%{ #include <type_traits> %}', f'%typemap(csbase, replace="1") {qualified} "{managed}"']
        for spelling in (qualified, 'const ' + qualified + ' &'):
            reference = '&' in spelling
            native_type = '$*1_ltype' if reference else '$1_ltype'
            cs_type = '$*csclassname' if reference else '$csclassname'
            lines += [f'%typemap(ctype) {spelling} "{cpp}"', f'%typemap(imtype) {spelling} "{managed}"',
                      f'%typemap(cstype) {spelling} "{cs_type}"', f'%typemap(csin) {spelling} "({managed})$csinput"']
            if reference:
                lines += [f'%typemap(in) {spelling} ({native_type} enumValue) %{{ {check} enumValue = static_cast<{native_type}>($input); $1 = &enumValue; %}}',
                          f'%typemap(argout) {spelling} ""']
            else:
                lines.append(f'%typemap(in) {spelling} %{{ {check} $1 = static_cast<{native_type}>($input); %}}')
            lines += [f'%typemap(out) {spelling} %{{ $result = static_cast<{cpp}>(' + ('*$1' if reference else '$1') + '); %}',
                      f'%typemap(csout, excode=SWIGEXCODE) {spelling} {{\n    {cs_type} ret = ({cs_type})$imcall;$excode\n    return ret;\n  }}']
        mutable = qualified + ' &'
        lines += [f'%typemap(ctype, out="{cpp}") {mutable} "{cpp} *"',
                  f'%typemap(imtype, out="{managed}") {mutable} "ref {managed}"',
                  f'%typemap(cstype, out="$*csclassname") {mutable} "ref $*csclassname"',
                  f'%typemap(csin, pre="    {managed} enumValue_$csinput = ({managed})$csinput;", post="      $csinput = ($*csclassname)enumValue_$csinput;") {mutable} "ref enumValue_$csinput"',
                  f'%typemap(in) {mutable} ($*1_ltype enumValue) %{{ {check} enumValue = static_cast<$*1_ltype>(*$input); $1 = &enumValue; %}}',
                  f'%typemap(argout) {mutable} %{{ *$input = static_cast<{cpp}>(*$1); %}}',
                  f'%typemap(out) {mutable} %{{ $result = static_cast<{cpp}>(*$1); %}}',
                  f'%typemap(csout, excode=SWIGEXCODE) {mutable} {{\n    $*csclassname ret = ($*csclassname)$imcall;$excode\n    return ret;\n  }}']
        for row in item['members']:
            literal = str(row['value'])
            if managed == 'ulong': literal += 'UL'
            elif managed == 'long': literal = '(-9223372036854775807L - 1L)' if row['value'] == -(2**63) else literal + 'L'
            elif managed == 'uint': literal += 'U'
            selector = qualified + '::' + row['name'] if item.get('scoped') else ((namespace + '::') if namespace else '') + row['name']
            lines.append(f'%csconstvalue("{literal}") {selector};')
    values = []
    for row in item['members']:
        literal = str(row['value'])
        if custom and abi['bits'] == 64:
            literal = ('(-9223372036854775807LL - 1LL)' if row['value'] == -(2**63) else literal + ('LL' if abi['signed'] else 'ULL'))
        values.append(row['name'] + ' = ' + literal)
    declaration = ('enum class ' if item.get('scoped') else 'enum ') + name
    if custom:
        declaration += ' : ' + abi['cpp']
    declaration += ' { ' + ', '.join(values) + ' };'
    parts = namespace.split('::') if namespace else []
    lines.append(''.join('namespace ' + part + ' { ' for part in parts) + declaration + ' }'*len(parts))
    return lines


def _nested_enum(item: dict, abi: dict, rid: str) -> list[str]:
    """Keep the actual nested/anonymous-typedef type; expose one managed enum.

    A SWIG-only enum declaration supplies constants and metadata. Its native
    name is an alias of the original enum, never a second C++ enum. An anonymous
    typedef has no tag: even a SWIG `typedef enum {...} Alias` can introduce an
    invalid `enum Alias` into template arguments. Keep that native spelling out
    of SWIG's enum-tag symbol table, just as for class-qualified enums. Explicit
    maps prevent SWIG from inventing opaque pointers for the nested spelling,
    and work even when the owning class itself has no approved value proxy.
    """
    native = item['name']
    managed_name = native.replace('::', '_')
    alias = 'OCCTBindingEnum_' + hashlib.sha256(native.encode('utf-8')).hexdigest()[:20]
    lines = [f'%{{ using {alias} = ::{native}; %}}', f'%rename({managed_name}) {alias};']
    lines += emit_enum({**item, 'name': alias, 'nested': False, 'scoped': True, 'anonymous_typedef': False}, rid)
    cpp, managed = abi['cpp'], abi['managed']
    check = ('static_assert(sizeof(' + native + ') == ' + str(abi['bits']//8) +
             ' && std::is_signed<std::underlying_type_t<' + native + '>>::value == ' +
             ('true' if abi['signed'] else 'false') + ', "Nested enum ABI mismatch");')
    lines.append('%{ #include <type_traits> %}')
    for spelling in (native, 'const ' + native + ' &', native + ' &'):
        reference = '&' in spelling
        mutable = reference and not spelling.startswith('const ')
        lines += [f'%typemap(ctype, out="{cpp}") {spelling} "{cpp}' + (' *"' if mutable else '"'),
                  f'%typemap(imtype, out="{managed}") {spelling} "' + ('ref ' if mutable else '') + managed + '"',
                  f'%typemap(cstype, out="{managed_name}") {spelling} "' + ('ref ' if mutable else '') + managed_name + '"']
        if mutable:
            lines += [f'%typemap(csin, pre="    {managed} enumValue_$csinput = ({managed})$csinput;", post="      $csinput = ({managed_name})enumValue_$csinput;") {spelling} "ref enumValue_$csinput"',
                      f'%typemap(in) {spelling} ({native} enumValue) %{{ {check} enumValue = static_cast<{native}>(*$input); $1 = &enumValue; %}}',
                      f'%typemap(argout) {spelling} %{{ *$input = static_cast<{cpp}>(*$1); %}}']
        elif reference:
            lines += [f'%typemap(csin) {spelling} "({managed})$csinput"',
                      f'%typemap(in) {spelling} ({native} enumValue) %{{ {check} enumValue = static_cast<{native}>($input); $1 = &enumValue; %}}',
                      f'%typemap(argout) {spelling} ""']
        else:
            lines += [f'%typemap(csin) {spelling} "({managed})$csinput"',
                      f'%typemap(in) {spelling} %{{ {check} $1 = static_cast<{native}>($input); %}}']
        lines += [f'%typemap(out) {spelling} %{{ $result = static_cast<{cpp}>(' + ('*$1' if reference else '$1') + '); %}',
                  f'%typemap(csout, excode=SWIGEXCODE) {spelling} {{\n    {managed_name} ret = ({managed_name})$imcall;$excode\n    return ret;\n  }}']
    return lines
