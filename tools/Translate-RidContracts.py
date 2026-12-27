"""Derive linux-x64 source contracts from their reviewed win-x64 contracts (D176).

The contracts describe OCCT source declarations, which are identical on both
RIDs. Only the compiler-level identity differs: native symbols use the MSVC or
Itanium mangling, and size_t spells as 'unsigned long long' (LLP64) or
'unsigned long' (LP64). Each win-x64 symbol is resolved to its declaration in
an actual win-x64 index and then to the same declaration in an actual linux-x64
index; every field of the contract that equals the win-x64 declaration's field
(signature, parameters, result, linkage symbol, ...) takes the linux-x64 value.
Nothing is guessed: unresolved symbols and leftover LLP64 spellings that no
declaration explains are reported and nothing is written.

Two kinds of files:
- RID-keyed files gain a "linux-x64" key next to "win-x64" (--keyed).
- Single-platform files gain a sibling <stem>.linux-x64.json, which
  model.platform_config selects on linux-x64 (--variants).

Platform-semantic files (DLL export gaps, MSVC warning numbers) are not
translated; they are started empty for linux-x64 and filled from Linux evidence.
"""
from pathlib import Path
import argparse
import copy
import json
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "generator"))
from occtwrap.model import read_json

COPY = ("inline-template-storage.json", "dynamic-numeric-storage.json", "inline-template-views.json", "unsigned-vector-abs.json")
SYMBOLS = ("argument-vectors.json", "buffer-views.json", "collection-iterators.json", "document-cursors.json",
           "mesh-iterators.json", "owned-iterators.json", "owned-storage.json", "retained-cstrings.json",
           "style-values.json")
# native-linkage/native-definitions record Windows DLL export gaps (OCCT methods
# without export annotations); ELF default visibility exports them, so Linux
# starts empty and the linux-x64 linkage verification fails closed on any gap.
# vector-native-diagnostics records MSVC warning numbers.
PLATFORM = ("native-linkage.json", "native-definitions.json", "vector-native-diagnostics.json")
VARIANTS = ("allocator-operations.json", "allocator-storage.json", "call-borrowed-transients.json", "descriptor-strings.json",
            "exception-cstrings.json", "feature-form-state.json", "fixed-array-arguments.json", "persistence-callbacks.json",
            "scoped-callbacks.json", "shape-set-streams.json", "step-streams.json", "surface-properties.json",
            "topology-cursors.json", "value-references.json", "reviewed-inputs.json")
# Rows that belong to one RID by declaration; a variant keeps only its own RID's rows.
VARIANT_RID_ROWS = {"reviewed-inputs.json": ("window_handles",)}
# Private fields compiled only on Windows; the linux-x64 record must not have them.
WINDOWS_ONLY_FIELDS = {("NCollection_WinHeapAllocator", "myHeapH"):
                       "NCollection_WinHeapAllocator.hxx declares it under #if defined(_WIN32) || defined(__WIN32__)"}
LLP64 = re.compile(r"\bunsigned long long\b|(?<!unsigned )\blong long\b")


def lp64(text: str) -> str:
    """The LP64 spelling of the LLP64 64-bit integer spellings."""
    return re.sub(r"\bunsigned long long\b", "unsigned long", re.sub(r"(?<!unsigned )\blong long\b", "long", text))


def is_msvc(value) -> bool:
    return isinstance(value, str) and value.startswith("?") and "@" in value


def declarations(index: dict):
    for collection in ("records", "implementation_records"):
        for record in index.get(collection, []):
            for method in record.get("methods", []):
                if method.get("native_symbol"):
                    yield record["qualified_name"], method


class Translator:
    def __init__(self, windows: dict, linux: dict, storage_overrides: dict):
        self.by_symbol, self.by_signature, self.by_lp64, self.win_by_signature = {}, {}, {}, {}
        for owner, method in declarations(windows):
            self.by_symbol.setdefault(method["native_symbol"], (owner, method))
        for collection in ("records", "implementation_records"):
            for record in windows.get(collection, []):
                for method in record.get("methods", []):
                    self.win_by_signature.setdefault((record["qualified_name"], method["signature"]), method)
        for collection in ("records", "implementation_records"):
            for record in linux.get(collection, []):
                for method in record.get("methods", []):
                    owner = record["qualified_name"]
                    self.by_signature.setdefault((owner, method["signature"]), method)
                    self.by_lp64.setdefault((owner, lp64(method["signature"])), []).append(method)
        self.linux_records = {r["qualified_name"]: r for r in linux.get("records", [])}
        self.storage_overrides = storage_overrides
        self.override_fingerprints = {}
        self.unresolved, self.converted, self.leftover = [], [], []

    def resolve(self, symbol: str):
        found = self.by_symbol.get(symbol)
        if found is None:
            self.unresolved.append({"symbol": symbol, "reason": "not in the win-x64 index"})
            return None
        owner, win = found
        linux = self.by_signature.get((owner, win["signature"]))
        if linux is None:
            matches = self.by_lp64.get((owner, lp64(win["signature"])), [])
            if len(matches) != 1:
                self.unresolved.append({"symbol": symbol, "owner": owner, "signature": win["signature"],
                                        "reason": "linux-x64 index has %d matching declarations" % len(matches)})
                return None
            linux = matches[0]
            self.converted.append({"owner": owner, "win_signature": win["signature"], "linux_signature": linux["signature"]})
        return win, linux

    def resolve_signature(self, signature: str):
        """Declarations without a native symbol (for example missing definitions)."""
        owner = signature[:signature.index("(")].rsplit("::", 1)[0]
        win = self.win_by_signature.get((owner, signature))
        if win is None:
            self.unresolved.append({"signature": signature, "reason": "signature not in the win-x64 index"})
            return None
        linux = self.by_signature.get((owner, signature))
        if linux is None:
            matches = self.by_lp64.get((owner, lp64(signature)), []) + [
                m for (o, s), m in self.by_signature.items() if o == owner and s == lp64(signature)]
            matches = list({id(m): m for m in matches}.values())
            if len(matches) != 1:
                self.unresolved.append({"signature": signature, "reason": "linux-x64 index has %d matching declarations" % len(matches)})
                return None
            linux = matches[0]
            self.converted.append({"owner": owner, "win_signature": signature, "linux_signature": linux["signature"]})
        return win, linux

    def record_fields(self, value: dict) -> dict:
        """{'type': record, 'fields': [{'name', 'type'}]} rows: LLP64 field spellings from the linux-x64 record."""
        record = self.linux_records.get(value.get("type"))
        if not record or not isinstance(value.get("fields"), list):
            return value
        measured = {row["name"]: row["type"] for row in record.get("storage_fields", [])}
        measured.update({row["name"]: row["type"] for row in record.get("field_declarations", []) if row.get("name") not in measured})
        fields = []
        for row in value["fields"]:
            if isinstance(row, dict) and (value["type"], row.get("name")) in WINDOWS_ONLY_FIELDS:
                if row.get("name") in measured:
                    self.unresolved.append({"record": value["type"], "field": row["name"], "reason": "reviewed Windows-only field exists on linux-x64"})
                    fields.append(row)
                else:
                    self.converted.append({"owner": value["type"], "field": row["name"], "linux": "absent: " + WINDOWS_ONLY_FIELDS[(value["type"], row["name"])]})
                continue
            if isinstance(row, dict) and isinstance(row.get("type"), str) and LLP64.search(row["type"]):
                if measured.get(row.get("name")) != lp64(row["type"]):
                    self.unresolved.append({"record": value["type"], "field": row.get("name"), "reason": "linux-x64 field type differs"})
                    fields.append(row)
                    continue
                self.converted.append({"owner": value["type"], "field": row["name"], "win_type": row["type"], "linux_type": lp64(row["type"])})
                row = dict(row, type=lp64(row["type"]))
            fields.append(row)
        return dict(value, fields=fields)

    def walk(self, value, path=""):
        if isinstance(value, dict):
            value = self.record_fields(value)
            resolved = None
            for key in ("native_symbol", "linkage_symbol"):
                if is_msvc(value.get(key)):
                    resolved = self.resolve(value[key])
                    break
            if (resolved is None and value.get("native_symbol") is None and isinstance(value.get("signature"), str)
                    and "(" in value["signature"] and LLP64.search(value["signature"])):
                resolved = self.resolve_signature(value["signature"])
            result = {}
            for key, item in value.items():
                child = path + "." + key
                if (resolved and key == "parameters" and isinstance(item, list) and all(isinstance(x, str) for x in item)
                        and item == [p["type"] for p in resolved[0]["parameters"]]):
                    # Contracts that spell parameters as plain type strings.
                    result[key] = [p["type"] for p in resolved[1]["parameters"]]
                elif resolved and key in resolved[0] and item == resolved[0][key]:
                    result[key] = copy.deepcopy(resolved[1].get(key))
                elif is_msvc(item):
                    hit = self.resolve(item)
                    result[key] = hit[1]["native_symbol"] if hit else item
                elif is_msvc(key) and isinstance(item, str):
                    hit = self.resolve(key)
                    result[hit[1]["native_symbol"] if hit else key] = item
                elif isinstance(item, str) and is_msvc(item.split()[0] if item.split() else ""):
                    result[key] = item
                else:
                    result[key] = self.walk(item, child)
            # {signature: symbol} maps: keys that are win signatures of resolved symbols.
            return result
        if isinstance(value, list):
            out = []
            for i, item in enumerate(value):
                if is_msvc(item):
                    hit = self.resolve(item)
                    out.append(hit[1]["native_symbol"] if hit else item)
                else:
                    out.append(self.walk(item, path + "[%d]" % i))
            return out
        if isinstance(value, str) and path.endswith(".source_override_fingerprint") and value in self.override_fingerprints:
            self.converted.append({"path": path, "win_override": value, "linux_override": self.override_fingerprints[value]})
            return self.override_fingerprints[value]
        if isinstance(value, str) and LLP64.search(value):
            override = self.storage_overrides.get(path)
            if override is not None:
                if override["win"] != value:
                    self.unresolved.append({"path": path, "reason": "reviewed storage override no longer matches", "value": value})
                    return value
                return override["linux"]
            self.leftover.append({"path": path, "value": value})
        return value


def override_fingerprints(workspace: Path) -> dict:
    """OCCT source override identities: same replacements, one manifest per RID."""
    from occtwrap.source_overrides import identity
    configs = {rid: read_json(workspace / "generator/config" / name)
               for rid, name in (("win-x64", "production.json"), ("linux-x64", "production-linux-x64.json"))}
    values = {rid: identity(workspace, config)["fingerprint"] for rid, config in configs.items()}
    return {values["win-x64"]: values["linux-x64"]}


def reviewed_storage_overrides(linux: dict) -> dict:
    """LLP64 spellings that are not declaration fields, each checked against the linux-x64 index.

    Only size_t storage measured in the linux-x64 record is converted; the record
    field must exist with the LP64 spelling.
    """
    rows = {
        ".storage_fields.mySize": ("Standard_Type", "mySize"),
    }
    records = {r["qualified_name"]: r for r in linux.get("records", [])}
    result = {}
    for path, (record, field) in rows.items():
        fields = {row["name"]: row["type"] for row in records[record]["storage_fields"]}
        if fields.get(field) != "unsigned long":
            raise ValueError("linux-x64 storage field differs from the reviewed size_t override: " + record + "::" + field)
        result[path] = {"win": "unsigned long long", "linux": "unsigned long", "record": record, "field": field}
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--windows-index", type=Path, required=True)
    parser.add_argument("--linux-index", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    parser.add_argument("--keyed", action="store_true", help="Translate RID-keyed files (adds a linux-x64 key)")
    parser.add_argument("--variants", action="store_true", help="Translate single-platform files into <stem>.linux-x64.json")
    parser.add_argument("--write", action="store_true", help="Write only when every symbol and LLP64 spelling is explained")
    parser.add_argument("--only", nargs="*", help="Restrict to these config file names")
    args = parser.parse_args()
    config = Path(__file__).resolve().parents[1] / "generator/config"
    linux_index = read_json(args.linux_index)
    translator = Translator(read_json(args.windows_index), linux_index, reviewed_storage_overrides(linux_index) if args.variants else {})
    translator.override_fingerprints = override_fingerprints(Path(__file__).resolve().parents[1])
    results, per_file = {}, {}
    names = (COPY + SYMBOLS + PLATFORM if args.keyed else ()) + (VARIANTS if args.variants else ())
    if args.only:
        names = tuple(name for name in names if name in args.only)
    for name in names:
        document = read_json(config / name)
        before = (len(translator.unresolved), len(translator.leftover))
        if name in VARIANTS:
            target = config / (Path(name).stem + ".linux-x64.json")
            if target.exists():
                raise ValueError(target.name + " already exists")
            source = copy.deepcopy(document)
            for key in VARIANT_RID_ROWS.get(name, ()):
                source[key] = [row for row in source[key] if row["rid"] == "linux-x64"]
            translated = translator.walk(source)
            if translated.get("rid") == "win-x64":
                translated["rid"] = "linux-x64"  # the file's own declared platform
            mode = "variant"
        else:
            if "linux-x64" in document:
                raise ValueError(name + " already has linux-x64 rows")
            rows = (copy.deepcopy(document["win-x64"]) if name in COPY else
                    translator.walk(document["win-x64"]) if name in SYMBOLS else [])
            translated = dict(document, **{"linux-x64": rows})
            mode = "copy" if name in COPY else "symbols" if name in SYMBOLS else "empty_platform_semantics"
        results[name] = translated
        per_file[name] = {"mode": mode, "unresolved": len(translator.unresolved) - before[0],
                          "leftover_llp64": len(translator.leftover) - before[1]}
    clean = not translator.unresolved and not translator.leftover
    report = {"status": "resolved" if clean else "unresolved", "windows_index": str(args.windows_index),
              "linux_index": str(args.linux_index), "files": per_file, "lp64_converted": translator.converted,
              "storage_overrides": translator.storage_overrides, "unresolved": translator.unresolved,
              "leftover_llp64": translator.leftover}
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    if args.write and clean:
        for name, document in results.items():
            target = config / (Path(name).stem + ".linux-x64.json") if name in VARIANTS else config / name
            target.write_text(json.dumps(document, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    print(report["status"], json.dumps(per_file), "converted", len(translator.converted),
          "unresolved", len(translator.unresolved), "leftover", len(translator.leftover))


if __name__ == "__main__":
    main()
