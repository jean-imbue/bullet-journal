"""Load the bullet-journal sample, normalize entries, and overlay saved check-off state.

Everything this app stores lives under its own ``data/.apps/bullet-journal/``
folder, per the workspace's app-data contract. The sample produced by the
fetch-process-show flow lands there as ``sample.json``. Check-off state (which
tasks the user has completed) is persisted separately as ``state.json`` so
re-fetching the source data never clobbers the user's progress. Mood-tracker
entries (one mood per calendar day) persist alongside it as ``moods.json``.
"""

import json
from pathlib import Path
from typing import Any

DATA_DIR = Path("data/.apps/bullet-journal")
SAMPLE_PATH = DATA_DIR / "sample.json"
STATE_PATH = DATA_DIR / "state.json"
MOODS_PATH = DATA_DIR / "moods.json"


def _load_state() -> dict[str, bool]:
    if not STATE_PATH.exists():
        return {}
    return json.loads(STATE_PATH.read_text())


def _save_state(state: dict[str, bool]) -> None:
    STATE_PATH.parent.mkdir(parents=True, exist_ok=True)
    STATE_PATH.write_text(json.dumps(state, indent=2))


def _entry_id(index: int, entry: dict[str, Any]) -> str:
    return f"{entry.get('source', 'x')}-{index}"


def _normalize_raw(entry: dict[str, Any]) -> dict[str, Any]:
    """Return a uniform raw-record view regardless of source shape.

    Email entries carry the email dict directly in ``raw``; calendar entries
    wrap the event under ``raw.raw``. This flattens both into one structure the
    frontend can render without branching.
    """
    source = entry.get("source", "")
    raw = entry.get("raw", {}) or {}
    if source == "calendar":
        ev = raw.get("raw", raw)
        lines = []
        if ev.get("start"):
            lines.append(f"When: {ev.get('start')} -> {ev.get('end', '')}")
        if ev.get("location"):
            lines.append(f"Location: {ev.get('location')}")
        if ev.get("hangoutLink"):
            lines.append(f"Video: {ev.get('hangoutLink')}")
        if ev.get("attendees"):
            lines.append(f"Attendees ({len(ev['attendees'])}): " + ", ".join(a for a in ev["attendees"] if a))
        if ev.get("description"):
            lines.append("")
            lines.append(ev["description"])
        return {"kind": "calendar", "title": ev.get("summary", ""), "text": "\n".join(lines)}
    if source == "email":
        if raw.get("note") and not raw.get("from"):
            return {"kind": "text", "title": entry.get("source_name", ""), "text": raw.get("note", "")}
        header = f"From: {raw.get('from', '')}\nSubject: {raw.get('subject', '')}\nDate: {raw.get('date', '')}"
        body = raw.get("body_text", "") or raw.get("snippet", "")
        return {"kind": "email", "title": raw.get("subject", ""), "text": header + "\n\n" + body}
    return {"kind": "text", "title": entry.get("source_name", ""), "text": raw.get("note", json.dumps(raw, indent=2))}


def _load_sample() -> dict[str, Any]:
    """The fetched source data, or an empty journal when nothing has been fetched yet.

    A freshly adopted workspace has no sample: the fetch that produces it runs
    once the user has connected their own accounts. Returning the empty shape
    (rather than raising) lets the page render its own empty state instead of
    serving a 500 on first open.
    """
    if not SAMPLE_PATH.exists():
        return {}
    return json.loads(SAMPLE_PATH.read_text())


def load_journal() -> dict[str, Any]:
    """Return the full journal payload: metadata plus normalized, state-overlaid entries."""
    data = _load_sample()
    state = _load_state()
    entries = []
    for i, entry in enumerate(data.get("entries", [])):
        eid = _entry_id(i, entry)
        entries.append(
            {
                "id": eid,
                "type": entry.get("type", "note"),
                "text": entry.get("text", ""),
                "priority": bool(entry.get("priority")),
                "done": state.get(eid, bool(entry.get("done"))),
                "source": entry.get("source", ""),
                "source_name": entry.get("source_name", ""),
                "when": entry.get("when", ""),
                "start": entry.get("start", ""),
                "pending_source": bool(entry.get("pending_source")),
                "source_url": entry.get("source_url", "") or (entry.get("raw", {}) or {}).get("source_url", ""),
                "raw": _normalize_raw(entry),
            }
        )
    return {
        "generated_for": data.get("generated_for", ""),
        "as_of": data.get("as_of", ""),
        "sources": data.get("sources", {}),
        "legend": data.get("legend", {}),
        "entries": entries,
        "moods": _load_moods(),
    }


def set_done(entry_id: str, done: bool) -> None:
    """Persist the completed/incomplete state of a single entry."""
    state = _load_state()
    state[entry_id] = done
    _save_state(state)


def _load_moods() -> dict[str, str]:
    if not MOODS_PATH.exists():
        return {}
    return json.loads(MOODS_PATH.read_text())


def set_mood(day: str, mood: str) -> None:
    """Persist (or clear) the mood recorded for a single calendar day.

    ``day`` is an ISO date (``YYYY-MM-DD``); an empty ``mood`` removes the entry.
    """
    moods = _load_moods()
    if mood:
        moods[day] = mood
    else:
        moods.pop(day, None)
    MOODS_PATH.parent.mkdir(parents=True, exist_ok=True)
    MOODS_PATH.write_text(json.dumps(moods, indent=2))
