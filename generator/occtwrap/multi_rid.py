"""Compose immutable, local multi-RID candidates after exact contract comparison."""
from __future__ import annotations

from pathlib import Path, PurePosixPath
import argparse
import json
import shutil
import xml.etree.ElementTree as ET
import zipfile

from .delivery import NS, inspect_feed, zip_hash
from .frameworks import (
    DEFAULT_PACKAGE_FRAMEWORK,
    content_prefix,
    contract_filename,
    has_netstandard,
    lib_prefix,
    package_framework_label,
    package_frameworks,
)
from .managed_contracts import compare_inputs, independent_output, load_candidate
from .model import meta_packages, read_json, sha256, write_json
from .packages import DEFAULT_PACKAGE_ID_PREFIX, package_id, package_id_prefix
from .provenance import inventory, now, tree_files


RIDS = {"win-x64", "linux-x64", "linux-arm64", "osx-x64", "osx-arm64"}


def targets(rids: list[str], frameworks: str | tuple[str, ...] = DEFAULT_PACKAGE_FRAMEWORK) -> str:
    content = content_prefix(frameworks)
    supported = " Or ".join("'$(RuntimeIdentifier)' == '" + rid + "'" for rid in sorted(rids))
    netfx_allowed = has_netstandard(frameworks) and "win-x64" in rids
    rid_guard_condition = (
        f"!({supported}) and !('$(TargetFrameworkIdentifier)' == '.NETFramework' and '$(RuntimeIdentifier)' == '')"
        if netfx_allowed
        else f"!({supported})"
    )
    netfx_blocks = ""
    if netfx_allowed:
        netfx_blocks = """
  <Target Name="CheckOCCTNetFrameworkArchitecture" BeforeTargets="PrepareForBuild" Condition="'$(DesignTimeBuild)' != 'true' and '$(TargetFrameworkIdentifier)' == '.NETFramework'">
    <Error Condition="'$(PlatformTarget)' == 'x86' or '$(Platform)' == 'x86'" Text="OCCT.CSharp.Wrapper bundles 64-bit native binaries only; set PlatformTarget to x64 and Prefer32Bit to false." />
    <Warning Condition="'$(Prefer32Bit)' == 'true' and '$(PlatformTarget)' != 'x64'" Text="OCCT.CSharp.Wrapper requires a 64-bit process on .NET Framework; set PlatformTarget to x64 and Prefer32Bit to false." />
  </Target>"""
    native_rid_prop = (
        "\n  <PropertyGroup>\n"
        "    <_OcctNativeRid Condition=\"'$(RuntimeIdentifier)' != ''\">$(RuntimeIdentifier)</_OcctNativeRid>\n"
        "    <_OcctNativeRid Condition=\"'$(_OcctNativeRid)' == '' and '$(TargetFrameworkIdentifier)' == '.NETFramework'\">win-x64</_OcctNativeRid>\n"
        "  </PropertyGroup>"
        if netfx_allowed
        else "\n  <PropertyGroup>\n    <_OcctNativeRid>$(RuntimeIdentifier)</_OcctNativeRid>\n  </PropertyGroup>"
    )
    return f'''<Project>{native_rid_prop}
  <Target Name="RequireOCCTExplicitRid" BeforeTargets="PrepareForBuild" Condition="'$(DesignTimeBuild)' != 'true'">
    <Error Condition="{rid_guard_condition}" Text="OCCT requires an explicit supported RuntimeIdentifier: {', '.join(sorted(rids))}." />
  </Target>{netfx_blocks}
  <ItemGroup Condition="'$(TargetFrameworkIdentifier)' != '.NETStandard' and '$(_OcctNativeRid)' != ''">
    <None Include="$(MSBuildThisFileDirectory)../native/$(_OcctNativeRid)/**/*">
      <Link>occt/native/%(RecursiveDir)%(Filename)%(Extension)</Link>
      <CopyToOutputDirectory>PreserveNewest</CopyToOutputDirectory>
      <CopyToPublishDirectory>PreserveNewest</CopyToPublishDirectory>
      <Visible>false</Visible>
    </None>
  </ItemGroup>
  <ItemGroup>
    <Content Include="$(MSBuildThisFileDirectory)../{content}occt/**/*">
      <Link>occt/%(RecursiveDir)%(Filename)%(Extension)</Link>
      <CopyToOutputDirectory>PreserveNewest</CopyToOutputDirectory>
      <CopyToPublishDirectory>PreserveNewest</CopyToPublishDirectory>
      <Visible>false</Visible>
    </Content>
  </ItemGroup>
</Project>
'''


def _entry(name: str) -> zipfile.ZipInfo:
    info = zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0))
    info.compress_type = zipfile.ZIP_DEFLATED
    info.create_system = 3
    info.external_attr = 0o100644 << 16
    return info


def compose_package(packages: dict[str, Path], canonical: str, group: str, modules: list[str], output: Path,
                    frameworks: str | tuple[str, ...] = DEFAULT_PACKAGE_FRAMEWORK,
                    id_prefix: str = DEFAULT_PACKAGE_ID_PREFIX) -> dict:
    """Call only with already inspected, compatible single-RID packages."""
    fws = (frameworks,) if isinstance(frameworks, str) else tuple(frameworks)
    primary = fws[0]
    content = content_prefix(fws)
    libs = {fw: lib_prefix(fw) for fw in fws}
    manifest_names = {module: content + f"occt/manifests/{module}.json" for module in modules}
    identifier = f"{id_prefix}.{group}"
    variants, sources, replacements = {module: {} for module in modules}, {}, {}
    common = None
    managed_hashes: dict[tuple[str, str], str] = {}
    with zipfile.ZipFile(packages[canonical]) as archive:
        names = [row.filename for row in archive.infolist() if not row.is_dir()]
        if ".signature.p7s" in names:
            raise ValueError("Signed input packages require a separately authorized signing workflow.")
        for name in names:
            if not name.startswith(("native/", "runtimes/")):
                sources[name] = (packages[canonical], name)
            for fw, prefix in libs.items():
                if name.startswith(prefix):
                    managed_hashes[(fw, PurePosixPath(name).name)] = zip_hash(archive, name)
        specs = [name for name in names if name.endswith(".nuspec")]
        if len(specs) != 1:
            raise ValueError("Expected exactly one source nuspec.")
        spec = ET.fromstring(archive.read(specs[0]))
        description = spec.find("n:metadata/n:description", NS)
        if description is None:
            raise ValueError("Source nuspec is missing its description.")
        description.text = f"SWIG-generated OCCT {group}, {package_framework_label(fws)}, multiple RID assets. Local development candidate; per-RID validation is separate."
        replacements[specs[0]] = ET.tostring(spec, encoding="utf-8", xml_declaration=True)
        content_types = ET.fromstring(archive.read("[Content_Types].xml"))
        for name in names:
            if name.endswith(".psmdcp"):
                core = ET.fromstring(archive.read(name))
                for item in core.iter():
                    if item.tag.rsplit("}", 1)[-1] == "description":
                        item.text = description.text
                replacements[name] = ET.tostring(core, encoding="utf-8", xml_declaration=True)
    for rid, package in sorted(packages.items()):
        with zipfile.ZipFile(package) as archive:
            names = [row.filename for row in archive.infolist() if not row.is_dir()]
            if ".signature.p7s" in names:
                raise ValueError("Do not remove or invalidate input package signatures during composition.")
            shared = {name: zip_hash(archive, name) for name in names
                      if name in ("README.md", "icon.png") or name.startswith("licenses/") or name.startswith(content) and name not in manifest_names.values()}
            if common is None:
                common = shared
            elif shared != common:
                raise ValueError("Common resources/notices differ across RIDs: " + group)
            for module, manifest_name in manifest_names.items():
                manifest = json.loads(archive.read(manifest_name))
                if manifest.get("schema_version") != 1 or manifest.get("rid") != rid:
                    raise ValueError("Composition inputs must be independent single-RID manifests.")
                if variants[module] and manifest["resources"] != next(iter(variants[module].values()))["resources"]:
                    raise ValueError("Resource environment/layout differs across RIDs: " + module)
                for asset in manifest["files"]:
                    if asset["kind"] == "managed":
                        asset_fw = asset.get("framework", primary)
                        asset["sha256"] = managed_hashes[(asset_fw, asset["runtime_path"])]
                manifest["managed_origin_rid"] = canonical
                manifest["runtime_verification"] = "not_run_for_merged_package"
                variants[module][rid] = manifest
            for name in names:
                if name.startswith(f"native/{rid}/"):
                    if name in sources:
                        raise ValueError("Duplicate merged native member: " + name)
                    sources[name] = (package, name)
    for module, manifest_name in manifest_names.items():
        replacements[manifest_name] = (json.dumps({"schema_version": 2, "variants": variants[module]}, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode("utf-8")
    merged_targets = targets(list(packages), fws).encode("utf-8")
    replacements[f"buildTransitive/{identifier}.targets"] = merged_targets
    if has_netstandard(fws):
        replacements[f"build/{identifier}.targets"] = merged_targets
    # NuGet's OPC content-types table must also cover Unix/versioned filenames.
    content_ns = "http://schemas.openxmlformats.org/package/2006/content-types"
    extensions = {item.attrib["Extension"].casefold() for item in content_types if item.tag.rsplit("}", 1)[-1] == "Default"}
    for name in sorted(sources.keys() | replacements.keys()):
        extension = PurePosixPath(name).suffix.removeprefix(".")
        if extension and extension.casefold() not in extensions:
            ET.SubElement(content_types, "{" + content_ns + "}Default", Extension=extension, ContentType="application/octet-stream")
            extensions.add(extension.casefold())
    replacements["[Content_Types].xml"] = ET.tostring(content_types, encoding="utf-8", xml_declaration=True)
    output.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(output, "x", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as destination:
        for name in sorted(sources.keys() | replacements.keys()):
            if name in replacements:
                destination.writestr(_entry(name), replacements[name])
            else:
                path, member = sources[name]
                with zipfile.ZipFile(path) as archive, archive.open(member) as source, destination.open(_entry(name), "w") as target:
                    shutil.copyfileobj(source, target, 1024 * 1024)
    return {"package": group, "modules": modules, "path": output.name, "sha256": sha256(output), "managed_origin_rid": canonical,
            "input_packages": {rid: {"path": str(path), "sha256": sha256(path)} for rid, path in sorted(packages.items())}}


def merge(candidates: list[Path], output: Path, managed_rid: str | None = None) -> None:
    output = independent_output(candidates, output)
    output.mkdir(parents=True, exist_ok=False)
    try:
        loaded = [load_candidate(path) for path in candidates]
        by_rid = {item["state"]["rid"]: item for item in loaded}
        if len(loaded) < 2 or len(by_rid) != len(loaded) or set(by_rid) - RIDS:
            raise ValueError("Supply distinct supported RID candidates, at least two.")
        canonical = managed_rid or ("win-x64" if "win-x64" in by_rid else sorted(by_rid)[0])
        if canonical not in by_rid:
            raise ValueError("Managed origin RID is absent from the inputs.")
        first = by_rid[canonical]
        differences = [{"rid": rid, **row} for rid, item in sorted(by_rid.items()) for row in compare_inputs(first, item)]
        write_json(output / "contract-comparison.json", {"status": "different" if differences else "equal_source_and_metadata", "managed_origin_rid": canonical, "differences": differences, "runtime": "not_run"})
        if differences:
            raise ValueError("RID candidates do not have identical source and managed contracts; see contract-comparison.json.")
        feed = output / "feed"
        feed.mkdir()
        package_groups = {rid: {row["package"]: row for row in item["inspection"]["packages"]} for rid, item in by_rid.items()}
        members = {name: row["modules"] for name, row in package_groups[canonical].items()}
        if any({name: row["modules"] for name, row in group.items()} != members for group in package_groups.values()):
            raise ValueError("RID candidates contain different package groups.")
        id_prefix = package_id_prefix(first["config"])
        if any(package_id_prefix(item["config"]) != id_prefix for item in by_rid.values()):
            raise ValueError("RID candidates use different NuGet package_id_prefix values and cannot be merged.")
        frameworks = package_frameworks(first["config"])
        primary = frameworks[0]
        rows = []
        for name in sorted(members):
            paths = {rid: Path(item["root"]) / "feed" / package_groups[rid][name]["path"] for rid, item in by_rid.items()}
            row = compose_package(paths, canonical, name, members[name], feed / package_groups[canonical][name]["path"], frameworks=frameworks, id_prefix=id_prefix)
            for rid in by_rid:
                if row["input_packages"][rid]["sha256"] != package_groups[rid][name]["sha256"]:
                    raise ValueError("Source package changed during composition.")
            rows.append(row)
        contract_files = tuple(contract_filename(fw, primary) for fw in frameworks)
        for rid, item in sorted(by_rid.items()):
            root = Path(item["root"])
            evidence = output / "evidence" / rid
            evidence.mkdir(parents=True)
            for name in ("candidate.json", "checksums.json", "package-inspection.json", "managed-inputs.json"):
                shutil.copyfile(root / name, evidence / name)
            for name in ("production-build.json", "production-config.json", "binding-plan.json", *contract_files, "source-inputs.json", "generated-files.json", "production-toolchain.lock.json", "native-dependencies.json"):
                shutil.copyfile(root / "evidence" / name, evidence / name)
        for name in ("source", "managed-inputs"):
            shutil.copytree(Path(first["root"]) / name, output / name)
        if inventory(output / "source")["fingerprint"] != first["state"]["source_fingerprint"] or inventory(output / "managed-inputs") != first["generated"]:
            raise ValueError("Common source snapshot changed during composition.")
        plans = {rid: item["plan"] for rid, item in by_rid.items()}
        for rid in sorted(by_rid):
            write_json(output / "inspections" / (rid + ".json"), inspect_feed(feed, first["config"], plans[rid], rid, plans))
        state = {"schema_version": 1, "status": "local_multi_rid_candidate", "created_at": now(), "version": first["state"]["version"],
                 "frameworks": list(frameworks), "rids": sorted(by_rid), "managed_origin_rid": canonical, "source_fingerprint": first["state"]["source_fingerprint"],
                 "abi_fingerprints": {rid: item["state"]["abi_fingerprint"] for rid, item in sorted(by_rid.items())}, "packages": rows,
                 "per_rid_validation": {rid: {"runtime": "not_run", "consumer_matrix": "not_run", "clean_machine": "not_run", "ci": "not_run"} for rid in by_rid},
                 "signing": "not_run", "public_release": "not_authorized", "wrapper_license": "MIT",
                 "note": "Composition does not reuse single-RID runtime results. The chosen managed assembly and merged assets require fresh consumption on every RID."}
        write_json(output / "multi-rid-candidate.json", state)
        write_json(output / "checksums.json", inventory(output))
    except BaseException as error:
        write_json(output / "merge-failure.json", {"status": "failed", "error": str(error), "at": now()})
        raise


def inspect_candidate(root: Path, rid: str, feed: Path | None = None) -> dict:
    """Verify the merged candidate and return an actual selected-RID inspection."""
    root = root.resolve()
    checksum = root / "checksums.json"
    if inventory(root, [path for path in tree_files(root) if path != checksum]) != read_json(checksum):
        raise ValueError("Merged candidate differs from its immutable inventory.")
    state = read_json(root / "multi-rid-candidate.json")
    rids = state["rids"]
    if state.get("status") != "local_multi_rid_candidate" or rid not in rids or len(rids) < 2 or len(set(rids)) != len(rids) or set(rids) - RIDS:
        raise ValueError("Unsupported/missing merged candidate RID.")
    canonical = state["managed_origin_rid"]
    if canonical not in rids:
        raise ValueError("Merged candidate has no managed-origin RID.")
    config = read_json(root / "evidence" / canonical / "production-config.json")
    frameworks = package_frameworks(config)
    primary = frameworks[0]
    plans = {platform: read_json(root / "evidence" / platform / "binding-plan.json") for platform in rids}
    if state["version"] != config["wrapper_version"] or state["abi_fingerprints"] != {platform: plan["abi_fingerprint"] for platform, plan in plans.items()}:
        raise ValueError("Merged version/ABI identity differs from its input plans.")
    sources, generated = inventory(root / "source"), inventory(root / "managed-inputs")
    if sources["fingerprint"] != state["source_fingerprint"]:
        raise ValueError("Merged source snapshot differs from its candidate identity.")
    contracts: dict[str, dict[str, dict]] = {fw: {} for fw in frameworks}
    for platform in rids:
        evidence = root / "evidence" / platform
        original = read_json(evidence / "candidate.json")
        if (original.get("rid") != platform or original.get("status") != "local_development_candidate"
                or original.get("packaging") != "succeeded" or original["version"] != state["version"]
                or original["abi_fingerprint"] != plans[platform]["abi_fingerprint"]
                or original["source_fingerprint"] != sources["fingerprint"]
                or read_json(evidence / "source-inputs.json")["fingerprint"] != sources["fingerprint"]
                or read_json(evidence / "managed-inputs.json") != generated):
            raise ValueError("Merged source/input evidence differs for RID: " + platform)
        names = {"OCCT.Wrapper." + module["name"] for module in plans[platform]["modules"]}
        for fw in frameworks:
            contract = read_json(evidence / contract_filename(fw, primary))
            if (contract.get("schema_version") != 1 or contract.get("status") != "metadata_read_only"
                    or set(contract["assemblies"]) != names
                    or any(not assembly.get("rows") for assembly in contract["assemblies"].values())):
                raise ValueError(f"Merged managed contract evidence ({fw}) is incomplete: {platform}")
            contracts[fw][platform] = contract
    for fw in frameworks:
        canonical_rows = {name: row["rows"] for name, row in contracts[fw][canonical]["assemblies"].items()}
        if any({name: row["rows"] for name, row in contract["assemblies"].items()} != canonical_rows for contract in contracts[fw].values()):
            raise ValueError(f"Merged RID managed contracts differ ({fw}).")
    inspection = inspect_feed(root / "feed", config, plans[rid], rid, plans)
    if {row["path"]: row["sha256"] for row in state["packages"]} != {row["path"]: row["sha256"] for row in inspection["packages"]}:
        raise ValueError("Merged package inventory differs from its candidate identity.")
    if inspection != read_json(root / "inspections" / (rid + ".json")):
        raise ValueError("Merged candidate inspection differs from its actual packages.")
    selected_feed = feed or root / "feed"
    if feed is not None and inspect_feed(feed, config, plans[rid], rid, plans) != inspection:
        raise ValueError("Copied merged feed differs from its candidate.")
    meta = meta_packages(config)
    expected_targets = targets(rids, frameworks).encode("utf-8")
    for row in inspection["packages"]:
        with zipfile.ZipFile(selected_feed / row["path"]) as archive:
            for fw in frameworks:
                lib = lib_prefix(fw)
                for module in row["modules"]:
                    if module in meta:
                        continue
                    name = "OCCT.Wrapper." + module
                    if zip_hash(archive, lib + name + ".dll") != contracts[fw][canonical]["assemblies"][name]["sha256"]:
                        raise ValueError(f"Merged assembly ({fw}) differs from the selected managed origin: {name}")
            if archive.read(f"buildTransitive/OCCT.Wrapper.{row['package']}.targets") != expected_targets:
                raise ValueError("Merged package RID guard/resource target differs from its contract.")
            if has_netstandard(frameworks) and archive.read(f"build/OCCT.Wrapper.{row['package']}.targets") != expected_targets:
                raise ValueError("Merged package build/ target differs from its contract.")
    return inspection


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate", type=Path, action="append", required=True)
    parser.add_argument("--managed-rid", choices=sorted(RIDS))
    parser.add_argument("--output", type=Path, required=True)
    arguments = parser.parse_args()
    merge(arguments.candidate, arguments.output, arguments.managed_rid)
    return 0
