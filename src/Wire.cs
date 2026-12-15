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

    public void Validate(string expectedId, int expectedPid, string expectedHash)
    {
        if (version != Protocol) throw new InvalidOperationException("protocol");
        if (id != expectedId || pid != expectedPid) throw new InvalidOperationException("session");
        if (!string.Equals(hash, expectedHash, StringComparison.OrdinalIgnoreCase))
            throw new InvalidOperationException("build");
        if (string.IsNullOrEmpty(state)) throw new InvalidOperationException("state");
    }
}
