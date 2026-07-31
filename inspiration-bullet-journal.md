---
title: Bullet Journal
description: A dot-grid bullet journal that aggregates email, calendar, and Slack into a rapid log of tasks, events, and notes -- with check-off state and a daily mood tracker.
thumbnail: inspiration-bullet-journal.svg
format: v1
---

# Bullet Journal

This file is the manifest for the **Bullet Journal** inspiration (slug:
`bullet-journal`). It is the one document a future agent reads to understand,
present, and adapt this inspiration. If you are an agent in a mind that was
created from this inspiration, this file is your script: read all of it, then
follow "How to adapt it" below.

## What it is

A single dot-grid "rapid log" page in the bullet-journal tradition. It pulls
items from your email, calendar, and Slack and renders them as tasks, events,
and notes with the classic bullet symbols -- a dot for a task, an open circle
for an event, a dash for a note, a star for a priority. Instead of jumping
between three inboxes and a calendar, the user opens one calm analog-style page
that unifies the day: a task you can check off (and the checkmark persists), an
event with its time and attendees, a note jotted from a Slack thread. Each
entry keeps a "view original" affordance that opens the underlying record (the
rendered email, the raw event) so nothing is lost between the source and the
journal view. A small daily mood tracker sits on the page -- tap a day to cycle
its mood dot -- so the log carries a little of the reflective habit that paper
bullet journals are known for.

## How it works

The snapshot includes these paths (each is a repo-root-relative path copied
from the original mind onto a clean default-workspace-template base):

- `libs/bullet_journal`

`libs/bullet_journal` is the whole app: a small synchronous Flask service plus
its single-page UI.

- `src/bullet_journal/runner.py` is the Flask app (threaded Werkzeug server,
  bound to `127.0.0.1:8085`). It serves the page at `/` and backs it with three
  JSON routes -- `GET /api/entries` (the journal payload), `POST /api/toggle`
  (check a task off / on), and `POST /api/mood` (set a day's mood) -- plus
  `/health` and a `/api/version` used for live-reload during development.
- `src/bullet_journal/data.py` is the data layer. It loads a confirmed sample
  at `runtime/fetch-process-show/bullet-journal/sample.json`, normalizes each
  entry into one uniform record regardless of source (email carries its email
  dict directly under `raw`; calendar wraps the event under `raw.raw`; Slack and
  free-text notes flatten to a text record), and overlays two pieces of
  user-owned state kept in separate files so re-fetching the source never
  clobbers them: check-off state at `runtime/bullet-journal/state.json` and
  daily moods at `runtime/bullet-journal/moods.json`.
- `src/bullet_journal/assets/index.html` is the UI -- the dot-grid page, the
  hand-drawn bullet glyphs, the per-entry "view original" drawer, and the mood
  grid. It fetches `/api/entries` on load and posts back to `/api/toggle` and
  `/api/mood`.

At runtime the app is served behind the system_interface proxy at
`/service/bullet-journal/`, which rewrites absolute paths and installs a scoped
service worker so the app can serve at `/` and still work behind the prefix.

Wiring an adopter must add (the clean base does NOT ship it):

- A `[program:bullet-journal]` block in `supervisord.conf` that first runs
  `scripts/forward_port.py --name bullet-journal` (to register the port with the
  proxy) and then `uv run bullet-journal` (which binds `127.0.0.1:8085`).
- `libs/bullet_journal` registered in the root `pyproject.toml` as a
  `[tool.uv.workspace]` member and a `[tool.uv.sources]` entry, so
  `uv run bullet-journal` resolves.

## Prerequisites

Activation requirements: what the adopting agent must SET UP -- and must
INITIATE ITSELF during setup, before asking how to adapt -- for this
inspiration to run against the new user's own accounts/data. One line per
requirement, in this machine-readable form (greppable by `requires_`):

This app is currently a MOCK that reads a local sample, so it needs no
permissions or secrets to render. The requirements below apply only once the
live aggregation is wired (see "Holes"):

- requires_permission: google-api / gmail-read (user-approved; needed only once the live email aggregation is wired)
- requires_permission: google-api / calendar-read (user-approved; needed only once the live calendar aggregation is wired)
- requires_permission: slack-api / slack-read-all (user-approved; needed only once the live Slack aggregation is wired)

## How to adapt it

Instructions for the NEXT agent -- the one adapting this inspiration into a
new mind. This is the `use-inspiration` skill's template path; in short:

1. Read this entire file first, especially "Prerequisites" and "Holes"
   below -- Prerequisites are your SETUP agenda, Holes are your ADAPTATION
   agenda.
2. Present the inspiration to the user in plain, non-technical language: what
   it is, what it does, and what it needs from them (name the Prerequisites).
3. Ask whether they want to use the same connectors (e.g. their own Slack).
   If YES: ACTIVATE FIRST -- initiate every `requires_permission` line NOW
   via a latchkey permission request (see the `latchkey` skill; the request
   opens the approval/login flow in the minds app), wire up any
   `requires_secret` values, start the services, and get the app showing
   THE USER'S OWN DATA. Done for a data-backed app means the user can open it
   and see their own data -- NOT that a service starts or an endpoint returns
   200. Then tell them it is live and to take a look.
4. Only AFTER that (or immediately, if they chose different connectors -- the
   swap is then the first adaptation) ask: "How do you want to adapt it?"
5. Work through each hole interactively, one at a time. Translate each into
   plain language, ask for a decision only when you genuinely need one, and
   resolve the obvious ones yourself.
6. When done, append a dated entry to "Adaptation history" below (never
   rewrite earlier entries) and commit.

## Holes

- **MOCK PHASE -- the live aggregation pipeline is not wired.** The app renders
  a confirmed sample; there is no code that actually fetches from email,
  calendar, or Slack. A working replacement builds the fetch-process-show
  pipeline that authenticates via latchkey (see "Prerequisites"), pulls the
  three sources, and writes them into the `sample.json` shape below so the
  existing page renders them unchanged.
- **The sample is personal and is NOT shipped.** A fresh boot shows no entries
  until the adopter supplies
  `runtime/fetch-process-show/bullet-journal/sample.json` (shape:
  `{"entries": [...]}`, plus optional `generated_for`, `as_of`, `sources`,
  `legend`; per-entry shape and the source-specific `raw` layouts are documented
  in `libs/bullet_journal/src/bullet_journal/data.py`) or wires the live
  pipeline that produces it. Check-off and mood state
  (`runtime/bullet-journal/state.json`, `runtime/bullet-journal/moods.json`) are
  created on first use and are also not shipped.
- **The service wiring must be added.** The clean base does not ship the
  `[program:bullet-journal]` supervisord block or the `pyproject.toml` workspace
  member / source entry described in "How it works"; the adopter adds both so
  the service starts and serves behind the proxy.

## Adaptation history

Each mind that adapts this inspiration appends one dated entry below. Earlier
entries are never rewritten.
