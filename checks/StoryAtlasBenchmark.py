"""Benchmark Story Atlas SQLite snapshots and query latency for WotR and Kingmaker (25.4.1).

Run with Python 3.13:
    py -3.13 -B checks/StoryAtlasBenchmark.py
Pass --measure-build to also benchmark fresh isolated builds in a temp directory (takes ~3.5 min total).
"""
import argparse
import ctypes
from ctypes import wintypes
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src/Metadata"))
import story_atlas as sa  # noqa: E402
import story_viewer as sv  # noqa: E402


def peak_memory() -> int:
    class Counters(ctypes.Structure):
        _fields_ = [("cb", wintypes.DWORD), ("faults", wintypes.DWORD)] + [
            (name, ctypes.c_size_t) for name in
            ("peak", "working", "paged_peak", "paged", "nonpaged_peak", "nonpaged", "pagefile", "pagefile_peak")
        ]
    c = Counters()
    c.cb = ctypes.sizeof(c)
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.GetCurrentProcess.restype = wintypes.HANDLE
    kernel.K32GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.POINTER(Counters), wintypes.DWORD]
    if not kernel.K32GetProcessMemoryInfo(kernel.GetCurrentProcess(), ctypes.byref(c), c.cb):
        raise ctypes.WinError(ctypes.get_last_error())
    return int(c.peak)


def bench(fn, iterations: int) -> dict:
    times = []
    for _ in range(iterations):
        t0 = time.perf_counter()
        fn()
        times.append((time.perf_counter() - t0) * 1000.0)
    return {
        "count": iterations,
        "min_ms": round(min(times), 2),
        "mean_ms": round(sum(times) / len(times), 2),
        "max_ms": round(max(times), 2),
    }


def measure_game(game: str, measure_build: bool = False) -> dict:
    st = sa.status(game)
    db_file = sa.CACHE / f"{game}.sqlite"
    assert db_file.is_file(), f"Missing snapshot for {game}: {db_file}"

    if game == "WOTR":
        dlg_small, dlg_hub, quest_id, search_q = "MeetCamelia", "Dialogue_Arueshalae_Main", "ArueshalaeQ3_WhatYouDreamOf_Quest", "Камелия"
    else:
        dlg_small, dlg_hub, quest_id, search_q = "OlegSvetlana_AfterBattleDialog", "BookEvent_Boasting", "SeedsOfLife", "Oleg"

    queries = {
        "status": bench(lambda: sa.status(game), 20),
        "catalog": bench(lambda: sa.query_catalog(game, kind="quest", limit=30), 15),
        "dialog_small": bench(lambda: sa.query_dialog(game, dlg_small, detail="standard", limit=60), 15),
        "dialog_hub_page": bench(lambda: sa.query_dialog(game, dlg_hub, detail="skeleton", limit=40), 15),
        "dialog_graph_web": bench(lambda: sv.dispatch({"action": "dialog_graph", "game": game, "guid": dlg_hub}), 10),
        "quest": bench(lambda: sa.query_quest(game, quest_id, detail="standard", limit=30), 15),
        "quest_map_web": bench(lambda: sv.dispatch({"action": "quest_map", "game": game, "guid": quest_id}), 10),
        "search": bench(lambda: sa.query_search(game, search_q, limit=20), 10),
        "impact": bench(lambda: sa.query_impact(game, quest_id, limit=20), 15),
        "reactivity": bench(lambda: sa.query_reactivity(game, category="alignment", limit=20), 15),
        "hooks": bench(lambda: sa.query_hooks(game, dialog=dlg_small, limit=20), 15),
    }

    res = {
        "game": game,
        "revision": st["revision"],
        "built_utc": st.get("built_utc"),
        "index_bytes": db_file.stat().st_size,
        "counts": st.get("counts") or {},
        "queries": queries,
        "peak_working_set_bytes": peak_memory(),
    }

    if measure_build:
        old_cache = sa.CACHE
        with TemporaryDirectory(prefix=f"pfkit-sa-bench-{game}-") as tmp:
            sa.CACHE = Path(tmp)
            try:
                t0 = time.perf_counter()
                built = sa.build(game)
                res["fresh_build_seconds"] = round(time.perf_counter() - t0, 2)
                assert built["revision"] == st["revision"]
            finally:
                sa.CACHE = old_cache
    return res


def main():
    parser = argparse.ArgumentParser(description="Benchmark Story Atlas snapshots and queries")
    parser.add_argument("--measure-build", action="store_true", help="Also run fresh isolated builds in temp dir")
    opts = parser.parse_args()

    results = [measure_game(g, measure_build=opts.measure_build) for g in ("WOTR", "KM")]
    out = ROOT / "artifacts/story-atlas/acceptance-benchmark.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
    for r in results:
        mb = r["index_bytes"] / (1024 * 1024)
        q = r["queries"]
        print(
            f"{r['game']}: {mb:.1f} MB | rev {r['revision'][:8]} | "
            f"dialog_hub={q['dialog_hub_page']['mean_ms']}ms | "
            f"dialog_graph={q['dialog_graph_web']['mean_ms']}ms | "
            f"quest_map={q['quest_map_web']['mean_ms']}ms | "
            f"search={q['search']['mean_ms']}ms | "
            f"impact={q['impact']['mean_ms']}ms"
        )


if __name__ == "__main__":
    main()
