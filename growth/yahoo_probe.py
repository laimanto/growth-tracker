"""Yahoo-from-GitHub-Actions probe (2026-12-24): the daily update job started getting HTTP 401 'Invalid Crumb'
errors from GitHub-hosted runners on 2026-12-18, while the exact same yfinance call works fine from the user's own
machine - consistent with Yahoo blocking GitHub Actions' IP ranges rather than a library or code bug. This small,
independent job (.github/workflows/yahoo_probe.yml) checks a few tickers daily from a GitHub-hosted runner and logs
pass/fail to data/yahoo_probe.csv, so whether the block is still happening can be tracked before deciding whether to
move the daily job off GitHub Actions, add a proxy, etc. Does not touch the main update.yml pipeline.
"""
import csv
import os
import sys
from datetime import datetime, timezone

import yfinance as yf

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "data", "yahoo_probe.csv")
TICKERS = ["AAPL", "MSFT", "NVDA"]


def probe(sym):
    try:
        df = yf.Ticker(sym).get_earnings_estimate()
        ok = df is not None and len(df) > 0
        return ok, "" if ok else "empty result"
    except Exception as e:
        return False, str(e)[:200]


def main():
    now = datetime.now(timezone.utc)
    rows = []
    for sym in TICKERS:
        ok, err = probe(sym)
        rows.append([str(now.date()), now.strftime("%H:%M:%S"), sym, int(ok), err])
        print(sym, "OK" if ok else f"FAIL: {err}")
    new_file = not os.path.exists(OUT)
    with open(OUT, "a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if new_file:
            w.writerow(["date", "time_utc", "sym", "ok", "error"])
        w.writerows(rows)
    n_ok = sum(r[3] for r in rows)
    print(f"{n_ok}/{len(rows)} tickers OK")
    sys.exit(0 if n_ok == len(rows) else 1)   # any failure -> red run, so the Actions list itself shows the trend


if __name__ == "__main__":
    main()
