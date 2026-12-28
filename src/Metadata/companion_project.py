"""Read a portable WotR companion project without building or importing its code."""
import json
import sys
from pathlib import Path

import companion_scaffold as scaffold
import dialog_builder as dialogs


def read_project(path: Path) -> dict:
    root = path.resolve().parent
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(data, dict) or type(data.get("schema")) is not int or data["schema"] != 1:
        raise ValueError("schema: expected 1")
    if data.get("game") != "WOTR":
        raise ValueError("game: expected WOTR")
    fields = {"spec"} if "spec" in data else {"registry", "dialog"}
    extra = data.keys() - fields - {"schema", "game", "extensions"}
    if extra:
        raise ValueError(f"{sorted(extra)[0]}: unexpected field")
    files = {}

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

    if "spec" in data:
        try:
            spec = json.loads(source("spec", data["spec"]).read_text(encoding="utf-8-sig"))
            if not isinstance(spec, dict) or type(spec.get("schema")) is not int:
                raise ValueError("schema: expected 1")
            ids, errors = scaffold.validate_spec(spec, scaffold.REPO_ROOT, None)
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
        dialog = None
    else:
        registry = source("registry", data.get("registry"))
        source_dialog = source("dialog", data.get("dialog"))
        try:
            dialog, _, errors = dialogs.validate_and_compile(source_dialog, registry, root)
        except (AttributeError, TypeError, KeyError, ValueError) as exc:
            raise ValueError(f"dialog/registry: {exc}") from exc
        if errors:
            raise ValueError("dialog/registry: " + json.dumps(errors, ensure_ascii=False))
        owner = dialog["owner"]
        ids = {row["key"]: row["guid"] for row in json.loads(registry.read_text(encoding="utf-8"))["objects"]}
    return {"manifest": data, "owner": owner, "guids": ids, "dialog": dialog}


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Usage: companion_project.py <project.companion.json>")
    try:
        print(json.dumps(read_project(Path(sys.argv[1])), ensure_ascii=False, indent=2))
    except (ValueError, OSError) as exc:
        sys.exit(str(exc))
