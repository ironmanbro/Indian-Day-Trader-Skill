---
name: trader-alerts
description: >-
  Price Alerts for NSE. Rings when a price, a stop, a target or a time hits: above/below levels, percent
  moves from the previous close, 09:15 opening bell, and "flat by 15:15". Turns the trade plan into the stop,
  target and flat-by alerts in one go, each ringing once. Free delayed Yahoo .NS quotes, one ticker at a time.
  Writes trader/prices.json for sizing and the risk check. Use when the user says "alert me when", "watch my
  stop", "remind me to close by 3:15", "is the market open", "get me a price".
---

# Price Alerts (NSE)

```bash
python3 trader-alerts/alerts.py add --from-plan                       # stop, target, flat by 15:15
python3 trader-alerts/alerts.py add --symbol RELIANCE --above 1400
python3 trader-alerts/alerts.py add --at 15:15 --label "flat by close"
python3 trader-alerts/alerts.py check                                  # rings what hit, once
python3 trader-alerts/alerts.py quote RELIANCE "M&M" --write
python3 trader-alerts/alerts.py clock                                  # is the NSE open? next open?
```

Quotes are free, delayed and unofficial: for alerts only. **Your broker's price is the one that fills.** Stooq is
not used (it has no NSE data). When the stop alert rings, the exit is yours: `/trader-broker flatten`, then
`/trader-risk` and your yes.

## NSE rules this pack assumes (checked against nseindia.com / zerodha.com, 2026-12-02)

- Cash equities, intraday **MIS** only, series EQ. Long side. Times are IST (UTC+05:30, no daylight saving).
- Session 09:15 to 15:30. Opening range 09:15 to 09:30. New entries 09:30 to 14:30. Flat by 15:15:
  Zerodha squares MIS positions off itself around 15:20 and charges for it.
- Prices move in 5-paise ticks. Whole shares only. Amounts are in rupees (₹).
- Holidays: the official 2026 NSE list is built in. 2027 is not published yet (NSE issues it in December),
  so a 2027 date prints a warning. Muhurat trading (Sun 8 Nov 2026) is a special session: not covered.
- Data: Yahoo Finance `.NS` charts. Free, unofficial, can lag. Yahoo's NSE history has no 15:20 and 15:25 bars.
- Not financial advice. Most intraday traders lose money. Nothing here places an order.
