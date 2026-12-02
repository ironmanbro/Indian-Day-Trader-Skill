---
name: trader-scanner
description: >-
  Chart Scanner for NSE. Scans every NSE series-EQ stock (about 2,400, from NSE's own EQUITY_L.csv) for
  setups: opening-range breakouts (5-minute bars), 20-day breakouts, flags, oversold bounces. Free Yahoo
  .NS data, 20 symbols a request. Writes trader/watchlist.json. Use when the user says "scan the market",
  "what's breaking out", "find setups", "opening range breakouts", "pre-market watchlist".
---

# Chart Scanner (NSE)

```bash
python3 trader-scanner/scan.py universe                       # NSE EQUITY_L.csv -> trader/universe.txt (series EQ only)
python3 trader-scanner/scan.py daily                          # before the open: daily setups -> trader/watchlist.json
python3 trader-scanner/scan.py daily --symbols RELIANCE,TCS,INFY
python3 trader-scanner/scan.py orb                            # after 09:45 IST: opening-range breakouts so far
python3 trader-scanner/scan.py orb --at 10:15 --or-minutes 15
```

Floors: `--min-price 50` (₹) and, for `daily`, `--min-volume 500000` shares. A chart is usable only when every
5-minute bar from 09:15 to the cutoff is there. Series BE and BZ are dropped (no intraday). **Your broker's
MIS list is smaller than NSE's EQ list** (Zerodha excludes some stocks): check a name before you plan on it.

A scan is a list of charts that match a rule, not stocks to buy. Next: `/trader-news RELIANCE`, `/trader-entry RELIANCE`.

## NSE rules this pack assumes (checked against nseindia.com / zerodha.com, 2026-12-02)

- Cash equities, intraday **MIS** only, series EQ. Long side. Times are IST (UTC+05:30, no daylight saving).
- Session 09:15 to 15:30. Opening range 09:15 to 09:30. New entries 09:30 to 14:30. Flat by 15:15:
  Zerodha squares MIS positions off itself around 15:20 and charges for it.
- Prices move in 5-paise ticks. Whole shares only. Amounts are in rupees (₹).
- Holidays: the official 2026 NSE list is built in. 2027 is not published yet (NSE issues it in December),
  so a 2027 date prints a warning. Muhurat trading (Sun 8 Nov 2026) is a special session: not covered.
- Data: Yahoo Finance `.NS` charts. Free, unofficial, can lag. Yahoo's NSE history has no 15:20 and 15:25 bars.
- Not financial advice. Most intraday traders lose money. Nothing here places an order.
