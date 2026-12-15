using System.Text.Json.Serialization;

namespace PathfinderToolkit.Story;

public sealed class ConditionNode
{
    public string kind { get; set; } = "unknown";
    public string sourceType { get; set; } = "";
    public string? sourceNodeGuid { get; set; }
    public string? sourceNodeName { get; set; }
    public string? slot { get; set; }
    public bool not { get; set; }
    public string? operation { get; set; } // "And" | "Or" for group nodes
    public string? targetGuid { get; set; }
    public string? targetName { get; set; }
    public string? targetPath { get; set; }
    public string[]? etudeStates { get; set; }
    public string? questState { get; set; }
    public int[]? flagValues { get; set; }
    public bool? exceptSpecifiedValues { get; set; }
    public int? minValue { get; set; }
    public int? maxValue { get; set; }
    public bool? currentDialog { get; set; }
    public string? unknownReason { get; set; }
    public List<ConditionNode>? children { get; set; }
}

public sealed class ParentStep
{
    public string guid { get; set; } = "";
    public string name { get; set; } = "";
    public string type { get; set; } = "";
    public string path { get; set; } = "";
    public bool showOnce { get; set; }
    public bool showOnceCurrentDialog { get; set; }
    public string? mythicRequirement { get; set; }
    public string? alignmentRequirement { get; set; }
    public List<ConditionNode> showConditions { get; set; } = [];
    public List<ConditionNode> selectConditions { get; set; } = [];
    public List<ConditionNode> nodeConditions { get; set; } = [];
    public bool cycleDetected { get; set; }
}

public sealed class EtudeInfo
{
    public string guid { get; set; } = "";
    public string name { get; set; } = "";
    public string path { get; set; } = "";
    public string? parentGuid { get; set; }
    public string? parentName { get; set; }
    public string? linkedAreaPartGuid { get; set; }
    public string? linkedAreaPartName { get; set; }
    public string? linkedAreaPartPath { get; set; }
    public List<string> conflictingGroups { get; set; } = [];
    public List<string> triggerTypes { get; set; } = [];
    public List<ConditionNode> activationConditions { get; set; } = [];
    public bool cycleDetected { get; set; }
}

public sealed class LocationTriggerInfo
{
    public string sourceGuid { get; set; } = "";
    public string sourceName { get; set; } = "";
    public string sourceType { get; set; } = "";
    public string sourcePath { get; set; } = "";
    public string? linkedAreaPartGuid { get; set; }
    public string? linkedAreaPartName { get; set; }
    public string triggerKind { get; set; } = "";
}

public sealed class ExampleState
{
    public string label { get; set; } = "";
    public bool answerAvailable { get; set; }
    public string summary { get; set; } = "";
    public Dictionary<string, string> etudes { get; set; } = new();
    public Dictionary<string, string> quests { get; set; } = new();
    public Dictionary<string, string> objectives { get; set; } = new();
    public Dictionary<string, int?> flags { get; set; } = new();
    public List<string> selectedAnswers { get; set; } = [];
}

public sealed class BranchMap
{
    public int schemaVersion { get; set; } = 1;
    public string answerGuid { get; set; } = "";
    public string answerName { get; set; } = "";
    public string answerPath { get; set; } = "";
    public string? dialogGuid { get; set; }
    public string? dialogName { get; set; }
    public string? dialogPath { get; set; }
    public List<ParentStep> ancestry { get; set; } = [];
    public List<ConditionNode> requiredConditions { get; set; } = [];
    public List<ConditionNode> alternativeGroups { get; set; } = [];
    public List<ConditionNode> unknownConditions { get; set; } = [];
    public List<EtudeInfo> etudes { get; set; } = [];
    public List<LocationTriggerInfo> locationTriggers { get; set; } = [];
    public List<string> cyclesDetected { get; set; } = [];
    public ExampleState? availableExample { get; set; }
    public ExampleState? blockedExample { get; set; }
}

public sealed class StoryJson
{
    public static readonly System.Text.Json.JsonSerializerOptions Options = new()
    {
        WriteIndented = true,
        DefaultIgnoreCondition = JsonIgnoreCondition.WhenWritingNull
    };
}
