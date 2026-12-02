---
name: trader-entry
description: >-
  Entry Timer for NSE. Watches an NSE stock bar by bar (Yahoo .NS, 5-minute or 1-minute), builds the
  opening range (09:15 to 09:30 by default) and calls the entry on the first completed bar that CLOSES
  above the range high, or above a level you give it. Says waiting and how far, triggered with the time
  and price, expired, or not open yet, and writes trader/entry.json for /trader-exit. Long side only.
  It never places an order. Use when the user says "tell me when to get in", "watch RELIANCE",
  "has it broken out", "did it break the opening range", "entry signal".
---

# Entry Timer (NSE)

```bash
python3 trader-entry/entry.py check RELIANCE --setup orb            # waiting / triggered / expired
python3 trader-entry/entry.py check RELIANCE --setup level --level 1400
python3 trader-entry/entry.py check "M&M" --write                   # -> trader/entry.json
python3 trader-entry/entry.py watch RELIANCE --every 30 --until 14:30
python3 trader-entry/entry.py check RELIANCE --now "2026-12-02 10:15" --offline tests/fixtures/nse
```

A bar counts only once it is complete. A trigger's time is the trigger bar's close time (the 10:00 bar
closes at 10:05). `--min-volume-x 1.0` also asks for volume at least that multiple of the range bars' average.
Symbols are plain NSE tickers (`RELIANCE`, `M&M`, `BAJAJ-AUTO`); the tool adds `.NS`.

Config (`trader/config.json`, optional): `no_entries_before` (09:30) and `no_entries_after` (14:30), IST.

Report the status in one line, then the numbers: range high and low, the last close, how far from the high.
If it triggered, say how many minutes ago: a late entry is a different trade. Next: `/trader-exit`.

## Using Kite candles instead of Yahoo

Kite's tools work only inside Claude, so the scripts cannot call them. When Yahoo looks stale (compare its last bar
with Kite's `market` quote `last_trade_time`), do this:

1. Search the Kite `market` tool (mode=search) for the symbol's `instrument_token`.
2. Call it with mode=historical, interval=5minute, from_date = today 09:15:00, to_date = now. Save the reply as a .json file.
3. Convert and check:
```bash
python3 trader-entry/kite_to_chart.py kite-reliance.json --symbol RELIANCE --prev-close 1369.10 --out trader/kite
python3 trader-entry/entry.py check RELIANCE --offline trader/kite
```
The header then says "Kite candles, saved file". The same folder works with `exit.py --offline`. On 2026-12-02 Kite and Yahoo
gave the same opening range and the same call for RELIANCE. Kite's quote also carries the circuit limits: skip a breakout
that is already near the upper circuit.

## NSE rules this pack assumes (checked against nseindia.com / zerodha.com, 2026-12-02)

- Cash equities, intraday **MIS** only, series EQ. Long side. Times are IST (UTC+05:30, no daylight saving).
- Session 09:15 to 15:30. Opening range 09:15 to 09:30. New entries 09:30 to 14:30. Flat by 15:15:
  Zerodha squares MIS positions off itself around 15:20 and charges for it.
- Prices move in 5-paise ticks. Whole shares only. Amounts are in rupees (₹).
- Holidays: the official 2026 NSE list is built in. 2027 is not published yet (NSE issues it in December),
  so a 2027 date prints a warning. Muhurat trading (Sun 8 Nov 2026) is a special session: not covered.
- Data: Yahoo Finance `.NS` charts. Free, unofficial, can lag. Yahoo's NSE history has no 15:20 and 15:25 bars.
- Not financial advice. Most intraday traders lose money. Nothing here places an order.
