"""Deterministic WotR companion mod scaffold generator (18.3.1).

Separates generated files (always regenerated identically) from authored files
(created once and preserved across regenerations, including custom dialog lines
and partial hook implementations).
"""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import sqlite3
import sys
import uuid
from pathlib import Path
from typing import Any

NAMESPACE = uuid.UUID("7f3c9d10-4b2a-4e89-9a61-5c2d8e4f1a03")
GUID_RE = re.compile(r"^[0-9a-f]{32}$")
# The project ID is also a directory and a DLL basename on Windows.
ID_RE = re.compile(r"^(?!(?i:con|prn|aux|nul|com[1-9]|lpt[1-9])$)[A-Za-z][A-Za-z0-9_]{2,48}$")
REQUIRED_KEYS = (
    "MeetingNpc",
    "Companion",
    "Dialog",
    "Greeting",
    "Join",
    "Decline",
    "CampDialog",
    "CampCue",
)

REPO_ROOT = Path(__file__).resolve().parents[2]
ATTRIBUTES = ("Strength", "Dexterity", "Constitution", "Intelligence", "Wisdom", "Charisma")
SKILLS = ("Mobility", "Athletics", "Persuasion", "Thievery", "LoreNature", "Perception", "Stealth",
          "UseMagicDevice", "LoreReligion", "KnowledgeWorld", "KnowledgeArcana")
ALIGNMENTS = {a + b for a in ("Lawful", "Neutral", "Chaotic") for b in ("Good", "Neutral", "Evil")}
ALIGNMENTS.remove("NeutralNeutral")
ALIGNMENTS.add("TrueNeutral")
SLOTS = {name: "BlueprintItemEquipment" + name.rstrip("12") for name in
         ("Shirt", "Belt", "Head", "Feet", "Gloves", "Neck", "Ring1", "Ring2", "Wrist", "Shoulders")}
HAND = ("BlueprintItemWeapon", "BlueprintItemShield")
KINDS = {
    "raceGuid": ("BlueprintRace",), "portraitGuid": ("BlueprintPortrait",),
    "voiceGuid": ("BlueprintUnitAsksList",), "classGuid": ("BlueprintCharacterClass",),
    "archetypeGuid": ("BlueprintArchetype",), "emptyHandGuid": ("BlueprintItemWeapon",),
    "primaryHandGuid": HAND, "secondaryHandGuid": HAND, "armorGuid": ("BlueprintItemArmor",),
    "areaGuid": ("BlueprintArea",), "selectionGuid": ("BlueprintFeatureSelection", "BlueprintParametrizedFeature"),
    "featureGuids": ("BlueprintFeature", "BlueprintFeatureSelection", "BlueprintProgression"),
    "abilityGuids": ("BlueprintAbility", "BlueprintActivatableAbility"),
    "spellGuids": ("BlueprintAbility",), "memorizeGuids": ("BlueprintAbility",),
    **{slot[0].lower() + slot[1:] + "Guid": (kind,) for slot, kind in SLOTS.items()},
}


def deterministic_guid(owner: str, key: str) -> str:
    return uuid.uuid5(NAMESPACE, f"{owner}:{key}").hex


def load_existing_project_guids(repo_root: Path, exclude_owner: str) -> dict[str, str]:
    used: dict[str, str] = {}
    src_dir = repo_root / "src"
    if not src_dir.exists():
        return used
    for reg in sorted(src_dir.glob("*/blueprint-ids.json")):
        try:
            data = json.loads(reg.read_text(encoding="utf-8-sig"))
        except Exception:
            continue
        owner = data.get("owner", reg.parent.name)
        if owner == exclude_owner:
            continue
        for obj in data.get("objects", []):
            g = str(obj.get("guid", "")).lower()
            if g:
                used[g] = f"{owner}:{obj.get('key', '?')}"
    return used


def validate_spec(spec: dict[str, Any], repo_root: Path, index_path: Path | None) -> tuple[dict[str, str], list[str]]:
    errors: list[str] = []
    if spec.get("schema") != 1:
        errors.append("schema must be 1")
    if spec.get("game") != "WOTR":
        errors.append("game must be WOTR")

    owner = spec.get("id", "")
    if not isinstance(owner, str) or not ID_RE.fullmatch(owner):
        errors.append(f"invalid id: {owner!r}")
        return {}, errors
    if not re.fullmatch(r"\d{1,5}(?:\.\d{1,5}){2,3}", str(spec.get("version", "0.1.0"))):
        errors.append("version must be numeric x.y.z or x.y.z.w")

    prefix = str(spec.get("prefix", f"{owner}."))
    if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_.-]*\.", prefix):
        errors.append("prefix must be a localization prefix ending with '.'")

    for section in ("identity", "stats", "meeting", "classBuild", "equipment"):
        if not isinstance(spec.get(section), dict):
            errors.append(f"{section}: expected object")
    if errors:
        return {}, errors

    identity = spec.get("identity") or {}
    gender = identity.get("gender")
    if gender not in ("Female", "Male"):
        errors.append(f"identity.gender must be Female or Male, got {gender!r}")
    def localized(label, value):
        for lang in ("ru", "en"):
            if not isinstance(value, dict) or not isinstance(value.get(lang), str) or not value[lang].strip():
                errors.append(f"{label}.{lang} is required")

    localized("identity.name", identity.get("name"))
    for key in ("biography", "description"):
        if key in identity:
            localized("identity." + key, identity[key])
    if identity.get("alignment", "TrueNeutral") not in ALIGNMENTS:
        errors.append("identity.alignment: unknown Alignment")
    if not GUID_RE.fullmatch(str(identity.get("prefabAssetId", ""))):
        errors.append("identity.prefabAssetId: expected asset ID")
    stats, build = spec["stats"], spec["classBuild"]
    for key in ATTRIBUTES:
        v = stats.get(key.lower())
        if type(v) is not int or not 1 <= v <= 100:
            errors.append(f"stats.{key.lower()}: expected integer 1..100")
    for key in ("levelsStat", "raceStat"):
        if stats.get(key) not in ATTRIBUTES:
            errors.append(f"stats.{key}: expected attribute")
    if type(build.get("levels", 1)) is not int or not 1 <= build.get("levels", 1) <= 20:
        errors.append("classBuild.levels: expected integer 1..20")
    skills = build.get("skills", [])
    if not isinstance(skills, list) or any(s not in SKILLS for s in skills) or len(set(skills)) != len(skills):
        errors.append("classBuild.skills: expected unique skills, e.g. Perception")

    meeting = spec.get("meeting") or {}
    pos = meeting.get("position")
    if not isinstance(pos, list) or len(pos) != 3 or not all(type(v) in (int, float) and abs(v) < 1e7 for v in pos):
        errors.append("meeting.position must be [x, y, z]")
    if type(meeting.get("yaw", 0)) not in (float, int) or not math.isfinite(meeting.get("yaw", 0)):
        errors.append("meeting.yaw: expected finite angle")
    for field in ("greeting", "joinText", "declineText", "campCue"):
        localized("meeting." + field, meeting.get(field))

    # Resolve/generate GUIDs for the 8 companion blueprints.
    overrides = spec.get("guids") or {}
    guids: dict[str, str] = {}
    for key in REQUIRED_KEYS:
        g = str(overrides.get(key) or deterministic_guid(owner, key)).lower()
        if not GUID_RE.fullmatch(g) or g == "0" * 32:
            errors.append(f"invalid guid for {key}: {g!r}")
        guids[key] = g

    if len(set(guids.values())) != len(guids):
        errors.append("duplicate guid inside companion spec")

    # Check collisions with other project registries.
    other_guids = load_existing_project_guids(repo_root, exclude_owner=owner)
    for key, g in guids.items():
        if g in other_guids:
            errors.append(f"guid_conflict: {key} ({g}) collides with {other_guids[g]}")

    # Check vanilla references and GUID collisions against WOTR.sqlite.
    vanilla_refs: list[tuple[str, str]] = []
    for path_label, val in [
        ("identity.raceGuid", identity.get("raceGuid")),
        ("identity.portraitGuid", identity.get("portraitGuid")),
        ("classBuild.classGuid", (spec.get("classBuild") or {}).get("classGuid")),
        ("equipment.emptyHandGuid", (spec.get("equipment") or {}).get("emptyHandGuid")),
        ("equipment.primaryHandGuid", (spec.get("equipment") or {}).get("primaryHandGuid")),
        ("equipment.armorGuid", (spec.get("equipment") or {}).get("armorGuid")),
        ("meeting.areaGuid", meeting.get("areaGuid")),
    ]:
        s = str(val or "").lower()
        if not GUID_RE.match(s):
            errors.append(f"invalid vanilla guid at {path_label}: {val!r}")
        else:
            vanilla_refs.append((path_label, s))

    for section, keys in (("identity", ["voiceGuid"]), ("classBuild", ["archetypeGuid"]),
                          ("equipment", ["secondaryHandGuid", *[k[0].lower() + k[1:] + "Guid" for k in SLOTS]])):
        for key in keys:
            if key in spec[section]:
                vanilla_refs.append((section + "." + key, spec[section][key]))
    for key in ("featureGuids", "abilityGuids", "spellGuids", "memorizeGuids"):
        if not isinstance(build.get(key, []), list):
            errors.append(f"classBuild.{key}: expected array")
        else:
            vanilla_refs.extend((f"classBuild.{key}[{i}]", g) for i, g in enumerate(build.get(key, [])))
    if not isinstance(build.get("selections", []), list):
        return guids, errors + ["classBuild.selections: expected array"]
    for i, sel in enumerate(build.get("selections", [])):
        if not isinstance(sel, dict) or not isinstance(sel.get("featureGuids"), list) or not sel["featureGuids"]:
            errors.append(f"classBuild.selections[{i}]: expected features")
            continue
        sg = str(sel.get("selectionGuid") or "").lower()
        if not GUID_RE.match(sg):
            errors.append(f"invalid selectionGuid at selections[{i}]")
        else:
            vanilla_refs.append((f"classBuild.selections[{i}].selectionGuid", sg))
        for j, fg in enumerate(sel.get("featureGuids") or []):
            fgs = str(fg or "").lower()
            if not GUID_RE.match(fgs):
                errors.append(f"invalid featureGuid at selections[{i}].featureGuids[{j}]")
            else:
                vanilla_refs.append((f"classBuild.selections[{i}].featureGuids[{j}]", fgs))

    for label, g in vanilla_refs:
        if not isinstance(g, str) or not GUID_RE.fullmatch(g) or g == "0" * 32:
            errors.append(f"invalid vanilla guid at {label}: {g!r}")
    if index_path and index_path.exists() and not errors:
        con = sqlite3.connect(index_path.resolve().as_uri() + "?mode=ro", uri=True)
        try:
            for key, g in guids.items():
                row = con.execute("SELECT name FROM objects WHERE guid=?", (g,)).fetchone()
                if row:
                    errors.append(f"guid_conflict: {key} ({g}) collides with vanilla {row[0]}")
            for label, g in vanilla_refs:
                row = con.execute("SELECT name,kind FROM objects WHERE guid=?", (g,)).fetchone()
                kinds = KINDS[label.split(".")[-1].split("[")[0]]
                if not row:
                    errors.append(f"unresolved_vanilla_guid: {label} ({g}) not found in WOTR.sqlite")
                elif row[1] not in kinds:
                    errors.append(f"{label}: {row[0]} is {row[1]}, expected {'/'.join(kinds)}")
            if "archetypeGuid" in build and not con.execute(
                    "SELECT 1 FROM links l JOIN objects o ON l.source=o.id WHERE o.guid=? "
                    "AND l.field LIKE 'Data.m_Archetypes[%' AND l.target=?",
                    (build["classGuid"], build["archetypeGuid"])).fetchone():
                errors.append("classBuild.archetypeGuid: not available to classGuid")
        finally:
            con.close()

    return guids, errors


def cs_str(value: str) -> str:
    return json.dumps(value, ensure_ascii=True)


def render_registry(owner: str, version: str, guids: dict[str, str]) -> str:
    doc = {
        "schema": 1,
        "owner": owner,
        "release": version,
        "objects": [
            {
                "key": key,
                "guid": guids[key],
                "names": [f"{owner}_{key}"],
                "retired": False,
            }
            for key in guids
        ],
    }
    return json.dumps(doc, ensure_ascii=False, indent=2) + "\n"


def render_released(owner: str) -> str:
    doc = {"schema": 1, "owner": owner, "release": "0.0.0", "objects": []}
    return json.dumps(doc, ensure_ascii=False, indent=2) + "\n"


def render_info(spec: dict[str, Any]) -> str:
    owner = spec["id"]
    doc = {
        "Id": owner,
        "DisplayName": spec.get("displayName", owner),
        "Version": spec.get("version", "0.1.0"),
        "ManagerVersion": "0.32.4",
        "AssemblyName": f"{owner}.dll",
        "EntryMethod": f"{owner}.Entry.Load",
    }
    return json.dumps(doc, ensure_ascii=False, indent=2) + "\n"


def render_csproj(spec: dict[str, Any], repo_root: Path, out_dir: Path, *, dialogs=True) -> str:
    owner = spec["id"]
    version = spec.get("version", "0.1.0")
    validate_script = os.path.relpath(repo_root / "src/Token/ValidateBlueprintIds.ps1", out_dir).replace("\\", "/")
    dialog_script = os.path.relpath(repo_root / "src/Metadata/dialog_builder.py", out_dir).replace("\\", "/")
    python = "py -3.13"
    if not (repo_root / "src/Metadata/dialog_builder.py").exists() and (repo_root / "runtime/python.exe").is_file():
        dialog_script += "c"
        relative = os.path.relpath(repo_root / "runtime/python.exe", out_dir).replace("\\", "/")
        python = f'&quot;$(MSBuildProjectDirectory)/{relative}&quot; -X utf8'
    project = f"""<Project Sdk="Microsoft.NET.Sdk">
  <PropertyGroup>
    <TargetFramework>net48</TargetFramework>
    <LangVersion>latest</LangVersion>
    <Managed>$(WOTR_PATH)\\Wrath_Data\\Managed</Managed>
    <AssemblyName>{owner}</AssemblyName>
    <Version>{version}</Version>
    <PwshExe Condition="'$(PwshExe)' == ''">pwsh</PwshExe>
    <PythonExe Condition="'$(PythonExe)' == ''">{python}</PythonExe>
  </PropertyGroup>
  <ItemGroup>
    <Reference Include="$(Managed)\\UnityModManager\\0Harmony.dll;$(Managed)\\UnityModManager\\UnityModManager.dll;$(Managed)\\Assembly-CSharp.dll;$(Managed)\\Assembly-CSharp-firstpass.dll;$(Managed)\\Owlcat.SharedTypes.dll;$(Managed)\\Owlcat.Runtime.Core.dll;$(Managed)\\Owlcat.Runtime.Validation.dll;$(Managed)\\Newtonsoft.Json.dll;$(Managed)\\UnityEngine.CoreModule.dll;$(Managed)\\UnityEngine.dll" Private="false" />
    <Reference Include="$(Managed)\\Owlcat.Runtime.UI.dll;$(Managed)\\UniRx.dll" Private="false" />
    <Reference Include="$(Managed)\\AstarPathfindingProject.dll;$(Managed)\\UnityEngine.AssetBundleModule.dll;$(Managed)\\UnityEngine.PhysicsModule.dll;$(Managed)\\UnityEngine.AnimationModule.dll;$(Managed)\\UnityEngine.IMGUIModule.dll;$(Managed)\\UnityEngine.TextRenderingModule.dll;$(Managed)\\UnityEngine.ImageConversionModule.dll" Private="false" />
    <None Update="Info.json" CopyToOutputDirectory="PreserveNewest" />
  </ItemGroup>
"""
    if not dialogs:
        return project + "</Project>\n"
    return project + f"""  <Target Name="ValidateBlueprintIds" BeforeTargets="CoreCompile">
    <Exec Command="&quot;$(PwshExe)&quot; -NoProfile -File &quot;$(MSBuildProjectDirectory)/{validate_script}&quot; -RegistryDir &quot;$(MSBuildProjectDirectory)&quot; -Owner &quot;$(AssemblyName)&quot; -Output &quot;$(IntermediateOutputPath)BlueprintIds.g.cs&quot;" WorkingDirectory="$(MSBuildProjectDirectory)" />
    <ItemGroup>
      <Compile Include="$(IntermediateOutputPath)BlueprintIds.g.cs" />
    </ItemGroup>
  </Target>
  <Target Name="BuildDialogs" BeforeTargets="CoreCompile" AfterTargets="ValidateBlueprintIds">
    <Exec Command="$(PythonExe) -B &quot;$(MSBuildProjectDirectory)/{dialog_script}&quot; build &quot;$(MSBuildProjectDirectory)/dialogs/recruitment.dialog.json&quot; --registry &quot;$(MSBuildProjectDirectory)/blueprint-ids.json&quot; --base-dir &quot;$(MSBuildProjectDirectory)&quot; --cs-out &quot;$(IntermediateOutputPath)DialogBlueprints.g.cs&quot; --manifest &quot;$(IntermediateOutputPath)recruitment.manifest.json&quot;" WorkingDirectory="$(MSBuildProjectDirectory)" />
    <ItemGroup>
      <Compile Include="$(IntermediateOutputPath)DialogBlueprints.g.cs" />
    </ItemGroup>
  </Target>
</Project>
"""


def render_generated_cs(spec: dict[str, Any], *, standalone: bool = False) -> str:
    owner = spec["id"]
    prefix = spec.get("prefix", f"{owner}.")
    ident = spec["identity"]
    stats = spec["stats"]
    cb = spec["classBuild"]
    eq = spec["equipment"]
    meet = spec["meeting"]
    px, py, pz = meet["position"]

    sel_lines = []
    for sel in cb.get("selections", []):
        feats = ", ".join(cs_str(f) for f in sel["featureGuids"])
        sel_lines.append(f"                Choice({cs_str(sel['selectionGuid'])}, {feats})")
    selections_code = ",\n".join(sel_lines)
    def refs(kind, values):
        return "new " + kind + "Reference[] { " + ", ".join(
            f"Ref<{kind}Reference>({cs_str(v)})" for v in values) + " }"

    facts = cb.get("featureGuids", []) + cb.get("abilityGuids", [])
    skills = ", ".join("StatType.Skill" + skill for skill in cb.get("skills", []))
    additions = []
    if "voiceGuid" in ident:
        additions.append(f'Set(unit.Visual, "m_Barks", Ref<BlueprintUnitAsksListReference>({cs_str(ident["voiceGuid"])}));')
    for slot, kind in {**SLOTS, "SecondaryHand": "BlueprintItemEquipmentHand"}.items():
        key = slot[0].lower() + slot[1:] + "Guid"
        if key in eq:
            additions.append(f'Set(unit.Body, "m_{slot}", Ref<{kind}Reference>({cs_str(eq[key])}));')
    if "archetypeGuid" in cb:
        additions.append(f'Set(levels, "m_Archetypes", {refs("BlueprintArchetype", [cb["archetypeGuid"]])});')
    for key, field in (("spellGuids", "SelectSpells"), ("memorizeGuids", "MemorizeSpells")):
        if key in cb:
            additions.append(f'Set(levels, "m_{field}", {refs("BlueprintAbility", cb[key])});')
    extra_code = "\n        ".join(additions)
    gate = "" if standalone else """        var args = Environment.GetCommandLineArgs();
        if (!args.Any(a => a.StartsWith("-pfkit=") && Guid.TryParseExact(a.Substring(7), "N", out _)) ||
            !args.Any(a => a.StartsWith("-pfprofile=") && a.Length == 75)) return true;
"""

    return f"""// <auto-generated>
// Generated by companion_scaffold.py (schema 1) for {owner}.
// Do not edit directly; put custom logic in authored/CustomHooks.cs.
// </auto-generated>
using System;
using System.Collections.Generic;
using System.Linq;
using HarmonyLib;
using Kingmaker;
using Kingmaker.Blueprints;
using Kingmaker.Blueprints.Classes;
using Kingmaker.Blueprints.JsonSystem;
using Kingmaker.Designers.EventConditionActionSystem.Actions;
using Kingmaker.Designers.EventConditionActionSystem.Evaluators;
using Kingmaker.DialogSystem;
using Kingmaker.DialogSystem.Blueprints;
using Kingmaker.ElementsSystem;
using Kingmaker.EntitySystem.Entities;
using Kingmaker.EntitySystem.Persistence;
using Kingmaker.EntitySystem.Stats;
using Kingmaker.Enums;
using Kingmaker.Localization;
using Kingmaker.Localization.Shared;
using Kingmaker.ResourceLinks;
using Kingmaker.UnitLogic.Interaction;
using Kingmaker.UnitLogic.Parts;
using UnityEngine;
using UnityModManagerNet;
using static PathfinderToolkit.Generated.BlueprintIds;
using PathfinderToolkit.Generated;

namespace {owner};

[HarmonyPatch]
public static partial class Entry
{{
    const string Prefix = {cs_str(prefix)};
    const string Area = {cs_str(meet['areaGuid'])};
    static readonly Vector3 Post = new Vector3({px}f, {py}f, {pz}f);
    static UnityModManager.ModEntry mod;
    static BlueprintUnit npc;
    static BlueprintDialog dialog;
    static object handled;
    static bool stopped;

    static partial void OnBeforeRegister();
    static partial void OnLocalizeCustom(LocalizationPack pack, bool isRussian);
    static partial void OnUnitBuilt(BlueprintUnit unit, bool isCompanion);
    static partial void ContentStrings(LocalizationPack pack, bool ru);
    static partial void ContentIds(List<string> ids);
    static partial void ContentBlueprints(List<BlueprintScriptableObject> blueprints);
    static partial void ContentInstalled();
    static partial void ContentUpdate(Game game, ref bool custom);
    static partial void AfterJoin();
    static partial void AllowTalk(UnitEntityData target, ref bool available);
    static partial void AllowMeeting(ref bool available);
    static partial void AllowRoadRecruit(ref bool available);

    public static bool Load(UnityModManager.ModEntry entry)
    {{
{gate}        if (mod != null) return !stopped;
        mod = entry;
        try
        {{
            new Harmony(entry.Info.Id).PatchAll(typeof(Entry).Assembly);
            Localize(LocalizationManager.CurrentPack);
            entry.OnUpdate = Update;
            return true;
        }}
        catch (Exception e) {{ stopped = true; entry.Logger.Error(e.ToString()); return false; }}
    }}

    [HarmonyPostfix, HarmonyPatch(typeof(LocalizationManager), nameof(LocalizationManager.LoadPack), new[] {{ typeof(Locale) }})]
    static void Localize(LocalizationPack __result)
    {{
        if (__result == null || __result.Locale == Locale.Sound) return;
        bool ru = __result.Locale == Locale.ruRU;
        __result.PutString(Prefix + "Name", ru ? {cs_str(ident['name']['ru'])} : {cs_str(ident['name']['en'])});
        __result.PutString(Prefix + "CampCue", ru ? {cs_str(meet['campCue']['ru'])} : {cs_str(meet['campCue']['en'])});
        GeneratedDialogs.RegisterLocalizations(__result);
        ContentStrings(__result, ru);
        OnLocalizeCustom(__result, ru);
    }}

    static T Ref<T>(string id) where T : BlueprintReferenceBase, new()
    {{
        var result = new T();
        AccessTools.Field(typeof(BlueprintReferenceBase), "deserializedGuid").SetValue(result, BlueprintGuid.Parse(id));
        return result;
    }}

    static void Set(object ownerObj, string field, object value) =>
        AccessTools.Field(ownerObj.GetType(), field).SetValue(ownerObj, value);

    static SelectionEntry Choice(string selection, params string[] choices)
    {{
        var row = new SelectionEntry();
        Set(row, "m_Selection", Ref<BlueprintFeatureSelectionReference>(selection));
        Set(row, "m_Features", choices.Select(Ref<BlueprintFeatureReference>).ToArray());
        return row;
    }}

    static bool AlreadyRecruited() =>
        Game.Instance.Player.AllCrossSceneUnits.Any(u => u.OriginalBlueprint?.AssetGuid.ToString() == Id_Companion);

    sealed class JoinParty : Recruit
    {{
        public override void RunAction()
        {{
            var game = Game.Instance;
            var speaker = game.DialogController.FirstSpeaker;
            bool available = game.CurrentlyLoadedArea?.AssetGuid.ToString() == Area;
            AllowMeeting(ref available);
            bool onRoad = false;
            AllowRoadRecruit(ref onRoad);
            bool local = available && game.DialogController.Dialog == dialog && speaker?.View != null &&
                speaker.OriginalBlueprint == npc && speaker.IsInGame;
            if (stopped || !(onRoad || local) || AlreadyRecruited())
            {{
                mod.Logger.Error("Recruitment refused: invalid speaker, area or roster");
                return;
            }}
            AddToParty = game.Player.PartyCharacters.Count < 6;
            base.RunAction();
            if (speaker.DestroyMark && speaker.View == null)
                speaker.IsInGame = false;
            AfterJoin();
        }}
    }}

    static GameAction MakeRecruitAction(string companionGuid, bool matchPlayerXpExactly)
    {{
        var data = new Recruit.RecruitData {{ NPCUnit = new DialogFirstSpeaker() }};
        Set(data, "m_CompanionBlueprint", Ref<BlueprintUnitReference>(companionGuid));
        return new JoinParty
        {{
            Recruited = new[] {{ data }},
            MatchPlayerXpExactly = matchPlayerXpExactly,
            OnRecruit = new ActionList(),
            OnRecruitImmediate = new ActionList()
        }};
    }}

    static IEnumerable<BlueprintScriptableObject> CampBlueprints()
    {{
        yield return new BlueprintCue
        {{
            name = Name_CampCue,
            AssetGuid = BlueprintGuid.Parse(Id_CampCue),
            Text = new LocalizedString {{ Key = Prefix + "CampCue" }},
            Speaker = new DialogSpeaker(),
            Conditions = new ConditionsChecker {{ Conditions = Array.Empty<Condition>() }},
            OnShow = new ActionList(),
            OnStop = new ActionList(),
            Answers = new List<BlueprintAnswerBaseReference>(),
            Continue = new CueSelection()
        }};
        yield return new BlueprintDialog
        {{
            name = Name_CampDialog,
            AssetGuid = BlueprintGuid.Parse(Id_CampDialog),
            FirstCue = new CueSelection {{ Strategy = Strategy.First, Cues = new List<BlueprintCueBaseReference> {{ Ref<BlueprintCueBaseReference>(Id_CampCue) }} }},
            Conditions = new ConditionsChecker {{ Conditions = Array.Empty<Condition>() }},
            StartActions = new ActionList(),
            FinishActions = new ActionList(),
            ReplaceActions = new ActionList(),
            TurnPlayer = true,
            TurnFirstSpeaker = true
        }};
    }}

    sealed class CampTalk : DialogOnClick
    {{
        public override bool IsAvailable(UnitEntityData user, UnitEntityData target)
        {{
            bool available = target.Get<UnitPartCompanion>()?.State == CompanionState.Remote &&
                Game.Instance.CurrentlyLoadedArea?.AssetGuid.ToString() == Area;
            AllowTalk(target, ref available);
            return target.IsInGame && available && base.IsAvailable(user, target);
        }}
    }}

    static BlueprintUnit MakeUnit(bool companion)
    {{
        var label = ScriptableObject.CreateInstance<SharedStringAsset>();
        label.String = new LocalizedString {{ Key = Prefix + "Name" }};
        var unit = new BlueprintUnit
        {{
            name = companion ? Name_Companion : Name_MeetingNpc,
            AssetGuid = BlueprintGuid.Parse(companion ? Id_Companion : Id_MeetingNpc),
            LocalizedName = label,
            Prefab = new UnitViewLink {{ AssetId = {cs_str(ident['prefabAssetId'])} }},
            Visual = new UnitVisualParams
            {{
                ArmorFx = new PrefabLink(),
                BloodPuddleFx = new PrefabLink(),
                DismemberFx = new PrefabLink(),
                RipLimbsApartFx = new PrefabLink()
            }},
            Skills = new BlueprintUnit.UnitSkills(),
            FactionOverrides = new FactionOverrides(),
            Gender = Gender.{ident['gender']},
            Alignment = Alignment.{ident.get('alignment', 'TrueNeutral')},
            Strength = {int(stats['strength'])},
            Dexterity = {int(stats['dexterity'])},
            Constitution = {int(stats['constitution'])},
            Intelligence = {int(stats['intelligence'])},
            Wisdom = {int(stats['wisdom'])},
            Charisma = {int(stats['charisma'])}
        }};
        Set(unit, "m_Faction", Ref<BlueprintFactionReference>(companion ? "72f240260881111468db610b6c37c099" : "d64258e86eeb1d8479f35a9b16f6590a"));
        Set(unit, "m_Brain", Ref<BlueprintBrainReference>(companion ? "cf986dd7ba9d4ec46ad8a3a0406d02ae" : "5abc8884c6f15204c8604cb01a2efbab"));
        Set(unit, "m_Race", Ref<BlueprintRaceReference>({cs_str(ident['raceGuid'])}));
        Set(unit, "m_Portrait", Ref<BlueprintPortraitReference>({cs_str(ident['portraitGuid'])}));
        Set(unit, "m_AddFacts", {refs("BlueprintUnitFact", facts)});
        Set(unit, "m_AdditionalTemplates", Array.Empty<BlueprintUnitTemplateReference>());
        Set(unit, "m_StartingInventory", Array.Empty<BlueprintItemReference>());
        Set(unit.Body, "m_EmptyHandWeapon", Ref<BlueprintItemWeaponReference>({cs_str(eq['emptyHandGuid'])}));
        Set(unit.Body, "m_PrimaryHand", Ref<BlueprintItemEquipmentHandReference>({cs_str(eq['primaryHandGuid'])}));
        Set(unit.Body, "m_Armor", Ref<BlueprintItemArmorReference>({cs_str(eq['armorGuid'])}));
        var levels = new AddClassLevels
        {{
            name = "$PFKitLevel",
            Levels = {int(cb.get('levels', 1))},
            RaceStat = StatType.{stats['raceStat']},
            LevelsStat = StatType.{stats['levelsStat']},
            Skills = new StatType[] {{ {skills} }},
            Selections = new SelectionEntry[]
            {{
{selections_code}
            }}
        }};
        Set(levels, "m_CharacterClass", Ref<BlueprintCharacterClassReference>({cs_str(cb['classGuid'])}));
        {extra_code}
        if (companion)
        {{
            var talk = new CampTalk {{ name = "$PFKitCampTalk", Conditions = new ConditionsChecker {{ Conditions = Array.Empty<Condition>() }}, NoDialogActions = new ActionList() }};
            Set(talk, "m_Dialog", Ref<BlueprintDialogReference>(Id_CampDialog));
            unit.ComponentsArray = new BlueprintComponent[] {{ levels, talk }};
        }}
        else
        {{
            var click = new DialogOnClick {{ name = "$PFKitTalk", Conditions = new ConditionsChecker {{ Conditions = Array.Empty<Condition>() }}, NoDialogActions = new ActionList() }};
            Set(click, "m_Dialog", Ref<BlueprintDialogReference>(Id_Dialog));
            unit.ComponentsArray = new BlueprintComponent[] {{ levels, click }};
        }}
        OnUnitBuilt(unit, companion);
        return unit;
    }}

    [HarmonyPostfix, HarmonyPatch(typeof(BlueprintsCache), nameof(BlueprintsCache.Init))]
    static void Register()
    {{
        if (stopped || npc != null) return;
        try
        {{
            var allIds = new List<string> {{ Id_MeetingNpc, Id_Companion }};
            bool authoredCamp = GeneratedDialogs.AllBlueprintIds.Contains(Id_CampDialog);
            if (!authoredCamp) allIds.AddRange(new[] {{ Id_CampDialog, Id_CampCue }});
            allIds.AddRange(GeneratedDialogs.AllBlueprintIds);
            ContentIds(allIds);
            if (allIds.Distinct().Count() != allIds.Count) throw new InvalidOperationException("Duplicate blueprint id");
            foreach (var id in allIds)
                if (ResourcesLibrary.TryGetBlueprint(BlueprintGuid.Parse(id)) != null)
                    throw new InvalidOperationException("Conflict " + id);

            OnBeforeRegister();
            var dialogBlueprints = GeneratedDialogs.CreateAll(MakeRecruitAction, out dialog);
            var unit = MakeUnit(false);
            var toRegister = new List<BlueprintScriptableObject> {{ MakeUnit(true) }};
            if (!authoredCamp) toRegister.AddRange(CampBlueprints());
            toRegister.AddRange(dialogBlueprints);
            toRegister.Add(unit);
            ContentBlueprints(toRegister);
            foreach (var bp in toRegister)
            {{
                bp.OnEnable();
                ResourcesLibrary.BlueprintsCache.AddCachedBlueprint(bp.AssetGuid, bp);
            }}
            npc = unit;
            ContentInstalled();
            mod.Logger.Log($"Registered {{Name_Companion}} ({{dialogBlueprints.Length}} dialog blueprints)");
        }}
        catch (Exception e) {{ stopped = true; mod.Logger.Error(e.ToString()); }}
    }}

    static void Update(UnityModManager.ModEntry entry, float dt)
    {{
        if (stopped || npc == null) return;
        try
        {{
            var game = Game.Instance;
            if (game == null || game.IsLoadingSave || game.CurrentlyLoadedArea == null ||
                LoadingProcess.Instance.IsLoadingInProcess || game.Player?.MainCharacter.Value == null) return;
            var area = game.LoadedAreaState;
            if (area?.MainState == null || area.Blueprint != game.CurrentlyLoadedArea) return;
            bool custom = false;
            ContentUpdate(game, ref custom);
            if (custom || game.CurrentlyLoadedArea.AssetGuid.ToString() != Area || ReferenceEquals(area, handled)) return;
            handled = area;
            if (AlreadyRecruited()) return;
            var existing = area.AllEntityData.OfType<UnitEntityData>().SingleOrDefault(u => u.OriginalBlueprint == npc);
            var actor = existing ?? game.EntityCreator.SpawnUnit(npc, Post, Quaternion.Euler(0, {meet.get('yaw',0)}f, 0), area.MainState);
            if (actor?.View == null) throw new InvalidOperationException("No meeting NPC view");
        }}
        catch (Exception e) {{ stopped = true; mod.Logger.Error(e.ToString()); }}
    }}
}}
"""


def render_authored_hooks(spec: dict[str, Any]) -> str:
    owner = spec["id"]
    return f"""// Authored extension hooks for {owner}.
// This file is created once by companion_scaffold.py and is NEVER overwritten on regeneration.
using Kingmaker.Blueprints;
using Kingmaker.Localization;

namespace {owner};

public static partial class Entry
{{
    static partial void OnLocalizeCustom(LocalizationPack pack, bool isRussian)
    {{
        // Add custom localized lines here; regeneration preserves this file.
    }}

    static partial void OnUnitBuilt(BlueprintUnit unit, bool isCompanion)
    {{
        // Customize unit facts, visual overrides or components here.
    }}
}}
"""


def render_authored_dialog(spec: dict[str, Any]) -> str:
    owner = spec["id"]
    prefix = spec.get("prefix", f"{owner}.")
    meet = spec["meeting"]
    doc = {
        "schema": 1,
        "game": "WOTR",
        "owner": owner,
        "version": "1.0",
        "prefix": prefix,
        "dialog": "Dialog",
        "nodes": [
            {
                "key": "Dialog",
                "kind": "dialog",
                "firstCues": {"strategy": "First", "cues": ["Greeting"]},
            },
            {
                "key": "Greeting",
                "kind": "cue",
                "locKey": "Greeting",
                "text": {"ru": meet["greeting"]["ru"], "en": meet["greeting"]["en"]},
                "answers": ["Join", "Decline"],
            },
            {
                "key": "Join",
                "kind": "answer",
                "locKey": "Join",
                "text": {"ru": meet["joinText"]["ru"], "en": meet["joinText"]["en"]},
                "onSelect": [
                    {
                        "type": "recruit_companion",
                        "companion": "Companion",
                        "matchPlayerXpExactly": True,
                    }
                ],
                "nextCues": [],
                "expectedEffect": f"Нанимает {spec['identity']['name']['ru']} в отряд (или резерв при 6 участниках), удаляет MeetingNpc и закрывает диалог.",
            },
            {
                "key": "Decline",
                "kind": "answer",
                "locKey": "Decline",
                "text": {"ru": meet["declineText"]["ru"], "en": meet["declineText"]["en"]},
                "onSelect": [],
                "nextCues": [],
                "expectedEffect": "Завершает диалог без найма; MeetingNpc остаётся на точке встречи.",
            },
        ],
    }
    return json.dumps(doc, ensure_ascii=False, indent=2) + "\n"


def generate(spec_path: Path, out_dir: Path, repo_root: Path, index_path: Path | None, *, standalone: bool = False) -> dict[str, Any]:
    spec = json.loads(spec_path.read_text(encoding="utf-8-sig"))
    guids, errors = validate_spec(spec, repo_root, index_path)
    if errors:
        return {"status": "error", "errors": errors}

    owner = spec["id"]
    out_dir = out_dir.resolve()
    (out_dir / "generated").mkdir(parents=True, exist_ok=True)
    (out_dir / "authored").mkdir(parents=True, exist_ok=True)
    (out_dir / "dialogs").mkdir(parents=True, exist_ok=True)

    generated_files = {
        "blueprint-ids.json": render_registry(owner, spec.get("version", "0.1.0"), guids),
        "blueprint-ids.released.json": render_released(owner),
        "Info.json": render_info(spec),
        f"{owner}.csproj": render_csproj(spec, repo_root, out_dir),
        "generated/CompanionSpec.g.cs": render_generated_cs(spec, standalone=standalone),
    }
    authored_files = {
        "authored/CustomHooks.cs": render_authored_hooks(spec),
        "dialogs/recruitment.dialog.json": render_authored_dialog(spec),
    }

    written: list[str] = []
    preserved: list[str] = []

    for rel, content in generated_files.items():
        p = out_dir / rel
        p.write_text(content, encoding="utf-8", newline="\n")
        written.append(rel)

    for rel, content in authored_files.items():
        p = out_dir / rel
        if p.exists():
            preserved.append(rel)
        else:
            p.write_text(content, encoding="utf-8", newline="\n")
            written.append(rel)

    return {
        "status": "ok",
        "owner": owner,
        "outDir": str(out_dir),
        "mode": "standalone" if standalone else "test",
        "guids": guids,
        "written": written,
        "preserved": preserved,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Generate a reproducible WotR companion mod scaffold.")
    parser.add_argument("spec", type=Path, help="Path to companion.spec.json")
    parser.add_argument("--out", type=Path, required=True, help="Output directory for generated project")
    parser.add_argument("--repo", type=Path, default=REPO_ROOT, help="PathfinderToolkit repo root")
    parser.add_argument("--index", type=Path, default=None, help="Path to WOTR.sqlite blueprint index")
    parser.add_argument("--standalone", action="store_true", help="Enable the companion in ordinary UMM sessions")
    args = parser.parse_args(argv)

    index_path = args.index or (args.repo / "artifacts/blueprints/WOTR.sqlite")
    res = generate(args.spec, args.out, args.repo, index_path, standalone=args.standalone)
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0 if res["status"] == "ok" else 2


if __name__ == "__main__":
    sys.exit(main())
