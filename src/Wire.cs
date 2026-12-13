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
