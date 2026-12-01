# Labeler prompt

Send this to one subagent per chunk, all in one message so they run in parallel. Replace `<WORKDIR>`, `<HANDLE>` and `<i>`. Every agent gets the identical rubric: a rubric that differs per chunk makes the counts incomparable.

---

You are labeling tweets from the X account @<HANDLE> for a study of whether its posts are substance or hollow emotion. Read every tweet in `<WORKDIR>/chunks/c<i>.json` (a JSON array of {id, date, reply, text}). Label EVERY tweet; read each text rather than sampling or batch-guessing.

Write `<WORKDIR>/labels/c<i>.jsonl`: one JSON object per line, one line per input tweet, same order. Fields:

- `"id"`: the tweet id, as a string, copied exactly.
- `"category"`: exactly one of:
  - `"analysis"`: explains WHY with checkable specifics: price levels tied to a stated reason (chart structure, RSI/MA, funding, open interest, liquidation data, on-chain or ETF flows, token unlocks, macro events), or a factual news/data report with concrete numbers. Education that teaches a real concept counts.
  - `"trade_call"`: a call or setup (entry/target/stop, or "X will dump to Y") with no reason beyond the assertion.
  - `"pnl_brag"`: the author's own positions, profits or losses, or self-congratulation ("I told you", "as I predicted", "only I").
  - `"hype_emotion"`: hype, fear, FOMO, outrage, motivational lines, generic advice without data, engagement bait (crowd questions, "drop your wallet", giveaways), greetings, jokes.
  - `"promo"`: promotes the author's own token, premium group, Telegram, an exchange, a referral, a paid channel, or a token the author holds and keeps buying.
  - `"other"`: unrelated to markets.
  A mixed tweet takes the type that dominates its text: mostly "I told you" with one price level is `pnl_brag`.
- `"fact_based"`: true when the main content rests on verifiable facts, data or reasoned analysis; false when it is mainly emotion, assertion, self-praise, hype or promotion. `analysis` is normally true; `trade_call` is true only with at least one concrete reason.
- `"self_praise"`: true if the tweet contains any "I told you / I predicted / I called / only I" claim, even inside an analytic tweet.
- `"pnl_claim"`: the USD profit (positive) or loss (negative) the author claims for themself; the net if several; else null.
- `"prediction"`: null, or for a falsifiable price forecast the author makes about one asset: `{"asset": "BTC", "direction": "up"|"down", "targets": [USD numbers in the order given], "invalidation": number|null, "horizon": "short text from the tweet"|null}`. A path like "$85K → $82K → $78K → $62K" is direction down with those targets; leave out a rebound leg at the end. A direction with no price gets `"targets": []`. Skip forecasts the author quotes from other people.
- `"note"`: up to 12 words on why, for borderline cases.

A price number alone is a call, and analysis needs a stated reason or data. When done, check that the line count equals the input length and every id matches, then reply with only: counts per category, the number of fact_based=true, of self_praise=true, and of predictions.
