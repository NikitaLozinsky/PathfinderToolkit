"""Build a disposable competing patch in a temporary copy for CompanionInsert.ps1 -Step conflict."""
from pathlib import Path
import json
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src/Metadata"))
import companion_build
import companion_project

COMPETING = """using Kingmaker.Blueprints;
using Kingmaker.DialogSystem.Blueprints;

namespace LanternWarden;

public static partial class Entry
{
    static partial void OnBeforeRegister()
    {
        var branch = Story["insertions"]["GolemLens"];
        Lookup<BlueprintAnswer>((string)branch["anchor"]).NextCue.Cues.Add(
            Ref<BlueprintCueBaseReference>("64a7c6911e9548cd9dcdfd91db0a62c6"));
    }
}
"""

if __name__ == "__main__":
    with tempfile.TemporaryDirectory(dir=ROOT / "artifacts") as tmp:
        project = companion_project.create(Path(tmp) / "copy", copy_from=
            ROOT / "recipes/lantern/LanternWarden.companion.json")
        source = json.loads(project.read_bytes())
        name = "authored/Competitor.cs"
        (project.parent / name).write_text(COMPETING)
        source["extensions"].append(name)
        project.write_text(json.dumps(source))
        story_path = project.parent / source["story"]
        story = json.loads(story_path.read_bytes())
        # Offer a premature objective completion after an earlier side effect. Both must be rejected.
        story["events"]["AskFire"].update(once=False, actions=[{"add": {"Trust": 50}}, {"complete": "ReadMark"}])
        story_path.write_text(json.dumps(story))
        print(json.dumps(companion_build.build(project, ROOT / "artifacts/marathon/competing"), indent=2))
