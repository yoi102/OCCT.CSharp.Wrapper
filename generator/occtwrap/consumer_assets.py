"""Trace restored and published wrapper assets back to one actual candidate feed.

This checks files after an explicit restore/publish. It never builds or runs the
consumer and does not substitute for loaded-module or clean-machine evidence.
"""
from __future__ import annotations

from pathlib import Path, PurePosixPath
import argparse
import base64
import hashlib
import json
import re
import sys
import xml.etree.ElementTree as ET
import zipfile

from .delivery import inspect_feed, zip_hash
from .frameworks import (
    NETSTANDARD_ALLOWED_EXTERNAL_PREFIXES,
    content_prefix,
    extra_package_dependencies,
    has_netstandard,
    lib_prefix,
    package_frameworks,
    validate_consumer_framework,
)
from .model import confined, read_json, sha256, write_json
from .packages import package_id_prefix


PREFIX = "OCCT.Wrapper."
ASSEMBLY_PREFIX = "OCCT.Wrapper."


def build_workspace(run: Path, requested: Path | None = None) -> Path:
    """Resolve the original build root, independently of consumer/tool sources."""
    run = run.resolve(strict=True)
    build = read_json(run / "production-build.json")
    commands = build.get("commands", [])
    if not commands or build.get("status") != "packed":
        raise ValueError("Consumer provenance requires completed production command evidence.")
    root = Path(commands[0]["working_directory"]).resolve(strict=True)
    if run != confined(root, "reports/runs/" + build["run_id"]):
        raise ValueError("Build evidence is not in its recorded production workspace.")
    if requested is not None and requested.resolve(strict=True) != root:
        raise ValueError("Requested workspace differs from the recorded production workspace.")
    if read_json(run / "source-inputs.json")["fingerprint"] != build["source_fingerprint"]:
        raise ValueError("Build source fingerprint differs from its recorded inputs.")
    return root


def relative_file(root: Path, name: str) -> Path:
    path = PurePosixPath(name)
    if not name or path.is_absolute() or any(part in ("..", ".") for part in name.split("/")) or "\\" in name or ":" in name:
        raise ValueError("Unsafe asset path: " + name)
    return confined(root, name)


def hash512(path: Path) -> str:
    digest = hashlib.sha512()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return base64.b64encode(digest.digest()).decode("ascii")


def wrapper_entries(values: dict, prefix: str = PREFIX) -> dict:
    return {key: value for key, value in values.items() if key.casefold().startswith(prefix.casefold())}


def select_manifest(document: dict, rid: str) -> dict:
    schema = document.get("schema_version")
    if schema == 1:
        selected = document
    elif schema == 2 and isinstance(document.get("variants"), dict) and rid in document["variants"]:
        selected = document["variants"][rid]
    else:
        raise ValueError("Unsupported deployment manifest or absent RID: " + rid)
    if selected.get("schema_version") != 1 or selected.get("rid") != rid:
        raise ValueError("Deployment variant redirects to a different schema/RID: " + rid)
    return selected


def check_dependencies(actual: dict, dependencies: list[str], version: str, context: str,
                       extra: dict[str, str] | None = None, prefix: str = PREFIX) -> None:
    expected_wrapper = {prefix + name for name in dependencies}
    extra = extra or {}
    if set(actual) != expected_wrapper | set(extra):
        raise ValueError("Resolved dependency graph differs from candidate: " + context)
    for dep_id in expected_wrapper:
        if actual[dep_id].replace(" ", "") not in (version, f"[{version}]", f"[{version},{version}]"):
            raise ValueError("Resolved dependency version differs from candidate: " + context)
    for dep_id, dep_ver in extra.items():
        if actual[dep_id].replace(" ", "") not in (dep_ver, f"[{dep_ver}]", f"[{dep_ver},{dep_ver}]", f"[{dep_ver},)"):
            raise ValueError(f"Resolved external dependency {dep_id} differs from candidate: {context}")


def inspect_consumption(feed: Path, inspection: dict, assets_path: Path, lock_path: Path,
                        cache: Path, publish: Path, project: Path, *, framework: str = "net10.0") -> dict:
    """inspection is the actual output of delivery.inspect_feed, not a template."""
    if inspection.get("status") != "package_contents_checked":
        raise ValueError("Actual package inspection is required before inspecting consumers.")
    pkg_frameworks = package_frameworks(inspection)
    checked_framework = validate_consumer_framework(framework, pkg_frameworks)
    selected_pkg_framework = checked_framework["selected_package_framework"]
    consumer_family = checked_framework["family"]
    content_root = content_prefix(pkg_frameworks)
    lib_root = lib_prefix(selected_pkg_framework)
    expect_build_targets = has_netstandard(pkg_frameworks)
    rid, version = inspection["rid"], inspection["version"]
    pkg_prefix = package_id_prefix(inspection) + "."
    rids = set(inspection.get("rids", [rid]))
    manifest_schema = inspection.get("deployment_manifest_schema", 1)
    if rid not in rids or manifest_schema not in (1, 2) or (manifest_schema == 1 and rids != {rid}):
        raise ValueError("Package inspection has an inconsistent RID/schema identity.")
    cache, publish, project = cache.resolve(), publish.resolve(), project.resolve()
    assets, locked = read_json(assets_path), read_json(lock_path)
    folders = {Path(path).resolve() for path in assets["packageFolders"]}
    if folders != {cache}:
        raise ValueError("Restore used an unexpected package cache or fallback folder.")
    restore = assets["project"]["restore"]
    if Path(restore["packagesPath"]).resolve() != cache or Path(restore["projectPath"]).resolve() != project:
        raise ValueError("Restore project/cache identity differs from this consumer.")
    for restored_framework in restore.get("frameworks", {}).values():
        if restored_framework.get("projectReferences"):
            raise ValueError("Source ProjectReference is forbidden in package consumption.")
    if any(node.tag.rsplit("}", 1)[-1] in ("ProjectReference", "Reference") for node in ET.parse(project).iter()):
        raise ValueError("Consumer source contains a ProjectReference or direct assembly Reference.")
    if any(value.get("type") != "package" for value in assets["libraries"].values()):
        raise ValueError("Resolved assets include a source project or non-package library.")
    allowed_prefixes = (pkg_prefix, "Microsoft.NETCore.App.", "Microsoft.AspNetCore.App.", "Microsoft.WindowsDesktop.App.")
    if selected_pkg_framework == "netstandard2.0":
        allowed_prefixes = (*allowed_prefixes, *NETSTANDARD_ALLOWED_EXTERNAL_PREFIXES)
    for identity in assets["libraries"]:
        if not identity.startswith(allowed_prefixes):
            raise ValueError("Unexpected external package in isolated consumer: " + identity)
    targets = assets["targets"]
    if consumer_family == "netcore":
        if set(targets) != {framework, framework + "/" + rid}:
            raise ValueError("Consumer must resolve exactly the requested framework and candidate RID.")
    elif consumer_family == "netframework":
        if set(targets) not in ({framework}, {framework, framework + "/" + rid}):
            raise ValueError("Consumer must resolve the requested .NET Framework target (with or without candidate RID).")
    else:
        if set(targets) != {framework}:
            raise ValueError("Library consumer must resolve the requested .NET Standard target.")
    # NuGet 7 preserves the project alias in assets targets, while lock files
    # use the canonical framework name (e.g., net10.0-windows7.0 or .NETFramework,Version=v4.8).
    lock_framework = checked_framework["lock_framework"]
    if consumer_family == "netcore" and lock_framework != framework:
        metadata = assets["project"].get("frameworks", {}).get(framework, {})
        if metadata.get("targetAlias") != framework or metadata.get("framework") != lock_framework:
            raise ValueError("Restored Windows framework alias differs from its canonical framework.")
    lock_groups = locked.get("dependencies", {})
    if not lock_groups or not set(lock_groups) <= {lock_framework, lock_framework + "/" + rid}:
        raise ValueError("Lock file has an unexpected framework/RID.")
    expected = {pkg_prefix + row["package"] + "/" + version: row for row in inspection["packages"]}
    if not expected or set(wrapper_entries(assets["libraries"], pkg_prefix)) != set(expected):
        raise ValueError("Resolved wrapper package group/version differs from the candidate.")
    for target in targets.values():
        if set(wrapper_entries(target, pkg_prefix)) != set(expected):
            raise ValueError("Restore target has a missing, extra or mixed wrapper package.")
    # Record all input hashes, including non-wrapper SDK/runtime pack references.
    rows, deployed, foreign_names = [], {}, set()
    for identity, row in sorted(expected.items()):
        identifier = identity.split("/", 1)[0]
        package = relative_file(feed, row["path"])
        if sha256(package) != row["sha256"]:
            raise ValueError("Candidate package changed after inspection: " + identity)
        digest512 = hash512(package)
        library = assets["libraries"][identity]
        package_path = identifier.lower() + "/" + version.lower()
        if library.get("path") != package_path or library.get("sha512") != digest512:
            raise ValueError("Resolved package path/content hash differs: " + identity)
        directory = relative_file(cache, package_path)
        cached = relative_file(directory, identifier.lower() + "." + version.lower() + ".nupkg")
        if sha256(cached) != row["sha256"]:
            raise ValueError("Cached nupkg differs from the candidate feed: " + identity)
        if Path(str(cached) + ".sha512").read_text(encoding="utf-8-sig").strip() != digest512:
            raise ValueError("NuGet cache hash sidecar differs: " + identity)
        matches = [group[identifier] for group in lock_groups.values() if identifier in group]
        if not matches or any(item.get("type") not in ("Direct", "Transitive") or item.get("resolved") != version
                              or item.get("contentHash") != digest512 for item in matches):
            raise ValueError("Lock file package/version/content hash differs: " + identity)
        with zipfile.ZipFile(package) as archive:
            entries = {item.filename for item in archive.infolist() if not item.is_dir()}
            managed = {name for name in entries if name.startswith(lib_root)}
            native = {name for name in entries if name.startswith("native/" + rid + "/")}
            all_native = {name for name in entries if name.startswith("native/")}
            if any(name.startswith("runtimes/") for name in entries):
                raise ValueError("Package must store native assets under native/<rid>/ rather than runtimes/: " + identity)
            foreign_names.update(PurePosixPath(name).name for name in all_native - native)
            if any(not any(name.startswith(f"native/{platform}/") for platform in rids) for name in all_native):
                raise ValueError("Package contains a native asset outside inspected RIDs: " + identity)
            build_transitive = {name for name in entries if name.startswith("buildTransitive/")}
            build_direct = {name for name in entries if name.startswith("build/")}
            if build_transitive != {f"buildTransitive/{identifier}.targets"}:
                raise ValueError("Expected one resource-copy target per module: " + identity)
            if expect_build_targets and build_direct != {f"build/{identifier}.targets"}:
                raise ValueError("Expected matching build/ target for .NET Framework support: " + identity)
            build_all = build_transitive | build_direct
            content = {name for name in entries if name.startswith(content_root)}
            for module in row["modules"]:
                document = json.loads(archive.read(content_root + f"occt/manifests/{module}.json"))
                if document.get("schema_version") != manifest_schema or (manifest_schema == 2 and set(document["variants"]) != rids):
                    raise ValueError("Package manifest differs from inspected schema/RIDs: " + identity)
                if select_manifest(document, rid).get("module") != module:
                    raise ValueError("Package manifest belongs to another module: " + identity)
            # Package dependencies come from the inspected feed; module manifests keep the finer module graph.
            dependencies = row["depends_on"]
            extra_deps = extra_package_dependencies(row["modules"], selected_pkg_framework)
            for match in matches:
                check_dependencies(match.get("dependencies", {}), dependencies, version, "lock " + identity, extra=extra_deps, prefix=pkg_prefix)
            used = managed | all_native | build_all | content
            if not used <= set(library.get("files", [])):
                raise ValueError("Restore file inventory omits package assets: " + identity)
            is_transitive = all(match["type"] == "Transitive" for match in matches)
            for target_name, target in targets.items():
                item = target[identity]
                check_dependencies(item.get("dependencies", {}), dependencies, version, target_name + " " + identity, extra=extra_deps, prefix=pkg_prefix)
                if item.get("type") != "package" or set(item.get("compile", {})) != managed or set(item.get("runtime", {})) != managed:
                    raise ValueError("Compile/runtime asset selection differs: " + identity)
                selected_build = set(item.get("build", {})) | set(item.get("buildTransitive", {}))
                if selected_build != build_transitive and (not expect_build_targets or selected_build != build_direct):
                    raise ValueError("Package build target selection differs: " + identity)
                content_selection = item.get("contentFiles", {})
                # NuGet does not flow contentFiles through transitive references.
                # It records an empty-group marker; buildTransitive still copies
                # every resource, whose cache/publish bytes are checked below.
                transitive_marker = (is_transitive
                                     and ((set(content_selection) == {"contentFiles/any/any/_._"}
                                           and content_selection["contentFiles/any/any/_._"].get("codeLanguage") == "any")
                                          or (not content_selection and consumer_family in ("netframework", "netstandard"))))
                if (set(content_selection) != content and not transitive_marker) or any(value.get("buildAction") != "None" or value.get("copyToOutput", False) is not False for value in content_selection.values()):
                    raise ValueError("Resources must be non-compiled content copied by the package target: " + identity)
                if item.get("native") or item.get("runtimeTargets"):
                    raise ValueError("Native assets must deploy under occt/native/ via targets rather than flat runtimes/: " + identity)
            for name in sorted(used):
                expected_hash = zip_hash(archive, name)
                if sha256(relative_file(directory, name)) != expected_hash:
                    raise ValueError("Extracted cache asset differs from nupkg: " + name)
                if name in build_all or name in all_native - native:
                    continue
                if consumer_family == "netstandard":
                    continue
                if name in content:
                    output = name.removeprefix(content_root)
                elif name in native:
                    output = "occt/native/" + PurePosixPath(name).name
                else:
                    output = PurePosixPath(name).name
                collision = output.casefold() if rid.startswith("win-") else output
                if collision in deployed:
                    raise ValueError("Published asset has more than one owner: " + output)
                if sha256(relative_file(publish, output)) != expected_hash:
                    raise ValueError("Published asset differs from the candidate: " + output)
                deployed[collision] = {"path": output, "package": identity, "member": name, "sha256": expected_hash}
            rows.append({"identity": identity, "package": str(package), "cache_package": str(cached),
                         "sha256": row["sha256"], "sha512": digest512, "checked_cache_assets": len(used),
                         "managed": sorted(managed), "native": sorted(native), "packaged_native": sorted(all_native),
                         "depends_on": dependencies, "extra_dependencies": extra_deps})
    for group in lock_groups.values():
        if any(identifier + "/" + value.get("resolved", "") not in expected for identifier, value in wrapper_entries(group, pkg_prefix).items()):
            raise ValueError("Lock file contains an extra/mixed wrapper package.")
    if consumer_family != "netstandard":
        expected_content = {value["path"] for value in deployed.values() if value["path"].startswith("occt/")}
        actual_content = {path.relative_to(publish).as_posix() for path in (publish / "occt").rglob("*") if path.is_file()}
        if expected_content != actual_content:
            raise ValueError("Published OCCT resources/manifests differ from the candidate inventory.")
        for path in publish.rglob("*"):
            if not path.is_file() or (path.name not in foreign_names and not path.name.startswith((ASSEMBLY_PREFIX, "lib" + ASSEMBLY_PREFIX, "TK", "libTK"))):
                continue
            relative = path.relative_to(publish).as_posix()
            key = relative.casefold() if rid.startswith("win-") else relative
            if key not in deployed:
                raise ValueError("Undeclared wrapper/OCCT file in publish output: " + relative)
    inputs_list = [project, assets_path, lock_path]
    trimmed: set[str] = set()
    if checked_framework["has_deps_json"]:
        deps_path = publish / (project.stem + ".deps.json")
        inputs_list.append(deps_path)
        deps = read_json(deps_path)
        runtime_target = deps["runtimeTarget"]["name"]
        if runtime_target != checked_framework["deps_target_prefix"] + "/" + rid:
            raise ValueError("Published deps runtime target differs from the requested framework/RID.")
        runtime = deps["targets"][runtime_target]
        # The SDK's default TrimDepsJsonLibrariesWithoutAssets drops a transitive
        # library with no runtime/native asset (an Essentials-style metapackage)
        # from deps.json together with the edges to it. Only that exact set may be
        # absent; direct references and every package with assets must remain.
        direct = {identifier for group in lock_groups.values() for identifier, value in wrapper_entries(group, pkg_prefix).items()
                  if value.get("type") == "Direct"}
        trimmed = {row["identity"] for row in rows
                   if not row["managed"] and not row["native"] and row["identity"].split("/", 1)[0] not in direct}
        if set(wrapper_entries(deps["libraries"], pkg_prefix)) != set(expected) - trimmed or set(wrapper_entries(runtime, pkg_prefix)) != set(expected) - trimmed:
            raise ValueError("Published deps wrapper package group differs.")
        trimmed_packages = {identity.split("/", 1)[0].removeprefix(pkg_prefix) for identity in trimmed}
        for row in rows:
            identity = row["identity"]
            if identity in trimmed:
                continue
            library = deps["libraries"][identity]
            if library.get("type") != "package" or library.get("sha512") != "sha512-" + row["sha512"]:
                raise ValueError("Published deps package identity/hash differs: " + identity)
            item = runtime[identity]
            kept = [name for name in row["depends_on"] if name not in trimmed_packages]
            check_dependencies(item.get("dependencies", {}), kept, version, "deps " + identity, extra=row["extra_dependencies"], prefix=pkg_prefix)
            if set(item.get("runtime", {})) != set(row["managed"]) or item.get("native") or item.get("runtimeTargets"):
                raise ValueError("Published deps asset selection differs: " + identity)
    return {"schema_version": 1, "status": "passed_asset_provenance_only", "rid": rid, "version": version,
            "package_framework": selected_pkg_framework, "package_frameworks": list(pkg_frameworks),
            "consumer_framework": framework, "consumer_family": consumer_family,
            "abi_fingerprint": inspection["abi_fingerprint"], "packages": rows, "published_assets": list(deployed.values()),
            "inputs": [{"path": str(path), "sha256": sha256(path)} for path in inputs_list],
            "deps_trimmed_without_assets": sorted(trimmed),
            "deps_json": "checked" if checked_framework["has_deps_json"] else f"not_applicable_for_{consumer_family}",
            "package_cache": str(cache), "publish_directory": str(publish), "runtime": "not_checked",
            "loaded_modules": "not_checked", "clean_machine": "not_checked"}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", type=Path, help="Optional original build root; inferred from verified build evidence when omitted.")
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--build-run", type=Path)
    source.add_argument("--merged-candidate", type=Path)
    parser.add_argument("--rid", help="Required when consuming a merged candidate.")
    parser.add_argument("--framework", default="net10.0", help="Consumer target framework (.NET 6-11, netstandard2.0/2.1, or .NET Framework 4.6.2-4.8.1).")
    for name in ("feed", "assets", "lock", "cache", "publish", "project", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    from .managed_contracts import independent_output
    independent_output([args.merged_candidate or args.build_run, args.feed, args.cache, args.publish], args.output)
    if args.output.exists():
        raise ValueError("Asset-provenance report already exists; use a new run.")
    try:
        if args.merged_candidate:
            from .multi_rid import inspect_candidate
            if not args.rid:
                raise ValueError("Merged consumption requires --rid.")
            copied = inspect_candidate(args.merged_candidate, args.rid, args.feed)
        else:
            build = read_json(args.build_run / "production-build.json")
            if build.get("status") != "packed" or (args.rid and args.rid != build["rid"]):
                raise ValueError("Consumer provenance requires an actual packed production run for this RID.")
            config = read_json(args.build_run / "production-config.json")
            plan = read_json(args.build_run / "binding-plan.json")
            workspace = build_workspace(args.build_run, args.workspace)
            original = inspect_feed(confined(workspace, build["feed"]), config, plan, build["rid"])
            if original != read_json(args.build_run / "package-inspection.json"):
                raise ValueError("Original feed differs from the completed production package inspection.")
            copied = inspect_feed(args.feed, config, plan, build["rid"])
            if original != copied:
                raise ValueError("Consumer feed differs from the original production run.")
        result = inspect_consumption(args.feed, copied, args.assets, args.lock, args.cache, args.publish, args.project, framework=args.framework)
        result["merged_candidate" if args.merged_candidate else "build_run"] = str((args.merged_candidate or args.build_run).resolve())
        write_json(args.output, result)
    except Exception as error:
        write_json(args.output, {"status": "failed", "error": str(error), "runtime": "not_checked"})
        raise
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as error:
        print(str(error), file=sys.stderr)
        raise SystemExit(1)
