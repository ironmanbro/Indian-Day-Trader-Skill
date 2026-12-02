---
name: trader-broker
description: >-
  Order Ticket for Zerodha Kite (NSE, intraday MIS). TICKET ONLY: shows each approved order as a plain ticket
  plus the exact arguments for Kite's `orders` tool (mode=place, product MIS), records your yes word for word,
  and builds the stop-loss as a SECOND ticket (SELL SL-M) to place after the entry fills. It never places
  anything itself. Kite has no paper account and no bracket orders: the account is real money. Use when the
  user says "show the ticket", "place the order", "send it to Kite", "close my position", "flatten".
---

# Order Ticket (Zerodha Kite, MIS)

```bash
python3 trader-broker/ticket.py show                       # every order, READY or not
python3 trader-broker/ticket.py approve --index 1 --reply "yes"
python3 trader-broker/ticket.py result --index 1 --status placed --broker-id 2612020000123
python3 trader-broker/ticket.py fill --symbol RELIANCE --side buy --qty 22 --price 1368.05
python3 trader-broker/ticket.py flatten --symbol RELIANCE --qty 22
python3 trader-broker/ticket.py log
```

The flow for one trade: `show` -> the user says "yes" for that one order -> `approve` records it -> the user
places it in Kite, or asks Claude to call the Kite `orders` tool with exactly the printed arguments. Kite then shows
**its own approval form or link, which the user confirms there**. Claude never approves it for them and never
repeats a mutation after `approval_required`.

- An order is READY only if `/trader-risk` passed this exact order today. "yes to all", "ok", "sure" do not count.
- **No bracket order on Kite.** After the entry fills, make the stop its own ticket (SELL SL-M, trigger = the stop)
  and run it through `/trader-risk` and a new yes. The **target is a price alert** (`/trader-alerts`), not a resting
  order, so a stop and a target can never both fill and leave you short.
- Intraday (MIS) positions are squared off by Zerodha around 15:20 with a fee: flatten by 15:15. Cancel the open
  stop before placing the flatten sell.
- Record fills with `fill` so `/trader-risk` and `/trader-budget` see your real cash and positions.

## NSE rules this pack assumes (checked against nseindia.com / zerodha.com, 2026-12-02)

- Cash equities, intraday **MIS** only, series EQ. Long side. Times are IST (UTC+05:30, no daylight saving).
- Session 09:15 to 15:30. Opening range 09:15 to 09:30. New entries 09:30 to 14:30. Flat by 15:15:
  Zerodha squares MIS positions off itself around 15:20 and charges for it.
- Prices move in 5-paise ticks. Whole shares only. Amounts are in rupees (₹).
- Holidays: the official 2026 NSE list is built in. 2027 is not published yet (NSE issues it in December),
  so a 2027 date prints a warning. Muhurat trading (Sun 8 Nov 2026) is a special session: not covered.
- Data: Yahoo Finance `.NS` charts. Free, unofficial, can lag. Yahoo's NSE history has no 15:20 and 15:25 bars.
- Not financial advice. Most intraday traders lose money. Nothing here places an order.
