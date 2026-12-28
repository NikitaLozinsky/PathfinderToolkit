"""Round-trip checks against indexed local dumps, after resources.py build for both games."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src/Metadata"))
from resources import CACHE, query

for game, name, field, key in [
    ("KM", "AWayOutItem", "m_VisualParameters.m_WeaponModel", "TH_ScytheArcaneGlow"),
    ("KM", "12-headHydraCR18", "Prefab", "b4b64be1ff38b2d44a48e58e9ac3a75d"),
    ("KM", "Fireball", "ResourceAssetIds[0]", "bc3759a5cecc41a4ca47ed87b676c847"),
    ("WOTR", "BlizzardServantSpike1d6", "Data.m_VisualParameters.m_WeaponModel.AssetId", "7e645b7f0627ef543a19ac8e5f226d9e"),
    ("WOTR", "LeaderArmyGlabrezuStandard", "Data.Prefab.AssetId", "5a3c5e188506c0645b9f23eb5af1e7dc"),
]:
    db = CACHE / f"{game}.sqlite"
    forward = query(game, db, "object", name)
    assert not forward["partial"]
    row = next(x for x in forward["results"] if x["field"] == field and x["id"] == key)
    back = query(game, db, "resource", key, kind=row["kind"], ref_type=row["type"],
                 fileid=row["fileid"], package=row["package"])
    assert row in back["results"]
    if game == "KM" and row["type"] == "asset":
        assert row["package"] == "resource_" + key and row["asset"].endswith(".prefab")
    print(game, name, row["resolution"], len(back["results"]))

duplicates = query("KM", CACHE/"KM.sqlite", "packages", "001_Goblin_Male.prefab")["results"]
assert len({x["package"] for x in duplicates}) >= 2
