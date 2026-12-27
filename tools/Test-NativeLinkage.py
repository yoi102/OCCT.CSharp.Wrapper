"""Check real OCCT constructor/vtable and inline linkage boundaries on Windows."""
from pathlib import Path
import argparse
import os
import sys

p = argparse.ArgumentParser(description=__doc__)
p.add_argument('--workspace', type=Path, default=Path(__file__).resolve().parents[1])
p.add_argument('--descriptor', type=Path, required=True)
p.add_argument('--occt-install', type=Path, required=True)
p.add_argument('--output', type=Path, required=True)
a = p.parse_args()
w, install, out = a.workspace.resolve(), a.occt_install.resolve(), a.output.resolve()
out.mkdir(parents=True, exist_ok=False)
sys.path.insert(0, str(w / 'generator'))
from occtwrap.model import Header, read_json, write_json, sha256
from occtwrap.clang_index import index_batch, probe_traits
from occtwrap.linkage import verify_linkage
from occtwrap.provenance import tool_environment, run_logged, source_inventory, now

descriptor = read_json(a.descriptor)
if descriptor['rid'] != 'win-x64' or os.name != 'nt':
    raise ValueError('This regression uses the Windows x64 ABI and actual installed SDK.')
env = tool_environment(descriptor)
os.environ.clear()
os.environ.update(env)
tools = {key: value['path'] for key, value in descriptor['tools'].items()}
state = dict(status='started', source_fingerprint=source_inventory(w)['fingerprint'], started_at=now(),
             scope='actual SDK linkage regression only; not complete production validation', cases=[])
write_json(out / 'summary.json', state)
includes = install / 'include/opencascade'
headers = [Header(str(includes / (name + '.hxx')), name + '.hxx', 'TKBRep' if name.startswith('BinTools') else 'TKLCAF',
                  'LinkageRegression', 'Topology' if name.startswith('BinTools') else 'OCAF', sha256(includes / (name + '.hxx')))
           for name in ['BinTools_ShapeWriter', 'BinTools_ShapeSetBase', 'PCDM_DOMHeaderParser', 'LDOMParser',
                        'LDOM_BasicText', 'LDOM_BasicAttribute', 'LDOM_MemManager', 'StepFile_ReadData',
                        'BRepMesh_Delaun', 'Select3D_SensitiveCircle']]
try:
    flags = ['-std=c++17', '-I' + str(includes), '-fms-extensions', '-fms-compatibility', '--target=x86_64-pc-windows-msvc']
    for path in env['INCLUDE'].split(';'):
        flags += ['-isystem', path]
    fragment = index_batch(headers, {str(Path(h.path).resolve()): h for h in headers}, tools['clang'], flags, out)
    records = {r['qualified_name']: r for r in fragment['records']}
    probe_traits(records, tools['clang'], flags, out)
    report = verify_linkage(install, 'win-x64', {path.stem: 'observed' for path in (install / 'lib').glob('TK*.lib')}, records, {}, out)
    write_json(out / 'classified-records.json', records)
    writer, parser = records['BinTools_ShapeWriter'], records['PCDM_DOMHeaderParser']
    assert not writer['copyable'] and writer['default_constructible']
    assert not parser['copyable'] and not parser['default_constructible']
    for owner, member in [('LDOM_BasicText', 'SetData'), ('LDOM_BasicAttribute', 'SetValue'), ('LDOM_MemManager', 'Hash'), ('StepFile_ReadData', '~StepFile_ReadData'), ('BRepMesh_Delaun', 'ProcessConstraints')]:
        method = next(m for m in records[owner]['methods'] if m['name'] == member)
        assert method['linkage'] == 'missing_native_definition' and method['linkage_reason']
    circle_constructors = [m for m in records['Select3D_SensitiveCircle']['methods']
                           if m['kind'] == 'CXXConstructorDecl']
    assert next(m for m in circle_constructors if len(m['parameters']) == 3)['linkage'] == 'installed_native_export'
    assert next(m for m in circle_constructors if len(m['parameters']) == 4)['linkage'] == 'missing_native_definition'
    cases = [
        ('exported-constructor', 'void probe() { auto* p = new BinTools_ShapeWriter(); delete p; }', None),
        ('implicit-copy', 'void probe(const BinTools_ShapeWriter& x) { auto* p = new BinTools_ShapeWriter(x); delete p; }', '?WriteShape@BinTools_ShapeWriter'),
        ('implicit-constructor', 'void probe() { auto* p = new PCDM_DOMHeaderParser(); delete p; }', '?startElement@PCDM_DOMHeaderParser'),
        ('virtual-dispatch', 'bool probe(PCDM_DOMHeaderParser* p) { return p->startElement(); }', None),
        ('inline-private-constructor', 'void probe(LDOM_BasicText* p, const LDOMBasicString& s, const occ::handle<LDOM_MemManager>& m) { p->SetData(s, m); }', '??0LDOMString'),
        ('inline-attribute-constructor', 'void probe(LDOM_BasicAttribute* p, const LDOMBasicString& s, const occ::handle<LDOM_MemManager>& m) { p->SetValue(s, m); }', '??0LDOMString'),
        ('exported-circle-constructor', 'void probe(const occ::handle<SelectMgr_EntityOwner>& o, const gp_Circ& c) { auto* p = new Select3D_SensitiveCircle(o, c, true); delete p; }', None),
        ('inline-circle-constructor', 'void probe(const occ::handle<SelectMgr_EntityOwner>& o, const gp_Circ& c) { auto* p = new Select3D_SensitiveCircle(o, c, true, 16); delete p; }', '??_7Select3D_SensitiveCircle@@6B@'),
        ('inline-private-hash', 'int probe(const char* p, int n) { return LDOM_MemManager::Hash(p, n); }', '?Hash@HashTable@LDOM_MemManager'),
        ('inline-destructor', 'void probe(StepFile_ReadData* p) { delete p; }', '?ClearRecorder@StepFile_ReadData'),
        ('inline-mesh-constraints', 'void probe(BRepMesh_Delaun* p) { p->ProcessConstraints(); }', ['?insertInternalEdges@BRepMesh_Delaun', '?frontierAdjust@BRepMesh_Delaun'])]
    libraries = [str(path) for path in sorted((install / 'lib').glob('TK*.lib'))]
    for name, body, expected in cases:
        directory = out / name
        directory.mkdir()
        source = directory / 'probe.cxx'
        complete = ['Geom_Curve.hxx', 'Geom2d_Curve.hxx', 'Geom_Surface.hxx', 'Poly_Polygon3D.hxx',
                    'Poly_PolygonOnTriangulation.hxx', 'Poly_Triangulation.hxx']
        source.write_text('\n'.join('#include <' + h + '>' for h in [*complete, *(h.include for h in headers)]) +
                          '\nextern "C" __declspec(dllexport) ' + body + '\n', encoding='utf-8')
        run_logged([tools['cxx'], '/nologo', '/c', '/std:c++17', '/MD', '/EHsc', '/O2', '/W4',
                    '/I' + str(includes), '/Fo' + str(directory / 'probe.obj'), str(source)], directory, env, directory, 'compile')
        failure = None
        try:
            run_logged([tools['linker'], '/nologo', '/DLL', '/MACHINE:X64', '/OUT:' + str(directory / 'probe.dll'),
                        str(directory / 'probe.obj'), *libraries], directory, env, directory, 'link')
        except RuntimeError as error:
            failure = str(error)
        log = (directory / 'link.log').read_text(encoding='utf-8', errors='replace')
        symbols = expected if isinstance(expected, list) else [expected]
        if (expected is None and failure) or (expected is not None and (not failure or any(symbol not in log for symbol in symbols))):
            raise AssertionError('Unexpected native linkage result: ' + name)
        state['cases'].append(dict(name=name, status='passed', expected_unavailable_symbol=expected,
                                   link_exit_code=read_json(directory / 'link.command.json')['exit_code']))
        write_json(out / 'summary.json', state)
    state['status'] = 'passed'
except BaseException as error:
    state.update(status='failed', error=str(error))
    raise
finally:
    state['finished_at'] = now()
    write_json(out / 'summary.json', state)
