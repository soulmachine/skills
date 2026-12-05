#!/usr/bin/env bash
# check_cf.sh — resolve full domains through Cloudflare Registrar's own API.
#
#   ./check_cf.sh mateio.io hedgefund.io
#   printf 'a.io\nb.ai\n' | ./check_cf.sh --stdin
#
# Prints one TAB-separated line per domain: <domain>\t<FREE|TAKEN|PREMIUM|UNKNOWN>
# It is read-only (`cf registrar registrations check`, 20 domains a call) and does
# not share the registries' RDAP quotas, so step 3b uses it for the UNKNOWNs a
# sweep leaves. PREMIUM is registered to nobody but sold above the standard price.
# Exit 0 always. No `cf`, no login, or any error: UNKNOWN, with one line on stderr.
set -uo pipefail

doms=()
for a in "$@"; do
  case "$a" in
    --stdin) while IFS= read -r l; do [[ -n "$l" ]] && doms+=("$l"); done ;;
    -h|--help) sed -n '2,11p' "$0"; exit 0 ;;
    *) doms+=("$a") ;;
  esac
done
[[ ${#doms[@]} -eq 0 ]] && { echo "no domains given" >&2; exit 0; }

for (( i = 0; i < ${#doms[@]}; i += 20 )); do
  batch=("${doms[@]:i:20}")
  out=$(cf registrar registrations check "${batch[@]}" 2>/dev/null |
    jq -r '.domains[] | [.name, (if .registrable then "FREE"
      elif .reason == "domain_premium" then "PREMIUM"
      elif .reason == "domain_unavailable" then "TAKEN"
      else "UNKNOWN" end)] | @tsv' 2>/dev/null)
  [[ -z "$out" ]] && echo "check_cf: cf gave no answer for ${batch[0]}… (not installed, not logged in, or an error)" >&2
  for d in "${batch[@]}"; do   # one line per asked domain, in order, whatever cf returned
    v=$(awk -F'\t' -v d="$d" 'tolower($1) == tolower(d) { print $2; exit }' <<<"$out")
    printf '%s\t%s\n' "$d" "${v:-UNKNOWN}"
  done
done
