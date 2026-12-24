"""Read-only sample of blueprint references and Unity package metadata."""
import json
import os
from pathlib import Path
import re

GUID = re.compile(r"^[0-9a-fA-F]{32}$")


def references(value, path=""):
    if isinstance(value, dict):
        if isinstance(value.get("guid"), str) and GUID.fullmatch(value["guid"]):
            yield {"field": path, "guid": value["guid"], "fileID": value.get("fileid")}
        if isinstance(value.get("AssetId"), str) and GUID.fullmatch(value["AssetId"]):
            yield {"field": path, "assetId": value["AssetId"]}
        for k, v in value.items():
            yield from references(v, f"{path}.{k}" if path else k)
    elif isinstance(value, list):
        for i, v in enumerate(value):
            yield from references(v, f"{path}[{i}]")


def manifest(path):
    section = ""
    assets, dependencies = [], []
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        if line and not line.startswith(("-", " ")):
            section = line.rstrip(":")
        if line.startswith("- "):
            if section == "Assets":
                assets.append(line[2:])
            elif section == "Dependencies":
                dependencies.append(line[2:])
    return assets, dependencies


def main():
    w = Path(os.environ["WOTR_PATH"])
    k = Path(os.environ["KM_PATH"])
    wb = w / "Bundles"
    kb = k / "Kingmaker_Data/StreamingAssets/Bundles"
    blue = Path(os.environ["WOTR_BLUEPRINTS"])
    report = {"versions": {}, "wotr": {}, "kingmaker": {}}
    for name, root, data in [("WotR", w, "Wrath_Data"), ("Kingmaker", k, "Kingmaker_Data")]:
        report["versions"][name] = (root / data / "StreamingAssets/Version.info").read_text(encoding="utf-8-sig").strip()
    for name in ("CorpseInteractionBlueprint.jbp", "FlyTest.jbp"):
        obj = json.loads((blue / name).read_text(encoding="utf-8-sig"))
        refs = list(references(obj["Data"]))
        for ref in refs:
            guid = ref.get("guid", ref.get("assetId"))
            ref["filenameCandidates"] = [p.name for p in wb.glob(guid + ".*")]
            ref["resolution"] = "unresolved"
        report["wotr"][name] = refs
    for ext in ("unit", "fx", "animations", "worldtex"):
        p = next(wb.glob("*." + ext))
        with p.open("rb") as f:
            header = f.read(8)
        report["wotr"][ext] = {"package": p.name, "signature": header.rstrip(b"\0").decode("ascii")}
    # Manifest names are authoritative for listed paths, not object GUIDs.
    names = {}
    for p in kb.glob("*.manifest"):
        assets, deps = manifest(p)
        for asset in assets:
            names.setdefault(Path(asset).name.lower(), []).append((p.name[:-9], asset, deps))
    duplicates = [(n, a) for n, a in sorted(names.items()) if len(a) > 1]
    sample = next((v[0] for v in names.values() if v), None)
    report["kingmaker"]["manifestTrace"] = sample
    report["kingmaker"]["ambiguousBasename"] = duplicates[0] if duplicates else None
    report["kingmaker"]["manifestNames"] = len(names)
    p = Path(os.environ["KM_BLUEPRINTS"])
    for d, _, files in os.walk(p):
        for name in files:
            if name.startswith("Fireball.") and name.endswith(".json"):
                obj = json.loads((Path(d) / name).read_text(encoding="utf-8-sig"))
                report["kingmaker"]["Fireball"] = {key: obj.get(key) for key in ("m_Icon", "Animation", "ResourceAssetIds")}
                traces = []
                for guid in obj.get("ResourceAssetIds", []):
                    package = kb / ("resource_" + guid)
                    mf = package.with_name(package.name + ".manifest")
                    paths, deps = manifest(mf) if mf.is_file() else ([], [])
                    with package.open("rb") as stream:
                        signature = stream.read(8).rstrip(b"\0").decode("ascii")
                    traces.append({"guid": guid, "package": package.name, "assets": paths,
                                   "dependencies": deps, "signature": signature})
                report["kingmaker"]["fireballTraces"] = traces
                for key, root, data in [("WotR", w, "Wrath_Data"), ("Kingmaker", k, "Kingmaker_Data")]:
                    audio = root / data / "StreamingAssets/Audio/GeneratedSoundBanks"
                    report.setdefault("audio", {})[key] = sorted(str(f.relative_to(audio)) for f in audio.rglob("*.bnk"))[:3]
                print(json.dumps(report, ensure_ascii=True, indent=2))
                return
    raise FileNotFoundError("Fireball blueprint not found")


if __name__ == "__main__":
    main()
