"""Parse CMake metadata, never C++ declarations."""
from __future__ import annotations

from fnmatch import fnmatch
from pathlib import Path
import re

from .model import Header, sha256, write_json


def toolkit_inventory(source: Path, config: dict) -> dict:
    """Account for the complete upstream source, including non-adm targets.

    A configured toolkit is only an input selection, never evidence that its
    C# API was generated, compiled or exercised.
    """
    source = source.resolve(strict=True)
    module_file = source / "adm/MODULES"
    declared: dict[str, str] = {}
    for line in module_file.read_text(encoding="utf-8-sig").splitlines():
        parts = line.split("#", 1)[0].split()
        if not parts:
            continue
        for toolkit in parts[1:]:
            if toolkit in declared:
                raise ValueError("Duplicate upstream toolkit declaration: " + toolkit)
            declared[toolkit] = parts[0]
    directories: dict[str, Path] = {}
    for manifest in sorted((source / "src").glob("*/*/PACKAGES.cmake")):
        if manifest.parent.name in directories:
            raise ValueError("Duplicate source toolkit: " + manifest.parent.name)
        directories[manifest.parent.name] = manifest.parent
    missing_source = sorted(set(declared) - set(directories))
    if missing_source:
        raise ValueError("Upstream MODULES references absent toolkits: " + ", ".join(missing_source))
    owners: dict[str, str] = {}
    for module in config["modules"]:
        for name in module["toolkits"]:
            if name in owners:
                raise ValueError("Duplicate toolkit owner: " + name)
            if name not in directories:
                raise ValueError("Configured toolkit is absent from frozen source: " + name)
            owners[name] = module["name"]
    rows = []
    for name, directory in sorted(directories.items()):
        packages = []
        for entry in cmake_list(directory / "PACKAGES.cmake", f"OCCT_{name}_LIST_OF_PACKAGES"):
            package_dir = (directory / entry).resolve(strict=True)
            if not package_dir.is_relative_to(source):
                raise ValueError("Package escapes frozen source: " + entry)
            manifest = package_dir / "FILES.cmake"
            files = cmake_list(manifest, f"OCCT_{package_dir.name}_FILES")
            headers = [filename for filename in files if Path(filename).suffix in (".hxx", ".h", ".hpp")]
            packages.append({"name": package_dir.name, "source": package_dir.relative_to(source).as_posix(),
                             "manifest_sha256": sha256(manifest), "header_count": len(headers),
                             "shared_source": package_dir.parent != directory})
        cmake = directory / "CMakeLists.txt"
        cmake_text = re.sub(r"#[^\r\n]*", "", cmake.read_text(encoding="utf-8-sig"))
        kind = "executable" if re.search(r"set\s*\(\s*EXECUTABLE_PROJECT\s+ON\s*\)", cmake_text, re.I) else "library"
        rows.append({"toolkit": name, "upstream_module": declared.get(name, directory.parent.name),
                     "listed_in_adm_modules": name in declared, "kind": kind,
                     "owner": owners.get(name), "selection": "selected" if name in owners else "missing",
                     "source": directory.relative_to(source).as_posix(), "packages": packages,
                     "header_count": sum(p["header_count"] for p in packages),
                     "packages_sha256": sha256(directory / "PACKAGES.cmake"), "cmake_sha256": sha256(cmake),
                     "generation": "not_measured", "native_compile": "not_measured",
                     "managed_compile": "not_measured", "runtime": "not_measured"})
    missing = [row["toolkit"] for row in rows if row["selection"] == "missing"]
    return {"schema_version": 1, "status": "selection_complete" if not missing else "selection_incomplete",
            "meaning": "Source selection only; no binding or runtime completion is implied.",
            "adm_modules_sha256": sha256(module_file), "toolkit_count": len(rows),
            "selected_toolkit_count": len(owners), "missing_toolkits": missing,
            "source_only_toolkits": sorted(set(directories) - set(declared)), "toolkits": rows}


def cmake_list(path: Path, variable: str) -> list[str]:
    text = re.sub(r"#[^\r\n]*", "", path.read_text(encoding="utf-8-sig"))
    match = re.search(r"\bset\s*\(\s*" + re.escape(variable) + r"\s+([^)]*)\)", text, re.S | re.I)
    if not match:
        raise ValueError(f"Missing CMake list {variable}: {path}")
    return [token.strip('"') for token in re.findall(r'"[^"]*"|[^\s]+', match.group(1))]


def topological_order(graph: dict[str, set[str]]) -> list[str]:
    order: list[str] = []
    visiting: list[str] = []
    complete: set[str] = set()

    def visit(name: str) -> None:
        if name in complete:
            return
        if name in visiting:
            raise ValueError("Dependency cycle: " + " -> ".join(visiting[visiting.index(name):] + [name]))
        if name not in graph:
            raise ValueError(f"Unknown dependency: {name}")
        visiting.append(name)
        for dependency in sorted(graph[name]):
            visit(dependency)
        visiting.pop()
        complete.add(name)
        order.append(name)

    for name in sorted(graph):
        visit(name)
    return order


def discover(workspace: Path, config: dict, output: Path) -> dict:
    source = (workspace / config["source_root"]).resolve()
    upstream_inventory = toolkit_inventory(source, config)
    toolkit_kinds = {row['toolkit']: row['kind'] for row in upstream_inventory['toolkits'] if row['selection'] == 'selected'}
    write_json(output.parent / "upstream-inventory.json", upstream_inventory)
    inventory = {p.parent.name: p.parent for p in (source / "src").glob("*/*/PACKAGES.cmake")}
    modules = {m["name"]: m for m in config["modules"]}
    owners: dict[str, str] = {}
    for module in modules.values():
        for toolkit in module["toolkits"]:
            if toolkit not in inventory:
                raise ValueError(f"Configured toolkit is absent from frozen source: {toolkit}")
            if toolkit in owners:
                raise ValueError(f"Duplicate toolkit owner: {toolkit}")
            owners[toolkit] = module["name"]
    dependencies: dict[str, set[str]] = {name: set(m["depends_on"]) for name, m in modules.items()}
    headers: list[Header] = []
    excluded_headers: list[dict] = []
    inactive_headers: list[dict] = []
    metadata: list[dict] = []
    external: dict[str, list[str]] = {}
    include_owners: dict[str, str] = {}
    for toolkit in sorted(owners):
        directory = inventory[toolkit]
        packages_file = directory / "PACKAGES.cmake"
        extern_file = directory / "EXTERNLIB.cmake"
        for path in (packages_file, extern_file):
            metadata.append({"path": str(path.relative_to(source)), "sha256": sha256(path)})
        links = cmake_list(extern_file, f"OCCT_{toolkit}_EXTERNAL_LIBS")
        external[toolkit] = links
        for link in links:
            if link in inventory and link not in owners:
                raise ValueError(f"Unowned required toolkit: {toolkit} -> {link}")
            if link in owners and owners[link] != owners[toolkit]:
                dependencies[owners[toolkit]].add(owners[link])
        for package_entry in cmake_list(packages_file, f"OCCT_{toolkit}_LIST_OF_PACKAGES"):
            package_directory = (directory / package_entry).resolve(strict=True)
            if not package_directory.is_relative_to(source):
                raise ValueError('Package escapes frozen source: ' + package_entry)
            package = package_directory.name
            manifest = package_directory / "FILES.cmake"
            metadata.append({"path": str(manifest.relative_to(source)), "sha256": sha256(manifest)})
            module = config.get("package_owner_overrides", {}).get(package, config.get("type_toolkit_owner_overrides", {}).get(toolkit, owners[toolkit]))
            if module not in modules:
                raise ValueError(f"Unknown package owner: {package} -> {module}")
            # A type-owning module may use a toolkit carried by a lower runtime module.
            if module != owners[toolkit]:
                dependencies[module].add(owners[toolkit])
            for file_name in cmake_list(manifest, f"OCCT_{package}_FILES"):
                if not file_name.endswith(config["header_suffix"]):
                    continue
                exclusions = [pattern for pattern in config["exclude_headers"] if fnmatch(file_name, pattern)]
                if exclusions:
                    excluded_headers.append({"include": file_name, "module": module, "toolkit": toolkit, "package": package,
                                             "patterns": exclusions, "reason": "configured private/infrastructure header exclusion"})
                    continue
                path = package_directory / file_name
                if not path.is_file():
                    raise ValueError(f"Metadata references missing header: {path}")
                requirements = config.get('header_feature_requirements', {}).get(file_name, {})
                features = config.get('occt_build', {}).get('features', {})
                if (not isinstance(requirements, dict) or any(name not in features or type(value) is not bool
                                                            for name, value in requirements.items())):
                    raise ValueError('Invalid header feature applicability: ' + file_name)
                if any(features[name] != value for name, value in requirements.items()):
                    inactive_headers.append({'include': file_name, 'path': str(path), 'sha256': sha256(path),
                                             'module': module, 'toolkit': toolkit, 'package': package,
                                             'required_features': requirements,
                                             'reason': 'Header belongs to a different native backend context; full-profile union coverage still required'})
                    continue
                # Headers that include an OS SDK unconditionally (for example <windows.h>)
                # only compile on that OS family; other RIDs record them as inactive.
                platforms = config.get('header_platform_requirements', {}).get(file_name)
                if platforms is not None:
                    if (not isinstance(platforms, list) or not platforms
                            or any(item not in ('win', 'linux', 'osx') for item in platforms)):
                        raise ValueError('Invalid header platform applicability: ' + file_name)
                    if config['rid'].split('-', 1)[0] not in platforms:
                        inactive_headers.append({'include': file_name, 'path': str(path), 'sha256': sha256(path),
                                                 'module': module, 'toolkit': toolkit, 'package': package,
                                                 'required_platforms': platforms,
                                                 'reason': 'Header includes an OS SDK of another platform unconditionally; full-RID union coverage still required'})
                        continue
                if file_name in include_owners:
                    raise ValueError(f"Ambiguous flattened header name: {file_name}")
                include_owners[file_name] = str(path)
                headers.append(Header(str(path), file_name, toolkit, package, module, sha256(path)))
    order = topological_order(dependencies)
    result = {
        "schema_version": 1,
        "status": "discovered_not_generated_or_compiled",
        "headers": [h.__dict__ for h in sorted(headers, key=lambda h: (order.index(h.module), h.include))],
        "modules": [{"name": name, **modules[name], "depends_on": sorted(dependencies[name])} for name in order],
        "toolkit_owners": owners,
        "toolkit_kinds": toolkit_kinds,
        "toolkit_dependencies": external,
        "metadata": metadata,
        "excluded_headers": excluded_headers,
        "inactive_headers": inactive_headers,
        "native_binary_verification": "not_run",
        "upstream_inventory": {key: value for key, value in upstream_inventory.items() if key != "toolkits"},
        "coverage": {"candidate_headers": len(headers), "excluded_headers": len(excluded_headers),
                     "inactive_headers": len(inactive_headers), "full_occt_class_denominator": None},
    }
    write_json(output, result)
    return result
