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
directly (live-video: live-, -video). Otherwise the label is split wherever the stem side is
another label in the list (3+ letters) or a dictionary word (4+ letters): deep|seek, spot|ify.
A label that is itself a dictionary word is never split (indeed, report, windows). Prefixes are
2-8 characters, suffixes 1-8. A label counts once, at its heaviest domain, so google.<cc> is one
entry. Hosting words (cdn-, -api, -static, ...; see INFRA) are left out.

Rows rank by score = weighted * domains / (starts + 30). starts counts the labels that begin
(or end) with the affix at all, so an affix that most such labels split on (open-: about half)
beats one that labels only start with by chance (in-: in|deed, in|tel). The 30 keeps an affix
with two or three lucky splits from topping the list. in_catalog marks SKILL.md's catalog affixes.

--weight value swaps Radar for the ~5,500 companies with a known valuation (company_values.py:
public market caps plus private valuations, keyed by each company's own website). Each company
weighs sqrt(value in $B): $1B weighs 1, $852B weighs 29. A company counts once per affix, over all
its own labels, so one company's label family (ms-, gwm-) cannot reach the 2-hit floor alone; in
this mode the domains and starts columns count companies, not labels. --top does not apply; stems
are the dictionary plus the companies' own labels, so no Radar token is needed.

Usage: radar_affixes.py [--weight rank|value] [--top 10k] [--refresh] [--out DIR] [--selftest]
Writes <out>/prefixes-<top|value>.csv and <out>/suffixes-<top|value>.csv.
"""
import argparse
import csv
import io
import math
import os
import re
import sys
import tempfile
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
PREFIX_LEN, SUFFIX_LEN, STEM_MIN, WORD_STEM_MIN, SMOOTH = (2, 8), (1, 8), 3, 4, 30
# Hosting plumbing, not branding: Radar ranks by DNS traffic, so these crowd the top rows.
_INFRA_WORDS = ("cdn api apis static dns awsdns msedge img images assets ip rtb ads sdk js server host "
                "proxy content").split()
INFRA = {w + "-" for w in _INFRA_WORDS} | {"-" + w for w in _INFRA_WORDS}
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


def ok(a, lim):
    return lim[0] <= len(a) <= lim[1] and AFFIX_RE.fullmatch(a) is not None


def starts(label):
    """Every affix the label could split on: ({prefixes}, {suffixes}) leaving a 3+ char stem."""
    if label.startswith("xn--"):
        return set(), set()
    n = len(label)
    return ({label[:i] + "-" for i in range(PREFIX_LEN[0], PREFIX_LEN[1] + 1)
             if n - i >= STEM_MIN and ok(label[:i], PREFIX_LEN)},
            {"-" + label[-j:] for j in range(SUFFIX_LEN[0], SUFFIX_LEN[1] + 1)
             if n - j >= STEM_MIN and ok(label[-j:], SUFFIX_LEN)})


def affixes(label, labels, words):
    """Return ({prefixes}, {suffixes}) of one first label, in catalog spelling (deep-, -ify)."""
    pre, suf = set(), set()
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
    if label in words:
        return pre, suf
    stem = lambda s: len(s) >= STEM_MIN and (s in labels or (len(s) >= WORD_STEM_MIN and s in words))
    for i in range(PREFIX_LEN[0], PREFIX_LEN[1] + 1):
        if len(label) - i >= STEM_MIN and stem(label[i:]) and ok(label[:i], PREFIX_LEN):
            pre.add(label[:i] + "-")
    for j in range(SUFFIX_LEN[0], SUFFIX_LEN[1] + 1):
        if len(label) - j >= STEM_MIN and stem(label[:-j]) and ok(label[-j:], SUFFIX_LEN):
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
    starts: int = 0
    examples: list[str] = field(default_factory=list)

    @property
    def score(self):
        return self.weighted * self.domains / (self.starts + SMOOTH)


def label_units(w):
    """Rank mode: {domain: weight} -> units, one per label at its heaviest domain (google.com,
    not every google.<cc>)."""
    units, seen = [], set()
    for d in sorted(w, key=lambda d: (-w[d], d)):
        if (label := d.split(".")[0]) not in seen:
            seen.add(label)
            units.append((w[d], {label: d}))
    return units


def company_units(companies):
    """Value mode: company table -> units, one per company over all its own labels."""
    units = []
    for c in sorted(companies, key=lambda c: -c["usd"]):
        doms: dict[str, str] = {}
        for d in c["domains"]:
            doms.setdefault(d.split(".")[0], d)
        units.append((math.sqrt(c["usd"] / 1e9), doms))
    return units


def tally(units, labels, words):
    """units: [(weight, {label: domain})], heaviest first -> {'prefix'|'suffix': {affix: Row}}.
    A unit adds its weight, one hit and one start at most once per affix, however many of its
    labels split there; the first three units to hit an affix give its examples."""
    out: dict[str, defaultdict[str, Row]] = {"prefix": defaultdict(Row), "suffix": defaultdict(Row)}
    for wt, doms in units:
        hits: tuple[dict[str, str], dict[str, str]] = ({}, {})
        opps: tuple[set[str], set[str]] = (set(), set())
        for label, d in sorted(doms.items()):
            for k, (found, opp) in enumerate(zip(affixes(label, labels, words), starts(label))):
                opps[k].update(opp)
                for a in found & opp:  # a hit must also be a start: e-shop's stem is too short
                    hits[k].setdefault(a, d)
        for kind, hit, opp in zip(("prefix", "suffix"), hits, opps):
            for a in opp - INFRA:
                out[kind][a].starts += 1
            for a, d in hit.items():
                if a in INFRA:
                    continue
                row = out[kind][a]
                row.weighted += wt
                row.domains += 1
                if len(row.examples) < 3:
                    row.examples.append(d)
    return out


def write(path, table, cat, show=lambda d: d):
    rows = sorted((a, r) for a, r in table.items() if r.domains >= 2)
    rows.sort(key=lambda ar: -ar[1].score)
    with open(path, "w", newline="") as f:
        out = csv.writer(f)
        out.writerow(["rank", "affix", "score", "weighted", "domains", "starts", "precision",
                      "in_catalog", "examples"])
        for i, (a, r) in enumerate(rows, 1):
            out.writerow([i, a, f"{r.score:.2f}", f"{r.weighted:.2f}", r.domains, r.starts,
                          f"{r.domains / r.starts:.2f}", int(a in cat), " ".join(map(show, r.examples))])


def company_values():
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import company_values as cv
    return cv


def selftest():
    labels, words = {"seek", "spot", "car", "shopify"}, {"open", "mate", "indeed", "deed", "ara"}
    aff = lambda l: affixes(l, labels, words)
    assert aff("deepseek") == ({"deep-"}, set())
    assert aff("spotify") == (set(), {"-ify"})
    assert aff("openai") == (set(), {"-ai"})  # dictionary stem of 4+ letters
    assert aff("myshopify") == ({"my-"}, set())  # stem is another label
    assert aff("live-video") == ({"live-"}, {"-video"})
    assert aff("indeed") == (set(), set())  # a dictionary word is never split
    assert aff("inara") == (set(), set())  # 3-letter dictionary stem is too short
    assert aff("cars") == (set(), {"-s"})  # 3-letter label stem is fine
    assert aff("xn--80ak6aa92e") == (set(), set())
    assert aff("seek") == (set(), set())  # stem must keep 3+ chars
    assert "deep-" in starts("deepblue")[0] and "-ify" in starts("spotify")[1]
    w = weights({200: ["a.com"], 500: ["a.com", "b.com"]}, 500)
    assert w["b.com"] == 1 and abs(w["a.com"] - (1 + math.log2(2.5))) < 1e-9
    t = tally(label_units({"deepseek.com": 2.0, "deepseek.cn": 1.0, "deepmate.ai": 1.0,
                           "deepblue.io": 1.0, "e-shop.com": 1.0, "cdn-shop.net": 1.0}), labels, words)
    deep = t["prefix"]["deep-"]
    assert (deep.weighted, deep.domains, deep.starts) == (3.0, 2, 3), deep
    assert deep.examples == ["deepseek.com", "deepmate.ai"]
    assert abs(deep.score - 3.0 * 2 / (3 + SMOOTH)) < 1e-9
    assert t["suffix"]["-shop"].domains == 1  # cdn-shop only: e-shop's stem "e-" is too short
    assert "cdn-" not in t["prefix"] and "cdn-" in INFRA  # hosting word left out
    # value mode: one company's several labels count once; two companies reach the 2-hit floor
    one = [{"usd": 9e9, "domains": ["deepseek.com", "deepmate.ai", "deepseek.cn"]}]
    two = one + [{"usd": 4e9, "domains": ["deepcar.io"]}]
    solo = tally(company_units(one), labels, words)["prefix"]["deep-"]
    assert (solo.weighted, solo.domains, solo.starts) == (3.0, 1, 1), solo  # sqrt(9), not 2 * 3
    pair = tally(company_units(two), labels, words)["prefix"]["deep-"]
    assert (pair.weighted, pair.domains, pair.starts) == (5.0, 2, 2), pair
    with tempfile.TemporaryDirectory() as tmp:
        for comps, want in ((one, []), (two, ["deep-"])):
            write(f"{tmp}/p.csv", tally(company_units(comps), labels, words)["prefix"], set())
            with open(f"{tmp}/p.csv") as f:
                assert [r["affix"] for r in csv.DictReader(f)] == want
    assert usd(852e9) == "$852B" and usd(4e8) == "$0.4B"
    cat = catalog(SKILL_MD.read_text())
    assert {"deep-", "open-", "-labs", "-ly"} <= cat, sorted(cat)
    print("selftest: ok")


def usd(v):
    b = v / 1e9
    return f"${b:,.0f}B" if b >= 10 else f"${b:.2g}B"


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--weight", choices=["rank", "value"], default="rank",
                    help="rank: Radar top-N by bucket (default); value: valued companies by sqrt($B)")
    ap.add_argument("--top", choices=TOPS, type=str.lower, help="Radar list size (rank mode; default 10k)")
    ap.add_argument("--refresh", action="store_true", help="value mode: rebuild the 7-day company cache")
    ap.add_argument("--out", default=".", help="output directory (default: current)")
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args()
    if args.selftest:
        selftest()
        return company_values().selftest()
    show = lambda d: d
    if args.weight == "value":
        if args.top:
            print("radar_affixes: --top is ignored with --weight value", file=sys.stderr)
        tag = "value"
        companies = company_values().load(args.refresh)
        units = company_units(companies)
        shown = {d: f"{d} ({usd(c['usd'])})" for c in companies for d in c["domains"]}
        show = shown.get
    else:
        token = os.environ.get("CLOUDFLARE_API_TOKEN")
        if not token:
            sys.exit("radar_affixes: set CLOUDFLARE_API_TOKEN")
        tag = args.top or "10k"
        n = TOPS[tag]
        units = label_units(weights({b: fetch(b, token) for b in BUCKETS if b <= n}, n))
    labels = {label for _, doms in units for label in doms}
    if DICT.exists():
        words = {x.strip().lower() for x in DICT.read_text().split() if x.isalpha()}
    else:
        words = set()
        print(f"radar_affixes: {DICT} missing; stems are the list's own labels only", file=sys.stderr)
    t = tally(units, labels, words)
    cat = catalog(SKILL_MD.read_text())
    os.makedirs(args.out, exist_ok=True)
    for kind in ("prefix", "suffix"):
        path = os.path.join(args.out, f"{kind}es-{tag}.csv")
        write(path, t[kind], cat, show)
        print(path)


if __name__ == "__main__":
    main()
