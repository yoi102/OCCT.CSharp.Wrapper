"""Light SWIG source qualification only; never loads OCCT or runs native code."""
from pathlib import Path
import argparse
import os
import re
import sys

workspace = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(workspace/'generator'))
from occtwrap.model import read_json, write_json, sha256
from occtwrap.workspace_config import resolve_cache_root
from occtwrap.provenance import inventory, sdk_inventory, source_inventory, tool_environment, run_logged, now

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--descriptor', type=Path, required=True)
parser.add_argument('--output', type=Path, required=True)
args = parser.parse_args()
allowed = resolve_cache_root(workspace)
root = args.output.resolve()
if not workspace.is_relative_to(allowed) or not root.is_relative_to(allowed) or root == allowed:
    raise ValueError('Use a fresh isolated configured cache source/output workspace')
root.mkdir(exist_ok=False)
state = {'status': 'in_progress', 'started_at': now(), 'source_fingerprint': source_inventory(workspace)['fingerprint'],
         'scope': 'Real SWIG source generation and generated lifetime/null/pending-exception shape checks only; native/managed compilation and runtime not run',
         'native': 'not_run', 'managed': 'not_run', 'runtime': 'not_run', 'production_selected': False}
write_json(root/'checks.json', state)
try:
    descriptor = read_json(args.descriptor)
    lock = read_json(workspace/'versions/production/win-x64.lock.json')
    swig = Path(descriptor['tools']['swig']['path'])
    if sha256(swig) != lock['identity']['tools']['swig']['sha256']:
        raise ValueError('SWIG executable differs from the frozen tool identity')
    library = Path(descriptor['swig_library'])
    if sdk_inventory(library) != lock['identity']['tools']['swig_library']:
        raise ValueError('SWIG library differs from the frozen tool identity')
    environment = tool_environment(descriptor)
    if environment.get('DOTNET_ADD_GLOBAL_TOOLS_TO_PATH') != '0':
        raise ValueError('Explicit isolated PATH protection missing')
    environment['SWIG_LIB'] = str(library)
    source = root/'probe.i'
    source.write_text('''%module RawStorageSourceProbe
%include "common/AutoSafety.i"
%nodefaultctor;
%nodefaultdtor;
%include "common/RawStorage.i"
OCCT_RAW_STORAGE_ALIAS_RESULT(PlaceRaw, parent)
%inline %{
OCCTBinding::RawStorage AllocateRaw(unsigned long long bytes) {
  return OCCTBinding::StandardRawAllocation<gp_Pnt>::Allocate(static_cast<std::size_t>(bytes), "gp_Pnt");
}
OCCTBinding::RawStorage PlaceRaw(unsigned long long bytes, const OCCTBinding::RawStorage& parent, unsigned long long offset) {
  return OCCTBinding::StandardRawAllocation<gp_Pnt>::Place(static_cast<std::size_t>(bytes), parent, static_cast<std::size_t>(offset), "gp_Pnt");
}
%}
''', encoding='utf-8')
    generated = root/'generated'; generated.mkdir()
    command = [str(swig), '-c++', '-csharp', '-namespace', 'OCCT', '-dllimport', 'RawStorageSourceProbe.Native',
               '-I'+str(workspace/'generator/interfaces'), '-outdir', str(generated), '-o', str(generated/'wrap.cxx'), str(source)]
    run_logged(command, workspace, environment, root, 'swig')
    if re.search(r'\bWarning\s+\d+:', (root/'swig.log').read_text(encoding='utf-8', errors='replace')):
        raise ValueError('Unreviewed SWIG source diagnostic')
    value = (generated/'NativeStorage.cs').read_text(encoding='utf-8')
    module = (generated/'RawStorageSourceProbe.cs').read_text(encoding='utf-8')
    if (any('SWIGTYPE_' in path.name for path in generated.glob('*.cs'))
            or re.search(r'public\s+NativeStorage\s*\([^)]*IntPtr', value)
            or 'internal NativeStorage(global::System.IntPtr' not in value):
        raise ValueError('Opaque/public arbitrary pointer construction was generated')
    for method in ('Share', 'Slice'):
        match = re.search(r'public NativeStorage '+method+r'\([^)]*\)\s*\{([\s\S]+?)\n  \}', value)
        if not match or 'ret.RetainOwner(this)' not in match[1] or 'ret.Dispose(); throw;' not in match[1]:
            raise ValueError('Alias did not retain the CLR root or clean failed retention: '+method)
        if match[1].find('SWIGPendingException') < 0 or match[1].find('SWIGPendingException') > match[1].find('RetainOwner'):
            raise ValueError('Native pending error was checked after owner attachment')
    allocate = re.search(r'public static NativeStorage AllocateRaw\([^)]*\)\s*\{([\s\S]+?)\n  \}', module)
    placement = re.search(r'public static NativeStorage PlaceRaw\([^)]*\)\s*\{([\s\S]+?)\n  \}', module)
    if not allocate or 'this' in allocate[1] or 'RetainOwner' in allocate[1]:
        raise ValueError('Owning allocation output incorrectly retained a receiver')
    if not placement or 'ret.RetainOwner(parent)' not in placement[1] or 'ret.Dispose(); throw;' not in placement[1]:
        raise ValueError('Placement output did not retain its provided storage root')
    if placement[1].find('SWIGPendingException') < 0 or placement[1].find('SWIGPendingException') > placement[1].find('RetainOwner'):
        raise ValueError('Placement pending exception was not checked before root attachment')
    for required in ('finally', 'retainedOwner = null;', 'nativeHandle.Handle == global::System.IntPtr.Zero', 'global::System.ArgumentNullException.ThrowIfNull'):
        if required not in value: raise ValueError('Generated native storage lifecycle guard missing: '+required)
    state.update(status='passed_swig_source_shape_only', swig_sha256=sha256(swig), source={'path':str(source), 'sha256':sha256(source)},
                 generated=inventory(generated), checks=['no opaque/public IntPtr API', 'rooted Share/Slice/placement outputs',
                     'independent owning allocation output', 'pending exception before attachment', 'retention-failure cleanup', 'Dispose releases CLR root'])
except BaseException as error:
    state.update(status='failed', error=type(error).__name__+': '+str(error))
    raise
finally:
    state['finished_at'] = now()
    write_json(root/'checks.json', state)
