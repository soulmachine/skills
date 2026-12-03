#!/usr/bin/env python3
"""Rank the prefixes and suffixes that Cloudflare Radar's top domains use.

Source: Cloudflare Radar's domain ranking datasets.
  - Top domains page: https://radar.cloudflare.com/domains
  - Datasets doc:     https://developers.cloudflare.com/radar/investigate/domain-ranking-datasets/
The page's CSV link (radar.cloudflare.com/charts/LargerTopDomainsTable/attachment) sits behind a
bot challenge, so this script reads the same buckets from the Radar API with CLOUDFLARE_API_TOKEN.

The buckets list domains alphabetically, without rank. A domain's weight comes from the smallest
nested bucket it is in: 1 + log2(N / bucket). With N = 10k, a top-200 domain weighs 6.64 and a
domain only in the top 10k weighs 1.

Only the first label of each domain is read (deepseek from deepseek.com). A hyphen splits it
directly (live-video: live-, -video). Otherwise the label is split wherever the stem side, at
least 3 letters, is a dictionary word or another label in the list (deep|seek, spot|ify).
Prefixes are 2-8 characters, suffixes 1-8. A label counts once, at its heaviest domain, so
google.<cc> is one entry. in_catalog marks the affixes in SKILL.md's catalogs.

Usage: radar_affixes.py [--top 10k] [--out DIR] [--selftest]
Writes <out>/prefixes-<top>.csv and <out>/suffixes-<top>.csv.
"""
import argparse
import csv
import io
import math
import os
import re
import sys
import urllib.error
import urllib.request
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path

API = "https://api.cloudflare.com/client/v4/radar/datasets/ranking_top_{}"
BUCKETS = [200, 500, 1000, 2000, 5000, 10000, 20000, 50000, 100000, 200000, 500000, 1000000]
TOPS = {"2k": 2000, "5k": 5000, "10k": 10000, "20k": 20000, "50k": 50000,
        "100k": 100000, "200k": 200000, "500k": 500000, "1m": 1000000}
DICT = Path("/usr/share/dict/words")
SKILL_MD = Path(__file__).resolve().parent.parent / "SKILL.md"
PREFIX_LEN, SUFFIX_LEN, STEM_MIN = (2, 8), (1, 8), 3
AFFIX_RE = re.compile(r"[a-z0-9]+")


def fetch(n, token):
    req = urllib.request.Request(API.format(n), headers={"Authorization": f"Bearer {token}"})
    try:
        with urllib.request.urlopen(req, timeout=300) as r:
            text = r.read().decode()
    except urllib.error.HTTPError as e:
        sys.exit(f"radar_affixes: ranking_top_{n}: HTTP {e.code}: {e.read().decode()[:300]}")
    rows = list(csv.reader(io.StringIO(text)))
    if not rows or rows[0] != ["domain"]:
        sys.exit(f"radar_affixes: ranking_top_{n}: unexpected CSV header {rows[:1]}")
    return [r[0].strip().lower() for r in rows[1:] if r]


def weights(buckets, n):
    """buckets: {size: [domains]} -> {domain: weight}, from each domain's smallest bucket."""
    w = {}
    for size in sorted(buckets):
        for d in buckets[size]:
            w.setdefault(d, 1 + math.log2(n / size))
    return w


def affixes(label, stems):
    """Return ({prefixes}, {suffixes}) of one first label, in catalog spelling (deep-, -ify)."""
    pre, suf = set(), set()
    ok = lambda a, lim: lim[0] <= len(a) <= lim[1] and AFFIX_RE.fullmatch(a)
    if label.startswith("xn--"):
        return pre, suf
    if "-" in label:
        parts = [p for p in label.split("-") if p]
        if len(parts) >= 2:
            if ok(parts[0], PREFIX_LEN):
                pre.add(parts[0] + "-")
            if ok(parts[-1], SUFFIX_LEN):
                suf.add("-" + parts[-1])
        return pre, suf
    for i in range(PREFIX_LEN[0], PREFIX_LEN[1] + 1):
        if len(label) - i >= STEM_MIN and label[i:] in stems and ok(label[:i], PREFIX_LEN):
            pre.add(label[:i] + "-")
    for j in range(SUFFIX_LEN[0], SUFFIX_LEN[1] + 1):
        if len(label) - j >= STEM_MIN and label[:-j] in stems and ok(label[-j:], SUFFIX_LEN):
            suf.add("-" + label[-j:])
    return pre, suf


def catalog(text):
    """Affixes listed in SKILL.md's '## Prefix catalog' and '## Suffix catalog' tables."""
    found, inside = set(), False
    for line in text.splitlines():
        if line.startswith("## "):
            inside = line.startswith(("## Prefix catalog", "## Suffix catalog"))
        elif inside and (m := re.match(r"\|\s*\d+\s*\|\s*([a-z0-9-]+)\s*\|", line)):
            found.add(m.group(1))
    return found


@dataclass
class Row:
    weighted: float = 0.0
    domains: int = 0
    examples: list[str] = field(default_factory=list)


def tally(w, stems):
    """-> {'prefix'|'suffix': {affix: Row}}."""
    out: dict[str, defaultdict[str, Row]] = {"prefix": defaultdict(Row), "suffix": defaultdict(Row)}
    seen = set()
    # heaviest domains first: each label counts once, at its heaviest domain (google.com, not
    # every google.<cc>), and the first three seen are each affix's examples
    for d in sorted(w, key=lambda d: (-w[d], d)):
        label = d.split(".")[0]
        if label in seen:
            continue
        seen.add(label)
        pre, suf = affixes(label, stems)
        for kind, found in (("prefix", pre), ("suffix", suf)):
            for a in found:
                row = out[kind][a]
                row.weighted += w[d]
                row.domains += 1
                if len(row.examples) < 3:
                    row.examples.append(d)
    return out


def write(path, table, cat):
    rows = sorted((a, r) for a, r in table.items() if r.domains >= 2)
    rows.sort(key=lambda ar: (-ar[1].weighted, -ar[1].domains))
    with open(path, "w", newline="") as f:
        out = csv.writer(f)
        out.writerow(["rank", "affix", "weighted", "domains", "in_catalog", "examples"])
        for i, (a, r) in enumerate(rows, 1):
            out.writerow([i, a, f"{r.weighted:.2f}", r.domains, int(a in cat), " ".join(r.examples)])


def selftest():
    stems = {"seek", "spot", "open", "mate", "car"}
    assert affixes("deepseek", stems) == ({"deep-"}, set())
    assert affixes("spotify", stems) == (set(), {"-ify"})
    assert affixes("openai", stems) == (set(), {"-ai"})
    assert affixes("live-video", stems) == ({"live-"}, {"-video"})
    assert affixes("e-shop", stems) == (set(), {"-shop"})  # 1-char prefix is below the minimum
    assert affixes("cars", stems) == (set(), {"-s"})
    assert affixes("xn--80ak6aa92e", stems) == (set(), set())
    assert affixes("seek", stems) == (set(), set())  # stem must keep 3+ chars
    w = weights({200: ["a.com"], 500: ["a.com", "b.com"]}, 500)
    assert w["b.com"] == 1 and abs(w["a.com"] - (1 + math.log2(2.5))) < 1e-9
    t = tally({"deepseek.com": 2.0, "deepseek.cn": 1.0, "deepmate.ai": 1.0, "deepcar.io": 1.0,
               "x.com": 1.0}, stems)
    assert t["prefix"]["deep-"] == Row(4.0, 3, ["deepseek.com", "deepcar.io", "deepmate.ai"])
    cat = catalog(SKILL_MD.read_text())
    assert {"deep-", "open-", "-labs", "-ly"} <= cat, sorted(cat)
    print("selftest: ok")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--top", choices=TOPS, default="10k", type=str.lower)
    ap.add_argument("--out", default=".", help="output directory (default: current)")
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args()
    if args.selftest:
        return selftest()
    token = os.environ.get("CLOUDFLARE_API_TOKEN")
    if not token:
        sys.exit("radar_affixes: set CLOUDFLARE_API_TOKEN")
    n = TOPS[args.top]
    w = weights({b: fetch(b, token) for b in BUCKETS if b <= n}, n)
    labels = {d.split(".")[0] for d in w}
    if DICT.exists():
        words = {x.strip().lower() for x in DICT.read_text().split() if x.isalpha()}
    else:
        words = set()
        print(f"radar_affixes: {DICT} missing; stems are the list's own labels only", file=sys.stderr)
    stems = {s for s in words | labels if len(s) >= STEM_MIN}
    t = tally(w, stems)
    cat = catalog(SKILL_MD.read_text())
    os.makedirs(args.out, exist_ok=True)
    for kind in ("prefix", "suffix"):
        path = os.path.join(args.out, f"{kind}es-{args.top}.csv")
        write(path, t[kind], cat)
        print(path)


if __name__ == "__main__":
    main()
