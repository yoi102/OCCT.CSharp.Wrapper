"""Measure current member-fixture semantic fields, traits and enum ABI with Clang."""
from pathlib import Path
import argparse
import os
import sys
import traceback

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--descriptor', type=Path, required=True)
parser.add_argument('--sdk-run', type=Path, required=True, help='Self-contained production SDK run with successful install inventory')
parser.add_argument('--output', type=Path, required=True)
args = parser.parse_args()
workspace = Path(__file__).resolve().parents[1]
cache = Path('G:/proCache').resolve()
if not workspace.is_relative_to(cache) or not args.output.resolve().is_relative_to(cache):
    raise ValueError('Use a New-LocalWorkspace.py G-drive snapshot and a new G-drive output directory.')
sys.path.insert(0, str(workspace / 'generator'))
from occtwrap.model import Header, read_json, write_json, sha256
from occtwrap.clang_index import compiler_flags, index_batch, probe_traits, probe_enum_storage
from occtwrap.field_traits import probe_fields
from occtwrap.linkage import verify_linkage
from occtwrap.provenance import inventory, tool_environment, now

output = args.output.resolve()
output.mkdir(parents=True, exist_ok=False)
state = {'status':'started','started_at':now(),'scope':'Current category fixture and real BaseDef compiler measurements only; no SWIG/native/managed/runtime or full production claim.'}
try:
    descriptor = read_json(args.descriptor.resolve(strict=True))
    assert descriptor['rid'] == 'win-x64'
    sdk_run = args.sdk_run.resolve(strict=True)
    origin = sdk_run.parents[2]
    config = read_json(sdk_run / 'production-config.json')
    install = origin / config['install_root']
    install_manifest = read_json(sdk_run / 'occt-install-inventory.json')
    assert install_manifest['status'] == 'built_installed_and_inventory_captured'
    assert inventory(install) == install_manifest['inventory']
    discovery = read_json(install.parent / 'bindings/discovery.json')
    environment = tool_environment(descriptor)
    (output / 'temp').mkdir()
    environment.update(TMP=str(output / 'temp'), TEMP=str(output / 'temp'))
    os.environ.clear(); os.environ.update(environment); os.chdir(workspace)
    source = workspace / 'tests/SwigMemberFixture/Fixture.hxx'
    fixture = Header(str(source),'Fixture.hxx','TKGeomBase','Fixture','Geometry',sha256(source))
    occt = Header(**next(row for row in discovery['headers'] if row['include'] == 'BRepGraphInc_Definition.hxx'))
    assert sha256(install / 'include/opencascade' / occt.include) == occt.sha256
    headers = {str(source.resolve()):fixture,str(Path(occt.path).resolve()):occt,
               str((install / 'include/opencascade' / occt.include).resolve()):occt}
    flags = compiler_flags(origin / config['compile_commands'],install,True,'TKBRep') + ['-I'+str(source.parent)]
    clang = descriptor['tools']['clang']['path']
    fragment = index_batch([fixture,occt],headers,clang,flags,output)
    records = {row['qualified_name']:row for row in fragment['records']}
    enums = {row['name']:row for row in fragment['enums']}
    scopes = {row['name']:row for row in fragment['scopes']}
    traits = probe_traits(records,clang,flags,output)
    probe_enum_storage(enums,clang,flags,output)
    fields = probe_fields(records,clang,flags,output)
    verify_linkage(install,'win-x64',{'TKernel':'Foundation','TKMath':'Foundation','TKGeomBase':'Geometry','TKBRep':'Topology'},records,scopes,output)
    for name in ('FieldBag','Transient','StaticOnly','BRepGraphInc::BaseDef'):
        assert records[name]['field_declarations']
        assert all(item['canonical_type'] and item['readable'] is not None and item['writable'] is not None
                   for item in records[name]['field_declarations'])
    index = {'status':'indexed_not_generated_or_compiled','records':list(records.values()),'enums':list(enums.values()),
        'aliases':fragment['aliases'],'scopes':list(scopes.values()),'type_traits':traits,'field_traits':fields,
        'source_headers':[fixture.__dict__,occt.__dict__],'compiler_flags':flags,'scope':state['scope']}
    write_json(output / 'index.json',index)
    state.update(status='passed_measurement_only',source_fingerprint=read_json(workspace.parent / 'workspace.json')['source_fingerprint'],
        fixture_sha256=sha256(source), sdk_manifest_sha256=sha256(sdk_run / 'occt-install-inventory.json'),
        index_sha256=sha256(output / 'index.json'),field_expression_count=len(fields['fields']))
except BaseException as error:
    state.update(status='failed',error=type(error).__name__+': '+str(error))
    with (output / 'failure.log').open('w',encoding='utf-8') as log:
        traceback.print_exc(file=log)
    raise
finally:
    state['finished_at'] = now()
    write_json(output / 'checks.json',state)
print('Actual fixture field/enum/traits measurement complete: '+str(output / 'index.json'))
