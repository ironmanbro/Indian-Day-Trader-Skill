---
name: trader-risk
description: >-
  Risk Manager for NSE. Checks every proposed order against your limits and stops anything over them:
  max loss per trade (charges included), daily loss, trades per day, reward:risk after charges, the entry
  window (09:30 to 14:30 IST), position size, cash, duplicates, a required stop. Verdict per order: PASS or
  BLOCK with the reason. Use when the user says "is this safe", "check my risk", "does this pass my rules",
  or after trader-budget writes an order.
---

# Risk Manager (NSE)

```bash
python3 trader-risk/check.py                    # trader/orders.json -> trader/risk.json
python3 trader-risk/check.py --now "2026-12-02 10:15" --json
```

Every verdict carries the order's fingerprint; `/trader-broker` only shows an order as READY if it passed this
exact order today. Checks: size (`min_order_inr`, `max_order_inr`), loss (`max_loss_per_trade_inr`, charges
included), daily loss (`max_daily_loss_inr`), trades per day, reward:risk (`min_reward_risk`, after charges),
the entry window, cash buffer, position cap, duplicates, and the daily order limit. A sell that only closes what
you hold is never blocked by the daily limits or the entry window.

## NSE rules this pack assumes (checked against nseindia.com / zerodha.com, 2026-12-02)

- Cash equities, intraday **MIS** only, series EQ. Long side. Times are IST (UTC+05:30, no daylight saving).
- Session 09:15 to 15:30. Opening range 09:15 to 09:30. New entries 09:30 to 14:30. Flat by 15:15:
  Zerodha squares MIS positions off itself around 15:20 and charges for it.
- Prices move in 5-paise ticks. Whole shares only. Amounts are in rupees (₹).
- Holidays: the official 2026 NSE list is built in. 2027 is not published yet (NSE issues it in December),
  so a 2027 date prints a warning. Muhurat trading (Sun 8 Nov 2026) is a special session: not covered.
- Data: Yahoo Finance `.NS` charts. Free, unofficial, can lag. Yahoo's NSE history has no 15:20 and 15:25 bars.
- Not financial advice. Most intraday traders lose money. Nothing here places an order.
