"""Assert a future ManagedContractFixture metadata report without loading its DLL."""
from pathlib import Path
import argparse
import json


def check(report: dict) -> None:
    evidence = report["assemblies"]["ManagedContractFixture"]["binding_evidence"]
    expected = {"b_" + digit * 64 for digit in "0123"}
    if {row["binding_id"] for row in evidence} != expected:
        raise ValueError("Unexpected/missing attributed fixture members.")
    for digit in "0123":
        rows = [row for row in evidence if row["binding_id"] == "b_" + digit * 64]
        public = [row for row in rows if row["public"]]
        if len(public) != 1 or len(rows) != (2 if digit == "1" else 1):
            raise ValueError("Incorrect constructor/helper/public attribution: " + digit)
        imports = public[0]["imports"]
        if digit in "01":
            if len(imports) != 1 or imports[0]["library"] != "OCCT.ContractFixture" or imports[0]["entry_point"] != "call":
                raise ValueError("Direct/helper IL call did not reach the expected import.")
        elif imports:
            raise ValueError("No-call/ldftn fixture was incorrectly counted as a PInvoke call.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path)
    arguments = parser.parse_args()
    check(json.loads(arguments.report.read_text(encoding="utf-8-sig")))
    print("Compiled binding metadata fixture matched; no native code was loaded.")
