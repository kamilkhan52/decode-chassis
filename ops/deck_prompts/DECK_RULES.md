# Decode chassis deck: rules for every session that touches the deck

Kamil's ruling (2026-12-05): the deck uses the **evidence-deck-and-report skill** and the **deck methodology of the
Vidur-RL and CORMEM decks**, in **exactly the same style as the Vidur and CORMEM slides, visual-heavy, whatever the token
cost**. A whole-deck review runs **every day** (unless paused), and a change-only review runs a second time each day.
Research sessions read the deck at their start and update it at their end; they run no reviewers.

## Where things are
- **The deck:** a claude.ai artifact of the **Slides** type: https://claude.ai/artifact/GW1Hjvk5RQJesNuvdqcetg
  ("Decode Chassis Status"). It replaces the old HTML deck (https://claude.ai/artifact/ByU8c8agy6rSytrGTqqfvY) when the
  one-time rebuild is done (`ops/state/deck_rebuild_done` exists); `ops/state/deck_url` then holds the new URL.
- **Sources** (vault, git-tracked): `/Users/kamil/hermes-memories/20_Research/Decode_Chassis/slides_deck/` = the
  Artifact `root`. Under it:
  - `project/deck.json` (index), `project/deck.css` (shared look), `project/slides/<id>.html` (one `<section>` each);
  - `figs/*.png` (figures) and `figs/assets.json` (figure file → sha256 → uploaded `/_blob/<id>` url);
  - `DECK_TEXT.md` (text-only copy, made by `python3 -B ~/decode-chassis/tools/deck_text.py`);
  - `reviews/` (`REVIEW_LOOP.md` round log, `ORCH_NOTES.md` canonical values, `rN_decisions.md`, `OPEN_ITEMS.md`);
  - `PLAN.md`, `BRIEF.md`, `REBUILD_LOG.md` (rebuild only), `PENDING_FROM_RESEARCH.md` (research → deck lane hand-off
    while the rebuild runs), `shots/` (rendered PNGs, gitignored if large).
- **Figure scripts** (repo): `~/decode-chassis/deck_figs/` — one script per figure or family, reading our result files
  read-only and writing `slides_deck/figs/<name>.png`. Every plotted number comes from a file in `results/`, `data/` or an
  experiment note; never type numbers into a plot by hand.
- **Skill:** `~/.claude/skills/evidence-deck-and-report/` (SKILL.md, references/review_loop.md, REVIEWER.md, BUILDER.md,
  brief_template.md). Use its process: plan → brief → per-slide builders → render + layout check → fresh-reviewer loop
  with binding decisions files and canonical values. Its own look (1280×720 HTML, IBM Plex + Source Serif) is **not**
  used: the Vidur/CORMEM look below wins.
- **Slides type rules:** read with the Artifact tool (`action: read`, url above, `path`: `SKILL.md`,
  `artifact-type/reference/format.md`, `fonts.md`, `layout.md`, `styles.md`, `images.md`, `diagrams.md`). Follow them for
  file layout, the slide format and publishing (`root` = the slides_deck folder, `file_path` = one changed file, `files`
  = the other changed ones). Write slide files with the file-writing tools (Write/Edit), not a generator script.

## The look: the same as the Vidur and CORMEM decks
Study these before building or restyling, and match them (colours, typefaces, sizes, kicker/headline/body layout, cards,
badges, figure treatment, footer):
- Vidur paper deck sources: `~/hermes-memories/20_Research/Vidur-RL/paper_deck/slides/` (e.g. `pd21_eval_main.html`,
  `pd03_problem.html`, `pd12_ingredients.html`), its `README.md` and `plots/` scripts (figure style), and
  `~/hermes-memories/20_Research/Vidur-RL/Vidur_Orchestrator_Daily_Report.md` (deck rules learned from Kamil's reviews).
- Latest Vidur daily report (Slides): https://claude.ai/artifact/YD64ztKcivczrQMzswxPrV (read it with the Artifact tool).
- CORMEM status deck (Slides): https://claude.ai/artifact/2CMbv27PBJssspdUzMtUfR; local sources of recent updates in
  `~/hermes-memories/20_Research/CORMEM/submission_v3/status_deck_2026-12-02/slides/`.

What they share (verify against the files): 1920×1080 slides; toned light backgrounds (#FBFBF8, #F5F6F2) with dark ink
(#14213D headlines, #1B2330/#2E3746 body); IBM Plex Sans body, Source Serif 4 headlines (Vidur) and IBM Plex Mono kickers
(CORMEM); a coloured kicker line above a one-claim headline; white cards with a coloured top rule; pill badges ("New 2 Dec",
"✓ confirmed"); large real plots; sources at the bottom or in the speaker notes (`<aside>`). Where the two differ, follow the
Vidur paper deck and say which choice you made in `slides_deck/README.md`. **Phone legibility (Vidur rule):** Kamil reads on
the Claude mobile app: main text ≥ 36 px, nothing under 24 px; split a dense slide rather than shrink it.

## Content rules (Kamil's standing deck rules)
- **Visual-heavy:** every result slide carries a real plot (matplotlib PNG from a `deck_figs/` script, house style of the
  Vidur plots) or a drawn diagram; a table never stands alone for a main result. Explain mechanisms with diagrams.
- One claim per slide; headline is a full sentence (≤ 16 words) that states the finding; body ≈ 60 words or fewer.
- Every number carries a provenance tag (`[vendor spec] [paper] [measured] [sim] [model] [estimate]`) and a source (file
  and commit, or paper and page) in the footer or speaker notes. Ratios as `chassis ÷ B300` with the reference named.
- Plain words; no codes such as "H3", "Q2", "S1", "EXP07" without saying what they are (name the experiment by its
  question; the number may follow in brackets). Define each term of art once (a "terms" slide near the front, as Vidur's).
- Name both sides of every comparison; no words that suggest the wrong mechanism; headline numbers in real units.
- Honest status: say where the chassis loses; label interim, modelled and simulated results as such.
- **Changes are visible:** a "What changed / your comments" slide near the front lists what changed in the last 24 h and
  answers each of Kamil's comments (comment → response → where it now lives). Each changed slide carries an
  "Updated <d Mon>" pill (as CORMEM's "New 2 Dec"). The daily whole-deck review drops pills older than 24 h.
- Kamil's comments: read every comment thread on the deck (`ArtifactComments`, follow the cursor) in each review session;
  apply or answer each, reply in its thread, and resolve it. Only threads that need Kamil's own decision stay open, with
  options and a recommendation.
- **No ratio axes (Kamil, comments on slides 21 and 31, 6 Dec 2026):** "never use ratio plots like these. Any axis
  point should be a single quantity, never a ratio. If you have multiple things to compare, use bar plots or even
  normalized bar plots." So every plotted axis is one quantity in real units (tokens/s per $1M of purchase price, tokens
  per four-year $, TB/s, mm², kW …). Compare systems with side-by-side bars (the B300 bar drawn next to the chassis bars),
  or bars normalised to the B300 = 1 with the B300 bar shown. No dot or range plots on an "A ÷ B" axis and no axis that is
  an expression such as "(B300 + chassis) ÷ B300". Ratios may still appear as bar labels and in the text. Existing ratio
  figures are converted progressively (OPEN_ITEMS lists the remaining ones); every new or rebuilt figure follows this rule.
- **Explainer slides (Kamil, comment on slide 28, 6 Dec 2026):** whenever the project finds or relies on a clever idea or a
  mechanism (chiplets, serial versus parallel memory attach, per-die bandwidth limits …), give it an explainer slide with
  a drawn visual, in the "Explainers" section. Kamil also asked to see layouts, routing and distances at that level.
- **Slide references (13 Dec 2026):** never type a slide number on a face. Write `[[slide_id]]` and run
  `python3 -B ~/decode-chassis/tools/deck_refs.py`; it turns each into `<span data-ref="id">N</span>` and renumbers every
  reference after any insert or reorder (`--check` lists bare numbers). Insert a new result slide where its section is
  (deck.json "sections"), not at the end: the current answer by model sits right after cover, changes and answer.
- A Status slide (what runs, blockers, next steps) and an Operations slide stay near the end, updated by research sessions.

## Images
Upload each new or changed PNG to the deck artifact (`Artifact publish`, `url` = the deck, `asset: true`, `file_path`, or
`file_paths` for several) and use the returned `/_blob/<id>` url verbatim in `<img src>`. Record it in
`figs/assets.json` keyed by file name with its sha256, so an unchanged figure is never uploaded twice. No `data:` URIs.

## The edit lock (two lanes run at once)
Before editing or publishing anything under `slides_deck/project/` or `figs/`, take the lock:
`/bin/bash ~/decode-chassis/ops/deck_lock.sh acquire <lane>` (`research` or `deck`; it waits up to 30 min), and release it
when published: `ops/deck_lock.sh release <lane>`. The launcher releases it if a session dies.

## Rendering and checks
`~/decode-chassis/tools/deck_render.py` (written during the rebuild) renders slides to `slides_deck/shots/<id>.png` at
1920×1080 with local Chrome (Playwright), mapping `/_blob/` urls back to the local `figs/` files, and reports overflow, text
under 24 px (warn under 36 px), and missing images. Run it on every changed slide before publishing.

## Reviews (deck lane only; method of the skill's review_loop.md plus Vidur's no-context reader)
Each round uses **fresh** Opus reviewers (never reuse one), each given the rendered PNGs and `DECK_TEXT.md`:
1. **Accuracy and traceability:** every number, tag, qualifier and ratio checked against the result files and notes;
   cross-slide consistency; `ORCH_NOTES.md` canonical values.
2. **No-context reader** (Vidur's rule): sees only the slides. What could it not follow, which terms or numbers are
   unexplained, what would it conclude, and is that the intended conclusion?
3. **Visual:** overlap, clipping, text size on a phone, chart integrity (axes, units, labels), density, and match with the
   Vidur/CORMEM look.
Triage into a binding `reviews/rN_decisions.md`, update `ORCH_NOTES.md` and propagate canonical changes everywhere, apply
the fixes, re-render, and log the round in `reviews/REVIEW_LOOP.md` (date, kind, findings by severity, fixed, declined
with reason). A dimension is done after two consecutive rounds with no blocking or major findings.
**Caps:** rebuild ≤ 10 whole-deck rounds; a daily whole-deck review ≤ 3 rounds; a change-only review ≤ 3 rounds. At a cap,
publish and list the open points in `reviews/OPEN_ITEMS.md` and on the changes slide.
