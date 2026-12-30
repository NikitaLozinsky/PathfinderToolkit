"""Maintainer check: py -3.13 -B checks/WindowsSmoke.py <release.zip>. No installed games needed."""
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile


def windows():
    import concurrent.futures
    import http.client
    import tkinter as tk
    import webbrowser
    from urllib.parse import urlsplit
    import desktop
    import tk_ui
    import ui_language

    def fail(*args, **kwargs):
        raise AssertionError(args)

    def check_ui(window):
        window.withdraw()
        window.update_idletasks()
        assert window.toolkit_ui.lang == language
        assert window.winfo_reqwidth() > 200
        opened.append(window.title())
        window.destroy()

    def check_page(url):
        u = urlsplit(url)
        assert u.scheme == "http" and u.hostname == "127.0.0.1"
        conn = http.client.HTTPConnection(u.hostname, u.port, timeout=8)
        conn.request("GET", u.path)
        page = conn.getresponse().read().decode()
        conn.request("POST", u.path + ("api" if app == "atlas" else ""), b'{"action":"quit"}',
                     {"Origin": "http://" + u.netloc})
        assert conn.getresponse().read() == b"{}"
        conn.close()
        assert f'<html lang="{language}"' in page and 'data-theme="dark"' in page
        opened.append(app)

    tk.Tk.mainloop = check_ui
    tk_ui.MessageBox.showerror = fail
    ui_language.show_launch_error = fail
    with concurrent.futures.ThreadPoolExecutor(1) as pool:
        for language in ("en", "ru"):
            opened, tasks = [], []
            ui_language.set_locale(language)
            webbrowser.open = lambda url: tasks.append(pool.submit(check_page, url)) or True
            for app in ("", "studio", "dialog", "blueprints", "atlas"):
                sys.argv = ["desktop"] + ([app] if app else [])
                if app == "studio":
                    sys.argv.append(str(desktop.ROOT / "recipes/courier/RainCourier.companion.json"))
                assert not desktop.main()
                for task in tasks:
                    task.result(timeout=12)
            assert len(opened) == 5, opened
            print(language, opened)


def check_import(run, cli, root, work):
    """Public test fixture. A broken archive must leave the last good index intact."""
    game = work / "Example game"
    game.mkdir()
    (game / "Wrath.exe").touch()
    source = game / "blueprints.zip"
    sample = json.dumps({"AssetId": "b" * 32, "Data": {"$type": "test, Demo"}})
    index = root / "artifacts/blueprints/WOTR.sqlite"
    settings = root / "artifacts/paths.local.json"
    for issue in (None, "../outside.jbp", "bad. /demo.jbp", "aUX/a.jbp", "SAMPLE.jbp", "bad.jbp"):
        with ZipFile(source, "w") as archive:
            archive.writestr("sample.jbp", sample)
            if issue:
                archive.writestr(issue, "broken")
        try:
            run(cli, "prepare_wotr", "--game", game, capture_output=True)
        except subprocess.CalledProcessError as error:
            assert issue and ("Unsafe," in error.stderr or "Incomplete import" in error.stderr), error.stderr
        else:
            assert issue is None
            snapshot = index.read_bytes(), settings.read_bytes()
            assert not Path(json.loads(snapshot[1])["WOTR_BLUEPRINTS"]).is_absolute()
        assert snapshot == (index.read_bytes(), settings.read_bytes())
    assert not list(work.rglob("outside.jbp"))
    print("OK: local import, traversal, reserved paths, duplicates, rollback")


def test(zipfile):
    with TemporaryDirectory(prefix="Проверка Toolkit ") as tmp:
        work = Path(tmp)
        with ZipFile(zipfile) as z:
            for entry in z.namelist():
                assert entry.startswith("PathfinderToolkit/") and ".." not in Path(entry).parts
                assert not entry.lower().endswith((".local.json", ".pdb", ".sqlite", ".zks", ".jbp", ".log", ".jbp.zip"))
            z.extractall(work)
        root = work / "PathfinderToolkit"
        runtime = root / "runtime"
        env = {k: v for k, v in os.environ.items() if not k.startswith(("WOTR_", "KM_", "PYTHON", "DOTNET_"))}
        env.update(PATH=str(Path(os.environ["SystemRoot"]) / "System32"), LOCALAPPDATA=tmp,
                   TK_LIBRARY=str(runtime / "tcl/tk8.6"), TCL_LIBRARY=str(runtime / "tcl/tcl8.6"))

        def run(*args, **options):
            return subprocess.run(args, check=True, cwd=tmp, env=env, timeout=65, encoding="utf-8", **options)

        cli = root / "pfkit.exe"
        run(cli, "companion_project", "Тест героя", "--new", "SmokeCourier", stdout=subprocess.PIPE)
        assert (work / "Тест героя/SmokeCourier.companion.json").is_file()
        run(cli, "mcp", "test")
        run(runtime / "dotnet/dotnet.exe", root / "src/Client/bin/Release/net8.0-windows/Client.dll",
            "search", "--help", stdout=subprocess.PIPE)
        lines = [
            {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-03-26"}},
            {"jsonrpc": "2.0", "method": "notifications/initialized"},
            {"jsonrpc": "2.0", "id": 2, "method": "tools/list"}]
        stdout = run(cli, "mcp", input="".join(json.dumps(line) + "\n" for line in lines), stdout=subprocess.PIPE).stdout
        replies = {msg["id"]: msg["result"] for msg in map(json.loads, stdout.splitlines())}
        assert replies[1]["protocolVersion"] == "2025-03-26"
        assert len(replies[2]["tools"]) == 59
        run(runtime / "python.exe", "-X", "utf8", "-B", Path(__file__).resolve(), "--ui")
        check_import(run, cli, root, work)
        print("OK: portable CLI, new project, MCP stdio, RU/EN editors and local viewers")


if __name__ == "__main__":
    if sys.argv[1] == "--ui":
        windows()
    else:
        test(sys.argv[1])
