---
name: trader-timemachine
description: >-
  Time Machine for NSE. Before you risk a rupee, replays the rest of the session 10,000 times from the
  stock's own last ~60 sessions of 5-minute Yahoo .NS bars, and re-runs the same rule on each real past
  session, then gives honest odds: target first, stop first, still open. Use when the user says "what are
  the odds", "replay this trade", "backtest this setup", "is this a coin flip".
---

# Time Machine (NSE)

```bash
python3 trader-timemachine/timemachine.py run --write                           # from trader/plan.json
python3 trader-timemachine/timemachine.py run --symbol RELIANCE --entry 1368.05 --stop 1347.40 --target 1409.35 --entry-time "10:05 AM"
python3 trader-timemachine/timemachine.py run --offline tests/fixtures/nse/RELIANCE-60d5m.json --seed 19
python3 trader-timemachine/timemachine.py chart
```

A full session here is **73 bars (09:15 to 15:20)**: Yahoo's NSE history has no 15:20 and 15:25 bars, so
replays end at 15:20, after your 15:15 flat-by. Sessions with gaps are left out and listed. Same seed, same numbers.

It is a simulation, not a prediction. It ignores earnings, news, halts, slippage and charges (the budget and
risk skills count charges). Treat "close to a coin flip" as the usual honest answer.

## NSE rules this pack assumes (checked against nseindia.com / zerodha.com, 2026-12-02)

- Cash equities, intraday **MIS** only, series EQ. Long side. Times are IST (UTC+05:30, no daylight saving).
- Session 09:15 to 15:30. Opening range 09:15 to 09:30. New entries 09:30 to 14:30. Flat by 15:15:
  Zerodha squares MIS positions off itself around 15:20 and charges for it.
- Prices move in 5-paise ticks. Whole shares only. Amounts are in rupees (₹).
- Holidays: the official 2026 NSE list is built in. 2027 is not published yet (NSE issues it in December),
  so a 2027 date prints a warning. Muhurat trading (Sun 8 Nov 2026) is a special session: not covered.
- Data: Yahoo Finance `.NS` charts. Free, unofficial, can lag. Yahoo's NSE history has no 15:20 and 15:25 bars.
- Not financial advice. Most intraday traders lose money. Nothing here places an order.
