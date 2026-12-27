from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]/'generator'))
from occtwrap.model import sha256, write_json
from occtwrap.provenance import inventory
from occtwrap.targeting_pack import verify

PROPS = '''<Project><ItemGroup>
  <KnownFrameworkReference Include="Microsoft.NETCore.App"
                           TargetFramework="net10.0"
                           TargetingPackName="Microsoft.NETCore.App.Ref"
                           TargetingPackVersion="10.0.13" />
</ItemGroup></Project>'''


class TargetingPack(unittest.TestCase):
    def fixture(self, root):
        dotnet = root/'dotnet'/'dotnet.exe'
        sdk = root/'dotnet'/'sdk'/'10.0.402'
        sdk.mkdir(parents=True)
        dotnet.write_bytes(b'host')
        (sdk/'Microsoft.NETCoreSdk.BundledVersions.props').write_text(PROPS, encoding='utf-8')
        pack = root/'private'/'packs'/'Microsoft.NETCore.App.Ref'/'10.0.13'
        (pack/'data').mkdir(parents=True)
        (pack/'data'/'FrameworkList.xml').write_text('<FileList/>', encoding='utf-8')
        package = root/'private'/'download.nupkg'
        package.write_bytes(b'package')
        receipt = root/'private'/'targeting-pack.json'
        write_json(receipt, {'schema_version': 2, 'status': 'materialized_signature_verified', 'sdk_version': '10.0.402',
                             'sdk_bundled_versions_sha256': sha256(sdk/'Microsoft.NETCoreSdk.BundledVersions.props'),
                             'target_framework': 'net10.0', 'packs_root': str(root/'private'/'packs'),
                             'packs': [{'pack': 'Microsoft.NETCore.App.Ref', 'version': '10.0.13',
                                        'package': {'path': str(package), 'sha256': sha256(package), 'sha512_base64': 'x'},
                                        'pack_root': str(pack), 'inventory': inventory(pack)}]})
        return dotnet, sdk, pack, package, receipt

    def test_verified_root_is_used_and_any_drift_is_rejected(self):
        for mutation in (None, 'file', 'extra-file', 'extra-pack', 'extra-version', 'sdk-version', 'bundled', 'package'):
            with self.subTest(mutation=mutation), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                dotnet, sdk, pack, package, receipt = self.fixture(root)
                if mutation == 'file': (pack/'data'/'FrameworkList.xml').write_text('<changed/>', encoding='utf-8')
                elif mutation == 'extra-file': (pack/'data'/'Unlisted.txt').write_text('', encoding='utf-8')
                elif mutation == 'extra-pack': (root/'private'/'packs'/'Microsoft.AspNetCore.App.Ref').mkdir()
                elif mutation == 'extra-version': (root/'private'/'packs'/'Microsoft.NETCore.App.Ref'/'10.0.15').mkdir()
                elif mutation == 'bundled':
                    (sdk/'Microsoft.NETCoreSdk.BundledVersions.props').write_text(PROPS.replace('10.0.13', '10.0.15'), encoding='utf-8')
                elif mutation == 'package': package.write_bytes(b'other')
                version = '10.0.403' if mutation == 'sdk-version' else '10.0.402'
                if mutation is None:
                    result = verify(receipt, dotnet, version)
                    self.assertEqual(str(root/'private'/'packs'), result['packs_root'])
                    self.assertEqual('NetCoreTargetingPackRoot', result['msbuild_property'])
                else:
                    with self.assertRaises((ValueError, FileNotFoundError)):
                        verify(receipt, dotnet, version)


if __name__ == '__main__': unittest.main()
