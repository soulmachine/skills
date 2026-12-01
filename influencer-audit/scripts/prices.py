#!/usr/bin/env python3
"""Daily OKX spot candles for ASSETS from SINCE to now -> prices.json {sym: [[date, o, h, l, c], ...]}.

usage: prices.py SINCE BTC ETH SOL ...   (run inside the work dir)
OKX lacks some tokens and early history (HYPE before Nov 2025); for HYPE use Hyperliquid's public
candleSnapshot (coin "@107"). Binance's API refuses requests from some locations.
"""
import json, urllib.request, datetime as D, sys

since = D.datetime.fromisoformat(sys.argv[1]).replace(tzinfo=D.timezone.utc)
cut = int(since.timestamp() * 1000)
out = {}
for sym in sys.argv[2:]:
    rows, after = [], ""
    while True:
        url = f"https://www.okx.com/api/v5/market/history-candles?instId={sym}-USDT&bar=1Dutc&limit=100" + (f"&after={after}" if after else "")
        d = json.load(urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})))  # OKX 403s urllib's default UA
        if not d.get("data"): break
        rows += d["data"]; after = d["data"][-1][0]
        if int(after) < cut: break
    rows = sorted({r[0]: r for r in rows if int(r[0]) >= cut}.values(), key=lambda r: int(r[0]))
    if not rows: print(sym, "no OKX data, skipped"); continue
    out[sym] = [[str(D.datetime.fromtimestamp(int(r[0]) / 1000, D.timezone.utc).date()), *map(float, r[1:5])] for r in rows]
    print(sym, len(out[sym]), out[sym][0][0], "->", out[sym][-1][0])
json.dump(out, open("prices.json", "w"))
