"""Offline UMM project + unpacked package check. Never load the mod."""
import argparse
from contextlib import closing
import hashlib
import json
from pathlib import Path
import re
import sqlite3
import subprocess
import sys

import api
import blueprints as bp


def read(path):
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except ValueError as exc:
        raise OSError(22, str(exc), str(path)) from exc


def version(text):
    if not re.fullmatch(r"\d+(?:\.\d+){0,3}", text):
        raise ValueError(f"Unsupported version {text}")
    return tuple(map(int, text.split("."))) + (0,) * (3 - text.count("."))


def normalized(data):
    # dnlib displays named method parameters in definitions and !!0 etc. in references.
    signature = data["signature"]
    for i, arg in enumerate(data.get("generics", [])):
        signature = re.sub(r"(?<![\w.])" + re.escape(arg["name"]) + r"\b", f"!!{i}", signature)
    return signature


def check_api(game, db, dll, report, issue):
    files = {p.name: p for p in api.managed(game).glob("*.dll")}
    assemblies = {}
    valid = db.execute("select game from snapshot").fetchall() == [(game,)]
    for identity, file, digest in db.execute("select * from assemblies"):
        assemblies[identity.split(",")[0]] = identity
        path = files.pop(file, None)
        if not path or hashlib.sha256(path.read_bytes()).hexdigest().upper() != digest.upper():
            valid = False
        if file == "Assembly-CSharp.dll":
            report["gameAssembly"] = digest
    if not valid or files or "gameAssembly" not in report or db.execute("pragma user_version").fetchone() != (1,):
        issue("API_INDEX_INCOMPLETE", api.database(game), "assemblies", review=True)
        return
    refs = json.loads(subprocess.check_output(["dotnet", api.READER, "--references", dll]))
    owners = set()
    checked = 0
    for ref in refs:
        name = ref["assembly"]
        if name not in assemblies:
            if name and name.startswith(("Assembly-CSharp", "Owlcat.", "Kingmaker.", "UnityEngine")):
                issue("API_ASSEMBLY_UNKNOWN", dll, ref["token"], name, True)
            continue
        if name in ("mscorlib", "netstandard", "System") or name.startswith("System."):
            continue
        if name not in owners:
            owners.add(name)
            if not db.execute("select 1 from members where assembly=?", (assemblies[name],)).fetchone():
                issue("API_INDEX_INCOMPLETE", api.database(game), "members", name, True)
        checked += 1
        rows = db.execute("select data from members where assembly=? and owner=? and name=?",
                          (assemblies[name], ref["owner"], ref["name"]))
        if not any(normalized(json.loads(row[0])) == ref["signature"] for row in rows):
            uncertain = "<" in ref["owner"]
            issue("API_UNRESOLVED" if uncertain else "API_SIGNATURE", dll, ref["token"],
                  ref["signature"], uncertain)
    report["checkedMembers"] = checked


def check(args, report):
    game, project, package = args.game, args.project, args.package
    def issue(code, path, field, value="", review=False):
        report["issues"].append(dict(code=code, path=str(path), field=field, value=value,
                                     severity="review" if review else "error"))

    manifest = package / "Info.json"
    info = read(manifest)
    source = read(project / "Info.json")
    for key in ("Id", "Version", "AssemblyName", "Requirements"):
        if source.get(key) != info.get(key):
            issue("PACKAGE_MISMATCH", manifest, key)
    report["mod"] = [info["Id"], info["Version"]]
    installed = {}
    for path in args.dependency:
        dep = read(path)
        if dep["Id"] in installed:
            issue("AMBIGUOUS_DEPENDENCY", path, "Id", dep["Id"], True)
        installed[dep["Id"]] = dep["Version"]
    for i, requirement in enumerate(info.get("Requirements", [])):
        mod, minimum = re.fullmatch(r"(.+?)(?:-(\d+(?:\.\d+){1,3}))?", requirement).groups()
        field = f"Requirements[{i}]"
        if mod not in installed:
            issue("DEPENDENCY_MISSING", manifest, field, mod)
        elif minimum and version(installed[mod]) < version(minimum):
            issue("DEPENDENCY_VERSION", manifest, field, [requirement, installed[mod]])

    meta = bp.status(game, args.verify)
    report["blueprints"] = meta
    index = bp.CACHE / (game + ".sqlite")
    if meta["state"] not in ("current", "unchecked"):
        issue("INDEX_" + meta["state"].upper(), index, "metadata", review=True)
        return
    with closing(sqlite3.connect(index.as_uri() + "?mode=ro", uri=True)) as db:
        count = db.execute("select count(*) from objects").fetchone()[0]
        partial = (meta["partial"] or not count or count != meta["counts"]["parsed"]
                   or meta["counts"]["found"] != count or meta["ambiguous_guids"])
        if partial:
            issue("INDEX_INCOMPLETE", index, "metadata.counts", review=True)
        check_objects(args, db, info, partial, meta["localization"], issue)

    assembly = info["AssemblyName"]
    if Path(assembly).name != assembly or not assembly.lower().endswith(".dll"):
        issue("INVALID_ASSEMBLY", manifest, "AssemblyName")
        return
    dll = package / assembly
    if not dll.is_file():
        issue("DLL_MISSING", manifest, "AssemblyName", assembly)
        return
    if not api.database(game).is_file():
        issue("API_INDEX_MISSING", api.database(game), "assemblies", review=True)
        return
    with closing(sqlite3.connect(api.database(game).as_uri() + "?mode=ro", uri=True)) as db:
        check_api(game, db, dll, report, issue)


def check_objects(args, db, info, partial, localized, issue):
    def exists(guid):
        return db.execute("select 1 from objects where guid=?", (guid,)).fetchone()

    current = args.project / "blueprint-ids.json"
    previous = args.previous or args.project / "blueprint-ids.released.json"
    ids, runtime, declared = {}, set(), set()
    for guid in args.runtime:
        if not bp.GUID.fullmatch(guid):
            issue("GUID_INVALID", "command", "--runtime", guid)
        runtime.add(guid.lower())
    retired = set()
    for path in (current, previous):
        if not path.exists() and not (path == previous and args.previous):
            continue
        registry = read(path)
        if registry["schema"] != 1:
            issue("REGISTRY_INVALID", path, "schema")
        if registry["owner"] != info["Id"]:
            issue("REGISTRY_INVALID", path, "owner")
        seen = set()
        for i, item in enumerate(registry["objects"]):
            field = f"objects[{i}]"
            key, guid = item["key"], item["guid"].lower()
            if key in seen:
                issue("KEY_DUPLICATE", path, field + ".key", key)
            seen.add(key)
            if path == previous:
                if key not in ids:
                    issue("RELEASED_MISSING", path, field + ".key", key)
                elif ids[key]["guid"] != item["guid"]:
                    issue("RELEASED_CHANGED", current, f"objects[{ids[key]['index']}].guid", key)
                elif item["retired"] and not ids[key]["retired"]:
                    issue("RETIRED_REUSED", current, f"objects[{ids[key]['index']}].retired", key)
                continue
            ids[key] = dict(item, index=i)
            if not bp.GUID.fullmatch(guid) or guid == "0"*32:
                issue("GUID_INVALID", path, field + ".guid", guid)
            elif guid in declared or exists(guid):
                issue("GUID_DUPLICATE", path, field + ".guid", guid)
            declared.add(guid)
            if item["retired"]:
                retired.add(guid)
            else:
                runtime.add(guid)

    docs, created, matched = [], set(), set()
    root = args.package
    ext = ".jbp" if args.game == "WOTR" else ".json"
    # Compare source assets without walking bin/obj or counting copies twice.
    source_dir = args.project / "Blueprints"
    if source_dir.is_dir() and args.project.resolve() != root.resolve():
        for path, skip in bp.files(source_dir, ext):
            rel = path.relative_to(args.project)
            if skip:
                issue("LINK_SKIPPED", path, "", review=True)
            elif not (root / rel).is_file():
                issue("PACKAGE_ASSET_MISSING", path, "path", str(rel))
            elif read(path) != read(root / rel):
                issue("PACKAGE_ASSET_CHANGED", path, "content", str(rel))
    for path, skip in bp.files(root, ext):
        if skip:
            issue("LINK_SKIPPED", path, "", review=True)
            continue
        if args.game == "KM" and "Blueprints" not in path.relative_to(root).parts[:-1]:
            continue
        row = bp.decode(args.game, path, read(path))
        field = "AssetId" if args.game == "WOTR" else "m_AssetGuid"
        if not row or row[0] == "0"*32:
            issue("BLUEPRINT_INVALID", path, field)
            continue
        guid, _, _, data = row
        if path.relative_to(root).as_posix() in args.modify:
            matched.add(path.relative_to(root).as_posix())
            docs.append((path, field, guid, data))
        else:
            if guid in retired:
                issue("RETIRED_REUSED", path, field, guid)
            elif guid in created or exists(guid):
                issue("GUID_DUPLICATE", path, field, guid)
            created.add(guid)
            docs.append((path, field, None, data))
    for missing in sorted(set(args.modify) - matched):
        issue("MODIFICATION_MISSING", root, "--modify", missing)
    translations = {}
    for path in args.locale:
        values = read(path)
        translations.update(values.get("strings", values))

    def target(path, field, guid):
        if guid in created or exists(guid):
            return
        if guid in runtime:
            issue("RUNTIME_TARGET", path, field, guid, True)
        else:
            issue("TARGET_UNKNOWN" if partial else "TARGET_MISSING", path, field, guid, bool(partial))

    def translation(path, field, value):
        if value not in translations:
            found = db.execute(
                "select 1 from strings where key=? and (trim(ru)<>'' or trim(en)<>'' or trim(embedded)<>'')",
                (value,)).fetchone()
            if found:
                return
        elif isinstance(translations[value], str) and translations[value].strip():
            return
        unknown = value not in translations and (partial or not localized)
        issue("LOCALE_UNKNOWN" if unknown else "LOCALE_MISSING", path, field, value, bool(unknown))

    def walk(path, field, value):
        if isinstance(value, dict):
            for k, child in value.items():
                walk(path, field + "." + k if field else k, child)
        elif isinstance(value, list):
            for i, child in enumerate(value):
                walk(path, f"{field}[{i}]", child)
        elif isinstance(value, str):
            if field.split(".")[-1] in ("m_Key", "stringkey") and value:
                translation(path, field, value)
            elif args.game == "KM" and value.startswith("LocalizedString:"):
                key, _, text = value[16:].partition(":")
                if key and (not text.strip() or text.startswith("[unknown key:")):
                    translation(path, field, key)
            elif value.startswith("!bp_" if args.game == "WOTR" else "Blueprint:"):
                refs = list(bp.references(args.game, value, field))
                if not refs:
                    issue("GUID_INVALID", path, field, value)
                else:
                    target(path, field, refs[0][1])
    for path, field, modified, data in docs:
        if modified:
            target(path, field, modified)
        walk(path, "Data" if args.game == "WOTR" else "", data)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("game", choices=api.FOLDERS)
    parser.add_argument("project", type=Path)
    parser.add_argument("package", type=Path)
    for name in ("dependency", "locale", "modify", "runtime"):
        parser.add_argument("--" + name, action="append", default=[], type=Path if name in ("dependency", "locale") else str)
    parser.add_argument("--previous", type=Path)
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    report = dict(game=args.game, command=subprocess.list2cmdline([sys.executable, *sys.argv]), issues=[])
    try:
        check(args, report)
    except (OSError, ValueError, TypeError, KeyError, AttributeError, RecursionError,
            sqlite3.Error, subprocess.SubprocessError) as exc:
        report["issues"].append(dict(code="INPUT_INVALID", severity="review", path=str(getattr(exc, "filename", "") or ""),
                                     field="", value=str(exc)))
    status = 1 if any(i["severity"] == "error" for i in report["issues"]) else 2 if report["issues"] else 0
    report["status"] = ["pass", "fail", "review"][status]
    print(json.dumps(report, ensure_ascii=True))
    return status


if __name__ == "__main__":
    sys.exit(main())
