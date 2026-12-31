"""Target framework definitions and compatibility rules for OCCT.CSharp.Wrapper.

Wrapper libraries dual-target net6.0;netstandard2.0 by default:
- lib/net6.0/ serves .NET 6, 7, 8, 9, 10, and 11 (and -windows variants) with
  zero external NuGet dependencies.
- lib/netstandard2.0/ serves .NET Standard 2.0/2.1 libraries and .NET Framework
  4.6.2 through 4.8.1 (with only System.Memory 4.5.5 on Foundation/Modeling for
  public Span<double>/ReadOnlySpan<double> evaluator delegates).

Unsupported older TFMs (e.g., net5.0, netcoreapp3.1, net461, netstandard1.x)
remain explicitly rejected.
"""
from __future__ import annotations

import re
from typing import Iterable


DEFAULT_PACKAGE_FRAMEWORK = "net6.0"
DEFAULT_PACKAGE_FRAMEWORKS = ("net6.0", "netstandard2.0")
SUPPORTED_NET_MAJORS = (6, 7, 8, 9, 10, 11)
SUPPORTED_NET_PACKAGE_FRAMEWORKS = tuple(f"net{major}.0" for major in SUPPORTED_NET_MAJORS)
SUPPORTED_PACKAGE_FRAMEWORKS = (*SUPPORTED_NET_PACKAGE_FRAMEWORKS, "netstandard2.0")

NETSTANDARD_MEMORY_DEPENDENCY = ("System.Memory", "4.5.5")
NETSTANDARD_MEMORY_OWNER_MODULE = "Foundation"
NETSTANDARD_ALLOWED_EXTERNAL_PREFIXES = (
    "System.Memory/",
    "System.Buffers/",
    "System.Numerics.Vectors/",
    "System.Runtime.CompilerServices.Unsafe/",
    "NETStandard.Library/",
    "Microsoft.NETCore.Platforms/",
)

NETFX_LOCK_FRAMEWORKS: dict[str, str] = {
    "net462": ".NETFramework,Version=v4.6.2",
    "net47": ".NETFramework,Version=v4.7",
    "net471": ".NETFramework,Version=v4.7.1",
    "net472": ".NETFramework,Version=v4.7.2",
    "net48": ".NETFramework,Version=v4.8",
    "net481": ".NETFramework,Version=v4.8.1",
}
SUPPORTED_NETFX_FRAMEWORKS = tuple(NETFX_LOCK_FRAMEWORKS)
NETSTANDARD_LOCK_FRAMEWORKS: dict[str, str] = {
    "netstandard2.0": ".NETStandard,Version=v2.0",
    "netstandard2.1": ".NETStandard,Version=v2.1",
}
SUPPORTED_NETSTANDARD_CONSUMER_FRAMEWORKS = tuple(NETSTANDARD_LOCK_FRAMEWORKS)

_NET_PACKAGE_TFM_RE = re.compile(r"^net(6|7|8|9|10|11)\.0$")
_NET_CONSUMER_TFM_RE = re.compile(r"^net(6|7|8|9|10|11)\.0(?P<os>-windows(?P<osver>\d+(?:\.\d+){1,3})?)?$")


def _validate_single_package_framework(value: object) -> str:
    if not isinstance(value, str) or value not in SUPPORTED_PACKAGE_FRAMEWORKS:
        supported = ", ".join(SUPPORTED_PACKAGE_FRAMEWORKS)
        raise ValueError(f"Unsupported wrapper package framework {value!r}; expected one of: {supported}.")
    return value


def package_framework(config: dict | None = None) -> str:
    """Return and validate the primary configured wrapper library TFM (default: net6.0)."""
    if config is None:
        return DEFAULT_PACKAGE_FRAMEWORK
    if "framework" in config:
        value = _validate_single_package_framework(config["framework"])
        if "frameworks" in config:
            fws = package_frameworks(config)
            if fws[0] != value:
                raise ValueError(f"Primary framework {value!r} must match frameworks[0] ({fws[0]!r}).")
        return value
    if "frameworks" in config:
        return package_frameworks(config)[0]
    return DEFAULT_PACKAGE_FRAMEWORK


def package_frameworks(config: dict | None = None) -> tuple[str, ...]:
    """Return the ordered tuple of target frameworks packed by the wrapper libraries.

    When a config specifies only 'framework' (single-TFM / legacy fixture), returns
    a 1-tuple. When it specifies 'frameworks', validates every entry and ensures
    the primary 'framework' (if also present) matches frameworks[0].
    """
    if config is None:
        return (DEFAULT_PACKAGE_FRAMEWORK,)
    if "frameworks" in config:
        raw = config["frameworks"]
        if not isinstance(raw, (list, tuple)) or not raw:
            raise ValueError("Config 'frameworks' must be a non-empty list of supported target frameworks.")
        validated = tuple(_validate_single_package_framework(item) for item in raw)
        if len(set(validated)) != len(validated):
            raise ValueError(f"Duplicate target frameworks in config: {validated!r}")
        if "framework" in config and config["framework"] != validated[0]:
            raise ValueError(
                f"Config 'framework' ({config['framework']!r}) must match 'frameworks'[0] ({validated[0]!r})."
            )
        return validated
    return (package_framework(config),)


def _normalize_frameworks(value: str | Iterable[str]) -> tuple[str, ...]:
    if isinstance(value, str):
        return (_validate_single_package_framework(value),)
    items = tuple(_validate_single_package_framework(item) for item in value)
    if not items or len(set(items)) != len(items):
        raise ValueError(f"Invalid target framework collection: {value!r}")
    return items


def framework_major(framework: str) -> int:
    match = _NET_PACKAGE_TFM_RE.fullmatch(framework)
    if not match:
        raise ValueError(f"Unsupported .NET base framework: {framework!r}")
    return int(match.group(1))


def nuspec_framework_aliases(framework: str) -> tuple[str, str]:
    _validate_single_package_framework(framework)
    if framework == "netstandard2.0":
        return ("netstandard2.0", ".NETStandard2.0")
    major = framework_major(framework)
    return (framework, f".NETCoreApp{major}.0")


def target_framework_attribute_name(framework: str) -> str:
    _validate_single_package_framework(framework)
    if framework == "netstandard2.0":
        return ".NETStandard,Version=v2.0"
    major = framework_major(framework)
    return f".NETCoreApp,Version=v{major}.0"


def lib_prefix(framework: str) -> str:
    _validate_single_package_framework(framework)
    return f"lib/{framework}/"


def content_prefix(frameworks: str | Iterable[str]) -> str:
    items = _normalize_frameworks(frameworks)
    if len(items) > 1:
        return "contentFiles/any/any/"
    return f"contentFiles/any/{items[0]}/"


def content_files_include(frameworks: str | Iterable[str]) -> str:
    items = _normalize_frameworks(frameworks)
    if len(items) > 1:
        return "any/any/occt/**/*"
    return f"any/{items[0]}/occt/**/*"


def has_netstandard(frameworks: str | Iterable[str]) -> bool:
    return "netstandard2.0" in _normalize_frameworks(frameworks)


def extra_package_dependencies(modules: Iterable[str], framework: str) -> dict[str, str]:
    """External NuGet dependencies required by a package group for one target framework."""
    _validate_single_package_framework(framework)
    if framework == "netstandard2.0" and NETSTANDARD_MEMORY_OWNER_MODULE in set(modules):
        return {NETSTANDARD_MEMORY_DEPENDENCY[0]: NETSTANDARD_MEMORY_DEPENDENCY[1]}
    return {}


def contract_filename(framework: str, primary: str) -> str:
    _validate_single_package_framework(framework)
    _validate_single_package_framework(primary)
    return "managed-contract.json" if framework == primary else f"managed-contract-{framework}.json"


def managed_members_filename(framework: str, primary: str) -> str:
    _validate_single_package_framework(framework)
    _validate_single_package_framework(primary)
    return "managed-members.json" if framework == primary else f"managed-members-{framework}.json"


def package_framework_label(frameworks: str | Iterable[str]) -> str:
    """Human-readable TFM summary for nuspec/project descriptions."""
    items = _normalize_frameworks(frameworks)
    if len(items) == 2 and items[0] == "net6.0" and items[1] == "netstandard2.0":
        return ".NET 6+ (net6.0), .NET Standard 2.0, and .NET Framework 4.6.2+ (netstandard2.0)"
    if len(items) == 1:
        fw = items[0]
        if fw == "net6.0":
            return ".NET 6+ (net6.0; compatible with .NET 6, 7, 8, 9, 10, 11)"
        if fw == "netstandard2.0":
            return ".NET Standard 2.0 / .NET Framework 4.6.2+ (netstandard2.0)"
        return f".NET {framework_major(fw)}+ ({fw})"
    return ", ".join(items)


def validate_consumer_framework(
    consumer_framework: str,
    pkg_frameworks: str | Iterable[str] = DEFAULT_PACKAGE_FRAMEWORK,
) -> dict:
    """Validate that a consumer TFM is supported and select its packaged TFM."""
    available = _normalize_frameworks(pkg_frameworks)
    if not isinstance(consumer_framework, str):
        raise ValueError("Consumer framework must be a string.")

    # 1. Modern .NET 6.0 through 11.0 (and -windows variants).
    match = _NET_CONSUMER_TFM_RE.fullmatch(consumer_framework)
    if match:
        consumer_major = int(match.group(1))
        compatible_net = [
            fw for fw in available
            if _NET_PACKAGE_TFM_RE.fullmatch(fw) and framework_major(fw) <= consumer_major
        ]
        if compatible_net:
            selected = max(compatible_net, key=framework_major)
            pkg_major: int | None = framework_major(selected)
        elif "netstandard2.0" in available:
            selected = "netstandard2.0"
            pkg_major = None
        else:
            raise ValueError(
                f"Consumer framework {consumer_framework} is older than available package frameworks {available}."
            )
        lock_framework = consumer_framework + "7.0" if match.group("os") == "-windows" else consumer_framework
        return {
            "family": "netcore",
            "consumer_framework": consumer_framework,
            "consumer_major": consumer_major,
            "package_framework": selected,
            "selected_package_framework": selected,
            "package_frameworks": list(available),
            "package_major": pkg_major,
            "lock_framework": lock_framework,
            "deps_target_prefix": f".NETCoreApp,Version=v{consumer_major}.0",
            "has_deps_json": True,
        }

    # 2. .NET Standard 2.0 / 2.1 class library consumers.
    if consumer_framework in NETSTANDARD_LOCK_FRAMEWORKS:
        if "netstandard2.0" not in available:
            raise ValueError(
                f"Consumer framework {consumer_framework} requires a netstandard2.0 package asset; available: {available}."
            )
        return {
            "family": "netstandard",
            "consumer_framework": consumer_framework,
            "consumer_major": None,
            "package_framework": "netstandard2.0",
            "selected_package_framework": "netstandard2.0",
            "package_frameworks": list(available),
            "package_major": None,
            "lock_framework": NETSTANDARD_LOCK_FRAMEWORKS[consumer_framework],
            "deps_target_prefix": None,
            "has_deps_json": False,
        }

    # 3. .NET Framework 4.6.2 through 4.8.1 consumers (via netstandard2.0).
    if consumer_framework in NETFX_LOCK_FRAMEWORKS:
        if "netstandard2.0" not in available:
            raise ValueError(
                f"Consumer framework {consumer_framework} requires a netstandard2.0 package asset; available: {available}."
            )
        return {
            "family": "netframework",
            "consumer_framework": consumer_framework,
            "consumer_major": None,
            "package_framework": "netstandard2.0",
            "selected_package_framework": "netstandard2.0",
            "package_frameworks": list(available),
            "package_major": None,
            "lock_framework": NETFX_LOCK_FRAMEWORKS[consumer_framework],
            "deps_target_prefix": None,
            "has_deps_json": False,
        }

    raise ValueError(
        f"Unsupported consumer framework {consumer_framework!r}; supported: "
        ".NET 6.0-11.0 (and -windows variants), netstandard2.0/2.1, and .NET Framework 4.6.2-4.8.1."
    )
