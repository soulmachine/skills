#!/usr/bin/env python3
"""Company valuations keyed by the company's own website, for radar_affixes.py --weight value.

Sources, merged by Wikidata item in this order of precedence (first one with a value wins):
  1. companiesmarketcap.com CSV (public market caps, USD), joined to Wikidata by exchange + ticker
  2. Wikidata market capitalization (P2226)
  3. Wikipedia "List of unicorn startup companies" (private valuations, US$ billions)
  4. Wikidata estimated value (P8340)
Websites come from Wikidata official website (P856), cut to the registrable domain with the
Public Suffix List. Wikidata amounts in other currencies are converted with the ECB daily rates
(or Frankfurter's copy of them when ECB's certificate fails to verify); a currency the ECB does
not list is dropped. Each statement set keeps its latest-dated value, and any value above the
CSV's largest market cap is rejected (Wikidata has nyse.com at $28.5T).

The joined table is cached in ~/.cache/affix-domains/companies.json for 7 days.
Usage: company_values.py [--refresh] [--selftest]   (prints the 20 most valuable companies)
"""
import csv
import io
import json
import html
import re
import ssl
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

CACHE = Path.home() / ".cache" / "affix-domains" / "companies.json"
TTL = 7 * 86400
UA = "python-stdlib-script/1.0 (urllib)"  # generic on purpose: no personal or project details
WDQS = "https://query.wikidata.org/sparql"
CMC = "https://companiesmarketcap.com/?download=csv"
ECB = "https://www.ecb.europa.eu/stats/eurofxref/eurofxref-daily.xml"
# the same ECB reference rates (the same 30 currencies, checked 2026-12-03), republished; used only
# when ECB's certificate fails to verify (its Sectigo E46 root is missing from macOS /etc/ssl/cert.pem)
FRANKFURTER = "https://api.frankfurter.dev/v1/latest?from=USD"
PSL = "https://publicsuffix.org/list/public_suffix_list.dat"
WIKI_API = "https://en.wikipedia.org/w/api.php"
UNICORN_PAGE = "List of unicorn startup companies"
UNICORN_HEADER = "!Valuation<br />(US$ billions)"
UNIT_FIX = {"Q3961017": "ILS"}  # the item for the sign "₪" has no ISO code
# Wikidata stock-exchange item -> companiesmarketcap's Yahoo-style symbol suffix ("" = US)
EXCHANGE_SUFFIX = {
    "Q82059": "", "Q13677": "", "Q846626": "", "Q1930860": "", "Q217475": "T", "Q1188840": "T",
    "Q11340130": "T", "Q1683760": "T", "Q496672": "HK", "Q43335": "KL", "Q1661737": "JK",
    "Q732670": "AX", "Q171240": "L", "Q1507974": "TA", "Q739514": "SS", "Q796297": "SA",
    "Q517750": "SZ", "Q151139": "DE", "Q638740": "NS", "Q638398": "BO", "Q495372": "KS",
    "Q495364": "KS", "Q491503": "KQ", "Q818723": "TO", "Q2006583": "SR", "Q548621": "TW",
    "Q5598539": "TWO", "Q2385849": "PA", "Q909158": "OL", "Q2632892": "ME", "Q1019983": "CO",
    "Q936563": "MI", "Q581755": "HE", "Q1330208": "BK", "Q1019992": "ST", "Q59551": "WA",
    "Q1146518": "BR", "Q661834": "SW", "Q478720": "AS", "Q627514": "JO", "Q617426": "MC",
    "Q627019": "NZ", "Q1515558": "SI", "Q1526647": "PS", "Q2415561": "LS", "Q1407995": "IS",
    "Q755341": "AT", "Q698535": "VI", "Q1752646": "PR"}

Q_TICKER = """SELECT ?item ?site ?exch ?ticker ?name WHERE {
  ?item p:P414 ?st . ?st ps:P414 ?exch ; pq:P249 ?ticker .
  FILTER NOT EXISTS { ?st pq:P582 [] }
  ?item wdt:P856 ?site .
  OPTIONAL { ?item rdfs:label ?name FILTER(lang(?name) = "en") }
}"""
# legal-form words dropped before comparing a CSV company name with a Wikidata label
LEGAL = set("the inc incorporated corp corporation co company ltd limited plc group holdings holding "
            "sa ag nv se spa ab asa oyj kk bhd berhad tbk pt llc lp".split())
Q_AMOUNT = """SELECT ?item ?site ?amount ?unit ?code ?date ?rank WHERE {
  ?item p:%s ?st . ?st psv:%s ?v ; wikibase:rank ?rank .
  ?v wikibase:quantityAmount ?amount ; wikibase:quantityUnit ?unit .
  OPTIONAL { ?unit wdt:P498 ?code }
  OPTIONAL { ?st pq:P585 ?date }
  ?item wdt:P856 ?site .
}"""
Q_SITES = "SELECT ?item ?site WHERE { VALUES ?item { %s } ?item wdt:P856 ?site . }"


# ---------- pure helpers (covered by the self-test) ----------

def parse_psl(text):
    rules, wild, exc = set(), set(), set()
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("//"):
            continue
        bang, line = line.startswith("!"), line.lstrip("!")
        star, line = line.startswith("*."), line.removeprefix("*.")
        try:
            line = line.encode("idna").decode()
        except UnicodeError:
            continue
        (exc if bang else wild if star else rules).add(line)
    return rules, wild, exc


def regdom(host, psl):
    """Registrable domain of a host: investor.apple.com -> apple.com, news.bbc.co.uk -> bbc.co.uk."""
    rules, wild, exc = psl
    p = host.split(".")
    for i in range(len(p)):
        s = ".".join(p[i:])
        if s in exc:
            return s
        if s in rules or ".".join(p[i + 1:]) in wild:
            return ".".join(p[i - 1:]) if i else None
    return ".".join(p[-2:]) if len(p) > 1 else None


def site_domain(url, psl):
    """Registrable domain of an official-website URL, or None for a page on a platform."""
    url = url.strip()
    sp = urllib.parse.urlsplit(url if "://" in url else "http://" + url)
    path = sp.path.strip("/")
    # youtube.com/@brand or facebook.com/brand is a page on someone else's domain
    if len(path) > 5 or "/" in path or "@" in path:
        return None
    host = (sp.hostname or "").rstrip(".")
    try:
        host = host.encode("idna").decode()
    except UnicodeError:
        return None
    return regdom(host, psl) if "." in host else None


def parse_ecb(xml):
    """ECB daily XML -> {currency: USD per unit}."""
    rates = {c: float(r) for c, r in re.findall(r"currency='([A-Z]{3})' rate='([0-9.]+)'", xml)}
    usd_per_eur = rates["USD"]
    usd = {c: usd_per_eur / r for c, r in rates.items()}
    usd["EUR"] = usd_per_eur
    return usd


def parse_frankfurter(text):
    """Frankfurter JSON (units per USD) -> {currency: USD per unit}."""
    usd = {c: 1 / r for c, r in json.loads(text)["rates"].items()}
    usd["USD"] = 1.0
    return usd


def latest_usd(bindings, usd):
    """SPARQL amount rows -> {qid: usd}, latest P585 date per item, preferred rank on a tie."""
    best = {}
    for b in bindings:
        rank = b["rank"]["value"].rsplit("#", 1)[-1]
        code = b.get("code", {}).get("value") or UNIT_FIX.get(qid_of(b["unit"]["value"]))
        if rank == "DeprecatedRank" or code not in usd:
            continue
        key = (b.get("date", {}).get("value", ""), rank == "PreferredRank")
        qid = qid_of(b["item"]["value"])
        if qid not in best or key > best[qid][0]:
            best[qid] = (key, float(b["amount"]["value"]) * usd[code])
    return {q: v for q, (_, v) in best.items()}


def cmc_symbol(exchange_qid, ticker):
    suffix = EXCHANGE_SUFFIX.get(exchange_qid)
    if suffix is None:
        return None
    t = ticker.strip().upper().split(":")[-1]
    return t.replace(".", "-") if suffix == "" else f"{t}.{suffix}"


def parse_unicorns(wikitext):
    """Current-unicorn table -> [(article title, usd)] for rows that link an article."""
    table = next(t for t in re.split(r"\n\{\|", wikitext) if UNICORN_HEADER in t).split("\n|}")[0]
    out = []
    for row in table.split("\n|-")[1:]:
        cells = [c for c in re.split(r"\n\|", "\n" + row.strip()) if c.strip()]
        link = re.search(r"\[\[([^\]|]+)", cells[0]) if cells else None
        value = re.match(r"\s*([\d.,]+)", cells[1]) if len(cells) > 1 else None
        if link and value:
            out.append((link.group(1).strip(), float(value.group(1).replace(",", "")) * 1e9))
    return out


def norm_name(name):
    name = re.sub(r"\(.*?\)", "", html.unescape(name).lower())  # "Booking Holdings (Booking.com)"
    return "".join(w for w in re.findall(r"[a-z0-9]+", name) if w not in LEGAL)


def resolve(csv_name, cands):
    """One CSV row matched several Wikidata items (a reused ticker: S is SentinelOne and Sprint).
    cands: {qid: (english label, {domains})} -> (qid, domains it may claim), or None to drop the row.
    1. the items share a domain (Broadcom Corp / Broadcom Inc.) -> one company: the lowest QID,
       on the shared domains only (Samsung Group's samsungsales.co.kr gets nothing);
    2. else exactly one label equals the CSV name, legal forms aside -> that item, all its domains;
    3. else unresolved -> None, never a guess."""
    if len(cands) == 1:
        (q, (_, doms)), = cands.items()
        return q, doms
    shared = set.intersection(*(set(doms) for _, doms in cands.values()))
    if shared:
        return min(cands, key=lambda q: int(q[1:])), shared
    named = [q for q, (label, _) in cands.items() if label and norm_name(label) == norm_name(csv_name)]
    if len(named) == 1:
        return named[0], cands[named[0]][1]
    return None


def merge(sources, cap):
    """sources: [(name, {qid: usd})] in precedence order -> {qid: (usd, name)}; drops usd > cap."""
    out = {}
    for name, values in sources:
        for qid, v in values.items():
            if qid not in out and 0 < v <= cap:
                out[qid] = (v, name)
    return out


def qid_of(uri):
    return uri.rsplit("/", 1)[-1]


# ---------- fetching ----------

def get(url, data=None, accept="*/*"):
    for _ in range(5):
        req = urllib.request.Request(url, data=data, headers={"User-Agent": UA, "Accept": accept})
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                return r.read().decode()
        except urllib.error.HTTPError as e:
            if e.code not in (429, 502, 503, 504):
                raise
            time.sleep(int(e.headers.get("retry-after") or 10) + 1)
    sys.exit(f"company_values: gave up on {url} after 5 tries")


def sparql(query):
    body = urllib.parse.urlencode({"query": query}).encode()
    return json.loads(get(WDQS, body, "application/sparql-results+json"))["results"]["bindings"]


def unicorn_qids(titles):
    """Wikipedia article titles -> {title: qid}, following redirects."""
    out = {}
    for i in range(0, len(titles), 50):
        batch = titles[i:i + 50]
        q = urllib.parse.urlencode({"action": "query", "titles": "|".join(batch), "redirects": 1,
                                    "prop": "pageprops", "ppprop": "wikibase_item",
                                    "format": "json", "formatversion": 2})
        d = json.loads(get(f"{WIKI_API}?{q}"))["query"]
        norm = {n["from"]: n["to"] for n in d.get("normalized", [])}
        redir = {r["from"]: r["to"] for r in d.get("redirects", [])}
        qid = {p["title"]: p["pageprops"]["wikibase_item"] for p in d["pages"] if "pageprops" in p}
        for t in batch:
            n = norm.get(t, t)
            if (final := redir.get(n, n)) in qid:
                out[t] = qid[final]
    return out


def build():
    psl = parse_psl(get(PSL))
    try:
        usd = parse_ecb(get(ECB))
    except urllib.error.URLError as e:
        if not isinstance(e.reason, ssl.SSLCertVerificationError):
            raise
        print("company_values: ECB's certificate does not verify; using Frankfurter's copy", file=sys.stderr)
        usd = parse_frankfurter(get(FRANKFURTER))
    sites = {}

    def add_sites(bindings):
        for b in bindings:
            sites.setdefault(qid_of(b["item"]["value"]), set()).add(b["site"]["value"])

    rows = list(csv.DictReader(io.StringIO(get(CMC))))
    cap = max(float(r["marketcap"]) for r in rows)
    by_symbol = {r["Symbol"].upper(): r for r in rows}
    tick = sparql(Q_TICKER)
    add_sites(tick)
    labels, cands = {}, {}
    for b in tick:
        q = qid_of(b["item"]["value"])
        labels[q] = b.get("name", {}).get("value", "")
        sym = cmc_symbol(qid_of(b["exch"]["value"]), b["ticker"]["value"]) or ""
        sym = sym if sym in by_symbol else sym.replace("-", ".")
        if sym in by_symbol:
            cands.setdefault(sym, set()).add(q)
    domains = lambda q: {d for s in sites.get(q, ()) if (d := site_domain(s, psl))}
    cmc, claim = {}, {}
    for sym, qs in cands.items():
        if picked := resolve(by_symbol[sym]["Name"], {q: (labels[q], domains(q)) for q in qs}):
            cmc[picked[0]] = float(by_symbol[sym]["marketcap"])
            claim[picked[0]] = picked[1]
    p2226 = sparql(Q_AMOUNT % ("P2226", "P2226"))
    p8340 = sparql(Q_AMOUNT % ("P8340", "P8340"))
    add_sites(p2226)
    add_sites(p8340)
    uni = parse_unicorns(json.loads(get(f"{WIKI_API}?" + urllib.parse.urlencode(
        {"action": "parse", "page": UNICORN_PAGE, "prop": "wikitext", "format": "json",
         "formatversion": 2})))["parse"]["wikitext"])
    tq = unicorn_qids([t for t, _ in uni])
    unicorns = {}
    for title, v in uni:
        if title in tq:
            unicorns.setdefault(tq[title], v)
    missing = [q for q in unicorns if q not in sites]
    for i in range(0, len(missing), 200):
        add_sites(sparql(Q_SITES % " ".join("wd:" + q for q in missing[i:i + 200])))
    merged = merge([("cmc", cmc), ("P2226", latest_usd(p2226, usd)), ("unicorn", unicorns),
                    ("P8340", latest_usd(p8340, usd))], cap)
    # a CSV value may only land on the domains its resolved item was allowed to claim
    return own_domains(merged, {q: claim[q] if merged[q][1] == "cmc" else domains(q) for q in merged})


SOURCES = ["cmc", "P2226", "unicorn", "P8340"]  # precedence, freshest first


def own_domains(merged, domains):
    """Give each domain to one company: by source precedence, then value. A stale Wikidata market
    cap (Hewlett-Packard) cannot take hp.com from the CSV's HP Inc.; a company left with no
    domain is dropped."""
    out, claimed = [], set()
    for qid, (v, src) in sorted(merged.items(), key=lambda kv: (SOURCES.index(kv[1][1]), -kv[1][0])):
        doms = sorted(domains.get(qid, set()) - claimed)
        if doms:
            claimed.update(doms)
            out.append({"qid": qid, "usd": v, "source": src, "domains": doms})
    return sorted(out, key=lambda c: -c["usd"])


def load(refresh=False):
    """The cached company table, rebuilt when missing, older than 7 days, or on refresh."""
    if not refresh and CACHE.exists() and time.time() - CACHE.stat().st_mtime < TTL:
        return json.loads(CACHE.read_text())
    print("company_values: fetching (Wikidata, Wikipedia, companiesmarketcap, ECB)...", file=sys.stderr)
    table = build()
    CACHE.parent.mkdir(parents=True, exist_ok=True)
    CACHE.write_text(json.dumps(table))
    return table


def selftest():
    psl = parse_psl("// c\ncom\nuk\nco.uk\n*.ck\n!www.ck\n公司.cn\ncn\n")
    assert regdom("investor.apple.com", psl) == "apple.com"
    assert regdom("news.bbc.co.uk", psl) == "bbc.co.uk"
    assert regdom("a.b.ck", psl) == "a.b.ck" and regdom("www.ck", psl) == "www.ck"
    assert regdom("example.xn--55qx5d.cn", psl) == "example.xn--55qx5d.cn"
    assert site_domain("https://www.openai.com/", psl) == "openai.com"
    assert site_domain("youtube.com/@SomeBrand", psl) is None
    assert site_domain("https://facebook.com/some/page", psl) is None
    usd = parse_ecb("<Cube currency='USD' rate='1.10'/><Cube currency='JPY' rate='165.0'/>")
    assert abs(usd["EUR"] - 1.10) < 1e-9 and abs(usd["JPY"] - 1.10 / 165) < 1e-12
    fr = parse_frankfurter('{"base": "USD", "rates": {"EUR": 0.8, "JPY": 160.0}}')
    assert fr["USD"] == 1.0 and abs(fr["EUR"] - 1.25) < 1e-9
    row = lambda q, amt, code, date, rank="NormalRank": {
        "item": {"value": "http://www.wikidata.org/entity/" + q}, "amount": {"value": amt},
        "unit": {"value": "http://www.wikidata.org/entity/Qunit"}, "code": {"value": code},
        "date": {"value": date}, "rank": {"value": "http://wikiba.se/ontology#" + rank}}
    got = latest_usd([row("Q1", "+100", "EUR", "2020-01-01"), row("Q1", "+200", "EUR", "2024-01-01"),
                      row("Q1", "+999", "EUR", "2025-01-01", "DeprecatedRank"),
                      row("Q2", "+5", "XXX", "2025-01-01")], usd)
    assert got == {"Q1": 200 * 1.10}, got  # latest wins, deprecated and unknown currency dropped
    assert cmc_symbol("Q82059", "BRK.B") == "BRK-B" and cmc_symbol("Q217475", "7203") == "7203.T"
    assert cmc_symbol("Qnone", "X") is None
    m = merge([("cmc", {"Q1": 10.0}), ("P2226", {"Q1": 99.0, "Q2": 5.0, "Q3": 1e15})], cap=1e12)
    assert m == {"Q1": (10.0, "cmc"), "Q2": (5.0, "P2226")}, m  # precedence, then the cap
    own = own_domains({"Q1": (9.0, "cmc"), "Q2": (9.0, "cmc"), "Q3": (50.0, "P2226")},
                      {"Q1": {"b.com"}, "Q2": {"b.com", "c.com"}, "Q3": {"c.com"}})
    assert [c["domains"] for c in own] == [["b.com"], ["c.com"]], own  # bigger but staler Q3 loses c.com
    # one CSV row, several items: a label picks one; a shared domain merges; else the row is dropped
    assert norm_name("Marcus &amp; Millichap, Inc.") == "marcusmillichap"
    assert norm_name("Booking Holdings (Booking.com)") == norm_name("Booking Holdings") == "booking"
    assert resolve("SentinelOne", {"Q1": ("SentinelOne", {"sentinelone.com"}),
                                   "Q2": ("Sprint Corporation", {"sprint.com"})}) == ("Q1", {"sentinelone.com"})
    assert resolve("Samsung", {"Q20716": ("Samsung Electronics", {"samsung.com"}),
                               "Q20718": ("Samsung Group", {"samsung.com", "samsungsales.co.kr"})}) \
        == ("Q20716", {"samsung.com"})  # shared domain only: samsungsales.co.kr gets no CSV value
    assert resolve("Lufthansa", {"Q9325": ("Lufthansa", {"lufthansa.com"}),
                                 "Q62589018": ("Lufthansa Group", {"lufthansagroup.com"})}) is None
    wiki = ("{|\n!Company\n" + UNICORN_HEADER + "\n|-\n|[[OpenAI]]\n|852\n|-\n|[[Foo (company)|Foo]]\n"
            "|1,200.5\n|-\n|Unlinked\n|3\n|}")
    assert parse_unicorns(wiki) == [("OpenAI", 852e9), ("Foo (company)", 1200.5e9)]
    print("selftest: ok")


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        selftest()
    else:
        for c in load("--refresh" in sys.argv)[:20]:
            print(f"${c['usd'] / 1e9:8.1f}B  {c['source']:7}  {c['qid']:10}  {' '.join(c['domains'])}")
