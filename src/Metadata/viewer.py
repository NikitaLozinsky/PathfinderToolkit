"""Read-only blueprint browser. Start with py -B src/Metadata/viewer.py."""
import json
import secrets
import sqlite3
import time
import sys
import webbrowser
from contextlib import closing
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import blueprints as bp
import ui_language


def fields(game, item):
    root, _ = bp.sources(game)
    path = (root / item["path"]).resolve(strict=True)
    if not path.is_relative_to(root.resolve()) or path.suffix.lower() != (".jbp" if game == "WOTR" else ".json"):
        raise ValueError("invalid source")
    data = json.loads(path.read_bytes())
    decoded = bp.decode(game, path, data)
    if not decoded or decoded[0] != item["guid"]:
        raise ValueError("source changed")
    return data


def request(args):
    game, action = args["game"], args["action"]
    if game not in ("KM", "WOTR"):
        raise ValueError("invalid game")
    if action == "status":
        result = bp.status(game)
        if result["state"] != "unchecked":
            return result
        try:
            result["dump"] = bp.sources(game)[0].is_dir()
        except (KeyError, ValueError):
            result["dump"] = False
        uri = (bp.CACHE / (game + ".sqlite")).as_uri() + "?mode=ro"
        with closing(sqlite3.connect(uri, uri=True)) as db:
            result["kinds"] = [k for k, in db.execute("select distinct kind from objects order by kind")]
        return result
    result = bp.query(game, action, args["term"], revision=args["revision"],
                      cursor=args.get("cursor"), direction=args.get("direction", "out"),
                      kind=args.get("kind") if action == "search" else None)
    if action == "search" and result["items"]:
        # A translated match may not be visible in the technical name.
        uri = (bp.CACHE / (game + ".sqlite")).as_uri() + "?mode=ro"
        term = args["term"].casefold()
        with closing(sqlite3.connect(uri, uri=True)) as db:
            for item in result["items"]:
                rows = db.execute("""select ru,en,embedded from strings join objects o on o.id=object_id
                                     where o.path=? order by field""", (item["path"],))
                for value in (v for row in rows for v in row if v):
                    pos = value.casefold().find(term)
                    if pos >= 0:
                        start, end = max(0, pos - 55), pos + len(term) + 85
                        item["preview"] = ("…" if start else "") + value[start:end] + ("…" if end < len(value) else "")
                        break
    if action == "get":
        for item in result["items"]:
            try:
                item["fields"] = fields(game, item)
            except (KeyError, OSError, ValueError):
                item["fields"] = None
    if action == "refs" and args.get("graph"):
        from class_lab import components
        from mechanics import Reports
        result["components"] = []
        try:
            uri = (bp.CACHE / (game + ".sqlite")).as_uri() + "?mode=ro"
            with closing(sqlite3.connect(uri, uri=True)) as db:
                report = Reports(game, db)
                if report.revision != args["revision"]:
                    raise ValueError("stale revision")
                source, raw = report.read(args["term"])
                result["components"] = list(dict.fromkeys(
                    kind for _, kind, _ in components(report, raw) if kind))
        except (KeyError, OSError, ValueError, sqlite3.Error):
            result["warning"] = "components_unavailable"
    if action == "refs":
        side = "source" if args.get("direction") == "in" else "target"
        for link in result["items"]:
            rows = bp.query(game, "get", link[side], limit=1, revision=args["revision"])["items"]
            if rows:
                link.update(name=rows[0]["name"], kind=rows[0]["kind"], conflict=rows[0]["definitions"] > 1)
    return result


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass  # Do not log the private session URL.

    def send(self, body, mime="application/json"):
        self.send_response(200)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy", "default-src 'none'; connect-src 'self'; "
                         "script-src 'unsafe-inline'; style-src 'unsafe-inline'; frame-ancestors 'none'")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def valid(self):
        return self.headers.get("Host") == self.server.host and self.path == self.server.route

    def do_GET(self):
        if not self.valid():
            return self.send_error(404)
        self.server.deadline = time.monotonic() + 90
        page = Path(__file__).with_name("viewer.html").read_bytes()
        if ui_language.get_locale() == "en":
            page = page.replace(b'<html lang="ru"', b'<html lang="en"', 1)
        self.send(page, "text/html")

    def do_POST(self):
        if not self.valid() or self.headers.get("Origin") != "http://" + self.server.host:
            return self.send_error(403)
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 4096:
                return self.send_error(400)
            args = json.loads(self.rfile.read(size))
            if args["action"] == "quit":
                self.send(b"{}")
                self.server.deadline = 0
                return
            if args["action"] in ("ping", "leave"):
                self.server.deadline = time.monotonic() + {"ping": 90, "leave": 4}[args["action"]]
                result = {}
            elif args["action"] == "language":
                if set(args) != {"action", "locale"} or args["locale"] not in ("ru", "en"):
                    return self.send_error(400)
                result = {"locale": ui_language.set_locale(args["locale"])}
            else:
                result = request(args)
        except (sqlite3.Error, ValueError, OSError, KeyError, TypeError, AttributeError) as error:
            result = {"error": "stale" if str(error) == "stale revision" else "unavailable"}
        try:
            self.send(json.dumps(result, ensure_ascii=False).encode())
        except (ConnectionError, TimeoutError):
            pass  # A newer search replaced this one.


def main():
    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        server.host = "127.0.0.1:" + str(server.server_port)
        server.route = "/" + secrets.token_urlsafe(24)
        server.timeout = 0.5
        server.deadline = time.monotonic() + 90
        url = "http://" + server.host + server.route
        if sys.stdout is not None:
            print(url, flush=True)
        if not webbrowser.open(url) and sys.stdout is None:
            raise OSError("Check your default browser settings." if ui_language.get_locale() == "en"
                          else "Проверьте, назначен ли браузер по умолчанию.")
        while time.monotonic() < server.deadline:
            server.handle_request()


if __name__ == "__main__":
    main()
