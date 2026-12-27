"""Verify an explicitly supplied, signature-checked private .NET targeting pack root.

tools/Prepare-TargetingPack.py materializes the frozen SDK's targeting pack
from the official NuGet package. A build may use that root (through the
MSBuild property NetCoreTargetingPackRoot) only after every file of the
receipt's inventory and the SDK's bundled pack version are re-verified.
The system SDK host, its lock identity and the system installation are untouched.
"""
from pathlib import Path
import re

from .model import read_json, sha256
from .provenance import inventory


def bundled_version(sdk: Path, pack: str, target: str) -> str:
    text = (sdk / 'Microsoft.NETCoreSdk.BundledVersions.props').read_text(encoding='utf-8')
    for match in re.finditer(r'<KnownFrameworkReference\s+([^>]*?)/>', text, re.S):
        attributes = dict(re.findall(r'(\w+)="([^"]*)"', match.group(1)))
        if attributes.get('TargetingPackName') == pack and attributes.get('TargetFramework') == target:
            return attributes['TargetingPackVersion']
    raise ValueError(f'SDK names no {pack} targeting pack for {target}')


def verify(receipt_path: Path, dotnet: Path, sdk_version: str) -> dict:
    receipt = read_json(receipt_path)
    if receipt.get('schema_version') != 2 or receipt.get('status') != 'materialized_signature_verified':
        raise ValueError('Targeting pack receipt is not a completed signature-verified materialization')
    if receipt.get('sdk_version') != sdk_version:
        raise ValueError('Targeting pack was materialized for another SDK version')
    sdk = Path(dotnet).resolve(strict=True).parent / 'sdk' / sdk_version
    if sha256(sdk / 'Microsoft.NETCoreSdk.BundledVersions.props') != receipt.get('sdk_bundled_versions_sha256'):
        raise ValueError('Frozen SDK bundled versions differ from the targeting pack receipt')
    packs_root = Path(receipt['packs_root'])
    rows = receipt.get('packs') or []
    if not rows or len({row['pack'] for row in rows}) != len(rows):
        raise ValueError('Targeting pack receipt has no or duplicate packs')
    if sorted(path.name for path in packs_root.iterdir()) != sorted(row['pack'] for row in rows):
        raise ValueError('Private packs root contains unreceipted packs')
    verified = []
    for row in rows:
        if bundled_version(sdk, row['pack'], receipt['target_framework']) != row['version']:
            raise ValueError('Frozen SDK names a different targeting pack version: ' + row['pack'])
        package = row['package']
        if sha256(Path(package['path'])) != package['sha256']:
            raise ValueError('Signature-verified targeting pack package changed: ' + row['pack'])
        pack_root = Path(row['pack_root'])
        if pack_root != packs_root / row['pack'] / row['version'] or sorted(
                path.name for path in (packs_root / row['pack']).iterdir()) != [row['version']]:
            raise ValueError('Targeting pack root layout differs from its receipt: ' + row['pack'])
        if inventory(pack_root) != row['inventory']:
            raise ValueError('Private targeting pack files differ from the receipt inventory: ' + row['pack'])
        verified.append({'pack': row['pack'], 'version': row['version'], 'package_sha512_base64': package['sha512_base64'],
                         'inventory_fingerprint': row['inventory']['fingerprint']})
    return {'status': 'verified_private_targeting_pack', 'receipt': str(receipt_path), 'receipt_sha256': sha256(receipt_path),
            'packs_root': str(packs_root), 'packs': verified, 'msbuild_property': 'NetCoreTargetingPackRoot',
            'other_packs': 'restored by the SDK from nuget.org into the run-private NuGet cache'}
