"""Offline verification for companion_scaffold.py (18.3.1)."""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src/Metadata"))
import companion_scaffold as sc


def sha256_tree(root: Path) -> dict[str, str]:
    out: dict[str, str] = {}
    for p in sorted(root.rglob("*")):
        if p.is_file() and "bin" not in p.parts and "obj" not in p.parts:
            rel = p.relative_to(root).as_posix()
            out[rel] = hashlib.sha256(p.read_bytes()).hexdigest()
    return out


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--build", action="store_true", help="Also run dotnet build -c Release on generated project")
    args = parser.parse_args()

    spec_path = REPO / "recipes/companion-scout.spec.json"
    index_path = REPO / "artifacts/blueprints/WOTR.sqlite"

    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "PathfinderScoutCompanion"

        # 1. First generation
        r1 = sc.generate(spec_path, out, REPO, index_path)
        assert r1["status"] == "ok", f"First generate failed: {r1}"
        assert r1["preserved"] == [], f"Unexpected preserved on first run: {r1['preserved']}"
        hashes1 = sha256_tree(out)

        # 2. Idempotent regeneration (0 byte diff)
        r2 = sc.generate(spec_path, out, REPO, index_path)
        assert r2["status"] == "ok", f"Second generate failed: {r2}"
        assert sorted(r2["preserved"]) == ["authored/CustomHooks.cs", "dialogs/recruitment.dialog.json"]
        hashes2 = sha256_tree(out)
        assert hashes1 == hashes2, f"Regeneration changed files: {hashes1} vs {hashes2}"
        source = out / "generated/CompanionSpec.g.cs"
        assert r2["mode"] == "test" and "-pfprofile=" in source.read_text(encoding="utf-8")
        ordinary = sc.generate(spec_path, out, REPO, index_path, standalone=True)
        assert ordinary["mode"] == "standalone" and ordinary["guids"] == r1["guids"]
        code = source.read_text(encoding="utf-8")
        assert not any(token in code for token in ("-pfkit", "-pfprofile", "Bridge", "RosterStep", "GetCommandLineArgs"))
        assert "RegisterLocalizations" in code and "if (mod != null)" in code
        assert code.index("Conflict ") < code.index("OnBeforeRegister();", code.index("static void Register()"))
        sc.generate(spec_path, out, REPO, index_path)
        assert sha256_tree(out) == hashes1
        print("PASS 1/4: deterministic generation and byte-identical regeneration")

        # 3. Preserve manual dialog line and authored hook across regeneration
        dialog_file = out / "dialogs/recruitment.dialog.json"
        dialog = json.loads(dialog_file.read_text(encoding="utf-8"))
        manual_line = "Авторская ручная реплика разведчика — сохраняется при перегенерации."
        dialog["nodes"][1]["text"]["ru"] = manual_line
        dialog_file.write_text(json.dumps(dialog, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

        hooks_file = out / "authored/CustomHooks.cs"
        hooks_text = hooks_file.read_text(encoding="utf-8")
        marker = '// MANUAL_AUTHOR_HOOK_MARKER'
        hooks_file.write_text(hooks_text + f"\n{marker}\n", encoding="utf-8")

        r3 = sc.generate(spec_path, out, REPO, index_path)
        assert r3["status"] == "ok", f"Third generate failed: {r3}"
        assert manual_line in dialog_file.read_text(encoding="utf-8"), "Manual dialog line was overwritten!"
        assert marker in hooks_file.read_text(encoding="utf-8"), "Manual hook file was overwritten!"
        print("PASS 2/4: manual dialog line and authored hooks preserved across regeneration")

        # 4. Conflict stops before writing
        bad_spec = json.loads(spec_path.read_text(encoding="utf-8"))
        bad_spec["guids"] = {"Companion": "4000eeeec53b4122aa8e8b893e3ca048"}  # PathfinderTestCompanion GUID!
        bad_spec_path = Path(tmp) / "conflict.spec.json"
        bad_spec_path.write_text(json.dumps(bad_spec, ensure_ascii=False, indent=2), encoding="utf-8")
        before_conflict = sha256_tree(out)
        r4 = sc.generate(bad_spec_path, out, REPO, index_path)
        assert r4["status"] == "error", f"Conflict should have failed: {r4}"
        assert any("guid_conflict" in e for e in r4["errors"]), f"Expected guid_conflict error: {r4['errors']}"
        assert sha256_tree(out) == before_conflict, "Conflict mutated output directory!"
        print("PASS 3/4: GUID collision with PathfinderTestCompanion rejected without writing")

        # 5. Optional dotnet build -c Release
        if args.build:
            csproj = out / "PathfinderScoutCompanion.csproj"
            proc = subprocess.run(
                ["dotnet", "build", str(csproj), "-c", "Release"],
                capture_output=True,
                text=True,
            )
            assert proc.returncode == 0, f"dotnet build failed:\n{proc.stdout}\n{proc.stderr}"
            dll = out / "bin/Release/net48/PathfinderScoutCompanion.dll"
            assert dll.exists(), "Built DLL missing!"
            print("PASS 4/4: generated companion built cleanly with Release MSBuild (ValidateBlueprintIds + BuildDialogs)")
        else:
            print("SKIP 4/4: pass --build to run dotnet build")

    return 0


if __name__ == "__main__":
    sys.exit(main())
