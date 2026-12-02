---
name: trader-exit
description: >-
  Exit Planner for NSE. Sets the stop and the target before you enter. Reads the entry from trader-entry
  (or a price you give), puts the stop at the opening-range midpoint by default (or the range low, a
  price, a percent, or a multiple of ATR), rounds a long's stop DOWN to the 5-paise tick, and sets the
  target at 2R (or 1R, or a price). Refuses a stop at or above the entry or a target at or below it.
  Writes trader/plan.json for the Time Machine, Budget Manager and Price Alerts. Long side only.
  Use when the user says "where's my stop", "set my stop and target", "plan the exit", "what's my R".
---

# Exit Planner (NSE)

```bash
python3 trader-exit/exit.py plan --stop or-mid --target 2R --write      # from trader/entry.json
python3 trader-exit/exit.py plan --symbol RELIANCE --entry 1368.05 --or-high 1368 --or-low 1347.4 --write
python3 trader-exit/exit.py plan --stop pct:1 --target price:1409.35 --flat-by 15:15 --write
```

Stops: `or-mid` (default for ORB), `or-low`, `price:X`, `pct:X`, `atr:K`. Targets: `2R` (default), `1R`, `1.5R`, `price:X`.
`flat_by` defaults to 15:15 (config `flat_by`). The plan says the risk per share and the reward:risk **before**
charges; `/trader-budget` and `/trader-risk` re-check both after Zerodha's intraday charges.

## NSE rules this pack assumes (checked against nseindia.com / zerodha.com, 2026-12-02)

- Cash equities, intraday **MIS** only, series EQ. Long side. Times are IST (UTC+05:30, no daylight saving).
- Session 09:15 to 15:30. Opening range 09:15 to 09:30. New entries 09:30 to 14:30. Flat by 15:15:
  Zerodha squares MIS positions off itself around 15:20 and charges for it.
- Prices move in 5-paise ticks. Whole shares only. Amounts are in rupees (₹).
- Holidays: the official 2026 NSE list is built in. 2027 is not published yet (NSE issues it in December),
  so a 2027 date prints a warning. Muhurat trading (Sun 8 Nov 2026) is a special session: not covered.
- Data: Yahoo Finance `.NS` charts. Free, unofficial, can lag. Yahoo's NSE history has no 15:20 and 15:25 bars.
- Not financial advice. Most intraday traders lose money. Nothing here places an order.
