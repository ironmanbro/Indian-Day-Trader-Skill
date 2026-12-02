#!/usr/bin/env python3
"""Turn Kite candles into the chart file the NSE tools read with --offline. Standard library only.

Kite's MCP tools work only inside Claude, so the scripts cannot call them. The hand-off is a file:

  1. Claude calls the Kite market tool: mode=historical, instrument_token=<token>, interval=5minute,
     from_date="2026-12-02 09:15:00", to_date=<now>, and saves the reply to a .json file.
  2. This script converts that file into a Yahoo-style v8 chart (the format entry.py, exit.py and the
     scanner already read) in a folder.
  3. The tools run on it:  python3 trader-entry/entry.py check RELIANCE --offline trader/kite

    python3 trader-entry/kite_to_chart.py kite-reliance.json --symbol RELIANCE --prev-close 1369.10 --out trader/kite
    python3 trader-entry/kite_to_chart.py kite-mm.json --symbol "M&M" --out trader/kite          # -> trader/kite/M&M.json
    python3 trader-entry/entry.py check RELIANCE --offline trader/kite --now "2026-12-02 10:15"

Input: Kite's reply {"data": [{"date": "2026-12-02T09:15:00+05:30", "open", "high", "low", "close", "volume"}, ...]}
or just the list. Candles are 5-minute (--interval-minutes to change). The newest candle may still be forming: the
tools count a bar only once its clock time has passed, so a forming bar is never used as a close.

--prev-close (yesterday's close) lets the news and budget tools show the day's move; --as-of pins the "data time"
(default: the end of the last candle). Nothing here places an order or needs a login.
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

IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))


class ConvertError(Exception):
    pass


def parse_date(text):
    """Kite's "2026-12-02T09:15:00+05:30" -> aware datetime."""
    try:
        d = datetime.datetime.fromisoformat(str(text))
    except ValueError:
        raise ConvertError("not a Kite candle time: %r" % (text,))
    return d if d.tzinfo else d.replace(tzinfo=IST)


def candles_of(doc):
    rows = doc.get("data") if isinstance(doc, dict) else doc
    if not isinstance(rows, list) or not rows:
        raise ConvertError("no candles: expected Kite's {\"data\": [...]} or a list of candles")
    return rows


def to_chart(doc, symbol, prev_close=None, interval_minutes=5, as_of=None):
    """Kite historical reply -> a Yahoo v8 chart document (dict)."""
    rows = candles_of(doc)
    sym = str(symbol).strip().upper()
    if not sym:
        raise ConvertError("a symbol is required")
    ysym = sym if sym.startswith("^") or sym.endswith((".NS", ".BO")) else sym + ".NS"
    ts, o, h, l, c, v = [], [], [], [], [], []
    seen = set()
    for r in rows:
        try:
            when = parse_date(r["date"])
            vals = [r[k] for k in ("open", "high", "low", "close")]
        except KeyError as e:
            raise ConvertError("a candle has no %s" % e)
        t = int(when.timestamp())
        if t in seen:
            continue
        seen.add(t)
        ts.append(t)
        for lst, x in zip((o, h, l, c), vals):
            lst.append(None if x is None else float(x))
        v.append(int(r.get("volume") or 0))
    order = sorted(range(len(ts)), key=lambda i: ts[i])
    ts, o, h, l, c, v = ([x[i] for i in order] for x in (ts, o, h, l, c, v))
    day = datetime.datetime.fromtimestamp(ts[-1], IST).date()
    if as_of:
        end = parse_date(as_of.replace(" ", "T") if "T" not in as_of else as_of)
        market_time = int(end.timestamp())
    else:
        market_time = ts[-1] + interval_minutes * 60
    last_c = next((x for x in reversed(c) if x is not None), None)
    day_open = datetime.datetime.combine(day, datetime.time(9, 15), IST)
    meta = {"currency": "INR", "symbol": ysym, "exchangeName": "NSI", "fullExchangeName": "NSE",
            "instrumentType": "EQUITY", "gmtoffset": 19800, "timezone": "IST",
            "exchangeTimezoneName": "Asia/Kolkata", "regularMarketTime": market_time,
            "regularMarketPrice": last_c, "regularMarketDayHigh": max(x for x in h if x is not None),
            "regularMarketDayLow": min(x for x in l if x is not None), "regularMarketVolume": sum(v),
            "source": "kite", "dataGranularity": "%dm" % interval_minutes, "range": "1d",
            "currentTradingPeriod": {"regular": {"timezone": "IST", "gmtoffset": 19800,
                                                 "start": int(day_open.timestamp()),
                                                 "end": int(day_open.timestamp()) + 375 * 60}}}
    if prev_close is not None:
        meta["chartPreviousClose"] = meta["previousClose"] = float(prev_close)
    return {"chart": {"result": [{"meta": meta, "timestamp": ts,
                                  "indicators": {"quote": [{"open": o, "high": h, "low": l, "close": c, "volume": v}]}}],
                      "error": None}}


def main(argv=None):
    ap = argparse.ArgumentParser(description="Kite candles -> chart file for --offline (trader-entry/kite_to_chart.py)")
    ap.add_argument("input", help="the saved Kite historical reply (.json)")
    ap.add_argument("--symbol", required=True, help="NSE symbol, e.g. RELIANCE or M&M")
    ap.add_argument("--prev-close", type=float, help="yesterday's close")
    ap.add_argument("--interval-minutes", type=int, default=5)
    ap.add_argument("--as-of", help='data time in IST, e.g. "2026-12-02 10:15:30" (default: end of the last candle)')
    ap.add_argument("--out", default="trader/kite", help="folder; the file is <SYMBOL>.json")
    a = ap.parse_args(argv)
    try:
        with open(a.input, encoding="utf-8") as fh:
            doc = json.load(fh)
        chart = to_chart(doc, a.symbol, a.prev_close, a.interval_minutes, a.as_of)
    except (OSError, ValueError, ConvertError) as e:
        print("kite_to_chart: %s" % e, file=sys.stderr)
        return 2
    os.makedirs(a.out, exist_ok=True)
    path = os.path.join(a.out, a.symbol.strip().upper() + ".json")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(chart, fh)
    n = len(chart["chart"]["result"][0]["timestamp"])
    first = datetime.datetime.fromtimestamp(chart["chart"]["result"][0]["timestamp"][0], IST).strftime("%H:%M")
    last = datetime.datetime.fromtimestamp(chart["chart"]["result"][0]["timestamp"][-1], IST).strftime("%H:%M")
    print("Wrote %s: %d candles, %s to %s IST (source: Kite)." % (path, n, first, last))
    return 0


if __name__ == "__main__":
    sys.exit(main())
