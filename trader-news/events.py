#!/usr/bin/env python3
"""Upcoming results dates, board meetings and corporate actions for NSE stocks. Standard library only.

    python3 events.py csv trader/events/event-calendar.csv --symbols RELIANCE TCS --days 30
    python3 events.py csv trader/events/*.csv --days 14 --json
    python3 events.py fetch --symbols RELIANCE TCS --days 30   # two plain requests to NSE; stops if NSE says no

The reliable source is NSE's own download: on nseindia.com > Corporate Filings, the Board Meetings, Financial Results
and Corporate Actions tables have a "Download (.csv)" button. Save the files in trader/events/ and run `csv`.

`fetch` is deliberately polite. It says who it is, makes one request per endpoint, does not pick up cookies, does not
pretend to be a browser, and does not retry. NSE's website API is built for browsers and usually answers 401 or 403 to
a plain script. When it does, this tool stops and says so. It will never try to get around that.

CSV columns are found by name (symbol, date, purpose, ...), so a slightly different export still works. Dates may be
01-Dec-2026, 01-12-2026 or 2026-12-01. Nothing here is advice.
"""

import argparse
import csv
import datetime
import glob
import json
import re
import sys
import urllib.error
import urllib.request

try:
    sys.stdout.reconfigure(encoding="utf-8")
except (AttributeError, ValueError):
    pass

UA = "nse-day-trader/1.0 (personal research)"
ENDPOINTS = {
    "board_meetings_and_results": "https://www.nseindia.com/api/event-calendar?index=equities",
    "corporate_actions": "https://www.nseindia.com/api/corporates-corporateActions?index=equities",
}
DATE_FORMATS = ("%d-%b-%Y", "%d-%m-%Y", "%Y-%m-%d", "%d %b %Y", "%d-%B-%Y", "%d/%m/%Y")
IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))


class EventsError(Exception):
    pass


def today_ist():
    return datetime.datetime.now(IST).date()


def parse_date(text):
    t = str(text or "").strip()
    for fmt in DATE_FORMATS:
        try:
            return datetime.datetime.strptime(t, fmt).date()
        except ValueError:
            continue
    return None


def find_col(headers, *words):
    """Index of the first header containing every word of any alternative, else None."""
    for i, h in enumerate(headers):
        low = re.sub(r"[^a-z0-9 ]", " ", h.lower())
        if any(w in low for w in words):
            return i
    return None


def kind_of(purpose, source):
    p = purpose.lower()
    if any(k in p for k in ("result", "financial")):
        return "results"
    if any(k in p for k in ("dividend", "split", "bonus", "rights", "buyback", "buy back", "demerger", "merger")):
        return "corporate action"
    if "board" in p or "meeting" in source.lower():
        return "board meeting"
    return "other"


def read_csv(path):
    """One NSE CSV -> [{symbol, date, purpose, company, kind, file}]."""
    try:
        with open(path, encoding="utf-8-sig", errors="replace", newline="") as fh:
            rows = list(csv.reader(fh))
    except OSError as e:
        raise EventsError("cannot read %s: %s" % (path, e))
    rows = [[c.strip().strip('"') for c in r] for r in rows if any(c.strip() for c in r)]
    if len(rows) < 2:
        raise EventsError("%s has no data rows" % path)
    hdr = rows[0]
    c_sym = find_col(hdr, "symbol")
    c_date = find_col(hdr, "ex date", "ex-date", "exdate", "meeting date", "board meeting date", "date")
    c_purpose = find_col(hdr, "purpose", "subject", "details", "agenda")
    c_company = find_col(hdr, "company", "name")
    if c_sym is None or c_date is None:
        raise EventsError("%s: no SYMBOL and date columns in the header (%s)" % (path, ", ".join(hdr)[:80]))
    out = []
    for r in rows[1:]:
        if len(r) <= max(c_sym, c_date):
            continue
        d = parse_date(r[c_date])
        if d is None:
            continue
        purpose = r[c_purpose] if c_purpose is not None and c_purpose < len(r) else ""
        out.append({"symbol": r[c_sym].upper(), "date": d, "purpose": purpose,
                    "company": r[c_company] if c_company is not None and c_company < len(r) else "",
                    "kind": kind_of(purpose, path), "file": path.replace("\\", "/").split("/")[-1]})
    return out


def upcoming(events, symbols, days, today):
    want = {s.upper().replace(".NS", "") for s in symbols or []}
    end = today + datetime.timedelta(days=days)
    seen, out = set(), []
    for e in sorted(events, key=lambda e: (e["date"], e["symbol"])):
        if e["date"] < today or e["date"] > end or (want and e["symbol"] not in want):
            continue
        key = (e["symbol"], e["date"], e["purpose"])
        if key not in seen:
            seen.add(key)
            out.append(e)
    return out


def render(items, days, today, symbols):
    if not items:
        scope = " for " + ", ".join(symbols) if symbols else ""
        return "No events%s in the next %d days (from %s). Check the CSV is recent." % (scope, days, today)
    lines = ["Upcoming events, %s to %s (from NSE):" % (
        today, today + datetime.timedelta(days=days))]
    for e in items:
        gap = (e["date"] - today).days
        when = "today" if gap == 0 else "in %d day%s" % (gap, "" if gap == 1 else "s")
        lines.append("  %s  %-12s %-16s %s  (%s)" % (e["date"].strftime("%a %d %b"), e["symbol"], e["kind"],
                                                   (e["purpose"] or e["company"])[:70], when))
    lines.append("A date is a lead: confirm on nseindia.com. Not financial advice.")
    return "\n".join(lines)


def cmd_csv(a):
    paths = []
    for p in a.files:
        paths.extend(sorted(glob.glob(p)) or [p])
    events = []
    for p in paths:
        events.extend(read_csv(p))
    today = parse_date(a.today) if a.today else today_ist()
    items = upcoming(events, a.symbols, a.days, today)
    if a.json:
        print(json.dumps([dict(e, date=e["date"].isoformat()) for e in items], indent=2))
    else:
        print(render(items, a.days, today, a.symbols))
    return 0 if items else 1


def from_api(name, rows):
    """NSE's JSON rows -> the same event dicts the CSV reader makes."""
    out = []
    for r in rows:
        d = parse_date(r.get("exDate") or r.get("date"))
        if d is None or not r.get("symbol"):
            continue
        purpose = r.get("subject") or r.get("purpose") or ""
        extra = r.get("bm_desc") or ""
        out.append({"symbol": str(r["symbol"]).upper(), "date": d, "purpose": purpose or extra,
                    "company": r.get("comp") or r.get("company") or "",
                    "kind": kind_of(purpose, "meeting" if name.startswith("board") else "action"),
                    "file": "nse-api"})
    return out


def get_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=15) as r:
        data = json.loads(r.read().decode("utf-8", "replace"))
    return data if isinstance(data, list) else data.get("data", [])


def cmd_fetch(a):
    """One plain, honest request per endpoint. Any refusal ends the attempt."""
    events = []
    for name, url in ENDPOINTS.items():
        try:
            events.extend(from_api(name, get_json(url)))
        except urllib.error.HTTPError as e:
            print("%s: NSE answered HTTP %d. Stopping here: this tool does not work around a refusal. "
                  "Download the CSV from nseindia.com > Corporate Filings and use `events.py csv`." % (name, e.code),
                  file=sys.stderr)
            return 2
        except (urllib.error.URLError, OSError, ValueError) as e:
            print("%s: could not read an answer (%s). Stopping. Use the CSV route." % (name, e), file=sys.stderr)
            return 2
    today = today_ist()
    items = upcoming(events, a.symbols, a.days, today)
    if a.json:
        print(json.dumps([dict(e, date=e["date"].isoformat()) for e in items], indent=2))
    else:
        print(render(items, a.days, today, a.symbols))
    return 0 if items else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description="Upcoming NSE events from downloaded CSVs (trader-news)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("csv", help="read NSE CSV downloads")
    c.add_argument("files", nargs="+")
    c.add_argument("--symbols", nargs="*", default=[])
    c.add_argument("--days", type=int, default=30)
    c.add_argument("--today", help="pin today's date, YYYY-MM-DD")
    c.add_argument("--json", action="store_true")
    c.set_defaults(fn=cmd_csv)
    t = sub.add_parser("fetch", help="plain, honest requests to NSE; stops if refused")
    t.add_argument("--symbols", nargs="*", default=[])
    t.add_argument("--days", type=int, default=30)
    t.add_argument("--json", action="store_true")
    t.set_defaults(fn=cmd_fetch)
    a = ap.parse_args(argv)
    try:
        return a.fn(a)
    except EventsError as e:
        print("events: %s" % e, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
