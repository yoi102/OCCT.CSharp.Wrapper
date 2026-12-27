"""Real SWIG fault checks for tracked values and owner-policy acquisition.

Uses only an actual emitted TKernel and measured headers from an explicit local
upstream build. That partial input does not qualify a full SDK or API coverage.
"""
from pathlib import Path
import argparse
import shutil
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "generator"))
from occtwrap.emit import _value, _namespace
from occtwrap.workspace_config import resolve_cache_root
from occtwrap.model import Method, Parameter, Record, read_json, sha256, write_json
from occtwrap.policy import Policy
from occtwrap.provenance import now, run_logged, source_inventory, tool_environment, fingerprint
from occtwrap.member_evidence import generated as generated_members, native, managed, runtime


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--descriptor", type=Path, required=True)
    parser.add_argument("--occt-run", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    workspace = Path(__file__).resolve().parents[1]
    allowed = resolve_cache_root(workspace)
    root = args.output.resolve()
    if not workspace.is_relative_to(allowed) or root == allowed or not root.is_relative_to(allowed):
        raise ValueError("Use an isolated configured cache source snapshot and a new configured cache output")
    root.mkdir(exist_ok=False)
    state = {"status": "in_progress", "started_at": now(), "commands": [], "modes": [],
             "scope": "Synthetic tracked-value copy/acquisition, action-exit refresh and actual registry node allocation faults; not full SDK or OCCT API qualification",
             "source_fingerprint": source_inventory(workspace)["fingerprint"]}
    write_json(root / "checks.json", state)
    try:
        descriptor = read_json(args.descriptor)
        if descriptor["rid"] != "win-x64":
            raise ValueError("This fixture supports only win-x64")
        occt_run = args.occt_run.resolve(strict=True)
        configure = read_json(occt_run / "occt-configure.command.json")
        if configure["exit_code"] != 0:
            raise ValueError("A successful actual upstream configure is required")
        origin = occt_run.parents[2]
        observation = read_json(occt_run / "verified-tools.json")
        lock = workspace / "versions/production/win-x64.lock.json"
        if observation["identity"] != read_json(lock)["identity"]:
            raise ValueError("Explicit upstream build uses a different tool identity")
        build = origin / "artifacts/production/win-x64" / occt_run.name / "occt-build"
        include = build / "include/opencascade"
        library = build / "win64/vc14/lib/TKernel.lib"
        image = build / "win64/vc14/bin/TKernel.dll"
        state["partial_upstream_input"] = {"scope": "Actual TKernel files only, full upstream run may still be active",
            "source_run": str(occt_run), "configure_receipt_sha256": sha256(occt_run / "occt-configure.command.json"),
            "files": [{"path": str(p), "sha256": sha256(p)} for p in (library, image)],
            "headers": str(include), "full_sdk_status": "not_claimed"}
        environment = tool_environment(descriptor)
        for key, name in (("TEMP", "temp"), ("TMP", "temp"), ("DOTNET_CLI_HOME", "dotnet-home"), ("NUGET_PACKAGES", "nuget-cache")):
            (root / name).mkdir(exist_ok=True)
            environment[key] = str(root / name)
        tools = {name: Path(row["path"]).as_posix() for name, row in descriptor["tools"].items()}

        def run(command, name):
            print(name, flush=True)
            result = run_logged(command, workspace, environment, root, name)
            state["commands"].append(result)
            write_json(root / "checks.json", state)
            return result

        value = Record("TrackedFault", "TrackedFault", "Fixture.hxx", "Foundation", copyable=True,
                       copy_assignable=True, nothrow_destructible=True)
        methods = [Method("TrackedFault", "CXXConstructorDecl", "", [Parameter("value", "int")], "TrackedFault::TrackedFault(int)"),
                   Method("Number", "CXXMethodDecl", "int", [], "TrackedFault::Number() const", const=True),
                   Method("Snapshot", "CXXMethodDecl", "TrackedFault", [], "TrackedFault::Snapshot() const", const=True),
                   Method("MaybeFail", "CXXMethodDecl", "int", [Parameter("fail", "bool")], "TrackedFault::MaybeFail(bool) const", const=True),
                   Method("Make", "CXXMethodDecl", "TrackedFault", [Parameter("number", "int")], "TrackedFault::Make(int)", static=True),
                   Method("Consume", "CXXMethodDecl", "int", [Parameter("value", "TrackedFault")], "TrackedFault::Consume(TrackedFault)", static=True)]
        control = Record("OwnerFaultControl", "OwnerFaultControl", "Fixture.hxx", "Foundation", copyable=False)
        controls = [Method("Reset", "CXXMethodDecl", "void", [Parameter("copyFaultAt", "int"), Parameter("ownerFault", "bool")],
                           "OwnerFaultControl::Reset(int,bool)", static=True),
                    Method("ArmRegistryFault", "CXXMethodDecl", "void", [Parameter("allocation", "int")], "OwnerFaultControl::ArmRegistryFault(int)", static=True),
                    Method("RegistryFaultCalls", "CXXMethodDecl", "int", [], "OwnerFaultControl::RegistryFaultCalls()", static=True),
                    Method("SetFailureKind", "CXXMethodDecl", "void", [Parameter("kind", "int")], "OwnerFaultControl::SetFailureKind(int)", static=True),
                    Method("ArmRefreshFault", "CXXMethodDecl", "void", [Parameter("value", "const TrackedFault &"), Parameter("enabled", "bool")], "OwnerFaultControl::ArmRefreshFault(const TrackedFault &,bool)", static=True),
                    *[Method(name, "CXXMethodDecl", "int", [], "OwnerFaultControl::" + name + "()", static=True)
                      for name in ("Live", "Proxies", "Identities", "Owners", "NativeOwners", "NativeCalls")]]
        config = {"exclude_types": [], "type_policy": {"transient_root": "Standard_Transient"},
                  "retained_value_owners": {"TrackedFault": "fixture"}, "rid": "win-x64"}
        policy = Policy(config, [value, control], [])
        bindings = [policy.method(value, method) for method in methods]
        control_bindings = [policy.method(control, method) for method in controls]
        if any(binding.reason for binding in [*bindings, *control_bindings]):
            raise ValueError("The owner fault fixture was rejected by production binding policy")
        support = []
        abi = fingerprint(state["partial_upstream_input"] | {"source_fingerprint": state["source_fingerprint"]})
        lines = ['%module OCCTFoundation', '%include "common/AutoSafety.i"', '%include "common/Scalars.i"', '%include "common/Utf8.i"',
                 '%{', '#include "Fixture.hxx"', '%}', '%nodefaultctor;', '%nodefaultdtor;']
        lines.extend(_value(value, bindings, config, support, "FixtureOwnerPolicy"))
        lines.extend(_namespace({"name": "OwnerFaultControl", "module": "Foundation"}, control_bindings, support, static_owner=control))
        lines.append('%inline %{ void OcctWrapperBeginMemberTrace() { OCCTBinding::BeginMemberTrace(); } '
                     'std::string OcctWrapperEndMemberTrace() { return OCCTBinding::EndMemberTrace(); } '
                     'std::string OwnerFaultAbi() { return "' + abi + '"; } %}')
        generated = root / "generated"
        (generated / "csharp/Foundation").mkdir(parents=True)
        (generated / "cpp/Foundation").mkdir(parents=True)
        interface = root / "OwnerFault.i"
        interface.write_text("\n".join(lines) + "\n", encoding="utf-8")
        plan = {"scope": state["scope"], "members": support, "abi_fingerprint": abi,
                "modules": [{"name": "Foundation", "bridge": "OCCT.Wrapper.Foundation.Native"}]}
        write_json(root / "selected-members.json", plan)
        run([tools["swig"], "-c++", "-csharp", "-namespace", "OCCT", "-dllimport", "OCCT.Wrapper.Foundation.Native",
             "-I" + str(workspace / "generator/interfaces"), "-outdir", str(generated / "csharp/Foundation"),
             "-o", str(generated / "cpp/Foundation/Foundation_wrap.cxx"), str(interface)], "swig")
        source = generated_members(plan, generated, root)
        if source["status"] != "generated_members_attributed":
            raise ValueError("Missing SWIG member attribution")
        write_json(root / "generated-members.json", source)
        command = [tools["cmake"], "-S", str(workspace / "tests/OwnerFaultFixture"), "-B", str(root / "native"),
                   "-G", "Ninja", "-DCMAKE_BUILD_TYPE=Release", "-DCMAKE_POLICY_DEFAULT_CMP0091=NEW",
                   "-DCMAKE_MSVC_RUNTIME_LIBRARY=MultiThreadedDLL", "-DOWNER_FAULT_GENERATED=" + generated.as_posix(),
                   "-DOWNER_FAULT_OCCT_INCLUDE=" + include.as_posix(), "-DOWNER_FAULT_TKERNEL=" + library.as_posix(),
                   "-DCMAKE_FIND_USE_PACKAGE_REGISTRY=OFF", "-DCMAKE_FIND_USE_SYSTEM_PACKAGE_REGISTRY=OFF"]
        command.extend("-D" + variable + "=" + tools[name] for variable, name in (
            ("CMAKE_MAKE_PROGRAM", "ninja"), ("CMAKE_CXX_COMPILER", "cxx"), ("CMAKE_LINKER", "linker"),
            ("CMAKE_RC_COMPILER", "rc"), ("CMAKE_MT", "mt")))
        run(command, "native-configure")
        run([tools["cmake"], "--build", str(root / "native"), "--parallel", "2"], "native-build")
        # Ninja records the actual /showIncludes dependency closure, including
        # the upstream source behind OCCT's generated flat header forwards.
        run([tools["ninja"], "-C", str(root / "native"), "-t", "deps"], "native-includes")
        include_paths = set()
        for line in (root / "native-includes.log").read_text(encoding="utf-8", errors="replace").splitlines():
            candidate = Path(line.strip())
            if line.startswith("    "):
                if not candidate.is_absolute():
                    candidate = root / "native" / candidate
            if line.startswith("    ") and candidate.is_file():
                path = candidate.resolve(strict=True)
                if path.is_relative_to(workspace) or path.is_relative_to(origin):
                    include_paths.add(path)
        if not include_paths or not any(path.name == "Standard_Transient.hxx" for path in include_paths):
            raise ValueError("No actual upstream include closure was measured")
        state["compiled_input_headers"] = [{"path": str(path), "sha256": sha256(path)} for path in sorted(include_paths)]
        run([tools["dotnet"], "build", "tests/OwnerFaultFixture/OwnerFaultFixture.csproj", "-c", "Release", "--nologo",
             "-p:OwnerFaultGeneratedRoot=" + str(generated), "-p:WrapperArtifactsRoot=" + str(root / "managed"),
             "-p:UseSharedCompilation=false", "-nr:false"], "managed-build")
        app = root / "managed/OwnerFaultFixture/bin/Release/net10.0"
        for path in (image, root / "native/bin/OCCT.Wrapper.Foundation.Native.dll"):
            shutil.copy2(path, app / path.name)
        run([tools["dotnet"], "build", "tools/ManagedContract/ManagedContract.csproj", "-c", "Release", "--nologo",
             "-p:WrapperArtifactsRoot=" + str(root / "contract"), "-p:UseSharedCompilation=false", "-nr:false"], "metadata-build")
        assemblies = {"OCCT.Wrapper.Foundation": app / "OCCT.Wrapper.Foundation.dll"}
        run([tools["dotnet"], str(root / "contract/ManagedContract/bin/Release/net10.0/ManagedContract.dll"),
             str(root / "managed-contract.json"), *[str(p) for p in assemblies.values()]], "metadata")
        nr = native(plan, source, {"Foundation": app / "OCCT.Wrapper.Foundation.Native.dll"}, "win-x64")
        mr = managed(plan, source, read_json(root / "managed-contract.json"), assemblies)
        if nr["status"] != "native_members_attributed" or mr["status"] != "managed_members_attributed":
            raise ValueError("Incomplete compiled member attribution")
        write_json(root / "native-members.json", nr)
        write_json(root / "managed-members.json", mr)
        state["compiled_counts"] = nr["counts"]
        modes = [name + suffix for suffix in ("", "-range", "-runtime", "-occt-memory") for name in ("constructor", "input", "output", "ownership", "refresh-copy", "refresh-constructor", "refresh-scalar", "double")]
        modes += [name + suffix for suffix in ("", "-second") for name in ("registry-constructor", "registry-output", "registry-copy")]
        for mode in modes:
            command = [tools["dotnet"], str(app / "OwnerFaultFixture.dll"), mode, str(root / (mode + ".json")), str(root / (mode + "-loaded.json")), abi]
            try:
                run(command, mode)
            except RuntimeError:
                receipt = read_json(root / (mode + ".command.json"))
                state["commands"].append(receipt)
                state["modes"].append({"mode": mode, "status": "failed", "exit_code": receipt["exit_code"]})
                continue
            result = read_json(root / (mode + ".json"))
            modules = read_json(root / (mode + "-loaded.json"))["modules"]
            if {row["file"] for row in modules} != {"TKernel.dll", "OCCT.Wrapper.Foundation.Native.dll"}:
                raise ValueError("Missing real dependency loads")
            if result["status"] != "passed" or any(sha256(app / row["file"]) != row["sha256"] for row in modules):
                raise ValueError("Runtime result or actual dependency hashes differ")
            rr = runtime(plan, nr, mr, result, read_json(root / (mode + "-loaded.json")))
            write_json(root / (mode + "-members.json"), rr)
            if rr["scenario_failures"] or sum(row["complete_members"] for row in rr["counts"].values()) != len(support):
                raise ValueError("An admitted fixture member did not execute in passing fault/recovery scenarios")
            state["modes"].append({"mode": mode, "status": "passed", "iterations": result["iterations"]})
        for row in state["partial_upstream_input"]["files"]:
            if sha256(Path(row["path"])) != row["sha256"]:
                raise ValueError("TKernel input changed during qualification")
        for row in state["compiled_input_headers"]:
            if sha256(Path(row["path"])) != row["sha256"]:
                raise ValueError("Actual compiled header changed during qualification")
        state["status"] = "passed" if all(row["status"] == "passed" for row in state["modes"]) else "failed"
    except BaseException as error:
        state.update(status="failed", error=str(error))
        raise
    finally:
        state["finished_at"] = now()
        write_json(root / "checks.json", state)
    print(state["status"], flush=True)
    return 0 if state["status"] == "passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
