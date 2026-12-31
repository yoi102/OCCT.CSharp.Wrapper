"""Source-qualified native virtual callback families and scoped protected views.

Only transport/state access is generated here. Interval selection, repair and
CAD integration stay in the consumer. No default Compute replaces a callback.
"""
from pathlib import Path
from .model import read_json, sha256, platform_config
from .collection_iterators import declaration
from .source import cmake_list
from .ownership import lifetime_features

FAMILY = [('Curve2d', 'ShapeUpgrade_SplitCurve2d', 'Geom2d_Curve', 1),
          ('Curve3d', 'ShapeUpgrade_SplitCurve3d', 'Geom_Curve', 2),
          ('Surface', 'ShapeUpgrade_SplitSurface', 'Geom_Surface', 3)]


def snapshot(record):
    return {'bases': record['bases'], 'storage_bases': record['storage_bases'],
            'storage_complete': record['storage_complete'],
            'fields': {row['name']: row['canonical_type'] for row in record['storage_fields']},
            'methods': sorted(({**declaration(method), 'virtual_method': method['virtual_method']}
                               for method in record['methods']), key=lambda row: row['signature'])}


def qualify(index, discovery, config):
    if not config.get('scoped_virtual_callbacks'):
        return []
    manifest = read_json(platform_config('scoped-callbacks.json', config.get('rid', 'win-x64')))
    records = {row['qualified_name']: row for row in index['records']}
    headers = {row['include']: row for row in discovery['headers']}
    if not any(name in records for _, name, _, _ in FAMILY):
        return []
    for original in manifest['originals']:
        record = records.get(original['type'])
        if not record or record['module'] != 'Modeling' or snapshot(record) != original['snapshot']:
            raise ValueError('Scoped callback native layout/inheritance/virtual declarations changed: ' + original['type'])
        header = headers.get(original['type'] + '.hxx')
        if not header:
            raise ValueError('Scoped callback original header absent')
        for source in original['sources']:
            path = Path(header['path']).with_name(source['file'])
            if (Path(source['file']).name != source['file'] or path.is_symlink()
                    or source['file'] not in cmake_list(path.parent / 'FILES.cmake', 'OCCT_' + header['package'] + '_FILES')
                    or sha256(path) != source['sha256']):
                raise ValueError('Scoped callback original lifecycle source changed: ' + source['file'])
    if manifest['family'] != [{'category': short, 'type': native, 'geometry': geometry, 'kind': kind}
                              for short, native, geometry, kind in FAMILY]:
        raise ValueError('Scoped callback family dispatch identities changed')
    return manifest['family']


def _state_methods(native, geometry, surface):
    hseq = 'opencascade::handle<NCollection_HSequence<double>>'
    if not surface:
        return [(f'opencascade::handle<{geometry}>', 'Curve', '', 'return object.CallbackGeometry();'),
                (hseq, 'SplitValues', '', 'return object.CallbackSplits();'),
                ('void', 'SetSplitValues', f'const {hseq}& values', 'if (values.IsNull()) throw std::invalid_argument("Null split values"); object.SetSplitValues(values);'),
                ('int', 'NbCurves', '', 'return object.CallbackCount();'),
                ('void', 'SetNbCurves', 'int value', 'object.SetCallbackCount(value);'),
                ('int', 'StatusCode', '', 'return object.CallbackStatus();'),
                ('void', 'SetStatusCode', 'int value', 'object.SetCallbackStatus(value);'),
                ('void', 'ComputeBase', '', 'object.ShapeUpgrade_SplitCurve::Compute();')]
    return [(f'opencascade::handle<{geometry}>', 'Surface', '', 'return object.CallbackGeometry();'),
            *[(hseq, axis + 'SplitValues', '', f'return object.Callback{axis}Splits();') for axis in ('U', 'V')],
            *[('void', 'Set' + axis + 'SplitValues', f'const {hseq}& values', f'if (values.IsNull()) throw std::invalid_argument("Null split values"); object.Set{axis}SplitValues(values);') for axis in ('U', 'V')],
            *[(result, name, parameters, body) for axis in ('Row', 'Col') for result, name, parameters, body in (
                ('int', 'NbResulting' + axis, '', f'return object.Callback{axis}();'),
                ('void', 'SetNbResulting' + axis, 'int value', f'object.SetCallback{axis}(value);'))],
            ('int', 'StatusCode', '', 'return object.CallbackStatus();'),
            ('void', 'SetStatusCode', 'int value', 'object.SetCallbackStatus(value);'),
            ('void', 'ComputeBase', 'bool segment', 'object.ShapeUpgrade_SplitSurface::Compute(segment);')]


def native_source(contracts):
    out = ['#pragma once', '#include "ScopedCallbacks.hxx"', '#include <stdexcept>',
           '#include <ShapeUpgrade_SplitCurve2d.hxx>', '#include <ShapeUpgrade_SplitCurve3d.hxx>',
           '#include <ShapeUpgrade_SplitSurface.hxx>', '#include <Geom_Surface.hxx>',
           'namespace OCCTBinding {']
    factories = []
    for row in contracts:
        short, native, geometry, kind = (row[key] for key in ('category', 'type', 'geometry', 'kind'))
        surface = short == 'Surface'
        bridge, state = short + 'ScopedTool', native + 'CallbackState'
        out += [f'class {bridge} final : public ::{native} {{',
                '  std::shared_ptr<ScopedCallbackControl> callback;', 'public:',
                f'  {bridge}() : callback(CreateScopedCallbackControl({kind})) {{}}',
                '  ScopedCallbackId RegistrationId() const noexcept { return callback->id; }',
                f'  void Compute({"const bool segment" if surface else ""}) override {{',
                f'    if ({"mySurface.IsNull() || myUSplitValues.IsNull() || myVSplitValues.IsNull()" if surface else "myCurve.IsNull() || mySplitValues.IsNull()"}) throw ScopedCallbackInvalidState();',
                '    ScopedCallbackFrame frame(callback, *this);',
                f'    frame.Dispatch({"segment" if surface else "false"});']
        if surface:
            out += ['    if (myUSplitValues->Length() < 2 || myVSplitValues->Length() < 2 ||',
                    '        myNbResultingRow != myUSplitValues->Length() - 1 || myNbResultingCol != myVSplitValues->Length() - 1)',
                    '      throw std::logic_error("Callback surface split counts do not match its current split values");']
        else:
            out += ['    if (mySplitValues->Length() < 2 || myNbCurves != mySplitValues->Length() - 1)',
                    '      throw std::logic_error("Callback curve split count does not match its current split values");']
        out += ['  }', f'  opencascade::handle<{geometry}> CallbackGeometry() const {{ return {"mySurface" if surface else "myCurve"}; }}',
                '  int CallbackStatus() const { return myStatus; }',
                '  void SetCallbackStatus(int value) { myStatus = value; }']
        if surface:
            for axis in ('U', 'V'):
                out.append(f'  opencascade::handle<NCollection_HSequence<double>> Callback{axis}Splits() const {{ return my{axis}SplitValues; }}')
            for axis in ('Row', 'Col'):
                out += [f'  int Callback{axis}() const {{ return myNbResulting{axis}; }}',
                        f'  void SetCallback{axis}(int value) {{ if (value < 0) throw std::out_of_range("Negative surface split count"); myNbResulting{axis} = value; }}']
        else:
            out += ['  opencascade::handle<NCollection_HSequence<double>> CallbackSplits() const { return mySplitValues; }',
                    '  int CallbackCount() const { return myNbCurves; }',
                    '  void SetCallbackCount(int value) { if (value < 0) throw std::out_of_range("Negative curve split count"); myNbCurves = value; }']
        out += ['};', f'class {state} {{', '  ScopedCallbackId registration, context;',
                f'  {bridge}& Object() const {{',
                f'    auto* object = dynamic_cast<{bridge}*>(&RequireScopedCallbackState(registration, context, {kind}));',
                '    if (!object) throw ScopedCallbackInvalidState(); return *object;', '  }', 'public:',
                f'  {state}(ScopedCallbackId id, ScopedCallbackId invocation) : registration(id), context(invocation) {{}}']
        for result, name, parameters, body in _state_methods(native, geometry, surface):
            out.append(f'  {result} {name}({parameters}) const {{ auto& object = Object(); {body} }}')
        out.append('};')
        handle = f'opencascade::handle<::{native}>'
        factories += [f'  static {handle} Create{short}Tool() {{ return {handle}(new {bridge}); }}',
                      f'  static unsigned long long {short}Id(const {handle}& tool) {{',
                      f'    auto* value = dynamic_cast<{bridge}*>(tool.get()); if (!value) throw ScopedCallbackInvalidState(); return value->RegistrationId(); }}',
                      f'  static {state} {short}State(unsigned long long registration, unsigned long long context) {{',
                      f'    RequireScopedCallbackState(registration, context, {kind}); return {state}(registration, context); }}']
    return '\n'.join([*out, 'class ScopedShapeUpgradeFactory { public:', *factories, '};', '}']) + '\n'


def interface(contracts):
    lines = ['%{ #include "OCCTScopedShapeUpgradeCallbacks.hxx" %}',
             '%rename(ScopedShapeUpgradeFactory) OCCTBinding::ScopedShapeUpgradeFactory;',
             '%typemap(csclassmodifiers) OCCTBinding::ScopedShapeUpgradeFactory "internal static class";',
             *[f'%typemap({kind}) OCCTBinding::ScopedShapeUpgradeFactory "";' for kind in ('csbody', 'csinterfaces', 'csdispose', 'csdisposing')]]
    factories = []
    for row in contracts:
        short, native, geometry, kind = (row[key] for key in ('category', 'type', 'geometry', 'kind'))
        state = native + 'CallbackState'
        lines += [f'%rename({state}) OCCTBinding::{state};',
                  f'%feature("valuewrapper") OCCTBinding::{state};',
                  lifetime_features('OCCTBinding::' + state, state),
                  'namespace OCCTBinding {', f'class {state} {{ public:', f'  ~{state}();']
        for result, name, parameters, _ in _state_methods(native, geometry, short == 'Surface'):
            lines.append(f'  {result} {name}({parameters}) const;')
        lines += ['};', '}']
        handle = f'opencascade::handle<{native}>'
        factories += [f'  static {handle} Create{short}Tool();',
                      f'  static unsigned long long {short}Id(const {handle}& tool);',
                      f'  static {state} {short}State(unsigned long long registration, unsigned long long context);']
    return lines + ['namespace OCCTBinding { class ScopedShapeUpgradeFactory { public:', *factories, '}; }']


def managed_source(contracts, namespace):
    lines = ['using System;', f'namespace {namespace};',
             '/// <summary>Creates original OCCT tool subclasses with call-scoped managed Compute callbacks.</summary>',
             'public static class ShapeUpgradeCallbacks {']
    for row in contracts:
        short, native, kind = row['category'], row['type'], row['kind']
        state, handle = native + 'CallbackState', 'Handle_' + native
        action = f'Action<{state}, bool>' if short == 'Surface' else f'Action<{state}>'
        lines += [f'  public static ScopedCallbackRegistration<{handle}> Create{short}({action} compute) {{',
                  '    if (compute is null) throw new ArgumentNullException(nameof(compute));',
                  '    ScopedCallbackScope.ValidateSynchronous(compute);',
                  f'    var tool = ScopedShapeUpgradeFactory.Create{short}Tool();', '    try {',
                  f'      return new ScopedCallbackRegistration<{handle}>(tool, ScopedShapeUpgradeFactory.{short}Id(tool), {kind},',
                  f'        () => tool.Share(), (registration, context, segment) => {{',
                  f'          var state = ScopedShapeUpgradeFactory.{short}State(registration, context);',
                  f'          try {{ compute(state{", segment" if short == "Surface" else ""}); }}',
                  '          catch { try { state.Dispose(); } catch { } throw; }',
                  '          state.Dispose();', '        });',
                  '    } catch { tool.Dispose(); throw; }', '  }']
    return '\n'.join([*lines, '}']) + '\n'


def managed_contract(contracts, namespace):
    if not contracts:
        return None
    result = {'namespace': namespace,
              'registration': 'ScopedCallbackRegistration<TTool> : ScopedCallbackRegistration, IDisposable',
              'tool': 'public TTool Tool { get; }',
              'scope': ['public static void Invoke(Action action, params ScopedCallbackRegistration[] registrations);',
                        'public static TResult Invoke<TResult>(Func<TResult> action, params ScopedCallbackRegistration[] registrations);'],
              'families': []}
    sequence = 'opencascade::handle<NCollection_HSequence<double>>'
    for row in contracts:
        short, native, geometry = row['category'], row['type'], row['geometry']
        state = native + 'CallbackState'
        action = f'Action<{state}, bool>' if short == 'Surface' else f'Action<{state}>'
        methods = []
        for returns, name, parameters, _ in _state_methods(native, geometry, short == 'Surface'):
            for cpp, cs in ((sequence, 'Handle_NCollection_HSequence_double'),
                            (f'opencascade::handle<{geometry}>', 'Handle_' + geometry)):
                returns = returns.replace(cpp, cs)
                parameters = parameters.replace('const ' + cpp + '&', cs)
            methods.append(f'public {returns} {name}({parameters});')
        result['families'].append({'native_tool': native, 'state': state, 'state_methods': methods,
            'factory': f'public static ScopedCallbackRegistration<Handle_{native}> Create{short}({action} compute);',
            'state_owner': 'Modeling', 'registration_owner': 'Foundation'})
    return result


def prepare(workspace, output, config, contracts):
    if not contracts:
        return {'native_headers': [], 'managed_sources': []}
    native = output / 'native-includes/OCCTScopedShapeUpgradeCallbacks.hxx'
    native.parent.mkdir(parents=True, exist_ok=True)
    native.write_text(native_source(contracts), encoding='utf-8')
    sources = []
    for module, name, source in [('Foundation', 'ScopedCallbacks.Managed.cs',
            (workspace / 'generator/templates/ScopedCallbacks.cs').read_text(encoding='utf-8').replace('namespace OCCT;', 'namespace ' + config['namespace'] + ';')),
            ('Modeling', 'ShapeUpgradeCallbacks.Managed.cs', managed_source(contracts, config['namespace']))]:
        path = output / 'managed-support' / module / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(source, encoding='utf-8')
        sources.append({'module': module, 'filename': name, 'path': str(path), 'sha256': sha256(path)})
    return {'native_headers': [{'filename': native.name, 'path': str(native), 'sha256': sha256(native)}],
            'managed_sources': sources}
