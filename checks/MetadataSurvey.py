"""Check the metadata reader against isolated copies without game dependencies."""
import json
import os
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
READER = ROOT / "src/Metadata/bin/Debug/net8.0/Metadata.dll"
ROLL = "Kingmaker.RuleSystem.Rules.RuleAttackRoll"


def survey(game, folder):
    managed = Path(os.environ[game + "_PATH"]) / folder / "Managed"
    generic = "Kingmaker.Assets.UI.Utils.ViewBase`1" if game == "KM" else "AkBaseArray`1"
    with TemporaryDirectory() as tmp:
        for name in ("Assembly-CSharp", "Newtonsoft.Json"):
            dll = Path(tmp) / (name + ".dll")
            shutil.copyfile(managed / dll.name, dll)
            types = {}
            with subprocess.Popen(["dotnet", READER, dll], stdout=subprocess.PIPE) as proc:
                header = json.loads(next(proc.stdout))
                print(game, header)
                count = methods = 0
                for line in proc.stdout:
                    row = json.loads(line)
                    count += 1
                    methods += len(row["methods"])
                    if row["name"] in (ROLL, ROLL + "/ParryData", "AkSoundEngine", generic,
                                       "Newtonsoft.Json.JsonConvert"):
                        types[row["name"]] = row
                if proc.wait() or count != header["types"] or methods != header["methods"]:
                    raise RuntimeError(f"Incomplete export of {game} {name}")
            if name == "Newtonsoft.Json":
                assert any(m["name"] == "SerializeObject" for m in types["Newtonsoft.Json.JsonConvert"]["methods"])
            else:
                roll = types[ROLL]
                ctors = {m["signature"] for m in roll["methods"] if m["name"] == ".ctor"}
                assert len(ctors) == 2
                assert any(m["name"] == "TryOvercomeTargetConcealmentAndMissChance" and
                           "Private" in m["flags"] for m in roll["methods"])
                assert any(p["name"] == "RuleAttackWithWeapon" and
                           any(a.endswith(".CanBeNullAttribute") for a in p["attributes"])
                           for p in roll["properties"])
                prop = next(p for p in types[ROLL + "/ParryData"]["properties"] if p["name"] == "Roll")
                print(prop["signature"])
                assert "Private" in prop["setter"]
                assert ("System.Int32 " if game == "KM" else "RuleRollD20 ") in prop["signature"]
                assert types[generic]["generics"]
                assert any(m["name"] == "GetSpeakerAngles" and
                           [p["mode"] for p in m["parameters"]] == ["value", "ref", "out"]
                           for m in types["AkSoundEngine"]["methods"])
            dll.unlink()
        dll.write_bytes(b"MZ truncated")
        result = subprocess.run(["dotnet", READER, dll], capture_output=True)
        assert result.returncode and result.stderr and not result.stdout
        print(game, result.stderr.decode().strip())


if __name__ == "__main__":
    subprocess.run(["dotnet", "build", ROOT / "src/Metadata"], check=True)
    survey("KM", "Kingmaker_Data")
    survey("WOTR", "Wrath_Data")
