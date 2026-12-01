#!/usr/bin/env python3
"""Score labeled price predictions against prices.json and compare with a random-day baseline.

usage: score.py   (run inside the work dir holding tweets.json, prices.json, labels/c*.jsonl)

Rules (each one fixes a bias seen in practice):
- window = the tweet's stated horizon (today -> 2d, this week -> 7d, next week -> 10d, weeks -> 21d, else 30d)
- only calls whose whole window has closed are scored; otherwise early hits count but misses stay "pending"
- a price path often restates levels already passed: score from the first target still ahead of price
- the same call is reposted many times: dedupe per (asset, direction, first target, ISO week)
- hit = first target trades before the invalidation level; same-candle hit+invalidation = ambiguous
- baseline = the same call (direction, % distance, window, no stop) posted on every day of the period;
  matching it means the calls carry no timing edge, only the period's trend
"""
import json, glob, datetime as D
from collections import Counter

WINDOW = 30
prices = json.load(open("prices.json"))
tweets = {t["id"]: t for t in json.load(open("tweets.json"))}
labels = [json.loads(l) for f in sorted(glob.glob("labels/c*.jsonl")) for l in open(f) if l.strip()]
LAST = max(D.date.fromisoformat(v[-1][0]) for v in prices.values())
FIRST = min(D.date.fromisoformat(t["createdAtISO"][:10]) for t in tweets.values())  # baseline days = the posting period only


def window(horizon):
    h = (horizon or "").lower()
    for keys, days in ((("today", "24h", "tonight", "hours", "tomorrow"), 2), (("this week", "few days", "coming days", "weekend"), 7),
                       (("next week",), 10), (("weeks",), 21)):
        if any(k in h for k in keys): return days
    return WINDOW


def path(asset, day, win):
    return [r for r in prices[asset] if day < D.date.fromisoformat(r[0]) <= day + D.timedelta(days=win)]


def reached(rows, target, up, inval):
    for _, o, h, l, c in rows:
        bust = inval is not None and ((h >= inval) if not up else (l <= inval))
        hit = (h >= target) if up else (l <= target)
        if hit and bust: return None
        if hit: return True
        if bust: return False
    return False


def score(p, day):
    asset = str(p.get("asset", "")).upper().lstrip("$")
    if asset not in prices or not p.get("targets"): return None
    ref = next((r[4] for r in prices[asset] if r[0] == str(day)), None)
    if ref is None: return None
    up = p["direction"] == "up"
    ahead = [float(t) for t in p["targets"] if (float(t) > ref) == up and 0.3 < float(t) / ref < 3]
    if not ahead: return {"asset": asset, "ref": ref, "t0": None, "result": "already-there"}
    t0, win, inval = ahead[0], window(p.get("horizon")), p.get("invalidation")
    rows = path(asset, day, win)
    done = day + D.timedelta(days=win) <= LAST
    res = reached(rows, t0, up, inval)
    return {"asset": asset, "ref": ref, "t0": t0, "dist": abs(t0 / ref - 1), "win": win,
            "result": ({True: "hit", False: "miss", None: "ambiguous"}[res] if done else "pending"),
            "hit_no_stop": reached(rows, t0, up, None) is True,
            "all_targets": all(reached(rows, t, up, inval) is True for t in ahead)}


def baseline(s):
    """Share of days in the period on which the same call would have hit."""
    up, ratio = s["dir"] == "up", s["t0"] / s["ref"]
    days = [r for r in prices[s["asset"]] if FIRST <= D.date.fromisoformat(r[0]) and D.date.fromisoformat(r[0]) + D.timedelta(days=s["win"]) <= LAST]
    return sum(reached(path(s["asset"], D.date.fromisoformat(r[0]), s["win"]), r[4] * ratio, up, None) is True for r in days) / len(days)


if __name__ == "__main__":
    rows = [["d", 0, 105, 95, 100], ["d", 0, 101, 89, 90]]
    assert reached(rows, 90, False, None) is True and reached(rows, 90, False, 104) is False and reached(rows, 110, True, None) is False

    out = []
    for lab in labels:
        p, t = lab.get("prediction"), tweets.get(lab["id"])
        if not p or not t: continue
        s = score(p, D.date.fromisoformat(t["createdAtISO"][:10]))
        if s: out.append({"id": lab["id"], "date": t["createdAtISO"][:10], "dir": p["direction"], "text": t["text"][:200], **s})
    json.dump(out, open("predictions_scored.json", "w"), ensure_ascii=False, indent=1)
    print("predictions with a priced asset:", len(out), dict(Counter(o["result"] for o in out)))

    seen, distinct = set(), []
    for o in (o for o in out if o["result"] in ("hit", "miss")):
        k = (o["asset"], o["dir"], round(o["t0"], -2 if o["t0"] > 1000 else 0), D.date.fromisoformat(o["date"]).isocalendar()[:2])
        if k not in seen: seen.add(k); distinct.append(o)
    json.dump(distinct, open("predictions_distinct.json", "w"), ensure_ascii=False, indent=1)
    if not distinct: raise SystemExit("no closed, priced predictions to score")

    n = len(distinct)
    print(f"distinct closed calls n={n}  ({dict(Counter(o['asset'] for o in distinct))}, {dict(Counter(o['dir'] for o in distinct))})")
    print(f"  hit before stop      {sum(o['result'] == 'hit' for o in distinct)/n:.0%}")
    print(f"  all targets hit      {sum(o['all_targets'] for o in distinct)/n:.0%}")
    print(f"  hit ignoring stops   {sum(o['hit_no_stop'] for o in distinct)/n:.0%}")
    print(f"  random-day baseline  {sum(baseline(o) for o in distinct)/n:.0%}   <- compare with the line above")
    for m in sorted({o["date"][:7] for o in distinct}):
        g = [o for o in distinct if o["date"][:7] == m]
        print(f"  {m}: {sum(o['result'] == 'hit' for o in g)}/{len(g)} hit")
