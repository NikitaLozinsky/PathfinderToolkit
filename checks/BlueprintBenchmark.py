"""Measure fresh isolated builds and cached queries without replacing project snapshots."""
import ctypes
from ctypes import wintypes
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src/Metadata"))
import blueprints as bp


def peak_memory():
    class Counters(ctypes.Structure):
        _fields_ = [("cb", wintypes.DWORD), ("faults", wintypes.DWORD)] + [
            (name, ctypes.c_size_t) for name in
            ("peak", "working", "paged_peak", "paged", "nonpaged_peak", "nonpaged", "pagefile", "pagefile_peak")]
    c = Counters()
    c.cb = ctypes.sizeof(c)
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.GetCurrentProcess.restype = wintypes.HANDLE
    kernel.K32GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.POINTER(Counters), wintypes.DWORD]
    if not kernel.K32GetProcessMemoryInfo(kernel.GetCurrentProcess(), ctypes.byref(c), c.cb):
        raise ctypes.WinError(ctypes.get_last_error())
    return c.peak


def measure(game):
    with TemporaryDirectory(prefix="pfkit-bench-") as temp:
        bp.CACHE = Path(temp)
        start = time.perf_counter()
        meta = bp.build(game)
        build = time.perf_counter() - start
        peak = peak_memory()
        start = time.perf_counter()
        cached = bp.status(game)
        reopen = time.perf_counter() - start
        assert cached["revision"] == meta["revision"]
        samples = {}
        for action, term, count in [("get", "03a9630394d10164a9410882d31572f0", 30),
                                     ("refs", "03a9630394d10164a9410882d31572f0", 30),
                                     ("search", "AidBuff", 5)]:
            times = []
            for _ in range(count):
                start = time.perf_counter()
                result = bp.query(game, action, term)
                times.append((time.perf_counter() - start) * 1000)
                assert result["items"]
            samples[action] = dict(count=count, min_ms=min(times), mean_ms=sum(times)/count, max_ms=max(times))
        root, loc = bp.sources(game)
        return dict(game=game, revision=meta["revision"], counts=meta["counts"],
                    build_seconds=build, peak_working_set_bytes=peak, reopen_ms=reopen*1000,
                    index_bytes=(bp.CACHE / (game + ".sqlite")).stat().st_size,
                    dump_bytes=sum(p.stat().st_size for p, skip in bp.files(root, ".jbp" if game == "WOTR" else ".json") if not skip),
                    localization_bytes=loc.stat().st_size if loc else 0, queries=samples)


if __name__ == "__main__":
    if len(sys.argv) > 1:
        print(json.dumps(measure(sys.argv[1])))
    else:
        results = []
        for game in ("WOTR", "KM"):
            result = subprocess.run([sys.executable, "-B", __file__, game], stdout=subprocess.PIPE, check=True, text=True)
            results.append(json.loads(result.stdout))
        out = ROOT / "artifacts/blueprints/acceptance-benchmark.json"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(results, indent=2), encoding="utf-8")
        print(out.name, json.dumps(results))
