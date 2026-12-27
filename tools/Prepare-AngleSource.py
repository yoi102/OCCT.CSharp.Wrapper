"""Re-create the ANGLE chromium_7258 prepared source from official, hash-pinned inputs.

The original prepared-source audit (vcpkg 74e6536 angle port applied to the
official ANGLE archive) is no longer locatable. This entry replays the same
port's preparation steps outside vcpkg and writes a new audit that
Rebuild-RemainingDependencies.py accepts through --angle-prepared:

* official ANGLE archive: SHA-256 from the frozen GLES lock and SHA-512 from the port;
* port files: git blob SHA-1 from the GitHub tree listing of the pinned vcpkg commit;
* WebKit gni-to-cmake.py and include/CMakeLists.txt: SHA-512 from the port;
* Chromium third_party/zlib: exact git commit from the port;
* ply 3.11 wheel (gni-to-cmake dependency): SHA-256 from PyPI;
* Khronos OpenGL/EGL registry archives: SHA-512 from the pinned registry ports.

Nothing is compiled here. The ANGLE build itself, its installation and runtime
qualification remain separate steps with their own receipts.
"""
from pathlib import Path
import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import tarfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "generator"))
from occtwrap.model import confined, read_json, sha256, write_json
from occtwrap.provenance import inventory, now

VCPKG_COMMIT = "74e6536215718009aae747d86d84b78376bf9e09"
ANGLE_COMMIT = "d9fc4a372074b1079c193c422fc4a180e79b6636"
ANGLE_SHA512 = ("483f29b6eaac5c657a3aeb238e5da48b9dd92aaa0b5eb3b4f95ebd771360cea8"
                "4249ef6870dac9e1fc3b6f6c8686fa46a7a45a89a912f9b4fc258575065a28c7")
WEBKIT_COMMIT = "0742522b24152262b04913242cb0b3c48de92ba0"
WEBKIT_FILES = {
    "gni-to-cmake.py": "cf9dab1b59cd44b9ce05a2dc4636115e770dfe7d5cfbd90c3fef659628ac8155c57b866480f7cfe9a0afeb31ff5ce5eed74473f386120a7fc5910e8b032bd61d",
    "include_CMakeLists.txt": "a7ddf3c6df7565e232f87ec651cc4fd84240b8866609e23e3e6e41d22532fd34c70e0f3b06120fd3d6d930ca29c1d0d470d4c8cb7003a66f8c1a840a42f32949",
}
CHROMIUM_ZLIB_COMMIT = "4028ebf8710ee39d2286cb0f847f9b95c59f84d8"
PLY_WHEEL = ("ply-3.11-py2.py3-none-any.whl", "096f9b8350b65ebd2fd1346b12452efe5b9607f7482813ffca50c22722a807ce")
REGISTRIES = {
    "opengl-registry": ("OpenGL-Registry-3530768138c5ba3dfbb2c43c830493f632f7ea33.tar.gz",
                        "1b2260e2baf2f40964ff6677ce2c5f0e970752408e94b251d443de57c2021d8848dda8ba61ba67547692dfd283fd2351fc900da60e3973f14b7b9be8a5ec5145",
                        ("api/GL", "api/GLES", "api/GLES2", "api/GLES3")),
    "egl-registry": ("EGL-Registry-7db3005d4c2cb439f129a0adc931f3274f9019e6.tar.gz",
                     "474d7a4d614efed18151e0ff18840aaa8349ec0b01ec3cc4e6ff3f60fdb918e0b8c68dbb13e09dc5e7b081a9eb637b008b48b1a4be537d360f9a6d247b7b8802",
                     ("api/KHR", "api/EGL")),
}
# Port files are listed exactly as the GitHub tree of ports/angle at VCPKG_COMMIT.
LISTINGS = {"angle-listing.json": "", "cmake-buildsystem-listing.json": "cmake-buildsystem/",
            "cmake-modules-listing.json": "cmake-buildsystem/cmake/"}


def digest(path, name):
    value = hashlib.new(name)
    with open(path, "rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            value.update(block)
    return value.hexdigest()


def git_blob(path):
    data = Path(path).read_bytes()
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def extract(archive, target):
    """Extract a single-root tar.gz, rejecting links and path escapes."""
    target.mkdir(parents=True, exist_ok=False)
    root = None
    with tarfile.open(archive, "r:gz") as stream:
        for member in stream:
            parts = Path(member.name).parts
            if not parts or Path(member.name).is_absolute() or ".." in parts:
                raise ValueError("Unsafe archive member: " + member.name)
            if member.issym() or member.islnk():
                raise ValueError("Archive links are not accepted: " + member.name)
            if member.type == tarfile.XGLTYPE or member.type == tarfile.XHDTYPE or member.name == "pax_global_header":
                continue
            if root is None:
                root = parts[0]
            elif parts[0] != root:
                raise ValueError("Archive has multiple roots: " + str(archive))
            if len(parts) == 1:
                continue
            path = target.joinpath(*parts[1:])
            if member.isdir():
                path.mkdir(parents=True, exist_ok=True)
            elif member.isfile():
                path.parent.mkdir(parents=True, exist_ok=True)
                with stream.extractfile(member) as source, path.open("xb") as destination:
                    shutil.copyfileobj(source, destination)
            else:
                raise ValueError("Unsupported archive member: " + member.name)
    return target


def run(command, cwd, log, environment=None):
    started = now()
    completed = subprocess.run(command, cwd=cwd, capture_output=True, text=True, env=environment)
    receipt = {"command": [str(part) for part in command], "working_directory": str(cwd), "started_at": started,
               "finished_at": now(), "exit_code": completed.returncode, "stdout": completed.stdout[-4000:],
               "stderr": completed.stderr[-4000:]}
    write_json(log, receipt)
    if completed.returncode != 0:
        raise RuntimeError("Command failed; see " + str(log))
    return {"path": str(log), "sha256": sha256(log)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inputs", type=Path, required=True, help="Directory holding the downloaded pinned inputs")
    parser.add_argument("--gles-lock", type=Path, default=Path(__file__).resolve().parents[1] / "versions/production/third-party-gles-win-x64.lock.json")
    parser.add_argument("--python", type=Path, required=True, help="Frozen descriptor Python (runs gni-to-cmake.py)")
    parser.add_argument("--cmake", type=Path, required=True, help="Frozen descriptor CMake (replays configure_file)")
    parser.add_argument("--git", type=Path, required=True, help="git used for 'git apply' and the zlib commit check, as vcpkg does")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    workspace = Path(__file__).resolve().parents[1]
    allowed = Path("G:/proCache/OCCT.CSharp.Wrapper").resolve(strict=True)
    output = args.output.resolve()
    if output == allowed or not output.is_relative_to(allowed) or output.is_relative_to(workspace):
        raise ValueError("Use a new child directory under the G-drive cache")
    output.mkdir(parents=True, exist_ok=False)
    logs = output / "logs"
    logs.mkdir()
    audit = {"status": "in_progress", "started_at": now(), "scope":
             "Re-created ANGLE prepared source (vcpkg angle port replay) from hash-pinned official inputs; no binaries",
             "vcpkg_commit": VCPKG_COMMIT, "angle_commit": ANGLE_COMMIT, "commands": []}
    write_json(output / "prepared-source-audit.json", audit)
    try:
        inputs = args.inputs.resolve(strict=True)
        gles = read_json(args.gles_lock)
        dependency = next(row for row in gles["dependencies"] if row["id"] == "gles2")
        archive = Path(dependency["source"]["archive"])
        if (dependency["source"]["commit"] != ANGLE_COMMIT or sha256(archive) != dependency["source"]["sha256"]
                or digest(archive, "sha512") != ANGLE_SHA512):
            raise ValueError("ANGLE official archive differs from the frozen lock or the port SHA-512")
        port = inputs / "ports/angle"
        port_files = []
        for listing, prefix in LISTINGS.items():
            for entry in json.loads((inputs / listing).read_text(encoding="utf-8")):
                if entry["type"] != "file":
                    continue
                path = confined(port, prefix + entry["name"])
                if git_blob(path) != entry["sha"]:
                    raise ValueError("Port file differs from the vcpkg tree blob: " + prefix + entry["name"])
                port_files.append({"path": prefix + entry["name"], "git_blob_sha1": entry["sha"], "sha256": sha256(path)})
        webkit = inputs / ("webkit-" + WEBKIT_COMMIT)
        for name, expected in WEBKIT_FILES.items():
            if digest(webkit / name, "sha512") != expected:
                raise ValueError("WebKit buildsystem file differs from the port SHA-512: " + name)
        wheel = inputs / PLY_WHEEL[0]
        if digest(wheel, "sha256") != PLY_WHEEL[1]:
            raise ValueError("ply wheel differs from the PyPI SHA-256")
        zlib_checkout = inputs / "chromium-zlib"
        head = subprocess.run([str(args.git), "-C", str(zlib_checkout), "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
        status = subprocess.run([str(args.git), "-C", str(zlib_checkout), "status", "--porcelain"], capture_output=True, text=True, check=True).stdout
        if head != CHROMIUM_ZLIB_COMMIT or status.strip():
            raise ValueError("Chromium zlib checkout is not the clean pinned commit")
        tracked = subprocess.run([str(args.git), "-C", str(zlib_checkout), "ls-files", "-z"], capture_output=True, check=True).stdout.decode("utf-8").split("\0")
        tracked = sorted(name for name in tracked if name)

        source = extract(archive, output / "src/gles2")
        audit["pristine_inventory_fingerprint"] = inventory(source)["fingerprint"]
        audit["commands"].append(run([str(args.git), "apply", "--ignore-whitespace", "--whitespace=nowarn", "--verbose",
                                      str(port / "001-fix-builder-error.patch")], source, logs / "patch-001.json"))
        # Replay the portfile's configure_file calls with the frozen CMake itself.
        script = output / "configure-headers.cmake"
        script.write_text("\n".join([
            'set(ANGLE_COMMIT "%s")' % ANGLE_COMMIT, 'set(ANGLE_VERSION 7258)',
            'set(ANGLE_COMMIT_HASH_SIZE 12)', 'string(SUBSTRING "${ANGLE_COMMIT}" 0 ${ANGLE_COMMIT_HASH_SIZE} ANGLE_COMMIT_HASH)',
            'set(ANGLE_COMMIT_DATE "invalid-date")', 'set(ANGLE_REVISION "${ANGLE_VERSION}")',
            'configure_file("${PORT}/angle_commit.h.in" "${SRC}/angle_commit.h" @ONLY)',
            'configure_file("${PORT}/angle_commit.h.in" "${SRC}/src/common/angle_commit.h" @ONLY)',
            'set(ANGLE_PROGRAM_VERSION_HASH_SIZE 12)',
            'string(SUBSTRING "${ANGLE_COMMIT}" 0 ${ANGLE_PROGRAM_VERSION_HASH_SIZE} ANGLE_PROGRAM_VERSION)',
            'configure_file("${PORT}/ANGLEShaderProgramVersion.h.in" "${SRC}/ANGLEShaderProgramVersion.h" @ONLY)',
            'configure_file("${PORT}/ANGLEShaderProgramVersion.h.in" "${SRC}/src/common/ANGLEShaderProgramVersion.h" @ONLY)',
            'file(COPY "${PORT}/unofficial-angle-config.cmake" DESTINATION "${SRC}")', ""]), encoding="utf-8")
        audit["commands"].append(run([str(args.cmake), "-DPORT=" + port.as_posix(), "-DSRC=" + source.as_posix(), "-P", str(script)],
                                     output, logs / "configure-headers.json"))
        # gni-to-cmake.py runs with ply from the hash-checked wheel (zip import);
        # nothing is installed into the frozen interpreter.
        runner = ("import runpy,sys;sys.path.insert(0,sys.argv[1]);script=sys.argv[2];"
                  "sys.argv=[script]+sys.argv[3:];runpy.run_path(script,run_name='__main__')")
        conversions = [("src/compiler.gni", "Compiler.cmake", None), ("src/libGLESv2.gni", "GLESv2.cmake", None),
                       ("src/libANGLE/renderer/d3d/BUILD.gn", "D3D.cmake", "src/libANGLE/renderer/d3d/"),
                       ("src/libANGLE/renderer/gl/BUILD.gn", "GL.cmake", "src/libANGLE/renderer/gl/"),
                       ("src/libANGLE/renderer/metal/BUILD.gn", "Metal.cmake", "src/libANGLE/renderer/metal/")]
        for gn, destination, prepend in conversions:
            command = [str(args.python), "-B", "-s", "-c", runner, str(wheel), str(webkit / "gni-to-cmake.py"), gn, destination]
            if prepend:
                command += ["--prepend", prepend]
            audit["commands"].append(run(command, source, logs / ("gni-to-cmake-" + destination + ".json")))
        shutil.copyfile(webkit / "include_CMakeLists.txt", source / "include/CMakeLists.txt")
        for row in port_files:
            if row["path"].startswith("cmake-buildsystem/cmake/") and row["path"].endswith(".cmake"):
                target = source / "cmake" / Path(row["path"]).name
            elif row["path"].startswith("cmake-buildsystem/") and "/" not in row["path"][len("cmake-buildsystem/"):] and (
                    row["path"].endswith(".cmake") or row["path"].endswith("CMakeLists.txt")):
                target = source / Path(row["path"]).name
            else:
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(port / row["path"], target)
        # vcpkg_from_git exports the commit with 'git archive' (committed bytes,
        # independent of the checkout's core.autocrlf), never the working tree.
        zlib_tar = output / "chromium-zlib.tar"
        with zlib_tar.open("xb") as stream:
            # git archive applies core.autocrlf; pin it so committed LF bytes survive.
            subprocess.run([str(args.git), "-c", "core.autocrlf=false", "-c", "core.eol=lf", "-C", str(zlib_checkout),
                            "archive", "--format=tar", CHROMIUM_ZLIB_COMMIT],
                           stdout=stream, check=True)
        zlib_target = source / "third_party/zlib"
        exported = []
        with tarfile.open(zlib_tar, "r:") as stream:
            for member in stream:
                parts = Path(member.name).parts
                if member.name == "pax_global_header" or member.type in (tarfile.XGLTYPE, tarfile.XHDTYPE):
                    continue
                if not parts or Path(member.name).is_absolute() or ".." in parts or member.issym() or member.islnk():
                    raise ValueError("Unsafe zlib archive member: " + member.name)
                path = confined(zlib_target, member.name)
                if member.isdir():
                    path.mkdir(parents=True, exist_ok=True)
                elif member.isfile():
                    path.parent.mkdir(parents=True, exist_ok=True)
                    with stream.extractfile(member) as origin, path.open("wb") as destination:
                        shutil.copyfileobj(origin, destination)
                    exported.append(member.name)
                else:
                    raise ValueError("Unsupported zlib archive member: " + member.name)
        if sorted(exported) != tracked:
            raise ValueError("git archive file set differs from the tracked files of the pinned commit")

        registry = output / "registry-headers"
        registry_rows = []
        for port_name, (archive_name, expected, folders) in REGISTRIES.items():
            registry_archive = inputs / archive_name
            if digest(registry_archive, "sha512") != expected:
                raise ValueError("Registry archive differs from the port SHA-512: " + archive_name)
            extracted = extract(registry_archive, output / "registry-src" / port_name)
            for folder in folders:
                for path in sorted((extracted / folder).rglob("*")):
                    if path.is_file():
                        relative = path.relative_to(extracted / "api").as_posix()
                        target = confined(registry, relative)
                        target.parent.mkdir(parents=True, exist_ok=True)
                        shutil.copyfile(path, target)
                        registry_rows.append({"path": relative, "origin": port_name, "sha256": sha256(target)})
            copyright = inputs / (port_name + "-copyright")
            registry_rows.append({"path": "share/" + port_name + "/copyright", "origin": port_name + " port copyright",
                                  "source": str(copyright), "sha256": sha256(copyright)})
        if not (registry / "GL/wglext.h").is_file() or not (registry / "KHR/khrplatform.h").is_file():
            raise ValueError("Registry headers lack GL/wglext.h or KHR/khrplatform.h")
        audit.update(status="passed", finished_at=now(),
                     source_archive={"path": str(archive), "sha256": sha256(archive), "sha512": ANGLE_SHA512},
                     port_files=port_files, webkit_commit=WEBKIT_COMMIT,
                     webkit_files={name: value for name, value in WEBKIT_FILES.items()},
                     chromium_zlib={"commit": head, "files": len(tracked)},
                     ply_wheel={"file": PLY_WHEEL[0], "sha256": PLY_WHEEL[1]},
                     patched_source={"root": str(source), "inventory": inventory(source)},
                     registry_headers={"root": str(registry), "files": registry_rows,
                                       "inventory": inventory(registry)},
                     notice="Not byte-compared with the lost original audit; frozen notice/header hashes are rechecked when the build retains them.")
    except BaseException as error:
        audit.update(status="failed", error=type(error).__name__ + ": " + str(error), finished_at=now())
        raise
    finally:
        write_json(output / "prepared-source-audit.json", audit)
    print(output)


if __name__ == "__main__":
    main()
