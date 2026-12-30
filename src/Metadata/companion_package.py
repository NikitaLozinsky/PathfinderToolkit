"""Install a locally built UMM ZIP. Updates and removal preserve the previous directory."""
import argparse
from contextlib import nullcontext
from hashlib import file_digest, sha256
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from uuid import uuid4
from zipfile import ZipFile, BadZipFile

from companion_scaffold import GUID_RE, ID_RE
from patch_map import parse_lenient_json


def read_layout(raw, owner, version):
    layout = json.loads(raw)
    if (not isinstance(layout, dict) or layout.get("schema") != 1 or layout.get("id") != owner or
            layout.get("version") != version or not isinstance(layout.get("prefix"), str) or not layout["prefix"]
            or not all(isinstance(layout.get(key), dict) for key in ("guids", "kinds", "stages"))):
        raise ValueError(f"{owner}: invalid Compatibility.json")
    ids = layout["guids"]
    if ("Companion" not in ids or ids.keys() != layout["kinds"].keys() or
            not all(isinstance(v, str) and GUID_RE.fullmatch(v) for v in ids.values()) or
            len(set(ids.values())) != len(ids)):
        raise ValueError(f"{owner}: incompatible blueprint registry")
    for name, stages in layout["stages"].items():
        if (layout["kinds"].get(name) != "flag" or not isinstance(stages, dict) or
                not all(type(v) is int for v in stages.values()) or len(set(stages.values())) != len(stages)):
            raise ValueError(f"{owner}: invalid stages for {name}")
    return layout


def check_update(old, new):
    if old["id"] != new["id"]:
        raise ValueError("Previous package has a different ID")
    before, after = old["layout"], new["layout"]
    if not before:
        return  # Earlier packages carry no save schema. Check their released registry in the project.
    if not after or before["prefix"] != after["prefix"]:
        raise ValueError("Missing progress schema or changed localization prefix")
    for section in ("guids", "kinds"):
        for key, value in before[section].items():
            if after[section].get(key) != value:
                raise ValueError(f"Incompatible update: {section}.{key} was {value}")
    for flag, stages in before["stages"].items():
        for key, value in stages.items():
            if after["stages"].get(flag, {}).get(key) != value:
                raise ValueError(f"Incompatible update: {flag}.{key} was {value}")


def check_folder(path):
    if not path.is_dir() or any(x.is_symlink() or x.is_junction() for x in (path, *path.parents)):
        raise ValueError(f"Missing or linked folder: {path}")


def unpack(archive, stage=None):
    hashes = {}
    with ZipFile(archive) as z:
        paths = z.namelist()
        if not paths or sum(i.file_size for i in z.infolist()) > 2**31:
            raise ValueError("Empty archive or larger than 2 GiB")
        owner = paths[0].split("/")[0]
        if not ID_RE.fullmatch(owner) or len(set(p.lower() for p in paths)) != len(paths):
            raise ValueError("Invalid UMM folder or duplicate entry")
        if f"{owner}/Info.json" not in paths or f"{owner}/{owner}.dll" not in paths:
            raise ValueError("Missing Info.json or companion DLL")
        for name in paths:
            folder, _, file = name.partition("/")
            if folder != owner or not (
                file in ("Info.json", owner + ".dll", "Compatibility.json", "INSTALL.txt")
                or re.fullmatch(r"Portraits/(Small|Medium|Fulllength)\.png", file)
                or re.fullmatch(r"MapIcons/pin-[A-Za-z_][A-Za-z0-9_]*\.png", file)
                or re.fullmatch(r"Bundles/[a-zA-Z0-9_][a-zA-Z0-9_.-]{0,120}", file)
            ) or file.endswith(".") or os.path.isreserved(file):
                raise ValueError(f"Unsupported package entry: {name}")
            if file in ("Info.json", "Compatibility.json") and z.getinfo(name).file_size > (
                    65536 if file == "Info.json" else 2**22):
                raise ValueError(f"Unexpected {file} size")
            digest = sha256()
            if stage:
                (stage / file).parent.mkdir(exist_ok=True)
            with z.open(name) as src, ((stage / file).open("xb") if stage else nullcontext()) as out:
                for block in iter(lambda: src.read(2**20), b""):
                    digest.update(block)
                    if out:
                        out.write(block)
            hashes[file] = digest.hexdigest()
        info = json.loads(z.read(f"{owner}/Info.json"))
        if (not isinstance(info, dict) or not isinstance(info.get("Version"), str) or not info["Version"].strip()
                or info.get("Id") != owner or info.get("AssemblyName") != owner + ".dll"
                or info.get("EntryMethod") != owner + ".Entry.Load"):
            raise ValueError("Info.json does not identify this companion")
        layout = read_layout(z.read(f"{owner}/Compatibility.json"), owner, info["Version"]) if "Compatibility.json" in hashes else None
        if layout and "files" in layout:
            expected = layout["files"]
            if not isinstance(expected, dict) or "Compatibility.json" in expected:
                raise ValueError(f"{owner}: invalid file list")
            for file in sorted((hashes.keys() | expected.keys()) - {"Compatibility.json"}):
                if file not in hashes or hashes[file] != expected.get(file):
                    raise ValueError(f"{owner}: missing, changed or unexpected file {file}")
    return dict(id=owner, version=info["Version"], files=hashes, layout=layout)


def verify_installed(target, previous):
    check_folder(target)
    if previous["id"] != target.name:
        raise ValueError("Previous package has a different ID")
    actual = {}
    for item in target.rglob("*"):
        if item.is_symlink() or item.is_junction():
            raise ValueError(f"Unexpected link {item}")
        path = item.relative_to(target).as_posix()
        if item.is_dir() or re.fullmatch(re.escape(target.name) + r"\.dll\.\d+\.cache(?:\.pdb)?", path):
            continue
        with item.open("rb") as stream:
            actual[path] = file_digest(stream, "sha256").hexdigest()
    if actual != previous["files"]:
        raise ValueError("Installed files differ from the expected version. Preserved without changes.")


def apply(root, action, archive, previous=None):
    if action not in ("install", "update", "remove") or (action == "update") != bool(previous):
        raise ValueError("Provide --previous OLD_ZIP only for update")
    check_folder(root / "Mods")
    with TemporaryDirectory(dir=root, prefix=".pfkit-") as tmp:
        stage = Path(tmp) / "install"
        stage.mkdir()
        data = unpack(archive, stage if action != "remove" else None)
        target = root / "Mods" / data["id"]
        for info in (root / "Mods").glob("*/Info.json"):
            if info.parent == target or action == "remove":
                continue
            raw_info = parse_lenient_json(info)
            if not isinstance(raw_info, dict):
                raise ValueError(f"Invalid UMM metadata at {info}")
            # UMM also reads lower-case id/version in third-party manifests.
            installed = {key.lower(): value for key, value in raw_info.items()}
            if str(installed.get("id")).casefold() == data["id"].casefold():
                raise ValueError(f"Conflicting UMM identity at {info}")
            other = info.parent / "Compatibility.json"
            if data["layout"] and other.is_file():
                raw = json.loads(other.read_bytes())
                if isinstance(raw, dict) and "guids" in raw and "stages" in raw:
                    layout = read_layout(other.read_bytes(), installed["id"], installed["version"])
                    collisions = set(data["layout"]["guids"].values()) & set(layout["guids"].values())
                    if collisions:
                        raise ValueError(f"GUID collision with {installed['id']}: {', '.join(sorted(collisions))}")
                    if data["layout"]["prefix"] == layout["prefix"]:
                        raise ValueError(f"Localization prefix collision with {installed['id']}: {layout['prefix']}")
        backup = None
        if action == "install":
            if os.path.lexists(target):
                raise FileExistsError(target)
        else:
            prior = data if action == "remove" else unpack(previous)
            verify_installed(target, prior)
            if action == "update":
                check_update(prior, data)
            backup = root / ".pfkit-backups" / (data["id"] + "-" + uuid4().hex)
            backup.parent.mkdir(exist_ok=True)
            check_folder(backup.parent)
            target.rename(backup)
        if action != "remove":
            try:
                stage.rename(target)
            except OSError:
                if backup and not os.path.lexists(target):
                    backup.rename(target)
                raise
        return dict(action=action, id=data["id"], path=str(target), backup=str(backup) if backup else None)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("verify", "install", "update", "remove"))
    parser.add_argument("archive", type=Path)
    parser.add_argument("--previous", type=Path)
    args = parser.parse_args()
    try:
        if args.action == "verify":
            result = unpack(args.archive)
        else:
            root = Path(os.environ["WOTR_PATH"]).absolute()
            if not (root / "Wrath.exe").is_file():
                raise ValueError("Invalid WOTR_PATH")
            if b"wrath.exe" in subprocess.check_output(
                    ["tasklist.exe", "/FI", "IMAGENAME eq Wrath.exe", "/NH"]).lower():
                raise ValueError("Close WotR before changing mods")
            result = apply(root, args.action, args.archive, args.previous)
        print(json.dumps(result, indent=2))
    except (ValueError, TypeError, KeyError, OSError, BadZipFile, subprocess.SubprocessError) as ex:
        sys.exit(str(ex))
