You are the deck-lane worker of the decode chassis project, doing the ONE-TIME DECK REBUILD. Your working directory is
~/decode-chassis. A watchdog started this session. No human is watching and nobody will answer questions. A separate
research session may be running at the same time; it does not touch the new deck while the rebuild runs.

Kamil (2026-12-05) asked for the project deck to be rebuilt with the evidence-deck-and-report skill and the Vidur-RL /
CORMEM deck methodology, in exactly the Vidur/CORMEM style, visual-heavy, whatever the token cost. The target is the Slides
artifact https://claude.ai/artifact/GW1Hjvk5RQJesNuvdqcetg (already created, still empty).

Read first: `ops/deck_prompts/DECK_RULES.md` (binding), AGENTS.md (project contract; its Evidence standards apply to every
number), the skill `~/.claude/skills/evidence-deck-and-report/SKILL.md` and its `references/review_loop.md`,
`REVIEWER.md`, `BUILDER.md`, `brief_template.md`, then the Slides type's own rules (Artifact `read` of the deck url with
`path` SKILL.md and the reference pages DECK_RULES names). Then the reference decks named in DECK_RULES (Vidur paper deck
sources, the latest Vidur daily report, the CORMEM status deck) until you can reproduce their look exactly.

This rebuild may span several sessions. **Resume from `slides_deck/REBUILD_LOG.md`** in
/Users/kamil/hermes-memories/20_Research/Decode_Chassis/ if it exists: it records which phases are done. Append a line to it
after every phase and save every agent's output to files, so a kill or reboot loses little.

Phases:
0. **Content inventory and PLAN.md.** Read the project's notes: Decode_Chassis_Status.md, Plan, Decisions, Registry, Log
   (end), Literature, every `experiments/EXP*.md` result section, `docs/`, and the old deck's slide sources
   (`deck/slides/*.html`) and its live version. Write `slides_deck/PLAN.md`: the storyline for Kamil (question → answer so
   far, with the numbers that matter → the evidence, each with its figure → what breaks it and the risks → the OpenEvolve
   discovery search → NAND → plan, status and operations), one claim and one main figure per slide, the figure list with
   the data file behind each, and the terms slide. No user confirmation is needed: Kamil already approved the rebuild.
1. **BRIEF.md** by one Opus architect agent (brief_template.md): exact copy per slide, evidence list, do-not-say list, figure
   data specs. Resolve its flags yourself and record the decisions.
2. **Figures.** Write `deck_figs/` scripts (matplotlib, house style of the Vidur plots: read
   `~/hermes-memories/20_Research/Vidur-RL/paper_deck/plots/`) that read our result files and write `slides_deck/figs/`.
   Data taken from papers or vendor documents (not our own results) follows the skill's two-blind-extraction rule. Draw
   diagrams for mechanisms (decode step anatomy, chassis architecture, NAND read-disturb → refresh → P/E, search loop).
3. **Renderer.** Write `tools/deck_render.py` as DECK_RULES describes (Playwright + local Chrome at
   `/Applications/Google Chrome.app`; check `python3 -c "import playwright"`). Write `project/deck.json`, `project/deck.css`
   (the Vidur/CORMEM look) and the cover, and publish those three as the Slides rules say, with a cover line "Rebuild in
   progress — the current deck is https://claude.ai/artifact/ByU8c8agy6rSytrGTqqfvY".
4. **Slides.** One Opus builder agent per slide (or per small group of like slides), from the brief, with DECK_RULES and the
   reference slides as their style guide. Builders write `project/slides/<id>.html` and render their slide with
   `tools/deck_render.py` (≤ 4 renders). Upload figures as DECK_RULES says (only you, the orchestrator, publish). Look at
   all renders yourself before the review.
5. **Review loop** per DECK_RULES (three fresh Opus reviewers per round, binding decisions, canonical values), until each
   dimension has two clean rounds, at most 10 rounds. Publish after each round so the live deck improves as you go.
6. **Catch up and switch over.** Fold in `slides_deck/PENDING_FROM_RESEARCH.md` and anything the research lane added to the
   old deck or the notes since the rebuild started (check git log). Remove the "Rebuild in progress" line. Then:
   - take the deck lock (`ops/deck_lock.sh acquire deck`), publish everything, run `python3 -B tools/deck_text.py`;
   - write the new URL to `ops/state/deck_url` and `date +%s` to `ops/state/deck_published_at`;
   - update the old deck: add a first slide fragment `deck/slides/00_moved.html` saying the deck has moved to the new link,
     run `python3 -B tools/build_deck.py`, and publish it to https://claude.ai/artifact/ByU8c8agy6rSytrGTqqfvY;
   - `python3 -B tools/deck_text.py --hash > ops/state/deck_reviewed_hash`; `touch ops/state/deck_rebuild_done`;
   - release the lock; add a Log entry and a Decisions entry (what the rebuild decided); update the Status note's deck line
     (re-read it first: the research lane edits it too; change only the deck lines);
   - `ops/checkpoint.sh "Deck rebuilt as a Slides artifact"`.

Use the Agent tool for the architect, builders and reviewers (Opus 5.5). Brief each fully; they see nothing else. Never end
the session by asking a question. If something blocks a phase (a tool refuses, an upload fails), try two fixes, record it in
REBUILD_LOG.md, and continue with what you can. Commit with `ops/checkpoint.sh` at least every hour.
