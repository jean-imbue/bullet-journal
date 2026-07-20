"""Build the grouped-by-sender view model the page renders.

Shared by the throwaway mock (reads the confirmed sample.json) and, later, the
live backend (feeds it freshly fetched + classified records). Keeping the shape
in one place means the mock and the real site never diverge.
"""

import re
from typing import Any

SAMPLE_PATH = "runtime/fetch-process-show/email-go-away/sample.json"


def display_name(from_header: str | None, addr: str) -> str:
    """Human-friendly sender name: the display part of the From header, else the address."""
    if not from_header:
        return addr or "(unknown)"
    m = re.match(r'\s*"?([^"<]+?)"?\s*<', from_header)
    if m and m.group(1).strip():
        return m.group(1).strip()
    return addr or from_header


def method_for(has_unsub: bool, one_click: bool) -> tuple[str, str]:
    """Return (method_key, human_label) for what GO AWAY will do to a sender."""
    if has_unsub:
        if one_click:
            return "unsubscribe", "Unsubscribe (one-click)"
        return "unsubscribe", "Unsubscribe"
    return "mute", "Mute + clear existing"


def build_view_model(records: list[dict[str, Any]]) -> dict[str, Any]:
    """Group records by sender address into go_away / keep buckets.

    Each sender carries its message list (with raw refs) so the page can render
    counts, the per-sender action, and a per-message 'view raw / open in Gmail'.
    """
    senders: dict[str, dict[str, Any]] = {}
    for r in records:
        if "error" in r:
            continue
        addr = (r.get("sender_address") or r.get("from") or "").lower()
        s = senders.get(addr)
        if s is None:
            s = senders[addr] = {
                "address": addr,
                "name": display_name(r.get("from"), addr),
                "bucket": r.get("ai_bucket", "keep"),
                "reason": r.get("ai_reason", ""),
                "confidence": r.get("ai_confidence"),
                "has_unsub": False,
                "one_click": False,
                "messages": [],
            }
        s["has_unsub"] = s["has_unsub"] or bool(r.get("list_unsubscribe"))
        s["one_click"] = s["one_click"] or bool(r.get("one_click"))
        s["messages"].append({
            "id": r.get("id"),
            "subject": r.get("subject") or "(no subject)",
            "date": r.get("date"),
            "snippet": r.get("snippet") or "",
            "gmail_url": r.get("gmail_url"),
        })

    go_away, keep = [], []
    for s in senders.values():
        method_key, method_label = method_for(s["has_unsub"], s["one_click"])
        s["method"] = method_key
        s["method_label"] = method_label
        s["count"] = len(s["messages"])
        (go_away if s["bucket"] == "go_away" else keep).append(s)

    go_away.sort(key=lambda s: -s["count"])
    keep.sort(key=lambda s: -s["count"])
    return {
        "go_away": go_away,
        "keep": keep,
        "totals": {
            "go_away_senders": len(go_away),
            "go_away_emails": sum(s["count"] for s in go_away),
            "keep_senders": len(keep),
        },
    }
