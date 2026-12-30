"""Optional Blender → Unity asset build for a portable, standalone companion."""
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import shutil
import subprocess

from companion_story import KEY, fields, sequence, mapping, vector
from companion_scaffold import REPO_ROOT

UNITY = "2020.3.48f1"
FORMATS = {".blend", ".fbx", ".obj", ".gltf", ".glb", ".stl", ".ply"}


def files(data):
    return ([m["source"] for m in data["models"].values()] +
            list(data.get("textures", {}).values()) + data.get("files", []))


def named(table, path):
    used = set()
    for key, value in mapping(table, path):
        if not KEY.fullmatch(key) or key.lower() in used or len(key) > 64:
            raise ValueError(f"{path}: invalid or colliding asset name {key!r}")
        used.add(key.lower())
        yield key, value


def validate(manifest, source, equipment):
    data = json.loads(source("assets", manifest["assets"]).read_text(encoding="utf-8-sig"))
    fields(data, ("models", "textures", "wear", "files"), "assets")
    textures = data.get("textures", {})
    models = data.get("models", {})
    if not models:
        raise ValueError("assets.models: expected at least one model")
    for i, file in enumerate(sequence(data.get("files", []), "assets.files")):
        source(f"assets.files[{i}]", file)
    for name, file in named(textures, "assets.textures"):
        asset = source("assets.textures." + name, file)
        if asset.suffix.lower() not in (".png", ".jpg", ".jpeg", ".tga"):
            raise ValueError(f"assets.textures.{name}: expected PNG, JPG or TGA")
    for key, model in named(models, "assets.models"):
        loc = "assets.models." + key
        fields(model, ("source", "scale", "rotation", "skin", "bones", "materials", "collider"), loc)
        asset = source(loc + ".source", model.get("source"))
        if asset.suffix.lower() not in FORMATS:
            raise ValueError(f"{loc}: expected {sorted(FORMATS)}")
        if type(model.get("scale", 1)) not in (int, float) or not .00001 <= model.get("scale", 1) <= 10000:
            raise ValueError(f"{loc}.scale: expected positive scale")
        vector(model.get("rotation", [0, 0, 0]), loc + ".rotation")
        if type(model.get("skin", False)) is not bool or model.get("collider", "none") not in ("box", "mesh", "none"):
            raise ValueError(f"{loc}: expected boolean skin and box, mesh or none collider")
        if model.get("skin") and model.get("collider", "none") != "none":
            raise ValueError(f"{loc}: colliders require a static model")
        for bone, target in mapping(model.get("bones", {}), loc + ".bones"):
            if not model.get("skin") or not bone or not isinstance(target, str) or not target.strip():
                raise ValueError(f"{loc}.bones: expected source and target bone names on a skin")
        for slot, material in mapping(model.get("materials", {}), loc + ".materials"):
            path = loc + ".materials." + slot
            fields(material, ("texture", "color", "metallic", "smoothness", "emission"), path)
            if "texture" in material and (not isinstance(material["texture"], str) or material["texture"] not in textures):
                raise ValueError(f"{path}: unknown texture")
            for name in ("color", "emission"):
                if name in material and (not isinstance(material[name], str) or not re.fullmatch("#[0-9A-Fa-f]{6}", material[name])):
                    raise ValueError(f"{path}.{name}: expected #RRGGBB")
            for prop in ("metallic", "smoothness"):
                if prop in material and (type(material[prop]) not in (int, float) or not 0 <= material[prop] <= 1):
                    raise ValueError(f"{path}.{prop}: expected 0..1")
    for i, row in enumerate(sequence(data.get("wear", []), "assets.wear")):
        path = f"assets.wear[{i}]"
        fields(row, ("model", "socket", "position", "rotation", "item", "replace", "sheathed"), path)
        name, socket = row.get("model"), row.get("socket")
        if not isinstance(name, str) or name not in models or not isinstance(socket, str) or not socket.strip():
            raise ValueError(f"{path}: expected known model and socket")
        model = models[name]
        if (socket == "skin") != model.get("skin", False) or model.get("collider", "none") != "none":
            raise ValueError(f"{path}: incompatible skin, socket or collider")
        if socket == "weapon" and ("item" not in row or row["item"] != equipment.get("primaryHandGuid")):
            raise ValueError(f"{path}.item: expected configured primary hand GUID")
        if "sheathed" in row:
            pose = fields(row["sheathed"], ("offset", "rotation"), path + ".sheathed")
            if socket != "weapon" or not pose:
                raise ValueError(f"{path}.sheathed: expected a weapon stow pose")
            for k, value in pose.items():
                vector(value, path + ".sheathed." + k)
        if socket != "weapon" and "item" in row and (not row["item"] or row["item"] != equipment.get("armorGuid")):
            raise ValueError(f"{path}.item: expected configured armor GUID")
        if type(row.get("replace", False)) is not bool or row.get("replace") and socket not in ("weapon", "skin"):
            raise ValueError(f"{path}.replace: expected weapon or skin")
        for prop in ("position", "rotation"):
            vector(row.get(prop, [0, 0, 0]), path + "." + prop)
    return data


def blender():
    if os.environ.get("PFKIT_BLENDER"):
        return Path(os.environ["PFKIT_BLENDER"])
    if shutil.which("blender"):
        return Path(shutil.which("blender"))
    if os.name == "nt":
        import winreg
        key = r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall"
        for host in (winreg.HKEY_LOCAL_MACHINE, winreg.HKEY_CURRENT_USER):
            try:
                parent = winreg.OpenKey(host, key)
            except OSError:
                continue
            with parent:
                for i in range(winreg.QueryInfoKey(parent)[0]):
                    try:
                        with winreg.OpenKey(parent, winreg.EnumKey(parent, i)) as app:
                            if winreg.QueryValueEx(app, "DisplayName")[0] == "Blender":
                                path = Path(winreg.QueryValueEx(app, "InstallLocation")[0]) / "blender.exe"
                                if path.is_file():
                                    return path
                    except OSError:
                        continue
    raise ValueError("Blender not found. Set PFKIT_BLENDER to the executable.")


def unity():
    if os.environ.get("PFKIT_UNITY"):
        return Path(os.environ["PFKIT_UNITY"])
    hub = Path(os.environ.get("APPDATA", "")) / "UnityHub/editors-v2.json"
    if hub.is_file():
        for editor in json.loads(hub.read_text(encoding="utf-8-sig"))["data"]:
            if editor["version"] == UNITY:
                for location in editor["location"]:
                    if Path(location).is_file():
                        return Path(location)
    raise ValueError(f"Unity {UNITY} not found. Set PFKIT_UNITY to Unity.exe.")


def run_tool(args, log, marker, timeout):
    try:
        result = subprocess.run(args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=timeout,
                                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except subprocess.TimeoutExpired as exc:
        raise ValueError(f"{Path(args[0]).name}: timeout after {timeout}s. See {log}") from exc
    if not log.exists():
        log.write_bytes(result.stdout)
    lines = log.read_text(encoding="utf-8-sig", errors="replace").splitlines()
    if result.returncode or not any(line.startswith(marker) for line in lines):
        errors = [s for s in lines if any(word in s.lower() for word in ("error", "exception", "failed", "pf_"))]
        raise ValueError(f"{Path(args[0]).name} failed, see {log}\n" + "\n".join((errors or lines)[-14:])[-2600:])


def cook(path, project, work, mod, progress):
    root = path.parent
    data = project["content"].get("assets", {"models": {}})
    room = project["content"].get("story", {}).get("room")
    owner = project["owner"].lower()
    checks = REPO_ROOT / "checks"
    unity_script = checks / "unity/CompanionAssets.cs"
    blender_script = checks / "companion_blender.py"
    jobs = dict(owner=owner, models=[], textures=[])
    bundles = [owner + ".models"] if data["models"] else []
    if room:
        bundles.append(owner + "room.scenes")
        jobs["room"] = {k: room[k] for k in ("entry", "size", "blocks", "lights") if k in room}
        jobs["room"]["guid"] = project["guids"]["RoomArea"]
    source_files = files(data)
    for name, desc in data["models"].items():
        jobs["models"].append(dict(id=name, file=desc["source"], skin=desc.get("skin", False),
                                   materials=list(desc.get("materials", {})), scale=desc.get("scale", 1),
                                   needsUV=any("texture" in m for m in desc.get("materials", {}).values())))
    for name, source in data.get("textures", {}).items():
        jobs["textures"].append(dict(id=name, file="tex_" + name + Path(source).suffix.lower()))
    bl, editor = blender() if jobs["models"] else None, unity()
    digest = sha256(json.dumps(jobs, sort_keys=True).encode())
    for file in (Path(__file__), unity_script, blender_script, *(root / s for s in source_files)):
        digest.update(sha256(file.read_bytes()).digest())
    for exe in filter(None, (bl, editor)):
        digest.update(str(exe.stat().st_mtime_ns).encode())
    cache = REPO_ROOT / "artifacts/companion-assets" / owner / digest.hexdigest()
    output = mod / "Bundles"
    output.mkdir(exist_ok=True)
    stamp = cache / "verified.json"
    if stamp.is_file() and os.getenv("PFKIT_RECOOK") != "1":
        verified = json.loads(stamp.read_text(encoding="utf-8"))
        if all((cache / name).is_file() and sha256((cache / name).read_bytes()).hexdigest() == verified.get(name)
               for name in bundles):
            progress("Проверены пакеты Unity по SHA-256")
            for name in bundles:
                shutil.copyfile(cache / name, output / name)
            return
    cache.mkdir(parents=True, exist_ok=True)
    workspace = work / "Unity"
    assets = workspace / "Assets"
    for folder in (assets / "Editor", workspace / "Packages", workspace / "ProjectSettings"):
        folder.mkdir(parents=True)
    (workspace / "import.json").write_text(json.dumps(jobs, ensure_ascii=False), encoding="utf-8")
    modules = {"com.unity.modules." + key: "1.0.0" for key in ("animation", "assetbundle", "jsonserialize", "physics", "imageconversion")}
    (workspace / "Packages/manifest.json").write_text(json.dumps(dict(dependencies=modules)), encoding="ascii")
    (workspace / "ProjectSettings/ProjectVersion.txt").write_text(f"m_EditorVersion: {UNITY}\n", encoding="ascii")
    shutil.copyfile(unity_script, assets / "Editor/CompanionAssets.cs")
    for name in source_files:
        dest = workspace / "Sources" / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(root / name, dest)
    if bl:
        progress("Импорт и проверка геометрии в Blender")
        run_tool([bl, "--background", "--factory-startup", "--disable-autoexec", "--python-exit-code", "1",
                  "--python", blender_script, "--", workspace], cache / (work.name + "-blender.log"), "PF_BLENDER_OK ", 180)
    for row in jobs["textures"]:
        shutil.copyfile(root / data["textures"][row["id"]], assets / row["file"])
    # Assign asset GUIDs before Unity's first import, independently of the scratch path.
    for f in assets.rglob("*"):
        if f.is_file() and not f.name.endswith(".meta"):
            guid = sha256((owner + "/" + f.relative_to(assets).as_posix()).encode()).hexdigest()[:32]
            importer = {".cs": "MonoImporter", ".fbx": "ModelImporter"}.get(f.suffix, "TextureImporter")
            Path(str(f) + ".meta").write_text(f"fileFormatVersion: 2\nguid: {guid}\n{importer}:\n  externalObjects: {{}}\n",
                                             encoding="ascii")
    progress("Сборка и повторная загрузка пакета в Unity " + UNITY)
    log = cache / (work.name + "-unity.log")
    run_tool([editor, "-batchmode", "-nographics", "-quit", "-projectPath", workspace, "-executeMethod",
              "CompanionAssets.Build", "-logFile", log], log, "PF_ASSETS_OK " + UNITY, 300)
    signatures = {}
    for name in bundles:
        file = workspace / "Bundles" / name
        shutil.copyfile(file, output / name)
        shutil.copyfile(file, cache / name)
        signatures[name] = sha256(file.read_bytes()).hexdigest()
    stamp.write_text(json.dumps(signatures), encoding="utf-8")
