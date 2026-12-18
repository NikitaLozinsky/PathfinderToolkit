"""Optional local portrait export from installed games. Requires UnityPy."""
from pathlib import Path
import os
import re
import UnityPy

output = Path(__file__).resolve().parents[1] / "artifacts/companions/portraits"
output.mkdir(parents=True,exist_ok=True)
km = Path(os.environ["KM_PATH"]) / "Kingmaker_Data"
bundles = km / "StreamingAssets/Bundles"
names = {"VillasGunderson":"WillasGunderson", "SepalLorentus":"CephalLorentus", "NyrissaGood":"Nyrissa", "Tiefling_Twin_Evil":"Kanerah",
         "Tiefling_Twin_Good":"Kalikke"}


def export_km(path):
    env = UnityPy.load(str(path))
    for obj in env.objects:
        if obj.type.name != "Sprite":
            continue
        name = (obj.peek_name() or "").removesuffix("_Half")
        if not (obj.peek_name() or "").endswith("_Half") or name not in wanted:
            continue
        obj.read().image.save(output / (names.get(name,name)+".png"))


wanted = set("Amiri Ekun Harrim Jaethal Jubilost Linzi NokNok Octavia Regongar Tristian Valerie MaegarVarn Tartuccio Tartuk".split()) | names.keys()
for index in (1,4,6,9,10,11):
    export_km(km / f"sharedassets{index}.assets")
for m in bundles.glob("resource_*.manifest"):
    if re.search('/Portraits/(VillasGunderson|Kanerah|Kalikke|Tartuk|Harrim|NyrissaGood|Regongar|Jubilost|Jaethal)_Portrait.asset',
                 m.read_text(encoding="utf8", errors="ignore")):
        export_km(m.with_suffix(""))

env = UnityPy.load(str(Path(os.environ["WOTR_PATH"]) / "Bundles/portraits"))
prefixes = "Camellia Arueshalae Daeran Ember Finnean Galfrey Greybor Lann Nenio Regill Seelah Sosiel Trever Ulbrig Wenduag Woljif Ciar Delamere Kestoglyr Staunton Rekarth Sendri Penta PetAzataDragon Nocticula".split()
aliases = {"Camellia":"Camelia", "PetAzataDragon":"AzataDragonUnit", "Sosiel":"SosielVaenic"}
for obj in env.objects:
    if obj.type.name != "Texture2D":
        continue
    name = obj.peek_name() or ""
    token = next((x for x in prefixes if name.startswith(x)), None)
    if not token or not re.search(r"[-_]Half(_1)?$",name) or re.search("OldVersion|RangerEvil|NoHand|Demonic|Kitsune|StauntonMaleDwarfUndead",name):
        continue
    obj.read().image.save(output / (aliases.get(token,token)+".png"))
