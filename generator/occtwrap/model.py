from __future__ import annotations

from dataclasses import asdict, dataclass, field
from pathlib import Path
import hashlib
import json
import os
import tempfile
import time


# RIDs whose 64-bit pointer/size_t ABI was reviewed for the measured raw-storage,
# allocator, fixed-array and exception-string categories (D176). Each run still
# re-measures these categories with its own frozen compiler; a RID is added only
# after its production tool lock exists.
REVIEWED_64BIT_RIDS = frozenset({"win-x64", "linux-x64"})


CONFIG_ROOT = Path(__file__).resolve().parents[1] / "config"


def platform_config(name: str, rid: str = "win-x64") -> Path:
    """Path of a single-platform reviewed contract file.

    win-x64 uses the reviewed file itself. Another RID uses the derived
    <stem>.<rid>.json written by tools/Translate-RidContracts.py from actual
    win-x64 and <rid> indexes; a missing variant fails instead of silently
    applying Windows symbols or LLP64 spellings to another RID. Callers read
    the returned path with their own read_json.
    """
    path = CONFIG_ROOT / name
    if rid != "win-x64":
        path = path.with_name(path.stem + "." + rid + ".json")
        if not path.is_file():
            raise ValueError("No reviewed " + rid + " variant of " + name)
    return path


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest().upper()


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write_json(path: Path, value) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary = tempfile.mkstemp(prefix=path.name + ".", dir=path.parent)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8", newline="\n") as stream:
            json.dump(value, stream, ensure_ascii=False, indent=2)
            stream.write("\n")
        for attempt in range(7):
            try:
                os.replace(temporary, path)
                break
            except PermissionError as error:
                # Windows readers can briefly omit FILE_SHARE_DELETE. Keep
                # the complete old report until atomic replacement succeeds;
                # persistent access errors still fail and retain their cause.
                if os.name != 'nt' or getattr(error, 'winerror', None) not in (5, 32, 33) or attempt == 6:
                    raise
                time.sleep(0.025 * 2**attempt)
    finally:
        Path(temporary).unlink(missing_ok=True)


def confined(root: Path, value: str | Path) -> Path:
    def physical(path: Path) -> Path:
        resolved = path.resolve()
        # Windows can retain the extended-length prefix while another thread
        # creates a parent directory. Normalize that spelling on both sides of
        # the containment check; this does not bypass filesystem resolution.
        text = str(resolved)
        if os.name == "nt" and text.startswith("\\\\?\\"):
            text = "\\\\" + text[8:] if text.startswith("\\\\?\\UNC\\") else text[4:]
            return Path(text)
        return resolved
    root = physical(root)
    result = physical(root / value)
    if result == root or not result.is_relative_to(root):
        raise ValueError(f"Path is outside the intended root: {value}; root={root}; resolved={result}")
    return result


def meta_packages(config: dict) -> dict[str, dict]:
    """Dependency-only packages: no bridge, assembly, Toolkit or type owner.

    All is required; retained candidates may predate its explicit flag.
    """
    selected = {module["name"]: module for module in config["modules"]
                if module.get("meta_package") or module["name"] == "All"}
    if "All" not in selected:
        raise ValueError("Configuration has no All dependency-only package.")
    for name, module in selected.items():
        if module.get("toolkits") or module.get("packages"):
            raise ValueError("Dependency-only package cannot own Toolkits or source packages: " + name)
    return selected


@dataclass
class Header:
    path: str
    include: str
    toolkit: str
    package: str
    module: str
    sha256: str


@dataclass
class Parameter:
    name: str
    type: str
    default: str | None = None


@dataclass
class Method:
    name: str
    kind: str
    result: str
    parameters: list[Parameter]
    signature: str
    access: str = "public"
    static: bool = False
    const: bool = False
    abstract: bool = False
    deleted: bool = False
    variadic: bool = False
    explicit: bool = False
    template: bool = False
    friend_owner: str | None = None
    native_symbol: str | None = None
    definition_available: bool = False
    virtual_method: bool = False
    linkage: str | None = None
    linkage_symbol: str | None = None
    linkage_reason: str | None = None
    native_toolkits: list[str] = field(default_factory=list)
    ref_qualifier: str | None = None
    canonical_result: str | None = None
    field_name: str | None = None
    field_owner: str | None = None
    field_extents: list[int] = field(default_factory=list)
    template_specialization: dict | None = None
    allocation_origin: dict | None = None
    immutable_cstring_origin: dict | None = None


@dataclass
class Field:
    name: str
    type: str
    static: bool = False
    bitfield: bool = False
    definition_available: bool = True
    native_symbol: str | None = None
    canonical_type: str | None = None
    readable: bool | None = None
    writable: bool | None = None
    linkage: str | None = None
    native_toolkits: list[str] = field(default_factory=list)
    array_extents: list[int] | None = None


@dataclass
class Record:
    name: str
    qualified_name: str
    header: str
    module: str
    bases: list[str] = field(default_factory=list)
    methods: list[Method] = field(default_factory=list)
    fields: list[str] = field(default_factory=list)
    field_declarations: list[Field] = field(default_factory=list)
    storage_fields: list[Field] = field(default_factory=list)
    storage_bases: list[str] = field(default_factory=list)
    storage_complete: bool = False
    nested_public: bool = False
    traits_measured: bool = False
    copy_assignable: bool | None = None
    nothrow_destructible: bool | None = None
    public_using: list[str] = field(default_factory=list)
    hidden_names: list[str] = field(default_factory=list)
    allocation_reason: str | None = None
    construction_linkage_reason: str | None = None
    abstract: bool = False
    template: bool = False
    concrete_template: dict | None = None
    type_spellings: dict | None = None
    persistent_template: dict | None = None
    transient: bool = False
    nested: bool = False
    public_destructor: bool = True
    heap_deletable: bool = True
    copyable: bool = True
    default_constructible: bool = False
    support_kind: str | None = None
    # D179 batch 7: 'global' uses ::new/::delete past the class's own allocation functions;
    # 'undestroyable' has no reachable destructor, so a proxy never destroys the object.
    lifetime = None  # A policy decision, not part of the index schema.

    def json(self):
        return asdict(self)

    @staticmethod
    def from_json(value: dict) -> Record:
        value = dict(value)
        value["methods"] = [
            Method(**{**method, "parameters": [Parameter(**p) for p in method["parameters"]]})
            for method in value.get("methods", [])
        ]
        value['field_declarations'] = [Field(**item) for item in value.get('field_declarations', [])]
        value['storage_fields'] = [Field(**item) for item in value.get('storage_fields', [])]
        return Record(**value)
