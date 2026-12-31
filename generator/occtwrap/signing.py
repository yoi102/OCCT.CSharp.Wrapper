"""Explicit, non-mutating NuGet package signing and verification workflow.

Copies a candidate feed into a new output directory, signs each .nupkg with
either a PFX certificate, a Windows Certificate Store certificate, or Microsoft
Artifact Signing (Azure Trusted Signing), verifies every signed package with
``dotnet nuget verify --all``, and optionally re-runs ``delivery.inspect_feed``.

Self-signed / untrusted-root signing is rejected by default and is only allowed
for local smoke verification when ``--allow-untrusted-root`` is passed, which
always records ``nuget_org_eligible: false``.
"""
from __future__ import annotations

from pathlib import Path
import argparse
import hashlib
import os
import re
import shutil
import subprocess
import sys
import zipfile

from .delivery import inspect_feed
from .managed_contracts import independent_output
from .model import confined, read_json, sha256, write_json
from .provenance import now


DEFAULT_TIMESTAMPER = "http://timestamp.digicert.com"
ALLOWED_MODES = ("pfx", "store", "trusted-signing")
PASSWORD_FLAG = "--certificate-password"


def persistent_path_snapshot() -> dict:
    """Capture persistent Windows user/machine PATH hashes to guarantee zero PATH pollution."""
    if os.name != "nt":
        return {"platform": os.name}
    import winreg
    out = {}
    for scope, hive, subkey in (
        ("user", winreg.HKEY_CURRENT_USER, r"Environment"),
        ("machine", winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment"),
    ):
        try:
            with winreg.OpenKey(hive, subkey) as key:
                value, kind = winreg.QueryValueEx(key, "Path")
                out[scope] = {
                    "kind": kind,
                    "length": len(value),
                    "sha256": hashlib.sha256(value.encode("utf-8")).hexdigest().upper(),
                }
        except FileNotFoundError:
            out[scope] = None
    return out


def redact_command(argv: list[str]) -> list[str]:
    """Never write certificate passwords or secrets into logs or JSON reports."""
    redacted: list[str] = []
    hide_next = False
    for item in argv:
        if hide_next:
            redacted.append("<REDACTED>")
            hide_next = False
        elif item == PASSWORD_FLAG:
            redacted.append(item)
            hide_next = True
        elif item.startswith(PASSWORD_FLAG + "="):
            redacted.append(PASSWORD_FLAG + "=<REDACTED>")
        else:
            redacted.append(item)
    return redacted


def isolated_signing_env(work_dir: Path, dotnet: Path) -> dict[str, str]:
    """Build a minimal isolated process environment that never modifies persistent PATH."""
    keep = {
        "home", "user", "logname", "lang", "lc_all", "lc_ctype", "tz",
        "systemroot", "windir", "comspec", "userprofile", "homedrive", "homepath",
        "appdata", "localappdata", "programfiles", "programfiles(x86)", "programw6432",
        "ssl_cert_dir", "ssl_cert_file", "http_proxy", "https_proxy", "no_proxy",
        "azure_client_id", "azure_tenant_id", "azure_client_secret",
        "azure_federated_token_file", "azure_authority_host",
    }
    env = {k: v for k, v in os.environ.items() if k.casefold() in keep}
    for name in ("dotnet-home", "nuget-packages", "http-cache", "temp"):
        (work_dir / name).mkdir(parents=True, exist_ok=True)
    path_dirs = [str(dotnet.parent)]
    if os.name == "nt":
        sys_root = Path(os.environ.get("SystemRoot", r"C:\Windows"))
        path_dirs.extend([str(sys_root / "System32"), str(sys_root)])
    else:
        path_dirs.extend(["/usr/bin", "/bin"])
    env["PATH"] = os.pathsep.join(dict.fromkeys(path_dirs))
    env.update(
        DOTNET_ROOT=str(dotnet.parent),
        DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="0",
        DOTNET_MULTILEVEL_LOOKUP="0",
        DOTNET_CLI_TELEMETRY_OPTOUT="1",
        DOTNET_SKIP_FIRST_TIME_EXPERIENCE="1",
        DOTNET_GENERATE_ASPNET_CERTIFICATE="false",
        DOTNET_NOLOGO="1",
        DOTNET_CLI_USE_MSBUILD_SERVER="0",
        MSBUILDDISABLENODEREUSE="1",
        DOTNET_CLI_HOME=str(work_dir / "dotnet-home"),
        NUGET_PACKAGES=str(work_dir / "nuget-packages"),
        NUGET_HTTP_CACHE_PATH=str(work_dir / "http-cache"),
        TEMP=str(work_dir / "temp"),
        TMP=str(work_dir / "temp"),
        TMPDIR=str(work_dir / "temp"),
    )
    return env


def build_sign_command(
    package: Path,
    *,
    mode: str,
    dotnet: Path,
    sign_tool: Path | None = None,
    certificate_path: Path | None = None,
    certificate_password: str | None = None,
    certificate_store_name: str = "My",
    certificate_store_location: str = "CurrentUser",
    certificate_fingerprint: str | None = None,
    certificate_subject_name: str | None = None,
    timestamper: str | None = DEFAULT_TIMESTAMPER,
    allow_untrusted_root: bool = False,
    overwrite: bool = False,
    trusted_signing_endpoint: str | None = None,
    trusted_signing_account: str | None = None,
    trusted_signing_profile: str | None = None,
) -> list[str]:
    if mode not in ALLOWED_MODES:
        raise ValueError(f"Unsupported signing mode {mode!r}; expected one of {', '.join(ALLOWED_MODES)}.")
    if mode == "trusted-signing":
        if allow_untrusted_root:
            raise ValueError("--allow-untrusted-root is not applicable to Microsoft Artifact Signing (trusted-signing).")
        if not (trusted_signing_endpoint and trusted_signing_account and trusted_signing_profile):
            raise ValueError("trusted-signing requires --trusted-signing-endpoint, --trusted-signing-account, and --trusted-signing-profile.")
        if not timestamper:
            raise ValueError("trusted-signing requires an RFC 3161 --timestamper URL.")
        tool = str(sign_tool) if sign_tool else "sign"
        return [
            tool, "code", "trusted-signing", str(package),
            "--base-directory", str(package.parent),
            "--file-digest", "sha256",
            "--timestamp-digest", "sha256",
            "--timestamp-url", timestamper,
            "--trusted-signing-endpoint", trusted_signing_endpoint,
            "--trusted-signing-account", trusted_signing_account,
            "--trusted-signing-certificate-profile", trusted_signing_profile,
        ]
    cmd = [str(dotnet), "nuget", "sign", str(package), "--hash-algorithm", "SHA256", "--force-english-output"]
    if mode == "pfx":
        if certificate_path is None:
            raise ValueError("pfx mode requires --certificate-path.")
        cmd.extend(["--certificate-path", str(certificate_path)])
        if certificate_password is not None:
            cmd.extend([PASSWORD_FLAG, certificate_password])
    elif mode == "store":
        if bool(certificate_fingerprint) == bool(certificate_subject_name):
            raise ValueError("store mode requires exactly one of --certificate-fingerprint (SHA-256+) or --certificate-subject-name.")
        if certificate_fingerprint and not re.fullmatch(r"[0-9A-Fa-f]{64}|[0-9A-Fa-f]{96}|[0-9A-Fa-f]{128}", certificate_fingerprint):
            raise ValueError("--certificate-fingerprint must be a SHA-256 (64 hex), SHA-384 (96 hex), or SHA-512 (128 hex) fingerprint.")
        cmd.extend(["--certificate-store-name", certificate_store_name, "--certificate-store-location", certificate_store_location])
        if certificate_fingerprint:
            cmd.extend(["--certificate-fingerprint", certificate_fingerprint])
        else:
            cmd.extend(["--certificate-subject-name", certificate_subject_name or ""])
    if timestamper:
        cmd.extend(["--timestamper", timestamper, "--timestamp-hash-algorithm", "SHA256"])
    elif not allow_untrusted_root:
        raise ValueError("Production CA signing requires an RFC 3161 --timestamper URL (omit only with --allow-untrusted-root --no-timestamp).")
    if allow_untrusted_root:
        cmd.append("--allow-untrusted-root")
    if overwrite:
        cmd.append("--overwrite")
    return cmd


def parse_verify_output(output: str) -> dict:
    """Extract structured facts from ``dotnet nuget verify --all -v detailed`` output."""
    codes = sorted(set(re.findall(r"\bNU\d{4}\b", output)))
    non_trace_lines = [line for line in output.splitlines() if not line.lstrip().startswith("trace:")]
    non_trace = "\n".join(non_trace_lines)
    sha256_matches = re.findall(r"SHA256 hash:\s*([0-9A-Fa-f]{64})", non_trace)
    subject_matches = re.findall(r"Subject Name:\s*(.+)", non_trace)
    issuer_matches = re.findall(r"Issued by:\s*(.+)", non_trace)
    ts_match = re.search(r"Timestamp:\s*(.+)", non_trace)
    has_author = "Signature type: Author" in non_trace
    has_timestamp = ts_match is not None
    return {
        "has_author_signature": has_author,
        "has_timestamp": has_timestamp,
        "timestamp": ts_match.group(1).strip() if ts_match else None,
        "subject": subject_matches[0].strip() if subject_matches else None,
        "issuer": issuer_matches[0].strip() if issuer_matches else None,
        "certificate_sha256": sha256_matches[0].upper() if sha256_matches else None,
        "timestamp_subject": subject_matches[1].strip() if len(subject_matches) > 1 else None,
        "timestamp_sha256": sha256_matches[1].upper() if len(sha256_matches) > 1 else None,
        "diagnostic_codes": codes,
    }


def evaluate_verification(exit_code: int, parsed: dict, *, allow_untrusted_root: bool, expect_timestamp: bool) -> tuple[str, bool]:
    """Classify verification status and NuGet.org eligibility.

    Returns ``(status, nuget_org_eligible)``. Raises ``ValueError`` on integrity
    failures or unexpected trust errors.
    """
    codes = set(parsed["diagnostic_codes"])
    if not parsed["has_author_signature"]:
        raise ValueError("Signed package verification did not report an Author signature.")
    if expect_timestamp and not parsed["has_timestamp"]:
        raise ValueError("Signed package verification did not report an RFC 3161 timestamp.")
    # NU3008/NU3011/NU3012/NU3024/NU3027 indicate structural, hash, or signature corruption.
    integrity_errors = codes & {"NU3008", "NU3011", "NU3012", "NU3024", "NU3027"}
    if integrity_errors:
        raise ValueError("Signed package integrity check failed: " + ", ".join(sorted(integrity_errors)))
    if not allow_untrusted_root:
        if exit_code != 0:
            raise ValueError(f"Production CA verification failed (exit {exit_code}, codes={sorted(codes)}).")
        return "verified_public_trusted_ca", True
    # Local self-signed / untrusted-root smoke: exit 0 (if locally trusted) or NU3018/NU3028 only.
    allowed_untrusted_codes = {"NU3018", "NU3028"}
    unexpected = codes - allowed_untrusted_codes
    if exit_code != 0 and (not codes or unexpected):
        raise ValueError(f"Untrusted-root verification failed with unexpected diagnostics (exit {exit_code}, codes={sorted(codes)}).")
    return ("verified_local_self_signed_smoke_trusted_on_host" if exit_code == 0 else "verified_local_self_signed_smoke_untrusted_root"), False


def has_signature_entry(package: Path) -> bool:
    with zipfile.ZipFile(package) as archive:
        return ".signature.p7s" in {item.filename for item in archive.infolist() if not item.is_dir()}


def sign_feed(
    feed: Path,
    output: Path,
    *,
    mode: str,
    dotnet: Path,
    build_run: Path | None = None,
    sign_tool: Path | None = None,
    certificate_path: Path | None = None,
    certificate_password_env: str | None = None,
    certificate_store_name: str = "My",
    certificate_store_location: str = "CurrentUser",
    certificate_fingerprint: str | None = None,
    certificate_subject_name: str | None = None,
    timestamper: str | None = DEFAULT_TIMESTAMPER,
    allow_untrusted_root: bool = False,
    overwrite: bool = False,
    trusted_signing_endpoint: str | None = None,
    trusted_signing_account: str | None = None,
    trusted_signing_profile: str | None = None,
) -> dict:
    feed = feed.resolve(strict=True)
    output = output.resolve()
    sources = [feed] + ([build_run.resolve(strict=True)] if build_run else [])
    independent_output(sources, output)
    if output.exists():
        raise FileExistsError(f"Signing output directory already exists; choose a fresh directory: {output}")
    input_packages = sorted(feed.glob("*.nupkg"))
    if not input_packages:
        raise ValueError(f"No .nupkg files found in feed: {feed}")

    # Optional pre-signing validation against the production build run's package-inspection.json.
    config = plan = build = None
    if build_run is not None:
        build_run = build_run.resolve(strict=True)
        build = read_json(build_run / "production-build.json")
        config = read_json(build_run / "production-config.json")
        plan = read_json(build_run / "binding-plan.json")
        pre_inspection = inspect_feed(feed, config, plan, build["rid"])
        recorded_inspection = read_json(build_run / "package-inspection.json")
        if pre_inspection != recorded_inspection:
            raise ValueError("Input feed differs from build-run package-inspection.json; refusing to sign unverified feed.")

    password = None
    if certificate_password_env:
        password = os.environ.get(certificate_password_env)
        if password is None:
            raise ValueError(f"Environment variable for certificate password is not set: {certificate_password_env}")

    path_before = persistent_path_snapshot()
    output.mkdir(parents=True, exist_ok=False)
    signed_feed = output / "feed"
    logs_dir = output / "logs"
    work_dir = output / "_work"
    signed_feed.mkdir()
    logs_dir.mkdir()
    work_dir.mkdir()

    env = isolated_signing_env(work_dir, dotnet.resolve(strict=True))
    report = {
        "schema_version": 1,
        "status": "running",
        "started_at": now(),
        "mode": mode,
        "input_feed": str(feed),
        "signed_feed": str(signed_feed),
        "build_run": str(build_run) if build_run else None,
        "timestamper": timestamper,
        "allow_untrusted_root": allow_untrusted_root,
        "trust_mode": "self_signed_or_untrusted_root_local_only" if allow_untrusted_root else "public_trusted_ca",
        "nuget_org_eligible": False,
        "path_before": path_before,
        "packages": [],
        "post_sign_feed_inspection": "not_run",
    }
    report_path = output / "signing-report.json"
    write_json(report_path, report)

    try:
        all_eligible = True
        checksum_lines: list[str] = []
        for src_pkg in input_packages:
            input_hash = sha256(src_pkg)
            dst_pkg = signed_feed / src_pkg.name
            shutil.copyfile(src_pkg, dst_pkg)
            if sha256(dst_pkg) != input_hash:
                raise ValueError("Package changed while copying into isolated signing output: " + src_pkg.name)
            sign_cmd = build_sign_command(
                dst_pkg,
                mode=mode,
                dotnet=dotnet.resolve(strict=True),
                sign_tool=sign_tool.resolve(strict=True) if sign_tool else None,
                certificate_path=certificate_path.resolve(strict=True) if certificate_path else None,
                certificate_password=password,
                certificate_store_name=certificate_store_name,
                certificate_store_location=certificate_store_location,
                certificate_fingerprint=certificate_fingerprint,
                certificate_subject_name=certificate_subject_name,
                timestamper=timestamper,
                allow_untrusted_root=allow_untrusted_root,
                overwrite=overwrite,
                trusted_signing_endpoint=trusted_signing_endpoint,
                trusted_signing_account=trusted_signing_account,
                trusted_signing_profile=trusted_signing_profile,
            )
            sign_proc = subprocess.run(sign_cmd, cwd=signed_feed, env=env, capture_output=True, text=True, check=False)
            sign_log = logs_dir / f"{src_pkg.stem}.sign.log"
            sign_log.write_text((sign_proc.stdout or "") + "\n" + (sign_proc.stderr or ""), encoding="utf-8")
            if sign_proc.returncode != 0:
                raise RuntimeError(f"Signing failed for {src_pkg.name} (exit {sign_proc.returncode}); see {sign_log}")
            if not has_signature_entry(dst_pkg):
                raise RuntimeError(f"Signed package is missing .signature.p7s entry: {dst_pkg.name}")

            verify_cmd = [str(dotnet.resolve(strict=True)), "nuget", "verify", "--all", "-v", "detailed", str(dst_pkg), "--force-english-output"]
            verify_proc = subprocess.run(verify_cmd, cwd=signed_feed, env=env, capture_output=True, text=True, check=False)
            verify_output = (verify_proc.stdout or "") + "\n" + (verify_proc.stderr or "")
            verify_log = logs_dir / f"{src_pkg.stem}.verify.log"
            verify_log.write_text(verify_output, encoding="utf-8")
            parsed = parse_verify_output(verify_output)
            verify_status, eligible = evaluate_verification(
                verify_proc.returncode,
                parsed,
                allow_untrusted_root=allow_untrusted_root,
                expect_timestamp=bool(timestamper),
            )
            if not eligible:
                all_eligible = False

            signed_hash = sha256(dst_pkg)
            if sha256(src_pkg) != input_hash:
                raise RuntimeError("Original input feed was unexpectedly modified: " + src_pkg.name)
            checksum_lines.append(f"{signed_hash}  {dst_pkg.name}")
            report["packages"].append({
                "file": dst_pkg.name,
                "input_sha256": input_hash,
                "signed_sha256": signed_hash,
                "has_signature_p7s": True,
                "sign_command": redact_command(sign_cmd),
                "sign_log": str(sign_log.relative_to(output).as_posix()),
                "verify_exit_code": verify_proc.returncode,
                "verify_status": verify_status,
                "verify_log": str(verify_log.relative_to(output).as_posix()),
                "verification": parsed,
                "nuget_org_eligible": eligible,
            })
            write_json(report_path, report)

        (signed_feed / "SHA256SUMS").write_text("\n".join(checksum_lines) + "\n", encoding="utf-8", newline="\n")

        if build_run is not None and config is not None and plan is not None and build is not None:
            post_inspection = inspect_feed(signed_feed, config, plan, build["rid"])
            write_json(output / "signed-package-inspection.json", post_inspection)
            report["post_sign_feed_inspection"] = post_inspection["status"]

        report["nuget_org_eligible"] = all_eligible and not allow_untrusted_root
        report["status"] = "signed_and_verified_public_ca" if report["nuget_org_eligible"] else "signed_and_verified_local_untrusted_root_only"
    except BaseException as error:
        report.update(status="failed", error=str(error))
        raise
    finally:
        shutil.rmtree(work_dir, ignore_errors=True)
        path_after = persistent_path_snapshot()
        report["path_after"] = path_after
        report["path_unchanged"] = (path_before == path_after)
        report["finished_at"] = now()
        write_json(report_path, report)
        if not report["path_unchanged"]:
            raise RuntimeError("Persistent Windows PATH changed during package signing.")
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--feed", type=Path, required=True, help="Input directory containing unsigned .nupkg files.")
    parser.add_argument("--output", type=Path, required=True, help="New non-existent output directory for signed feed and report.")
    parser.add_argument("--mode", choices=ALLOWED_MODES, required=True, help="Signing backend: pfx, store, or trusted-signing.")
    parser.add_argument("--dotnet", type=Path, default=Path(shutil.which("dotnet") or r"C:\Program Files\dotnet\dotnet.exe"))
    parser.add_argument("--build-run", type=Path, help="Optional packed production run directory to verify feed integrity before and after signing.")
    parser.add_argument("--sign-tool", type=Path, help="Path to Microsoft 'sign' CLI executable (for trusted-signing mode).")
    parser.add_argument("--certificate-path", type=Path, help="PFX file path (pfx mode).")
    parser.add_argument("--certificate-password-env", help="Name of environment variable holding the PFX password (never passed on CLI).")
    parser.add_argument("--certificate-store-name", default="My")
    parser.add_argument("--certificate-store-location", default="CurrentUser", choices=("CurrentUser", "LocalMachine"))
    parser.add_argument("--certificate-fingerprint", help="SHA-256/384/512 certificate fingerprint in hex (store mode).")
    parser.add_argument("--certificate-subject-name", help="Certificate subject name substring (store mode).")
    parser.add_argument("--timestamper", default=DEFAULT_TIMESTAMPER, help="RFC 3161 TSA URL (default: DigiCert).")
    parser.add_argument("--no-timestamp", action="store_true", help="Disable timestamping (allowed only with --allow-untrusted-root for offline smoke).")
    parser.add_argument("--allow-untrusted-root", action="store_true", help="Local smoke only: permit self-signed/untrusted root (marks nuget_org_eligible=false).")
    parser.add_argument("--overwrite", action="store_true", help="Overwrite an existing package signature.")
    parser.add_argument("--trusted-signing-endpoint", help="Microsoft Artifact Signing endpoint URL.")
    parser.add_argument("--trusted-signing-account", help="Microsoft Artifact Signing account name.")
    parser.add_argument("--trusted-signing-profile", help="Microsoft Artifact Signing certificate profile name.")
    args = parser.parse_args(argv)

    timestamper = None if args.no_timestamp else args.timestamper
    report = sign_feed(
        args.feed,
        args.output,
        mode=args.mode,
        dotnet=args.dotnet,
        build_run=args.build_run,
        sign_tool=args.sign_tool,
        certificate_path=args.certificate_path,
        certificate_password_env=args.certificate_password_env,
        certificate_store_name=args.certificate_store_name,
        certificate_store_location=args.certificate_store_location,
        certificate_fingerprint=args.certificate_fingerprint,
        certificate_subject_name=args.certificate_subject_name,
        timestamper=timestamper,
        allow_untrusted_root=args.allow_untrusted_root,
        overwrite=args.overwrite,
        trusted_signing_endpoint=args.trusted_signing_endpoint,
        trusted_signing_account=args.trusted_signing_account,
        trusted_signing_profile=args.trusted_signing_profile,
    )
    print(f"Signing status: {report['status']} ({len(report['packages'])} packages, nuget_org_eligible={report['nuget_org_eligible']})")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as error:
        print(str(error), file=sys.stderr)
        raise SystemExit(1)
