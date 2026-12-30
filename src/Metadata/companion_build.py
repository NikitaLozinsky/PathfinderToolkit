"""Build verified author projects from scratch. Nothing is installed into the game."""
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

import companion_project as projects
import companion_scaffold as scaffold

REPO = scaffold.REPO_ROOT
INDEX = REPO / "artifacts/blueprints/WOTR.sqlite"


def audit(path, package):
    """Feed the original project registry and generated manifest to the existing offline checker."""
    with TemporaryDirectory(prefix="audit-", dir=REPO / "artifacts") as scratch:
        generate(path.resolve(), Path(scratch))
        checker = Path(__file__).with_name("modcheck" + Path(__file__).suffix)
        return subprocess.run([sys.executable, "-B", str(checker), "WOTR",
                               scratch, str(package.resolve())]).returncode


def generate(path, work):
    if not INDEX.is_file():
        raise ValueError(f"Missing WOTR index: {INDEX}")
    project = projects.read_project(path, index=INDEX)
    data, owner = project["manifest"], project["owner"]
    if "content" not in project:
        raise ValueError("Build requires a portable project with spec, registry and dialog")
    root = path.parent
    result = scaffold.generate(root / data["spec"], work, REPO, INDEX, standalone=True)
    if result["status"] != "ok":
        raise ValueError(result["errors"])
    for field, target in (("registry", "blueprint-ids.json"), ("released", "blueprint-ids.released.json"),
                          ("dialog", "dialogs/recruitment.dialog.json")):
        if field in data:
            shutil.copyfile(root / data[field], work / target)
    for name in data.get("extensions", []):
        if not name.lower().endswith(".cs"):
            raise ValueError(f"extensions: expected C# source, got {name}")
        target = work / "authored" / Path(name).name
        if target.exists() and target.name != "CustomHooks.cs":
            raise ValueError(f"extensions: duplicate file name {name}")
        shutil.copyfile(root / name, target)
    runtime = Path(__file__).with_name("companion")
    for template in sorted(runtime.glob("*.cs")):
        code = template.read_text(encoding="utf-8").replace("namespace CompanionMod;", f"namespace {owner};")
        (work / "generated" / template.name).write_text(code, encoding="utf-8", newline="\n")
    content = json.dumps(project["content"], ensure_ascii=False, allow_nan=False, separators=(",", ":"), sort_keys=True)
    (work / "generated/Content.g.cs").write_text(
        f"namespace {owner};\npublic static partial class Entry {{ const string ContentJson = {scaffold.cs_str(content)}; }}\n",
        encoding="utf-8", newline="\n")
    return project


def build(path: Path, destination: Path, *, progress=lambda stage: None, generator=generate):
    progress("Проверка проекта, GUID и ссылок WotR")
    path, destination = path.resolve(), destination.resolve()
    if destination.is_relative_to(path.parent):
        raise ValueError("Keep build outputs outside the source project")
    destination.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix="umm-", dir=REPO / "artifacts") as scratch:
        work = Path(scratch)
        project = generator(path, work)
        owner = project["owner"]
        progress("Сборка Release для UMM")
        compiler = subprocess.run(["dotnet", "build", f"{owner}.csproj", "-c", "Release", "--nologo",
                                   "-p:ContinuousIntegrationBuild=true", "-p:DebugType=None",
                                   "-p:UseSharedCompilation=false"], cwd=work, stdout=subprocess.PIPE,
                                  stderr=subprocess.STDOUT, encoding="utf-8", errors="replace", timeout=180,
                                  creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        if compiler.returncode:
            raise ValueError(compiler.stdout[-5000:])
        progress("Упаковка ресурсов")
        output = work / "bin/Release/net48"
        version = json.loads((output / "Info.json").read_text(encoding="utf-8"))["Version"]
        with TemporaryDirectory(dir=destination) as stage:
            package = Path(stage) / "publish"
            mod = package / owner
            mod.mkdir(parents=True)
            for name in ("Info.json", owner + ".dll"):
                shutil.copyfile(output / name, mod / name)
            manager = json.loads((mod / "Info.json").read_bytes())["ManagerVersion"]
            instructions = (
                f"{owner} {version} · Pathfinder Wrath of the Righteous · Unity Mod Manager {manager}+\n"
                "Закройте игру и сохраните копию прогресса. Распакуйте папку мода целиком в Mods. "
                "Для обновления сохраните предыдущую папку вне Mods и замените её целиком. "
                "При откате верните старую папку вместе с сохранением той же версии. "
                "Перед удалением вернитесь к сохранению до установки.\n\n"
                "Close the game and back up saves. Extract the complete mod folder into Mods. "
                "Before updating, back up the old folder outside Mods and replace it as a whole. "
                "Roll back the old folder together with a matching save. Use a pre-install save after removal.\n")
            (mod / "INSTALL.txt").write_text(instructions, encoding="utf-8", newline="\n")
            for key, name in project["manifest"].get("portraits", {}).items():
                (mod / "Portraits").mkdir(exist_ok=True)
                shutil.copyfile(path.parent / name, mod / "Portraits" / (key + ".png"))
            for key, event in project.get("content", {}).get("story", {}).get("events", {}).items():
                if icon := event.get("marker", {}).get("icon"):
                    (mod / "MapIcons").mkdir(exist_ok=True)
                    shutil.copyfile(path.parent / icon, mod / "MapIcons" / ("pin-" + key + ".png"))
            if "assets" in project.get("content", {}) or "room" in project["manifest"]:
                import companion_assets
                companion_assets.cook(path, project, work, mod, progress)
            if "content" in project:
                layout = projects.contract(project)
                layout.update(schema=1, id=owner, version=version, prefix=project["dialog"]["prefix"],
                              guids={key: project["guids"][key] for key in layout["kinds"]},
                              files={f.relative_to(mod).as_posix(): sha256(f.read_bytes()).hexdigest()
                                     for f in mod.rglob("*") if f.is_file()})
                (mod / "Compatibility.json").write_text(json.dumps(layout, sort_keys=True, indent=2) + "\n",
                                                        encoding="utf-8", newline="\n")
            archive = package / f"{owner}-{version}.zip"
            with ZipFile(archive, "w") as z:
                for f in sorted(mod.rglob("*")):
                    if f.is_file():
                        z.writestr(ZipInfo(f.relative_to(package).as_posix()), f.read_bytes(), compress_type=ZIP_DEFLATED)
            digest = sha256(archive.read_bytes()).hexdigest()
            progress("Проверка результата")
            final = destination / f"{archive.stem}-{digest[:12]}"
            if final.exists():
                def hashes(folder):
                    return {f.relative_to(folder): sha256(f.read_bytes()).digest() for f in folder.rglob("*") if f.is_file()}
                if hashes(final) != hashes(package):
                    raise ValueError(f"Existing output differs, preserved at {final}")
            else:
                package.rename(final)
    return dict(owner=owner, version=version, folder=str(final / owner), archive=str(final / archive.name),
                sha256=digest, mode="standalone")
