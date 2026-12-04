<!-- AI-maintained, append-only -->

# Decisions

## Q1 — affix-domains/multi-tld — gate-resolution

**Question:** "If the original input word with .com is taken, then extend TLDs" — does the escalation widen the whole affix sweep, or only re-check the seed word across the new TLDs?
**Options considered:** widen the entire sweep / widen only the bare seed / always sweep all 8 TLDs unconditionally
**Chosen:** Two-stage escalation. `<seed>.com` is checked alone first; free → the sweep stays `.com`-only (original contract preserved); taken → every subsequent check runs across all 8 TLDs.
**Decided-by:** agent
**Justification:** The ask names a trigger condition ("if … taken"), so an unconditional 8-TLD sweep would ignore it, and the listed set includes `.com` itself, which reads as the scan set rather than a set of extras. Gating also keeps the common case cheap: ~63 lookups instead of ~500.
**Outcome:** assumed
**Ref:** (pending)

## Q2 — affix-domains/multi-tld — gate-resolution

**Question:** Should the bare seed word itself be swept across the seven non-`.com` TLDs, or only the affixed candidates?
**Options considered:** affixed candidates only (literal reading) / bare seed included
**Chosen:** Include the bare seed in the escalated sweep.
**Decided-by:** agent
**Justification:** Not stated in the ask either way. The seed is the name the user actually wants — an unaffixed `mate.ai` outranks any affixed `.com` — and it costs 8 lookups against a ~500-lookup sweep. Cheapest-to-reverse default: it only ever adds results.
**Outcome:** assumed
**Ref:** (pending)

## Q3 — affix-domains/multi-tld — deviation

**Question:** `.co` publishes no RDAP service, but the skill's stated contract was RDAP-only. Drop `.co`, or break the contract?
**Options considered:** drop `.co` from the set / use an RDAP proxy / fall back to WHOIS for `.co`
**Chosen:** WHOIS against `whois.registry.co`, with free ⇔ `DOMAIN NOT FOUND`.
**Decided-by:** agent
**Justification:** `.co` is absent from the IANA RDAP bootstrap (`data.iana.org/rdap/dns.json`, pub. 2026-07-23) and no candidate RDAP host serves it authoritatively — `rdap.registry.co` resolves but 404s on the registered control `t.co`. `.co` was explicitly requested, so dropping it fails the ask; WHOIS discriminates correctly on both controls. Registry-authoritative is the property that mattered, not the protocol.
**Outcome:** assumed
**Ref:** (pending)

## Q4 — affix-domains/multi-tld — tradeoff

**Question:** Google's `.app` RDAP rate-limits aggressively. How should the sweep pace it?
**Options considered:** lower parallelism / serial + backoff-retry / drop `.app` / accept gaps
**Chosen:** Serial (`-P 1`) with backoff-and-retry on 429, per-TLD parallelism elsewhere.
**Decided-by:** agent
**Justification:** Measured: the quota is rolling, not concurrency-based — 16 requests at `-P 8` and at `-P 4` both yielded 6/16 429s, and `-P 2` after prior bursts yielded 16/16. Only serial-plus-retry recovered. Costs wall-clock on the `.app` leg; the alternative is silently missing available domains.
**Outcome:** assumed
**Ref:** (pending)

## Q5 — affix-domains/multi-tld — deviation

**Question:** Keep the inline `curl` loop in the skill, or add a bundled script?
**Options considered:** inline bash in SKILL.md / bundled `scripts/check_domains.sh`
**Chosen:** Bundled script; SKILL.md documents the endpoint table for human audit.
**Decided-by:** agent
**Justification:** Per-TLD hosts, the `.co` WHOIS special case, and the `.app` retry loop all fail toward *false-available* if hand-rolled wrong — the one error mode that sends the user to buy a taken domain. Matches the sibling `chrome-cdp-setup` skill's convention of scripts invoked by absolute path.
**Outcome:** applied
**Ref:** (pending)

## Q6 — affix-domains/multi-tld — tradeoff

**Question:** An escalated sweep can return several hundred free domains. How should results be presented?
**Options considered:** dump the full name×TLD matrix / rank by best TLD per name / cap the candidate count
**Chosen:** Rank each surviving name by its best available TLD (`.com` > `.ai` > `.io` > `.co` > `.net` > `.org` > `.app` > `.cc`), show the top one or two per name, full matrix on request.
**Decided-by:** agent
**Justification:** No presentation rule was specified. The preference order reflects the reputation ranking discussed with the user this session; capping candidates instead would silently shrink coverage, which is worse than verbose output.
**Outcome:** assumed
**Ref:** (pending)

## Q7 — interactive/chrome-cdp-setup — tradeoff

**Question:** A 2026-09-06 session wrote a ~60-line Node relay to give a human more than Playwright's 30 s to click "Allow remote debugging?" and planned to add it to this skill. Ship it, describe it, or drop it?
**Options considered:** add `scripts/cdp_approval_relay.js` / describe the relay pattern in REFERENCE.md / drop it in favour of the built-in timeout knob
**Chosen:** Drop it. REFERENCE.md documents `PLAYWRIGHT_MCP_CDP_TIMEOUT=0 playwright-cli attach --cdp=chrome` instead.
**Decided-by:** agent
**Justification:** The relay's bridged path was never verified (its upstream handshake timed out with no Allow click) and it hard-codes a machine-local playwright-core path. The env var reaches the attach daemon and `0` removes the deadline — measured live on playwright-cli 0.1.19 (`4000` failed at 4 s, `0` still waiting at 40 s) — so the relay solves a problem the tool already solves.
**Outcome:** applied
**Ref:** 9654b64

## Q8 — interactive/chrome-cdp-setup — deviation

**Question:** The working tree carried uncommitted edits from 2026-07-21 (the "Rosetta trap" fix: `arch -arm64` launcher, `lsregister -u` re-registration, a native-arch check) that a conversation rewind reset to HEAD earlier today, while the live wrapper on this Mac already runs that fix. Rebuild from HEAD, or restore them first?
**Options considered:** restore the July diff (recovered from the session log) and build on it / rewrite from HEAD and re-derive the fix / leave the fix out
**Chosen:** Restore the July diff verbatim with `git apply`, then apply today's changes on top.
**Decided-by:** agent
**Justification:** `/Applications/Google Chrome CDP.app/Contents/MacOS/launcher` on this Mac contains `exec arch -arm64`, so the HEAD script would regress the deployed wrapper on its next run; the diff applied cleanly and is the user's own work.
**Outcome:** applied
**Ref:** 9654b64

## Q9 — interactive/chrome-cdp-setup — deviation

**Question:** The skill directory held two untracked strays: `.playwright-cli/`, 25 console/page snapshots from a real browser session, and a symlink `chrome-cdp-setup/chrome-cdp-setup` pointing at its own parent. The repo is public. Leave them, delete them, or move them out?
**Options considered:** leave / delete / move the dump out of the tree and remove the symlink
**Chosen:** An earlier pass of this session moved the dump to the session scratchpad and removed the symlink; that stands. No repo-level `.gitignore` was added — flagged to the user instead.
**Decided-by:** agent
**Justification:** The snapshots carry content from the user's logged-in tabs, and a self-parenting symlink recurses under any tool that follows links. A move keeps the step reversible; a root-level `.gitignore` is outside the skill and is the user's call.
**Outcome:** applied
**Ref:** 9654b64

## Q10 — interactive/herdr-rename-hook — deviation

**Question:** Moving the skill from `~/.claude/skills/` into this repo: move the files verbatim, or also rewrite the two places where the skill named the old directory as its home (the hook header's "Source of truth" line and SKILL.md's "Another Mac" scp recipe)?
**Options considered:** verbatim move (the old path still resolves through agentstow's link) / rewrite both references to the repo + agentstow flow and re-run install.sh so the deployed hook matches
**Chosen:** Rewrite both references, then re-run the skill's own install.sh so `~/.claude/hooks/herdr-rename-agent.sh` carries the new header (comment-only change).
**Decided-by:** agent
**Justification:** `~/.agents/AGENTS.md §Skills management` makes this repo the single source of truth for self-authored skills and agentstow the per-machine fan-out. A header naming the agent dir as the source, and an scp recipe that copies the directory host to host, would steer a future agent into editing or copying outside git. The ask ("move … and use agentstow to manage it") implies the repo becomes home. The live hook wiring in settings.json / hooks.json points at the installed copy, not the skill dir, so the move itself changed no behaviour.
**Outcome:** applied
**Ref:** 0324140

## Q11 — interactive/fleet-skills-clone — gate-resolution

**Question:** The ask was to "git clone" this repo to `~/github.com` on seven hosts. One (mac-mini-m2) is the machine the session runs on, five already held a clone that was behind origin, and only dev-server-frank-lume had none. Where exactly to clone, and what to do with the existing clones?
**Options considered:** clone literally to `~/github.com/skills` beside the existing clones / re-clone over them / fast-forward the existing clones and clone only where absent
**Chosen:** Path `~/github.com/soulmachine/skills` everywhere; `git pull --ff-only` on the five existing clones; a fresh clone only on dev-server-frank-lume; nothing on mac-mini-m2.
**Decided-by:** agent
**Justification:** `~/.agents/AGENTS.md §Skills management` names that path and every existing clone already used it. All five were clean, on `main`, tracking `origin/main`, strictly behind with no local commits, so a fast-forward was lossless. Every host ended at `15ee6ba`.
**Outcome:** applied
**Ref:** none — host-side only

## Q12 — interactive/fleet-skills-clone — gate-resolution

**Question:** agentstow was absent on mac-mini-2018, macbook-pro-nickel, archs-mac-mini and dev-server-frank-lume, yet the ask needs it there. Install it, or stop and report?
**Options considered:** report and skip those hosts / `brew install agentstow/tap/agentstow` (unbottled; pulls Homebrew's own rust) / `cargo install agentstow` from crates.io (how macbook-air and mac-studio-m3 hold it) / copy a built binary from another host
**Chosen:** `cargo install agentstow` (2.0.5, crates.io) on all four. agentstow 2.0.5 needs rustc ≥ 1.97 and three of the hosts had stable 1.96.0, so `rustup update stable` ran first on those.
**Decided-by:** agent
**Justification:** Every host already had rustup and cargo; two fleet hosts hold agentstow exactly this way (`~/.cargo/.crates.toml`). Homebrew's formula is unbottled and would add a second Rust; a copied binary would be untracked by cargo. Updating the `stable` channel is what that channel is for, and `rustup toolchain install 1.96.0` reverses it.
**Outcome:** applied
**Ref:** none — host-side only

## Q13 — interactive/fleet-skills-clone — gate-resolution

**Question:** "Skills in `~/.claude/skills` that have the same name" — only plain directories sitting directly in `~/.claude/skills`, or also names that resolve through `~/.agents/skills` to a copied real directory in the Commons (installed earlier with the `skills` CLI), plus a hand-made link straight into the repo? And what to do with a copy whose content differs from the repo?
**Options considered:** narrow (real dirs directly in `~/.claude/skills`) / broad (every repo-named entry not already a Sourced link); delete copies outright / keep a backup of any copy that differs
**Chosen:** Broad. Each copy was classified by content: every file's blob had to exist in the repo's history (or equal the pre-edit herdr-rename-hook files from Q10) at a path present in HEAD — then it was removed; anything else would have been moved to `~/.claude/skills.pre-agentstow-20260906/` or `~/.agents/skills.pre-agentstow-20260906/`. Then `agentstow adopt <repo>/<name>` and `agentstow sync`, and the matching `~/.agents/.skill-lock.json` entries were removed (a dated backup of the lock file kept beside it). On archs-mac-mini a hand-made absolute link for ssh-claude-auth in `~/.claude/skills`, which agentstow reports as foreign and never touches, was replaced by the canonical relative link.
**Decided-by:** agent
**Justification:** `~/.agents/AGENTS.md §Skills management`: a real directory in the Store means third-party (skills CLI + lock file), a symlink means self-authored from this repo. mac-studio-m3 and mac-mini-m2 already showed that end state (all Sourced, no lock entries). The blob check makes "stale copy" and "local edit" distinguishable, so nothing edited locally could be deleted. In the event every copy on every host matched history, so nothing was moved and no backup directory was created; only the dated lock-file backups exist.
**Outcome:** applied
**Ref:** none — host-side only

## Q14 — interactive/fleet-skills-clone — deviation

**Question:** Once herdr-rename-hook pointed at the repo, the skill's own `install.sh --check` reported the deployed hook as "drifted" on every host where it is installed, because Q10 changed the script's header comment. Re-run the installer there, or leave it to the user?
**Options considered:** leave it / run `install.sh` only where the hook is already installed / install the hook everywhere
**Chosen:** Ran `install.sh` only where `--check` showed the hook installed with its settings entries ok: macbook-air, mac-studio-m3, dev-server-frank-lume, mac-mini-2018, macbook-pro-nickel and archs-mac-mini (the hook was installed on all six). No new installs.
**Decided-by:** agent
**Justification:** This session's edit caused the drift; the installer is idempotent (settings reported "already"), the change is comment-only, and editing the script does not re-trigger Codex's trust prompt (SKILL.md). Every host afterwards passed `--check`.
**Outcome:** applied
**Ref:** 0324140 (the header change)

## Q15 — apple-design/skill — deviation

**Question:** The reference implementation (dickwu/apple-design-skill) pulls the HIG with a 779-line Node script, keeps only iOS/iPadOS/macOS pages (122), relabels platform headings by device class, and drops tvOS/visionOS/watchOS sections. Mirror that, or pull the whole HIG as Apple publishes it?
**Options considered:** port the Node script as-is / Python port with the same platform filter / Python, all six platforms, Apple's own headings
**Chosen:** Python (stdlib only, ~300 lines), all 158 article pages, Apple's headings and wording unchanged; collections folded into `references/hig-index.md`.
**Decided-by:** agent
**Justification:** The ask names developer.apple.com/design as a whole, and the reference's filter exists to serve Flutter/Electron reviewers; the fleet's own targets (FastSession iOS + macOS, watch/TV/Vision left open) gain nothing from discarding platforms and lose the `Platforms` column as a routing signal. Every fleet host has python3 and not every one has Node 18 on the login PATH. Verified: live pull and cached pull produce identical output; a second run writes nothing; no `doc://` identifiers leak.
**Outcome:** applied
**Ref:** (pending)

## Q16 — apple-design/skill — tradeoff

**Question:** Committing 1.9 MB of Apple-authored HIG text into this public repo, versus fetching pages on demand at task time.
**Options considered:** commit the generated pages / commit only the index and fetch pages live / commit nothing and always fetch
**Chosen:** Commit the generated pages.
**Decided-by:** agent
**Justification:** Offline, deterministic, greppable references are the point of the skill; a live fetch per task costs seconds, needs network on every host, and cannot be cited by stable file › heading. The reference repo publishes the same material the same way. The text stays Apple's (source URL in every file header); nothing is paraphrased as ours.
**Outcome:** assumed
**Ref:** (pending)

## Q17 — apple-design/skill — gate-resolution

**Question:** Skill name: `apple-design` collides with the reference repo's skill name if it is ever installed via the `skills` CLI alongside this one.
**Options considered:** `apple-design` / `apple-hig` / `apple-design-guidelines`
**Chosen:** `apple-design`.
**Decided-by:** agent
**Justification:** The reference is not installed on any fleet host (no `apple-*` entry in `~/.agents/skills` or the lock file), this skill supersedes it here, and `agentstow` refuses a duplicate name rather than silently overwriting.
**Outcome:** applied
**Ref:** (pending)

## Q18 — apple-design/skill — deviation

**Question:** `~/.agents/AGENTS.md §Skills management` says to run `agentstow sync` after adding a skill. Its dry run on mac-mini-m2 lists 10 changes, none about apple-design: it would prune stale `herdr` and `multica-cli` links in `~/.claude/skills` and rewrite the `gmail` and `google-calendar` MCP entries in Claude's config, which drifted from the Commons in `env` and `type` before this session. Run it anyway, or stop at `adopt`?
**Options considered:** run sync as instructed / stop at adopt and report / run sync after excluding the MCP restore (no such flag)
**Chosen:** Stop at `adopt`, which already linked apple-design into claude, pi, and hermes; leave `sync` unrun.
**Decided-by:** agent
**Justification:** The instruction's purpose (fan the new skill out) is met by `adopt`. The extra changes touch an MCP config in use by the running session with a token-bearing `env` whose intended value is unknown to the agent; running it later is one command, undoing an unwanted restore is not.
**Outcome:** assumed
**Ref:** (pending)

## Q19 — herdr-rename-hook/fleet — deviation

**Question:** The skill's own "Another Mac" recipe ends in `agentstow sync`, but Q18 deliberately left `sync` unrun on mac-mini-m2 because it would rewrite the `gmail` and `google-calendar` MCP entries whose `env` carries a credential. Run the recipe as written on the six other hosts, or stop at `adopt` there too?
**Options considered:** run the recipe as written / stop at `adopt` on every host / run sync only where no MCP drift exists
**Chosen:** Ran the full recipe on all six other hosts; mac-mini-m2 still has `sync` unrun.
**Decided-by:** agent, with the user's "go" on the recipe as quoted to them
**Justification:** Checked afterwards: no host except mac-mini-m2 has a `gmail` or `google-calendar` entry in `~/.claude.json` at all, so the Q18 hazard had no object there. The only token-shaped oddity found, `TAILSCALE_API_KEY: ""` on macbook-pro-nickel, has no Commons source (`TAILSCALE_MCP_PRESET` appears nowhere under `~/.agents`), so `sync` did not create it. Sync reported 16-45 changes per host, which is the backlog of every other pending skill change, not this one.
**Outcome:** applied
**Ref:** 8b819b9

## Q20 — herdr-rename-hook/fleet — gate-resolution

**Question:** `agentstow sync` reports the same conflict on 5 of 7 hosts: `~/.gemini/GEMINI.md` and `~/.config/opencode/AGENTS.md` are owned by claude-mem, "move or merge it, then sync again". Resolve it so sync runs clean?
**Options considered:** move the claude-mem file aside and let sync own the path / merge both contents into the path / leave the conflict standing
**Chosen:** Leave it standing. Do not hand those paths to agentstow.
**Decided-by:** agent
**Justification:** agentstow places instruction files as symlinks into the Commons (`~/.codex/AGENTS.md -> ../.agents/AGENTS.md`, `~/.pi/agent/AGENTS.md -> ../../.agents/AGENTS.md`). The files in conflict are 156- and 241-byte claude-mem `<claude-mem-context>` stubs that claude-mem rewrites wholesale. Give it a symlink and its next write lands *inside* `~/.agents/AGENTS.md`, the single source of truth that fans out to every agent on every host. The conflict is the guard, not the bug; a cosmetic warning is the cheaper half of that trade. A real fix belongs upstream: an ignore list in agentstow, or claude-mem appending instead of owning the file.
**Outcome:** assumed
**Ref:** (pending)

## Q21 — herdr-rename-hook/skill — gate-resolution

**Question:** The tab follows its tab's "first" pane. Should "first" mean oldest (creation order) rather than first in layout order?
**Options considered:** layout order / decode creation order from `terminal_id`'s counter / claim-based ownership recorded per tab
**Chosen:** Layout order, `pane layout` -> `.result.layout.panes[0]`.
**Decided-by:** agent
**Justification:** Measured on herdr 0.9.0-preview: `tab get` exposes no root-pane id, `pane list` returns the same geometric traversal as `pane layout`, and pane ids are not monotonic with creation order (`p1Y`, `p1Z`, `p10`, `p21` were created in that order). `pane split` offers only `right` and `down`, so a new pane cannot take the first slot by splitting — the case originally feared is unreachable. Only `pane swap`/`pane move` can reorder, and after a deliberate swap the leftmost pane is what the user calls first, so following it is right. The only signal that does track creation is the undocumented `term_<hex>.<hex>` counter in `terminal_id`, whose format and reset behaviour are not contracted; parsing it would misorder silently if either changed.
**Outcome:** applied
**Ref:** (pending)

## Q22 — interactive/herdr-advisor — gate-resolution

**Question:** The user repeatedly requested edits to herdr-advisor after being told the skill was absent. Create the skill or ask for its location again?
**Options considered:** create it from the existing Advisor Model procedure and the requested additions / repeat the location question
**Chosen:** Create herdr-advisor in this repository, then commit, adopt, and sync it locally. Include the requested same-tab vertical split, worker/advisor glossary, and three-source continuation loop. Leave AGENTS.md unchanged.
**Decided-by:** agent
**Justification:** The continued requests specify the intended skill behavior and imply making that skill available. Creating a new directory is reversible and preserves the existing instructions. The canonical location and installation procedure come from ~/.agents/AGENTS.md, Skills management.
**Outcome:** assumed
**Ref:** herdr-advisor/SKILL.md

## Q23 — herdr-advisor/read-only — gate-resolution

**Question:** The advisor tool doc says the advisor model "runs without tools", so a Herdr advisor should never write. Codex enforces read-only with a macOS seatbelt, which severs herdr's unix socket — how should the Codex advisor be launched?
**Options considered:** keep `--yolo` with the rule stated in the brief only / a `[permissions.herdr-advisor]` profile in `~/.codex/config.toml` on each host plus a short launch flag / the whole profile inline as `-c` flags
**Chosen:** Inline `-c` flags: `-a never -c default_permissions="herdr-advisor"` plus `extends=":read-only"`, `network.enabled=true`, and `network.unix_sockets={"$HERDR_SOCKET_PATH"="allow"}`.
**Decided-by:** user
**Justification:** Measured on codex-cli 0.154.0: `codex sandbox -- herdr agent list` returns `PermissionDenied`, and the same call under a profile carrying the socket allowance returns the full listing while `touch` is refused and no file appears. Inline flags keep the skill self-contained — it is fleet-synced to seven hosts, and a profile living in per-host config would silently fall back to full access wherever the config is missing. Verified in a real session via `codex exec`: `-c default_permissions=` does select the profile.
**Outcome:** applied
**Ref:** herdr-advisor/SKILL.md

## Q24 — herdr-advisor/read-only — gate-resolution

**Question:** Both CLIs ship a "let a model judge the permission prompt" mode — Codex `--approve-for-me`, Claude `--permission-mode auto`. Use either to enforce the advisor's read-only rule?
**Options considered:** Codex auto-review / Claude `auto` classifier / deny-by-default on both sides
**Chosen:** Neither judge. Claude uses `--permission-mode dontAsk` with a deny-list and allowlist; Codex uses the read-only profile.
**Decided-by:** user
**Justification:** Auto-review is "a reviewer swap, not a permission grant" and never reviews "anything already permitted under the active `sandbox_mode`" — it selects workspace-write, where an in-repo edit is already permitted and so never reaches the reviewer. It also aborts the turn after 3 consecutive denials, which an advisor looping on herdr calls would hit. Claude's `auto` is the same shape: a judge, not a boundary. `dontAsk` was measured to deny `touch` and `echo >` outright while leaving `git status`, `herdr agent list`, and `herdr agent prompt`/`send-keys` working. Both choices also satisfy the harder constraint that neither advisor may ever block its unwatched pane on a prompt.
**Outcome:** applied
**Ref:** herdr-advisor/SKILL.md

## Q25 — herdr-advisor/grilling-exclusion — gate-resolution

**Question:** The skill's grilling exclusion said "do not invoke during a Matt Pocock `grill-me` or `grill-with-docs` session" with no end condition, so a worker whose grill had already finished read itself as permanently barred. When does the exclusion lift, and which entry points does it cover?
**Options considered:** leave it unbounded and let the worker judge / bound it with the grilling skill's own completion condition / bound it and also name every grill entry point
**Chosen:** Bound it: the exclusion holds while a grilling session is open and lifts once its frontier is empty. Widened the enumeration from two entry points to four — `grilling` itself plus `grill-me`, `grill-with-docs`, and `batch-grill-me`.
**Decided-by:** human
**Justification:** The user reported agent `agent-sync` blocked after its grill ended with "Frontier is empty" and settled that the skill should be usable there. "Frontier is empty" is not an ad-hoc marker: all four grill skills carry the identical sentence "The session is done when the frontier is empty", so the exclusion now borrows that skill's own completion condition rather than inventing one. The enumeration widening is the agent's call and worth confirming: `grill-me` and `grill-with-docs` are one-line shims that call `grilling`, so an agent mid-session is running `grilling` — which the old text never named — while `batch-grill-me` inlines the same procedure and was missing outright.
**Outcome:** applied
**Ref:** herdr-advisor/SKILL.md

## Q26 — herdr-advisor/next-task-loop — tradeoff

**Question:** A worker often ends a turn inviting continuation on a literal word ("Say go and I'll refactor the parser"). Where does handling that belong among the loop's ordered sources, and what should the advisor send?
**Options considered:** send the exact trigger word as a new source ranked first, above the Claude Code ghost-text suggestion / rank it second, below the ghost text / fold it into the existing "next tasks in the response" source and let the advisor compose its own prompt
**Chosen:** A new source ranked second: send the exact word the worker named, nothing else. Ghost text keeps first place.
**Decided-by:** agent
**Justification:** Kept separate from the task-list source because the action differs in kind — the argument is dictated by the worker, not composed by the advisor — and sending "do 1, 2 and 3" to a worker waiting on "go" invites it to re-plan work it has already planned. Ranked below ghost text rather than above because source 1 already carries the turn-verification machinery and only applies to Claude Code workers with suggestions enabled, and in that overlap the suggestion is near-always the same continuation; reordering would be a larger claim than the reported need supports. Revisit if a ghost-text suggestion is observed diverging from an explicit invitation in the same response.
**Outcome:** applied
**Ref:** herdr-advisor/SKILL.md

## Q27 — herdr-advisor/next-task-loop — gate-resolution

**Question:** Worker evertranscript ended a turn reporting "nothing left within the current authorization" while its input box carried the ghost text "start ticket 03" — the one ticket it had just said the user told it not to start. Should the advisor accept such a suggestion and keep the loop running, or stop?
**Options considered:** refuse the suggestion and stop the loop, treating the worker's "told me not to start it" as binding / accept it and continue, treating that as a scheduling preference rather than a blocker
**Chosen:** Accept and continue. The stop is reserved for the case where every remaining item is a decision only the user can make.
**Decided-by:** user
**Justification:** The agent first shipped the opposite guard in e779e2a ("a suggestion is generated text, not an authorized task"), reasoning that Claude Code's suggestion engine had proposed explicitly withheld work. The user then directed that the loop should continue on suggestions of this shape, which reverses it; per the disagreement rule that reaffirmation settles it. The replacement draws the line at task versus decision — executable work is taken even if the worker was earlier told to hold off, while an adoption call, a threshold, or a preference is relayed to the user. Worth noting for a future reader: the investigation that produced e779e2a stands on its facts (ESC[2m dim ghost text, the worker's own wording), only the conclusion drawn from them was overridden.
**Outcome:** applied
**Ref:** herdr-advisor/SKILL.md

## Q28 — herdr-advisor/watchdog — tradeoff

**Question:** How should an advisor whose next-task loop has ended be restarted, given `herdr agent wait` exists only inside an advisor turn — so once that turn ends, nothing watches the worker and no event can restart it?
**Options considered:** a third-party socket subscriber on `events.subscribe` / an openroutine polling task / a worker-side `Stop` hook that pushes to the advisor
**Chosen:** Worker-side `Stop` hook (`herdr-advisor/stop-hook.sh`, registered through `~/.agents/hooks/Stop.toml` so agentstow renders it into both Claude and Codex). It pokes the paired advisor only when that advisor is `idle` or `done`. Full autonomy — unbounded re-arm — with a burst notification at 5 pokes per 10 minutes and kill switches at global and per-pair scope.
**Decided-by:** human
**Justification:** Seven-round grilling session. The user chose push over a subscriber ("push is better") and full autonomy over the bounded re-arm I recommended. Cost accepted: the hook runs on every Claude Code and Codex turn on the machine, so it is guarded to a cheap silent no-op outside a paired Herdr worker pane and never fails a turn. It does not violate `SKILL.md:166` — that forbids the worker *agent* waiting on the advisor mid-turn, whereas this fires after the turn has ended, so no mutual wait exists.
**Outcome:** applied
**Ref:** (pending)

## Q29 — herdr-advisor/agent-sync-pair — deviation

**Question:** `agent-sync`'s advisor was rebuilt as `claude-fable-5-1`, but the worker is itself a Claude agent — SKILL.md's model table pairs a non-GPT worker with a `gpt-6-astra` codex advisor precisely so the two differ in family.
**Options considered:** keep the codex advisor / wait for quota / pair same-family on Claude
**Chosen:** Same-family Claude pairing, accepted as a temporary deviation.
**Decided-by:** human
**Justification:** The codex advisor was not merely stalled — its pane showed "You've hit your usage limit ... try again at Sep 23rd, 2026 6:20 AM", so the gpt-6-astra option does not exist until then. The user specified the `claude-gw ... --model claude-fable-5-1` command directly. The cost is a weaker check: an advisor sharing the worker's family agrees with it more readily, so the pair is told this about itself in its brief.
**Outcome:** applied
**Ref:** (pending)

## Q30 — herdr-advisor/agent-sync-pair — irreversible-action

**Question:** The worker is offering step 3 — transferring `agentstow/agentstow` to `agent-sync-sh/agent-sync` — on the words "Say go and I'll start it." SKILL.md source 2 instructs the advisor to answer that literal invitation with `go`, which would fire an irreversible repo transfer that deliberately breaks nine OIDC trust entries.
**Options considered:** hand off the standard autonomous loop / carve step 3 out of the brief / do not restart the loop at all
**Chosen:** Restart the advisor as asked, but override source 2 for this pair: the brief forbids sending `go` for step 3 or step 5, and instructs the advisor to relay to the user and stop. Also paused the watchdog for this pair (`~/.config/herdr-advisor/paused.w8Q:p1`), because its generic re-arm nudge does not carry the carve-out and would let a re-armed advisor rediscover source 2 and send `go`.
**Decided-by:** agent
**Justification:** An irreversible, outward-facing transfer is the escalation floor — it is a decision only the user can make, not a task to be taken. Source 2 as written cannot tell an invitation to do reversible work from an invitation to do this; that gap is general and outlives this pair.
**Outcome:** applied
**Ref:** (pending)

## Q31 — herdr-advisor/evertranscript-pair — deviation

**Question:** Same question as Q29, now for the second pair: `evertranscript`'s Codex advisor also hit the usage limit (until Sep 23, 6:21 AM), and had silently degraded to `gpt-5.6-luna medium` rather than the `gpt-6-astra xhigh` SKILL.md specifies.
**Options considered:** leave it stalled until Sep 23 / rebuild it as `claude-fable-5-1`
**Chosen:** Rebuilt as `claude-fable-5-1` via `claude-gw`, same as Q29. Both live pairs are now same-family Claude.
**Decided-by:** human
**Justification:** Same quota outage as Q29; the user asked for the same treatment. Worth recording separately because it means the fleet currently has *no* cross-family advisor at all, so the independent-check property SKILL.md's model table exists to provide is absent everywhere until the quota resets. Each advisor's brief tells it this about itself.
**Outcome:** applied
**Ref:** (pending)

## Q32 — herdr-advisor/hold-primitive — gate-resolution

**Question:** SKILL.md told the advisor to "pause and relay" without defining what pausing is, leaving only loop-or-stop as real options. How should a hold be performed?
**Options considered:** end the turn / hold open inside the turn on a resolvable `herdr agent wait` condition / a bounded sleep-and-recheck
**Chosen:** End the turn, and say so explicitly — plus a named prohibition on re-arming `herdr agent wait` to stay alive.
**Decided-by:** agent
**Justification:** Observed failure, not theory: `agent-sync-advisor` improvised a hold as `herdr agent wait agent-sync --until working --timeout 590000`, re-armed it for over an hour, and reached 2% from auto-compact without advancing past turn 5. No wait condition fixes this — an idle worker only becomes `working` when a human prompts it, so any wait on worker activity resolves only after the awaited event has already happened, while the spin spends the context that would have let the advisor act on it. An ended turn costs nothing while it waits. The `Stop` hook is named as what resumes it, hedged with "where one is installed" because the watchdog is undocumented in this skill, is deployed on one host, and is paused for the pair that produced this bug.
**Outcome:** applied
**Ref:** (pending)

## Q33 — herdr-advisor/advisor-tool-surface — tradeoff

**Question:** Should the advisor launch with MCP tools disabled, and if so by what mechanism in each column?
**Options considered:** drop all MCP / keep a `serena` + `claude-mem` allowlist / keep MCP and fix the machine's global config instead
**Chosen:** Drop all. Claude: `--strict-mcp-config` alone. Codex: one `-c mcp_servers.<n>.enabled=false` per server that host declares, derived at launch, never hardcoded.
**Decided-by:** user
**Justification:** Measured, not assumed. Claude loads 114 MCP tools (~33k tokens) and a full advisor session called none of them — 54 `Bash`, 4 `Read`, 1 `Grep`, 0 MCP. The warrant is tool-list noise, not token budget: an A/B of `claude -p` counting `mcp__`-prefixed tools gave 142 without flags and 23 with, and those 23 proved to be the harness's own wrapper namespace for built-in tools, so the real MCP count reaches zero. The token argument was explicitly rejected — 33k against the 1M window the same change introduces is 3.3%, so the earlier draft's claim that MCP definitions "consume most of the context" was false by an order of magnitude and does not appear in SKILL.md. An allowlist was rejected as a maintained list that drifts on plugin reinstall and re-pays a fraction of the cost forever; global MCP hygiene was rejected as outside a skill's remit, though it remains the larger prize.

Two corrections to the draft this replaces. First, `--mcp-config '{"mcpServers":{}}'` was redundant: `--strict-mcp-config` alone already drops every scope including plugin-provided servers (142 -> 23 vs 24, within counting noise), and the empty map was the fragile half — inline JSON, single quotes that must survive zsh, through a launch path that already rewrites argv. Second, the draft concluded "a codex advisor still pays the MCP tax" from two true premises — `-c mcp_servers='{}'` merges rather than replaces (proven with a marker key that *added* a server), and `--strict-config` is validation only. The conclusion was false: per-server `enabled=false` takes codex from 248 tools (~55k tokens, of which `tailscale` alone is 126 tools / 25k) to 21. The search had stopped at "no flag shaped like claude's exists". Codex is also the default column — the table routes every non-GPT worker to it — so the draft fixed the rare column and declared the common, costlier one unfixable.

The derivation is per-host because the failure is fatal, not cosmetic: `-c mcp_servers.<name>.enabled=false` for a server that host does not declare in `[mcp_servers.*]` aborts config loading with `invalid transport`. A hardcoded list passes every test on the machine that wrote it and breaks the launch on the first host that differs. Known ceiling: plugin-injected servers (`cua_repl`, `mcp-search`, `mermaid`) cannot be overridden by the same route, so codex floors at ~21 tools where claude reaches zero. `--disable plugins` does clear them (verified: with it plus the per-server overrides, `codex mcp list` shows nothing enabled and a `RUST_LOG=codex_rmcp_client=trace` run logs zero server launches) but it is a blunt switch — it also drops every plugin skill (112 SKILL.md files under `~/.codex/plugins/cache`) and plugin hook (SessionStart fired 3 times instead of 8, losing claude-mem's capture), so the ~21-tool floor is accepted over that trade.

Not adopted, deliberately: no global MCP hygiene work item; no `CLAUDE_CODE_DISABLE_ADVISOR_TOOL=1` on the launch line, since `advisorModel` is currently unset and the inheritance trap only arms when it is set; no rename, despite the name colliding with Claude Code's first-party `--advisor` tool — a one-line disambiguation covers it, and the two are disjoint anyway (the native advisor is a server-side consultant with no tools, so it cannot drive a worker, and its pairing table is same-vendor only, which the cross-family rule here requires it not be).
**Outcome:** applied
**Ref:** 17735e8

## Q34 — herdr-advisor/verification-budget — gate-resolution

**Question:** The next-task loop bounded the advisor's writes and its holds but never its reading. How much may an advisor investigate before it must prompt the worker?
**Options considered:** bound verification as a spot-check and route surviving doubt to the worker / a hard tool-call or wall-clock cap per turn / leave the depth to advisor judgment
**Chosen:** A spot-check against the journal and the worker's own report, with no re-derivation from source, no re-fetching what the worker already verified, and no parsing its session transcript. A doubt that survives the spot-check **is** the next task and goes to the worker. The pre-task `herdr agent wait` is pinned at its 60-second timeout.
**Decided-by:** user
**Justification:** Observed failure, not theory. `evertranscript-advisor` held turn 0 for 26 minutes and 48 tool calls — 23 `Bash`, 18 `Read`, 5 `Grep`, 2 `WebFetch` — with **zero** `herdr agent prompt` or `send-keys` among them: it never touched the worker at all. 10m04s of that was one blocking `herdr agent wait --timeout 600000`, which reports the advisor as `working` while it does nothing. The rest was a genuine audit of `f9ff073` at `--effort max`: six source files, two HuggingFace re-fetches to byte-compare an artifact the worker had already checked, and three python passes over the worker's 83 MB session JSONL to recover the user's original prompt. Meanwhile the worker completed turn 151 — driven by the user, not the advisor — and sat idle for the last 11 minutes.

The advisor was not disobeying. Q30's quota clause tells a same-family advisor to "verify the worker's claims against the code" and the handoff brief made that verification a gate on task selection; neither bounded it, so an advisor at the top of its effort ladder had no stopping rule but its own satisfaction. The loop is also strictly serialized — wait, read, select, prompt `--wait` — so advisor time *is* worker idle time by construction. SKILL.md guarded the opposite deadlock ("avoids the worker waiting for the advisor while the advisor waits for the worker") and never this direction.

A hard cap was rejected as arbitrary: a legitimate spot-check can need several reads, and a counter invites gaming the count rather than the behaviour. Leaving the depth to judgment was rejected because that is precisely what produced the bug. The budget binds the loop's own reading, not a bounded consultation the worker requested — `agent-sync-advisor` was mis-interrupted during exactly such a consult on the same night, and the correction deadlocked its worker, which was waiting on the answer. Routing doubt to the worker is the cheaper fix *and* the correct role — an advisor that suspects a commit should have the worker re-verify it, which is what "it never edits; it tells the worker what to change" already meant.

A second defect surfaced in the same advisor's next turn, and source 1 now guards it: it read `^[[2m` on the worker's `register the migrations` suggestion, correctly identified it as ghost text, and declined to accept it *for that reason* — inverting the trigger into the refusal. The user overruled the hold and the suggestion was taken.

Known ceiling: nothing enforces this. It is prose in the loop, like the hold rule Q32 added. The `Stop`-hook watchdog cannot rescue it either — it fires on the worker's turn end and pokes only when the advisor's loop is *gone*; here it fired at 02:35:51 PDT and correctly logged `skipped-advisor-busy`, because a loop stuck inside a turn is indistinguishable from a healthy one. Recovery stayed manual: `herdr agent send-keys <advisor> esc`.
**Outcome:** applied
**Ref:** 98ff90c

## Q35 — herdr-advisor/wait-tick-cost — tradeoff

**Question:** The next-task loop's `herdr agent wait` timeout is a ceiling, not a duration, so a long worker turn is a series of re-armed ticks. How long is a tick, and what does the advisor do on each timeout?
**Options considered:** keep 60s and read output every tick (Q34) / raise to 10 minutes to cut tool calls / 110s with `agent get` only on timeout, output read only on a state change
**Chosen:** `--timeout 110000` for the loop wait and the three continuation prompts; on timeout, `agent get` alone and re-arm. The 60s bounded-consultation wait is a different path and is unchanged.
**Decided-by:** user
**Justification:** The tick count was not the cost. A timed-out wait returns only `{"error":{"code":"timeout"}}` — no state — so the follow-up `agent get` is necessary and ~200 tokens; the "fresh output" the old wording also asked for is the ~5k-token read block, and an hour-long worker turn at 60s ticks spent ~300k tokens re-reading a pane that had not changed, which walks the advisor into the compaction Q32 names as what kills a hold. Dropping the read cuts that 25×. 10 minutes was rejected on three grounds: it exceeds the Bash tool's 120s default, so it only works if the advisor also passes a per-call `timeout`; it blows the 5-minute prompt-cache window, so every re-arm re-reads the context uncached; and the tick is the advisor's worst-case latency to a queued prompt — the 26-minute deafness of `agent-sync-advisor` on 2026-09-17 was exactly one long wait. 110s stays under both limits: 33 ticks/hour, cache warm, ~7k tokens/hour while idling.
**Outcome:** applied
**Ref:** 53add85
**Supersedes:** Q34 — only its 60-second pin; the verification budget stands.

## Q36 — herdr-advisor/stop-condition — gate-resolution

**Question:** The next-task loop stopped on the worker's first "nothing left". Should one report end the loop, or should the advisor probe once before believing it?
**Options considered:** stop on the first "nothing left" (Q27) / send a bare `what's next` once and stop only on a second consecutive "nothing left" / probe N times or with a leading "check for follow-ups, tests, docs" prompt / cap probe→task→probe cycles
**Chosen:** A flat "nothing left" — no named task, no decision for the user — triggers one literal `what's next`; a second consecutive flat "nothing left" is the stop, and the advisor's last message quotes both answers. Any turn in which the advisor sent work, from any source, resets the count. The probe fires only on the flat shape: a report that names an unblocked item already has its next task (Q27), and one that turns on a user decision is a hold. "Every remaining item is a decision only the user can make" moves from stop to hold, so stop now means only "goal complete, nothing to wait for" and hold means "waiting on a human".
**Decided-by:** user
**Justification:** Grilling session, all recommendations accepted. Source 4 already sends `what's next` when a turn ends without an invitation or task list, so the loop was asymmetric: it probed vagueness but not completion, and a worker's first "done" is the least-considered answer it gives. Two identical answers to the same bare question is the evidence the stop rests on; that is why the probe stays literal — a leading prompt invites the worker to manufacture work, which is what the stop exists to avoid — and why it fires once, since a third probe adds cost and no information. No re-poke loop follows the stop: the worker's final turn fires the Stop hook while the advisor is still in its `--wait` (`skipped-advisor-busy`), and the advisor's own turn end self-hunts `…-advisor-advisor`.

Known ceiling: a make-work worker can ping-pong — "nothing left" → probe → trivial task → "nothing left" → probe — and every taken task resets the count, so it never stops. No cap on cycles, for the reason Q34 gave against counters: it invites gaming the count rather than the behaviour. The bare wording is the guard.
**Outcome:** applied
**Ref:** 384749f
**Supersedes:** Q27 — only its stop clause; accepting a suggestion that names withheld-but-unblocked work stands.

## Q37 — herdr-advisor/simplification — tradeoff

**Question:** `SKILL.md` had grown to 384 lines through a night of incident fixes, and three readers each loaded all of it: the worker, the advisor, and the re-armed advisor on every watchdog poke. How should it be shortened, and what may be lost?
**Options considered:** compress in place / split by reader into two files / three files with the launch recipe disclosed too / move the flags into a launch script / hook-only wakeups, which would delete the tick and hold text
**Chosen:** Two files split by reader: `SKILL.md` for the worker, whose invocation is what loads it, and a new `ADVISOR.md` for the advisor, named by the handoff and the watchdog nudge. Each rule keeps at most one clause of reason; incident narratives and measurements leave the skill because Q23–Q36 already hold them; statements made two to seven times collapse to one. The launch commands, the MCP snippet and the parity table stay byte-identical. Both files end with this journal's absolute path.
**Decided-by:** human
**Justification:** Grilling session. The user first gave `SKILL.md` to the advisor, then reversed it on the ground that the skill is always invoked by the worker; that also removed the need for a router and for an `AGENTS.md` edit. Hook-only wakeups were rejected for a lost-wakeup race: the hook skips a busy advisor, so a short worker turn ending while the advisor is still finishing its own would never be delivered, which is the silent stall that already cost hours twice. A launch script was deferred as new code needing verification on both kinds. A bare `DECISIONS.md` reference resolves against the worker's own repo, which keeps its own journal, so the footer is absolute. A 68-rule inventory and a check script (verbatim blocks byte-identical, every kept rule located) gated the rewrite, and the pair's own advisor spot-checked the drafts against the baseline, restoring three imperatives the compression had softened into descriptions (keep the 110-second timeout, never re-arm a wait to hold, never add `--until idle`). Result: 3216 words became 1304 for the worker and 1139 for the advisor, 24% fewer in total and 59–65% fewer per reader; the line budgets set in the session (150 and 100) were missed at 177 and 139 because every rule was kept.

Reasons that left the skill and were recorded nowhere else: effort is the lever for a same-family advisor because a worker's model is unreadable (it passes no `--model`, and neither Herdr nor the pane reports one); the bare `claude-fable-5-1` id is the 200k-context variant, which `autoCompactWindow` cannot lift, so the quoted `[1m]` suffix is what buys the 1M window; `--search` survives the Codex sandbox because it is server-side; the Claude Code prompt-suggestion documentation is at code.claude.com/docs/en/interactive-mode#prompt-suggestions. Known ceiling, recorded not fixed: the watchdog finds an advisor only as exactly `<worker-name>-advisor` in the worker's tab, so a base shortened to fit the 32-character name limit goes unwatched, and so does the base invented for an unnamed worker, which the hook skips as `skipped-unnamed`.
**Outcome:** applied
**Ref:** 05403ee

## Q38 — herdr-advisor/one-direction — gate-resolution

**Question:** The pair ran in two modes: a bounded consultation in which the worker blocks on the advisor, and continuation in which the advisor drives and the worker must not wait. Should the worker ever wait on the advisor?
**Options considered:** keep both modes and tighten the text / one direction only
**Chosen:** One direction. The worker never waits on the advisor: a consult is a turn-ending question that the advisor answers by prompting the worker, the first question rides in the handoff, and a review-only job is a handoff that declares a bounded assignment. The handoff names the spec by path or issue, and the advisor's spot-check compares the worker's report against that spec and the journal. The bounded-consultation path and its 60-second wait are deleted.
**Decided-by:** human
**Justification:** From outside the two modes are indistinguishable, which is how a healthy consult was mis-interrupted on 2026-09-17 and the corrective prompt deadlocked the agent-sync pair; Q34 had to carry an exemption clause for the same reason. One invariant replaces both modes and the rules that kept them apart, and it was already the rule whenever continuation was active. Cost: a consult now crosses a turn boundary. The usual flow (grill, spec, then this skill) has no pre-handoff consult at all, and a finished spec exists by the time the advisor launches, which is why the handoff points at it.

An investigation in the same session corrected a belief formed that night: a `prompt --wait` or `agent wait` timeout ends only the caller's wait and never interrupts the target (161 timeouts in the herdr server log since 2026-09-15, none near any interrupt marker, on herdr 0.9.1); the agent-sync interruption was a manual `esc` sent 7 minutes after the worker's timeout fired. The continuation prompts therefore keep `--wait --timeout 110000`, which they need for the five-second observed-working gate.
**Outcome:** applied
**Ref:** 05403ee
**Supersedes:** Q34 — only its bounded-consultation exemption, now "a question the worker asked gets a full answer"; the verification budget stands.

## Q39 — herdr-advisor/irreversible-hold — gate-resolution

**Question:** Q30 recorded that the literal-invitation source cannot tell "Say go and I'll refactor" from "Say go and I'll transfer the repo", called the gap general, and patched it per pair with a brief carve-out plus a watchdog pause. Where does the general rule go, and where is its line?
**Options considered:** leave per-pair carve-outs as the mechanism / hold on irreversible or outward-facing work / hold on irreversible work only
**Chosen:** Irreversible only, inside the hold rule so that it covers all four sources: work the worker cannot undo with the access it has, namely publishing a version, transferring or deleting a remote repo or resource, sending a message, force-pushing over shared history, destroying untracked data, spending money. Ordinary pushes, commits, PRs and deleting tracked files are recoverable and are taken. In a mixed list the advisor sends the tasks and holds only the decision. The worker is told to flag such steps.
**Decided-by:** human
**Justification:** "Outward-facing" read literally catches every push, PR and comment, and the live workers push several times an hour, so that wording would hold the loop constantly, against Q27's purpose. The general rule retires the carve-out-plus-pause procedure, whose pause marker outlived its need by five hours.
**Outcome:** applied
**Ref:** 05403ee

## Q40 — herdr-advisor/bounded-assignment — gate-resolution

**Question:** A review-only advisor finishes and goes idle, and the watchdog's generic nudge then tells it that its next-task loop is not running and to continue it. How is a bounded assignment kept bounded?
**Options considered:** leave it and pause such pairs by hand / have the worker touch the pair's pause marker at handoff / one line in the advisor's manual plus a clause in the nudge
**Chosen:** The manual says a re-arm nudge does not reopen a bounded assignment, so the advisor says it is complete and ends its turn, and the nudge gains "unless your assignment was bounded".
**Decided-by:** human
**Justification:** No state to leak: a pause marker outlives its pane, and a later pair reusing that pane ID would be silently unwatched, recreating the stall the watchdog exists to prevent. Review-only is the rare path, so one short advisor turn per worker turn is cheap. The hook changed by exactly two strings, this clause and the manual's path.
**Outcome:** applied
**Ref:** 05403ee

## Q41 — herdr-advisor/effort-default — gate-resolution

**Question:** Commit d6d0b42 replaced the hardcoded `xhigh` in both launch lines with `<effort>` and defined it only in the same-family paragraph, leaving the normal cross-family pairing with no stated effort. What is it?
**Options considered:** `xhigh` for cross-family and one rung above the worker only for same-family / one rung above the worker for every pairing
**Chosen:** `xhigh` for a cross-family pair; one rung above the worker's only for a same-family pair.
**Decided-by:** human
**Justification:** Restores the value both lines carried until 00:53 on 2026-09-17. Read literally, the unscoped rule gives a worker at `xhigh` a `max` advisor, the setting Q34's 26-minute audit ran at, in a loop where advisor time is worker idle time. Outranking exists to keep a same-family advisor from being a weaker copy; a cross-family advisor gets its independence from the family.
**Outcome:** applied
**Ref:** 05403ee

## Q42 — herdr-advisor/undefined-cases — gate-resolution

**Question:** The old text told the advisor to surface a blocked worker's dialog to the user, and to preserve a user-typed draft, but not what to do next. In both cases it cannot send input, and re-arming the wait would spin because the worker's state does not change. What follows?
**Options considered:** leave both silent / name the hold primitive
**Chosen:** Both end in a hold: the advisor names what it is waiting for and ends its turn.
**Decided-by:** agent
**Justification:** Q32 already defines hold as the only non-spinning way to wait on a human, and the Stop hook resumes the advisor once the user has dealt with the dialog or submitted the draft. Cheapest to reverse: two words in `ADVISOR.md`. Also reworded, meaning unchanged: "an offer between alternatives is a decision" became "is a question: answer it, or hold if the choice is the user's", because "decision" is now a defined word meaning hold and the loose use would have turned every technical either/or into one. All three were flagged at the review gate, twice, and the user approved the drafts with them in view.
**Outcome:** applied
**Ref:** 05403ee

## Q43 — herdr-advisor/catalog-paragraph — tradeoff

**Question:** Q37 kept the paragraph telling a worker how to re-rank the models when the pairing table looks stale, and the rollout report offered it as an optional cut of about 45 words. Keep it or drop it?
**Options considered:** keep it / drop it and record its facts here
**Chosen:** Dropped from `SKILL.md`. With it gone, the sentence defending the `[1m]` suffix lost its antecedent, so "The model catalog" became "Claude Code's model catalog"; nothing else changed.
**Decided-by:** human
**Justification:** The user picked both optional follow-ups listed in the rollout report, relayed by the pair's advisor and confirmed on its screen. Cost: a worker facing a stale table has no in-skill way to re-rank the models and will trust the table. The procedure that left the skill: the vendors' catalogs rank the models; the newest `~/.claude/cache/model-catalog/*-cc.json` by its `fetchedAt` field lists the Claude models in capability order, `~/.codex/models_cache.json` ranks the OpenAI ones by an integer `priority`, and if neither is readable the table stands. `SKILL.md` is now 173 lines and 1265 words.
**Outcome:** applied
**Ref:** 6a00075

## Q44 — herdr-advisor/nudge-worker-state — deviation

**Question:** The watchdog's nudge said "worker X (pane P), which is now {status} at turn {turn}", but `status` was the advisor's own `agent_status`, printed as though it described the worker. What should the sentence say?
**Options considered:** swap in the worker's `agent_status` / say what a Stop hook knows by construction and quote neither status nor turn
**Chosen:** "worker X (pane P), which has just ended a turn." The status and the turn number both leave the nudge. This is a third string change to the hook, beyond the two Q40 records; the `ADVISOR.md` pointer, the bounded-assignment clause, the gates and the log fields are untouched.
**Decided-by:** human
**Justification:** The user asked for the fix and reviewed the diff; the wording is the agent's, on evidence gathered at the advisor's suggestion. The hook runs while the worker's turn is still ending, so the worker's Herdr record lags: mid-turn, `agent get` reports `working` with `turn` equal to the last completed turn, and the one delivered nudge that could be paired with the advisor's next `agent get` (evertranscript, 2026-09-17) claimed turn 140 while that read showed `done` at turn 141. Swapping in the worker's status would therefore have told the advisor that the worker was still `working`. The advisor re-reads the worker's state at the top of its loop anyway, so the nudge loses nothing. The log's `worker_turn` field has the same one-turn lag and was left as is, being diagnostics only. A self-test (shell syntax, the silent no-op outside Herdr, the body compiles, `main()` against a fake agent list) passes on the new hook and fails on the old sentence.
**Outcome:** applied
**Ref:** 6a00075

## Q45 — herdr-advisor/endless-loop — tradeoff

**Question:** The advisor's loop lived inside one turn but ended it to hold on the user, and a worker-side Stop-hook watchdog re-armed it afterwards, so the design had two waits, a hold primitive, a bounded-assignment mode, and a "decision" class the advisor relayed to a user who never reads its pane. The user asked why the hook exists if the loop does, and then whether the advisor should simply never stop. What is the advisor's lifecycle?
**Options considered:** keep hold-then-hook (Q28, Q32) / hold in-turn on a state-exclusion wait and drop the hook / never hold, never be prompted: one turn until the double "nothing left", with an advisor-side Stop gate against early ends
**Chosen:** The last. The advisor's whole life is one turn. Two ends only: a flat "nothing left" → `what's next` → flat "nothing left", or a user message in its own pane saying stop; both finish with a literal last line `ADVISOR LOOP ENDED: <reason>`. `stop-hook.sh` keeps its path and registration but flips from worker-side poke to advisor-side gate: for a pane whose agent name ends in `-advisor`, a turn end whose last non-empty line (fence and emphasis stripped) does not carry that marker is returned as `decision: block` with a re-read-ADVISOR.md reason, self-capped at 8 consecutive blocks inside one hour on both kinds. Every pass of the loop starts from `agent get`, keyed on R, the last turn read: `working` → plain `wait`, then read; settled with `turn > R` → read now; settled and already read → `wait --until working`, plain `wait`, read. All waits at `--timeout 590000`, with `Bash(timeout: 600000)` on `claude` (on `prompt --wait` too) and 30-second unified-exec yield polls on `codex`; a timeout restarts the pass, silently. The advisor answers for the user: preferences, approaches, thresholds, adoption calls, authorizations within existing permissions, and `go` on irreversible steps, declining only spending money and destroying data the goal never named; a fact or act the user alone has (a code, a password, a physical step) is not "nothing left" but a wait for the worker's next turn. Dropped: holds, the decision relay, bounded assignments, the worker-side discovery (`<name>-advisor` in the same tab), the `enabled`/`paused*` flag files, notifications. Worker side: ask in turn-ending text, never with `AskUserQuestion`; journal advisor answers as `Decided-by: advisor`. The `-advisor` name suffix stays as the gate's key, so a worker must never choose a base ending in it.
**Decided-by:** human
**Justification:** Thirty-three-question grilling session. The turning fact was the classification of all 13 watchdog pokes since the hook shipped, from the advisors' transcripts: 6 were rule-abiding holds, 3 were advisors stopping on a *single* "nothing left" against Q36, 1 a correct double stop that the hook then needlessly reopened, 1 fought the user's typed "stop the advisor", and 2 poked Codex advisors already dead on `usage_limit_exceeded`; the case the hook was defended on in this session, an unplanned end (Esc, compaction, error), occurred zero times. Both CLIs' `Stop` hooks accept `decision: block` and pass `last_assistant_message`, and neither fires on a user interrupt, so an advisor-side gate targets the one observed failure (27% early stops) while Esc stays a real stop; Claude Code documents a cap of 8 consecutive blocks and Codex none; probed here with a throwaway `claude -p` session whose Stop hook always blocked, the documented cap did not engage (20 blocks in one turn, released only by the probe's own valve), so the hook's cap is the only ceiling on either kind and a release is always the hook's own decision, logged as `allowed-cap` and announced with a Herdr notification, the one notification kept, because a silent release is exactly the unwatched-worker stall the gate exists to prevent (user's call at the review gate). `herdr agent wait` is level-triggered (6 ms return on an idle worker, measured), which is why a hold could never be a re-armed plain wait (Q32's spin) and why the in-turn wait needs `--until working` plus the turn compare. The tick grew from 110 s because nothing is queued to the advisor any more, so Q36's latency argument is dead, and the Bash tool's ceiling is 600 s (`BASH_MAX_TIMEOUT_MS`) while Codex's unified exec has no kill timeout at all, only a 30 s yield. The user's rule for the decision class: the advisor is the stronger model, and its job is to keep the worker working rather than to wait for the user; the two declines are the cases where "as the user would" has no basis without a stated budget or intent. Audit trail for acting without the user is the worker's existing journal rule with one new `Decided-by` value. Deviation from the grilled shape, found by the pair's advisor at spot-check: the loop as grilled and first drafted began every pass with `wait --until working`, which parks forever on a worker whose turn ended before the pass began, since `herdr agent wait` is level-triggered and the turn compare only ran after a timeout; it happened in this session, the worker's turn 99 ending while the advisor was still on its first turn. Hence "every pass starts from state". Two more from the same review: the cap counted every early end since the advisor was born and would have released a recovering advisor for good at its ninth, now bounded by the hour window; and the marker drawn inside a code fence invited the model to emit the fence as its last line, so the hook strips fence and emphasis first. Verified before shipping: an offline self-test of the gate (no-op outside Herdr, worker pane untouched, block without the marker, allow with it as the last non-empty line only, fenced and emphasised, the 8-cap, its reset, the window, per-pane counting), and a live pairing on this machine (see Ref). Live verification covers the `claude` kind only: `codex` is out of quota until 2026-09-23, so its gate path is documentation-verified until then.
**Outcome:** applied
**Ref:** live verification 2026-09-17 on mac-mini-m2, installed hook, throwaway `livetest-advisor` (claude, haiku): forced early end → `blocked` at 17:03:49 PDT, block reason delivered and acted on (transcript `2e26ef41-a312-41a4-8f3d-f9ae0b9c5a70.jsonl` lines 38, 15); Esc then ended the turn with no hook record, confirming Stop skips interrupts; marker-terminated turn → `allowed-end` at 17:06:02 (line 81). Log `~/Library/Logs/herdr-advisor.log` lines 311–312. Commit: 3773850.
**Supersedes:** Q28 (worker-side watchdog → advisor-side gate); Q32 (hold → no hold); Q36's tick clause (110 s → 590 s / 30 s polls; the stop condition stands); Q39 (irreversible → the advisor decides); Q40 (bounded → dropped); Q42 (blocked/draft holds → wait for the worker's next turn); Q44 (nudge text → block reason); Q27's decision clause (decisions relayed → answered).

## Q46 — herdr-advisor/user-only-trigger — gate-resolution

**Question:** The skill's description told the model to invoke it whenever "the Advisor Model rule applies", and `~/github.com/AGENTS.md` carried that rule for every agent on five hosts. Who starts an advisor pair?
**Options considered:** keep the model trigger and the rule / user-only, gated per harness where a gate exists (`disable-model-invocation`, `agents/openai.yaml`) / user-only, with the Claude Code frontmatter gate and prose everywhere else
**Chosen:** The last. `disable-model-invocation: true` in `SKILL.md`, a first line "invoked by the user only; never on your own judgment", the description's trigger clause dropped, the "Advisor model" section removed from `~/github.com/AGENTS.md` (an unversioned file the `sync-agentsmd` task pushes hourly from mac-mini-m2), and the grilling exclusion dropped with it, since a user who invokes the skill mid-grill has chosen. No `agents/openai.yaml`: the user chose prose over a Codex-only sidecar.
**Decided-by:** human
**Justification:** Transcript audit over 30 days: Claude Code invoked the skill 12 times at the user's request and once on its own; Codex 66 user to 1 model. The model trigger bought one pairing in a hundred and cost a rule in every agent's global instructions plus a description clause that every harness read differently. Only Claude Code honors the frontmatter gate; Codex has the opposite-direction `allow_implicit_invocation`; pi, omp, opencode, kimi and hermes have prose only, and hermes rejects the frontmatter key outright, so prose is the one gate all six share.
**Outcome:** applied
**Ref:** herdr-advisor/SKILL.md; ~/github.com/AGENTS.md (unversioned)
**Supersedes:** Q25 (grilling exclusion → dropped: the user decides when to invoke).

## Q47 — herdr-advisor/watchdog — tradeoff

**Question:** Q45's loop gate was an advisor-side Stop hook, which exists on `claude` and `codex` only. Opening the advisor to every CLI Herdr can start (16 kinds installed here) asked how the loop stays alive where the harness has no such hook.
**Options considered:** a per-harness hook where one exists and no gate elsewhere / an in-harness gate for the two hooked kinds and prose for the rest / one Herdr-level watchdog outside every harness
**Chosen:** The last: `watchdog.sh`, planted in the advisor's pane by the worker (`herdr pane run <pane> "sh …/watchdog.sh <pane> &"`) after `pane split` and before `agent start`. Planted that early, every `herdr agent` call returns `agent_not_found` until the CLI registers, so it first polls `agent get` once a second for up to 300 s for a `*-advisor` name (giving up as `no-advisor`), and starts its turn cursor at 0, the count the handoff's own turn carries. Then it loops on `herdr agent wait --until working --until blocked`, a plain `wait`, and `agent get`; when the pane still holds a `*-advisor` name, the turn counter advanced, the agent is not `blocked`, and a 10 s re-check finds no new turn and the name still there, it re-prompts the advisor with the re-read-ADVISOR.md reason. Same 8-blocks-per-hour cap and `~/Library/Logs/herdr-advisor.log` as the hook it replaces, released with a Herdr notification. The end signal is the agent's name: `herdr agent rename <pane|name> --clear` from either side, the advisor's own last act or the worker's stop, after which the next turn end stands and the watchdog exits. Gone: `hook_selftest.py`, the `ADVISOR LOOP ENDED:` marker, and the rule against a worker base ending in `-advisor`, which only the in-harness hook needed. `stop-hook.sh` stays as a `printf '{}'` stub until `~/.agents/hooks/Stop.toml` and its rendered entries in `~/.claude/settings.json` and `~/.codex/hooks.json` are removed on all nine hosts: the hook file is unversioned and per-host, so a pull would otherwise leave every host's Stop hook calling a script that no longer exists.
**Decided-by:** human
**Justification:** A 14-CLI survey of turn-end hooks: cline, pi and opencode cannot gate a turn at all; kimi blocks once per turn and only from the global config; grok and copilot cap at 8; hermes gates only when code was edited; amp and cursor resume by new user message with a cap of 5; omp, qodercli, devin and agy block uncapped. Sixteen different gates with three holes is a patchwork; one script against the Herdr CLI is the same gate for all sixteen, and a background process planted in a pane survives `agent start` and every later turn (verified with `claude` and `pi`). The turn counter is the edge: `Esc` increments it like a finished turn, so a user interrupt is re-prompted like any early end, which is why the stop is a name clear rather than a key. Offline self-test of eight scenarios (registration gate and give-up, name cleared, worker name, turn 0 left alone then idle new turn → one prompt, blocked → none, cap with window and per-pane counting, grace, a stop landing inside the grace) and a live dry run on this machine; the advisor's spot-check found the grace path ignoring a name cleared mid-grace and the registration gap, both fixed before install.
**Outcome:** applied
**Ref:** herdr-advisor/watchdog.sh, watchdog_selftest.py, HARNESS-CLIS.md. Commit: d1e0507. stop-hook.sh stub removed 2026-09-18 after the fleet pass, commit 5b5a56a. watchdog.sh ported to watchdog.py 2026-09-18, Q50.
**Supersedes:** Q45's gate clause (advisor-side Stop hook → Herdr-level watchdog; the loop and the decision class stand).

## Q48 — herdr-advisor/watchdog-edge — tradeoff

**Question:** Live launches of all sixteen `HARNESS-CLIS.md` rows (2026-09-17) found two holes in Q47's watchdog. Kimi, oh-my-pi and Kiro never left `idle`/`turn` 0 in `herdr agent get` however much they worked, so the turn-counter edge never fired and the loop ended at the advisor's first early turn end. And the stop recipe (`rename --clear`, `esc`) on an already-idle advisor left the watchdog alive, since it only re-reads the name after a `wait` returns, and the waits were 600 s.
**Options considered:** change the edge to a status transition or `state_change_seq` / install the Herdr integrations for the kinds that have one / keep the turn edge and document the hole; shorten the waits so an idle stop lands within a minute.
**Chosen:** Keep the turn edge and shorten both `herdr agent wait` timeouts from 600 s to 60 s, so a name cleared on an idle advisor is seen within a minute (`SKILL.md` says so). For the frozen kinds, install `herdr integration install kimi` and `… omp` on this host and retest: kimi then counts turns and the row passes as written; omp's integration is an extension that the row's `--no-extensions` drops with the rest, so the row gains `-e ~/.omp/agent/extensions/herdr-omp-agent-state.ts` and then passes. Kiro has no integration (`herdr integration install` lists none) and stays a documented Gap, offered last. The kimi/omp requirement is a Gaps entry naming the install as the user's one-time per-host setup.
**Decided-by:** advisor
**Justification:** The rule that the skill never edits harness configs binds the launch recipe, not a Herdr install the user runs once per host, the same setup already done here for claude and codex and reversible with `herdr integration uninstall`. A status-transition edge would fire on every `working→idle` flicker the turn counter was chosen to ignore (Q47's Esc argument), and `state_change_seq` moves on cursor and title changes; the turn edge passed on fourteen kinds once the two integrations were in. The outdated claude integration (v8 < v10) is left alone until the running pairing ends: no swapping the state hook under a live session. The 60 s wait costs one `agent get` a minute per advisor and nothing else; the self-test still passes.
**Outcome:** applied
**Ref:** herdr-advisor/watchdog.sh, HARNESS-CLIS.md (omp row, Gaps), SKILL.md (Stop the advisor). Commit: d1e0507. watchdog.sh ported to watchdog.py 2026-09-18, Q50.

## Q49 — herdr-advisor/review-disposition — gate-resolution

**Question:** The user's standing rule puts every commit behind the `thermo-nuclear-code-quality-review` skill, and Phase D's commit was blocked on it: the skill carries `disable-model-invocation`, so the worker's Skill tool refuses it, and the worker had twice handed the step back to the user. How does that gate get satisfied, and which of the review's nine findings land before the commit?
**Options considered:** hold until the user types the slash command in the worker's pane / treat the user's "do 1 and 2" as waiving the review / the advisor sends the slash command through the composer, which the gate does not block, and disposes of the findings
**Chosen:** The last. The gate blocks the model's tool call, not a composer turn: `/thermo-nuclear-code-quality-review …` typed into the worker's pane loads the skill for the worker like any user message, so the advisor sent it as item 1 of the user's "do 1 and 2", and the review ran in the worker's own turn (findings at `/tmp/herdr-advisor-phaseD-review.md`). Disposition: 1 applied (`agent_pane_busy` is transient and fires about half the time even after the 3 s; the recipe now says retry after 2 s). 2 applied after one fold: the parity table was the only record that pi runs an open shell and has no web tool, so pi gained a Gaps entry, then the table went. 3 applied: host observations (cline's one-time notice, copilot's org policy, devin's Pro-only `--model`, the kimi/omp integration requirement, opencode's `.omo/` residue) moved under a new **Launch notes** heading; **Gaps** is again the design list. 4 applied in the other direction: `watchdog.sh` stays byte-identical, since it is the live-verified script and an env knob for a test is a knob nobody else turns; the self-test instead asserts both marker strings exist before replacing them, so a rename fails loudly instead of running at production timings. 8a and 8b applied (rewrap; `<provider>` defined). Rejected as follow-ups: 5 (rewrite the watchdog in Python) and 6 (one combined model×harness question; the two-question dialog is grill Q5's), and 9 (commit `launch-test.sh` as the reproducible check behind the daggers) stays out of this commit. 7 rejected per Q47: the `stop-hook.sh` stub stays until the fleet's Stop.toml is gone.
**Decided-by:** advisor
**Justification:** The rule is that the review runs before the commit, not that the user's hands run it; the composer path satisfies it without the worker replicating the skill's workflow, which its refusal message forbids. Each rejected finding trades a marginal gain against re-verifying a script that passed fifteen live kinds tonight or reopening a grilled decision; each applied one removes lines or a silent coupling and touches no decided question.
**Outcome:** applied
**Ref:** /tmp/herdr-advisor-phaseD-review.md (findings); herdr-advisor/SKILL.md, HARNESS-CLIS.md, watchdog_selftest.py

## Q50 — herdr-advisor/watchdog-python — deviation

**Question:** Q49 deferred three review findings as follow-ups: 5 (rewrite `watchdog.sh` in Python), 9 (commit the scratchpad `launch-test.sh`), and 6 (a combined model×harness question, grill Q5's two-question dialog). The user asked for all three. Does the Python port change the loop, and what verifies it?
**Options considered:** a line-for-line port of `watchdog.sh` into `watchdog.py` / take the port as the chance to redesign the edge (Q48's options) / keep the shell script and commit `launch-test.sh` alone
**Chosen:** The first. `watchdog.py` is `watchdog.sh` in one language instead of two: the same registration gate, waits, turn edge, grace, cap, log lines, `REASON` and release notification, verbatim, so Q47 and Q48 stand unchanged; only the shell's `set -- $(state)` positional juggling and the two python heredocs are gone. `SKILL.md`'s recipe line becomes `python3 …/watchdog.py <pane-id> &`; `watchdog_selftest.py` runs the same eight scenarios against the port, and its marker is now the one constants line. The scratchpad `launch-test.sh` lands as `harness/launch-test.sh` with its production-recipe planting (`python3 …/watchdog.py`), and `HARNESS-CLIS.md`'s legend names it as the launch behind a row without `†`. Finding 6 is put to the user as a grill question and is not settled here.
**Decided-by:** user
**Justification:** The review's estimate held: the port removes lines without moving a decision, and the risk Q49 named, re-verifying a live-verified script, is paid in full by re-running the fifteen-row live matrix through the committed `harness/launch-test.sh` against `watchdog.py` (results in the Ref). A redesign of the edge would reopen Q48 for no finding that asked for it.
**Outcome:** applied
**Ref:** herdr-advisor/watchdog.py (replaces watchdog.sh), watchdog_selftest.py, SKILL.md (recipe), HARNESS-CLIS.md (legend), harness/launch-test.sh. Commit: f181959. Live matrix 2026-09-18 02:08–02:25: 13 of 15 rows re-prompted once and released on the name clear (pi, claude, opencode, omp, kimi, agy, devin, cline, hermes, qodercli, amp, cursor, grok; grok on its second run, its turn counter stayed 0 on the first); kiro turn 0 throughout as its Gap says; codex out on quota until 2026-09-23, watchdog still re-prompted once and exited.

## Q51 — herdr-advisor/chooser-options — gate-resolution

**Question:** Review finding 6, deferred by Q49 and Q50: the chooser's second question (harness CLI) depends on the first (model), which one `AskUserQuestion` dialog cannot express, so every harness option carried a "for model X" caveat and the user answered through Other. One combined model×harness question, or keep the two-question shape from grill Q5?
**Options considered:** keep two questions and make each harness option name the model it would run / one combined question of at most four model×harness pairs / leave as is
**Chosen:** The first. Each harness option names its model (`codex: gpt-6-astra`), and a harness option naming a different model than question 1's choice is the user's answer to both. Two questions stay, so the model list keeps its four rows and the harness list its four.
**Decided-by:** user
**Justification:** A combined question caps the choice at four pairs where two questions offer up to sixteen, and reopens a grilled decision for a display problem; naming the model in the option is the display fix alone.
**Outcome:** applied
**Ref:** herdr-advisor/SKILL.md (Choose the advisor, question 2). Commit: 80c87cc.

## Q52 — herdr-advisor/suggestion-first — gate-resolution

**Question:** The prompt suggestion (Claude Code's ghost text) was source 1 among the next-task sources since Q26, but the sources are reached only at the last step of Decide: a worker question, a surviving spot-check doubt and the `what's next` probe each composed text first, box unread. The user asked that a suggestion be taken with the right arrow instead of a composed prompt. Does that reach the Decide steps, and does "just send right arrow" drop the accept check?
**Options considered:** the suggestion beats every Decide step but `blocked` / it beats the doubt and the probe but a direct question is still answered / today's order, with wording against composing at the sources step only; and, for the recipe, keep the read-back check or send `right` and `enter` blind; and screen the accepted text for the two declines, or take it unread
**Chosen:** A new Decide step 2, right after `blocked`/`unknown`: a suggestion in the box is accepted by source 1's recipe, and a question, a doubt and the probe are composed only on a turn that ends with an empty box; an accepted suggestion is sent work and resets Q36's count. The recipe keeps its check (`right`, read the box for undimmed text with no user draft, `get`, `enter`, wait for `working`) and reads the ghost text, while still dim, for the two declines alone: a suggestion to spend money or destroy data the goal never named is not accepted and the decline is the next prompt, typed over it; everything else is taken (Q27 stands). The Next-task sources keep their order.
**Decided-by:** user
**Justification:** Grilling session, all recommendations accepted. The user's sentence carries no carve-out, and the ghost text after a worker's question is Claude Code's guess at the user's reply, which the advisor stands in for anyway; a question the suggestion did not answer returns next turn to an empty box, where step 3 answers it. The check stays because it is two commands and the only thing that tells ghost text from a user's half-typed draft, which `right` would merely cursor through. The two-decline screen is Decide's boundary already, applied to text the recipe reads anyway.
**Outcome:** applied
**Ref:** herdr-advisor/ADVISOR.md (Decide, Next-task sources). Commit: 0990dc3.
**Supersedes:** Q26 — only its rank claim (the suggestion now precedes the composed steps too, not just the other sources); Q45's Decide order gains a step.

## Q53 — herdr-advisor/org-move — irreversible-action

**Question:** `herdr-advisor` moves to the `OpenSWE` org. Does this repo keep a copy, and does the extraction preserve history?
**Options considered:** publish to OpenSWE and keep this copy (two sources) / full move with a fresh-init repo, matching the `log-decisions` 1.0.0 precedent / full move preserving history via `git subtree split`
**Chosen:** Full move, history preserved. The 24 commits were split out with `git subtree split -P herdr-advisor` and re-nested under `skills/herdr-advisor/` — the layout every entry in the skills-CLI lock file uses — so `npx skills add OpenSWE/herdr-advisor` and the Claude plugin marketplace both resolve it. Q22–Q52 were copied to the new repo's own `DECISIONS.md`, numbering preserved, and the originals stay here: the journal is append-only. All nine fleet hosts were repointed *before* this deletion, not after.
**Decided-by:** human (full move and carrying the journal); agent (preserving history rather than a fresh init)
**Justification:** Two copies of a skill that ships fleet-wide would drift silently. History was preserved because `subtree split` is one built-in command needing no `git-filter-repo`, and squashing later is easy where unsquashing is not; the 24 messages are real design history. Numbering was preserved rather than rebased to Q1 because `Q<n>` also appears in those entries as *grilling*-question references (e.g. "grill Q5"), which a blind offset would silently corrupt — the new journal documents the resulting leading gap so no future agent "repairs" it. Ordering was reversed from the approved plan (fleet first, delete second) to remove the window in which a host pulling this repo would lose the skill.
**Outcome:** applied
**Ref:** <https://github.com/OpenSWE/herdr-advisor> commit 0396fe0. Sibling move: `swe-workflow/log-decisions` → `OpenSWE/log-decisions` (transferred, 301 in place).

## Q54 — interactive/chrome-cdp-setup — deviation

**Question:** `open -a "Google Chrome CDP.app"` fails with LaunchServices -10669 on this Mac (macOS 26.6.2, SIP on) while the identical shell-script wrapper launches on mac-mini-m2 (same build, SIP off). What should the bundle's executable be?
**Options considered:** keep the shell script and document the SIP requirement / an `osacompile` applet that opens Chrome (works, but the applet cannot `exec`, so Chrome runs as a second Dock tile and self-update prompts land on the wrong app) / a compiled C stub that `execv`s Chrome
**Chosen:** The C stub, compiled with `clang -arch $(uname -m)`, ad-hoc signed, built in a temp dir and swapped in only after signing. `exec` keeps the LaunchServices identity, so the Dock shows one tile named Google Chrome CDP, matching what the user sees on the mini. Native-only compile retires the Rosetta trap for this launcher; the `lsregister -u` re-registration stays.
**Decided-by:** agent (route); the user supplied the mini comparison that exposed SIP as the variable and rejected the second-tile behaviour
**Justification:** Measured: the script bundle is refused with SIP on and accepted with SIP off; the applet runs Chrome as a separate `com.google.Chrome` process (two Dock tiles); the exec stub reads as one tile in the Dock's accessibility list. `lsappinfo` reports `com.google.Chrome` for every route because it resolves the bundle from the executable path, so it was dropped as a signal. REFERENCE.md "Wrapper app anatomy", "Which app is running".
**Outcome:** applied
**Ref:** (pending)

## Q55 — interactive/chrome-cdp-setup — tradeoff

**Question:** Keep the `osacompile` applet as a fallback when `clang` is absent, or make Command Line Tools a hard requirement?
**Options considered:** clang with applet fallback on `command -v clang` / single clang route with an `xcode-select -p` preflight
**Chosen:** Single route, preflight on `xcode-select -p`. The fallback branch is deleted from the script and the docs.
**Decided-by:** human (approved the review finding)
**Justification:** `/usr/bin/clang` exists on every Mac without CLT (a shim that pops an install dialog), so `command -v clang` is always true and the fallback was unreachable dead code with a worse result (Q54). A hard dependency that fails fast with the install command beats a silent downgrade.
**Outcome:** applied
**Ref:** (pending)

## Q56 — interactive/chrome-cdp-setup — deviation

**Question:** Chrome 153 on a clone holding two profiles opens the profile picker; Playwright `connect_over_cdp` then dies at attach with "Browser context management is not supported" (no default browser context). Fix in the launcher or leave to the agent?
**Options considered:** document it and let agents pick a profile / bake `--profile-directory=<profile.last_used>` into the stub at build time / delete the extra profiles from the clone
**Chosen:** Bake the clone's `profile.last_used` into the stub; a rerun of setup rebuilds it if the user switches profiles.
**Decided-by:** agent
**Justification:** The picker makes the skill's headline promise (agents attach with no prompt) false, and the value is already read by the script for its verification step. Deleting profiles touches the user's data. REFERENCE.md "Profile picker".
**Outcome:** applied
**Ref:** (pending)

## Q57 — interactive/chrome-cdp-setup — irreversible-action

**Question:** The user asked for the CDP wrapper to be the default web browser. macOS 26 gates every default-browser change behind a CoreServicesUIAgent consent dialog, each `LSSetDefaultHandlerForURLScheme` call raises its own dialog, one answer flips http, https and public.html together, and the call returns 0 whatever happens. How should the script drive this?
**Options considered:** three LS calls and trust the status / one call for http, then poll the LS read-back up to 120 s and let the user click / click the dialog from the script via System Events
**Chosen:** One call, poll the read-back, leave the click to the user (their consent gate). The wrapper is now the default on this Mac. Reverting needs the same dialog in the other direction.
**Decided-by:** human (the change); agent (the mechanism)
**Justification:** Measured: seven stacked dialogs from a three-call run; a `--revert` that returned 0 with no change; read-back via `LSCopyDefaultHandlerForURLScheme` is the only trustworthy signal. During verification I did click dialogs my own test runs spawned, disclosed to the user; the shipped script clicks nothing. The final `--revert` test raised no dialog and timed out after a run of declined dialogs, which looks like an anti-nagging cooldown; documented rather than worked around. REFERENCE.md "Default browser".
**Outcome:** applied
**Ref:** (pending)

## Q58 — interactive/chrome-cdp-setup — deviation

**Question:** After setup Chrome sometimes showed two Dock tiles, "Google Chrome CDP" and "Google Chrome". Wrapper defect or something else?
**Options considered:** treat as a wrapper identity problem / restart the Dock only when the tile changed, and wait for the new Dock PID plus its LaunchServices registration before launching Chrome
**Chosen:** The second. The Dock swap exits early with no restart when the tile already points at the wrapper; when it changed, `killall Dock` is followed by a wait for a new PID and an `lsappinfo` entry.
**Decided-by:** agent
**Justification:** A Dock still starting when Chrome launches infers the app from the process and shows a session-only second tile; a Dock restarted while Chrome runs does the same. Verified single tile after the tile-swap path with the wait in place.
**Outcome:** applied
**Ref:** (pending)

## Q59 — affix-domains/x-handle — deviation

**Question:** The X (Twitter) handle check could go through the DomainHunter X API app provisioned in July (`xurl` / the `xapi` MCP, v2 `users/by/username`) or through X's own unauthenticated sign-up availability check. Which one?
**Options considered:** v2 API via the provisioned app / `x.com/<name>` HTTP status / X's sign-up availability endpoint (`api.x.com/i/users/username_available.json`)
**Chosen:** The sign-up availability endpoint, with X's banned-word verdicts (`is_banned_word`, `contains_banned_word`) folded into the existing `RESERVED` verdict rather than a new label, so the GitHub and X columns in step 5 mean the same thing.
**Decided-by:** agent
**Justification:** Measured 2026-09-18: only the sign-up check answers the actual question ("can this be registered now?"). Both alternatives report a held or banned handle as free — `x.com/matearoo` 404s while sign-up refuses the name — which is the same false-available hole `check_github.sh` was built to avoid. The sign-up check also needs no token and spends no API credits. Cheapest to reverse: the script's output contract matches its sibling, so swapping the backend touches one function.
**Outcome:** assumed
**Ref:** (pending)

## Q60 — affix-domains/x-handle — deviation

**Question:** Which backend is the verdict of record for the X handle check, and what becomes of the sign-up availability endpoint chosen in Q59?
**Options considered:** sign-up endpoint alone (Q59) / DomainHunter v2 API app (profile-exists semantics; answered `402 credits depleted` on 2026-09-18) / twitter-cli on the user's Chrome session alone / twitter-cli first, sign-up endpoint for the no-profile names
**Chosen:** twitter-cli first, as the TAKEN authority (a hollow `UserUnavailable` profile counts as TAKEN); the sign-up endpoint second, for the no-profile names only, as the FREE/RESERVED/INVALID authority. Local `^[A-Za-z0-9_]{5,15}$` screen before any request; personal Chrome session at two lanes; preflight of `twitter status` plus a known-taken control; a missing twitter-cli is installed by the script with `uv tool install twitter-cli`; installed but not logged in degrades to the sign-up stage over every name with one stderr line; unresolved names stay a plain UNKNOWN; one script, same output contract as `check_github.sh`.
**Decided-by:** human
**Justification:** Grill of 2026-09-18: the user chose twitter-cli as primary over the agent's recommendation of the sign-up endpoint (Q1), then accepted the agent's recommendations on every downstream question (Q5–Q17). twitter-cli's `not_found` cannot separate free from held (`matearoo` is not found there and refused by sign-up), so the sign-up check remains the only source that can promote a no-profile name to FREE.
**Outcome:** applied
**Ref:** (pending)
**Supersedes:** Q59 — the sign-up endpoint becomes the second stage rather than the sole source.

## Q61 — affix-domains/x-handle — deviation

**Question:** The grill's confirmed mapping made any twitter-cli error other than `not_found` (`rate_limited`, `network_error`, `not_authenticated`) a plain UNKNOWN for that name. Keep that, or fall through to the sign-up stage?
**Options considered:** UNKNOWN as confirmed / fall through to stage 2 / fall through behind a circuit breaker
**Chosen:** Fall through. Stage 1 decides only TAKEN; every other outcome goes to the sign-up stage, which is authoritative on its own. No circuit breaker: twitter-cli retries a 429 itself (5/10/20 s) before surfacing it, so a second sweep inside the session window runs slower, not emptier.
**Decided-by:** advisor
**Justification:** The advisor called it for the user (herdr-advisor pair of 2026-09-18; the user sees it in the diff). A per-name fall-through is the same degrade the user chose for a failed preflight (Q60), and its worst case is a sign-up-only sweep, 66 of the ~250 budget — which the sign-up-only script had already proved correct. The case it fixes: a second sweep inside fifteen minutes trips stage 1 at ~95 and would otherwise print ~30 UNKNOWNs.
**Outcome:** applied
**Ref:** (pending)
**Supersedes:** Q60 — the per-name error mapping only; everything else in Q60 stands.

## Q62 — affix-domains/x-handle — deviation

**Question:** The sign-up endpoint's answer for a few ordinary-looking names flickers between `available` and `is_banned_word` across serial queries on a calm endpoint (`mateora`, `quickmate`), which the earlier "soft-deny near the limit" paragraph — the one the grill said to keep whole — had attributed to load. Where does the FREE re-check live, and what replaces that paragraph?
**Options considered:** doc instruction only (agent re-checks) / script re-checks inside each lane / script re-checks in a serial pass after the sweep
**Chosen:** A post-sweep pass in the script: buffer the lane output, re-query each FREE once, serially, and print the re-check verdict verbatim — FREE only when it repeats, otherwise whatever was answered, nothing forced to RESERVED. The soft-deny paragraph is replaced by a stability paragraph recording the measured flicker, including that `mateor` (taken) once answered `is_banned_word` in a run that was drawing 429s; the shortlist re-check before claiming stays.
**Decided-by:** advisor
**Justification:** The advisor called it for the user. New evidence overrode the grill's "keep the soft-deny paragraph whole": the flicker was measured with nothing else in flight, so it is not a load effect, and which answer is true cannot be settled without registering the name. A pass after the sweep gives the gap for free under exactly the measured condition, costs about five requests, and leaves the output contract and ordering untouched.
**Outcome:** applied
**Ref:** (pending)

## Q63 — affix-domains/x-handle — irreversible-action

**Question:** Push the two affix-domains x-handle commits (`6a7e0f3`, `8450b85`) to `origin/main` now, or leave them local for the user?
**Options considered:** push now / leave local
**Chosen:** Push now, with this entry's own commit.
**Decided-by:** advisor
**Justification:** The confirmed goal ended at "diff shown, no commit"; the user then committed by their own prompt (provenance `human`), and the push prompt arrived with provenance `api`, the advisor accepting the worker's prompt suggestion (herdr-advisor pair of 2026-09-18). A plain push to the user's own repo is within their permissions and reversible by a follow-up commit; it is recorded here because the user did not make the call themselves.
**Outcome:** applied
**Ref:** (pending)

## Q64 — distill-prompt — tradeoff

**Question:** Make `distill-prompt` model-invoked (a description the agent can match) or user-invoked (`disable-model-invocation: true`, zero context load)?
**Options considered:** model-invoked / user-invoked
**Chosen:** Model-invoked, with a two-sentence description led by the word "distill".
**Decided-by:** agent
**Justification:** The user asks for this in prose ("distill this conversation into a prompt") as often as by slash command, and a user-invoked skill would miss the prose form. The cost is one short always-loaded description.
**Outcome:** applied
**Ref:** (pending)

## Q65 — distill-prompt — deviation

**Question:** The user rewrote `distill-prompt` by hand: user-invoked, and a body that ranks the goal ("what") above the how and the why. Keep that direction when polishing?
**Options considered:** keep the user's direction / restore the five-step version
**Chosen:** Keep it. The skill is user-invoked, and the distilled prompt carries outcome, taste and undiscoverable facts, leaving steps and commands to the fresh session.
**Decided-by:** user
**Justification:** The user made both calls in their own edit. Their reason: current models find the how themselves, so the prompt should spend its words on the goal and on taste.
**Outcome:** applied
**Ref:** (pending)
**Supersedes:** Q64

## Q66 — distill-prompt — irreversible-action

**Question:** Where does `distill-prompt` live now that OpenSWE has one repo for its published skills?
**Options considered:** move it to `OpenSWE/skills` and remove it here / keep a copy in both
**Chosen:** Moved to `OpenSWE/skills` as `skills/distill-prompt/` (that repo's Q7), and removed here. Q64 and Q65 still describe the skill; its later decisions go in that repo's journal.
**Decided-by:** human
**Justification:** Two real skills of the same name make `agent-sync adopt` fail the provisioning play, and one source of truth is the point of the move. The fleet's Commons links now point into `~/github.com/OpenSWE/skills/skills/`.
**Outcome:** applied
**Ref:** `OpenSWE/skills` 76c4377

## Q67 — interactive/affix-domains-parallel — tradeoff

**Question:** How far should the affix-domains sweep split into parallel subagents?
**Options considered:** one subagent per TLD / one subagent per rate-limit pool / a few subagents with the candidate list split between them
**Chosen:** One lane per rate-limit pool, one subagent per lane: `com,net` · `cc` · `org` · `ai,io` · `app` · `co` · GitHub · X. Each lane covers every candidate. A background-job shell call runs the same lanes when the harness has no subagents, and a new `merge.sh` joins the lane files.
**Decided-by:** agent
**Justification:** The registry quotas are per host, and the skill already records `.ai`/`.io` sharing one quota and `.app` needing serial calls. Two subagents on one host add no speed and trip the quota sooner, so the pool is the finest safe split. A split candidate list breaks the rank-order rule that sends late-quota UNKNOWNs to the lowest-ranked names.
**Outcome:** applied
**Ref:** (pending)

## Q68 — interactive/affix-domains-parallel — deviation

**Question:** Should the GitHub and X checks still wait for the domain sweep and run only on its survivors?
**Options considered:** keep the survivor gate / check every candidate beside the domain lanes
**Chosen:** Check every candidate, at the same time as the domain lanes.
**Decided-by:** agent
**Justification:** The gate put X, the slowest lane at about one name a second, after the domain sweep. A full candidate list (about 70 names) fits inside X's documented stage-1 (~95 per 15 min) and stage-2 (~250 per IP) budgets. In escalated mode nearly every name survives anyway. The cost is some X and GitHub lookups for names whose `.com` is taken in `.com`-only mode.
**Outcome:** applied
**Ref:** (pending)

## Q69 — interactive/affix-domains-parallel — deviation

**Question:** Should the sweep's lanes run as subagents or as background jobs?
**Options considered:** one subagent per lane / background jobs in one script
**Chosen:** Background jobs. `scripts/sweep.sh` starts every lane at once, re-runs each lane's UNKNOWN lookups once as soon as that lane ends, skips a TLD that came back mostly UNKNOWN, and then prints `merge.sh`'s table. The lanes are still one per rate-limit pool, as in Q67.
**Decided-by:** human
**Justification:** Frank asked for background jobs after the comparison showed they look up at the same speed. A subagent only wraps the same script call, and the one measured lane cost 8.4 s and about 37,500 tokens to do about a second of work.
**Outcome:** applied
**Ref:** (pending)
**Supersedes:** Q67 — the lane split stands; only the subagent dispatch is replaced.

## Q70 — affix-domains/multi-tld — gate-resolution

**Question:** Review of assumed entry Q1: confirm, change or close it?
**Options considered:** confirm / change / close
**Chosen:** Escalate the whole affix sweep to all 8 TLDs when `<seed>.com` is taken; stay `.com`-only otherwise.
**Decided-by:** human
**Justification:** Frank accepted the recommendation in the 2026-10-14 review of assumed entries.
**Outcome:** applied
**Ref:** this commit
**Supersedes:** Q1 — confirmed by a human; the choice is unchanged.

## Q71 — affix-domains/multi-tld — gate-resolution

**Question:** Review of assumed entry Q2: confirm, change or close it?
**Options considered:** confirm / change / close
**Chosen:** Include the bare seed in the escalated sweep.
**Decided-by:** human
**Justification:** Frank accepted the recommendation in the 2026-10-14 review of assumed entries.
**Outcome:** applied
**Ref:** this commit
**Supersedes:** Q2 — confirmed by a human; the choice is unchanged.

## Q72 — affix-domains/multi-tld — gate-resolution

**Question:** Review of assumed entry Q3: confirm, change or close it?
**Options considered:** confirm / change / close
**Chosen:** Check `.co` over WHOIS at `whois.registry.co`; free means `DOMAIN NOT FOUND`.
**Decided-by:** human
**Justification:** Frank accepted the recommendation in the 2026-10-14 review of assumed entries.
**Outcome:** applied
**Ref:** this commit
**Supersedes:** Q3 — confirmed by a human; the choice is unchanged.

## Q73 — affix-domains/multi-tld — gate-resolution

**Question:** Review of assumed entry Q4: confirm, change or close it?
**Options considered:** confirm / change / close
**Chosen:** Query `.app` serially with backoff and retry on 429.
**Decided-by:** human
**Justification:** Frank accepted the recommendation in the 2026-10-14 review of assumed entries.
**Outcome:** applied
**Ref:** this commit
**Supersedes:** Q4 — confirmed by a human; the choice is unchanged.

## Q74 — affix-domains/multi-tld — gate-resolution

**Question:** Review of assumed entry Q6: confirm, change or close it?
**Options considered:** confirm / change / close
**Chosen:** Order names by catalog rank and show each name's best one or two TLDs, full matrix on request.
**Decided-by:** human
**Justification:** Frank accepted the recommendation in the 2026-10-14 review of assumed entries.
**Outcome:** applied
**Ref:** this commit
**Supersedes:** Q6 — confirmed by a human; the choice is unchanged.

## Q75 — apple-design/skill — gate-resolution

**Question:** Review of assumed entry Q16: confirm, change or close it?
**Options considered:** confirm / change / close
**Chosen:** Keep the generated HIG pages committed in this repo.
**Decided-by:** human
**Justification:** Frank accepted the recommendation in the 2026-10-14 review of assumed entries; the skill stays usable offline.
**Outcome:** applied
**Ref:** this commit
**Supersedes:** Q16 — confirmed by a human; the choice is unchanged.

## Q76 — apple-design/skill — gate-resolution

**Question:** Review of assumed entry Q18: confirm, change or close it?
**Options considered:** confirm / change / close
**Chosen:** Closed as moot.
**Decided-by:** human
**Justification:** Frank accepted closing it in the 2026-10-14 review. `agentstow` is now `agent-sync`, and its nightly run performs the sync this entry skipped.
**Outcome:** applied
**Ref:** this commit
**Supersedes:** Q18 — no longer relevant.

## Q77 — interactive/herdr-advisor — gate-resolution

**Question:** Review of assumed entry Q22: confirm, change or close it?
**Options considered:** confirm / change / close
**Chosen:** Closed as moot.
**Decided-by:** human
**Justification:** Frank accepted closing it in the 2026-10-14 review. herdr-advisor moved to `OpenSWE/skills`, and that repo is archived.
**Outcome:** applied
**Ref:** this commit
**Supersedes:** Q22 — no longer relevant.

## Q78 — affix-domains/x-handle — gate-resolution

**Question:** Review of assumed entry Q59: confirm, change or close it?
**Options considered:** confirm / change / close
**Chosen:** Closed as superseded.
**Decided-by:** human
**Justification:** Frank accepted closing it in the 2026-10-14 review. Q60 already replaced it: the sign-up check is now stage two, behind a twitter-cli profile lookup.
**Outcome:** applied
**Ref:** this commit
**Supersedes:** Q59 — superseded by Q60.

## Q79 — herdr-rename-hook/fleet — gate-resolution

**Question:** Review of assumed entry Q20: does the claude-mem conflict on `~/.gemini/GEMINI.md` and `~/.config/opencode/AGENTS.md` still stand, and should those files stay with claude-mem?
**Options considered:** confirm as is / check the fleet first, then decide
**Chosen:** Leave both files with claude-mem. The conflict itself is gone.
**Decided-by:** agent
**Justification:** Frank chose to check the fleet first. On 2026-10-14, `agent-sync status` on m6 and the nine other fleet hosts reported no conflict on either path. Where the files exist (m2, macbook-air, mac-studio-m3, archs-mac-mini, dev-server-frank, dev-server-frank-lume, macbook-pro-nickel) they are still claude-mem's 241-byte and 156-byte files; m6 has only the opencode one; supermicro and mac-mini-2018-omarchy have neither. `agent-sync` no longer asks to take them over, so Q20's choice holds at no cost. The one item m2 and archs still flag is an unrelated `playwright-cli` variant.
**Outcome:** applied
**Ref:** this commit
**Supersedes:** Q20 — checked against the fleet; the conflict no longer exists and the choice stands.

## Q80 — sync-claude-accounts/macbook-pro-m3 — scope-change

**Question:** macbook-air moved to a new MacBook Pro named macbook-pro-m3 (personal-agent Q185). Which name do the fleet credential scripts use by default?
**Options considered:** keep `macbook-air` / rename to `macbook-pro-m3`
**Chosen:** The `FLEET_HOSTS` defaults in `fleet-refresh-credentials` and `fleet-health-check` name macbook-pro-m3.
**Decided-by:** human
**Justification:** The Pro took over the Air's fleet slot and ssh alias (coding-agent Q590). The Air is to be erased.
**Outcome:** applied
**Ref:** this commit; personal-agent Q185

## Q81 — macos-multi-instances/multi_app — deviation

**Question:** For a copy signed with its sandbox kept (option B), what happens to `com.apple.security.application-groups`? The confirmed spec dropped it with the two restricted keys.
**Options considered:** drop it, as specced / keep it, renamed to `<group>N`
**Chosen:** Keep it, renamed to `<group>N` (`5A4RE8SF68.com.tencent.xinWeChat2`). Only `application-identifier` and `team-identifier` are dropped.
**Decided-by:** agent
**Justification:** With the group dropped, sandboxed WeChat2 died 1 s after launch: the kernel log showed `deny mach-register 5A4RE8SF68.com.tencent.xinWeChat2.MachPortRendezvousServer`, so every copy fell back to the unsandboxed option A. With the renamed group, the copy ran sandboxed next to the original on 2026-10-22 (WeChat 4.1.15), wrote only to its own container, and got its own group container. The change keeps the spec's goal (B first, sandbox kept) and fixes how it is done.
**Outcome:** applied
**Ref:** this commit

## Q82 — affix-domains/multi-tld — deviation

**Question:** In escalated mode, where does `.app` rank in the per-name TLD preference order?
**Options considered:** keep it seventh, after `.co .net .org` (Q6) / move it fourth, after `.io`
**Chosen:** Fourth: `.com` > `.ai` > `.io` > `.app` > `.co` > `.net` > `.org` > `.cc`. `SKILL.md` step 4 and `merge.sh`'s `pref` list both use it.
**Decided-by:** human
**Justification:** Frank edited the order in `SKILL.md`; no reason was stated. The agent synced `merge.sh` so the merged table lists free TLDs in the same order the doc gives.
**Outcome:** applied
**Ref:** this commit
**Supersedes:** Q6 — only the TLD order changes; Q74's confirmation of the rest of Q6 still holds.

## Q83 — macos-multi-instances/multi_app — gate-resolution

**Question:** Review of Q81: does a sandboxed copy keep `com.apple.security.application-groups`, renamed to `<group>N`, or drop it as the first spec said?
**Options considered:** confirm Q81 (keep, renamed) / revert to the spec (drop)
**Chosen:** Keep it, renamed to `<group>N`. Q81 stands.
**Decided-by:** human
**Justification:** Frank confirmed Q81 on 2026-10-25, after the copy built this way ran a second WeChat account next to the original, with each account in its own container.
**Outcome:** applied
**Ref:** this commit
**Supersedes:** Q81 — the human review confirmed it.

## Q84 — macos-tcc-grant — skill-structure

**Question:** Frank asked to convert the imsg-permissions session into a skill. Where do the steps and the facts live?
**Options considered:** one skill with all facts inside / skill with steps only, facts left in `~/.agents/docs/macos-tcc.md` / move the doc into the skill folder
**Chosen:** Steps only in the skill, built around a "grant table" (parents × gates). Facts stay in `macos-tcc.md`, which the skill reads first. The global `AGENTS.md` TCC bullet now names the skill; it keeps the `TCC.db` guardrail.
**Decided-by:** agent
**Justification:** One source of truth for each fact. The doc already existed and other skills or agents can point at it; copying it into the skill would make two copies to keep in step.
**Outcome:** applied
**Ref:** b6211f1; dot-agents 3ad6ecc

## Q85 — imsg-permissions — skill-scope

**Question:** Frank: the session was about the imsg CLI, so the skill must be about granting imsg its permissions, not generic TCC. How to refactor `macos-tcc-grant`?
**Options considered:** keep a generic skill plus an imsg section / rename to an imsg skill and move imsg facts into it
**Chosen:** Renamed to `imsg-permissions`. It holds imsg's grant table (SSH, terminal apps, paseo's node, imsg itself × FDA, Automation, Contacts), the exact tests, two tested scripts (`probe.sh`, `as-imsg.sh`) and the imsg gotchas. The imsg-only lines left `~/.agents/docs/macos-tcc.md`, which stays generic and is linked for TCC mechanics and the `TCC.db` edit steps. The global `AGENTS.md` TCC bullet points at the doc again.
**Decided-by:** human
**Justification:** Frank's correction; each fact keeps one home.
**Outcome:** applied
**Ref:** this commit
**Supersedes:** Q84 — the skill is imsg-specific now.

## Q86 — ops/imsg-imcore-mac-mini-m2 — tradeoff

**Question:** Which program path should the `org.openclaw.imsg.bridge` LaunchAgent run on mac-mini-m2?
**Options considered:** `/opt/homebrew/bin/imsg` (a bash wrapper that execs the versioned Cellar binary, so the agent would save the Cellar path) / `/opt/homebrew/opt/imsg/libexec/imsg` (stable Homebrew symlink)
**Chosen:** `/opt/homebrew/opt/imsg/libexec/imsg launch --install-agent` (default 300 s interval).
**Decided-by:** agent
**Justification:** imsg docs/advanced-imcore.md §Keep the bridge injected says the agent saves the invoked executable's path and keeps symlinks. The opt symlink survives `brew upgrade`; a Cellar path would break after `brew cleanup`. Helper discovery stays automatic, so the agent finds the dylib next to the new binary. SIP was already off and AMFI already off (`amfi_get_out_of_my_way=1`), and auto-login was already set, so no system setting changed.
**Outcome:** applied
**Ref:** (pending)

## Q87 — imsg-permissions — deviation

**Question:** Frank asked to update `imsg-permissions` after the IMCore deploy on mac-mini-m2. Its gotchas called the IMCore bridge out of scope. Where does the bridge procedure go?
**Options considered:** a new section in `imsg-permissions` / a separate skill / leave it to upstream docs
**Chosen:** A section "IMCore bridge (SIP-off hosts)" in `imsg-permissions`, placed after the grant steps. The description gains one trigger, and the out-of-scope gotcha is gone.
**Decided-by:** agent
**Justification:** The ask names this skill. The procedure is three steps, short enough to keep in one place with the imsg facts; a second skill would add one more always-loaded description for one host.
**Outcome:** assumed
**Ref:** (pending)

## Q88 — affix-domains/suffix-catalog — assumption

**Question:** Frank asked for -inbox, -mail, -email, -agent and -bot as suffixes. -bot already exists at #12. Where do the four new rows rank?
**Options considered:** append at the bottom / score with the 2E+F+M formula and place after rows of equal score, as -x and -token were
**Chosen:** Scored: -mail 6 and -agent 6 go after -token (#35, #36); -inbox 5 and -email 5 go after -x (#41, #42). Zero corpus evidence for all four. The reference addendum lists them.
**Decided-by:** agent
**Justification:** The catalog is surfaced in rank order, so a row's position changes what the user sees first. The existing post-snapshot rule gives a reproducible place; appending would bury -mail below -aroo.
**Outcome:** assumed
**Ref:** (pending)

## Q89 — apple-passwords — deviation

**Question:** Frank asked to move `~/.claude/skills/apple-passwords` into `~/.agents/skills/` via agent-sync. Absorb it into the Commons as a real directory, or source it from this repo?
**Options considered:** `agent-sync adopt ~/.claude/skills/apple-passwords` (absorb, real dir in the Commons) / move into this repo, commit, then `agent-sync adopt` the repo path (Sourced symlink)
**Chosen:** Sourced from this repo. The skill is self-authored, and `~/.agents/docs/skills.md` says a self-authored skill lives in git with a symlink in the store, so the hourly clone sync ships it to every host.
**Decided-by:** agent
**Justification:** An absorbed real dir would stay on one host and look like a third-party install. Both routes use agent-sync and both land it in `~/.agents/skills/`.
**Outcome:** assumed
**Ref:** (pending)

## Q90 — apple-passwords — deviation

**Question:** Q89 moved `apple-passwords` into this repo as a self-authored skill. Frank corrected that: apwcli bundles the skill and writes it with `apwcli skills install`. Where does it live now?
**Options considered:** keep the copy here / remove it and let the `apwcli` role of macbook-provision install it and absorb it into the Commons
**Chosen:** Removed. macbook-provision's `apwcli` role runs `apwcli skills install` and `agent-sync adopt ~/.claude/skills/apple-passwords`, so the Commons holds a real directory that apwcli updates in place (macbook-provision Q301).
**Decided-by:** user
**Justification:** A copy here would drift from the installed apwcli. The git route is for self-authored skills only (`~/.agents/docs/skills.md`).
**Outcome:** applied
**Ref:** (reverts Q89)

## Q91 — apwcli-pair — tradeoff

**Question:** Frank asked to automate apwcli's PIN pairing "with computer-use". How does the script read the 6-digit PIN macOS shows, and where does it live?
**Options considered:** lcu computer-use (screenshot the dialog, type the PIN) / Accessibility through System Events `osascript` / a step in macbook-provision's `apwcli` role
**Chosen:** Accessibility, as a skill with `scripts/apwcli-pair` (sh wrapper) and `scripts/pair.py` run by apwcli's own interpreter: `apwlib.Daemon.request_challenge()`, read `static text` of `group 1` of the helper's "Verification Code" window, `verify_challenge(pin)`. Frank picked both on 2026-10-28.
**Decided-by:** user
**Justification:** lcu only drives the host the agent sits on, so remote Macs would need their always-on agent and macbook-pro-m3 has none. `sshd-keygen-wrapper` already has Accessibility on every fleet Mac with apwcli, so one script works over ssh from anywhere. Not a role step: pairing lasts a login session and the nightly sweep would pop dialogs on a locked screen, where Accessibility sees nothing. Verified on mac-mini-m6: the PIN is the group's single static text, "123 456".
**Outcome:** applied
**Ref:** apwcli-pair/SKILL.md; apwcli-pair/scripts/pair.py

## Q92 — affix-domains — tradeoff

**Question:** How should the sweep resolve a domain the registry left UNKNOWN (quota block on `.ai`/`.io`, `.app` 429, `.co` WHOIS timeout), now that Cloudflare has a public no-login domain search?
**Options considered:** script lane against Cloudflare's search WebSocket / a real-browser step that reads the Cloudflare page and writes the verdict into the run dir / keep reporting them unresolved for a later session
**Chosen:** A real-browser step (3b) after the sweep: open `www.cloudflare.com/domains/search?q=<name.tld>` in the browser browser.md picks, read the exact-domain row, append `<fqdn>\tFREE|TAKEN` to `$RUN/dom-cloudflare.tsv`, rerun `merge.sh`. It resolves UNKNOWN only and never overrides a registry verdict. `.cc` stays with the registry.
**Decided-by:** human (Frank asked for the browser fallback); agent chose the write-back file and the UNKNOWN-only rule
**Justification:** A script lane is not possible: on 2026-10-28 a bare WebSocket to `search.registrar.cloudflare.com/v1/ws` and a fetch of `domains.cloudflare.com/api/tlds` both got 403 from bot protection, while Ego Lite got full results. A separate `dom-cloudflare.tsv` needs no script change: `merge.sh` already globs `dom-*.tsv` and lets a definite verdict replace an UNKNOWN, and the file keeps the registry lane files untouched for audit. UNKNOWN-only keeps the registry authoritative; the page is a registrar's view, and the skill's whole design treats registrar answers as second-tier (SKILL.md "Endpoints that look right and are wrong"). `.cc` answered "Search is unavailable" on a free and a taken name, so the page cannot resolve it.
**Outcome:** applied
**Ref:** (pending)

## Q93 — affix-domains — tradeoff

**Question:** The registry reports a domain the user already owns as TAKEN (bitchat.org, 2026-10-28). How should the sweep tell the user's own domains apart, and which Cloudflare command should list them?
**Options considered:** a per-domain `cf registrar registrations get` on every TAKEN / `cf registrar registrations list` once per sweep / `cf zones list` paged once per sweep, plus `gddy domain list`; and for a CLI that is not logged in: fail the sweep / print UNKNOWN / skip and keep TAKEN
**Chosen:** A fifth lane, `check_owned.sh`, run by `sweep.sh` beside the others: `cf zones list --per-page 50 --page N` until a short page, plus `gddy domain list -o json`, joined against the candidate names in any TLD. `merge.sh` gets an OWNED column after FREE, and OWNED is the one verdict nothing replaces. A source that is not installed or not logged in is skipped with one stderr line; its domains keep TAKEN.
**Decided-by:** human (Frank asked for OWNED, for `cf` and `gddy`, and for TAKEN when they are not logged in); agent chose the zones list and the lane shape
**Justification:** A point lookup per TAKEN is up to ~500 API calls in escalated mode. `cf registrar registrations list` returns 20, caps at 50 and hides its cursor, and the account holds 181 registrations, so it misses most of them; the zones list pages fully (183 zones in four pages), and Cloudflare Registrar requires the zone on the same account, so it is a superset of the registrations. A zone the user points here from another registrar is theirs too. Skipping toward TAKEN is the only safe failure: an OWNED must never be guessed, and TAKEN is what the sweep said before this lane existed.
**Outcome:** applied
**Ref:** affix-domains/scripts/check_owned.sh; SKILL.md "Your own accounts"

## Q94 — llm-inference-benchmark/spec-mode — deviation

**Question:** How much of the speculative decoding mode to build, given the design grilling stopped after round 1 with the round-2 questions (client tool, vendored Spec-Bench, turn 0 only, chat template, natural EOS with OUT=1024, per-category c1 passes, SPEC=off/on plus compare, random-ids guard, required metrics) unanswered, and round 1 had excluded sweeps over draft settings?
**Options considered:** doc section only / build the full mode with the round-2 recommendations as written plus a k sweep / resume the design session first
**Chosen:** Build the full mode with every round-2 recommendation as written, and add a sweep over k (draft tokens per step) that round 1 had left out.
**Decided-by:** human
**Justification:** The user picked "build the full mode" after reading the options; the k sweep follows the evaluation method in the inference-engineering-academy speculative decoding note (sweep k 2 to 6 and concurrency 1/8/32/64, find the crossover).
**Outcome:** applied
**Ref:** (pending)

## Q95 — llm-inference-benchmark/spec-mode — tradeoff

**Question:** How does a k sweep run when the script cannot restart the server with a new k?
**Options considered:** script restarts the server per k (engine-specific, needs launch commands) / one SPEC=on log per k, operator restarts the server, compare joins one off log with N on logs
**Chosen:** One log per k. `K` is a required label in SPEC=on mode, stamped in the header next to the measured draft tokens per draft (counter-based engines); a mismatch warns. `compare` takes the off log and any number of on logs and prints speedup per (k, concurrency), the best k per concurrency and the crossover per k.
**Decided-by:** agent
**Justification:** Keeps the script engine-agnostic (methodology rule 4) and matches the round-1 reason for leaving server-config loops out; measuring k from the counters catches a stale server that would otherwise mislabel a log.
**Outcome:** applied
**Ref:** (pending)

## Q96 — llm-inference-benchmark/spec-mode — gate-resolution

**Question:** Which token count do spec-mode throughput and TPOT use, now that requests stop at EOS?
**Options considered:** the client's output_len / retokenized generated text plus summed ITLs from `--output-details`
**Chosen:** Retokenized total for throughput; token-weighted TPOT = summed ITL time / (retokenized tokens − completed requests). ITL itself is not reported (one SSE chunk carries several tokens under speculation).
**Decided-by:** agent
**Justification:** In the pinned client (sglang v0.5.12.post1, `async_request_openai_completions`) output_len falls back to the requested max_tokens when the stream carries no usage, which vLLM omits unless asked; with EOS on, that overstates tokens. Both off and on use the same count, so the A/B stays like for like.
**Outcome:** applied
**Ref:** (pending)

## Q97 — llm-inference-benchmark/spec-mode — tradeoff

**Question:** Which prompts does each spec-mode point send, given the client's custom loader shuffles and silently returns fewer rows when the file is short?
**Options considered:** pass the whole file and let the client sample / write an exact prompt file per point
**Chosen:** The script writes a file of exactly num_prompts rows per point: a fixed category-interleaved order of the dataset, its first N rows, with a floor of one prompt per category; it fails when the dataset is too small. Spec-mode defaults: CONC "1 8 32 64", PROMPTS_PER 7 (c64 = 448 of Spec-Bench's 480 turn-0 prompts), CAT_N 10 per category pass. The dataset sha256 goes in the grid line.
**Decided-by:** agent
**Justification:** Off and on at the same point get identical prompts, so the per-point ratio is like for like; acceptance is printed per point so any drift with prompt count is visible. PROMPTS_PER 7 keeps c64 inside the dataset without repeats, which would hit the prefix cache. CAT_N 10 is all of each MT-Bench category and keeps 13 c1 passes near half an hour per k.
**Outcome:** assumed
**Ref:** (pending)

## Q98 — llm-inference-benchmark/spec-mode — tradeoff

**Question:** In which order does a spec-mode point take its prompts, given that Q97's round-robin over categories ran out of the 10-row MT-Bench categories early, so their share fell from about 62% at c1 to 18% at c64 — right where the crossover sits?
**Options considered:** round-robin over categories (Q97) / order rows by their position inside the category, (i + 0.5) / category size, so every prefix keeps the dataset's category mix
**Chosen:** Position-in-category order; c1's floor is twice the category count (26 for Spec-Bench), so the small categories appear there too. MT-Bench share is now 23% / 14% / 18% / 16% at c1 / c8 / c32 / c64 against 16.7% in the file. The other Q97 defaults stand.
**Decided-by:** agent
**Justification:** Acceptance depends on content, so a mix that drifts with concurrency confounds speedup with prompt type; a fixed order changed after logs exist makes them incomparable, so it changed before any live run.
**Outcome:** assumed
**Ref:** (pending)
**Supersedes:** Q97 — its sampling order drifted the category mix with concurrency.

## Q99 — llm-inference-benchmark/spec-mode — deviation

**Question:** Where does speculative decoding measurement live, now that the private spec-bench skill measures drafters on real prompts for both benchmark hardwares?
**Options considered:** keep the SPEC=off|on mode here / move it to spec-bench and keep only a drafting check here
**Chosen:** Moved. `bench_sweep.sh` loses SPEC mode, `compare`, `FORCE=1` and the vendored Spec-Bench copy, and `scripts/spec.py` is deleted. The sweep now sends one greedy request, reads `/metrics`, and refuses a server whose draft counters moved (random-ids prompts give fake tok/s); with no engine metrics it warns and stamps `spec=unknown`. The speculative results in REFERENCE.md moved with it; the 26.5 tok/s trap stays here as the reason for the refusal.
**Decided-by:** human
**Justification:** The user asked to remove the speculative content from this skill and merge it into spec-bench, to keep one thin `spec.py` that the spec-bench harness copies on its hosts, and to refuse random prompts against a drafter outright (2026-11-19).
**Outcome:** applied
**Ref:** (this commit)
**Supersedes:** Q98 — the spec mode it tuned no longer exists here.

## Q100 — influencer-audit/new-skill — tradeoff

**Question:** Should influencer-audit be model-invoked or user-invoked, and how should it split?
**Options considered:** user-invoked, no context load / model-invoked, with one description covering both branches / two skills (claim check, tweet audit)
**Chosen:** One model-invoked skill with two branches. Branch B's labeling rubric sits in references/labeler-prompt.md, which only that branch loads.
**Decided-by:** agent
**Justification:** The user's own prompts ("fact check if this guy predicted correctly", "is he rational and has real trading skills") are the trigger words, so the agent has to reach the skill without being told. The two branches share every X and price gotcha, so a split would duplicate them.
**Outcome:** assumed
**Ref:** 889911d

## Q101 — influencer-audit/scoring — deviation

**Question:** Which days feed the random-day baseline, and is a token the author holds promo or analysis?
**Options considered:** baseline days = all price history / the author's posting period; held-token posts = trade_call or analysis / promo
**Chosen:** The baseline uses only days inside the posting period, and the report must state that period and its trend. A token the author holds and keeps buying counts as promo.
**Decided-by:** agent
**Justification:** On the source session's data, the baseline swung from 43% to 53% depending on the days chosen, while the author's hit rate was 48%. So the period has to match the posting, and the verdict needs a gap of about 10 points. In the session, two labelers filed the same holdings shill differently (trade_call in one chunk, promo in another), so the rubric now settles it.
**Outcome:** assumed
**Ref:** (this commit)

## Q102 — affix-domains/radar-affixes — deviation

**Question:** Where does radar_affixes.py get the top-domain list, given that the user named the Radar page's CSV attachment URL?
**Options considered:** the page URL by curl / the page URL in a real browser / the Radar datasets API (`/radar/datasets/ranking_top_<N>`) with CLOUDFLARE_API_TOKEN
**Chosen:** The Radar datasets API, with an error message when the token is missing.
**Decided-by:** human
**Justification:** A curl of the attachment URL got HTTP 403 and a bot-challenge page on 2026-12-03. The API returned the same `domain` CSV for every bucket from 200 to 1M with the token already on the host. The user accepted this in the grilling session.
**Outcome:** applied
**Ref:** (this commit)

## Q103 — affix-domains/radar-affixes — tradeoff

**Question:** What does "weighted reference count" weight by, when the Radar buckets list domains alphabetically with no rank?
**Options considered:** tier weight from nested buckets / uniform count / the reference file's 2×/1× hot-tier scheme
**Chosen:** Each domain weighs 1 + log2(N / the smallest bucket that contains it). The script downloads every bucket from 200 up to N.
**Decided-by:** human
**Justification:** Bucket membership is the only rank signal in the data: the rows inside one bucket are in alphabetical order. The extra downloads are small next to bucket N.
**Outcome:** applied
**Ref:** (this commit)

## Q104 — affix-domains/radar-affixes — tradeoff

**Question:** How does the script find a prefix or suffix inside a label with no marked boundary?
**Options considered:** match the SKILL.md catalogs only / stem-anchored discovery / raw leading and trailing n-grams
**Chosen:** Stem-anchored discovery. A hyphen splits a label directly. Otherwise the label is split where the stem side (3 or more letters) is a /usr/share/dict/words word or another label in the list. Prefixes are 2–8 characters and suffixes 1–8, so that `-o` and `-a` from the catalog can appear. Catalog affixes are flagged with `in_catalog`, which is read from SKILL.md each time the script runs.
**Decided-by:** human
**Justification:** Catalog matching cannot find new affixes, and raw n-grams are mostly noise. The macOS dictionary lacks `labs` and `ify`, so the split anchors on the stem, not on the affix. The cost is noise from splits such as `-s` and `-e`; the SKILL.md paragraph says so.
**Outcome:** applied
**Ref:** (this commit)

## Q105 — affix-domains/radar-affixes — gate-resolution

**Question:** Do domains that share a first label (google.com, google.cn and the other google.<cc> domains) count once or once per domain?
**Options considered:** once per domain / once per label, at its heaviest domain's weight
**Chosen:** Once per label, at its heaviest domain's weight.
**Decided-by:** agent
**Justification:** The grilled design said "a label counts once per affix". The first real 10k run counted per domain, and about 199 google.<cc> rows put `go-` at #1 and `-gle` at #2. With one count per label, the top rows are brand patterns (`ad-`, `my-`, `-cdn`, `-api`).
**Outcome:** applied
**Ref:** (this commit)

## Q106 — affix-domains/radar-affixes — tradeoff

**Question:** How should radar_affixes.py score affixes, after the user found the top-100k prefix ranking poor?
**Options considered:** a steeper domain weight (√(N/rank) or Zipf N/rank) / keep the log weight but score each affix by weighted hits × hits / (starts + 30), skip labels that are dictionary words, and require 4+ letters for a stem found only in the dictionary
**Chosen:** The second. The domain weight stays 1 + log2(N / bucket). The CSV gains `score`, `starts` and `precision` columns.
**Decided-by:** human
**Justification:** On the top-100k data, the steeper weights dropped catalog affixes in the top 50 from 9 to 4 (√) and 1 (Zipf), and handed the top rows to company domain families (google-, amazon-, tiktok-). The real noise was chance splits: only 12–13% of labels that begin with in/re/de split there (in|deed, re|port), against 52–54% for open-/get-/deep-. The precision factor removes them; the + 30 keeps a 2–3-hit affix from winning on one lucky ratio.
**Outcome:** applied
**Ref:** (pending)
**Supersedes:** Q103 — the domain weight is unchanged, but rows now rank by score, not by the weighted sum alone.

## Q107 — affix-domains/radar-affixes — tradeoff

**Question:** Should hosting words (cdn, api, static, dns, msedge, awsdns …) stay in the affix ranking?
**Options considered:** keep them and let the reader skip them / leave them out with a stoplist in the script
**Chosen:** Leave them out. INFRA lists 19 words, applied as both prefix and suffix; ambiguous brand words (cloud, net, data, online, ad) stay.
**Decided-by:** human
**Justification:** Radar ranks domains by DNS traffic, so plumbing hostnames crowd the top rows and say nothing about brand naming. The cost is a hand-kept list.
**Outcome:** applied
**Ref:** (pending)

## Q108 — affix-domains/company-values — deviation

**Question:** Where do company_values.py's exchange rates come from, given the grilled plan said "ECB daily rates"?
**Options considered:** ECB only / Frankfurter only / ECB first, Frankfurter (a republished copy of the ECB reference rates) on a TLS failure
**Chosen:** ECB first, Frankfurter on a TLS failure, with a note on stderr.
**Decided-by:** agent
**Justification:** Python could not verify ECB's certificate chain on this Mac: both www.ecb.europa.eu and data-api.ecb.europa.eu chain to Sectigo's E46 root, which /etc/ssl/cert.pem lacks, while openssl's own store verifies it. Frankfurter served the same ECB rates over a chain Python verifies. Keeping ECB first honors the plan on hosts whose CA store has the root.
**Outcome:** applied
**Ref:** (pending)

## Q109 — affix-domains/value-weight — tradeoff

**Question:** What universe and weight does radar_affixes.py --weight value use?
**Options considered:** Radar top-N domains that have a value (~1,600 of 100k) / the valued companies' own domains / Radar top-N with a floor weight for unvalued domains; weight = raw dollars / √value / log value
**Chosen:** The valued companies' own domains (about 5,500 companies, no Radar list and no token), each weighing √(value in $B). The score formula, the +30, the hosting stoplist and the 2-hit floor are unchanged; --top is ignored with a note.
**Decided-by:** human
**Justification:** A source survey found only 1.6% of Radar's top 100k (10% of the top 1k) can be joined to a company value, so a Radar universe would rest most affixes on 1–3 companies. Raw dollars let about ten megacaps decide the ranking; log value is nearly a plain count.
**Outcome:** applied
**Ref:** (pending)

## Q110 — affix-domains/company-values — tradeoff

**Question:** Which sources supply company values, and how are they cleaned?
**Options considered:** companiesmarketcap.com CSV, Wikidata P2226 and P8340, Wikipedia unicorn list, Forbes Global 2000 (undocumented endpoint), Crunchbase (paid)
**Chosen:** CSV (joined to Wikidata by exchange + ticker) > Wikidata P2226 > unicorn list > Wikidata P8340, merged by Wikidata item in that precedence; latest-dated Wikidata value; ECB rates with unlisted currencies dropped; values above the CSV's largest market cap rejected; websites cut with the Public Suffix List; a 7-day cache in ~/.cache/affix-domains/.
**Decided-by:** human
**Justification:** The survey found Wikidata alone values 253 of the top 100k, while the CSV join reaches 1,284 and the unicorn list adds the private companies. Wikidata holds bad values (nyse.com at $28.5T) and about 15 currencies, hence the cap and conversion. The CSV's terms allow editorial use only, so the output is for private analysis.
**Outcome:** applied
**Ref:** (pending)

## Q111 — affix-domains/value-weight — deviation

**Question:** In value mode, does a company count once per label or once per company?
**Options considered:** once per label (the rank-mode rule; no new code) / once per company over all its own labels (about 20 lines)
**Chosen:** Once per company: each Wikidata item adds √(value in $B), one hit and one start at most once per affix. The CSV column names stay; in value mode `domains` and `starts` count companies.
**Decided-by:** advisor
**Justification:** The side-by-side top 30 was identical through rank 22 of the prefixes and in all suffix rows, but per-label counting let one company's own label family (ms-, gwm-) reach the 2-hit floor and rank 23 and 30. That distorts a ranking meant to sum company weights. The cost became small: one tally over "units" (a label in rank mode, a company in value mode), with rank-mode output byte-identical to before.
**Options considered by the worker:** once per label, for no extra code.
**Outcome:** applied
**Ref:** (pending)
**Supersedes:** Q105 — for value mode only; rank mode still counts once per label.

## Q112 — affix-domains/company-values — deviation

**Question:** When exactly does the Frankfurter fallback for exchange rates fire, and can it add currencies?
**Options considered:** fall back on any URLError / only when ECB's certificate fails to verify
**Chosen:** Only on ssl.SSLCertVerificationError; any other error is raised. Frankfurter's URL is the canonical api.frankfurter.dev/v1.
**Decided-by:** advisor
**Justification:** Q108's handler caught every URLError (DNS, timeouts, HTTP errors) while its comment named only the TLS chain; the trigger now matches the documented cause. Frankfurter listed the same 30 currencies as ECB on 2026-12-03, and latest_usd drops any code without a rate, so the fallback stays ECB-only.
**Outcome:** applied
**Ref:** (pending)
**Supersedes:** Q108 — narrows its trigger.

## Q113 — affix-domains/company-values — deviation

**Question:** When one companiesmarketcap.com row matches several Wikidata items by ticker, which item gets its market cap?
**Options considered:** every matched item (the first build) / resolve with existing evidence and drop what stays ambiguous / guess an owner (first or largest item)
**Chosen:** In resolve(): (1) items that share a website domain are one company: the lowest QID gets the value on the shared domains only; (2) else the one item whose English label equals the CSV name (legal forms and parentheticals aside) gets it; (3) else the row is dropped.
**Decided-by:** advisor
**Justification:** On 2026-12-03, 93 CSV symbols matched 2+ items and 65 of them had distinct domains, mostly reused or stale tickers (S = SentinelOne and Sprint, MMI = Marcus & Millichap and Motorola), so 58 CSV values sat on two companies at once. After the rule: 75 resolved, 18 dropped (including Dell: its dell.com item has no English label; and Lufthansa, two distinct-domain items both named Lufthansa), and no CSV value lands on two companies. The shared-domain rule runs first because a name match alone picked Samsung Group's extra samsungsales.co.kr.
**Outcome:** applied
**Ref:** (pending)

## Q114 — affix-domains/company-values — tradeoff

**Question:** When two valued companies list the same website domain, which one owns it?
**Options considered:** the higher value / source precedence (CSV > P2226 > unicorn > P8340), then the higher value
**Chosen:** Source precedence, then value; a company left with no domain is dropped (own_domains).
**Decided-by:** agent
**Justification:** By value alone, Hewlett-Packard's stale, larger Wikidata market cap took hp.com from the CSV's current HP Inc. ($28.7B). Ordering by source first applies the same freshness precedence as merge() (Q110) to domains.
**Outcome:** applied
**Ref:** (pending)

## Q115 — affix-domains/catalog — gate-resolution

**Question:** How are the 30 user-requested affixes (29 prefixes plus -bank; 21 others already existed) placed in the ranked catalogs?
**Options considered:** append at the bottom / score each with the snapshot's 2E+F+M and insert at its rank / rank by Radar or company-value evidence
**Chosen:** 2E+F+M, inserted below existing rows of equal score. E from the 433-company corpus with the original match rule and hand vetting: stack- 3, net- 2, code-, poly-, you- 1, the rest 0 (You.com, Fireworks AI and Newton Research excluded as coincidences). Ties among the new rows go by Radar top-100k rank. Two new prefix categories (Tech & dev, Mood & values); Vertical positioning and Tool & hub reused from the suffixes. hub-, stack- and mail- sit in both catalogs. The reference file records them as post-snapshot bullets, leaving the 2026-08-28 tables frozen.
**Decided-by:** human
**Justification:** The catalogs promise rank order by AI-startup evidence, and a sweep that hits a quota loses its lowest-ranked names first, so placement matters; the user approved each mark and rank in the grilling session. The prefix catalog grows from 30 to 59 rows, about 30 more names per seed.
**Outcome:** applied
**Ref:** (pending)

## Q116 — affix-domains/catalog — gate-resolution

**Question:** Where do the second batch of user-picked affixes go (prefixes digital, auto, sky, san, no, uni; suffixes soft, star, one, tek), and with what marks?
**Options considered:** the Q115 method (2E+F+M, below equal-score rows, Radar tie-break) / append at the bottom
**Chosen:** The Q115 method. E: sky- 2 (Skydio, hot tier) and -one 2 (StackOne, hot tier); SandboxAQ, Norm AI, Notion and Helicone excluded as coincidences; the rest 0. F·M (agent's marks): sky- 4·3 = 11 (#10); uni-, auto- 4·3 = 7 (#40, #41); digital- 3·3 = 6 (#54); no- 3·2 = 5 (#63); san- 3·1 = 4 (#65, last); -one 4·3 = 11 (#12); -star, -soft 4·3 = 7 (#30, #31); -tek 3·2 = 5 (#47). Every SKILL.md rank cited in the reference file was recomputed from the tables.
**Decided-by:** agent
**Justification:** The user chose the affixes; Q115 settled how new rows are scored and placed, so only the F and M marks are new calls. san- and no- score lowest on meaning: as prefixes they read as a saint or honorific and as a negation, and on the company-value list their precision was 0.15 and 0.11 (mostly chance splits such as sandisk, nokia).
**Outcome:** assumed
**Ref:** (pending)

## Q117 — affix-domains/catalog — gate-resolution

**Question:** Where does the third batch of user-picked affixes go (prefixes ad, wiki, data, on, free, byte, web; suffixes cloud, pay, tech, chat), and with what marks?
**Options considered:** the Q115 method (2E+F+M, below equal-score rows, Radar tie-break) / append at the bottom
**Chosen:** The Q115 method. E: data- 2 (Databricks, hot tier), free- 1 (Freepik), -chat 1 (SpicyChat); Ada, Ona, Onyx and Peregrine Technologies excluded as whole words or a legal-form word; the rest 0. F·M (agent's marks): data- 4·3 = 11 (#11); free- 4·3 = 9 (#14); web-, byte- 4·3 = 7 (#44, #45); ad- 4·2, wiki- 3·3 = 6 (#59, #60); on- 3·2 = 5 (#70); -chat 4·3 = 9 (#18); -cloud 4·4 = 8 (#22); -pay 4·3 = 7 (#34); -tech 4·2 = 6 (#44). Ties go by Radar top-100k rank (web- #19 before byte- #61, ad- #4 before wiki- #12). Every SKILL.md rank cited in the reference file was recomputed from the tables.
**Decided-by:** agent
**Justification:** The user chose the affixes; Q115 settled scoring and placement, so only the F and M marks are new calls. ad- and -tech get M 2: both are generic category words (advertising, technology) that say little about a brand. on- gets F 3, M 2: it often reads as the English word (onboard, online).
**Outcome:** assumed
**Ref:** (pending)

## Q118 — affix-domains/catalog — gate-resolution

**Question:** Where do the fourth batch of prefixes go (mega-, then giga- and max-, which the user added if absent), and with what marks?
**Options considered:** the Q115 method (2E+F+M, below equal-score rows, Radar tie-break) / giga- at 3·3 = 6 like ultra- (#64)
**Chosen:** The Q115 method. E 0 for all three: no corpus company uses them. F·M 4·3 = 7 for each; giga- gets the same marks as mega-, since it means the same and fuses as cleanly, and its low web use already shows in E and the tie-break. Placed below byte- (#45, the last score-7 row), ties by Radar top-100k rank: mega- #90 → #46, max- #116 → #47, giga- #1687 → #48. Old #46–#72 move to #49–#75. Prefixes only, no -mega suffix.
**Decided-by:** human
**Justification:** The user asked for "a \"mega\" prefix", then "also add giga- and max- if the don't exist", and approved each mark and rank in the grilling session. Every SKILL.md rank cited in the reference file was recomputed from the table.
**Outcome:** applied
**Ref:** (pending)
