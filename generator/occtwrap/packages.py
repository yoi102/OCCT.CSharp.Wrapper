"""NuGet package layout: packages group whole modules; assemblies and bridges stay per module."""
from __future__ import annotations

import re

from .model import meta_packages
from .source import topological_order


DEFAULT_PACKAGE_ID_PREFIX = "OCCT.Wrapper"
PACKAGE_ID_PREFIX_PATTERN = re.compile(r"^OCCT\.Wrapper(?:\.[A-Za-z][A-Za-z0-9-]*)*$")


def package_id_prefix(config: dict | None = None) -> str:
    """Return the validated NuGet package ID prefix for a profile (default: OCCT.Wrapper)."""
    if not config:
        return DEFAULT_PACKAGE_ID_PREFIX
    value = config.get("package_id_prefix", DEFAULT_PACKAGE_ID_PREFIX)
    if not isinstance(value, str) or not PACKAGE_ID_PREFIX_PATTERN.fullmatch(value):
        raise ValueError(
            f"Invalid package_id_prefix {value!r}; expected 'OCCT.Wrapper' or 'OCCT.Wrapper.<Profile>'."
        )
    return value


def package_id(group: str, config: dict | None = None) -> str:
    """Return the full NuGet package ID for a package group under a profile."""
    if not isinstance(group, str) or not group:
        raise ValueError("Invalid package group name: " + repr(group))
    return f"{package_id_prefix(config)}.{group}"


def package_layout(config: dict, plan: dict | None = None) -> dict[str, dict]:
    """Return {package: {name, modules, depends_on, meta_package, description}} in configuration order.

    A module names its package with ``nuget_package`` (default: its own name).
    The package is named after one of its member modules, whose project packs
    it. Package dependencies are derived from module dependencies, so the two
    graphs cannot drift apart; a dependency-only package holds only itself.
    """
    configured = {module["name"]: module for module in config["modules"]}
    meta = meta_packages(config)
    if plan is None:
        product = {name: module for name, module in configured.items() if name not in meta}
    else:
        product = {module["name"]: module for module in plan["modules"]}
        unknown = sorted(set(product) - set(configured))
        if unknown or set(product) & set(meta):
            raise ValueError("Binding plan modules differ from the configuration: " + ", ".join(unknown or sorted(set(product) & set(meta))))
    modules = {**product, **meta}
    owner = {}
    for name in modules:
        package = configured[name].get("nuget_package", name)
        if not isinstance(package, str) or not package:
            raise ValueError("Invalid NuGet package name for module: " + name)
        if name in meta and package != name:
            raise ValueError("Dependency-only package cannot be grouped into another package: " + name)
        owner[name] = package
    layout: dict[str, dict] = {}
    for name in (module["name"] for module in config["modules"]):
        if name in owner:
            layout.setdefault(owner[name], {"name": owner[name], "modules": []})["modules"].append(name)
    for package, row in layout.items():
        if package not in row["modules"]:
            raise ValueError("A NuGet package must be named after one of its member modules: " + package)
        if package in meta and row["modules"] != [package]:
            raise ValueError("Dependency-only package cannot contain product modules: " + package)
    order = list(layout)
    for package, row in layout.items():
        dependencies = set()
        for name in row["modules"]:
            for dependency in modules[name]["depends_on"]:
                if dependency not in owner:
                    raise ValueError(f"Module dependency has no package: {name} -> {dependency}")
                dependencies.add(owner[dependency])
        dependencies.discard(package)
        row["depends_on"] = sorted(dependencies, key=order.index)
        row["meta_package"] = package in meta
        row["description"] = configured[package].get("description")
    # A cycle between packages would need duplicate assets or a circular PackageReference.
    topological_order({package: set(row["depends_on"]) for package, row in layout.items()})
    return layout


def module_packages(layout: dict[str, dict]) -> dict[str, str]:
    return {module: package for package, row in layout.items() for module in row["modules"]}
