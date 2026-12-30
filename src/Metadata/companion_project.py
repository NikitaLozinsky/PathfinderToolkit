"""Portable WotR companion sources. Opening a project never runs authored code."""
import argparse
import json
import shutil
import sys
import zlib
from pathlib import Path
from tempfile import TemporaryDirectory

import companion_scaffold as scaffold
import dialog_builder as dialogs


def check_png(path, field, size):
    error = ValueError(f"{field}: expected intact {size[0]}x{size[1]} PNG")
    if path.stat().st_size > 16 * 1024 * 1024:
        raise error
    data = path.read_bytes()
    if not data.startswith(b"\x89PNG\r\n\x1a\n\0\0\0\rIHDR") or (
            int.from_bytes(data[16:20]), int.from_bytes(data[20:24])) != size:
        raise error
    pos = 8
    pixels = zlib.decompressobj()
    remaining = size[0] * size[1] * 8 + size[1] * 4 + 1
    while pos + 12 <= len(data):
        end = pos + 8 + int.from_bytes(data[pos:pos+4])
        kind = data[pos+4:pos+8]
        if end + 4 > len(data) or zlib.crc32(data[pos+4:end]) != int.from_bytes(data[end:end+4]):
            raise error
        if kind == b"IDAT":
            try:
                remaining -= len(pixels.decompress(data[pos+8:end], remaining))
            except zlib.error as exc:
                raise error from exc
            if remaining <= 0 or pixels.unused_data:
                raise error
        if kind == b"IEND":
            if end == pos + 8 and end + 4 == len(data) and pixels.eof:
                return
            break
        pos = end + 4
    raise error


def map_icons(story):
    return {name: f"story.events.{key}.marker.icon" for key, event in story.get("events", {}).items()
            if (name := event.get("marker", {}).get("icon"))}


def read_project(path: Path, *, index=None, sync=False) -> dict:
    root = path.resolve().parent
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(data, dict) or type(data.get("schema")) is not int or data["schema"] != 1:
        raise ValueError("schema: expected 1")
    if data.get("game") != "WOTR":
        raise ValueError("game: expected WOTR")
    fields = {"spec", "registry", "dialog", "released", "story", "portraits", "portraitSource", "assets", "room"}
    extra = data.keys() - fields - {"schema", "game", "extensions"}
    if extra:
        raise ValueError(f"{sorted(extra)[0]}: unexpected field")
    files = {"manifest": path.resolve()}

    def source(field, name):
        if (not isinstance(name, str) or not name or ":" in name or "\\" in name
                or any(not part or part.endswith((" ", ".")) for part in name.split("/"))):
            raise ValueError(f"{field}: expected relative path")
        try:
            target = (root / name).resolve(strict=True)
        except (OSError, ValueError, RuntimeError) as exc:
            raise ValueError(f"{field}: {exc}") from exc
        if not target.is_relative_to(root) or not target.is_file() or target in files.values():
            raise ValueError(f"{field}: outside project, missing or duplicate file")
        files[field] = target
        return target

    extensions = data.get("extensions", [])
    if not isinstance(extensions, list):
        raise ValueError("extensions: expected array")
    for i, name in enumerate(extensions):
        source(f"extensions[{i}]", name)
    if "story" in data:
        source("story", data["story"])
    if "room" in data:
        if not {"story", "spec", "dialog", "registry"} <= data.keys():
            raise ValueError("room: requires a portable story project")
        source("room", data["room"])
    if "portraitSource" in data:
        source("portraitSource", data["portraitSource"])
    if "portraits" in data:
        dimensions = {"Small": (185, 242), "Medium": (330, 432), "Fulllength": (692, 1024)}
        if not isinstance(data["portraits"], dict) or data["portraits"].keys() != dimensions.keys():
            raise ValueError("portraits: expected Small, Medium, Fulllength")
        for k, size in dimensions.items():
            check_png(source("portraits." + k, data["portraits"][k]), "portraits." + k, size)

    dialog = None
    if "released" in data:
        source("released", data["released"])
    if "spec" in data:
        try:
            spec = json.loads(source("spec", data["spec"]).read_text(encoding="utf-8-sig"))
            if not isinstance(spec, dict) or type(spec.get("schema")) is not int:
                raise ValueError("schema: expected 1")
            ids, errors = scaffold.validate_spec(spec, scaffold.REPO_ROOT, index)
        except (AttributeError, TypeError, ValueError, OSError) as exc:
            raise ValueError(f"spec: {exc}") from exc
        seen = set()
        for key, guid in ids.items():
            if guid in seen or guid == "0" * 32:
                raise ValueError(f"spec.guids.{key}: duplicate or empty GUID")
            seen.add(guid)
        if errors:
            raise ValueError("spec: " + ", ".join(errors))
        owner = spec["id"]
    if "assets" in data:
        if "spec" not in data:
            raise ValueError("assets: requires a character spec")
        import companion_assets
        assets = companion_assets.validate(data, source, spec.get("equipment", {}))
    if "spec" not in data or "registry" in data or "dialog" in data:
        registry = source("registry", data.get("registry"))
        source_dialog = source("dialog", data.get("dialog"))
        if sync:
            if "spec" not in data:
                raise ValueError("sync: expected author project with character spec")
            return sync_registry(path, registry, source_dialog, data, owner, index)
        try:
            dialog, _, errors = dialogs.validate_and_compile(source_dialog, registry, root, verify_index=index)
        except (AttributeError, TypeError, KeyError, ValueError) as exc:
            raise ValueError(f"dialog/registry: {exc}") from exc
        if errors:
            raise ValueError("dialog/registry: " + json.dumps(errors, ensure_ascii=False))
        objects = json.loads(registry.read_text(encoding="utf-8-sig"))["objects"]
        registered = {row["key"]: row["guid"] for row in objects}
        if "spec" in data:
            if owner != dialog["owner"] or dialog["prefix"] != spec.get("prefix", owner + "."):
                raise ValueError("dialog: owner or prefix differs from spec")
            for key, guid in ids.items():
                if registered.get(key) != guid or any(r["key"] == key and r["retired"] for r in objects):
                    raise ValueError(f"registry: spec identity mismatch for {key}")
        owner, ids = dialog["owner"], registered
    result = {"manifest": data, "owner": owner, "guids": ids, "dialog": dialog}
    if "spec" in data and dialog:
        import companion_content as content
        result["version"] = spec["version"]
        result["content"] = content.validate(root, data, spec, ids, dialog, index)
        for name, field in map_icons(result["content"]["story"]).items():
            check_png(source(field, name), field, (128, 128))
        if "assets" in data:
            result["content"]["assets"] = assets
        if "room" in data:
            import companion_room
            companion_room.layout(result["content"], dialog, index)
        if "released" in data:
            previous = json.loads(files["released"].read_text(encoding="utf-8-sig"))
            compatibility(result, previous, objects)
    return result


def contract(project):
    import companion_story
    story = project["content"]["story"]
    kinds = {key: "character" for key in (*scaffold.REQUIRED_KEYS, "Biography", "CustomPortrait")}
    kinds.update({row["key"]: row["kind"] for row in project["dialog"]["nodes"]})
    kinds["TalkAbility"] = "ability"
    kinds.update(companion_story.declarations(story))
    stages = {flag: {key: stage["value"] for key, stage in group.items()}
              for flag, group in story.get("stages", {}).items()}
    return {"kinds": kinds, "stages": stages}


def compatibility(project, previous, objects):
    if previous["schema"] != 1 or previous["owner"] != project["owner"]:
        raise ValueError("released: wrong registry owner or schema")
    current = {row["key"]: row for row in objects}
    layout = contract(project)
    for old in previous["objects"]:
        key = old["key"]
        now = current.get(key)
        if not now or now["guid"] != old["guid"] or now["retired"] != old["retired"]:
            raise ValueError(f"released.{key}: missing or changed GUID or retirement state")
        if old["retired"]:
            continue
        if key not in layout["kinds"] or previous.get("kinds", {}).get(key, layout["kinds"][key]) != layout["kinds"][key]:
            raise ValueError(f"released.{key}: keep a compatible blueprint for existing saves")
    for flag, group in previous.get("stages", {}).items():
        for name, value in group.items():
            if layout["stages"].get(flag, {}).get(name) != value:
                raise ValueError(f"released.{flag}.{name}: preserve saved value {value}")


def freeze(path, index):
    project = read_project(path, index=index)
    data = project["manifest"]
    if "released" not in data or "content" not in project:
        raise ValueError("freeze requires an editable project and released registry")
    target = path.parent / data["released"]
    before = target.read_bytes()
    spec = json.loads((path.parent / data["spec"]).read_text(encoding="utf-8-sig"))
    registry = json.loads((path.parent / data["registry"]).read_text(encoding="utf-8-sig"))
    registry.update(release=spec["version"], **contract(project))
    compatibility(project, registry, registry["objects"])
    with TemporaryDirectory(dir=target.parent) as tmp:
        stage = Path(tmp) / target.name
        stage.write_text(json.dumps(registry, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
        if target.read_bytes() != before:
            raise ValueError("released registry changed externally")
        stage.replace(target)
    return target


def sources(data):
    return [data[k] for k in ("spec", "registry", "dialog", "released", "story", "assets", "room") if k in data] + data.get("extensions", [])


def sync_registry(path, registry, source_dialog, data, owner, index):
    import companion_content as content
    raw = registry.read_bytes()
    reg = json.loads(raw.decode("utf-8-sig"))
    graph = json.loads(source_dialog.read_text(encoding="utf-8-sig"))
    known = {r["key"] for r in reg["objects"]}
    keys = [n["key"] for n in graph["nodes"]] + content.keys(path.parent, data)
    for key in keys:
        if key not in known:
            if not dialogs.KEY_PATTERN.fullmatch(key):
                raise ValueError(f"invalid registry key {key!r}")
            reg["objects"].append(dict(key=key, guid=scaffold.deterministic_guid(owner, key),
                                       names=[owner + "_" + key], retired=False))
            known.add(key)
    with TemporaryDirectory(dir=path.parent) as tmp:
        candidate = copy_sources(path, Path(tmp), data)
        stage = candidate.parent / data["registry"]
        stage.write_text(json.dumps(reg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
        project = read_project(candidate, index=index)
        if registry.read_bytes() != raw:
            raise ValueError("registry changed externally")
        stage.replace(registry)
    return project


def copy_project(path, destination):
    project = read_project(path)
    return copy_sources(path, destination, project["manifest"])


def copy_sources(path, destination, data):
    art = [data["portraitSource"]] if "portraitSource" in data else []
    if "story" in data:
        art.extend(map_icons(json.loads((path.parent / data["story"]).read_text(encoding="utf-8-sig"))))
    if "assets" in data:
        import companion_assets
        art += companion_assets.files(json.loads((path.parent / data["assets"]).read_text(encoding="utf-8-sig")))
    for name in [path.name, *sources(data), *data.get("portraits", {}).values(), *art]:
        target = destination / name
        if not target.resolve().is_relative_to(destination.resolve()) or not (path.parent / name).resolve().is_relative_to(path.parent.resolve()):
            raise ValueError(f"outside project: {name}")
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("xb") as stream:
            with (path.parent / name).open("rb") as src:
                shutil.copyfileobj(src, stream)
    return destination / path.name


def create(destination: Path, owner: str = "", *, copy_from=None) -> Path:
    if destination.exists():
        raise ValueError(f"Destination already exists: {destination}")
    if not copy_from and not scaffold.ID_RE.fullmatch(owner):
        raise ValueError("id: expected 3–49 letters, digits or underscores, starting with a Latin letter, no Windows device names")
    destination.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=destination.parent) as folder:
        root = Path(folder) / "project"
        root.mkdir()
        if copy_from:
            path = copy_project(copy_from, root)
        else:
            spec = json.loads((scaffold.REPO_ROOT / "recipes/companion-scout.spec.json").read_text(encoding="utf-8"))
            spec.update(id=owner, displayName=owner, prefix=owner + ".")
            spec.pop("guids", None)
            spec["identity"]["name"] = {"ru": owner, "en": owner}
            spec["meeting"]["position"] = [118.7, 39.81, 153.57]
            ids, errors = scaffold.validate_spec(spec, scaffold.REPO_ROOT, None)
            if errors:
                raise ValueError(", ".join(errors))
            import companion_content as content
            manifest = dict(schema=1, game="WOTR", spec="character.json", registry="blueprint-ids.json",
                            released="blueprint-ids.released.json", dialog="dialogs/recruitment.dialog.json",
                            story="story.json", extensions=["authored/CustomHooks.cs"])
            graph, story = content.initial(spec)
            path = root / (owner + ".companion.json")
            files = {
                manifest["spec"]: json.dumps(spec, ensure_ascii=False, indent=2) + "\n",
                manifest["registry"]: scaffold.render_registry(owner, spec["version"], ids),
                manifest["released"]: scaffold.render_released(owner),
                manifest["dialog"]: json.dumps(graph, ensure_ascii=False, indent=2) + "\n",
                manifest["story"]: json.dumps(story, ensure_ascii=False, indent=2) + "\n",
                manifest["extensions"][0]: scaffold.render_authored_hooks(spec),
                path.name: json.dumps(manifest, indent=2) + "\n",
            }
            for name, content in files.items():
                (root / name).parent.mkdir(exist_ok=True)
                (root / name).write_text(content, encoding="utf-8", newline="\n")
        read_project(path, sync=not copy_from)
        root.rename(destination)
    return destination / path.name


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path, help="manifest to inspect or new project directory")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--new", metavar="ID")
    mode.add_argument("--copy", type=Path, metavar="SOURCE_MANIFEST")
    mode.add_argument("--sync", action="store_true", help="Append stable IDs for new dialogue and story nodes")
    mode.add_argument("--freeze", action="store_true", help="Record verified GUIDs, blueprint types and stage values for updates")
    mode.add_argument("--check", action="store_true", help="Validate against installed WotR data")
    mode.add_argument("--looks", nargs="?", const="", metavar="UNIT", help="Unit models by name or GUID, player voices and dialogue animations")
    mode.add_argument("--preview", action="store_true", help="Resolve character fields and WotR prerequisites")
    mode.add_argument("--explain", type=Path, metavar="PLAYER_LOG", help="Join observed conditions to author rules")
    mode.add_argument("--dossier", nargs="+", metavar="SAVE_ID", help="Inspect or compare two verified WotR copies")
    mode.add_argument("--routes", action="store_true", help="Check dialogue paths, contradictions, exits and reward sources")
    mode.add_argument("--simulate", metavar="SAVE_ID|new", help="Forecast personal dialogue from a verified copy or new hire")
    parser.add_argument("--choices", nargs="+", help="Follow answer keys separated by spaces or commas, reopening CampDialog after an exit")
    parser.add_argument("--max-states", type=int)
    parser.add_argument("--max-depth", type=int)
    mode.add_argument("--anchors", metavar="TEXT_OR_GUID", help="Find dialogs by name, RU/EN text, cue or answer. A dialog GUID lists insertion points")
    mode.add_argument("--build", type=Path, metavar="DESTINATION", help="Build a standalone UMM archive")
    mode.add_argument("--audit", type=Path, metavar="UMM_FOLDER", help="Check a built package with modcheck")
    args = parser.parse_args()
    if not args.simulate and any(v is not None for v in (args.choices, args.max_states, args.max_depth)):
        parser.error("--choices, --max-states and --max-depth require --simulate")
    if args.choices is not None:
        args.choices = " ".join(args.choices).replace(",", " ").split()
        if not args.choices:
            parser.error("--choices needs at least one answer key")
    if args.new is not None or args.copy:
        print(create(args.project, args.new, copy_from=args.copy))
    elif args.freeze:
        print(freeze(args.project, scaffold.REPO_ROOT / "artifacts/blueprints/WOTR.sqlite"))
    elif args.anchors is not None:
        import companion_story
        result = companion_story.find_anchors(scaffold.REPO_ROOT / "artifacts/blueprints/WOTR.sqlite", args.anchors)
        print(json.dumps(result, ensure_ascii=False, indent=2))
    elif args.audit:
        import companion_build
        sys.exit(companion_build.audit(args.project, args.audit))
    elif args.build:
        import companion_build
        print(json.dumps(companion_build.build(args.project, args.build), ensure_ascii=False, indent=2))
    else:
        index = scaffold.REPO_ROOT / "artifacts/blueprints/WOTR.sqlite" if args.check or args.preview or args.looks is not None else None
        if index and not index.is_file():
            raise ValueError(f"Build the WOTR blueprint index first: {index}")
        if args.looks is not None:
            import companion_content
            project = read_project(args.project)
            if "content" not in project:
                raise ValueError("--looks requires a portable companion project")
            print(json.dumps(companion_content.looks(project, index, args.looks), ensure_ascii=False, indent=2))
            return
        result = read_project(args.project, index=index, sync=args.sync)
        if args.simulate:
            import companion_simulation
            options = {k: v for k, v in vars(args).items() if k in ("choices", "max_states", "max_depth") and v is not None}
            report = companion_simulation.simulate(result, args.simulate, **options)
            print(json.dumps(report, ensure_ascii=False, indent=2))
            return sys.exit(1 if report["status"] in ("stopped", "limited") else 0)
        if args.routes:
            import companion_routes
            report = companion_routes.graph(result)
            print(json.dumps(report, ensure_ascii=False, indent=2))
            return sys.exit(1 if report["errors"] else 0)
        if args.dossier:
            import companion_state
            result = companion_state.dossier(result, args.dossier)
        if args.preview:
            import companion_content
            result = companion_content.preview(args.project, result, index)
        if args.explain:
            import companion_content
            result = companion_content.explain(result, args.explain)
        print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, RuntimeError, KeyError, TypeError, AttributeError) as exc:
        sys.exit(str(exc))
