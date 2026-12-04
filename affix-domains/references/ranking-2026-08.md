# Catalog ranking — 2025–26 hot-AI-startup evidence (2026-08-28)

The SKILL.md catalogs are ordered by these tables. **Score = 2·E + F + M** (/20): **E** 0–5 from the
weighted count of corpus companies whose brand uses the affix (weight 2 for the $1B+ valuation /
Forbes AI 50 / CB Insights AI 100 tier, 1 otherwise); **F** fusability (how cleanly it welds to an
arbitrary seed); **M** meaning. "Old #" is the same-day hand ranking (track record + fusability +
meaning + momentum) that the evidence replaced. Matches were hand-vetted so word coincidences don't
count (Cursor≠-or, Harvey≠-y, Daily≠-ly, Airtable≠ai-).

Corpus: 433 unique companies (334 US-HQ; 223 hot-tier) from Forbes AI 50 2026+2025,
CB Insights AI 100 2026, Y Combinator, a16z Top-100 Gen-AI consumer apps (6th ed.), LinkedIn Top
Startups US 2025 (AI-native), 2025–26 mega-round coverage, and the AI dev-tools peer group. Full
corpus + method: `~/github.com/soulmachine/llm-wiki/raw/agent-notes/ai-startup-naming-affixes-2026-08-28.md`
(compiled page `wiki/ai-startup-name-affixes.md`).

## Prefixes

| New # | Old # | Prefix | Score /20 (2E·F·M) | Hot-startup uses (weighted) | Examples from corpus |
|---|---|---|---|---|---|
| 1 | 2 ▲1 | **deep-** | 20 (10·5·5) | 4 (8) | DeepL, DeepSeek, DeepJudge, Deepgram |
| 2 | 1 ▼1 | **open-** | 17 (8·4·5) | 4 (6) | OpenAI, OpenEvidence, OpenHands, OpenRouter |
| 3 | 5 ▲2 | **super-** | 14 (6·4·4) | 2 (3) | Superblocks, Superhuman |
| 4 | 8 ▲4 | **live-** | 13 (6·3·4) | 2 (3) | LiveKit, Liveblocks |
| 5 | 9 ▲4 | **agent-** | 13 (6·3·4) | 2 (3) | AgentSmyth, Agentuity |
| 6 | 21 ▲15 | **ai-** | 12 (6·2·4) | 3 (4) | AI21 Labs, AI Gallery, AI Mirror |
| 7 | 6 ▼1 | **up-** | 11 (2·5·4) | 1 (1) | Upstash |
| 8 | 13 ▲5 | **hey-** | 9 (2·4·3) | 1 (1) | HeyGen |
| 9 | 15 ▲6 | **chat-** | 9 (2·4·3) | 1 (1) | ChatGPT |
| 10 | 22 ▲12 | **the-** | 8 (4·3·1) | 1 (2) | The Bot Company |
| 11 | 3 ▼8 | **go-** | 8 (0·5·3) | 0 (0) | — |
| 12 | 4 ▼8 | **fast-** | 8 (0·4·4) | 0 (0) | — |
| 13 | 7 ▼6 | **get-** | 7 (0·4·3) | 0 (0) | — |
| 14 | 10 ▼4 | **next-** | 7 (0·4·3) | 0 (0) | — |
| 15 | 11 ▼4 | **quick-** | 7 (0·4·3) | 0 (0) | — |
| 16 | 12 ▼4 | **smart-** | 7 (0·4·3) | 0 (0) | — |
| 17 | 14 ▼3 | **my-** | 7 (0·5·2) | 0 (0) | — |
| 18 | 16 ▼2 | **easy-** | 7 (0·4·3) | 0 (0) | — |
| 19 | 17 ▼2 | **ever-** | 7 (0·4·3) | 0 (0) | — |
| 20 | 18 ▼2 | **real-** | 7 (0·4·3) | 0 (0) | — |
| 21 | 20 ▼1 | **neo-** | 7 (0·4·3) | 0 (0) | — |
| 22 | 19 ▼3 | **use-** | 6 (0·4·2) | 0 (0) | — |
| 23 | 23 = | **try-** | 6 (0·4·2) | 0 (0) | — |
| 24 | 25 ▲1 | **ultra-** | 6 (0·3·3) | 0 (0) | — |
| 25 | 27 ▲2 | **meta-** | 6 (0·4·2) | 0 (0) | — |
| 26 | 24 ▼2 | **meet-** | 5 (0·3·2) | 0 (0) | — |
| 27 | 26 ▼1 | **agentic-** | 5 (0·2·3) | 0 (0) | — |
| 28 | 28 = | **join-** | 5 (0·3·2) | 0 (0) | — |
| 29 | 29 = | **every-** | 4 (0·2·2) | 0 (0) | — |

Post-snapshot additions, scored by the same formula and placed after the existing rows of equal
score. The 51 added on 2026-12-03 (30, then a second batch of 10 picked from the
`--weight value` ranking, then a third batch of 11 from the `--weight rank` top-10k
ranking) were counted against this corpus with the same match rule and hand vetting; new rows that tie are ordered by their Cloudflare Radar top-100k rank
(`scripts/radar_affixes.py --top 100k`):

- **stack-** at SKILL.md **#7** (12 = 6·3·3; StackOne (hot tier) + StackBlitz, weighted 3).
- **net-** at SKILL.md **#9** (11 = 4·4·3; Netlify (hot tier), weighted 2; this table counted it only under -ify).
- **cloud-** at SKILL.md **#18** (8 = 0·4·4, no corpus evidence).
- **insta-** at SKILL.md **#19** (8 = 0·4·4, no corpus evidence).
- **code-** at SKILL.md **#20** (8 = 2·3·3; CodeRabbit, weighted 1).
- **poly-** at SKILL.md **#21** (8 = 2·3·3; PolyBuzz, weighted 1).
- **hyper-** at SKILL.md **#31** (7 = 0·4·3, no corpus evidence — it was never counted in this 433-company snapshot).
- **one-** at SKILL.md **#32** (7 = 0·4·3, no corpus evidence).
- **bit-** at SKILL.md **#33** (7 = 0·4·3, no corpus evidence).
- **hello-** at SKILL.md **#34** (7 = 0·4·3, no corpus evidence).
- **snap-** at SKILL.md **#35** (7 = 0·4·3, no corpus evidence).
- **new-** at SKILL.md **#36** (7 = 0·4·3; Newton Research excluded: a name, not new- + seed).
- **zen-** at SKILL.md **#37** (7 = 0·4·3, no corpus evidence).
- **pay-** at SKILL.md **#38** (7 = 0·4·3, no corpus evidence).
- **fire-** at SKILL.md **#39** (7 = 0·4·3; Fireworks AI excluded: one English word).
- **you-** at SKILL.md **#40** (7 = 2·3·2; YouCut, weighted 1; You.com excluded: the bare word, no seed).
- **micro-** at SKILL.md **#41** (7 = 0·4·3, no corpus evidence).
- **coin-** at SKILL.md **#53** (6 = 0·3·3, no corpus evidence).
- **mail-** at SKILL.md **#54** (6 = 0·3·3, no corpus evidence).
- **true-** at SKILL.md **#55** (6 = 0·3·3, no corpus evidence).
- **hub-** at SKILL.md **#56** (6 = 0·3·3, no corpus evidence).
- **first-** at SKILL.md **#57** (6 = 0·3·3, no corpus evidence).
- **git-** at SKILL.md **#58** (6 = 0·3·3, no corpus evidence).
- **green-** at SKILL.md **#59** (6 = 0·3·3, no corpus evidence).
- **type-** at SKILL.md **#60** (6 = 0·3·3, no corpus evidence).
- **hot-** at SKILL.md **#67** (5 = 0·3·2, no corpus evidence).
- **word-** at SKILL.md **#68** (5 = 0·3·2, no corpus evidence).
- **trip-** at SKILL.md **#69** (5 = 0·3·2, no corpus evidence).
- **sound-** at SKILL.md **#70** (5 = 0·3·2, no corpus evidence).
- **hash-** at SKILL.md **#71** (5 = 0·3·2, no corpus evidence).
- **sky-** at SKILL.md **#10** (11 = 4·4·3; Skydio (hot tier), weighted 2; second batch).
- **uni-** at SKILL.md **#42** (7 = 0·4·3, no corpus evidence; second batch).
- **auto-** at SKILL.md **#43** (7 = 0·4·3, no corpus evidence; second batch).
- **digital-** at SKILL.md **#61** (6 = 0·3·3, no corpus evidence; second batch).
- **no-** at SKILL.md **#72** (5 = 0·3·2; Norm AI and Notion excluded: whole words; second batch).
- **san-** at SKILL.md **#75** (4 = 0·3·1; SandboxAQ excluded: sandbox is a word; second batch).
- **data-** at SKILL.md **#11** (11 = 4·4·3; Databricks (hot tier), weighted 2; third batch from the `--weight rank` top-10k ranking).
- **free-** at SKILL.md **#14** (9 = 2·4·3; Freepik, weighted 1; third batch from the `--weight rank` top-10k ranking).
- **web-** at SKILL.md **#44** (7 = 0·4·3, no corpus evidence; third batch from the `--weight rank` top-10k ranking).
- **byte-** at SKILL.md **#45** (7 = 0·4·3, no corpus evidence; third batch from the `--weight rank` top-10k ranking).
- **ad-** at SKILL.md **#62** (6 = 0·4·2; Ada excluded: a name, not ad- + seed; third batch from the `--weight rank` top-10k ranking).
- **wiki-** at SKILL.md **#63** (6 = 0·3·3, no corpus evidence; third batch from the `--weight rank` top-10k ranking).
- **on-** at SKILL.md **#73** (5 = 0·3·2; Ona and Onyx excluded: whole words; third batch from the `--weight rank` top-10k ranking).
- **mega-** at SKILL.md **#46** (7 = 0·4·3, no corpus evidence; fourth batch, Radar top-100k #90).
- **max-** at SKILL.md **#47** (7 = 0·4·3, no corpus evidence; fourth batch, Radar top-100k #116).
- **giga-** at SKILL.md **#48** (7 = 0·4·3, no corpus evidence; fourth batch, Radar top-100k #1687).

SKILL.md ranks therefore differ from the New # column above; each bullet gives the SKILL.md rank.

## Suffixes

| New # | Old # | Suffix | Score /20 (2E·F·M) | Hot-startup uses (weighted) | Examples from corpus |
|---|---|---|---|---|---|
| 1 | 9 ▲8 | **-labs** | 17 (10·4·3) | 12 (22) | Black Forest Labs, ElevenLabs, Listen Labs, World Labs +8 |
| 2 | 17 ▲15 | **-o** | 15 (10·3·2) | 11 (16) | Rogo, Suno, Reevo, Nuro +7 |
| 3 | 11 ▲8 | **-a** | 15 (10·3·2) | 10 (14) | Cyera, Krea, Strella, Lumana +6 |
| 4 | 10 ▲6 | **-er** | 15 (8·4·3) | 4 (6) | Writer, Owner, Aider, Coder |
| 5 | 14 ▲9 | **-ia** | 14 (8·4·2) | 3 (5) | Synthesia, Hebbia, Cartesia |
| 6 | 1 ▼5 | **-base** | 14 (6·4·4) | 2 (3) | Supabase, Browserbase |
| 7 | 3 ▼4 | **-ly** | 14 (6·5·3) | 3 (3) | Grammarly, Brainly, Cluely |
| 8 | 32 ▲24 | **-r** | 12 (8·2·2) | 3 (5) | Lyzr, Seekr, Checkr |
| 9 | 33 ▲24 | **-us** | 12 (8·2·2) | 4 (5) | Augmentus, Manus, Qventus, Tavus |
| 10 | 2 ▼8 | **-ify** | 12 (4·4·4) | 1 (2) | Netlify |
| 11 | 5 ▼6 | **-kit** | 12 (4·4·4) | 1 (2) | LiveKit |
| 12 | 8 ▼4 | **-bot** | 10 (2·4·4) | 1 (1) | QuillBot |
| 13 | 25 ▲12 | **-ora** | 9 (4·3·2) | 1 (2) | Legora |
| 14 | 12 ▼2 | **-cast** | 9 (2·4·3) | 1 (1) | Raycast |
| 15 | 23 ▲8 | **-verse** | 9 (2·4·3) | 1 (1) | PixVerse |
| 16 | 26 ▲10 | **-app** | 8 (2·4·2) | 1 (1) | FaceApp |
| 17 | 4 ▼13 | **-hub** | 8 (0·4·4) | 0 (0) | — |
| 18 | 6 ▼12 | **-stack** | 8 (0·4·4) | 0 (0) | — |
| 19 | 28 ▲9 | **-or** | 7 (2·3·2) | 1 (1) | Mercor |
| 20 | 34 ▲14 | **-ee** | 7 (2·3·2) | 1 (1) | Seekee |
| 21 | 7 ▼14 | **-box** | 7 (0·4·3) | 0 (0) | — |
| 22 | 13 ▼9 | **-mate** | 7 (0·4·3) | 0 (0) | — |
| 23 | 16 ▼7 | **-works** | 7 (0·4·3) | 0 (0) | — |
| 24 | 19 ▼5 | **-pal** | 7 (0·4·3) | 0 (0) | — |
| 25 | 22 ▼3 | **-pad** | 7 (0·4·3) | 0 (0) | — |
| 26 | 27 ▲1 | **-ize** | 7 (0·4·3) | 0 (0) | — |
| 27 | 29 ▲2 | **-ist** | 7 (0·4·3) | 0 (0) | — |
| 28 | 18 ▼10 | **-space** | 6 (0·3·3) | 0 (0) | — |
| 29 | 20 ▼9 | **-buddy** | 6 (0·3·3) | 0 (0) | — |
| 30 | 21 ▼9 | **-ix** | 6 (0·4·2) | 0 (0) | — |
| 31 | 30 ▼1 | **-matic** | 6 (0·3·3) | 0 (0) | — |
| 32 | 31 ▼1 | **-bay** | 6 (0·4·2) | 0 (0) | — |
| 33 | 15 ▼18 | **-ex** | 5 (0·3·2) | 0 (0) | — |
| 34 | 24 ▼10 | **-y** | 5 (0·3·2) | 0 (0) | — |
| 35 | 35 = | **-ate** | 5 (0·3·2) | 0 (0) | — |
| 36 | 36 = | **-zilla** | 4 (0·2·2) | 0 (0) | — |
| 37 | 37 = | **-oo** | 4 (0·2·2) | 0 (0) | — |
| 38 | 38 = | **-aroo** | 4 (0·2·2) | 0 (0) | — |

Post-snapshot additions, scored by the same formula and placed after the existing rows of equal score:

- **-x** at SKILL.md **#48** (5 = 0·3·2, no corpus evidence — it was never counted in this 433-company snapshot).
- **-router** at SKILL.md **#14** (10 = 4·3·3). Corpus evidence is OpenRouter (hot tier, weight 2), which this table counted only under open-.
- **-token** at SKILL.md **#40** (6 = 0·3·3, no corpus evidence).
- **-mail** at SKILL.md **#41** (6 = 0·3·3, no corpus evidence; Gmail, Fastmail, Protonmail are older brands).
- **-agent** at SKILL.md **#42** (6 = 0·3·3). The corpus counted the agent wave only under the agent- prefix.
- **-bank** at SKILL.md **#43** (6 = 0·3·3, no corpus evidence; added 2026-12-03, ranked #4 by company value in `radar_affixes.py --weight value`).
- **-inbox** at SKILL.md **#49** (5 = 0·2·3, no corpus evidence; two syllables fuse less well).
- **-email** at SKILL.md **#50** (5 = 0·2·3, no corpus evidence).
- **-one** at SKILL.md **#12** (11 = 4·4·3; StackOne (hot tier), weighted 2; Helicone excluded: heli-cone; second batch).
- **-star** at SKILL.md **#32** (7 = 0·4·3, no corpus evidence; second batch).
- **-soft** at SKILL.md **#33** (7 = 0·4·3, no corpus evidence; second batch).
- **-tek** at SKILL.md **#51** (5 = 0·3·2, no corpus evidence; second batch).
- **-chat** at SKILL.md **#18** (9 = 2·4·3; SpicyChat, weighted 1; third batch from the `--weight rank` top-10k ranking).
- **-cloud** at SKILL.md **#22** (8 = 0·4·4, no corpus evidence; third batch from the `--weight rank` top-10k ranking).
- **-pay** at SKILL.md **#34** (7 = 0·4·3, no corpus evidence; third batch from the `--weight rank` top-10k ranking).
- **-tech** at SKILL.md **#44** (6 = 0·4·2; Peregrine Technologies excluded: a legal-form word; third batch from the `--weight rank` top-10k ranking).

SKILL.md ranks therefore run up to 16 rows below the New # column above.

## Not in the catalog (from the same corpus)

- **-ai** (trailing "AI" word) — the era's dominant suffix by far (~60 companies, e.g. OpenAI, xAI,
  Scale AI, EliseAI, Surge AI). Redundant on a `.ai` domain; check collisions before using.
- **-lab** singular (3) · **-0** (Dash0, Mem0, v0) · **-gpt** (trademark-adjacent) · **applied-** (4)
  · vertical tails -health, -robotics, -intelligence.
- Zero hot-corpus uses for: go-, fast-, get-, my-, next-, quick-, smart-, -hub, -stack, -box,
  -mate, -pal, -buddy, -space, -pad.

## TLD census of the corpus' primary domains

.com 185 · .ai 155 (near parity) · .dev 17 · .io 16 · .co 10 · .app 4 · .new 3 · .tech 3.
