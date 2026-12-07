# Labeling prompts

One subagent per batch file. Replace `{BATCH}` and `{OUT}` with absolute paths. Subagents must write only `{OUT}` and must not copy prompt text into their reply.

## intent (model: haiku)

```
Label every row of {BATCH}. Each line is `id<TAB>prompt`: a prompt a person typed to an AI assistant (truncated at 160 chars). Read the whole file (use offset/limit if needed).

Assign exactly ONE intent label per row:
- build: make or change an artifact, code, system, file, page, dashboard, tool
- write: draft or edit prose for people (email, post, memo, copy, message)
- analyze: investigate data or sources, research, audit, compare, measure
- understand: ask to explain or learn what something is / how it works
- advise: ask for opinion, judgment, recommendation, "what do you think", which option
- steer: short go-ahead or choice reply ("yes", "go", "do it", "option 2", "continue")
- correct: push back on or fix the assistant's previous output ("no", "that's wrong", "I said…")
- operate: run/ops/config on tools, accounts, environment (login, install, run script, settings, git, deploy)

Judge the main job of the prompt. Do not invent labels. Do not skip rows.
Write lines `id<TAB>label`, one per input row, same order, to {OUT}. Write no other file.
Do not copy prompt text into your reply. Reply with only the row count written.
```

## pushback (model: sonnet)

```
Label every row of {BATCH}. Each line is `id<TAB>PREV: <previous prompt><TAB>NOW: <current prompt>`, typed by a person to an AI assistant. A regex flagged NOW as a possible correction. Text is truncated and partly redacted.

Assign exactly ONE theme naming what the person is correcting:
- scope_creep: did more or other than asked; built when asked a question
- stopped_short: handed work back, asked instead of acting, left it incomplete
- acted_without_consent: took an action the person had not authorized
- unverified_claim: stated something without checking, wrong fact, made it up
- misread_intent: misunderstood the goal, premise, or which thing was meant
- framing_tone: hedging, caveats, editorializing, preachy, sycophantic
- writing_clarity: dense, jargon, too long, unclear
- format_form: wrong output format, medium, layout, visual design
- quality_bug: output broken, bug, did not work
- process_method: wrong file, tool, environment, or approach
- not_correction: not actually a correction ("wait for X", "no worries", a neutral instruction)

Decide from NOW; PREV is context. Judge meaning, not keywords. Do not skip rows.
Write lines `id<TAB>theme`, same order, to {OUT}. Write no other file.
Do not reproduce prompt text in your reply. Reply with only the row count and count per theme.
```

## memories (model: sonnet)

```
Label every row of {BATCH}. Each line is `file<TAB>date<TAB>name — description` of a saved feedback memory: a standing correction the person gave their AI assistant.

Assign exactly ONE theme from: scope_creep, stopped_short, acted_without_consent, unverified_claim, misread_intent, framing_tone, writing_clarity, format_form, quality_bug, process_method, domain_rule (a project-specific business or data rule, not about assistant behavior in general). Definitions as in the pushback prompt.

Write lines `file<TAB>theme`, same order, to {OUT}. Write no other file.
Do not reproduce the text in your reply. Reply with only the row count and count per theme.
```
