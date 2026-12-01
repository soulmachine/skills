#!/usr/bin/env python3
"""split: tweets.json -> chunks/c{i}.json (non-retweets, N chunks).  summary: aggregate labels/c*.jsonl.

usage: labels.py split [N]  |  labels.py summary   (run inside the work dir)
"""
import json, glob, os, sys, collections as C

T = {t["id"]: t for t in json.load(open("tweets.json"))}
if sys.argv[1] == "split":
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 4
    rows = [{"id": t["id"], "date": t["createdAtISO"][:16], "reply": t["text"].startswith("@"), "text": t["text"]}
            for t in T.values() if not t["isRetweet"]]
    rows.sort(key=lambda r: r["date"]); k = -(-len(rows) // n)
    os.makedirs("chunks", exist_ok=True); os.makedirs("labels", exist_ok=True)
    for i in range(n):
        json.dump(rows[i * k:(i + 1) * k], open(f"chunks/c{i}.json", "w"), ensure_ascii=False, indent=0)
        print(f"chunks/c{i}.json", len(rows[i * k:(i + 1) * k]))
    sys.exit()

L = [json.loads(l) for f in sorted(glob.glob("labels/c*.jsonl")) for l in open(f) if l.strip()]
assert len(L) == len({l["id"] for l in L}), "duplicate ids across label files"
n = len(L); orig = [l for l in L if not T[l["id"]]["text"].startswith("@")]
print(f"tweets {len(T)}  retweets {sum(t['isRetweet'] for t in T.values())}  labeled {n}  originals {len(orig)}")
for k, v in C.Counter(l["category"] for l in L).most_common():
    views = sorted(T[l["id"]]["metrics"]["views"] or 0 for l in L if l["category"] == k)
    print(f"  {k:13}{v:5} {v/n:4.0%}   median views {views[len(views)//2]}")
fb = sum(l["fact_based"] for l in L)
print(f"fact_based {fb}/{n} = {fb/n:.0%}   originals {sum(l['fact_based'] for l in orig)}/{len(orig)}")
print(f"self_praise {sum(l['self_praise'] for l in L)}")
pn = [l["pnl_claim"] for l in L if isinstance(l.get("pnl_claim"), (int, float))]
print(f"pnl posts {len(pn)}, of which losses {sum(x < 0 for x in pn)}  (running updates of one trade repeat: never sum these)")
for i, f in enumerate(sorted(glob.glob("labels/c*.jsonl"))):  # a big swing between chunks hints at rater drift
    c = [json.loads(l) for l in open(f) if l.strip()]
    print(f"  {f}: fact_based {sum(x['fact_based'] for x in c)/len(c):.0%}")
