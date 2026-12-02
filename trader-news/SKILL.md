---
name: trader-news
description: >-
  News Monitor for NSE. Tracks Yahoo Finance headlines for each stock you watch and how far each stock is
  from yesterday's close, in IST, showing only what is new since the last check and tagging each item
  (earnings, deal, analyst, halt, regulatory, macro). A second tool, events.py, lists upcoming results dates,
  board meetings and ex-dates from NSE (plain polite requests, or the CSVs you download).
  Use when the user says "any news on RELIANCE", "why is this moving", "morning briefing".
---

# News Monitor (NSE)

```bash
python3 trader-news/news.py --tickers RELIANCE TCS --hours 12      # space-separated
python3 trader-news/news.py                                         # watchlist + plan + portfolio
python3 trader-news/news.py --tickers RELIANCE --dry-run --json
```

Headlines are leads, not facts: open the story before acting. Yahoo's India feed also returns US stories for
short symbols, so check the headline is about the right company. For any name you plan to trade also check results
dates and ex-dates with events.py, and bulk deals, the ASM/GSM surveillance list and circuit limits on nseindia.com.

## Upcoming events (results dates, board meetings, ex-dates)

```bash
python3 trader-news/events.py fetch --symbols RELIANCE TCS --days 30     # plain requests to NSE; stops if refused
python3 trader-news/events.py csv trader/events/*.csv --days 14          # NSE "Download (.csv)" files you saved
```

`fetch` says who it is, makes one request per endpoint, takes no cookies, pretends to be nothing, and never retries or
works around a refusal. If NSE refuses, use the CSV route. Keep it occasional (a morning check), not a polling loop.
The feed shows roughly the next week of meetings: confirm a date on nseindia.com before you act on it.

## NSE rules this pack assumes (checked against nseindia.com / zerodha.com, 2026-12-02)

- Cash equities, intraday **MIS** only, series EQ. Long side. Times are IST (UTC+05:30, no daylight saving).
- Session 09:15 to 15:30. Opening range 09:15 to 09:30. New entries 09:30 to 14:30. Flat by 15:15:
  Zerodha squares MIS positions off itself around 15:20 and charges for it.
- Prices move in 5-paise ticks. Whole shares only. Amounts are in rupees (₹).
- Holidays: the official 2026 NSE list is built in. 2027 is not published yet (NSE issues it in December),
  so a 2027 date prints a warning. Muhurat trading (Sun 8 Nov 2026) is a special session: not covered.
- Data: Yahoo Finance `.NS` charts. Free, unofficial, can lag. Yahoo's NSE history has no 15:20 and 15:25 bars.
- Not financial advice. Most intraday traders lose money. Nothing here places an order.
