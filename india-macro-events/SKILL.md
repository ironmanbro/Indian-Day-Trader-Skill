---
name: india-macro-events
description: >-
  Upcoming events that move Indian stocks, and which sectors they touch: RBI MPC meetings and the repo rate,
  US FOMC dates (they move FII flows), and company results dates, board meetings and ex-dates from NSE. Use when
  the user asks "what's coming this week", "RBI policy", "will the repo rate affect my stocks", "any results due on
  my holdings", "morning event briefing". It lists dates and explains likely sector effects with the evidence
  behind them. It does not predict prices and is not investment advice.
---

# India macro and company events

## Steps

1. **Macro dates (RBI, US Fed).** Run `python india-macro-events/macro_calendar.py --days 30`. It reads
   `macro_calendar.json`: dates copied from official pages, each with a source, a verified flag, and the date the file
   was last checked. It warns if the file is more than 45 days old. **MOSPI (CPI, GDP, IIP) dates are not in it yet**:
   mospi.gov.in gave a plain fetch no links. Open its Release Calendar, send the URL, and add the dates to the JSON.
2. **Refresh the macro file when it is stale or a meeting has passed.** Re-read the official pages
   (rbi.org.in policy schedule and homepage rate, federalreserve.gov/monetarypolicy/fomccalendars.htm), say what changed,
   and update `macro_calendar.json` with a new `as_of`. Mark any date you could not read verbatim `"verified": false`.
3. **Corporate actions (dividends, splits, bonus).** If the Bhavcopy MCP tool `get_corporate_actions` is available, call
   it for each symbol: it returns exact ex-dates. Use `fromDate` today and `toDate` a few months ahead.
4. **Results dates and board meetings.** Run `python trader-news/events.py fetch --symbols <SYMBOL ...> --days 30`
   (plain, polite requests; stops if NSE refuses). If it is refused, use the CSVs downloaded from nseindia.com >
   Corporate Filings: `python trader-news/events.py csv trader/events/*.csv --days 30`. The feed covers about the next
   week: confirm a date on nseindia.com before acting on it.
5. **Explain macro first, then stocks.** Before listing stock-specific dates, say what the macro events are, which
   sectors they usually touch (below), and what the stock's own history shows if you have checked it.

## Likely sector effects (starting points, not rules)

| Event | Usually helps | Usually hurts or mixed | Why |
|---|---|---|---|
| Repo rate cut | Real estate, autos, NBFCs, capital-heavy firms | Banks with cheap deposits (margins can shrink at first) | Cheaper loans lift demand; banks' lending rates fall faster than deposit costs |
| Repo rate hike | Banks with strong deposit franchises (sometimes) | Real estate, autos, NBFCs, highly indebted firms | Costlier loans cut demand and raise interest bills |
| Hawkish FOMC (US rates up or kept high) | Exporters (IT, pharma) via a weaker rupee | Rate-sensitive sectors; FII selling can pressure the whole market | Dearer dollars pull money out of emerging markets |
| Dovish FOMC | Broad market, FII-heavy large caps | Exporters (stronger rupee) | Money flows back toward emerging markets |

Markets price in what people expect. A hike that was fully expected can move prices little, and a hold can move them
when a cut was hoped for. So say "surprise versus expectation decides the move" and show how the stock or sector
reacted on past decision days (a price-data event study) before calling a direction. Expectations are not available
from free data, so state the direction as a possibility with its confidence, never as a forecast.

## Rules

- Mark every date with its source and say if it is unverified or inferred (RBI decision days are inferred from the
  last day of the meeting).
- Today's repo rate and last change come from `macro_calendar.json`: quote them with their `as_of`.
- Never present an event as a reason to buy or sell. Not financial advice; a SEBI-registered adviser gives personal advice.
