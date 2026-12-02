#!/usr/bin/env python3
"""Upcoming macro dates that move Indian stocks: RBI MPC, US FOMC (and MOSPI releases once added). Standard library only.

    python3 macro_calendar.py                    # the next 60 days
    python3 macro_calendar.py --days 14 --json
    python3 macro_calendar.py --today 2026-12-03

It reads macro_calendar.json beside it. That file holds dates copied from official pages (each with its source and a
verified flag) and says when it was last checked. It does not scrape: edit the file when RBI, the Fed or MOSPI publish
new dates, or ask Claude to re-read the official pages and update it. If the file is more than 45 days old, this tool
says so. Nothing here is advice.
"""

import argparse
import datetime
import json
import os
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8")
except (AttributeError, ValueError):
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
STALE_DAYS = 45


def d(text):
    return datetime.date.fromisoformat(text)


def load(path=None):
    with open(path or os.path.join(HERE, "macro_calendar.json"), encoding="utf-8") as fh:
        return json.load(fh)


def upcoming(doc, today, days):
    end = today + datetime.timedelta(days=days)
    out = []
    for e in doc.get("events", []):
        start, last = d(e["start"]), d(e.get("end") or e["start"])
        if last < today or start > end:
            continue
        out.append(dict(e, days_to_start=(start - today).days, in_progress=start <= today <= last))
    return sorted(out, key=lambda e: e["start"])


def notes(doc, today):
    msgs = []
    age = (today - d(doc["as_of"])).days
    if age > STALE_DAYS:
        msgs.append("STALE: this calendar was last checked %d days ago (%s). Re-read the official pages before relying on it." % (age, doc["as_of"]))
    msgs.append(doc.get("note", ""))
    return [m for m in msgs if m]


def render(doc, items, today, days):
    lines = ["Macro calendar, %s to %s (file checked %s):" % (today, today + datetime.timedelta(days=days), doc["as_of"])]
    for f in doc.get("facts", []):
        lines.append("  Now: %s = %s. %s" % (f["name"], f["value"], f.get("detail", "")))
    if not items:
        lines.append("  No dated events in this window.")
    for e in items:
        start, last = d(e["start"]), d(e.get("end") or e["start"])
        span = start.strftime("%a %d %b") + ("" if start == last else " to " + last.strftime("%a %d %b"))
        when = "in progress" if e["in_progress"] else ("in %d day%s" % (e["days_to_start"], "" if e["days_to_start"] == 1 else "s"))
        tags = []
        if e.get("decision_day_inferred"):
            tags.append("decision day inferred from the last meeting")
        if not e.get("verified", True):
            tags.append("UNVERIFIED")
        lines.append("  %s  %-8s %s (%s)%s" % (span, e["kind"], e["name"], when, "  [" + "; ".join(tags) + "]" if tags else ""))
    lines.extend("  " + n for n in notes(doc, today))
    lines.append("Not financial advice.")
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Upcoming RBI, FOMC and other macro dates")
    ap.add_argument("--days", type=int, default=60)
    ap.add_argument("--today", help="pin today, YYYY-MM-DD (default: today in IST)")
    ap.add_argument("--file", help="a different macro_calendar.json")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    try:
        doc = load(a.file)
        today = d(a.today) if a.today else datetime.datetime.now(
            datetime.timezone(datetime.timedelta(hours=5, minutes=30))).date()
        items = upcoming(doc, today, a.days)
    except (OSError, ValueError, KeyError) as e:
        print("macro_calendar: %s" % e, file=sys.stderr)
        return 2
    if a.json:
        print(json.dumps({"as_of": doc["as_of"], "facts": doc.get("facts", []), "events": items, "notes": notes(doc, today)}, indent=2))
    else:
        print(render(doc, items, today, a.days))
    return 0


if __name__ == "__main__":
    sys.exit(main())
