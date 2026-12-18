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
    public static readonly string[] WotrCommands = {"status","dismiss","load","save","inspect","grant","inventory","filter","capture","dialog_open","dialog_state","dialog_select","dialog_close","asset_probe"};
    public static readonly string[] KmCommands = {"status","dismiss","load","inspect","quest_complete","auto_check","save"};
    public string adapter { get; set; }
    public string[] capabilities { get; set; }
    public string objective { get; set; }
    public string objectiveState { get; set; }
    public string questState { get; set; }
    public string game { get; set; }
    public string state { get; set; }
    public string reason { get; set; }
    public bool isolated { get; set; }
    public int slots { get; set; }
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

    public void Validate(string expectedId, int expectedPid, string expectedHash)
    {
        if (version != Protocol) throw new InvalidOperationException("protocol");
        if (id != expectedId || pid != expectedPid) throw new InvalidOperationException("session");
        if (!string.Equals(hash, expectedHash, StringComparison.OrdinalIgnoreCase))
            throw new InvalidOperationException("build");
        if (string.IsNullOrEmpty(state)) throw new InvalidOperationException("state");
    }
}
