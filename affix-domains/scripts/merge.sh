#!/usr/bin/env bash
# merge.sh — pivot one sweep's lane outputs into one line per name, in rank order.
#
#   ./merge.sh RUN_DIR
#
# Reads RUN_DIR/names (candidates, rank order), RUN_DIR/dom-*.tsv (check_domains.sh
# output), RUN_DIR/github.tsv and RUN_DIR/x.tsv; a missing lane file reads as "-".
# Prints: <name>\t<FREE TLDs, best first>\t<OWNED TLDs>\t<UNKNOWN TLDs>\t<github>\t<x>
# A PREMIUM verdict (check_cf.sh) prints in the FREE column as `<tld>(premium)`.
#
# A lane may append re-run lines to its file: a definite verdict replaces an
# earlier UNKNOWN, an UNKNOWN never replaces a definite verdict, and OWNED (from
# check_owned.sh, the user's own accounts, or from sweep.sh's assets.json lines in
# github.tsv and x.tsv) replaces anything, TAKEN included.
set -uo pipefail

d="${1:?usage: merge.sh RUN_DIR}"
files=("$d/names")
for f in "$d"/dom-*.tsv "$d/github.tsv" "$d/x.tsv"; do [[ -e "$f" ]] && files+=("$f"); done

awk -F'\t' '
  FILENAME ~ /\/names$/ { if ($1 != "") order[++n] = $1; next }
  {
    if (FILENAME ~ /\/github\.tsv$/)  k = $1 SUBSEP "gh"
    else if (FILENAME ~ /\/x\.tsv$/)  k = $1 SUBSEP "x"
    else { i = index($1, "."); k = substr($1, 1, i - 1) SUBSEP substr($1, i + 1) }
    if (!(k in v) || (v[k] != "OWNED" && $2 != "UNKNOWN")) v[k] = $2
  }
  END {
    np = split("com ai io app co net org cc dev", pref, " ")
    for (j = 1; j <= n; j++) {
      nm = order[j]; f = ""; o = ""; u = ""
      for (t = 1; t <= np; t++) {
        s = v[nm, pref[t]]
        if (s == "FREE")    f = f (f == "" ? "" : " ") pref[t]
        if (s == "PREMIUM") f = f (f == "" ? "" : " ") pref[t] "(premium)"
        if (s == "UNKNOWN") u = u (u == "" ? "" : " ") pref[t]
      }
      for (k in v) {   # OWNED may be a TLD outside the set, so walk the keys
        split(k, kk, SUBSEP)
        if (kk[1] == nm && v[k] == "OWNED" && kk[2] != "gh" && kk[2] != "x") o = o (o == "" ? "" : " ") kk[2]
      }
      gh = ((nm, "gh") in v) ? v[nm, "gh"] : "-"
      x  = ((nm, "x")  in v) ? v[nm, "x"]  : "-"
      printf "%s\t%s\t%s\t%s\t%s\t%s\n", nm, (f == "" ? "-" : f), (o == "" ? "-" : o), (u == "" ? "-" : u), gh, x
    }
  }' "${files[@]}"
