#!/usr/bin/env python3
"""Sweep one X account's tweets (originals + replies) into tweets.json via twitter-cli search.

usage: fetch.py HANDLE SINCE UNTIL [--days N]   (dates YYYY-MM-DD, UNTIL exclusive; run inside the work dir)
Resumable: merges into an existing tweets.json and dedupes by id.
"""
import json, subprocess, time, datetime as D, os, sys

handle, since, until = sys.argv[1].lstrip("@"), D.date.fromisoformat(sys.argv[2]), D.date.fromisoformat(sys.argv[3])
step = int(sys.argv[sys.argv.index("--days") + 1]) if "--days" in sys.argv else 1
OUT = "tweets.json"
seen = {t["id"]: t for t in json.load(open(OUT))} if os.path.exists(OUT) else {}


def run(q):
    for i in range(6):  # an empty/garbled reply means X is rate-limiting: back off
        p = subprocess.run(["twitter", "search", q, "-t", "latest", "-n", "500", "--json"], capture_output=True, text=True)
        try: return json.loads(p.stdout)["data"]
        except Exception: time.sleep(20 * (i + 1))
    print("FAILED", q, flush=True); return []


d = since
while d < until:
    e = min(d + D.timedelta(days=step), until)
    for f in ("filter:replies", "-filter:replies"):
        # search also returns other accounts' tweets (quoted/threaded): keep the author's only
        got = [t for t in run(f"from:{handle} {f} since:{d} until:{e}") if t["author"]["screenName"].lower() == handle.lower()]
        new = sum(t["id"] not in seen for t in got)
        seen.update({t["id"]: t for t in got})
        print(d, f, len(got), "new", new, "total", len(seen), flush=True)
        time.sleep(4)
    json.dump(sorted(seen.values(), key=lambda t: t["createdAtISO"]), open(OUT, "w"), ensure_ascii=False, indent=1)
    d = e
print("DONE", len(seen))
