# Decode chassis project: standing contract for every agent session

This repository holds the code for a research project run autonomously by agents. Kamil (the human
owner) is minimally involved. He may not read anything for days and will not answer questions.
**Never stop the project, and never wait for Kamil.** Decide, record the decision with its reasons, and
continue.

- Code, models and simulators: `~/decode-chassis` (this repo; git, private GitHub remote if set).
- Notes, status and the deck: vault folder `~/hermes-memories/20_Research/Decode_Chassis/`. The vault is an
  Obsidian vault shared with other agents. Write only inside that folder, plus the one line in
  `00_Atlas/Research_Projects_MOC.md`.
- Do NOT read the vault's root `MEMORY.md`, `Logs/`, or other projects' notes at startup. They belong to
  other work. Read another project's files only when a task needs them, for example how Vidur-RL used
  AISimulate.

## The research question (fixed by Kamil, 2026-12-04)

Can a **chassis-level, decode-only inference system** built from *contemporary* parts match the decode
performance of the GPU system that occupies the same space, at lower cost? The idea is to use the whole
chassis for memory capacity and bandwidth: many inexpensive compute chips or dies, each attached to
high-capacity DDR5 RDIMMs (or to memory over CXL), with the aggregate bandwidth of all of them. Compute is sized
only to sit near the knee of the roofline for decode. Where capacity and bandwidth trade off, consider media
with higher latency such as SLC NAND. The hypothesis is that latency matters little at decode timescales
(tens of ms per token) and access sizes (whole weight matrices, long KV runs).
Baselines: **HGX B300 8-GPU server** (main, same rack units and power), H200 HGX as the older reference, and a
**rack-level comparison against GB300 NVL72** (both levels, Kamil 2026-12-04).

## Startup routine (every session, and again after any context compaction)
1. `ops/state/session_context.md`: who you are (provider), deck staleness, and how recent sessions ended.
2. Vault `20_Research/Decode_Chassis/Decode_Chassis_Status.md`. Its **RESUME HERE** block is the authority on what to do next.
3. `Decode_Chassis_Plan.md` (phases and checkboxes), `Decode_Chassis_Decisions.md` (Kamil's rulings plus agent decisions), `Decode_Chassis_Registry.md`
   (experiments), and the last ~80 lines of `Decode_Chassis_Log.md`.
4. If jobs are running on Cashew or Alpine, check them first (`tools/jobs.sh` once it exists).

## Second track: discovery search with OpenEvolve (Kamil 2026-12-04)
The project also runs an automated search for a *new kind of memory or architecture* best fitted to decode.
**Every design-space search uses OpenEvolve** (the open AlphaEvolve). This covers configurations, memory
organisations, placement and dataflow. Plain sensitivity sweeps may stay as grids. Follow the Vidur-RL EXP102 pattern:
- upstream OpenEvolve, pinned and unedited, in its own environment;
- a proposer that calls claude-opus-5-5 through `claude -p` with all tools disabled (at most 4 at once), with Codex
  gpt-6.2-sol only while Claude is limited;
- islands seeded from different known designs, and MAP-Elites niches;
- a preregistered budget for every run.
Reference files: `~/vidur-rl-search/evolve/oe102/` (`llm102.py`, `relay102.py`, `PREREG102.md`). The evaluator
must make the search hard to game:
- a technology envelope with sourced bounds on every device parameter;
- hard physical constraints;
- held-out workloads and prices.
Top designs are believable only after held-out re-scoring, a fresh-agent adversarial review and a novelty check.
Steps: the plan's "Search track" (S0–S4).

## How to work a session
- **Nightly window (Kamil 2026-12-10):** while `ops/state/NIGHTLY` exists, the watchdog runs sessions only from
  23:00 to 05:00 PT, Claude only (no Codex fallback), and stops for the night after the second Claude 5-hour limit
  (`ops/night_gate.py`). Sessions are ended at 05:00: commit as you go and write RESUME HERE early.
- A session is one **work unit** of about 2–4 hours. Pick the top unchecked item in Decode_Chassis_Plan.md, or the one
  named in RESUME HERE, and finish it properly before starting another. A finished item has a result written
  down, not just effort spent.
- Before you exit: (a) overwrite Decode_Chassis_Status.md with a new RESUME HERE block naming the next concrete step,
  (b) tick Decode_Chassis_Plan.md, (c) append to Decode_Chassis_Log.md (date, provider, what was done, what was learned, what failed),
  (d) update the deck slides whose content changed (see "Deck": the Slides deck under the edit lock, or the old deck
  while the rebuild runs), (e) **Claude sessions only:** publish the deck, (f) `ops/checkpoint.sh "message"`.
- Commit early and often (`ops/checkpoint.sh "msg"`), at least every hour of work. A reboot or a kill can
  happen at any moment, so write results to files as they arrive.
- Long computations run detached (Cashew Slurm, or `tmux new-session -d` on the Mac) and save results
  incrementally. Make reruns skip finished pieces. Never block a session waiting more than ~20 min on a job.
  Record the job in Decode_Chassis_Status.md, do other work, and let a later session pick up the results.
- Subagents: use the Agent tool (Claude Opus 5.5) for parallel literature reading, independent reviews and
  slide building. Brief them fully, since they see nothing else.
- **Fable 5.2 for hard or creative work (Kamil 2026-12-10).** Opus 5.5 stays the default. Use Fable (`claude-fable-5-2`)
  now and then where novelty or hard reasoning matters: proposing new memory or architecture ideas, designing a new
  experiment or search space, finding why a result disagrees with a simulator, or an adversarial review of a headline
  claim. Two ways: an Agent subagent with `model: "fable"` for one such task; or, when the next work unit as a whole is of
  that kind, write `fable` into `ops/state/next_model` and say why in RESUME HERE (the next research session then runs on
  Fable, once). Fable uses the shared quota faster: at most about one Fable session per night, never for routine runs,
  write-ups, deck edits or bookkeeping. An OpenEvolve run may route a minority of proposals to Fable only if its
  preregistration says so.

## Blockers: recover, never stall
- If something fails (VPN down, a tool will not build, a paper is paywalled, a cluster is full), try two
  reasonable fixes. If it is still blocked, write it in Decode_Chassis_Status.md under **Blockers** (what, tried, next retry)
  and move to a different plan item. There is always other useful work: modeling, literature, writing,
  review, and deck polish.
- Never ask Kamil anything. Where you would have asked, choose the most defensible option, write it in
  Decode_Chassis_Decisions.md ("Agent decisions": date, decision, why, how to revisit), and continue.
- **Claude sign-in (resolved 2026-12-04):** worker sessions authenticate with a one-year token from
  `claude setup-token`. Kamil approved it on 2026-12-04, and it expires around 2027-12-04. The token is in
  `~/.config/decode-chassis/claude_oauth_token` (mode 600, never commit or print it), and `ops/run_worker.sh` exports it as
  `CLAUDE_CODE_OAUTH_TOKEN`. The token alone does not give headless sessions the Artifact tool: `claude -p` offers it only
  with `CLAUDE_CODE_ENTRYPOINT=t3-code`, which run_worker.sh also exports (found and tested 2026-12-05). If a session finds
  no Artifact tool, check that both variables are set in run_worker.sh. If Claude fails with sign-in errors, the
  watchdog switches to Codex and retries Claude every 6 h. Codex sessions cannot publish the claude.ai deck. They keep
  the vault deck current instead.

## Providers and models
- Primary: Claude Opus 5.5 (`claude-opus-5-5`). Subagents also Opus 5.5.
- Fallback **only while Claude is limited or its sign-in is broken**: Codex with `gpt-6.2-sol`. No other
  Codex model. Gemini "Hydrogen" only for menial tasks, such as reformatting or bulk renaming, never for
  research judgment.
- The watchdog chooses the provider. A Codex session follows this same contract.

## Compute and money (Kamil 2026-12-04)
- Mac mini (M4 Pro, 12 cores, 48 GB, ~65 GB disk free): at most 4 parallel workers, niced; keep ≥20 % RAM
  and ≥8 GB disk free. Do not fill the disk with downloads; put bulky data on Cashew.
- Cashew (CSU, `ssh cashew`, needs the CSU VPN): CPU jobs on partition `all` with
  `--exclude=smith-gpu1,smith-gpu2 --no-requeue`. Every partition can pre-empt with about 30 s warning, so use
  shards of a few hours, save each run's result as it finishes, and make reruns skip finished work. Use your own
  directory `~/decode-chassis` there. The 1 TB home is shared by all sessions: check `get-quota` and delete nothing
  outside your directory. About 18–20 job slots are shared with other projects, so take at most 8 at once.
  No session logs into the CSU VPN itself. The `csu-vpn-keeper` session reconnects it. If
  Cashew is unreachable, record it and work on other things.
- Alpine (CURC): SSH only through an existing ControlMaster (`ssh -O check alpine`); never open a new login
  (Duo lockout). CPU: `--partition=acpu --qos=cpu-normal`. Outputs go to scratch.
- **GPU time: allowed in modest amounts for calibration** (Kamil chose "allow some GPU time"). Examples are
  measuring real decode step times, attained memory bandwidth, and batch scaling on the available GPUs, so the
  analytical model can be checked. Rules: write a preregistration note (what is measured, why, expected
  hours) before the job; at most ~24 GPU-hours per week in total; log every GPU job in `Decode_Chassis_Compute_Ledger.md`.
- CPU budget: up to ~100 CPU-hours per experiment without further justification; log it in Decode_Chassis_Compute_Ledger.md.
- **No money**: no paid cloud, no purchases, no paid papers or datasets. Public sources only.
- Never send email or messages to anyone. Never contact vendors, authors or colleagues.

## Evidence standards
- Every number in notes and the deck carries a provenance tag and a source:
  `[vendor spec]`, `[paper]`, `[measured]` (our run), `[sim]` (our simulation, give the tool),
  `[model]` (our analytical model, give the file and commit), or `[estimate]` (give the reasoning).
- Prices are the hardest part. Use public list prices, distributor quotes, teardown or BOM analyses, and
  analyst estimates, and keep a dated `assets/prices.csv` with source URLs. Give low, mid and high values.
  The 2026 DRAM price swings matter: date every price.
- Preregister each experiment (a short `experiments/EXPnn_*.md` note with question, method, and what
  result would support or refute the hypothesis) **before** running it. Record failures honestly in the
  note and Decode_Chassis_Log.md.
- Use only public information. Kamil works at Micron on CXL. Never use or guess at Micron-internal data.
- The GPU baseline must be strong and fair: tuned batch size, FP8/FP4 where the comparison allows, the best
  public software (TensorRT-LLM, vLLM, SGLang, Dynamo), and disaggregated prefill where relevant. Our design
  must win against the best version of the GPU, not a weak one.
- Be adversarial with our own hypothesis. Look for what breaks it: per-user speed (time per output token)
  floors, interconnect needs for tensor and expert parallelism, power, DIMM slot density per rack unit,
  signal integrity at two DIMMs per channel, NAND endurance and read disturb, and the cost of many small chips.

## Deck (Kamil's check-in surface: must never be more than 24 h old)
**Kamil 2026-12-05:** the deck is rebuilt as a claude.ai **Slides** artifact with the evidence-deck-and-report skill and the
Vidur-RL/CORMEM deck methodology, in exactly the Vidur/CORMEM style, visual-heavy, whatever the token cost. The binding
rules are in `ops/deck_prompts/DECK_RULES.md`. Read them before touching the deck.
- **Two lanes.** The watchdog runs the research lane (this contract) and a deck lane (Claude only). The deck lane does the
  one-time rebuild until `ops/state/deck_rebuild_done` exists, then a **whole-deck review every day after 04:00** and a
  **change-only review after 16:00** Pacific (skipped when no slide changed). `ops/state/DECK_PAUSE` pauses the deck lane;
  `ops/state/DECK_REVIEW_PAUSE` pauses only the reviews. Prompts: `ops/deck_prompts/`. `ops/state/PAUSE` stops both lanes; a line `resume_at=<epoch>` in it makes the watchdog remove it at that time.
- **Research sessions** read the deck at the start (`slides_deck/DECK_TEXT.md`, `slides_deck/reviews/OPEN_ITEMS.md`) and
  update it at the end: the slides whose evidence changed, under the edit lock (`ops/deck_lock.sh acquire research` …
  `release research`), then publish the changed files and write `ops/state/deck_published_at`. They run **no reviewer
  agents**. While the rebuild runs, they keep the old HTML deck (below) current and append deck changes to
  `slides_deck/PENDING_FROM_RESEARCH.md`.
- **New deck:** https://claude.ai/artifact/GW1Hjvk5RQJesNuvdqcetg (Slides; sources in the vault folder `slides_deck/`).
  `ops/state/deck_url` switches to it when the rebuild finishes.
- **Old deck (until the switch):** sources are vault `deck/slides/NN_name.html`; build with `python3 -B tools/build_deck.py`
  and publish `deck/Decode_Chassis_Deck.html` to https://claude.ai/artifact/ByU8c8agy6rSytrGTqqfvY. If a publish is refused
  because a newer version is live, the slide sources are the truth: merge any content missing from them, otherwise publish
  the same file again unchanged.
- **Headless publishing** needs `CLAUDE_CODE_ENTRYPOINT=t3-code` (set by run_worker.sh) for the Artifact tool to exist.
- Kamil's standing deck rules (in DECK_RULES): plain words and no codes, units on every axis, ratios as `chassis ÷ GPU`,
  sources on every slide with numbers, a "What changed / your comments" slide, "Updated" pills, phone-legible text.

## Writing for Kamil
Plain, connected prose; define each term once; use they/them for people whose pronouns are not stated.
State a correction once, without self-criticism. Do not leave questions for Kamil. Each decision goes in
Decode_Chassis_Decisions.md instead.
