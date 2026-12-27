"""Run a small real SWIG attribution fixture, without claiming OCCT API coverage."""
from pathlib import Path
import argparse
import os
import subprocess
import sys
from xml.sax.saxutils import escape

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "generator"))
from occtwrap.emit import _handle, _namespace, _value
from occtwrap.member_evidence import generated
from occtwrap.model import Method, Parameter, Record, sha256, write_json, read_json
from occtwrap.policy import BindingMethod, Policy
from occtwrap.enum_abi import emit_enum
from occtwrap.containers import Instance, emit_instance
from occtwrap.overloads import select
from occtwrap.type_names import normalize_index_types


def run(arguments):
    workspace = Path(__file__).resolve().parents[1]
    output = arguments.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    field_index = normalize_index_types(read_json(arguments.field_index))
    if field_index['status'] != 'indexed_not_generated_or_compiled':
        raise ValueError('A successful actual field declaration/traits index is required.')
    indexed_headers = field_index.get('source_headers', field_index.get('header_inputs', []))
    fixture_header = next((row for row in indexed_headers if row['include'] == 'Fixture.hxx'), None)
    if fixture_header is None or fixture_header['sha256'] != sha256(workspace / 'tests/SwigMemberFixture/Fixture.hxx'):
        raise ValueError('Field declaration measurements do not match the current native fixture header.')
    field_records = {row['qualified_name']: Record.from_json(row) for row in field_index['records']}
    def attach_fields(record):
        source = field_records[record.qualified_name]
        if not source.field_declarations or any(item.canonical_type is None or item.readable is None or item.writable is None for item in source.field_declarations):
            raise ValueError('Actual canonical field identities and read/write expression measurements are required: ' + record.qualified_name)
        record.fields = source.fields
        record.field_declarations = source.field_declarations
    point = Record("Point", "Point", "Point.hxx", "Foundation", copyable=True)
    constructor = Method("Point", "CXXConstructorDecl", "", [Parameter("x", "double", "0")], "Point::Point(double=0)")
    x = Method("X", "CXXMethodDecl", "double", [], "Point::X() const", const=True)
    native_type = Method('GetType', 'CXXMethodDecl', 'int', [], 'Point::GetType() const', const=True)
    child = Method("Child", "CXXMethodDecl", "const Point &", [], "Point::Child() const", const=True)
    equal = Method("IsEqual", "CXXMethodDecl", "bool", [Parameter("other", "const Point &")], "Point::IsEqual(const Point &) const", const=True)
    static_equal = Method("IsEqual", "CXXMethodDecl", "bool", [Parameter("first", "const Point &"), Parameter("second", "const Point &")], "Point::IsEqual(const Point &,const Point &)", static=True)
    support = []
    nested_enums = [
        {'name': 'Point::Kind', 'nested': True, 'scoped': True, 'fixed_underlying_type': 'unsigned short',
         'members': [{'name': 'Low', 'value': 0}, {'name': 'High', 'value': 65535}]},
        {'name': 'EnumOwner::Phase', 'nested': True, 'scoped': False,
         'members': [{'name': 'Waiting', 'value': -17}, {'name': 'Finished', 'value': 23}]},
        {'name': 'OtherEnumOwner::Phase', 'nested': True, 'scoped': False,
         'members': [{'name': 'Waiting', 'value': -31}, {'name': 'Finished', 'value': 47}]},
        {'name': 'EnumOwner::Flags', 'nested': True, 'scoped': True, 'fixed_underlying_type': 'unsigned long long',
         'members': [{'name': 'Zero', 'value': 0}, {'name': 'High', 'value': 2**63}, {'name': 'All', 'value': 2**64-1}]}]
    nested_policy = Policy({'exclude_types': [], 'type_policy': {'transient_root': 'Transient'}}, [point], nested_enums)
    kind_method = Method('RoundTripKind', 'CXXMethodDecl', 'Point::Kind',
                         [Parameter('input', 'const Point::Kind &'), Parameter('output', 'Point::Kind &')],
                         'Point::RoundTripKind(const Point::Kind &,Point::Kind &) const', const=True)
    kind_binding = nested_policy.method(point, kind_method)
    if kind_binding.reason:
        raise ValueError('Nested enum fixture rejected: ' + kind_binding.reason)
    conversions = []
    for result in ('bool', 'double', 'Point::Kind'):
        method = Method('operator ' + ('Kind' if result == 'Point::Kind' else result), 'CXXConversionDecl', result, [],
                        'Point::operator ' + result + '() const', const=True)
        binding = nested_policy.method(point, method)
        if binding.reason: raise ValueError('Conversion fixture rejected: ' + binding.reason)
        conversions.append(binding)
    operators = []
    for operator, result, parameters in [('operator+', 'Point', [Parameter('other', 'const Point &')]),
                                         ('operator-', 'Point', []), ('operator*', 'Point', [Parameter('scalar', 'double')]),
                                         ('operator+=', 'Point &', [Parameter('other', 'const Point &')]),
                                         ('operator==', 'bool', [Parameter('other', 'const Point &')]),
                                         ('operator()', 'const Point &', []),
                                         ('operator()', 'double', [Parameter('scale', 'double')]),
                                         ('operator/', 'Point', [Parameter('scalar', 'double')])]:
        method = Method(operator, 'CXXMethodDecl', result, parameters,
                        'Point::'+operator+'('+','.join(parameter.type for parameter in parameters)+')', const=operator!='operator+=')
        binding = Policy({'exclude_types': [], 'type_policy': {'transient_root': 'Transient'}}, [point], []).method(point, method)
        if binding.reason:
            raise ValueError('Operator category fixture rejected: ' + binding.reason)
        operators.append(binding)
    foundation = [line for enum in nested_enums for line in emit_enum(enum)]
    foundation += _value(point, [BindingMethod(constructor, "", constructor.parameters), BindingMethod(x, "double", []), BindingMethod(native_type, 'int', []),
                                BindingMethod(child, "Point", [], copy_return=True),
                                BindingMethod(equal, "bool", equal.parameters),
                                BindingMethod(static_equal, "bool", static_equal.parameters), kind_binding, *operators, *conversions], {}, support, "OCCTBinding::DefaultOwnerPolicy")
    source = Record('PointSource', 'PointSource', 'Fixture.hxx', 'Foundation')
    source_policy = Policy({'exclude_types': [], 'type_policy': {'transient_root':'Transient'}}, [point, source], [])
    source_ctor = Method('PointSource', 'CXXConstructorDecl', '', [Parameter('x','double')], 'PointSource::PointSource(double)')
    source_conversion = Method('operator const Point &', 'CXXConversionDecl', 'const Point &', [],
                               'PointSource::operator const Point &() const &', const=True, ref_qualifier='&')
    foundation += _value(source, [source_policy.method(source, source_ctor), source_policy.method(source, source_conversion)], {}, support, 'OCCTBinding::DefaultOwnerPolicy')
    vector = Record('gp_Vec', 'gp_Vec', 'gp_Vec.hxx', 'Foundation')
    transform = Record('gp_Trsf', 'gp_Trsf', 'gp_Trsf.hxx', 'Foundation', default_constructible=True)
    translation = Record('gce_MakeTranslation', 'gce_MakeTranslation', 'gce_MakeTranslation.hxx', 'Geometry')
    kernel_policy = Policy({'exclude_types': [], 'type_policy': {'transient_root':'Transient'}}, [vector, transform, translation], [])
    vector_ctor = Method('gp_Vec', 'CXXConstructorDecl', '', [Parameter(name,'double') for name in ('x','y','z')], 'gp_Vec::gp_Vec(double,double,double)')
    matrix_value = Method('Value', 'CXXMethodDecl', 'double', [Parameter('row','int'),Parameter('column','int')], 'gp_Trsf::Value(int,int) const', const=True)
    foundation += _value(vector, [kernel_policy.method(vector, vector_ctor)], {}, support, 'OCCTBinding::DefaultOwnerPolicy')
    foundation += _value(transform, [kernel_policy.method(transform, matrix_value)], {}, support, 'OCCTBinding::DefaultOwnerPolicy')
    matrix = Record('gp_Mat', 'gp_Mat', 'gp_Mat.hxx', 'Foundation')
    matrix_policy = Policy({'exclude_types': [], 'type_policy': {'transient_root': 'Transient'}}, [matrix], [])
    matrix_parameters = [Parameter('a'+str(row)+str(column), 'double') for row in range(1, 4) for column in range(1, 4)]
    matrix_methods = [
        Method('gp_Mat', 'CXXConstructorDecl', '', matrix_parameters, 'gp_Mat::gp_Mat('+','.join('double' for _ in matrix_parameters)+')'),
        Method('operator()', 'CXXMethodDecl', 'const double &', [Parameter('row', 'int'), Parameter('column', 'int')],
               'gp_Mat::operator()(int,int) const', const=True),
        Method('SetValue', 'CXXMethodDecl', 'void', [Parameter('row', 'int'), Parameter('column', 'int'), Parameter('value', 'double')],
               'gp_Mat::SetValue(int,int,double)')]
    matrix_bindings = [matrix_policy.method(matrix, method) for method in matrix_methods]
    if any(binding.reason for binding in matrix_bindings):
        raise ValueError('Real OCCT call operator fixture rejected')
    foundation += _value(matrix, matrix_bindings, {}, support, 'OCCTBinding::DefaultOwnerPolicy')
    normal_enums = [
        {'name': 'CSLib_DerivativeStatus', 'members': [
            {'name': name, 'value': value} for value, name in enumerate([
                'CSLib_Done', 'CSLib_D1uIsNull', 'CSLib_D1vIsNull', 'CSLib_D1IsNull',
                'CSLib_D1uD1vRatioIsNull', 'CSLib_D1vD1uRatioIsNull', 'CSLib_D1uIsParallelD1v'])]},
        {'name': 'CSLib_NormalStatus', 'members': [
            {'name': name, 'value': value} for value, name in enumerate([
                'CSLib_Singular', 'CSLib_Defined', 'CSLib_InfinityOfSolutions', 'CSLib_D1NuIsNull',
                'CSLib_D1NvIsNull', 'CSLib_D1NIsNull', 'CSLib_D1NuNvRatioIsNull',
                'CSLib_D1NvNuRatioIsNull', 'CSLib_D1NuIsParallelD1Nv'])]},
    ]
    direction = Record('gp_Dir', 'gp_Dir', 'gp_Dir.hxx', 'Foundation', default_constructible=True)
    normal = Record('CSLib', 'CSLib', 'CSLib.hxx', 'Foundation')
    normal_policy = Policy({'exclude_types': [], 'type_policy': {'transient_root': 'Transient'}},
                           [vector, direction, normal], normal_enums)
    foundation += [line for enum in normal_enums for line in emit_enum(enum)]
    coordinate_methods = [Method(name, 'CXXMethodDecl', 'double', [], 'gp_Dir::'+name+'() const', const=True)
                          for name in ('X', 'Y', 'Z')]
    foundation += _value(direction, [normal_policy.method(direction, method) for method in coordinate_methods],
                         {}, support, 'OCCTBinding::DefaultOwnerPolicy')
    normal_bindings = []
    for enum in normal_enums:
        parameters = [Parameter('first', 'const gp_Vec &'), Parameter('second', 'const gp_Vec &'),
                      Parameter('tolerance', 'double'), Parameter('status', enum['name']+' &'),
                      Parameter('direction', 'gp_Dir &')]
        method = Method('Normal', 'CXXMethodDecl', 'void', parameters,
                        'CSLib::Normal('+','.join(p.type for p in parameters)+')', static=True)
        normal_bindings.append(normal_policy.method(normal, method))
    rejected_overloads = []
    normal_bindings = select(normal_bindings, 'Foundation', 'CSLib', 'win-x64', rejected_overloads,
                              enums=normal_policy.enums)
    if rejected_overloads or len(normal_bindings) != 2 or any(binding.reason for binding in normal_bindings):
        raise ValueError('Real OCCT enum overload fixture rejected')
    foundation += _value(normal, normal_bindings, {}, support, 'OCCTBinding::DefaultOwnerPolicy')
    translation_ctor = Method('gce_MakeTranslation', 'CXXConstructorDecl', '', [Parameter('vector','const gp_Vec &')], 'gce_MakeTranslation::gce_MakeTranslation(const gp_Vec &)')
    translation_conversion = Method('operator gp_Trsf', 'CXXConversionDecl', 'gp_Trsf', [], 'gce_MakeTranslation::operator gp_Trsf() const', const=True)
    kernel_bindings = [kernel_policy.method(translation, method) for method in (translation_ctor, translation_conversion)]
    if any(binding.reason for binding in kernel_bindings): raise ValueError('Real OCCT conversion category rejected')
    kernel_geometry = _value(translation, kernel_bindings, {}, support, 'OCCTBinding::DefaultOwnerPolicy')
    flags = Record('FlagsValue','FlagsValue','Fixture.hxx','Foundation')
    flags_policy = Policy({'exclude_types':[],'type_policy':{'transient_root':'Transient'}},[flags],[])
    flag_methods = [Method('FlagsValue','CXXConstructorDecl','',[Parameter('input','unsigned int')],'FlagsValue::FlagsValue(unsigned int)'),
                    Method('Bits','CXXMethodDecl','unsigned int',[],'FlagsValue::Bits() const',const=True)]
    for native, result, parameters, const in [
        ('operator=','FlagsValue &',[Parameter('other','const FlagsValue &')],False),
        ('operator&','FlagsValue',[Parameter('other','const FlagsValue &')],True),
        ('operator&=','FlagsValue &',[Parameter('other','const FlagsValue &')],False),
        ('operator<<','FlagsValue',[Parameter('amount','int')],True),
        ('operator>>','FlagsValue',[Parameter('amount','int')],True),
        ('operator<<=','FlagsValue &',[Parameter('amount','int')],False),
        ('operator>>=','FlagsValue &',[Parameter('amount','int')],False),
        ('operator++','FlagsValue &',[],False),('operator++','FlagsValue',[Parameter('marker','int')],False),
        ('operator--','FlagsValue &',[],False),('operator--','FlagsValue',[Parameter('marker','int')],False)]:
        flag_methods.append(Method(native,'CXXMethodDecl',result,parameters,
                                   'FlagsValue::'+native+'('+','.join(p.type for p in parameters)+')'+(' const' if const else ''),const=const))
    flag_bindings = [flags_policy.method(flags, method) for method in flag_methods]
    if any(binding.reason for binding in flag_bindings): raise ValueError('Flags operator category rejected')
    foundation += _value(flags,flag_bindings,{},support,'OCCTBinding::DefaultOwnerPolicy')
    for probe in (Record('DisposeProbe', 'DisposeProbe', 'Fixture.hxx', 'Foundation', default_constructible=True, copyable=False),
                  Record('DerivedDisposeProbe', 'DerivedDisposeProbe', 'Fixture.hxx', 'Foundation', bases=['DisposeProbe'], default_constructible=True, copyable=False)):
        foundation += _value(probe, [], {'retained_value_owners': {probe.name: 'fixture'}}, support, 'OCCTBinding::DefaultOwnerPolicy')
    transient = Record("Transient", "Transient", "Transient.hxx", "Geometry", transient=True)
    attach_fields(transient)
    transient.methods = [Method('Value', 'CXXMethodDecl', 'int', [Parameter('hidden', 'int', '0')], 'Transient::Value(int) const', access='private', const=True)]
    create = Method("Transient", "CXXConstructorDecl", "", [Parameter("value", "int")], "Transient::Transient(int)")
    read = Method("Value", "CXXMethodDecl", "int", [], "Transient::Value() const", const=True)
    same = Method("IsSame", "CXXMethodDecl", "bool", [Parameter("other", "const opencascade::handle<Transient> &")],
                  "Transient::IsSame(const opencascade::handle<Transient> &)")
    policy = Policy({"exclude_types": [], "type_policy": {"transient_root": "Transient"}}, [transient], [])
    handle_conversion = Method('operator int', 'CXXConversionDecl', 'int', [], 'Transient::operator int() const', const=True)
    handle_call = Method('operator()', 'CXXMethodDecl', 'int', [Parameter('delta', 'int')], 'Transient::operator()(int) const', const=True)
    geometry = _handle(transient, [BindingMethod(create, "", create.parameters), BindingMethod(read, "int", []), BindingMethod(same, "bool", same.parameters), policy.method(transient, handle_conversion), policy.method(transient, handle_call), *policy.field_methods(transient)],
                       policy, support, "OCCTBinding::DefaultOwnerPolicy")
    geometry += kernel_geometry
    static_only = Record('StaticOnly', 'StaticOnly', 'Fixture.hxx', 'Geometry', heap_deletable=False)
    static_only.methods = [
        Method('Echo', 'CXXMethodDecl', 'int', [], 'StaticOnly::Echo()', static=True),
        Method('Echo', 'CXXMethodDecl', 'int', [Parameter('hidden', 'int', '0')], 'StaticOnly::Echo(int)', static=True, access='private'),
        Method('Copy', 'CXXMethodDecl', 'Point', [Parameter('value', 'const Point &')], 'StaticOnly::Copy(const Point &)', static=True),
        Method('Borrow', 'CXXMethodDecl', 'const Point &', [Parameter('value', 'const Point &')], 'StaticOnly::Borrow(const Point &)', static=True),
        Method('Fail', 'CXXMethodDecl', 'void', [Parameter('fail', 'bool')], 'StaticOnly::Fail(bool)', static=True)]
    attach_fields(static_only)
    static_policy = Policy({'exclude_types': [], 'type_policy': {'transient_root': 'Transient'}}, [point, static_only], [])
    if not static_policy.can_static_facade(static_only):
        raise ValueError('Non-owning static facade was not admitted')
    static_bindings = [static_policy.method(static_only, method) for method in static_only.methods if method.access == 'public']
    static_bindings += static_policy.field_methods(static_only)
    if any(binding.reason for binding in static_bindings):
        raise ValueError('Static facade fixture rejected')
    geometry += _namespace({'name': 'StaticOnly', 'module': 'Geometry'}, static_bindings, support, static_owner=static_only)
    hidden = Method('Run', 'CXXMethodDecl', 'int', [Parameter('hidden', 'int', '0')], 'CallProbe::Run(int)', access='private')
    run_method = Method('Run', 'CXXMethodDecl', 'int', [], 'CallProbe::Run()')
    call_probe = Record('CallProbe', 'CallProbe', 'Fixture.hxx', 'Foundation', default_constructible=True, copyable=False, methods=[hidden, run_method])
    foundation += _value(call_probe, [BindingMethod(run_method, 'int', [])], {}, support, 'OCCTBinding::DefaultOwnerPolicy')
    derived_type = Method('GetType', 'CXXMethodDecl', 'int', [], 'DerivedCallProbe::GetType() const', const=True)
    foundation += _value(Record('DerivedCallProbe', 'DerivedCallProbe', 'Fixture.hxx', 'Foundation', bases=['CallProbe'], default_constructible=True, copyable=False), [BindingMethod(derived_type, 'int', [])], {}, support, 'OCCTBinding::DefaultOwnerPolicy')
    view_read = Method('Value', 'CXXMethodDecl', 'int', [], 'AbstractViewProbe::Value() const', const=True, abstract=True)
    foundation += _value(Record('AbstractViewProbe', 'AbstractViewProbe', 'Fixture.hxx', 'Foundation', abstract=True, copyable=False), [BindingMethod(view_read, 'int', [])], {}, support, 'OCCTBinding::DefaultOwnerPolicy')
    foundation += _value(Record('ConcreteViewProbe', 'ConcreteViewProbe', 'Fixture.hxx', 'Foundation', bases=['AbstractViewProbe'], default_constructible=True, copyable=False), [], {}, support, 'OCCTBinding::DefaultOwnerPolicy')
    foundation += ['%inline %{ int FixtureViewDestructions() { return ConcreteViewProbe::Destroyed; } %}']
    foundation += ['enum Phase { Idle = -2, Done = 3 };']
    foundation += ['%inline %{ long long FixtureLargeDefaultLow() { return static_cast<long long>(LargeDefaultLow); } '
                   'long long FixtureLargeDefaultHigh() { return static_cast<long long>(LargeDefaultHigh); } '
                   'long long FixtureLargeDefaultAll() { return static_cast<long long>(LargeDefaultAll); } %}']
    wide_enums = [
        {'name':'WideUnsigned','scoped':True,'fixed_underlying_type':'unsigned long long','members':[{'name':'Zero','value':0},{'name':'High','value':2**63},{'name':'All','value':2**64-1}]},
        {'name':'WideSigned','scoped':True,'fixed_underlying_type':'long long','members':[{'name':'Low','value':-(2**63)},{'name':'Negative','value':-7},{'name':'High','value':2**63-1}]},
        {'name':'ByteMode','scoped':True,'fixed_underlying_type':'unsigned char','members':[{'name':'Low','value':0},{'name':'High','value':255}]},
        {'name':'SignedByteMode','scoped':True,'fixed_underlying_type':'signed char','members':[{'name':'Low','value':-128},{'name':'High','value':127}]},
        {'name':'ShortMode','scoped':True,'fixed_underlying_type':'short','members':[{'name':'Low','value':-32768},{'name':'High','value':32767}]},
        {'name':'UnsignedShortMode','scoped':True,'fixed_underlying_type':'unsigned short','members':[{'name':'Low','value':0},{'name':'High','value':65535}]},
        {'name':'UnsignedIntMode','scoped':True,'fixed_underlying_type':'unsigned int','members':[{'name':'Low','value':0},{'name':'High','value':2**32-1}]}]
    measured_functions = []
    if arguments.enum_abi_index:
        measured = {item['name']: item for item in read_json(arguments.enum_abi_index)['enums']}
        for name, function in [('BoolMode', 'RoundTripBool'), ('CharacterMode', 'RoundTripCharacter'),
                               ('LargeDefaultMode', 'RoundTripLargeDefault')]:
            item = measured[name]
            if not item.get('measured_abi'):
                raise ValueError('An actual compiler enum storage measurement is required for ' + name)
            wide_enums.append(item)
            measured_functions.append((name, function))
        if not measured['AliasMode'].get('anonymous_typedef') or not measured['AliasMode'].get('measured_abi'):
            raise ValueError('Actual anonymous enum typedef identity and ABI measurement are required')
        wide_enums.append(measured['AliasMode'])
        for item in nested_enums + wide_enums:
            if item['name'] in measured:
                item['measured_abi'] = measured[item['name']]['measured_abi']
    for enum in wide_enums:
        foundation += emit_enum(enum)
    foundation += emit_instance(Instance('NCollection_Sequence<int>', 'NCollection_Sequence', 'int', 'IntSequence', 'Foundation', []), 'OCCTBinding::DefaultOwnerPolicy')
    geometry += emit_instance(Instance('NCollection_DataMap<int, Phase>', 'NCollection_DataMap', 'Phase', 'PhaseMap', 'Geometry', [], key_type='int', snapshot='NCollection_Sequence<int>'), 'OCCTBinding::DefaultOwnerPolicy')
    geometry += emit_instance(Instance('NCollection_DataMap<int, WideUnsigned>', 'NCollection_DataMap', 'WideUnsigned', 'WideMap', 'Geometry', [], key_type='int', snapshot='NCollection_Sequence<int>'), 'OCCTBinding::DefaultOwnerPolicy')
    alias_list = Instance('NCollection_List<AliasMode>', 'NCollection_List', 'AliasMode', 'AliasModeList', 'Geometry', [])
    geometry += emit_instance(alias_list, 'OCCTBinding::DefaultOwnerPolicy')
    field_bag = field_records['FieldBag']
    native_fields = field_records['BRepGraphInc::BaseDef']
    field_bag.module = native_fields.module = 'Geometry'
    fields_policy = Policy({'exclude_types': [], 'type_policy': {'transient_root': 'Transient'}},
                          [point, transient, field_bag, native_fields], wide_enums)
    fields_policy.containers = {'NCollection_Sequence<int>': Instance('NCollection_Sequence<int>', 'NCollection_Sequence', 'int', 'IntSequence', 'Foundation', [])}
    field_bindings = fields_policy.field_methods(field_bag)
    if {b.method.field_name for b in field_bindings if b.reason} != {'Raw'}:
        raise ValueError('Unexpected field fixture rejection: ' + str([(b.method.signature, b.reason) for b in field_bindings if b.reason]))
    field_bindings = [b for b in field_bindings if not b.reason]
    constructors = [fields_policy.method(field_bag, m) for m in field_bag.methods if m.kind == 'CXXConstructorDecl' and not m.parameters]
    if len(constructors) != 1 or constructors[0].reason:
        raise ValueError('Actual field fixture constructor was not admitted')
    geometry += _value(field_bag, [*constructors, *field_bindings], {}, support, 'OCCTBinding::DefaultOwnerPolicy')
    geometry += ['%rename(BRepGraphInc_BaseDef) BRepGraphInc::BaseDef;']
    geometry += _value(native_fields, fields_policy.field_methods(native_fields), {}, support, 'OCCTBinding::DefaultOwnerPolicy')
    free = Method("Twice", "FunctionDecl", "double", [Parameter("x", "double")], "Math::Twice(double)", static=True)
    fill = Method("Fill", "FunctionDecl", "void", [Parameter("output", "opencascade::handle<Transient> &")], "Math::Fill(opencascade::handle<Transient> &)", static=True)
    character = Method('EchoCharacter', 'FunctionDecl', 'char', [Parameter('value', 'char'), Parameter('output', 'char &')], 'Math::EchoCharacter(char, char &)', static=True)
    enum_method = Method('RoundTripPhase', 'FunctionDecl', 'Phase', [Parameter('input', 'const Phase &'), Parameter('output', 'Phase &')],
                         'Math::RoundTripPhase(const Phase &, Phase &)', static=True)
    enum_policy = Policy({"exclude_types": [], "type_policy": {"transient_root": "Transient"}}, [],
                         [{"name": "Phase", "members": [{"name": "Idle", "value": -2}, {"name": "Done", "value": 3}]}])
    enum_binding = enum_policy.method(None, enum_method)
    if enum_binding.reason:
        raise ValueError('Enum reference policy rejected the runtime fixture: ' + enum_binding.reason)
    wide_policy = Policy({"exclude_types":[],"type_policy":{"transient_root":"Transient"}},[],wide_enums)
    wide_bindings = []
    for enum, function in [('WideUnsigned','RoundTripWideUnsigned'),('WideSigned','RoundTripWideSigned'),('ByteMode','RoundTripByte'),
                           ('SignedByteMode','RoundTripSignedByte'),('ShortMode','RoundTripShort'),
                           ('UnsignedShortMode','RoundTripUnsignedShort'),('UnsignedIntMode','RoundTripUnsignedInt'), *measured_functions]:
        parameters=[Parameter('input','const '+enum+' &'),Parameter('output',enum+' &')]
        method=Method(function,'FunctionDecl',enum,parameters,'Math::'+function+'(const '+enum+' &,'+enum+' &)',static=True)
        binding=wide_policy.method(None,method)
        if binding.reason:raise ValueError('Wide enum fixture rejected: '+binding.reason)
        wide_bindings.append(binding)
    for enum, function in [('EnumOwner::Phase', 'RoundTripNestedPhase'), ('EnumOwner::Flags', 'RoundTripNestedFlags'),
                           ('OtherEnumOwner::Phase', 'RoundTripOtherNestedPhase')]:
        parameters = [Parameter('input', 'const ' + enum + ' &'), Parameter('output', enum + ' &')]
        method = Method(function, 'FunctionDecl', enum, parameters, 'Math::' + function + '(const ' + enum + ' &,' + enum + ' &)', static=True)
        binding = nested_policy.method(None, method)
        if binding.reason:
            raise ValueError('Cross-module nested enum fixture rejected: ' + binding.reason)
        wide_bindings.append(binding)
    overload_policy = Policy({'exclude_types': [], 'type_policy': {'transient_root': 'Transient'}}, [],
                             [*nested_enums, *wide_enums, {'name': 'Phase', 'members': [{'name': 'Idle', 'value': -2}, {'name': 'Done', 'value': 3}]}])
    overload_bindings = []
    for spelling in ('Phase &', 'OtherEnumOwner::Phase &', 'WideUnsigned &', 'EnumOwner::Flags &',
                     'int &', 'unsigned long long &'):
        method = Method('EnumOverload', 'FunctionDecl', 'int', [Parameter('value', spelling)],
                        'Math::EnumOverload('+spelling+')', static=True)
        overload_bindings.append(overload_policy.method(None, method))
    overload_bindings = select(overload_bindings, 'Geometry', 'Math', 'win-x64', rejected_overloads,
                                enums=overload_policy.enums)
    if rejected_overloads or len(overload_bindings) != 6 or any(binding.reason for binding in overload_bindings):
        raise ValueError('Cross-module enum overload fixture rejected')
    alias_policy = Policy({'exclude_types': [], 'type_policy': {'transient_root': 'Transient'}}, [], wide_enums)
    alias_policy.containers = {alias_list.cpp_type: alias_list}
    alias_bindings = []
    for raw in next(row for row in field_index['scopes'] if row['name'] == 'Math')['methods']:
        if raw['name'] in ('AliasList', 'AliasListRef'):
            method = Method(**{**raw, 'parameters': [Parameter(**p) for p in raw['parameters']]})
            alias_bindings.append(alias_policy.method(None, method))
    if len(alias_bindings) != 2 or any(binding.reason for binding in alias_bindings):
        raise ValueError('Actual anonymous-enum container return fixture was not admitted')
    geometry += _namespace({"name": "Math", "module": "Geometry"}, [BindingMethod(free, "double", free.parameters), BindingMethod(fill, "void", fill.parameters), BindingMethod(character, 'char', character.parameters), enum_binding, *wide_bindings, *overload_bindings, *alias_bindings], support)
    plan = {"abi_fingerprint": "synthetic-member-fixture", "members": support, "modules": [{"name": name, "bridge": f"OCCT.Wrapper.{name}.Native"} for name in ("Foundation", "Geometry")]}
    write_json(output / "binding-plan.json", plan)
    includes = ['%include "common/AutoSafety.i"', '%include "common/Scalars.i"', '%include "common/Containers.i"', '%{\n#include "Fixture.hxx"\n#include "BindingOwners.hxx"\n%}']
    interfaces = {"Foundation": ["%module OCCTFoundation", *includes, '%include "std_string.i"', "%nodefaultctor;", "%nodefaultdtor;", *foundation,
                                 '%inline %{ void OcctWrapperBeginMemberTrace() { OCCTBinding::BeginMemberTrace(); } std::string OcctWrapperEndMemberTrace() { return OCCTBinding::EndMemberTrace(); } '
                                 'void FixtureTypeMismatch() { throw Standard_TypeMismatch("fixture mismatch"); } void FixtureNullObject() { throw Standard_NullObject("fixture null"); } '
                                 'bool FixtureRegistryEmpty() { auto counts = OCCTBinding::GetRegistryStatistics(); return counts.proxies == 0 && counts.identities == 0 && counts.ownerReferences == 0; } %}'],
                  "Geometry": ["%module OCCTGeometry", *includes, '%include "common/Handle.i"', '%import "Foundation.i"', "class Transient;", *geometry]}
    commands = []
    try:
        for name, lines in interfaces.items():
            interface = output / f"{name}.i"
            interface.write_text("\n".join(lines) + "\n", encoding="utf-8")
            cs, cpp = output / "csharp" / name, output / "cpp" / name
            cs.mkdir(parents=True)
            cpp.mkdir(parents=True)
            command = [str(arguments.swig.resolve()), "-c++", "-csharp", "-xmlout", str(output / f"swig-{name}.xml"),
                       "-I" + str(workspace / "generator/interfaces"), "-I" + str(output), "-namespace", "OCCT",
                       "-dllimport", f"OCCT.Wrapper.{name}.Native", "-outdir", str(cs), "-o", str(cpp / f"{name}_wrap.cxx"), str(interface)]
            with (output / f"swig-{name}.log").open("wb") as stream:
                process = subprocess.run(command, cwd=workspace, env={**os.environ, "SWIG_LIB": str(arguments.swig_lib.resolve())},
                                         stdout=stream, stderr=subprocess.STDOUT, check=False)
            commands.append({"command": command, "exit_code": process.returncode})
            if process.returncode:
                raise RuntimeError("SWIG fixture failed for " + name)
        report = generated(plan, output, output)
        write_json(output / "generated-members.json", report)
        if report["status"] != "generated_members_attributed":
            raise ValueError("Real SWIG output did not preserve all admitted variant identities.")
        # Optional next step: build the generated proxy assemblies and inspect
        # their IL. This script itself still never compiles or loads native code.
        for name in interfaces:
            references = ('<Compile Include="' + escape(str(workspace / "managed/OCCT.Wrapper.Foundation/BindingMemberAttribute.cs")) + '" />'
                          '<InternalsVisibleTo Include="OCCT.Wrapper.Geometry" />') if name == "Foundation" else '<ProjectReference Include="../Foundation/OCCT.Wrapper.Foundation.csproj" />'
            project = '<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><TargetFramework>net10.0</TargetFramework><Nullable>disable</Nullable></PropertyGroup><ItemGroup>' + references + '</ItemGroup></Project>\n'
            (output / "csharp" / name / f"OCCT.Wrapper.{name}.csproj").write_text(project, encoding="utf-8")
        print("Real SWIG source attribution passed:", report["counts"])
    finally:
        write_json(output / "commands.json", {"swig_sha256": sha256(arguments.swig), "commands": commands,
                                              "scope": "Synthetic category fixture only; not OCCT coverage or native compilation"})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--swig", type=Path, required=True)
    parser.add_argument("--swig-lib", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument('--enum-abi-index', type=Path, help='Actual Clang enum index with measured_abi; enables measured bool/char/default-wide enum categories')
    parser.add_argument('--field-index', type=Path, required=True, help='Actual Clang field declarations, canonical types and read/write expression measurements')
    run(parser.parse_args())
