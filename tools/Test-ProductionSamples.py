"""Build copied samples from an exact local candidate; run console examples only."""
from pathlib import Path
from xml.sax.saxutils import escape
import argparse
import shutil
import sys
import xml.etree.ElementTree as ET

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "generator"))
from occtwrap.consumer_assets import build_workspace, inspect_consumption
from occtwrap.delivery import inspect_feed
from occtwrap.managed_contracts import independent_output
from occtwrap.model import confined, read_json, sha256, write_json
from occtwrap.packages import package_id_prefix
from occtwrap.provenance import host_rid, inventory, now, run_logged, source_inventory, tool_environment


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build-run", type=Path, required=True)
    parser.add_argument("--descriptor", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--targeting-pack-receipt", type=Path,
                        help="Signature-verified private targeting pack for an incomplete SDK packs directory.")
    args = parser.parse_args()
    source = Path(__file__).resolve().parents[1]
    run = args.build_run.resolve(strict=True)
    original = build_workspace(run)
    build, config, plan = (read_json(run / name) for name in
                           ("production-build.json", "production-config.json", "binding-plan.json"))
    if build["rid"] != "win-x64" or host_rid() != "win-x64":
        raise ValueError("These samples currently require actual Windows x64.")
    feed = confined(original, build["feed"])
    inspection = inspect_feed(feed, config, plan, build["rid"])
    if inspection != read_json(run / "package-inspection.json"):
        raise ValueError("Original packages differ from the completed build inspection.")
    out = args.output.resolve()
    independent_output([run, feed], out)
    out.mkdir(parents=True, exist_ok=False)
    state = dict(status="running", started_at=now(), build_run=str(run),
                 source_fingerprint=source_inventory(source)["fingerprint"], version=config["wrapper_version"],
                 commands=[], samples=[], ui="not_run", clean_machine="not_run", public_release="not_authorized")
    write_json(out / "summary.json", state)
    try:
        descriptor = read_json(args.descriptor)
        env = tool_environment(descriptor)
        cache, copied, foreign = (out / name for name in ("packages", "source", "foreign-working-directory"))
        for path in (cache, copied, foreign, out / "dotnet-home", out / "http-cache", out / "temp"):
            path.mkdir()
        env.update(NUGET_PACKAGES=str(cache), NUGET_HTTP_CACHE_PATH=str(out / "http-cache"),
                   DOTNET_CLI_HOME=str(out / "dotnet-home"), TEMP=str(out / "temp"), TMP=str(out / "temp"))
        if args.targeting_pack_receipt:
            from occtwrap.targeting_pack import verify as verify_targeting_pack
            state["targeting_pack"] = verify_targeting_pack(args.targeting_pack_receipt.resolve(strict=True),
                                                            Path(descriptor["tools"]["dotnet"]["path"]),
                                                            read_json(source / "global.json")["sdk"]["version"])
            env["NetCoreTargetingPackRoot"] = state["targeting_pack"]["packs_root"]
            write_json(out / "summary.json", state)
        for name in ("Directory.Build.props", "Directory.Build.targets", "global.json"):
            shutil.copyfile(source / name, copied / name)
        names = ("ModelingStep", "XdeAssembly", "MeshExport", "EssentialsSuite", "Viewer.Wpf")
        for name in (*names, "Common"):
            destination = copied / "samples" / name
            destination.mkdir(parents=True)
            for path in (source / "samples" / name).iterdir():
                if path.is_file() and path.suffix in (".cs", ".csproj", ".xaml"):
                    shutil.copyfile(path, destination / path.name)
        write_json(out / "source-files.json", inventory(copied))
        pkg_prefix = package_id_prefix(config)
        nuget = out / "NuGet.Config"
        nuget.write_text('<configuration><fallbackPackageFolders><clear/></fallbackPackageFolders>'
                         '<packageSources><clear/><add key="candidate" value="' + escape(str(feed), {'"': '&quot;'}) + '"/>'
                         '<add key="dotnet" value="https://api.nuget.org/v3/index.json"/></packageSources>'
                         '<packageSourceMapping><clear/><packageSource key="candidate"><package pattern="' + pkg_prefix + '.*"/></packageSource>'
                         '<packageSource key="dotnet"><package pattern="Microsoft.NETCore.App.*"/><package pattern="Microsoft.WindowsDesktop.App.*"/>'
                         '<package pattern="Microsoft.AspNetCore.App.*"/></packageSource></packageSourceMapping></configuration>', encoding="utf-8")
        dotnet = descriptor["tools"]["dotnet"]["path"]
        # Samples reference packages; a package may group several modules.
        packages = {row["package"]: row["depends_on"] for row in inspection["packages"]}
        def invoke(command, name, environment=env, cwd=copied):
            record = run_logged(command, cwd, environment, out, name)
            state["commands"].append(record)
            write_json(out / "summary.json", state)
            return record
        for name in names:
            project = copied / "samples" / name / (name + ".csproj")
            publish = out / "中文 日本語 publish" / name
            version = "-p:WrapperVersion=" + config["wrapper_version"]
            prefix_prop = "-p:WrapperPackagePrefix=" + pkg_prefix
            invoke([dotnet, "restore", str(project), "--configfile", str(nuget), "--packages", str(cache), "--use-lock-file",
                    "--no-http-cache", "-r", "win-x64", "-p:SelfContained=false", version, prefix_prop,
                    "-p:RestoreFallbackFolders=", "-p:RestoreAdditionalProjectFallbackFolders="], name + ".restore")
            assets, lock = project.parent / "obj/project.assets.json", project.parent / "packages.lock.json"
            restored = {str(path): sha256(path) for path in (assets, lock)}
            invoke([dotnet, "publish", str(project), "--no-restore", "-c", "Release", "-r", "win-x64", "--self-contained", "false",
                    "-o", str(publish), version, prefix_prop, "-p:UseSharedCompilation=false", "-nr:false", "-p:TreatWarningsAsErrors=true"], name + ".publish")
            if restored != {str(path): sha256(path) for path in (assets, lock)}:
                raise ValueError("Publish changed restored asset inputs: " + name)
            direct = {
                node.attrib["Include"].replace("$(WrapperPackagePrefix)", pkg_prefix).removeprefix(pkg_prefix + ".")
                for node in ET.parse(project).iter("PackageReference")
            }
            selected, pending = set(), list(direct)
            while pending:
                module = pending.pop()
                if module in selected:
                    continue
                if module not in packages:
                    raise ValueError("Unexpected sample dependency: " + module)
                selected.add(module)
                pending.extend(packages[module])
            subset = {**inspection, "packages": [row for row in inspection["packages"] if row["package"] in selected]}
            provenance = inspect_consumption(feed, subset, assets, lock, cache, publish, project,
                                             framework="net10.0-windows" if name == "Viewer.Wpf" else "net10.0")
            provenance_path = out / (name + ".asset-provenance.json")
            write_json(provenance_path, provenance)
            row = dict(name=name, build="passed", asset_provenance=str(provenance_path), runtime="not_run")
            state["samples"].append(row)
            if name != "Viewer.Wpf":
                runtime_env = {key: value for key, value in env.items() if not key.startswith(("CSF_", "OCCT_", "OpenCASCADE_")) and key != "CASROOT"}
                system = Path(env.get("SystemRoot", env.get("SYSTEMROOT", "C:/Windows")))
                runtime_env["PATH"] = str(system / "System32") + ";" + str(system)
                runtime_env["DOTNET_ROOT"] = str(Path(dotnet).parent)
                output = out / "输出" / (name + (".obj" if name == "MeshExport" else ".step"))
                invoke([str(publish / (name + ".exe")), str(output)], name + ".run", runtime_env, foreign)
                row.update(runtime="passed", output=dict(path=str(output), sha256=sha256(output)))
                if name == "MeshExport":
                    imported = output.with_name("MeshExport-import.obj")
                    invoke([str(publish / (name + ".exe")), str(imported), str(out / "输出/ModelingStep.step")],
                           name + ".step-import", runtime_env, foreign)
                    row["step_import"] = dict(status="passed", path=str(imported), sha256=sha256(imported))
            write_json(out / "summary.json", state)
        state["status"] = "passed_build_provenance_and_console_runtime"
    except Exception as error:
        state.update(status="failed", error=repr(error))
        raise
    finally:
        state["finished_at"] = now()
        write_json(out / "summary.json", state)


if __name__ == "__main__":
    main()
