"""Release maintainer: py -3.13 -B checks/WindowsPackage.py
Build from a Git checkout with both local games configured. Only redistributable
files are staged. The staging directory never doubles as an installed toolkit.
"""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import urlopen
from zipfile import ZipFile, ZIP_DEFLATED
import argparse
import json
import os
import re
import shutil
import subprocess
import sys

REPO = Path(__file__).resolve().parents[1]
VERSION = "0.15.0"
PY = "https://www.python.org/ftp/python/3.13.17/"
EMBED = "python-3.13.17-embed-amd64.zip"
NET = "dotnet-runtime-10.0.16-win-x64.zip"
DEPENDENCIES = {
    NET: ("https://builds.dotnet.microsoft.com/dotnet/Runtime/10.0.16/" + NET,
          "d1259eddbd6dcbceee3ec848373bbd22dffc49961807fea1912e2da29ce61e74"),
    EMBED: (PY + EMBED, "9e35319bffedab8b36ad44d8f377cb4f1733bcec257a0b6d04d94f01486ddb38"),
    "tcltk.msi": (PY + "amd64/tcltk.msi", "ae3e5f9dd998b36d14655cd3444d0af906c1849c60aee40994eeb1e460a3cabf"),
    "Tcl.txt": ("https://raw.githubusercontent.com/tcltk/tcl/core-8-6-15/license.terms",
                "c0a69a2bfd757361ec7e6143973b103c90409316b49e9c88db26ad6388e79f16"),
}
DOTNET = {
    "src/Client": ("net8.0-windows", "Client"),
    "src/Mcp": ("net8.0-windows", "PathfinderMcp"),
    "src/Story": ("net8.0-windows", "PathfinderStory"),
    "src/Metadata": ("net8.0", "Metadata"),
    "src/Bridge": ("net48", "PathfinderBridge"),
    "src/Kingmaker": ("net48", "PathfinderBridge"),
    "checks/Witness": ("net48", "PfPlayerWitness"),
}
SCRIPTS = set("""
AreaUnits BeaconEditor Bridge BuildOmmPackage BuildRoom BuildTokenAssets CleanPlayer CombatFixture
CombatLevels CombatRead CombatSteps CombatTravel DualCompanion KingmakerCycle KingmakerDialogLive
KingmakerMcpLive KingmakerSaves KingmakerSession KingmakerStory KingmakerWalk McpClient McpConfig
McpTestClient PackPortrait RecipeSteps RomanceLab RoomProbe RunRecipe RunToken SaveCycle Saves
StoryComparison StoryLab StoryRun StorySession TestCompanion Token TokenAssertions TokenAssetsInGame
TokenFrames TokenGate TokenReport TravelCheck VerifyCompanionBaseline
""".split())


def run(*args, **kw):
    subprocess.run(args, check=True, cwd=REPO, **kw)


def copy(source, dest):
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, dest)


def runtime(root, work, cache):
    cache.mkdir(parents=True, exist_ok=True)
    target = root / "runtime"
    for name, (url, expected) in DEPENDENCIES.items():
        file = cache / name
        if not file.is_file():
            with urlopen(url, timeout=90) as response:
                data = response.read()
            if sha256(data).hexdigest() != expected:
                raise ValueError("Download checksum mismatch: " + url)
            file.write_bytes(data)
        if sha256(file.read_bytes()).hexdigest() != expected:
            raise ValueError(f"Wrong dependency hash: {file}")
    with ZipFile(cache / EMBED) as archive:
        archive.extractall(target)
    with ZipFile(cache / NET) as archive:
        archive.extractall(target / "dotnet")
    tk = work / "tcltk"
    # Administrative extraction only. No installation or system Python registration.
    run(Path(os.environ["SystemRoot"]) / "System32/msiexec.exe", "/a", cache / "tcltk.msi",
        "/qn", "/norestart", f"TARGETDIR={tk}", creationflags=subprocess.CREATE_NO_WINDOW)
    for name in ("_tkinter.pyd", "tcl86t.dll", "tk86t.dll", "zlib1.dll"):
        copy(tk / "DLLs" / name, target / name)
    for name in ("tcl8", "tcl8.6", "tk8.6"):
        shutil.copytree(tk / "tcl" / name, target / "tcl" / name, ignore=shutil.ignore_patterns("demos"))
    shutil.copytree(tk / "Lib/tkinter", target / "tkinter", ignore=shutil.ignore_patterns("test", "__pycache__"))
    (target / "python313._pth").write_text("python313.zip\n.\n../src/Metadata\n", "ascii")
    copy(cache / "Tcl.txt", root / "licenses/Tcl.txt")
    copy(tk / "tcl/tk8.6/license.terms", root / "licenses/Tk.txt")
    copy(target / "LICENSE.txt", root / "licenses/Python.txt")


def binaries(root):
    for folder, (framework, name) in DOTNET.items():
        project, = (REPO / folder).glob("*.csproj")
        # Only the packaged tools roll forward to the bundled LTS runtime. Game mods stay on net48.
        flags = [] if framework == "net48" else ["-p:RollForward=Major"]
        staging = root.parent / "binaries" / project.stem
        run("dotnet", "build", project, "-c", "Release", "--nologo", "--artifacts-path", staging,
            "--output", staging / "publish", "-p:DebugType=none", "-p:DebugSymbols=false",
            "-p:ContinuousIntegrationBuild=true", "-p:NuGetAudit=false", "-p:UseSharedCompilation=false", *flags)
        subdir = Path(folder) / "bin/Release" / framework
        files = [name + ".dll"]
        if framework == "net48":
            files.append("Info.json")
        else:
            files.extend([name + ".deps.json", name + ".runtimeconfig.json"])
        if name == "Metadata":
            files.append("dnlib.dll")
            assets, = (staging / "obj").rglob("project.assets.json")
            packages = json.loads(assets.read_bytes())["packageFolders"]
            license_file = next(Path(p) / "dnlib/3.1.0/LICENSE.txt" for p in packages
                                if (Path(p) / "dnlib/3.1.0/LICENSE.txt").is_file())
            copy(license_file, root / "licenses/dnlib.txt")
        for file in files:
            copy(staging / "publish" / file, root / subdir / file)
    icon = REPO / "checks/Windows.ico"
    copy(icon, root / "runtime/Windows.ico")
    compiler = Path(os.environ["SystemRoot"]) / "Microsoft.NET/Framework64/v4.0.30319/csc.exe"
    for exe, flags in [("Pathfinder Toolkit.exe", ["/target:winexe"]), ("pfkit.exe", ["/target:exe", "/define:CONSOLE"])]:
        run(compiler, "/nologo", "/optimize+", "/platform:x64", "/win32icon:" + str(icon), *flags, "/reference:System.Windows.Forms.dll",
            "/out:" + str(root / exe), REPO / "checks/WindowsLauncher.cs")


def content(root):
    tracked = subprocess.check_output(["git", "ls-files", "-z"], cwd=REPO).decode("utf-8").split("\0")
    modules = []
    for name in tracked:
        if not name:
            continue
        path = Path(name)
        if name.startswith("src/Metadata/"):
            if path.suffix == ".py":
                modules.append(name)
                continue
            if path.name in ("Program.cs", "Metadata.csproj"):
                continue
        elif name.startswith("checks/"):
            if path.suffix == ".ps1" and (path.stem in SCRIPTS or (
                    path.stem.startswith("Companion") and not path.stem.endswith(("Tests", "Check", "Baseline", "Migration")))):
                # Keep PowerShell scenarios runnable without a system Python launcher.
                code = (REPO / path).read_text("utf-8-sig")
                code = re.sub(r'(?:& )?py (?:-3\.13 )?(?:-X utf8 )?-B "(\$\w+)/src/Metadata/(\w+)\.py"',
                              r'& "\1/pfkit.exe" \2', code)
                code = code.replace('py -3.13 -B "$PSScriptRoot/', '& "$PSScriptRoot/../runtime/python.exe" -B "$PSScriptRoot/')
                code = re.sub(r'\bdotnet (\$(?:client|storyDll|mcp|mcpBin))\b', r'& "$PSScriptRoot/../runtime/dotnet/dotnet.exe" \1',
                              code, flags=re.I)
                code = code.replace("'dotnet'", '"$PSScriptRoot/../runtime/dotnet/dotnet.exe"')
                (root / path).parent.mkdir(parents=True, exist_ok=True)
                (root / path).write_text(code, "utf-8-sig")
                continue
            if not (name.startswith(("checks/unity/", "checks/CombatMod/")) or path.name in {
                    "companion_blender.py", "token_asset_gen.py", "BladeAssets.py", "BladePoseReport.py",
                    "BladeCompare.py", "BladeHierarchy.py", "CompanionPortraits.py", "CompanionUpgrade.py",
                    "CompanionConflict.py", "RomanceLab.cjs"}):
                continue
        elif name.startswith("recipes/"):
            if name.startswith("recipes/invalid/") or path.name == ".gitattributes":
                continue
        elif not name.startswith(("src/Token/", "src/TestCompanion/")) and name not in ("LICENSE", "Directory.Build.props"):
            continue
        if path.suffix.lower() in {".dll", ".exe", ".pdb", ".zks", ".log", ".sqlite", ".cache"} or (REPO / path).is_symlink():
            raise ValueError("Unexpected input: " + name)
        copy(REPO / path, root / path)

    spec = root / "src/TestCompanion/TestCompanion.csproj"
    spec.write_text(spec.read_text("utf-8").replace("py -3.13", "&quot;$(MSBuildProjectDirectory)/../../runtime/python.exe&quot; -X utf8")
                    .replace("dialog_builder.py&quot;", "dialog_builder.pyc&quot;"), "utf-8")
    # Use the bundled interpreter's exact bytecode version. Do not embed the developer's workstation path.
    run(root / "runtime/python.exe", "-B", "-c",
        "import sys,py_compile,pathlib\n"
        "for module in sys.argv[2:]:\n"
        " py_compile.compile(module, str(pathlib.Path(sys.argv[1])/module)+'c', dfile=module, doraise=True,"
        " invalidation_mode=py_compile.PycInvalidationMode.CHECKED_HASH)", root, *modules)
    copy(REPO / "checks/WindowsStart.html", root / "START.html")
    (root / "README.md").write_text(f"Pathfinder Toolkit {VERSION} for Windows x64\n\n"
                                   "Open START.html / Откройте START.html\n", "utf-8")
    (root / "artifacts").mkdir()
    (root / "artifacts/.keep").touch()


def package(out, cache):
    out.mkdir(parents=True, exist_ok=True)
    filename = f"PathfinderToolkit-{VERSION}-win-x64.zip"
    with TemporaryDirectory(dir=out) as tmp:
        work = Path(tmp)
        root = work / "PathfinderToolkit"
        runtime(root, work, cache)
        binaries(root)
        content(root)
        run(root / "pfkit.exe", "companion_project", "--help", stdout=subprocess.DEVNULL)
        run(root / "pfkit.exe", "mcp", "test")
        with ZipFile(work / filename, "w", ZIP_DEFLATED, compresslevel=7) as archive:
            for file in sorted(root.rglob("*")):
                if file.is_file():
                    if file.name.endswith(".local.json") or file.suffix in (".zks", ".pdb", ".log", ".sqlite"):
                        raise ValueError(f"Private file: {file}")
                    if not file.is_relative_to(root / "runtime"):
                        data = file.read_bytes().lower()
                        if any(str(Path.home()).lower().replace("\\", slash).encode(enc) in data
                               for slash in ("\\", "/") for enc in ("utf-8", "utf-16-le")):
                            raise ValueError(f"Local profile path in: {file}")
                    archive.write(file, file.relative_to(work))
        (work / filename).replace(out / filename)
    digest = sha256((out / filename).read_bytes()).hexdigest()
    (out / (filename + ".sha256")).write_text(f"{digest}  {filename}\n", "ascii")
    print(out / filename, digest)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=REPO / "artifacts/windows")
    parser.add_argument("--cache", type=Path, default=REPO / "artifacts/windows-cache")
    options = parser.parse_args()
    package(options.out.resolve(), options.cache.resolve())
