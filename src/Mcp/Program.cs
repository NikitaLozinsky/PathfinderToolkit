using System.Text;
using System.Text.Json;
using PathfinderToolkit.Mcp;

Console.InputEncoding = new UTF8Encoding(false);
Console.OutputEncoding = new UTF8Encoding(false);

string repo = Directory.GetCurrentDirectory();
string? pwsh = null;
var positional = new List<string>();

for (int i = 0; i < args.Length; i++)
{
    if (args[i] == "--repo" && i + 1 < args.Length)
    {
        repo = Path.GetFullPath(args[++i]);
    }
    else if (args[i] == "--pwsh" && i + 1 < args.Length)
    {
        pwsh = Path.GetFullPath(args[++i]);
    }
    else
    {
        positional.Add(args[i]);
    }
}

if (positional.Count > 0 && positional[0] == "test")
{
    return SelfTest();
}

if (positional.Count > 0 && positional[0] == "recipes")
{
    try
    {
        var catalog = new RecipeCatalog(repo);
        if (positional is ["recipes", "list"])
        {
            Console.WriteLine(JsonSerializer.Serialize(catalog.List().Values, ToolkitEngine.JsonOptions));
            return 0;
        }
        if (positional is not (["recipes", "preview", _] or ["recipes", "verify", _, _]))
            throw new ToolkitErrorException("invalid_arguments", "recipes list | preview JSON | verify JSON fingerprint");
        using var request = JsonDocument.Parse(positional[2]);
        var plan = positional.Count == 4 ? catalog.Verify(request.RootElement, positional[3]) : catalog.Preview(request.RootElement);
        Console.WriteLine(JsonSerializer.Serialize(new { fingerprint = plan.Fingerprint(), plan }, ToolkitEngine.JsonOptions));
        return 0;
    }
    catch (Exception ex) when (ex is ToolkitErrorException or JsonException or IOException or UnauthorizedAccessException)
    {
        string code = ex is ToolkitErrorException error ? error.Code : ex is JsonException ? "invalid_json" : "io_error";
        Console.WriteLine(JsonSerializer.Serialize(new { code, message = ex.Message }));
        return 1;
    }
}
var engine = new ToolkitEngine(repo, pwsh);

if (positional.Count > 0 && positional[0] == "cli")
{
    if (positional.Count < 2)
    {
        Console.Error.WriteLine("Usage: PathfinderMcp cli <toolName> [jsonArgs] [--repo <path>] [--pwsh <path>]");
        return 2;
    }

    string tool = positional[1];
    string rawArgs = positional.Count >= 3 ? positional[2] : "{}";
    JsonElement parsed;
    try
    {
        using var doc = JsonDocument.Parse(rawArgs);
        parsed = doc.RootElement.Clone();
    }
    catch (JsonException ex)
    {
        var err = new ToolResult
        {
            ok = false,
            tool = tool,
            error = new ToolError { code = "invalid_arguments", message = "Invalid JSON: " + ex.Message }
        };
        Console.WriteLine(JsonSerializer.Serialize(err, ToolkitEngine.JsonOptions));
        return 1;
    }

    ToolResult res = engine.Invoke(tool, parsed);
    Console.WriteLine(JsonSerializer.Serialize(res, ToolkitEngine.JsonOptions));
    return res.ok ? 0 : 1;
}

if (positional.Count > 0)
{
    Console.Error.WriteLine("Usage: PathfinderMcp [--repo <path>] [--pwsh <path>] | cli <tool> [json] | test");
    return 2;
}

var server = new McpServer(engine, Console.In, Console.Out);
return server.Run();

static int SelfTest()
{
    string tempRoot = Path.Combine(Path.GetTempPath(), "pfkit-mcp-selftest-" + Guid.NewGuid().ToString("N"));
    Directory.CreateDirectory(Path.Combine(tempRoot, "artifacts", "saves"));
    Directory.CreateDirectory(Path.Combine(tempRoot, "checks"));
    try
    {
        var eng = new ToolkitEngine(tempRoot);
        var srv = new McpServer(eng, TextReader.Null, TextWriter.Null);

        // 1. Handshake & tool discovery
        string initReply = srv.HandleLine("""{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-03-26"}}""")!;
        using (var d = JsonDocument.Parse(initReply))
        {
            if (d.RootElement.GetProperty("result").GetProperty("protocolVersion").GetString() != "2025-03-26")
                throw new Exception("Unexpected protocol version");
        }
        if (srv.HandleLine("""{"jsonrpc":"2.0","method":"notifications/initialized"}""") is not null)
            throw new Exception("Notification should not produce reply");

        string listReply = srv.HandleLine("""{"jsonrpc":"2.0","id":2,"method":"tools/list"}""")!;
        using (var d = JsonDocument.Parse(listReply))
        {
            var tools = d.RootElement.GetProperty("result").GetProperty("tools");
            if (tools.GetArrayLength() != 18)
                throw new Exception($"Expected 18 tools, got {tools.GetArrayLength()}");
        }

        // 2. Reject unknown arguments, unknown scenarios, invalid IDs, and path traversal
        static void AssertErr(ToolkitEngine e, string tool, string json, string expectedCode)
        {
            using var doc = JsonDocument.Parse(json);
            var r = e.Invoke(tool, doc.RootElement);
            if (r.ok || r.error?.code != expectedCode)
                throw new Exception($"{tool}({json}): expected {expectedCode}, got ok={r.ok} code={r.error?.code}");
        }

        AssertErr(eng, "pfkit_status", """{"extra":1}""", "invalid_arguments");
        AssertErr(eng, "pfkit_status", """{"runId":null}""", "invalid_arguments");
        AssertErr(eng, "pfkit_status", """{"runId":"0123456789abcdef0123456789abcdef\n"}""", "invalid_arguments");
        AssertErr(eng, "pfkit_list", """{"limit":1,"limit":2}""", "invalid_arguments");
        AssertErr(eng, "pfkit_list", "null", "invalid_arguments");
        using (var malformed = JsonDocument.Parse(srv.HandleLine("""{"id":1,"method":"tools/call"}""")!))
        {
            if (malformed.RootElement.GetProperty("id").ValueKind != JsonValueKind.Null ||
                malformed.RootElement.GetProperty("error").GetProperty("code").GetInt32() != -32600)
                throw new Exception("Malformed RPC envelope was dispatched");
        }
        AssertErr(eng, "pfkit_list", """{"limit":101}""", "invalid_arguments");
        AssertErr(eng, "pfkit_run", """{"scenario":"evil","saveId":"AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"}""", "unknown_scenario");
        AssertErr(eng, "pfkit_run", """{"scenario":"token","saveId":"../outside"}""", "path_violation");
        AssertErr(eng, "pfkit_run", """{"scenario":"token","saveId":"C:\\Windows\\win.ini"}""", "path_violation");
        AssertErr(eng, "pfkit_run", """{"scenario":"token","saveId":"AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA","unknown":true}""", "invalid_arguments");
        AssertErr(eng, "pfkit_run", """{"scenario":"token","saveId":"AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"}""", "not_found");
        AssertErr(eng, "pfkit_wait", """{"runId":"../escape"}""", "path_violation");
        AssertErr(eng, "pfkit_wait", """{"runId":"0123456789abcdef0123456789abcdef","timeoutSeconds":60}""", "invalid_arguments");
        AssertErr(eng, "pfkit_cancel", """{"runId":"0123456789abcdef0123456789abcdef"}""", "not_found");
        AssertErr(eng, "pfkit_report", """{"runId":"0123456789abcdef0123456789abcdef"}""", "not_found");

        // 3. CLI and MCP return identical payload structure
        string callReply = srv.HandleLine("""{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"pfkit_list","arguments":{}}}""")!;
        using var callDoc = JsonDocument.Parse(callReply);
        var mcpStruct = callDoc.RootElement.GetProperty("result").GetProperty("structuredContent").GetRawText();
        using var emptyObj = JsonDocument.Parse("{}");
        var cliStruct = JsonSerializer.Serialize(eng.Invoke("pfkit_list", emptyObj.RootElement), ToolkitEngine.JsonOptions);
        if (mcpStruct != cliStruct)
            throw new Exception("CLI and MCP list payloads diverged");

        Console.WriteLine("PASS mcp handshake, schemas, validation, path guards, cli parity");
        return 0;
    }
    finally
    {
        try { Directory.Delete(tempRoot, true); } catch { /* ignore */ }
    }
}
