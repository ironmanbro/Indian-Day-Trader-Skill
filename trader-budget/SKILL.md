---
name: trader-budget
description: >-
  Budget Manager for NSE. Sizes every position to your budget and your max loss per trade, in whole shares,
  AFTER Zerodha's intraday (MIS) charges: brokerage, STT, exchange fee, SEBI fee, stamp duty and GST. Reads
  the plan from trader-exit, says which limit decided the size, and writes one proposed order to
  trader/orders.json. A stop too far for your max loss, or a target that is too thin once charges are
  paid, is a plain refusal. Nothing is placed. Use when the user says "how many shares", "size this
  trade", "I have ₹50,000", "I only want to risk ₹500 a trade".
---

# Budget Manager (NSE)

```bash
python3 trader-budget/size.py --write                       # trader/plan.json -> trader/orders.json
python3 trader-budget/size.py --budget 50000 --json
python3 trader-budget/size.py --limit 1368.05 --write        # a limit order
```

Rules live in `trader/config.json` (see `trader-budget/config.example.json`): `budget`, `cash_buffer_pct`,
`max_position_pct`, `max_order_inr`, `min_order_inr`, `max_loss_per_trade_inr`, `max_daily_loss_inr`,
`max_trades_per_day`, `min_reward_risk`, `no_entries_before`, `no_entries_after`, `flat_by`, optional `charges`.

Shares = the smallest of: max loss, position cap, max order, cash after the buffer. **Max loss includes the charges
at the stop**, and reward:risk is measured after the charges at the target.

Charges (Zerodha, intraday equity, read from zerodha.com/charges on 2026-12-02; they change, so check): brokerage
0.03% or ₹20 per order whichever is lower; STT 0.025% on the sell side; NSE exchange fee 0.00307% of turnover;
SEBI ₹10 per crore; stamp 0.003% on the buy side; GST 18% on brokerage + exchange fee + SEBI. Override any of them
with a `"charges": {...}` object (`brokerage_pct`, `brokerage_cap`, `stt_sell_pct`, `exchange_pct`,
`sebi_per_crore`, `stamp_buy_pct`, `gst_pct`).

## NSE rules this pack assumes (checked against nseindia.com / zerodha.com, 2026-12-02)

- Cash equities, intraday **MIS** only, series EQ. Long side. Times are IST (UTC+05:30, no daylight saving).
- Session 09:15 to 15:30. Opening range 09:15 to 09:30. New entries 09:30 to 14:30. Flat by 15:15:
  Zerodha squares MIS positions off itself around 15:20 and charges for it.
- Prices move in 5-paise ticks. Whole shares only. Amounts are in rupees (₹).
- Holidays: the official 2026 NSE list is built in. 2027 is not published yet (NSE issues it in December),
  so a 2027 date prints a warning. Muhurat trading (Sun 8 Nov 2026) is a special session: not covered.
- Data: Yahoo Finance `.NS` charts. Free, unofficial, can lag. Yahoo's NSE history has no 15:20 and 15:25 bars.
- Not financial advice. Most intraday traders lose money. Nothing here places an order.
