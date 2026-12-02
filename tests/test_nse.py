"""Offline tests for the NSE port. Real data: Yahoo .NS bars of Wed 2026-12-02 (fixtures/nse).

Run: python -m unittest discover -s tests -v
"""

import datetime
import json
import os
import subprocess
import sys
import unittest

from _load import FIX, ROOT, load

NSE = os.path.join(FIX, "nse")
D = datetime.date
T = datetime.time


def run(script, *args):
    """Run a skill script as a user would; returns (exit code, stdout)."""
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    p = subprocess.run([sys.executable, os.path.join(ROOT, script)] + list(args), capture_output=True,
                       env=env, cwd=ROOT, timeout=120)
    return p.returncode, p.stdout.decode("utf-8", "replace")


entry = load("trader-entry", "entry")
exit_ = load("trader-exit", "exit")
scan = load("trader-scanner", "scan")
alerts = load("trader-alerts", "alerts")
risk = load("trader-risk", "check")
size = load("trader-budget", "size")
ticket = load("trader-broker", "ticket")
events = load("trader-news", "events")
macro = load("india-macro-events", "macro_calendar")
tm = load("trader-timemachine", "timemachine")


class CalendarAndClock(unittest.TestCase):
    def test_ist_has_no_daylight_saving(self):
        for mod in (entry, exit_, scan, alerts, risk, size, ticket):
            self.assertEqual(mod.to_ist(datetime.datetime(2026, 12, 2, 4, 45)), datetime.datetime(2026, 12, 2, 10, 15))
            self.assertEqual(mod.to_ist(datetime.datetime(2026, 6, 2, 4, 45)), datetime.datetime(2026, 6, 2, 10, 15))
            self.assertEqual(mod.ist_to_utc(datetime.datetime(2026, 12, 2, 10, 15)), datetime.datetime(2026, 12, 2, 4, 45))

    def test_session_is_9_15_to_15_30(self):
        for mod in (entry, exit_, scan, alerts):
            self.assertEqual(mod.session(D(2026, 12, 2)), (T(9, 15), T(15, 30)), mod.__name__)

    def test_official_2026_holidays_are_closed(self):
        for d, name in ((D(2026, 1, 26), "Republic Day"), (D(2026, 10, 20), "Dussehra"),
                        (D(2026, 11, 24), "Guru Nanak"), (D(2026, 12, 25), "Christmas")):
            for mod in (entry, scan):
                ok, why = mod.trading_day(d)
                self.assertFalse(ok, "%s %s" % (mod.__name__, d))
                self.assertIn("NSE holiday", why)
                self.assertIn(name.split()[0], why)
                self.assertIsNone(mod.session(d))

    def test_ordinary_days_and_weekends(self):
        self.assertTrue(entry.trading_day(D(2026, 12, 2))[0])
        self.assertTrue(entry.trading_day(D(2026, 11, 9))[0])        # Muhurat Sunday is NOT a normal session
        self.assertFalse(entry.trading_day(D(2026, 12, 5))[0])       # Saturday
        self.assertFalse(entry.trading_day(D(2026, 12, 6))[0])       # Sunday

    def test_us_holidays_are_not_nse_holidays(self):
        self.assertTrue(entry.trading_day(D(2026, 11, 26))[0])       # US Thanksgiving: NSE is open
        self.assertTrue(entry.trading_day(D(2026, 7, 3))[0])

    def test_calendar_years_say_only_2026(self):
        self.assertEqual(entry.CALENDAR_YEARS, (2026,))

    def test_next_open_skips_holiday_and_weekend(self):
        self.assertEqual(entry.next_open(D(2026, 12, 24)), "2026-12-28 09:15")   # 25th holiday, 26-27 weekend


class Symbols(unittest.TestCase):
    def test_entry_symbol(self):
        self.assertEqual(entry.yahoo_symbol("reliance"), "RELIANCE.NS")
        self.assertEqual(entry.yahoo_symbol("M&M"), "M&M.NS")
        self.assertEqual(entry.yahoo_symbol("RELIANCE.BO"), "RELIANCE.BO")
        self.assertEqual(entry.yahoo_symbol("^NSEI"), "^NSEI")
        self.assertEqual(entry.yahoo_symbol("BAJAJ-AUTO"), "BAJAJ-AUTO.NS")

    def test_chart_path_is_url_safe_for_ampersand(self):
        self.assertIn("/chart/M%26M.NS?", entry.chart_path("M&M", "1d", "5m"))
        self.assertIn("/chart/%5ENSEI?" if False else "/chart/^NSEI?", entry.chart_path("^NSEI", "1d", "5m"))

    def test_scanner_symbols(self):
        self.assertEqual(scan.to_yahoo("M&M"), "M%26M.NS")
        self.assertEqual(scan.from_yahoo("RELIANCE.NS"), "RELIANCE")
        self.assertEqual(scan.from_yahoo("M&M.NS"), "M&M")
        self.assertIn("symbols=RELIANCE.NS,M%26M.NS", scan.spark_path(["RELIANCE", "M&M"], "1d", "5m"))

    def test_exit_timemachine_alerts_symbols(self):
        self.assertEqual(exit_._ysym("tcs"), "TCS.NS")
        self.assertEqual(tm._ysym("INFY"), "INFY.NS")
        self.assertIn("/chart/RELIANCE.NS?", alerts.yahoo_url("RELIANCE"))
        self.assertIn("/chart/M%26M.NS?", alerts.yahoo_url("M&M"))


class Universe(unittest.TestCase):
    def setUp(self):
        with open(os.path.join(NSE, "EQUITY_L.csv"), encoding="utf-8") as fh:
            self.text = fh.read()

    def test_only_series_eq_is_kept(self):
        kept, counts, _ = scan.build_universe({"EQUITY_L.csv": self.text})
        syms = dict(kept)
        self.assertIn("360ONE", syms)
        self.assertIn("M&M", syms)
        self.assertIn("BAJAJ-AUTO", syms)
        self.assertNotIn("21STCENMGM", syms)                     # series BE: no intraday
        self.assertTrue(counts.get("series BE"))
        self.assertTrue(counts.get("series BZ"))
        self.assertEqual(counts["rows"], sum(v for k, v in counts.items() if k != "rows"))

    def test_bad_file_is_refused(self):
        with self.assertRaises(scan.ScanError):
            scan.build_universe({"EQUITY_L.csv": "a|b|c\n1|2|3\n"})


class TickAndMoney(unittest.TestCase):
    def test_budget_rounds_to_5_paise(self):
        self.assertEqual(size.round_cent(1368.03), 1368.05)
        self.assertEqual(size.round_cent(1368.02), 1368.0)
        self.assertEqual(size.round_cent(358.325), 358.35)

    def test_exit_rounds_to_5_paise(self):
        from decimal import Decimal
        self.assertEqual(exit_.cents("1368.03"), Decimal("1368.05"))
        self.assertEqual(exit_.floor_cents("1347.44"), Decimal("1347.40"))   # a stop rounds away from the entry
        self.assertEqual(exit_.floor_cents("1347.40"), Decimal("1347.40"))

    def test_risk_rounds_to_5_paise(self):
        self.assertEqual(risk._cent(366.475), 366.5)

    def test_money_uses_rupee(self):
        self.assertTrue(size.money(1250).startswith("₹"))
        self.assertTrue(risk.money(1250).startswith("₹"))
        self.assertTrue(exit_.money(1250).startswith("₹"))


class Charges(unittest.TestCase):
    """Zerodha intraday equity, hand-checked: 100 shares bought at 1000, sold at 1010."""
    EXPECT = {"brokerage": 40.0, "stt": 25.25, "exchange": 6.17, "sebi": 0.2, "stamp": 3.0, "gst": 8.35, "total": 82.97}

    def test_known_trade(self):
        self.assertEqual(size.india_costs(1000, 1010, 100), self.EXPECT)

    def test_size_and_risk_agree(self):
        for args in ((1000, 1010, 100), (1368.05, 1347.4, 22), (50, 49, 1)):
            self.assertEqual(size.india_costs(*args), risk.india_costs(*args))

    def test_brokerage_is_percent_until_the_cap(self):
        small = size.india_costs(100, 100, 100)          # Rs 10,000 a side: 0.03% = Rs 3
        self.assertEqual(small["brokerage"], 6.0)
        big = size.india_costs(1000, 1000, 1000)         # Rs 10,00,000 a side: capped at Rs 20
        self.assertEqual(big["brokerage"], 40.0)

    def test_stt_is_sell_side_and_stamp_is_buy_side(self):
        c = size.india_costs(1000, 1000, 100)
        self.assertEqual(c["stt"], 25.0)                 # 0.025% of Rs 1,00,000 sell
        self.assertEqual(c["stamp"], 3.0)                # 0.003% of Rs 1,00,000 buy

    def test_override_from_config(self):
        c = size.india_costs(1000, 1010, 100, {"brokerage_cap": 0, "stt_sell_pct": 0})
        self.assertEqual(c["brokerage"], 0.0)
        self.assertEqual(c["stt"], 0.0)


PLAN = {"symbol": "RELIANCE", "side": "buy", "entry": 1368.05, "stop": 1347.40, "target": 1409.35,
        "date": "2026-12-02", "setup": "orb", "entry_time": "10:05 AM", "flat_by": "15:15"}


class Sizing(unittest.TestCase):
    def test_max_loss_includes_charges(self):
        s = size.size_trade(PLAN, {"budget": 50000, "max_loss_per_trade_inr": 500})
        self.assertIsNone(s["refusal"])
        self.assertEqual(s["qty"], 22)
        self.assertLessEqual(s["max_loss"], 500)
        # one more share would break the cap once charges are counted
        q = s["qty"] + 1
        over = q * s["risk_per_share"] + size.india_costs(s["entry"], s["stop"], q)["total"]
        self.assertGreater(over, 500)
        self.assertEqual(s["bound_by"], "max loss")
        self.assertAlmostEqual(s["charges_at_stop"], size.india_costs(s["entry"], s["stop"], 22)["total"], 2)

    def test_net_reward_risk_is_after_charges(self):
        s = size.size_trade(PLAN, {"budget": 50000, "max_loss_per_trade_inr": 500})
        gross = (1409.35 - 1368.05) / (1368.05 - 1347.40)
        self.assertLess(s["net_reward_risk"], gross * 1.0 + 0.001)
        self.assertGreater(s["net_reward_risk"], 1.0)

    def test_thin_target_is_refused_after_charges(self):
        plan = dict(PLAN, target=1370.0)
        s = size.size_trade(plan, {"budget": 50000, "max_loss_per_trade_inr": 500, "min_reward_risk": 1.0})
        self.assertEqual(s["qty"] > 0, True)
        self.assertIn("after charges", s["refusal"])
        self.assertIsNone(size.bracket_order(s))

    def test_stop_must_be_below_entry(self):
        with self.assertRaises(size.SizeError):
            size.size_trade(dict(PLAN, stop=1370.0), {"budget": 50000})

    def test_whole_shares_only(self):
        s = size.size_trade(PLAN, {"budget": 5000, "max_loss_per_trade_inr": 500})
        self.assertEqual(s["qty"], int(s["qty"]))
        self.assertLessEqual(s["cost"], 5000 * 0.75 + 0.01)


class RiskWindow(unittest.TestCase):
    CFG = dict(risk.DEFAULTS)

    def window(self, y, m, d, hh, mm):
        return risk.window_check(datetime.datetime(y, m, d, hh, mm), self.CFG)

    def test_inside_the_window(self):
        reasons, warns = self.window(2026, 12, 2, 10, 0)
        self.assertEqual(reasons, [])
        self.assertEqual(warns, [])       # no phantom early-close warning (NSE has none)

    def test_before_and_after_entry_window(self):
        reasons, _ = self.window(2026, 12, 2, 9, 20)
        self.assertIn("no new entries before 09:30", reasons[0])
        reasons, _ = self.window(2026, 12, 2, 14, 45)
        self.assertIn("no new entries after 14:30", reasons[0])

    def test_closed_market_and_holiday(self):
        reasons, _ = self.window(2026, 12, 2, 15, 45)
        self.assertIn("market is closed", reasons[0])
        reasons, _ = self.window(2026, 12, 25, 10, 0)
        self.assertIn("NSE holiday", reasons[0])

    def test_defaults_are_nse_times(self):
        self.assertEqual((self.CFG["no_entries_before"], self.CFG["no_entries_after"], self.CFG["flat_by"]),
                         ("09:30", "14:30", "15:15"))


class EntryOnRealBars(unittest.TestCase):
    def check(self, sym, now, *extra):
        code, out = run("trader-entry/entry.py", "check", sym, "--now", now, "--offline", NSE, "--json", *extra)
        self.assertIn(code, (0, 1), out)
        return json.loads(out)

    def test_reliance_opening_range_and_waiting(self):
        r = self.check("RELIANCE", "2026-12-02 10:00")
        self.assertEqual(r["status"], "waiting")
        self.assertEqual(r["opening_range"]["high"], 1368.0)
        self.assertEqual(r["opening_range"]["low"], 1347.4)
        self.assertEqual(r["symbol"], "RELIANCE.NS")

    def test_mm_triggers_at_10_05(self):
        r = self.check("M&M", "2026-12-02 10:15")
        self.assertEqual(r["status"], "triggered")
        self.assertEqual(r["trigger"]["close_time"], "10:05")
        self.assertAlmostEqual(r["trigger"]["price"], 3391.6, 2)
        self.assertEqual(r["opening_range"]["high"], 3391.4)

    def test_no_trigger_before_the_bar_closes(self):
        r = self.check("M&M", "2026-12-02 10:02")
        self.assertNotEqual(r["status"], "triggered")

    def test_pre_open(self):
        r = self.check("RELIANCE", "2026-12-02 09:00")
        self.assertEqual(r["phase"], "pre-open")
        self.assertIn("NSE opens at 9:15", r["reason"])

    def test_holiday(self):
        code, out = run("trader-entry/entry.py", "check", "RELIANCE", "--now", "2026-12-25 10:00",
                        "--offline", NSE, "--json")
        r = json.loads(out)
        self.assertEqual(r["phase"], "closed")
        self.assertIn("NSE is closed", r["reason"])


class ScannerOnRealBars(unittest.TestCase):
    def orb(self, now):
        code, out = run("trader-scanner/scan.py", "orb", "--offline", os.path.join(NSE, "charts"), "--now", now, "--min-price", "0",
                        "--symbols", "RELIANCE,M&M", "--no-write", "--json")
        return json.loads(out)

    def test_mm_is_a_hit_and_reliance_is_not(self):
        doc = self.orb("2026-12-02 10:15")
        syms = [h["symbol"] for h in doc["hits"]]
        self.assertIn("M&M", syms)
        self.assertNotIn("RELIANCE", syms)
        hit = [h for h in doc["hits"] if h["symbol"] == "M&M"][0]
        self.assertEqual(hit["or_high"], 3391.4)

    def test_nothing_before_the_range_is_done(self):
        code, out = run("trader-scanner/scan.py", "orb", "--offline", os.path.join(NSE, "charts"), "--now", "2026-12-02 09:25",
                        "--min-price", "0", "--symbols", "RELIANCE", "--no-write", "--json")
        self.assertNotEqual(code, 0)


class RealWorldSymbolsAndDefaults(unittest.TestCase):
    def test_risk_accepts_nse_symbols(self):
        for sym in ("RELIANCE", "M&M", "BAJAJ-AUTO", "M&M.NS", "20MICRONS", "HDFCBANK"):
            self.assertTrue(risk.TICKER.match(sym), sym)
        for sym in ("", "reliance lower", "A/B", "TOOLONGTOOLONGTOOLONGTOOLONG"):
            self.assertFalse(risk.TICKER.match(sym), sym)

    def test_risk_and_budget_defaults_agree(self):
        for key in ("max_order_inr", "min_order_inr", "max_loss_per_trade_inr", "max_daily_loss_inr",
                    "no_entries_before", "no_entries_after", "flat_by", "max_position_pct", "cash_buffer_pct"):
            self.assertEqual(risk.DEFAULTS[key], size.DEFAULTS[key], key)

    def test_order_symbol_has_no_ns_suffix_for_kite(self):
        s = size.size_trade(dict(PLAN, symbol="M&M.NS"), {"budget": 50000, "max_loss_per_trade_inr": 500})
        self.assertEqual(s["symbol"], "M&M")

    def test_binding_limit_is_named_correctly(self):
        # Rs 10,000 budget, Rs 200 max loss, M&M at 3391.60: the cap and the cash bind, NOT the max loss
        plan = {"symbol": "M&M.NS", "side": "buy", "entry": 3391.6, "stop": 3371.05, "target": 3432.7, "date": "2026-12-02"}
        s = size.size_trade(plan, {"budget": 10000, "max_loss_per_trade_inr": 200})
        self.assertEqual(s["qty"], 2)
        self.assertNotEqual(s["bound_by"], "max loss")
        ml = [l for l in s["limits"] if l["name"] == "max loss"][0]
        self.assertGreater(ml["shares"], 2)
        self.assertEqual(s["charges_at_stop"], size.india_costs(3391.6, 3371.05, 2)["total"])


class UpcomingEvents(unittest.TestCase):
    """events-*.json are NSE's real answers saved on 2026-12-02. The CSV below is a SYNTHETIC sample in NSE's
    column style, to test the reader; check it against a real download before trusting a new export."""
    TODAY = datetime.date(2026, 12, 2)
    CSV = ("SYMBOL,COMPANY NAME,PURPOSE,BOARD MEETING DATE" + chr(10) +
           "RELIANCE,Reliance Industries Limited,Financial Results,15-Dec-2026" + chr(10) +
           "TCS,Tata Consultancy Services Limited,Dividend,03-12-2026" + chr(10) +
           "INFY,Infosys Limited,Financial Results,2026-11-01" + chr(10))

    def api(self, name):
        rows = json.load(open(os.path.join(NSE, "events-%s.json" % name), encoding="utf-8"))
        return events.from_api(name, rows)

    def test_real_api_rows_become_events(self):
        ev = self.api("board_meetings_and_results") + self.api("corporate_actions")
        self.assertGreater(len(ev), 20)
        jk = [e for e in ev if e["symbol"] == "JKSHAH"][0]
        self.assertEqual((jk["date"], jk["kind"]), (datetime.date(2026, 12, 3), "results"))
        split = [e for e in ev if e["symbol"] == "SPAL"][0]
        self.assertEqual((split["date"], split["kind"]), (datetime.date(2026, 12, 10), "corporate action"))

    def test_filters_by_symbol_and_window(self):
        ev = self.api("board_meetings_and_results") + self.api("corporate_actions")
        only = events.upcoming(ev, ["idfcfirstb", "IREDA.NS"], 14, self.TODAY)
        self.assertEqual({e["symbol"] for e in only}, {"IDFCFIRSTB", "IREDA"})
        self.assertEqual(events.upcoming(ev, [], 0, self.TODAY)[0]["date"], self.TODAY) if any(e["date"] == self.TODAY for e in ev) else None
        self.assertTrue(all(self.TODAY <= e["date"] <= self.TODAY + datetime.timedelta(days=3)
                            for e in events.upcoming(ev, [], 3, self.TODAY)))

    def test_csv_reader_finds_columns_by_name_and_skips_past_dates(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "event-calendar.csv")
            open(path, "w", encoding="utf-8").write(self.CSV)
            ev = events.read_csv(path)
            self.assertEqual(len(ev), 3)
            up = events.upcoming(ev, [], 30, self.TODAY)
            self.assertEqual([e["symbol"] for e in up], ["TCS", "RELIANCE"])     # INFY is in the past
            self.assertEqual(up[1]["kind"], "results")

    def test_csv_without_symbol_column_is_refused(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "bad.csv")
            open(path, "w", encoding="utf-8").write("A,B" + chr(10) + "1,2" + chr(10))
            with self.assertRaises(events.EventsError):
                events.read_csv(path)

    def test_fetch_stops_on_a_refusal_and_never_retries(self):
        import io
        import unittest.mock as mock
        import urllib.error
        calls = []

        def refuse(req, timeout=0):
            calls.append(req.full_url)
            raise urllib.error.HTTPError(req.full_url, 403, "Forbidden", {}, io.BytesIO(b""))

        args = events.argparse.Namespace(symbols=[], days=7, json=False)
        with mock.patch.object(events.urllib.request, "urlopen", refuse), mock.patch("sys.stderr", io.StringIO()) as err:
            self.assertEqual(events.cmd_fetch(args), 2)
        self.assertEqual(len(calls), 1)                      # one request, no retry, no second endpoint
        self.assertIn("does not work around a refusal", err.getvalue())

    def test_requests_say_who_they_are_and_carry_no_cookies(self):
        import unittest.mock as mock
        seen = []

        class Resp:
            def __enter__(self): return self
            def __exit__(self, *a): return False
            def read(self): return b"[]"

        def spy(req, timeout=0):
            seen.append(dict(req.header_items()))
            return Resp()

        with mock.patch.object(events.urllib.request, "urlopen", spy):
            events.get_json(events.ENDPOINTS["corporate_actions"])
        h = {k.lower(): v for k, v in seen[0].items()}
        self.assertIn("nse-day-trader", h["user-agent"])
        self.assertNotIn("cookie", h)
        self.assertNotIn("referer", h)


class MacroCalendar(unittest.TestCase):
    DOC = macro.load()

    def test_mpc_meeting_in_progress_on_dec_3(self):
        items = macro.upcoming(self.DOC, datetime.date(2026, 12, 3), 30)
        mpc = [e for e in items if e["kind"] == "RBI MPC"][0]
        self.assertTrue(mpc["in_progress"])
        self.assertEqual((mpc["start"], mpc["end"]), ("2026-12-02", "2026-12-04"))

    def test_past_events_drop_out_and_window_is_respected(self):
        self.assertEqual([e for e in macro.upcoming(self.DOC, datetime.date(2026, 12, 5), 2) if e["kind"] == "RBI MPC"], [])
        far = [e["start"] for e in macro.upcoming(self.DOC, datetime.date(2026, 12, 5), 60)]
        self.assertIn("2026-12-08", far)

    def test_unverified_and_inferred_dates_are_flagged(self):
        text = macro.render(self.DOC, macro.upcoming(self.DOC, datetime.date(2026, 12, 2), 120), datetime.date(2026, 12, 2), 120)
        self.assertIn("UNVERIFIED", text)                     # the 2027 FOMC dates
        self.assertIn("decision day inferred", text)          # RBI decision days
        self.assertIn("MOSPI", text)                          # says what is missing

    def test_stale_file_is_called_out(self):
        self.assertTrue(any("STALE" in n for n in macro.notes(self.DOC, datetime.date(2027, 3, 1))))
        self.assertFalse(any("STALE" in n for n in macro.notes(self.DOC, datetime.date(2026, 12, 20))))

    def test_every_event_has_a_source_and_a_verified_flag(self):
        for e in self.DOC["events"]:
            self.assertTrue(e["source"].startswith("https://"), e)
            self.assertIn("verified", e)

    def test_skill_file_matches_its_folder_and_commands_exist(self):
        text = open(os.path.join(ROOT, "india-macro-events", "SKILL.md"), encoding="utf-8").read()
        self.assertTrue(text.startswith("---" + chr(10) + "name: india-macro-events" + chr(10)))
        self.assertTrue(os.path.exists(os.path.join(ROOT, "trader-news", "events.py")))
        code, out = run("india-macro-events/macro_calendar.py", "--today", "2026-12-02", "--days", "10")
        self.assertEqual(code, 0)
        self.assertIn("RBI MPC", out)


class KiteImport(unittest.TestCase):
    KITE = os.path.join(NSE, "kite-RELIANCE-5m-0915-1015.json")

    def convert(self, out):
        code, text = run("trader-entry/kite_to_chart.py", self.KITE, "--symbol", "RELIANCE", "--prev-close", "1369.10", "--out", out)
        self.assertEqual(code, 0, text)
        return text

    def test_converts_to_a_chart_entry_can_read(self):
        import tempfile
        with tempfile.TemporaryDirectory() as out:
            self.assertIn("12 candles, 09:15 to 10:10", self.convert(out))
            doc = json.load(open(os.path.join(out, "RELIANCE.json"), encoding="utf-8"))
            meta = doc["chart"]["result"][0]["meta"]
            self.assertEqual((meta["symbol"], meta["source"], meta["chartPreviousClose"]), ("RELIANCE.NS", "kite", 1369.1))

    def test_entry_gives_the_same_answer_on_kite_and_yahoo_bars(self):
        import tempfile
        with tempfile.TemporaryDirectory() as out:
            self.convert(out)
            k = json.loads(run("trader-entry/entry.py", "check", "RELIANCE", "--now", "2026-12-02 10:10", "--offline", out, "--json")[1])
            y = json.loads(run("trader-entry/entry.py", "check", "RELIANCE", "--now", "2026-12-02 10:10", "--offline", NSE, "--json")[1])
        self.assertEqual(k["source"], "kite")
        self.assertEqual(y["source"], "yahoo")
        for key in ("status", "level", "opening_range"):
            self.assertEqual(k[key]["high"] if key == "opening_range" else k[key],
                             y[key]["high"] if key == "opening_range" else y[key], key)
        self.assertEqual(k["opening_range"]["low"], y["opening_range"]["low"])
        self.assertEqual(k["last"]["close"], y["last"]["close"])

    def test_bad_input_is_refused(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            bad = os.path.join(d, "bad.json")
            open(bad, "w").write("{\"data\": []}")
            code, _ = run("trader-entry/kite_to_chart.py", bad, "--symbol", "RELIANCE", "--out", d)
            self.assertEqual(code, 2)


class KiteTickets(unittest.TestCase):
    ORDER = {"symbol": "RELIANCE", "side": "buy", "qty": "22", "type": "market", "time_in_force": "day",
             "order_class": "bracket", "take_profit_limit_price": "1409.35", "stop_loss_stop_price": "1347.40",
             "plan": {"entry": 1368.05, "stop": 1347.4, "target": 1409.35, "max_loss": 486.0}}

    def test_entry_arguments_for_kite_orders_tool(self):
        self.assertEqual(ticket.tool_input(self.ORDER), {
            "mode": "place", "variety": "regular", "exchange": "NSE", "tradingsymbol": "RELIANCE",
            "transaction_type": "BUY", "order_type": "MARKET", "product": "MIS", "quantity": 22, "validity": "DAY"})

    def test_limit_entry_has_a_price(self):
        o = dict(self.ORDER, type="limit", limit_price="1368.05")
        t = ticket.tool_input(o)
        self.assertEqual((t["order_type"], t["price"]), ("LIMIT", 1368.05))

    def test_stop_is_a_separate_sell_slm_ticket(self):
        st = ticket.stop_ticket(self.ORDER)
        self.assertEqual((st["transaction_type"], st["order_type"], st["trigger_price"], st["quantity"], st["product"]),
                         ("SELL", "SL-M", 1347.4, 22, "MIS"))

    def test_fingerprint_matches_the_risk_check(self):
        self.assertEqual(ticket.fingerprint(self.ORDER), risk.fingerprint(self.ORDER))

    def test_no_stop_ticket_for_a_sell(self):
        self.assertIsNone(ticket.stop_ticket(dict(self.ORDER, side="sell")))

    def test_plain_words_say_target_is_an_alert(self):
        text = ticket.plain(self.ORDER)
        self.assertIn("price alert", text)
        self.assertIn("max loss about", text)

    def test_nothing_alpaca_left_and_never_places(self):
        src = open(os.path.join(ROOT, "trader-broker", "ticket.py"), encoding="utf-8").read()
        self.assertFalse("place_stock_order" in src)
        self.assertFalse("alpaca" in src.lower().replace("no alpaca", ""))
        self.assertFalse("urllib" in src)          # the ticket tool never talks to a broker


class TimeMachine(unittest.TestCase):
    def test_session_is_73_bars_because_yahoo_drops_the_last_two(self):
        self.assertEqual(tm.SESSION_BARS, 73)
        self.assertEqual((tm.OPEN_MIN, tm.CLOSE_MIN), (9 * 60 + 15, 15 * 60 + 20))
        self.assertEqual((tm.CLOSE_MIN - tm.OPEN_MIN) // 5, tm.SESSION_BARS)

    def test_full_sessions_from_60_days_of_real_bars(self):
        text = open(os.path.join(NSE, "RELIANCE-60d5m.json"), encoding="utf-8").read()
        now = datetime.datetime(2026, 12, 2, 16, 0)          # naive UTC: after the close
        meta, bars, dropped = tm.parse_bars(tm.chart_result(text, "RELIANCE"), now)
        days = tm.split_sessions(bars)
        full, short = tm.full_sessions(days, "2026-12-02")
        self.assertGreaterEqual(len(full), 20)
        for d, bars_ in full:
            self.assertEqual(len(bars_), 73, d)
            self.assertTrue(entry.trading_day(datetime.date.fromisoformat(d))[0], d)   # never a holiday or weekend

    def test_pool_has_one_slot_per_bar(self):
        text = open(os.path.join(NSE, "RELIANCE-60d5m.json"), encoding="utf-8").read()
        now = datetime.datetime(2026, 12, 2, 16, 0)
        _, bars, _ = tm.parse_bars(tm.chart_result(text, "RELIANCE"), now)
        full, _ = tm.full_sessions(tm.split_sessions(bars), "2026-12-02")
        self.assertEqual(len(tm.build_pool(full)), 73)


class RepoShape(unittest.TestCase):
    def test_us_only_skills_are_gone(self):
        for d in ("trader-pelosi", "trader-analyst"):
            self.assertFalse(os.path.exists(os.path.join(ROOT, d)), d)

    def test_skill_files_are_nse_and_match_their_folder(self):
        import glob
        files = glob.glob(os.path.join(ROOT, "trader-*", "SKILL.md"))
        self.assertEqual(len(files), 9)
        for f in files:
            text = open(f, encoding="utf-8").read()
            folder = os.path.basename(os.path.dirname(f))
            self.assertTrue(text.startswith("---\nname: " + folder + "\n"), f)
            for bad in ("TSLA", "Alpaca", "NYSE", "Nasdaq", "New York", "place_stock_order"):
                self.assertFalse(bad in text, folder + " mentions " + bad)
            self.assertTrue("IST" in text, folder)

    def test_documented_commands_exist(self):
        import glob
        import re
        pat = re.compile(r"python3 (trader-[a-z]+/[a-z]+\.py)( [a-z]+)?")
        for f in glob.glob(os.path.join(ROOT, "trader-*", "SKILL.md")):
            text = open(f, encoding="utf-8").read()
            for m in pat.finditer(text):
                script, sub = m.group(1), (m.group(2) or "").strip()
                self.assertTrue(os.path.exists(os.path.join(ROOT, script)), script)
                if sub:
                    code, out = run(script, sub, "--help")
                    self.assertEqual(code, 0, script + " " + sub + " is not a command")

    def test_every_script_compiles_and_has_no_us_market_words(self):
        import glob
        for f in glob.glob(os.path.join(ROOT, "trader-*", "*.py")):
            src = open(f, encoding="utf-8").read()
            compile(src, f, "exec")
            for bad in ("America/New_York", "NYSE", "Nasdaq", "nasdaqtrader", "eastern_offset"):
                self.assertFalse(bad in src, "%s mentions %s" % (os.path.basename(f), bad))


if __name__ == "__main__":
    unittest.main()
