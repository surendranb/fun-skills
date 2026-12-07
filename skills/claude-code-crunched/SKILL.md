---
name: claude-code-crunched
description: A year-in-review of how you work with Claude Code, built from your own local logs. Reads ~/.claude, has subagents label your prompts and corrections, and renders a quirky 8-chapter story page (your first prompt, biggest day, catchphrase, the turn from orders to questions, where it breaks, which of your rules actually worked) with a "save this card" button on each slide. Everything stays on your machine. Use when someone asks for their Claude Code wrapped, crunched, year in review, recap, or stats about how they use Claude Code.
tags: [claude-code, year-in-review, wrapped, analytics, fun, local-first]
---

# Claude Code Crunched

Your year with Claude Code, told through what you typed. Not tokens and streaks: how you talk, where it breaks, and which of your rules actually stuck.

## Ground rules

- **Local only.** Read `~/.claude` on this machine. Never upload, post or send anything from it. The page is a local file.
- **Never print prompt text in chat.** The data holds the user's raw prompts. Report counts and file paths, not contents.
- **Never read tool results.** The scripts skip them; do not open transcripts to look at them.
- **What you see is not what you share.** The page can hold awkward findings; the saved card must be fun to post. See *Share policy* below. Do not weaken it.
- Output goes to `$CRUNCHED_DIR` (default `~/claude-crunched`). Scripts live in this skill's `scripts/` folder. Run every script with `python3 -I`.

## Steps

### 1. Extract (deterministic, ~10 s)

```bash
python3 -I scripts/extract.py
```

Prints prompt count, span, inferred timezone and the excluded session (the one running this skill). If the timezone looks wrong, ask the user for their UTC offset and re-run with `CRUNCHED_TZ_OFFSET=<hours>`.

If `full transcripts` is under ~60 days, tell the user once: Claude Code prunes transcripts after `cleanupPeriodDays` (default 30). The year view still works from the prompt index; raising that setting gives next year's run more depth. Do not change their settings yourself.

### 2. Make batches

```bash
python3 -I scripts/make_batches.py
```

Prints one line per labeling job: `intent_N`, `pushback_N`, and `memories` (if they have saved feedback memories).

### 3. Label with subagents (parallel)

Dispatch **one subagent per job, all in one message**, using the prompt for its kind in `references/labeling.md`:

- `intent_*` → model `haiku`
- `pushback_*` and `memories` → model `sonnet`

Fill `{BATCH}` and `{OUT}` with absolute paths under `$CRUNCHED_DIR/data/`. Wait for all to finish.

### 4. Check labels

```bash
python3 -I scripts/check_labels.py
```

If it lists batches to re-run, dispatch those again (same prompt). Spot-check 5 rows of one pushback file against its batch: labels should follow the meaning, not keywords. If a batch looks keyword-labeled, re-run it with `sonnet`.

### 5. Analyze and render

```bash
python3 -I scripts/lenses.py
python3 -I scripts/rules.py
python3 -I scripts/story.py
open "$CRUNCHED_DIR/story.html"   # macOS; xdg-open on Linux
```

### 6. Hand it over

Tell the user, in a few lines:
- where the page is, and that it's local
- their catchphrase, top correction theme and the turn (e.g. 37% → 58% questions)
- keys: ↓/j next, ↑/k back, **T** cycles palettes (marigold, terracotta, citrus, dusk, duotone, terminal)
- each slide's **↓ save this card** downloads a 1080×1350 PNG that is safe to post

## What the chapters show

| # | Chapter | Source |
|---|---|---|
| 0 | Cover: prompts, one person | prompt index |
| 1 | Cold open: your first prompt (page only, no card) | prompt index |
| 2 | Where you lived: top project share, threads revisited, subagents briefed | prompt index + transcripts |
| 3 | Biggest day: hour-by-hour bars | prompt index |
| 4 | How you talk: catchphrase (from a fixed safe list), thanks vs "Great." | exact phrase counts |
| 5 | The turn: question share by month | `?` share + model intent labels |
| 6 | Where it breaks: top correction theme, 4 real examples (page only) | model-labeled corrections |
| 7 | The rules you wrote: which saved rules cut their own correction rate | dated memories vs corrections, with a random-date placebo |
| 8 | Title card + the one rule you haven't written yet | all of the above |

## Share policy

Each slide has a **↓ save this card** button. The card is the slide, minus anything private or awkward. `story.py` tags every element:

| Tag | Page | Card | Used for |
|---|---|---|---|
| (none) | yes | yes | identity, jokes, catchphrase, title, jokes at Claude's expense |
| `.private` | yes | no | verbatim prompts, project names |
| `.noshare` | yes | no | findings about the person's weaknesses, rules that didn't work, exact working hours, frustration phrases, evidence for a fun label |
| `.shareonly` | no | yes | a share-safe line that replaces a `.noshare` one |

Slide 01 has no card (its content is a verbatim prompt). Slide 07 has a card only if at least one rule worked. Slide 08's card is the title alone.

The test for any new element: *would the person hesitate to post this?* If yes, tag it `.noshare`.

## Method notes (for the receipts)

- A rule only counts against corrections **after** it was saved. Corrections before a rule are its cause.
- Memory dates come from the session that created them; otherwise the file date.
- Timezone is inferred from the quietest 5 hours (assumed ~00:30–05:30 local) unless `CRUNCHED_TZ_OFFSET` is set.
- Small counts: the page says "trust the direction, not the size". Keep that.
