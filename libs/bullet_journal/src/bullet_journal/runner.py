"""Bullet journal aggregating email, calendar, and Slack into tasks, events, and notes.

Serves a single dot-grid journal page that renders the confirmed sample data
(``runtime/fetch-process-show/bullet-journal/sample.json``) as a rapid log of
tasks, events, and notes. Task check-off state persists to
``runtime/bullet-journal/state.json``.

This is a synchronous Flask app served by the threaded Werkzeug server. The
system_interface proxy at ``/service/bullet-journal/`` rewrites absolute paths in
served HTML and installs a scoped service worker that prepends the prefix to the
page's own fetches, so the app serves at ``/`` and still works behind the proxy.
"""

import json
from pathlib import Path

from flask import Flask
from flask import Response
from flask import request
from werkzeug.serving import run_simple

from bullet_journal.data import load_journal
from bullet_journal.data import set_done
from bullet_journal.data import set_mood

app = Flask("bullet_journal", static_folder=None)

_INDEX = Path(__file__).parent / "assets" / "index.html"


@app.route("/")
def index() -> Response:
    return Response(_INDEX.read_text(), mimetype="text/html")


@app.route("/api/entries")
def entries() -> Response:
    return Response(json.dumps(load_journal()), mimetype="application/json")


@app.route("/api/toggle", methods=["POST"])
def toggle() -> Response:
    payload = request.get_json(force=True, silent=True) or {}
    entry_id = payload.get("id")
    done = bool(payload.get("done"))
    if not isinstance(entry_id, str) or not entry_id:
        return Response(json.dumps({"error": "missing id"}), status=400, mimetype="application/json")
    set_done(entry_id, done)
    return Response(json.dumps({"ok": True, "id": entry_id, "done": done}), mimetype="application/json")


@app.route("/api/mood", methods=["POST"])
def mood() -> Response:
    payload = request.get_json(force=True, silent=True) or {}
    day = payload.get("day")
    mood_value = payload.get("mood", "")
    if not isinstance(day, str) or not day:
        return Response(json.dumps({"error": "missing day"}), status=400, mimetype="application/json")
    if not isinstance(mood_value, str):
        return Response(json.dumps({"error": "invalid mood"}), status=400, mimetype="application/json")
    set_mood(day, mood_value)
    return Response(json.dumps({"ok": True, "day": day, "mood": mood_value}), mimetype="application/json")


@app.route("/api/version")
def version() -> Response:
    """Expose the page's last-modified time so the browser can auto-reload on edits."""
    try:
        stamp = _INDEX.stat().st_mtime
    except OSError:
        stamp = 0.0
    return Response(json.dumps({"v": stamp}), mimetype="application/json")


@app.route("/health")
def health() -> Response:
    return Response('{"status": "ok"}', mimetype="application/json")


def main() -> None:
    run_simple("127.0.0.1", 8085, app, threaded=True, use_reloader=False, use_debugger=False)


if __name__ == "__main__":
    main()
