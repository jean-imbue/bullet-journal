"""Read your inbox and make bulk senders GO AWAY (unsubscribe, mute, or archive).

MOCK PHASE: this serves the confirmed data sample
(data/.apps/email-go-away/sample.json) so the look-and-feel can be
confirmed before the live Gmail backend is wired in. Actions (GO AWAY, thumbs) are
front-end only in this phase.

Synchronous Flask app on the threaded Werkzeug server. The system_interface proxy
at /service/email-go-away/ handles prefixing, so the app serves at /.
"""

import html
import json
from pathlib import Path

from flask import Flask
from flask import Response
from werkzeug.serving import run_simple

from email_go_away.viewmodel import SAMPLE_PATH
from email_go_away.viewmodel import build_view_model

app = Flask("email_go_away", static_folder=None)

ASSETS = Path(__file__).parent / "assets"


def _load_sample() -> dict:
    """The fetched inbox records, or an empty set when nothing has been fetched yet.

    A freshly adopted workspace has no sample: the fetch that produces it runs
    once the user has connected their own mailbox. Returning the empty shape
    (rather than raising) lets the page render its own empty state instead of
    serving a 500 on first open.
    """
    path = Path(SAMPLE_PATH)
    if not path.exists():
        return {"records": []}
    return json.loads(path.read_text())


@app.route("/")
def index() -> Response:
    sample = _load_sample()
    vm = build_view_model(sample.get("records", []))
    vm["account"] = sample.get("account", "")
    page = (ASSETS / "page.html").read_text()
    injected = page.replace(
        "window.__DATA__ || {go_away:[],keep:[],totals:{}}",
        json.dumps(vm) + " || {go_away:[],keep:[],totals:{}}",
    )
    return Response(injected, mimetype="text/html")


@app.route("/api/raw/<msg_id>")
def raw_email(msg_id: str) -> Response:
    """Serve a single email's original body, rendered, for the sandboxed iframe."""
    sample = _load_sample()
    rec = next((r for r in sample.get("records", []) if r.get("id") == msg_id), None)
    if rec is None:
        return Response("<p style='font-family:sans-serif;padding:20px'>Email not found.</p>", mimetype="text/html", status=404)
    body = rec.get("body_html")
    if body:
        return Response(body, mimetype="text/html")
    plain = rec.get("body_plain") or rec.get("snippet") or ""
    return Response(
        "<pre style='font-family:ui-monospace,monospace;white-space:pre-wrap;padding:20px;font-size:13px'>"
        + html.escape(plain) + "</pre>",
        mimetype="text/html",
    )


@app.route("/health")
def health() -> Response:
    return Response('{"status": "ok"}', mimetype="application/json")


def main() -> None:
    run_simple("127.0.0.1", 8082, app, threaded=True, use_reloader=False, use_debugger=False)


if __name__ == "__main__":
    main()
