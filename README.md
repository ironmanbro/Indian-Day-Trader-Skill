# Indian Day Trader Skill (work in progress)

NSE intraday (MIS) cash-equity port of [Jakeschincariol/day-trader-skill](https://github.com/Jakeschincariol/day-trader-skill) (MIT, see LICENSE).
Not financial advice. Ticket-only: nothing here places an order.

## Ported and checked against live data (2026-12-02)
- IST clock, 9:15-15:30 session, 9:15-9:30 opening range, entries 9:30-14:30, flat by 15:15.
- Official 2026 NSE holiday list (circular NSE/FAOP/71777). 2027 not published yet: add it when NSE issues it.
- Yahoo `.NS` symbols (M&M handled), 5-paise tick, rupee amounts.
- Scanner universe from NSE `EQUITY_L.csv` (series EQ only).
- Budget and risk size and test the max loss and reward:risk AFTER Zerodha MIS charges (rates from zerodha.com/charges, read 2026-12-02).
- Broker produces Kite `orders` (mode=place, product MIS) tickets; the stop is a separate SELL SL-M ticket, the target is a price alert.

- Kite candles can be used instead of Yahoo: `trader-entry/kite_to_chart.py` converts a saved Kite `historical` reply into the chart file the tools read with `--offline`.

## Dropped
- trader-pelosi (US Congress filings) and trader-analyst (SEC XBRL): no Indian equivalent that allows automated access.
- NSE/BSE announcements: both block automated access, so news is Yahoo headlines only.

## Tests
`python -m unittest discover -s tests -v` runs 52 offline tests on real data captured 2026-12-02 (RELIANCE and M&M 5-minute bars,
60 days of RELIANCE history, an excerpt of NSE's equity list). They cover the calendar and IST clock, symbols, the universe,
tick rounding, charges, sizing, the risk window, entry and scanner on real bars, Kite tickets, the time machine and the SKILL.md files.
The original US tests were set aside in `../nse-day-trader-old-tests` (not part of this repo).

## Known limits
- Yahoo `.NS` real-time freshness is unverified: compare with a Kite quote during market hours (09:15-15:30 IST).
- Yahoo's NSE history has no 15:20/15:25 bars, so the time machine replays 73-bar sessions.
- 2027 holidays are not published yet; Muhurat trading is not modelled.
- NSE/BSE announcements, bulk deals and the ASM/GSM lists are not fetched (both exchanges block automated access).
- Zerodha's own MIS-eligible list is smaller than NSE's EQ series; the scanner does not apply it.
- Charges are Zerodha's published rates as read on 2026-12-02; check them, they change.
