#nullable disable
using System;
namespace PathfinderToolkit;

public sealed class Wire
{
    public const int Protocol = 1;
    public int version { get; set; }
    public string id { get; set; }
    public string command { get; set; }
    public int pid { get; set; }
    public string hash { get; set; }
    public string build { get; set; }
    public const string Wotr = "WotR", Km = "Kingmaker";
    public static readonly string[] WotrCommands = {"status","dismiss","load","save","inspect","grant","inventory","filter","capture","dialog_open","dialog_state","dialog_select","dialog_close","story_prepare","asset_probe","area_units","party_state","unit_state","mod_state","ui_probe","blueprint_state","control","combat_state","combat_trace","ability.use"};
    public static readonly string[] KmCommands = {"status","dismiss","load","inspect","quest_complete","auto_check","save","story_move","story_prepare","dialog_open","dialog_state","dialog_select"};
    public string adapter { get; set; }
    public string[] capabilities { get; set; }
    public string objective { get; set; }
    public string objectiveState { get; set; }
    public string questState { get; set; }
    public string game { get; set; }
    public string state { get; set; }
    public string reason { get; set; }
    public bool isolated { get; set; }
    public string mode { get; set; }
    public bool? paused { get; set; }
    public bool? inCombat { get; set; }
    public bool? umm { get; set; }
    public string loadTag { get; set; }
    public bool? loadingScreen { get; set; }
    public bool? saveRequested { get; set; }
    public int slots { get; set; }
    public AreaPage units { get; set; }
    public PartyMember[] roster { get; set; }
    public string[] portraits { get; set; }
    public string[] partyIssues { get; set; }
    public UnitStateSnapshot unit { get; set; }
    public ModStateInfo modInfo { get; set; }
    public UiProbeSnapshot ui { get; set; }
    public BlueprintSnapshot blueprint { get; set; }
    public string area { get; set; }
    public string heroId { get; set; }
    public string hero { get; set; }
    public string gameId { get; set; }
    public string[] party { get; set; }
    public long money { get; set; }
    public string output { get; set; }
    public string tokenVersion { get; set; }
    public string tokenMvid { get; set; }
    public bool tokenActive { get; set; }
    public string tokenLocale { get; set; }
    public string tokenName { get; set; }
    public string tokenDescription { get; set; }
    public bool tokenIcon { get; set; }
    public int tokenCount { get; set; }
    public int[] tokenStacks { get; set; }
    public bool tokenRegistered { get; set; }
    public string[] tokenRu { get; set; }
    public string[] tokenEn { get; set; }
    public bool localeRestored { get; set; }
    public int frame { get; set; }
    public int thread { get; set; }
    public const int CombatProtocol = 1;
    public string combat { get; set; }
    public string control { get; set; }
    public string arg { get; set; }
    public bool dialogActive { get; set; }
    public string dialogGuid { get; set; }
    public string cueGuid { get; set; }
    public string[] answerLists { get; set; }
    public string[] answers { get; set; }
    public string[] selectedHistory { get; set; }
    public System.Collections.Generic.Dictionary<string, string> etudeStates { get; set; }
    public System.Collections.Generic.Dictionary<string, string> questStates { get; set; }
    public bool assetOk { get; set; }
    public string assetMode { get; set; }
    public string assetGuid { get; set; }
    public string assetName { get; set; }
    public int assetTriangles { get; set; }
    public string assetShader { get; set; }
    public bool assetShaderSupported { get; set; }
    public string assetBounds { get; set; }
    public string assetSnapshot { get; set; }
    public string assetDetail { get; set; }

    public static string ControlBlock(bool combat,bool paused,string mode,bool fullScreen,bool dialog)
    {
        if (combat) return "combat";
        if (paused) return "paused";
        if (mode!="Default" || fullScreen || dialog) return "mode_"+mode;
        return null;
    }

    public static string ResumeBlock(bool combat,bool dialog,bool cutscene,bool ui,bool paused,string mode,bool confirmed)
    {
        if (combat) return "combat";
        if (dialog) return "dialog";
        if (cutscene) return "cutscene";
        if (ui) return "ui";
        if (!paused) return "not_paused";
        return mode=="Pause" && confirmed ? null : "unconfirmed_pause";
    }

    public void Validate(string expectedId, int expectedPid, string expectedHash)
    {
        if (version != Protocol) throw new InvalidOperationException("protocol");
        if (id != expectedId || pid != expectedPid) throw new InvalidOperationException("session");
        if (!string.Equals(hash, expectedHash, StringComparison.OrdinalIgnoreCase))
            throw new InvalidOperationException("build");
        if (string.IsNullOrEmpty(state)) throw new InvalidOperationException("state");
    }
}

public sealed class PartyMember
{
    public int? level { get; set; }
    public bool? travelling { get; set; }
    public bool? capital { get; set; }
    public bool? inGame { get; set; }
    public string originalGuid { get; set; }
    public string instance { get; set; }
    public string guid { get; set; }
    public string name { get; set; }
    public string role { get; set; }
    public string raceGuid { get; set; }
    public UnitPortraitInfo portrait { get; set; }
    public UnitBuffInfo[] buffs { get; set; }
    public UnitActivatableAbilityInfo[] activatableAbilities { get; set; }
    public int? handSet { get; set; }
    public EquipmentSlot[] equipment { get; set; }
}

public sealed class UnitPortraitInfo
{
    public string id { get; set; }
    public string blueprintGuid { get; set; }
    public string customId { get; set; }
    public bool isCustom { get; set; }
    public bool hasSmallSprite { get; set; }
    public string smallSpriteName { get; set; }
    public int? smallSpriteId { get; set; }
    public string uiSpriteName { get; set; }
    public int? uiSpriteId { get; set; }
    public bool? uiMatchesUnit { get; set; }
}

public sealed class UnitBuffInfo
{
    public string guid { get; set; }
    public string name { get; set; }
    public string iconName { get; set; }
    public bool hasIcon { get; set; }
    public bool isCustomIcon { get; set; }
    public int? iconId { get; set; }
}

public sealed class UnitActivatableAbilityInfo
{
    public string guid { get; set; }
    public string name { get; set; }
    public bool isOn { get; set; }
    public bool isStarted { get; set; }
    public bool isAvailable { get; set; }
    public string buffGuid { get; set; }
    public string iconName { get; set; }
    public bool hasIcon { get; set; }
    public bool isCustomIcon { get; set; }
    public int? iconId { get; set; }
}

public sealed class UnitStateSnapshot
{
    public string instance { get; set; }
    public string guid { get; set; }
    public string originalGuid { get; set; }
    public string name { get; set; }
    public string role { get; set; }
    public string raceGuid { get; set; }
    public UnitPortraitInfo portrait { get; set; }
    public UnitBuffInfo[] buffs { get; set; }
    public UnitActivatableAbilityInfo[] activatableAbilities { get; set; }
    public int matchedCount { get; set; }
    public string[] issues { get; set; }
}

public sealed class ModStateInfo
{
    public string id { get; set; }
    public bool found { get; set; }
    public bool active { get; set; }
    public bool enabled { get; set; }
    public string version { get; set; }
    public string assemblyName { get; set; }
    public string assemblyVersion { get; set; }
    public string mvid { get; set; }
    public string dllSha256 { get; set; }
}

public sealed class UiProbeSnapshot
{
    public int screenWidth { get; set; }
    public int screenHeight { get; set; }
    public bool fullScreen { get; set; }
    public string selectedUnitId { get; set; }
    public string firstSelectedUnitId { get; set; }
    public int selectedUnitsCount { get; set; }
    public bool cursorResize { get; set; }
    public int matchedCount { get; set; }
    public UiElementInfo[] items { get; set; }
    public string[] issues { get; set; }
}

public sealed class UiElementInfo
{
    public string name { get; set; }
    public string path { get; set; }
    public bool activeSelf { get; set; }
    public bool activeInHierarchy { get; set; }
    public int siblingIndex { get; set; }
    public int childCount { get; set; }
    public string[] components { get; set; }
    public float? width { get; set; }
    public float? height { get; set; }
    public float? sizeDeltaX { get; set; }
    public float? sizeDeltaY { get; set; }
    public float? anchoredX { get; set; }
    public float? anchoredY { get; set; }
    public float? pivotX { get; set; }
    public float? pivotY { get; set; }
    public float? screenX { get; set; }
    public float? screenY { get; set; }
    public float? screenWidth { get; set; }
    public float? screenHeight { get; set; }
    public float? canvasScaleFactor { get; set; }
    public string canvasRenderMode { get; set; }
    public bool? scrollEnabled { get; set; }
    public bool? scrollbarActive { get; set; }
    public float? scrollVertical { get; set; }
    public float? scrollHorizontal { get; set; }
    public int totalGraphics { get; set; }
    public int maskableTrue { get; set; }
    public int maskableFalse { get; set; }
    public string groupType { get; set; }
    public bool? visibleState { get; set; }
    public int? slotCount { get; set; }
    public bool? overlapsTarget { get; set; }
    public float? overlapArea { get; set; }
}

public sealed class EquipmentSlot
{
    public string slot { get; set; }
    public bool? occupied { get; set; }
    public string guid { get; set; }
}

public sealed class AreaPage
{
    public string snapshot { get; set; }
    public int frame { get; set; }
    public int total { get; set; }
    public string next { get; set; }
    public int skipped { get; set; }
    public string issue { get; set; }
    public AreaUnit[] items { get; set; }
}

public sealed class AreaUnit
{
    public string originalGuid { get; set; }
    public string guid { get; set; }
    public string instance { get; set; }
    public float x { get; set; }
    public float y { get; set; }
    public float z { get; set; }
    public float orientation { get; set; }
    public bool active { get; set; }
    public bool playerFaction { get; set; }
}

public sealed class BlueprintSnapshot
{
    public string guid { get; set; }
    public bool found { get; set; }
    public string name { get; set; }
    public string type { get; set; }
    public string typeFullName { get; set; }
    public string typeId { get; set; }
    public string assembly { get; set; }
    public bool? inPack { get; set; }
    public bool? wasLoaded { get; set; }
    public string provenance { get; set; }
    public BlueprintEvidence[] evidence { get; set; }
    public BlueprintComponentInfo[] components { get; set; }
    public string[] loadedUmmMods { get; set; }
    public string[] loadedOmmMods { get; set; }
    public string dataJson { get; set; }
    public string[] issues { get; set; }
}

public sealed class BlueprintEvidence
{
    public string kind { get; set; }
    public string modId { get; set; }
    public string modVersion { get; set; }
    public string assembly { get; set; }
    public string typeName { get; set; }
    public string detail { get; set; }
}

public sealed class BlueprintComponentInfo
{
    public int index { get; set; }
    public string name { get; set; }
    public string type { get; set; }
    public string typeFullName { get; set; }
    public string typeId { get; set; }
    public bool disabled { get; set; }
    public string assembly { get; set; }
    public string modId { get; set; }
    public string modVersion { get; set; }
}
