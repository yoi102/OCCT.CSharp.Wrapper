"""Materialize the frozen SDK's net10.0 targeting pack from the official NuGet package.

The frozen system SDK (10.0.402) still names Microsoft.NETCore.App.Ref 10.0.13,
but on this machine that installed pack lost its reference assemblies and
data/ directory in a failed SDK update (2026-11-13). The SDK reads reference
assemblies and package-pruning data from NetCoreTargetingPackRoot, so the
NuGet auto-download fallback alone cannot replace an incomplete root.

This entry never modifies the system installation or the frozen tool lock:

* the pack id and version come from the locked SDK's BundledVersions.props;
* the .nupkg comes from the official nuget.org flat container, its Microsoft
  author/repository signatures are checked with the locked SDK's
  `dotnet nuget verify --all`, and its SHA-512 is recorded;
* the package content (without OPC/signature parts) is extracted into a new
  private packs root, and every file still present in the damaged system pack
  must be byte-identical to the extracted file.

Production builds use the root only when it is passed explicitly with
--targeting-pack-receipt; the receipt's complete inventory is re-verified there.
"""
from pathlib import Path, PurePosixPath
import argparse
import base64
import hashlib
import os
import re
import sys
import urllib.request
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "generator"))
from occtwrap.model import read_json, sha256, write_json
from occtwrap.provenance import inventory, now, run_logged

FLAT_CONTAINER = "https://api.nuget.org/v3-flatcontainer"
OPC_PARTS = ("_rels/", "package/")
OPC_FILES = ("[Content_Types].xml", ".signature.p7s")


def bundled_pack(sdk: Path, framework: str, target: str) -> tuple[str, str]:
    text = (sdk / "Microsoft.NETCoreSdk.BundledVersions.props").read_text(encoding="utf-8")
    for match in re.finditer(r"<KnownFrameworkReference\s+([^>]*?)/>", text, re.S):
        attributes = dict(re.findall(r'(\w+)="([^"]*)"', match.group(1)))
        if attributes.get("Include") == framework and attributes.get("TargetFramework") == target:
            return attributes["TargetingPackName"], attributes["TargetingPackVersion"]
    raise ValueError(f"SDK has no {framework} {target} targeting pack")


def extract(package: Path, destination: Path, nuspec_name: str) -> list[str]:
    root = destination.resolve()
    written = []
    with zipfile.ZipFile(package) as archive:
        for entry in archive.infolist():
            name = entry.filename
            if entry.is_dir() or name.startswith(OPC_PARTS) or name in OPC_FILES or name.lower() == nuspec_name:
                continue
            relative = PurePosixPath(name)
            if relative.is_absolute() or ".." in relative.parts:
                raise ValueError("Package entry escapes the pack root: " + name)
            target = (root / relative).resolve()
            if root not in target.parents:
                raise ValueError("Package entry escapes the pack root: " + name)
            target.parent.mkdir(parents=True, exist_ok=True)
            with archive.open(entry) as source, target.open("xb") as output:
                output.write(source.read())
            written.append(relative.as_posix())
    return written


def materialize(arguments, output: Path, dotnet_root: Path, sdk: Path, environment: dict, framework: str) -> dict:
    pack, version = bundled_pack(sdk, framework, arguments.target_framework)
    url = f"{FLAT_CONTAINER}/{pack.lower()}/{version}/{pack.lower()}.{version}.nupkg"
    download = output / "download" / f"{pack.lower()}.{version}.nupkg"
    request = urllib.request.Request(url, headers={"User-Agent": "occt-wrapper-local-build"})
    with urllib.request.urlopen(request, timeout=300) as response, download.open("xb") as stream:
        stream.write(response.read())
    digest = hashlib.sha512(download.read_bytes()).digest()
    row = {"framework": framework, "pack": pack, "version": version,
           "package": {"url": url, "path": str(download), "sha256": sha256(download),
                       "sha512_base64": base64.b64encode(digest).decode("ascii"), "size": download.stat().st_size}}
    row["signature_verification"] = run_logged(
        [str(arguments.dotnet.resolve()), "nuget", "verify", "--all", str(download), "-v", "detailed"],
        download.parent, environment, output / "logs", "nuget-verify-" + pack)
    log = Path(row["signature_verification"]["log"]).read_text(encoding="utf-8", errors="replace")
    if "CN=Microsoft Corporation" not in log or "Successfully verified" not in log:
        raise ValueError("Package signature verification did not report a verified Microsoft signature: " + pack)
    destination = output / "packs" / pack / version
    destination.mkdir(parents=True)
    extract(download, destination, f"{pack.lower()}.nuspec")
    required = ["data/FrameworkList.xml"]
    if framework == "Microsoft.NETCore.App":
        required += ["data/PackageOverrides.txt", f"ref/{arguments.target_framework}/System.Runtime.dll"]
    missing = [name for name in required if not (destination / name).is_file()]
    if missing:
        raise ValueError("Extracted targeting pack is incomplete: " + ", ".join(missing))
    extracted = inventory(destination)
    system = dotnet_root / "packs" / pack / version
    system_rows = inventory(system)["files"] if system.is_dir() else []
    by_path = {item["path"].lower(): item for item in extracted["files"]}
    mismatched = [item["path"] for item in system_rows
                  if by_path.get(item["path"].lower(), {}).get("sha256") != item["sha256"]]
    if mismatched:
        raise ValueError("System pack files differ from the official package: " + ", ".join(mismatched[:20]))
    row.update(pack_root=str(destination), inventory=extracted,
               system_pack={"path": str(system), "files_present": len(system_rows),
                            "files_identical_to_package": len(system_rows),
                            "package_files_missing_from_system": len(extracted["files"]) - len(system_rows)})
    return row


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--dotnet", type=Path, required=True, help="Frozen SDK host, e.g. C:/Program Files/dotnet/dotnet.exe")
    parser.add_argument("--sdk-version", required=True)
    parser.add_argument("--framework", action="append", help="Shared framework; default Microsoft.NETCore.App and Microsoft.WindowsDesktop.App")
    parser.add_argument("--target-framework", default="net10.0")
    parser.add_argument("--output", type=Path, required=True, help="New directory under the configured workspace cache root")
    arguments = parser.parse_args()
    frameworks = arguments.framework or ["Microsoft.NETCore.App", "Microsoft.WindowsDesktop.App"]
    output = arguments.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    dotnet_root = arguments.dotnet.resolve(strict=True).parent
    sdk = dotnet_root / "sdk" / arguments.sdk_version
    receipt = {"schema_version": 2, "status": "started", "started_at": now(), "sdk_version": arguments.sdk_version,
               "sdk_bundled_versions_sha256": sha256(sdk / "Microsoft.NETCoreSdk.BundledVersions.props"),
               "target_framework": arguments.target_framework, "packs_root": str(output / "packs"), "packs": []}
    write_json(output / "targeting-pack.json", receipt)
    (output / "download").mkdir()
    environment = {key: value for key, value in os.environ.items() if key.upper() not in ("PATH", "MSBUILDSDKSPATH")}
    system_root = os.environ["SystemRoot"]
    environment.update(PATH=os.pathsep.join((str(Path(system_root) / "System32"), system_root)),
                       DOTNET_ROOT=str(dotnet_root), DOTNET_MULTILEVEL_LOOKUP="0", DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="0",
                       DOTNET_CLI_TELEMETRY_OPTOUT="1", DOTNET_NOLOGO="1", DOTNET_CLI_HOME=str(output / "dotnet-home"),
                       NUGET_PACKAGES=str(output / "nuget-cache"), NUGET_HTTP_CACHE_PATH=str(output / "nuget-http-cache"))
    for key in ("DOTNET_CLI_HOME", "NUGET_PACKAGES", "NUGET_HTTP_CACHE_PATH"):
        Path(environment[key]).mkdir()
    # global.json pins the frozen SDK for the verification commands themselves.
    write_json(output / "download" / "global.json", {"sdk": {"version": arguments.sdk_version, "rollForward": "disable",
                                                             "allowPrerelease": False}})
    for framework in frameworks:
        receipt["packs"].append(materialize(arguments, output, dotnet_root, sdk, environment, framework))
        write_json(output / "targeting-pack.json", receipt)
    receipt.update(status="materialized_signature_verified", finished_at=now())
    write_json(output / "targeting-pack.json", receipt)
    print(output / "targeting-pack.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
