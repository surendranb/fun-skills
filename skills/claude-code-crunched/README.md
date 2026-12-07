# Claude Code Crunched

A year-in-review for Claude Code that's about **you**, not your token count.

It reads your local `~/.claude` logs, has a few subagents label your prompts and corrections, and renders an 8-chapter story page:

1. **Cold open:** the first thing you typed this year.
2. **Where you lived:** the one project that ate your year, and the subagents you briefed and never met.
3. **Your biggest day:** hour by hour.
4. **How you talk:** your catchphrase, and how many times you said thanks (probably zero).
5. **The turn:** did you go from giving orders to asking questions?
6. **Where it breaks:** your most common correction, with real examples.
7. **The rules you wrote:** which of your saved rules actually cut the problem they were written for, tested against a random-date placebo.
8. **Your title.** Plus the one rule you haven't written yet.

Every slide has a **↓ save this card** button that downloads a 1080×1350 PNG. Cards never include your prompt text or project names, so they're safe to post.

## Use

In Claude Code, with this skill installed:

> crunch my Claude Code year

Claude runs `scripts/extract.py`, fans out labeling subagents (Haiku for intent, Sonnet for corrections), then renders `~/claude-crunched/story.html`.

Keys: `↓`/`j` next, `↑`/`k` back, `T` cycles palettes.

## Privacy

- Runs locally. Nothing is uploaded. The page loads two web fonts and one small rendering library ([html-to-image](https://github.com/bubkoo/html-to-image)) from public CDNs; your data never leaves the file.
- The page shows your own prompts on screen. The saved cards strip them.
- Tool results are never read.

## Requirements

Python 3.10+ (standard library only), Claude Code with subagents, a browser.

## Settings

| Env var | Default | What it does |
|---|---|---|
| `CRUNCHED_DIR` | `~/claude-crunched` | where data and the page go |
| `CRUNCHED_TZ_OFFSET` | inferred | your UTC offset in hours, e.g. `5.5` |
| `CRUNCHED_EXCLUDE_SESSION` | the running session | a session id to leave out |

Claude Code keeps full transcripts for `cleanupPeriodDays` (default 30). Raise it if you want next year's run to see the whole year.
