"""Compare paired WotR observations from the same starting saves before accepting an update."""
import argparse
from hashlib import file_digest
import json
from pathlib import Path
import sys
from zipfile import BadZipFile

ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / "artifacts/marathon"
sys.path.insert(0, str(ROOT / "src/Metadata"))
import companion_package as package
from companion_project import read_project
from companion_state import snapshot


def read(path):
    return json.loads(path.read_bytes())


def local(name, root=REPORTS):
    path = (root / name).resolve()
    if path.parent != root.resolve():
        raise ValueError(f"Expected a local evidence folder under {root}: {name}")
    return path


def confirm_load(evidence, archive):
    # A plain WotR save has no UMM mod list. Verify the package actually loaded in this session.
    owner, version = archive["id"], archive["version"]
    with (evidence / "Player.log").open(encoding="utf-8-sig", errors="replace") as lines:
        events = [line.strip() for line in lines if line.startswith(f"[{owner}] ")]
    if (events.count(f"[{owner}] Version '{version}'. Loading.") != 1 or
            events.count(f"[{owner}] Active.") != 1 or
            sum(e.startswith(f"[{owner}] Registered {owner}_Companion ") for e in events) != 1):
        raise ValueError(f"{evidence.name}: missing or ambiguous registration for {owner} {version}")


def check_case(folder, archive, save, dependencies):
    session = (folder / "session.id").read_text(encoding="utf-8-sig").strip()
    evidence = local(session, ROOT / "artifacts/bridge")
    run = read(evidence / "run.json")
    if run["saveId"] != save or run["key"] != session or not (evidence / "after.csv").exists():
        raise ValueError(f"{session}: different input or pending recovery")
    bridge = run["hashes"]["PathfinderBridge.dll"].lower()
    if dependencies.setdefault("PathfinderBridge.dll", bridge) != bridge:
        raise ValueError(f"{session}: Bridge changed between play and reload")
    hashes = read(folder / (archive["id"] + ".json"))
    if {Path(k).as_posix(): v.lower() for k, v in hashes.items()} != archive["files"]:
        raise ValueError(f"{session}: installed files differ from archive")
    package.verify_installed(folder / archive["id"], archive)
    confirm_load(evidence, archive)
    return session


def observe(project, archive, name):
    folder = local(name)
    dependencies = {}
    if (folder / "absent.json").exists():
        session = (folder / "session.id").read_text(encoding="utf-8-sig").strip()
        save = read(local(session, ROOT / "artifacts/bridge") / "run.json")["saveId"]
        output = (folder / "output.id").read_text(encoding="utf-8-sig").strip()
        sessions = [check_case(folder, archive, save, dependencies)]
        roster, units = read(folder / "absent.json"), read(folder / "units.json")["units"]
        ids = project["guids"]
        if (not roster["isolated"] or not units or any(u["originalGuid"] == ids["Companion"] for u in roster["roster"])
                or any(u["guid"] in (ids["Companion"], ids["MeetingNpc"]) for u in units)):
            raise ValueError("Departure not confirmed")
        observations = {"departed": True}
    else:
        result = read(folder / "result.json")
        if result["status"] == "skipped":
            raise FileNotFoundError(f"{name}: skipped {result.get('reason')}")
        if result["status"] != "passed" or len(result["cases"]) != 2:
            raise ValueError(f"{name}: {result.get('node')} {result.get('reason', result['status'])}")
        save, output = result["input"], result["output"]
        hashes = {r["name"]: r["sha256"].lower() for r in result["dependencies"]}
        for key in ("Assembly-CSharp.dll", "UnityModManager.dll", "0Harmony.dll", "PathfinderMcp.dll"):
            dependencies[key] = hashes[key]
        for key in ("Compatibility.json", archive["id"] + ".dll"):
            if hashes[key] != archive["files"][key]:
                raise ValueError(f"{name}: {key} changed after preflight")
        sessions = [check_case(local(case), archive, slot, dependencies)
                    for case, slot in zip(result["cases"], (save, output))]
        if sessions != result["sessions"]:
            raise ValueError("Session mismatch")
        rows = (folder / "observations.jsonl").read_text(encoding="utf-8-sig").splitlines()
        responses = [json.loads(row)["data"] for row in rows]
        answers = [[v["cue"], v["answers"]] for v in responses if v.get("active") and "answers" in v]
        if not answers or not result["completed"]:
            raise ValueError("Missing observed dialogue")
        observations = dict(completed=result["completed"], options=answers, money=result.get("money"))
    try:
        snapshot(project, save)  # Verify the original copy and its hash, even for a finished report.
        state = snapshot(project, output)
    except ValueError as exc:
        if str(exc).startswith("not found: save "):
            raise FileNotFoundError(str(exc)) from exc
        raise
    if state["status"] == "different_project" or state["installedVersion"] not in (None, archive["version"]):
        raise ValueError(f"{name}: wrong saved version")
    if observations.get("departed") and state["actor"]["role"] != "ExCompanion":
        raise ValueError(f"{name}: unexpected party after departure")
    observations["dependencies"] = dependencies
    for key in ("area", "actor", "flags", "quests", "objectives", "answers", "cues", "banters"):
        observations[key] = state[key]
    return dict(input=save, output=output, sessions=sessions, version=archive["version"],
                versionInSave=state["installedVersion"], observed=observations)


def compare(a, b):
    if a["input"] != b["input"]:
        raise ValueError("A and B must start from the same copy")
    changes = []
    for key in sorted(a["observed"].keys() | b["observed"].keys()):
        x, y = a["observed"].get(key), b["observed"].get(key)
        if x != y:
            if isinstance(x, dict) and isinstance(y, dict):
                changes.extend(f"{key}.{k}" for k in sorted(x.keys() | y.keys()) if x.get(k) != y.get(k))
            else:
                changes.append(key)
    return changes


def evaluate(project, old, new, pairs):
    package.check_update(old, new)
    if project["owner"] != new["id"] or project["version"] != new["version"] or project["guids"] != new["layout"]["guids"]:
        raise ValueError("B archive does not match project")
    report = dict(owner=new["id"], versions=[old["version"], new["version"]], verified=[], gaps=[], blocked=[])
    for left, right in pairs:
        pair = dict(names=[left, right])
        try:
            pair["a"] = observe(project, old, left)
            pair["b"] = observe(project, new, right)
            pair["changes"] = compare(pair["a"], pair["b"])
            report["blocked" if pair["changes"] else "verified"].append(pair)
        except FileNotFoundError as exc:
            report["gaps"].append(dict(pair, reason=str(exc)))
        except (ValueError, KeyError, TypeError, OSError) as exc:
            report["blocked"].append(dict(pair, reason=str(exc)))
    report["status"] = "blocked" if report["blocked"] else "incomplete" if report["gaps"] else "matched"
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("archives", nargs=2, type=Path, metavar="ZIP")
    parser.add_argument("--pair", nargs=2, action="append", required=True, metavar=("REPORT_A", "REPORT_B"))
    args = parser.parse_args()
    archives = []
    for path in args.archives:
        try:
            archives.append(package.unpack(path))
        except (BadZipFile, ValueError) as exc:
            raise ValueError(f"{path.name}: {exc}") from exc
    report = evaluate(read_project(args.manifest.resolve()), *archives, args.pair)
    with args.archives[0].open("rb") as a, args.archives[1].open("rb") as b:
        report["sha256"] = [file_digest(f, "sha256").hexdigest() for f in (a, b)]
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0 if report["status"] == "matched" else 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, KeyError, TypeError) as error:
        sys.exit(f"Blocked: {error}")
