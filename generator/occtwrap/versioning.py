"""Product preview versions track the frozen OCCT release exactly."""
from __future__ import annotations

import re


def validate_version(config: dict, source_lock: dict) -> str:
    sources = [item for item in source_lock["downloads"] if item["id"] == "occt"]
    if len(sources) != 1:
        raise ValueError("Product version requires exactly one frozen OCCT source.")
    occt = sources[0]["version"]
    number = r"(?:0|[1-9][0-9]*)"
    if not isinstance(occt, str) or not re.fullmatch(number + r"\." + number + r"\." + number, occt):
        raise ValueError("OCCT release version must be major.minor.patch.")
    version = config.get("wrapper_version")
    if not isinstance(version, str) or not re.fullmatch(re.escape(occt) + r"-preview\.[1-9][0-9]*", version):
        raise ValueError(f"Wrapper version must be {occt}-preview.<positive integer>, matching the frozen OCCT release.")
    return version
