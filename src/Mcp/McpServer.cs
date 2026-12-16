using System.Text;
using System.Text.Json;

namespace PathfinderToolkit.Mcp;

public sealed class McpServer
{
    public const string ServerName = "pathfinder-toolkit-mcp";
    public const string ServerVersion = "0.1.1";
    public const string DefaultProtocolVersion = "2025-03-26";

    private static readonly HashSet<string> SupportedProtocols = new(StringComparer.Ordinal)
    {
        "2024-11-05",
        "2025-03-26",
        "2025-06-18"
    };

    private readonly ToolkitEngine _engine;
    private readonly TextReader _input;
    private readonly TextWriter _output;

    public McpServer(ToolkitEngine engine, TextReader input, TextWriter output)
    {
        _engine = engine;
        _input = input;
        _output = output;
    }

    public int Run()
    {
        string? line;
        while ((line = _input.ReadLine()) is not null)
        {
            if (string.IsNullOrWhiteSpace(line))
                continue;

            string? reply = HandleLine(line);
            if (reply is not null)
            {
                _output.WriteLine(reply);
                _output.Flush();
            }
        }
        return 0;
    }

    public string? HandleLine(string line)
    {
        JsonDocument doc;
        try
        {
            doc = JsonDocument.Parse(line);
        }
        catch (JsonException ex)
        {
            return SerializeError(null, -32700, "Parse error: " + ex.Message);
        }

        using (doc)
        {
            var root = doc.RootElement;
            if (root.ValueKind != JsonValueKind.Object)
                return SerializeError(null, -32600, "Invalid Request");

            bool hasId = root.TryGetProperty("id", out var idEl);
            if (!root.TryGetProperty("jsonrpc", out var version) || version.ValueKind != JsonValueKind.String || !version.ValueEquals("2.0") ||
                (hasId && idEl.ValueKind is not (JsonValueKind.Number or JsonValueKind.String)))
                return SerializeError(null, -32600, "Invalid Request");
            JsonElement? id = hasId ? idEl.Clone() : null;

            if (!root.TryGetProperty("method", out var methodEl) || methodEl.ValueKind != JsonValueKind.String)
                return SerializeError(id, -32600, "Missing method");

            string method = methodEl.GetString()!;
            JsonElement? @params = root.TryGetProperty("params", out var pEl) ? pEl : null;

            // Notifications do not receive responses.
            if (!hasId)
                return null;

            return method switch
            {
                "initialize" => HandleInitialize(id, @params),
                "ping" => SerializeResult(id, new { }),
                "tools/list" => SerializeResult(id, new { tools = BuildToolDefinitions() }),
                "tools/call" => HandleToolsCall(id, @params),
                _ => SerializeError(id, -32601, $"Method not found: {method}")
            };
        }
    }

    private static string HandleInitialize(JsonElement? id, JsonElement? @params)
    {
        string version = DefaultProtocolVersion;
        if (@params is { ValueKind: JsonValueKind.Object } p &&
            p.TryGetProperty("protocolVersion", out var v) &&
            v.ValueKind == JsonValueKind.String &&
            SupportedProtocols.Contains(v.GetString()!))
        {
            version = v.GetString()!;
        }

        return SerializeResult(id, new
        {
            protocolVersion = version,
            capabilities = new
            {
                tools = new { listChanged = false }
            },
            serverInfo = new
            {
                name = ServerName,
                version = ServerVersion
            }
        });
    }

    private string HandleToolsCall(JsonElement? id, JsonElement? @params)
    {
        if (@params is not { ValueKind: JsonValueKind.Object } p ||
            !p.TryGetProperty("name", out var nameEl) || nameEl.ValueKind != JsonValueKind.String)
        {
            return SerializeError(id, -32602, "Missing tool name.");
        }

        string name = nameEl.GetString()!;
        JsonElement? args = p.TryGetProperty("arguments", out var argsEl) ? argsEl : null;
        ToolResult result = _engine.Invoke(name, args);
        string text = JsonSerializer.Serialize(result, ToolkitEngine.JsonOptions);

        return SerializeResult(id, new
        {
            content = new[] { new { type = "text", text } },
            structuredContent = result,
            isError = !result.ok
        });
    }

    public static object[] BuildToolDefinitions() =>
    [
        new
        {
            name = "pfkit_status",
            description = "Inspect Wrath.exe process state, active Bridge session, active run, or a specific runId.",
            annotations = new { readOnlyHint = true, destructiveHint = false, idempotentHint = true, openWorldHint = false },
            inputSchema = new
            {
                type = "object",
                additionalProperties = false,
                properties = new
                {
                    runId = new { type = "string", pattern = "^[a-f0-9]{32}$", description = "Optional 32-char lowercase hex scenario run ID." }
                }
            }
        },
        new
        {
            name = "pfkit_list",
            description = "List scenarios and local test copies. Use only saves with status indexed and select by id, never by position.",
            annotations = new { readOnlyHint = true, destructiveHint = false, idempotentHint = true, openWorldHint = false },
            inputSchema = new
            {
                type = "object",
                additionalProperties = false,
                properties = new
                {
                    limit = new { type = "integer", minimum = 1, maximum = 100, @default = 20, description = "Maximum saves to return." },
                    offset = new { type = "integer", minimum = 0, @default = 0, description = "Pagination offset." }
                }
            }
        },
        new
        {
            name = "pfkit_run",
            description = "Build and temporarily deploy the test mod, launch WotR via Steam and test a local save copy. Returns runId. Supply a unique requestKey and reuse it on reconnect. Only one run at a time.",
            annotations = new { readOnlyHint = false, destructiveHint = false, idempotentHint = false, openWorldHint = false },
            inputSchema = new
            {
                type = "object",
                additionalProperties = false,
                required = new[] { "scenario", "saveId" },
                properties = new
                {
                    scenario = new { type = "string", @enum = new[] { "token" }, description = "Known scenario ID (currently 'token')." },
                    saveId = new { type = "string", pattern = "^[A-F0-9]{64}$", description = "SHA256 ID of a verified .zks copy in artifacts/saves." },
                    maxAttempts = new { type = "integer", minimum = 1, maximum = 2, @default = 1, description = "Maximum attempts for transient infrastructure failures." },
                    negative = new { type = "boolean", @default = false, description = "Run negative assertion scenario (expect 2, get 1)." },
                    requestKey = new { type = "string", pattern = "^[a-zA-Z0-9._-]{1,64}$", description = "Optional idempotency key bound to request parameters." },
                    owner = new { type = "string", pattern = "^[a-zA-Z0-9._-]{1,64}$", description = "Optional client owner identifier used to guard cancellation." }
                }
            }
        },
        new
        {
            name = "pfkit_wait",
            description = "Wait up to timeoutSeconds (1..30) for completion. On timedOut, poll the same runId again. Waiting never cancels the run.",
            annotations = new { readOnlyHint = true, destructiveHint = false, idempotentHint = true, openWorldHint = false },
            inputSchema = new
            {
                type = "object",
                additionalProperties = false,
                required = new[] { "runId" },
                properties = new
                {
                    runId = new { type = "string", pattern = "^[a-f0-9]{32}$", description = "32-char lowercase hex scenario run ID." },
                    timeoutSeconds = new { type = "integer", minimum = 1, maximum = 30, @default = 5, description = "Bounded wait duration in seconds." }
                }
            }
        },
        new
        {
            name = "pfkit_cancel",
            description = "Request graceful cancellation using the original owner. Wait for terminal status and check report.cleanup before assuming rollback.",
            annotations = new { readOnlyHint = false, destructiveHint = false, idempotentHint = true, openWorldHint = false },
            inputSchema = new
            {
                type = "object",
                additionalProperties = false,
                required = new[] { "runId" },
                properties = new
                {
                    runId = new { type = "string", pattern = "^[a-f0-9]{32}$", description = "32-char lowercase hex scenario run ID." },
                    owner = new { type = "string", pattern = "^[a-zA-Z0-9._-]{1,64}$", description = "Client owner identifier matching the run creator." }
                }
            }
        },
        new
        {
            name = "pfkit_report",
            description = "Read status, cleanup and relative artifact links. ok means the call succeeded. For a successful test require status passed and cleanup true. With attempt, status refers to that attempt and runStatus to the whole run.",
            annotations = new { readOnlyHint = true, destructiveHint = false, idempotentHint = true, openWorldHint = false },
            inputSchema = new
            {
                type = "object",
                additionalProperties = false,
                required = new[] { "runId" },
                properties = new
                {
                    runId = new { type = "string", pattern = "^[a-f0-9]{32}$", description = "32-char lowercase hex scenario run ID." },
                    attempt = new { type = "integer", minimum = 1, maximum = 2, description = "Optional attempt number (defaults to latest)." }
                }
            }
        }
    ];

    private static string SerializeResult(JsonElement? id, object result) =>
        JsonSerializer.Serialize(new { jsonrpc = "2.0", id, result }, ToolkitEngine.JsonOptions);

    private static string SerializeError(JsonElement? id, int code, string message) =>
        JsonSerializer.Serialize(new { jsonrpc = "2.0", id, error = new { code, message } });
}
