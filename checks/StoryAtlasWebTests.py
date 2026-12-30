"""HTTP server, API, security, offline-only, and lifecycle tests for Story Atlas web UI (25.3.1). Run with Python 3.13."""
from contextlib import contextmanager
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
import time
import unittest
from unittest.mock import patch
import urllib.error
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src/Metadata"))
import story_atlas as sa  # noqa: E402
import story_viewer as sv  # noqa: E402

UI_DIR = ROOT / "src/Metadata/story_atlas_ui"


@contextmanager
def run_viewer(profile=None):
    proc = subprocess.Popen(
        [sys.executable, "-B", str(ROOT / "src/Metadata/story_viewer.py"), "--no-open"],
        env={**os.environ, "LOCALAPPDATA": profile} if profile else None,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
    )
    try:
        url = proc.stdout.readline().strip()
        assert url.startswith("http://127.0.0.1:") and url.endswith("/"), f"Bad URL: {url!r}"
        yield proc, url
    finally:
        if proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
        if proc.stdout:
            proc.stdout.close()
        if proc.stderr:
            proc.stderr.close()


def http_get(url: str):
    req = urllib.request.Request(url, method="GET")
    with urllib.request.urlopen(req, timeout=5) as resp:
        return resp.status, dict(resp.headers), resp.read()


def http_post(url: str, payload: dict, origin: str | None = None):
    data = json.dumps(payload).encode("utf-8")
    headers = {"Content-Type": "application/json"}
    if origin is not None:
        headers["Origin"] = origin
    req = urllib.request.Request(url, data=data, headers=headers, method="POST")
    with urllib.request.urlopen(req, timeout=10) as resp:
        return resp.status, json.loads(resp.read().decode("utf-8"))


class StoryAtlasWebTests(unittest.TestCase):
    def test_offline_assets_have_no_external_urls(self):
        for name in ("index.html", "app.css", "language.js", "save_overlay.js", "graph.js", "inspector.js", "app.js"):
            text = (UI_DIR / name).read_text(encoding="utf-8")
            cleaned = text.replace("http://www.w3.org/2000/svg", "")
            self.assertNotRegex(cleaned, r"https?://", f"External URL found in {name}")
        # Strict CSP style-src 'self': ensure no inline style attributes in HTML or JS
        self.assertNotRegex((UI_DIR / "index.html").read_text(encoding="utf-8"), r"\bstyle\s*=")
        for js in ("language.js", "save_overlay.js", "graph.js", "inspector.js", "app.js"):
            self.assertNotRegex((UI_DIR / js).read_text(encoding="utf-8"), r"\bstyle\s*:")

    def test_ui_language_is_guarded_and_survives_a_server_restart(self):
        with TemporaryDirectory() as profile:
            with run_viewer(profile) as (_, url):
                origin = "/".join(url.split("/")[:3])
                self.assertIn(b'<html lang="ru" data-theme="dark"', http_get(url)[2])
                change = {"action": "ui_language", "locale": "en"}
                for untrusted in (None, "http://evil.example"):
                    with self.assertRaises(urllib.error.HTTPError) as err:
                        http_post(url + "api", change, origin=untrusted)
                    self.assertEqual(err.exception.code, 403)
                for bad in ({"locale": "en-us"}, {"locale": None}, {"path": "other"}):
                    _, reply = http_post(url + "api", {**change, **bad}, origin)
                    self.assertFalse(reply["ok"])
                self.assertEqual(list(Path(profile).iterdir()), [])
                _, reply = http_post(url + "api", change, origin)
                self.assertEqual(reply, {"ok": True, "data": "en"})
            with run_viewer(profile) as (_, url):
                self.assertIn(b'<html lang="en" data-theme="dark"', http_get(url)[2])

    def test_ui_language_write_failure_keeps_atlas_available(self):
        with TemporaryDirectory() as tmp:
            blocked = Path(tmp) / "not-a-folder"
            blocked.write_text("unchanged", encoding="ascii")
            with run_viewer(str(blocked)) as (_, url):
                origin = "/".join(url.split("/")[:3])
                _, reply = http_post(url + "api", {"action": "ui_language", "locale": "en"}, origin)
                self.assertFalse(reply["ok"])
                self.assertIn(b'<html lang="ru" data-theme="dark"', http_get(url)[2])
                self.assertEqual(blocked.read_text(encoding="ascii"), "unchanged")

    def test_missing_one_game_degrades_gracefully(self):
        with TemporaryDirectory() as tmp:
            fake_cache = Path(tmp)
            with patch.object(sa, "CACHE", fake_cache):
                res = sv.dispatch({"action": "status"})
                self.assertFalse(res["games"]["WOTR"]["available"])
                self.assertFalse(res["games"]["KM"]["available"])
                self.assertIn("WOTR build", res["games"]["WOTR"]["buildCommand"])
                self.assertIn("KM build", res["games"]["KM"]["buildCommand"])

    def test_live_server_security_api_and_shutdown(self):
        with run_viewer() as (proc, base_url):
            origin = base_url.split("/", 3)[:3]
            origin_str = "/".join(origin)
            api_url = base_url + "api"

            # 1. Static HTML, CSS, JS + strict CSP
            code, headers, html = http_get(base_url)
            self.assertEqual(code, 200)
            csp = headers.get("Content-Security-Policy", "")
            self.assertIn("default-src 'none'", csp)
            self.assertIn("frame-ancestors 'none'", csp)
            self.assertIn("Сюжетный Атлас", html.decode("utf-8"))

            for asset in ("app.css", "save.js", "language.js", "save_overlay.js", "graph.js", "inspector.js", "app.js"):
                acode, _, abody = http_get(base_url + "assets/" + asset)
                self.assertEqual(acode, 200)
                self.assertGreater(len(abody), 500)

            # 2. Security guards: bad route, path traversal, missing Origin -> 404 / 403
            with self.assertRaises(urllib.error.HTTPError) as e1:
                http_get(origin_str + "/wrong-token/")
            self.assertEqual(e1.exception.code, 404)

            with self.assertRaises(urllib.error.HTTPError) as e2:
                http_get(base_url + "assets/..%2Fstory_viewer.py")
            self.assertEqual(e2.exception.code, 404)

            with self.assertRaises(urllib.error.HTTPError) as e3:
                http_post(api_url, {"action": "status"}, origin="http://evil.example")
            self.assertEqual(e3.exception.code, 403)

            # 3. API: status, tree, act_items, search (RU + EN), quest_map, dialog, impact (WOTR + KM)
            _, st = http_post(api_url, {"action": "status"}, origin=origin_str)
            self.assertTrue(st["ok"])
            self.assertTrue(st["data"]["games"]["WOTR"]["available"])
            self.assertTrue(st["data"]["games"]["KM"]["available"])

            # WOTR tree & act_items
            _, wtree = http_post(api_url, {"action": "tree", "game": "WOTR"}, origin=origin_str)
            self.assertTrue(wtree["ok"] and len(wtree["data"]["acts"]) >= 10)
            _, witems = http_post(api_url, {"action": "act_items", "game": "WOTR", "act": "companions", "category": "quest"}, origin=origin_str)
            self.assertTrue(witems["ok"] and witems["data"]["total"] >= 20)

            # KM tree (questGroup buckets) & act_items
            _, ktree = http_post(api_url, {"action": "tree", "game": "KM"}, origin=origin_str)
            self.assertTrue(ktree["ok"] and any(a["mode"] == "questGroup" for a in ktree["data"]["acts"]))
            qgroup_act = next(a["id"] for a in ktree["data"]["acts"] if a["mode"] == "questGroup")
            _, kitems = http_post(api_url, {"action": "act_items", "game": "KM", "act": qgroup_act, "category": "quest"}, origin=origin_str)
            self.assertTrue(kitems["ok"] and len(kitems["data"]["items"]) >= 1)

            # Search RU & EN in WOTR and KM
            _, s_wotr_ru = http_post(api_url, {"action": "search", "game": "WOTR", "query": "Камелия", "kind": "Cue"}, origin=origin_str)
            self.assertTrue(s_wotr_ru["ok"] and s_wotr_ru["data"]["total"] >= 10)
            _, s_wotr_en = http_post(api_url, {"action": "search", "game": "WOTR", "query": "Arueshalae", "kind": "Quest"}, origin=origin_str)
            self.assertTrue(s_wotr_en["ok"] and s_wotr_en["data"]["total"] >= 1)
            _, s_km_ru = http_post(api_url, {"action": "search", "game": "KM", "query": "Олег"}, origin=origin_str)
            self.assertTrue(s_km_ru["ok"] and s_km_ru["data"]["total"] >= 1)
            _, s_km_en = http_post(api_url, {"action": "search", "game": "KM", "query": "Oleg"}, origin=origin_str)
            self.assertTrue(s_km_en["ok"] and s_km_en["data"]["total"] >= 1)

            # Quest macro-map (WOTR + KM) -> jump to dialog -> impact
            _, qmap_w = http_post(api_url, {"action": "quest_map", "game": "WOTR", "guid": "ArueshalaeQ3_WhatYouDreamOf_Quest"}, origin=origin_str)
            self.assertTrue(qmap_w["ok"])
            qm = qmap_w["data"]
            self.assertGreaterEqual(len(qm["objectives"]), 5)
            self.assertGreaterEqual(len(qm["macroMap"]["sources"]), 1)
            self.assertGreaterEqual(len(qm["macroMap"]["states"]), 1)
            self.assertGreaterEqual(len(qm["macroMap"]["downstream"]), 1)
            self.assertGreaterEqual(len(qm["macroMap"]["edges"]), 5)

            # Jump from quest macro-map to participating dialog
            first_dlg_guid = qm["dialogs"][0]["guid"]
            _, dlg = http_post(api_url, {"action": "dialog", "game": "WOTR", "guid": first_dlg_guid}, origin=origin_str)
            self.assertTrue(dlg["ok"] and len(dlg["data"]["nodes"]) >= 1)

            # Full dialog_graph API (25.3.2): MeetCamelia, Dialogue_Arueshalae_Main (+ focusNode), BookEvent, KM
            _, g_mc = http_post(api_url, {"action": "dialog_graph", "game": "WOTR", "guid": "MeetCamelia"}, origin=origin_str)
            self.assertTrue(g_mc["ok"] and g_mc["data"]["totalNodes"] == 22)
            cue23 = next(n for n in g_mc["data"]["nodes"] if n["name"] == "Cue_0023")
            c23_edges = [e for e in g_mc["data"]["edges"] if e["from"] == cue23["id"]]
            self.assertEqual([e["order"] for e in c23_edges], [0, 1])
            self.assertTrue(all(e.get("strategy") == "First" for e in c23_edges))

            _, g_aru = http_post(api_url, {"action": "dialog_graph", "game": "WOTR", "guid": "Dialogue_Arueshalae_Main"}, origin=origin_str)
            self.assertTrue(g_aru["ok"] and g_aru["data"]["totalNodes"] >= 250)
            # 25.3.3 fields: refNames, reactivity, hooks (AnswersList_0003), condition AST on Answer_0218
            self.assertTrue(g_aru["data"]["refNames"])
            self.assertTrue(len(g_aru["data"]["reactivity"]) >= 5)
            self.assertTrue(any(h["nodeName"] == "AnswersList_0003" for h in g_aru["data"]["hooks"]))
            a218 = next(n for n in g_aru["data"]["nodes"] if n["name"] == "Answer_0218")
            self.assertTrue(a218["conditions"] and a218["conditions"][0]["ast"]["node"] == "group")

            # 25.3.3 raw_node & reactivity_overview
            _, raw_res = http_post(api_url, {"action": "raw_node", "game": "WOTR", "guid": a218["guid"]}, origin=origin_str)
            self.assertTrue(raw_res["ok"] and raw_res["data"]["guid"] == a218["guid"])
            _, react_ov = http_post(api_url, {"action": "reactivity_overview", "game": "WOTR", "category": "mythic", "limit": 20}, origin=origin_str)
            self.assertTrue(react_ov["ok"] and len(react_ov["data"]["byAct"]) >= 5 and len(react_ov["data"]["items"]) >= 1)
            _, react_km = http_post(api_url, {"action": "reactivity_overview", "game": "KM", "limit": 10}, origin=origin_str)
            self.assertTrue(react_km["ok"] and len(react_km["data"]["byCategoryScope"]) >= 3)
            _, g_aru_focus = http_post(
                api_url,
                {"action": "dialog_graph", "game": "WOTR", "guid": "Dialogue_Arueshalae_Main", "rootNode": "03ebad9587cbea0438d901a0f8df44f1"},
                origin=origin_str,
            )
            self.assertTrue(g_aru_focus["ok"] and g_aru_focus["data"]["focusNode"]["name"] == "AnswersList_0003")

            _, g_book = http_post(api_url, {"action": "dialog_graph", "game": "WOTR", "guid": "DLC1Travel_BookEvent"}, origin=origin_str)
            self.assertTrue(g_book["ok"] and any(n["kind"] == "BookPage" for n in g_book["data"]["nodes"]))
            self.assertTrue(any(e["kind"] == "success" for e in g_book["data"]["edges"]))
            self.assertTrue(any(e["kind"] == "fail" for e in g_book["data"]["edges"]))

            _, g_km = http_post(api_url, {"action": "dialog_graph", "game": "KM", "guid": "OlegSvetlana_AfterBattleDialog"}, origin=origin_str)
            self.assertTrue(g_km["ok"] and g_km["data"]["totalNodes"] >= 10)

            # KM quest macro-map
            _, qmap_k = http_post(api_url, {"action": "quest_map", "game": "KM", "guid": "SeedsOfLife"}, origin=origin_str)
            self.assertTrue(qmap_k["ok"] and len(qmap_k["data"]["objectives"]) >= 4)

            # Impact view
            first_state_guid = qm["states"][0]["guid"]
            _, imp = http_post(api_url, {"action": "impact", "game": "WOTR", "guid": first_state_guid}, origin=origin_str)
            self.assertTrue(imp["ok"] and imp["data"]["state"]["guid"] == first_state_guid)

            # 4. Graceful shutdown via quit
            _, qresp = http_post(api_url, {"action": "quit"}, origin=origin_str)
            self.assertEqual(qresp, {})
            self.assertEqual(proc.wait(timeout=5), 0)

    def test_leave_triggers_auto_shutdown(self):
        with run_viewer() as (proc, base_url):
            origin_str = "/".join(base_url.split("/", 3)[:3])
            _, resp = http_post(base_url + "api", {"action": "leave"}, origin=origin_str)
            self.assertTrue(resp["ok"])
            t0 = time.monotonic()
            rc = proc.wait(timeout=8)
            elapsed = time.monotonic() - t0
            self.assertEqual(rc, 0)
            self.assertLess(elapsed, 7.5)


if __name__ == "__main__":
    unittest.main()
