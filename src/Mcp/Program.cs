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
            var schemas = tools.EnumerateArray().ToDictionary(t => t.GetProperty("name").GetString()!,
                t => t.GetProperty("inputSchema"));
            if (schemas.Count != 59)
                throw new Exception($"Expected 59 distinct tools, got {schemas.Count}. Check GameControl and tools/list.");
            foreach (var (name, field, type) in new[] { ("world_army", "army", "boolean"), ("world_enter", "destination", "string") })
            {
                if (!schemas.TryGetValue(name, out var schema) ||
                    !schema.GetProperty("required").EnumerateArray().Any(p => p.GetString() == field) ||
                    schema.GetProperty("properties").GetProperty(field).GetProperty("type").GetString() != type)
                    throw new Exception($"{name} must require {field} ({type})");
            }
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
        AssertErr(eng, "pfkit_snapshot", """{"action":"capture","session":"../escape"}""", "path_violation");
        AssertErr(eng, "pfkit_snapshot", """{"action":"get","session":"0123456789abcdef0123456789abcdef","snapshotId":"0123456789abcdef0123456789abcdef"}""", "not_found");
        AssertErr(eng, "pfkit_story", """{"game":"BAD","action":"catalog"}""", "invalid_arguments");
        AssertErr(eng, "pfkit_story", """{"game":"WOTR","action":"dialog","guid":"MeetCamelia","unknown":1}""", "invalid_arguments");
        AssertErr(eng, "pfkit_story", """{"game":"WOTR","action":"catalog","revision":"bad"}""", "invalid_arguments");
        AssertErr(eng, "pfkit_story", """{"game":"WOTR","action":"catalog","cursor":"bad"}""", "invalid_arguments");
        AssertErr(eng, "pfkit_story", """{"game":"WOTR","action":"dialog","guid":"MeetCamelia","detail":"bad"}""", "invalid_arguments");
        AssertErr(eng, "pfkit_story", """{"game":"WOTR","action":"dialog","guid":"MeetCamelia","saveId":"../escape"}""", "path_violation");
        AssertErr(eng, "pfkit_story", """{"game":"WOTR","action":"check_conflicts","guids":[]}""", "invalid_arguments");
        AssertErr(eng, "pfkit_snapshot", """{"action":"capture","session":"0123456789abcdef0123456789abcdef","includeParty":false,"includeArea":false}""", "invalid_arguments");
        AssertErr(eng, "companion_level", """{"session":"0123456789abcdef0123456789abcdef","area":"0123456789abcdef0123456789abcdef","actionId":"0123456789abcdef0123456789abcdef","instance":"h1","classGuid":"0123456789abcdef0123456789abcdef","featureGuid":"invalid"}""", "invalid_arguments");
        AssertErr(eng, "ability_toggle", """{"session":"0123456789abcdef0123456789abcdef","area":"0123456789abcdef0123456789abcdef","actionId":"0123456789abcdef0123456789abcdef","instance":"h1","abilityGuid":"not-a-guid","desiredState":"on"}""", "invalid_arguments");
        AssertErr(eng, "ability_toggle", """{"session":"0123456789abcdef0123456789abcdef","area":"0123456789abcdef0123456789abcdef","actionId":"0123456789abcdef0123456789abcdef","instance":"h1","abilityGuid":"4252c9d9a25549146b8683c5ea45e14e","desiredState":"maybe"}""", "invalid_arguments");
        AssertErr(eng, "mod_toggle", """{"session":"0123456789abcdef0123456789abcdef","area":"0123456789abcdef0123456789abcdef","actionId":"0123456789abcdef0123456789abcdef","modId":"PathfinderBridge","desiredState":"off"}""", "invalid_arguments");
        AssertErr(eng, "ui_probe", """{"session":"0123456789abcdef0123456789abcdef","area":"0123456789abcdef0123456789abcdef","actionId":"0123456789abcdef0123456789abcdef","selector":{}}""", "invalid_arguments");
        AssertErr(eng, "ui_act", """{"session":"0123456789abcdef0123456789abcdef","area":"0123456789abcdef0123456789abcdef","actionId":"0123456789abcdef0123456789abcdef","action":"eval_code"}""", "invalid_arguments");

        // 3. CLI and MCP return identical payload structure
        string callReply = srv.HandleLine("""{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"pfkit_list","arguments":{}}}""")!;
        using var callDoc = JsonDocument.Parse(callReply);
        var mcpStruct = callDoc.RootElement.GetProperty("result").GetProperty("structuredContent").GetRawText();
        using var emptyObj = JsonDocument.Parse("{}");
        var cliStruct = JsonSerializer.Serialize(eng.Invoke("pfkit_list", emptyObj.RootElement), ToolkitEngine.JsonOptions);
        if (mcpStruct != cliStruct)
            throw new Exception("CLI and MCP list payloads diverged");

        // 4. pfkit_snapshot get & compare: CLI/MCP parity, recruitment diff, staleness, partial flag
        string sess = "11111111111111111111111111111111";
        string snapA = "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa";
        string snapB = "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb";
        string snapDir = Path.Combine(tempRoot, "artifacts", "bridge", sess, "snapshots");
        Directory.CreateDirectory(snapDir);
        File.WriteAllText(Path.Combine(snapDir, snapA + ".json"), """
            {"snapshotId":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","protocolVersion":1,"adapter":"WotR","gameVersion":"2.7.0x","session":"11111111111111111111111111111111","area":"bad465e5404604346bdf71ef50b3299a","gameId":"g1","partyFrame":100,"areaFrame":101,"capturedAtUtc":"2026-12-23T00:00:00Z","partial":false,"issues":[],"party":{"heroId":"h1","count":1,"portraits":["h1"],"roster":[{"role":"hero","name":"Hero","guid":"10000000000000000000000000000001","originalGuid":"10000000000000000000000000000001","instance":"h1","raceGuid":"fd188bb7bb0002e49863aec93bfb9d99","portrait":{"id":"fox_portrait","customId":"fox_portrait","isCustom":true,"hasSmallSprite":true,"uiSpriteId":101,"uiMatchesUnit":true},"buffs":[],"activatableAbilities":[{"guid":"4252c9d9a25549146b8683c5ea45e14e","name":"ChangeShapeKitsuneToggleAbility","isOn":false,"isStarted":false,"isAvailable":true,"hasIcon":true,"isCustomIcon":true,"iconId":201}],"handSet":0,"equipment":[{"slot":"PrimaryHand0","occupied":true,"guid":"20000000000000000000000000000002"}]}],"issues":[]},"areaUnits":{"bridgeSnapshot":"s1","total":2,"skipped":0,"items":[{"guid":"10000000000000000000000000000001","originalGuid":"10000000000000000000000000000001","instance":"h1","x":10,"y":0,"z":10,"orientation":0,"active":true,"playerFaction":true},{"guid":"9d0e8767d8ae4536b0667a9cb71644bc","originalGuid":"9d0e8767d8ae4536b0667a9cb71644bc","instance":"npc1","x":12,"y":0,"z":10,"orientation":90,"active":true,"playerFaction":false}]}}
            """);
        File.WriteAllText(Path.Combine(snapDir, snapB + ".json"), """
            {"snapshotId":"bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb","protocolVersion":1,"adapter":"WotR","gameVersion":"2.7.0x","session":"11111111111111111111111111111111","area":"bad465e5404604346bdf71ef50b3299a","gameId":"g1","partyFrame":200,"areaFrame":201,"capturedAtUtc":"2026-12-23T00:01:00Z","partial":true,"issues":["party:portraits_unavailable"],"party":{"heroId":"h1","count":2,"portraits":null,"roster":[{"role":"hero","name":"Hero","guid":"10000000000000000000000000000001","originalGuid":"10000000000000000000000000000001","instance":"h1","raceGuid":"fd188bb7bb0002e49863aec93bfb9d99","portrait":{"id":"human_portrait","customId":"human_portrait","isCustom":true,"hasSmallSprite":true,"uiSpriteId":102,"uiMatchesUnit":true},"buffs":[{"guid":"ee6c7f5437a57ad48aaf47320129df33","name":"KitsunePolymorphBuff","hasIcon":true,"isCustomIcon":true,"iconId":202}],"activatableAbilities":[{"guid":"4252c9d9a25549146b8683c5ea45e14e","name":"ChangeShapeKitsuneToggleAbility","isOn":true,"isStarted":true,"isAvailable":true,"hasIcon":true,"isCustomIcon":true,"iconId":202}],"handSet":1,"equipment":[{"slot":"PrimaryHand0","occupied":false,"guid":null}]},{"role":"party","name":"Sentry","guid":"4000eeeec53b4122aa8e8b893e3ca048","originalGuid":"4000eeeec53b4122aa8e8b893e3ca048","instance":"c1","handSet":0,"equipment":[]}],"issues":["portraits_unavailable"]},"areaUnits":{"bridgeSnapshot":"s2","total":3,"skipped":0,"items":[{"guid":"10000000000000000000000000000001","originalGuid":"10000000000000000000000000000001","instance":"h1","x":11,"y":0,"z":10,"orientation":45,"active":true,"playerFaction":true},{"guid":"9d0e8767d8ae4536b0667a9cb71644bc","originalGuid":"9d0e8767d8ae4536b0667a9cb71644bc","instance":"npc1","x":12,"y":0,"z":10,"orientation":90,"active":false,"playerFaction":false},{"guid":"4000eeeec53b4122aa8e8b893e3ca048","originalGuid":"4000eeeec53b4122aa8e8b893e3ca048","instance":"c1","x":12,"y":0,"z":10,"orientation":90,"active":true,"playerFaction":true}]}}
            """);
        string cmpArgs = $$"""{"action":"compare","session":"{{sess}}","before":"{{snapA}}","after":"{{snapB}}"}""";
        string mcpCmpReply = srv.HandleLine($$$"""{"jsonrpc":"2.0","id":4,"method":"tools/call","params":{"name":"pfkit_snapshot","arguments":{{{cmpArgs}}}}}""")!;
        using var mcpCmpDoc = JsonDocument.Parse(mcpCmpReply);
        var mcpCmpRaw = mcpCmpDoc.RootElement.GetProperty("result").GetProperty("structuredContent").GetRawText();
        using var cmpArgsDoc = JsonDocument.Parse(cmpArgs);
        var cliCmpRaw = JsonSerializer.Serialize(eng.Invoke("pfkit_snapshot", cmpArgsDoc.RootElement), ToolkitEngine.JsonOptions);
        if (mcpCmpRaw != cliCmpRaw)
            throw new Exception("CLI and MCP pfkit_snapshot compare payloads diverged");
        using var cmpDataDoc = JsonDocument.Parse(cliCmpRaw);
        var cmpData = cmpDataDoc.RootElement.GetProperty("data");
        if (!cmpData.GetProperty("partial").GetBoolean() ||
            !cmpData.GetProperty("before").GetProperty("live").GetProperty("stale").GetBoolean() ||
            cmpData.GetProperty("partyDiff").GetProperty("joined").GetArrayLength() != 1 ||
            cmpData.GetProperty("partyDiff").GetProperty("equipmentChanged").GetArrayLength() != 1 ||
            cmpData.GetProperty("partyDiff").GetProperty("portraitChanged").GetArrayLength() != 1 ||
            cmpData.GetProperty("partyDiff").GetProperty("buffsChanged").GetArrayLength() != 1 ||
            cmpData.GetProperty("partyDiff").GetProperty("abilitiesChanged").GetArrayLength() != 1 ||
            cmpData.GetProperty("unitsDiff").GetProperty("spawnedTotal").GetInt32() != 1 ||
            cmpData.GetProperty("unitsDiff").GetProperty("changedTotal").GetInt32() != 2)
            throw new Exception("Unexpected pfkit_snapshot compare diff: " + cliCmpRaw);

        Console.WriteLine("PASS mcp handshake, schemas, validation, path guards, cli parity, snapshot compare");
        return 0;
    }
    finally
    {
        try { Directory.Delete(tempRoot, true); } catch { /* ignore */ }
    }
}
