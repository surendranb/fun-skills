"""Claude Code Crunched, step 5: render the story page.

Writes $CRUNCHED_DIR/story.html from data/ (stats.json, lenses.json, rules.json,
prompts.jsonl, pushbacks.jsonl). The page stays on your machine. It quotes your own
prompts on screen; the "save this card" PNGs strip every quoted prompt and repo name.
"""
import collections
import datetime as dt
import glob
import html
import json
import os
import re

ROOT = os.path.expanduser(os.environ.get("CRUNCHED_DIR", "~/claude-crunched"))
D = os.path.join(ROOT, "data")
S = json.load(open(os.path.join(D, "stats.json")))
L = json.load(open(os.path.join(D, "lenses.json")))
R = json.load(open(os.path.join(D, "rules.json"))) if os.path.exists(os.path.join(D, "rules.json")) else {"themes": {}, "memories": [], "window_days": 42}
P = [json.loads(l) for l in open(os.path.join(D, "prompts.jsonl"))]
PB = [json.loads(l) for l in open(os.path.join(D, "pushbacks.jsonl"))]
BY = {p["id"]: p for p in P}
Y, W = S["year"], S["window"]
TZL = S.get("timezone", "local")
e = html.escape


def t(pid):
    return BY[pid]["text"]


def count(rx):
    r = re.compile(rx, re.I)
    hits = [p for p in P if r.search(p["text"])]
    return len(hits), len({p["session"] for p in hits}), len({p["month"] for p in hits})


def mon(m):
    return dt.datetime.strptime(m, "%Y-%m").strftime("%B")


THEME = {}
for f in glob.glob(os.path.join(D, "labels", "pushback_*.tsv")):
    for line in open(f):
        a = line.rstrip("\n").split("\t")
        if len(a) >= 2:
            THEME[a[0].strip()] = a[-1].strip().lower()

# ---------- catchphrase: picked only from this safe list, never from raw prompt text ----------
CATCH = [  # (phrase, title, quip, tier): tier 1 = distinctive, 2 = common steering, 3 = generic fallback
    ("take a step back", "Chief\nStep-Backer", "Usually right after Claude got clever.", 1),
    ("go deeper", "Head of\nGoing Deeper", "Shallow was never an option.", 1),
    ("first principles", "First-Principles\nFellow", "Everything gets rebuilt from the ground.", 1),
    ("what do you think", "Head of Second\nOpinions", "You asked. It answered. You decided.", 1),
    ("does that make sense", "VP of Making\nSense", "It usually did.", 1),
    ("are you sure", "Chief Are-You-\nSure Officer", "Confidence was never assumed.", 1),
    ("keep it simple", "Chief\nSimplifier", "Less, but better.", 1),
    ("step by step", "Step-by-Step\nStrategist", "One move at a time.", 1),
    ("one more thing", "Head of One\nMore Thing", "There was always one more.", 1),
    ("make sure", "Head of\nMaking Sure", "Nothing ships unchecked.", 2),
    ("why are you", "Chief Why\nOfficer", "Every action needs a reason.", 2),
    ("i dont want", "Director of\nNot That", "You steer by ruling things out.", 2),
    ("try again", "Director of\nTry Again", "Persistence, quantified.", 2),
    ("keep going", "Director of\nKeep Going", "Momentum is a strategy.", 2),
    ("go ahead", "Chief\nGo-Aheader", "Green lights all year.", 2),
    ("can you check", "Head of\nDouble-Checking", "Trust, then verify.", 2),
    ("let's", "Chief Let's\nOfficer", "Always plural. Always forward.", 3),
    ("can you", "Head of\nCan-You", "Polite. Persistent.", 3),
]


def phrase_rx(ph):
    return r"\b" + re.escape(ph).replace("'", "'?").replace(r"dont", "don'?t") + r"\b"


best = None
for ph, title, quip, tier in CATCH:
    n, ns, nm = count(phrase_rx(ph))
    if ns >= 5 and nm >= 2:
        key = (tier, -ns)
        if best is None or key < best[0]:
            best = (key, (ph, title, quip, ns, nm, n))
best = best[1] if best else ("can you", "Head of\nCan-You", "Polite. Persistent.", 0, 0, 0)
CP, TITLE, QUIP, CP_S, CP_M, CP_N = best
CP_TEXT = CP[0].upper() + CP[1:] + ("." if CP[-1].isalpha() else "")
cp_quote = next((p for p in P if re.search(phrase_rx(CP), p["text"], re.I) and 25 < len(p["text"]) < 110), None)

# ---------- facts ----------
first = P[0]
proj, proj_n = Y["top_projects"][0] if Y["top_projects"] else ("", 0)
proj_pct = round(100 * proj_n / max(1, Y["prompts_typed"]))
days = collections.Counter(p["ts"][:10] for p in P)
big_day, big_n = days.most_common(1)[0]
bd = [p for p in P if p["ts"].startswith(big_day)]
bd_hours = collections.Counter(int(p["ts"][11:13]) for p in bd)
bd_sessions = len({p["session"] for p in bd})
bd_first, bd_last = bd[0]["ts"][11:16], bd[-1]["ts"][11:16]
bd_date = dt.date.fromisoformat(big_day)
bd_weekend = bd_date.weekday() >= 5
bd_quote = (next((p for p in bd if 30 < len(p["text"]) < 90 and "?" in p["text"]), None)
            or next((p for p in bd if 30 < len(p["text"]) < 120), bd[len(bd) // 2]))

great = sum(1 for p in P if re.match(r"\s*great\b", p["text"], re.I))
thanks = count(r"\b(thanks?|thank you|thx|ty)\b")[0]
dont_want = count(r"\bi don'?t want\b")[0]
why_are_you = count(r"\bwhy (are|did) you\b")[0]
arc = L["arc"]
q0, q1 = (arc[0]["q_share"], arc[-1]["q_share"]) if arc else (0, 0)
m0, m1 = (mon(arc[0]["month"]), mon(arc[-1]["month"])) if arc else ("", "")
themes = L["themes"]
total_corr = sum(themes.values())
RT = R["themes"]
YEAR = dt.date.fromisoformat(Y["last"]).year

# ---------- the top correction theme drives chapters 06 and 08 ----------
THEME_COPY = {
    "misread_intent": ("no, I meant…", "“no, I meant”", "times Claude did the wrong thing well.",
                       "Your most common correction isn't about bugs or tone. It's about being understood.",
                       "Before you start, tell me what you think I mean."),
    "scope_creep": ("that's not what I asked", "“not what I asked”", "times Claude did more than you asked.",
                    "Your most common correction is scope. Claude kept building past the brief.",
                    "Answer the question. Don't build until I say build."),
    "process_method": ("wrong file. wrong tool.", "“wrong tool”", "times Claude reached for the wrong file, tool or method.",
                       "Your most common correction is about how, not what.",
                       "Ask me which file or tool before you guess."),
    "unverified_claim": ("did you check that?", "“did you check?”", "times Claude said something it hadn't checked.",
                         "Your most common correction is about truth. Claude sounded sure and wasn't.",
                         "Check the source before you state it."),
    "stopped_short": ("just do it.", "“just do it”", "times Claude handed the work back to you.",
                      "Your most common correction: Claude asked when it could have acted.",
                      "If you can find it out yourself, do it. Don't ask me."),
    "quality_bug": ("it's broken.", "“it's broken”", "times it didn't actually work.",
                    "Your most common correction is the plain kind: it broke.",
                    "Run it before you tell me it works."),
    "framing_tone": ("drop the hedging.", "“drop the hedging”", "times Claude hedged, padded or editorialized.",
                     "Your most common correction is about voice.",
                     "Say the answer first. Cut the caveats."),
    "format_form": ("not like that.", "“not like that”", "times the format was wrong.",
                    "Your most common correction is about shape: wrong format, wrong medium.",
                    "Ask what format I want before you make it."),
    "writing_clarity": ("say it simpler.", "“say it simpler”", "times Claude wrote it too dense.",
                        "Your most common correction is about clarity.",
                        "Short sentences. Plain words."),
    "acted_without_consent": ("I didn't say go.", "“I didn't say go”", "times Claude acted before you said yes.",
                              "Your most common correction is about consent.",
                              "Ask before you do anything I can't undo."),
}
top_theme = max(themes, key=themes.get) if themes else "misread_intent"
top_n = themes.get(top_theme, 0)
TC = THEME_COPY.get(top_theme, THEME_COPY["misread_intent"])


def theme_quotes(theme, k=4):
    rows = [r for r in PB if THEME.get(r["id"]) == theme and 30 < len(r["text"]) < 130]
    seen, out = set(), []
    for r in reversed(rows):
        if r["month"] in seen:
            continue
        seen.add(r["month"])
        out.append(r)
        if len(out) == k:
            break
    return list(reversed(out))


TQ = theme_quotes(top_theme)

# ---------- chapter copy that depends on direction ----------
if q1 >= q0 + 5:
    turn_say = f"In {m0} you mostly told Claude what to do. By {m1}, {q1}% of what you typed was a question."
    turn_dim = "You stopped using it as a pair of hands. You started using it as someone to argue with."
    turn_card = "of my prompts became questions. I stopped giving orders and started arguing."
elif q1 <= q0 - 5:
    turn_say = f"In {m0}, {q0}% of what you typed was a question. By {m1}, only {q1}%."
    turn_dim = "Less debate, more delegation. You knew what you wanted."
    turn_card = "of my prompts were questions. Then I stopped asking and started telling."
else:
    turn_say = f"Your question rate held near {q1}% all year."
    turn_dim = "Steady. Part orders, part arguments."
    turn_card = "of my prompts were questions. Every month. Like clockwork."

BEHAVIOR = ["stopped_short", "acted_without_consent", "scope_creep", "unverified_claim", "process_method", "quality_bug", "misread_intent"]
STYLE = ["framing_tone", "format_form", "writing_clarity"]
LABEL = {"stopped_short": "stopped short", "acted_without_consent": "acted without your OK", "scope_creep": "did more than asked",
         "unverified_claim": "said it without checking", "process_method": "wrong file or tool", "quality_bug": "it broke",
         "misread_intent": "misread what you meant", "framing_tone": "hedged or editorialized", "format_form": "wrong format",
         "writing_clarity": "wrote it too dense"}
tested = {k: v for k, v in RT.items() if v.get("events")}
beh = sorted([k for k in BEHAVIOR if k in tested], key=lambda k: -tested[k]["events"])[:3]
sty = sorted([k for k in STYLE if k in tested], key=lambda k: -tested[k]["events"])[:2]


def held_rate(keys):
    ev = sum(tested[k]["events"] for k in keys)
    return (sum(tested[k]["events_with_drop"] for k in keys) / ev) if ev else None


hb, hs = held_rate(beh), held_rate(sty)
held_total = sum(1 for k in beh + sty if tested[k]["mean_after_per_1k"] < tested[k]["mean_before_per_1k"])
reactive = [k for k, v in RT.items() if v.get("memories") and (v.get("corrections_in_14d_before_first_rule") or 0) >= 3]
with_rules = [k for k, v in RT.items() if v.get("memories")]
preemptive = [k for k, v in RT.items() if v.get("memories") and v.get("corrections_before_first_rule") == 0]
if with_rules and len(reactive) * 2 >= len(with_rules):
    rules_head = "Most of your rules arrived after a bad week."
elif with_rules and len(preemptive) * 2 >= len(with_rules):
    rules_head = "You wrote most of your rules before anything went wrong."
else:
    rules_head = "Some rules came after a bad week. Some you wrote before anything broke."
n_rules = len(R.get("memories", []))
style_rules = sum(RT.get(k, {}).get("memories", 0) for k in STYLE)
beh_rules = sum(RT.get(k, {}).get("memories", 0) for k in BEHAVIOR)
if hb is not None and hs is not None and hb > hs + 0.15:
    rules_say = f"The ones about behavior worked. The ones about style didn't move: {style_rules} rules, same rate."
    rules_card = (f"{style_rules} style rules.", f"Effect: none. The {beh_rules} rules about behavior? Those mostly worked.",
                  "turns out you can't write taste into a config file")
elif hb is not None and hs is not None and hs > hb + 0.15:
    rules_say = "Your style rules landed. The behavior ones keep getting re-taught."
    rules_card = (f"{beh_rules} behavior rules.", "Still re-teaching most of them. The style rules? Those stuck.", "habits are harder than tone")
else:
    rules_say = "Some rules landed, some didn't. The pattern is in the numbers."
    rules_card = (f"{n_rules} rules written.", "Some stuck. Some I keep re-teaching.", "a config file is a diary of things that went wrong")


def spark(hours, lo=None, hi=None):
    lo = min(hours) if lo is None else lo
    hi = max(hours) + 1 if hi is None else hi
    blocks = " ▁▂▃▄▅▆▇█"
    mx = max(hours.values()) or 1
    cells = []
    for h in range(lo, hi):
        v = hours.get(h, 0)
        ch = blocks[max(1, round(v / mx * 8))] if v else " "
        cells.append(f'<span class="sp{" on" if v else ""}" title="{h:02d}:00 — {v} prompts">{ch}</span>')
    axis = "".join(f'<span>{h:02d}</span>' if (h - lo) % 3 == 0 else "<span></span>" for h in range(lo, hi))
    return f'<div class="spark" style="grid-template-columns:repeat({hi - lo},1fr)" aria-label="prompts per hour">{"".join(cells)}</div><div class="spark axis" style="grid-template-columns:repeat({hi - lo},1fr)">{axis}</div>'


def qcols():
    out = []
    for a in arc:
        n = round(a["q_share"] / 10)
        col = "".join('<i>?</i>' for _ in range(n))
        m = dt.datetime.strptime(a["month"], "%Y-%m").strftime("%b")
        out.append(f'<div class="qc"><div class="qs">{col}</div><b>{a["q_share"]}</b><span>{m}</span></div>')
    return '<div class="qrow">' + "".join(out) + "</div>"


def rule_line(sign, theme, verdict_fn):
    v = tested.get(theme)
    if not v:
        return ""
    b, a = v["mean_before_per_1k"], v["mean_after_per_1k"]
    cls = "held" if a < b else "flat noshare"
    return (f'<div class="dl {cls}"><span class="sg">{sign}</span><span class="dn">{e(LABEL[theme])}</span>'
            f'<span class="dv">{b} → {a}</span><span class="dvv">{e(verdict_fn(v))}</span></div>')


def receipts(rung, body):
    return f'<details class="rc"><summary>receipts</summary><p><span class="rg">{rung}</span>{body}</p></details>'


def quote(pid, cls="q"):
    return f'<p class="{cls} private" data-type>{e(t(pid))}</p>'


# ---------- share policy ----------
# The page is what you see; the saved card is what you share. Each element is one of:
#   (default)  shown on page and card: identity, jokes, catchphrase, title, jokes at Claude's expense
#   .private   page only: verbatim prompts and project names (privacy)
#   .noshare   page only: findings about your weaknesses, failed rules, exact working hours,
#              frustration phrases, evidence for a fun label (awkwardness)
#   .shareonly card only: a share-safe line that replaces something marked .noshare
# The card renderer removes .private and .noshare and reveals .shareonly. Keep new copy in these buckets.

chapters = []

# 00 cover
chapters.append(f"""
<section class="ch cover" id="c0">
  <p class="prompt"><span class="caret">›</span> <span data-type>claude --year {YEAR}</span></p>
  <h1><span class="count" data-n="{Y['prompts_typed']}">{Y['prompts_typed']:,}</span> prompts.<br>One person.<br><span class="dim">Here's what you said.</span></h1>
  <p class="foot mono">{e(Y['first'])} → {e(Y['last'])}</p>
</section>""")

# 01 cold open (page only: no share card, its content is a verbatim prompt)
chapters.append(f"""
<section class="ch" id="c1">
  <p class="kick mono">01 · cold open · {e(dt.datetime.fromisoformat(first['ts']).strftime('%b %d, %Y · %H:%M'))} {e(TZL)}</p>
  {quote(first['id'], 'q xl')}
  <p class="say">Your first prompt of the year.</p>
  <p class="say dim">Everything after this started here.</p>
  {receipts('fact', f"First entry in ~/.claude/history.jsonl, prompt {e(first['id'])}.")}
</section>""")

# 02 where you lived
team_row = (f"""<p class="row3"><span class="n count" data-n="{W['agent_calls']}">{W['agent_calls']}</span><span>subagents you briefed in the last {W['days_with_logs']} days alone. A team you never met.</span></p>"""
            if W.get("agent_calls") else "")
chapters.append(f"""
<section class="ch" id="c2">
  <p class="kick mono">02 · where you lived</p>
  <div class="stack">
    <p class="row3"><span class="n count" data-n="{proj_pct}" data-suf="%">{proj_pct}%</span><span>of everything you typed went to one project<span class="private">: <b class="mono hl">{e(proj)}</b></span>.</span></p>
    <p class="row3"><span class="n count" data-n="{Y['multi_day_sessions']}">{Y['multi_day_sessions']}</span><span>threads you came back to on another day. You don't start over. You pick up where you left off.</span></p>
    {team_row}
  </div>
  {receipts('fact', f"Project share over {Y['prompts_typed']:,} typed prompts. Revisited = a session with prompts on 2+ calendar days ({Y['multi_day_sessions']}/{Y['sessions']}). Subagent count only covers the {W['days_with_logs']} days of full transcripts that log retention kept.")}
</section>""")

# 03 biggest day
chapters.append(f"""
<section class="ch" id="c3">
  <p class="kick mono">03 · your biggest day</p>
  <h2 class="big">{bd_date.strftime('%A')}, {bd_date.strftime('%B')} {bd_date.day}.</h2>
  {spark(bd_hours)}
  <p class="say"><span class="count" data-n="{big_n}">{big_n}</span> prompts.<span class="noshare"> {bd_first} to {bd_last}.</span> {bd_sessions} session{'s' if bd_sessions != 1 else ''}.{' On a weekend.' if bd_weekend else ''}</p>
  {quote(bd_quote['id'])}
  {receipts('fact', f"Busiest calendar day by typed prompts, {e(TZL)} ({e(S.get('tz_source', ''))}). Quote is prompt {e(bd_quote['id'])}.")}
</section>""")

# 04 how you talk
thanks_line = "That's the thanks." if great > thanks else ""
chapters.append(f"""
<section class="ch" id="c4">
  <p class="kick mono">04 · how you talk</p>
  <p class="q xl">{e(CP_TEXT)}</p>
  <p class="say">Your catchphrase. {CP_S} sessions, {CP_M} months. {e(QUIP)}</p>
  {quote(cp_quote['id'], 'q sm') if cp_quote else ''}
  <div class="tally">
    <div><span class="n count" data-n="{thanks}">{thanks}</span><span>times you said <b class="mono">thanks</b></span></div>
    <div><span class="n count" data-n="{great}">{great}</span><span>prompts that open with <b class="mono hl">Great.</b> {thanks_line}</span></div>
    <div><span class="n count" data-n="{dont_want}">{dont_want}</span><span>times you said <b class="mono hl">I dont want</b>. You steer by ruling things out.</span></div>
    <div class="noshare"><span class="n count" data-n="{why_are_you}">{why_are_you}</span><span>times you asked <b class="mono hl">why are you</b>.</span></div>
  </div>
  {receipts('fact', f"Catchphrase = the phrase from a fixed list that shows up in the most sessions (5+ sessions, 2+ months). Counts are exact matches over all typed prompts.")}
</section>""")

# 05 the turn
chapters.append(f"""
<section class="ch" id="c5">
  <p class="kick mono">05 · the turn</p>
  <h2 class="big"><span class="count" data-n="{q0}" data-suf="%">{q0}%</span> <span class="dim">→</span> <span class="hl count" data-n="{q1}" data-suf="%">{q1}%</span></h2>
  {qcols()}
  <p class="say">{e(turn_say)}</p>
  <p class="say dim">{e(turn_dim)}</p>
  {receipts('fact → inference', f"Question share = prompts containing '?', per month with 30+ prompts (fact). Model-labeled intent: thinking prompts {L.get('think_h1', 0):.0f}% → {L.get('think_h2', 0):.0f}%, doing prompts {L.get('do_h1', 0):.0f}% → {L.get('do_h2', 0):.0f}%, first half vs second half of the period (inference).")}
</section>""")

# 06 where it breaks
mq = "".join(f'<p class="q stackq" data-type>{e(r["text"])}<span class="qm mono">{e(r["month"])}</span></p>' for r in TQ)
chapters.append(f"""
<section class="ch" id="c6">
  <p class="kick mono">06 · where it breaks</p>
  <div class="mq private" data-safe="{e(TC[0])}">{mq}</div>
  <p class="say"><span class="hl count" data-n="{top_n}">{top_n}</span> {e(TC[2])}</p>
  <p class="say dim noshare">{e(TC[3])}</p>
  {receipts('inference', f"{top_n} of {total_corr} corrections labeled '{e(LABEL.get(top_theme, top_theme))}' by a model reading each correction with your previous prompt. Quotes are verbatim, typos kept.")}
</section>""")

# 07 rules you wrote
held = lambda v: f"held · {v['events_with_drop']} of {v['events']} tested"
flat = lambda v: f"didn't move · {v['events']} tested"
verdict = lambda v: held(v) if v["mean_after_per_1k"] < v["mean_before_per_1k"] else flat(v)
if tested:
    rules_body = f"""<div class="diff mono">
    <p class="dh">rules about what Claude does</p>
    {''.join(rule_line('+' if tested[k]['mean_after_per_1k'] < tested[k]['mean_before_per_1k'] else '~', k, verdict) for k in beh)}
    <p class="dh">rules about how Claude sounds</p>
    {''.join(rule_line('+' if tested[k]['mean_after_per_1k'] < tested[k]['mean_before_per_1k'] else '~', k, verdict) for k in sty) or '<div class="dl flat"><span class="sg">·</span><span class="dn">none written</span></div>'}
  </div>
  <p class="say noshare">{e(rules_say)}</p>
  <p class="say shareonly">{held_total} of my rules actually worked.</p>"""
else:
    rules_head = "You haven't written many rules yet."
    rules_body = '<p class="say">Save feedback memories when you correct Claude, and next year this chapter shows which ones worked.</p>'
chapters.append(f"""
<section class="ch" id="c7">
  <p class="kick mono">07 · the rules you wrote</p>
  <h2 class="mid noshare">{e(rules_head)}</h2>
  <h2 class="mid shareonly">I wrote rules for Claude. Some of them worked.</h2>
  {rules_body}
  {receipts('inference', f"Rules = {n_rules} saved feedback memories, dated by the session that created them. Each rule compared with its own theme: corrections per 1,000 prompts, {R.get('window_days', 42)} days before vs after. Corrections before a rule are its cause, so only post-rule corrections count against it. Counts are small; trust the direction, not the size.")}
</section>""")

# 08 close
title_html = "<br>".join(e(x) for x in TITLE.split("\n"))
chapters.append(f"""
<section class="ch close" id="c8">
  <p class="kick mono">08 · that's the year</p>
  <div class="card">
    <p class="cardk mono">claude code crunched · {YEAR}</p>
    <div><p class="title">{title_html}</p><p class="cardq mono">“{e(CP)}”</p></div>
    <div class="cardg">
      <div><b>{CP_S}</b><span>sessions</span></div>
      <div><b>{CP_M}</b><span>months</span></div>
      <div><b>{thanks}</b><span>thanks</span></div>
    </div>
  </div>
  <p class="say noshare">One rule you haven't written yet:</p>
  <p class="q noshare" data-type>{e(TC[4])}</p>
  {receipts('hypothesis', f"'{e(LABEL.get(top_theme, top_theme))}' is your top correction ({top_n}). Test: add the line to CLAUDE.md for a month, re-run this skill and compare the rate.")}
</section>""")

# ---------- share cards (fallback drawing): aggregates only, never prompt text or project names ----------
CARDS = {
    0: {"name": "prompts", "kick": f"my {YEAR} with claude code", "big": [f"{Y['prompts_typed']:,} prompts."],
        "big2": "Zero thank-yous." if thanks == 0 else f"{thanks} thank-yous.",
        "sub": f"I opened {great} prompts with “Great.” instead." if great > thanks else "Claude knows what it did."},
    2: {"name": "team", "kick": "where i lived", "big": [f"{proj_pct}%"],
        "sub": "of everything I typed went to one project.", "foot2": f"{Y['multi_day_sessions']} threads I came back to the next day."},
    3: {"name": "biggest-day", "kick": "my biggest day with claude", "big": [f"{bd_date.strftime('%A')}."],
        "sub": f"{bd_date.strftime('%B')} {bd_date.day}. {big_n} prompts." + (" A weekend, obviously." if bd_weekend else ""),
        "spark": [bd_hours.get(h, 0) for h in range(min(bd_hours), max(bd_hours) + 1)]},
    4: {"name": "catchphrase", "kick": "my catchphrase", "big": [f"“{CP_TEXT}”"], "sub": f"{CP_S} sessions. {CP_M} months. {QUIP}",
        "foot2": f"thanks × {thanks}   ·   great × {great}   ·   i dont want × {dont_want}"},
    5: {"name": "the-turn", "kick": "the turn", "big": [f"{q0}% → {q1}%"], "sub": turn_card, "qs": [a["q_share"] for a in arc]},
    6: {"name": "where-it-breaks", "kick": "where it breaks", "big": [f"{top_n}"], "mono": "› " + TC[0], "sub": TC[2]},
    7: {"name": "rules", "kick": "the rules i wrote", "big": [f"{held_total} rules"], "sub": "that actually worked."},
    8: {"name": "title", "kick": f"claude code crunched · {YEAR}", "big": TITLE.split("\n"), "title": True,
        },
}


def save_btn(i):
    spec = dict(CARDS[i], year=YEAR, id=f"c{i}")
    return f"<button class=\"savecard\" type=\"button\" data-card='{html.escape(json.dumps(spec), quote=True)}'>↓ save this card</button>"


if not tested or held_total == 0:
    CARDS.pop(7, None)
for i in CARDS:
    chapters[i] = chapters[i].replace("</section>", f"  {save_btn(i)}\n</section>")

nav = "".join(f'<a href="#c{i}" aria-label="chapter {i}"></a>' for i in range(len(chapters)))

CSS = r"""
:root{--ink:#0D0D0B;--ink2:#151512;--paper:#EDEBE4;--mute:#6E6B63;--line:#24231f;--hl:#D4F25A;--hl-ink:#1a1f05}
*{box-sizing:border-box;margin:0}
html{scroll-snap-type:y mandatory;scroll-behavior:smooth;background:var(--ink)}
body{background:var(--ink);color:var(--paper);font:400 18px/1.45 "Schibsted Grotesk",ui-sans-serif,system-ui,sans-serif;-webkit-font-smoothing:antialiased}
body::before{content:"";position:fixed;inset:0;pointer-events:none;z-index:50;opacity:.07;mix-blend-mode:overlay;
 background-image:url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='160' height='160'><filter id='n'><feTurbulence type='fractalNoise' baseFrequency='.9' numOctaves='3' stitchTiles='stitch'/></filter><rect width='100%' height='100%' filter='url(%23n)'/></svg>")}
.mono,.q,.kick,.prompt,.foot,.diff{font-family:"JetBrains Mono",ui-monospace,Menlo,monospace}
.ch{min-height:100vh;scroll-snap-align:start;padding:12vh max(9vw,calc((100vw - 1180px)/2)) 12vh;display:flex;flex-direction:column;justify-content:center;gap:28px;position:relative;width:100%}
.ch+.ch{border-top:1px solid var(--line)}
.kick{font-size:12px;letter-spacing:.14em;text-transform:uppercase;color:var(--mute)}
.prompt{font-size:clamp(18px,2vw,24px);color:var(--hl)}
.caret{color:var(--mute)}
h1{font:800 clamp(56px,9.5vw,150px)/.92 "Schibsted Grotesk",sans-serif;letter-spacing:-.045em}
.big{font:800 clamp(52px,8.5vw,136px)/.95 "Schibsted Grotesk",sans-serif;letter-spacing:-.04em}
.mid{font:700 clamp(34px,4.6vw,64px)/1.02 "Schibsted Grotesk",sans-serif;letter-spacing:-.03em;max-width:18ch}
.dim{color:var(--mute)}
.hl{color:var(--hl)}
.q{color:var(--hl);font-size:clamp(22px,2.6vw,34px);line-height:1.3;max-width:34ch;font-weight:500}
.q{position:relative}.q::before{content:"›";color:var(--mute);position:absolute;left:-1.1em;top:0}
.q.xl{font-size:clamp(34px,5.4vw,78px);line-height:1.08;letter-spacing:-.02em;max-width:22ch}
.q.sm{font-size:clamp(15px,1.4vw,18px);max-width:70ch;opacity:.85}
.say{font-size:clamp(20px,2vw,28px);line-height:1.3;max-width:38ch;font-weight:500}
.say.dim{font-weight:400}
.stack{display:flex;flex-direction:column;gap:3.5vh}
.row3{display:grid;grid-template-columns:minmax(150px,22vw) 1fr;align-items:center;gap:4vw;font-size:clamp(19px,1.8vw,26px);max-width:1100px}
.row3 .n{font:800 clamp(56px,7.5vw,116px)/1 "Schibsted Grotesk",sans-serif;letter-spacing:-.04em}
.row3:first-child .n{color:var(--hl)}
.spark{display:grid;grid-template-columns:repeat(16,1fr);font:400 clamp(36px,5.4vw,84px)/1 "JetBrains Mono",monospace;color:#3b3a34;max-width:1000px}
.spark .on{color:var(--hl)}
.spark.axis{font-size:11px;color:var(--mute);margin-top:-18px}.spark>span{text-align:center}
.tally{display:grid;grid-template-columns:repeat(4,1fr);gap:2.4vw;max-width:1200px;margin-top:2vh}
.tally>div{border-top:1px solid var(--line);padding-top:14px;display:flex;flex-direction:column;gap:6px;font-size:15px;color:#bdb9ae}
.tally .n{font:800 clamp(40px,4.4vw,64px)/1 "Schibsted Grotesk",sans-serif;color:var(--paper);letter-spacing:-.03em}
.qrow{display:grid;grid-template-columns:repeat(11,1fr);gap:6px;max-width:1000px;align-items:end;height:20vh;margin-top:1vh}
.qc{display:flex;flex-direction:column;align-items:flex-start;gap:6px;height:100%;justify-content:flex-end}
.qs{display:flex;flex-direction:column-reverse;align-items:center;line-height:.78}
.qs i{font:700 clamp(16px,2.1vw,30px)/.8 "JetBrains Mono",monospace;font-style:normal;color:#4a4840}
.qc:last-child .qs i{color:var(--hl)}
.qc b{font:500 12px "JetBrains Mono",monospace;color:var(--paper)}
.qc span{font:400 11px "JetBrains Mono",monospace;color:var(--mute);text-transform:uppercase}
.mq{display:flex;flex-direction:column;gap:2vh}
.stackq{font-size:clamp(18px,2vw,28px);position:relative}
.stackq:nth-child(1){opacity:.38}.stackq:nth-child(2){opacity:.55}.stackq:nth-child(3){opacity:.75}
.qm{font-size:11px;color:var(--mute);margin-left:14px;letter-spacing:.1em}
.diff{max-width:980px;font-size:clamp(14px,1.45vw,19px);border:1px solid var(--line);background:var(--ink2);padding:22px 24px;border-radius:6px}
.dh{color:var(--mute);font-size:12px;letter-spacing:.12em;text-transform:uppercase;margin:12px 0 6px}
.dh:first-child{margin-top:0}
.dl{display:grid;grid-template-columns:22px 1fr auto auto;gap:18px;padding:7px 0;align-items:baseline}
.dl .dv{font-variant-numeric:tabular-nums}
.dl .dvv{color:var(--mute);font-size:.85em}
.dl.held .sg,.dl.held .dn{color:var(--hl)}
.dl.flat{color:#9a968b}.dl.flat .dn{text-decoration:line-through;text-decoration-color:#4a4840}
.card{width:min(560px,100%);aspect-ratio:1.2;background:var(--hl);color:var(--hl-ink);border-radius:14px;padding:30px;display:flex;flex-direction:column;justify-content:space-between;box-shadow:0 30px 80px -30px rgba(212,242,90,.35);}
.cardk{font-size:11px;letter-spacing:.16em;text-transform:uppercase}
.title{font:800 clamp(44px,5.6vw,76px)/.9 "Schibsted Grotesk",sans-serif;letter-spacing:-.045em}
.cardg{display:grid;grid-template-columns:repeat(3,1fr);gap:10px;border-top:1.5px solid var(--hl-ink);padding-top:14px}
.cardq{font-size:20px;margin-top:14px;opacity:.75}.cardmode .cardq{font-size:30px}.shareonly{display:none}.cardmode .shareonly{display:block!important}.cardmode .noshare{display:none!important}.cardmode .dh:has(+ .dh),.cardmode .dh:last-child{display:none!important}.cardmode .cardg{display:none!important}.cardmode .cardq{display:none!important}.cardmode .card{position:relative;justify-content:center}.cardmode .card .cardk{position:absolute;top:30px;left:30px}
.cardg b{display:block;font:800 26px/1 "Schibsted Grotesk",sans-serif;letter-spacing:-.02em}
.cardg span{font:500 11px/1.2 "JetBrains Mono",monospace}
.foot{font-size:12px;color:var(--mute);letter-spacing:.04em}
.rc{max-width:720px;font-size:13px;color:var(--mute)}
.rc summary{cursor:pointer;font:500 11px "JetBrains Mono",monospace;letter-spacing:.14em;text-transform:uppercase;list-style:none;display:inline-block;border-bottom:1px dotted var(--mute)}
.rc summary::-webkit-details-marker{display:none}
.rc[open] summary{color:var(--paper)}
.rc p{margin-top:10px;line-height:1.55}
.rg{font:600 10px "JetBrains Mono",monospace;text-transform:uppercase;letter-spacing:.1em;color:var(--ink);background:var(--mute);padding:2px 6px;border-radius:3px;margin-right:8px}
nav{position:fixed;right:22px;top:50%;transform:translateY(-50%);display:flex;flex-direction:column;gap:10px;z-index:20}
nav a{width:6px;height:6px;border-radius:50%;background:#3b3a34;display:block;transition:all .3s}
nav a.on{background:var(--hl);height:22px;border-radius:3px}
[data-type].typing::after{content:"▍";color:var(--hl);animation:blink 1s steps(1) infinite;margin-left:2px}
@keyframes blink{50%{opacity:0}}
.reveal>*{opacity:0;transform:translateY(14px);transition:opacity .7s ease,transform .7s ease}
.reveal.in>*{opacity:1;transform:none}
.reveal.in>*:nth-child(2){transition-delay:.12s}.reveal.in>*:nth-child(3){transition-delay:.24s}.reveal.in>*:nth-child(4){transition-delay:.36s}.reveal.in>*:nth-child(5){transition-delay:.48s}.reveal.in>*:nth-child(6){transition-delay:.6s}

/* ---- duotone chapters (default). Press T to toggle back to terminal. ---- */
.ch{background:var(--bg,var(--ink));color:var(--paper);transition:background .4s}
html[data-pal="duo"] .ch+.ch{border-top:0}
html[data-pal="duo"] #c1{--bg:#2B3BFF;--paper:#F4F1EA;--hl:#FFD23F;--mute:#9FA7FF;--line:#4654ff}
html[data-pal="duo"] #c2{--bg:#FF5A36;--paper:#1A0F0A;--hl:#1A0F0A;--mute:#8c2a14;--line:#e04a28}
html[data-pal="duo"] #c2 .row3:first-child .n{color:#FFF1DC}
html[data-pal="duo"] #c2 .hl{color:#FFF1DC}
html[data-pal="duo"] #c3{--bg:#14002F;--paper:#F4EAFE;--hl:#FF4FD8;--mute:#8B78B0;--line:#2a1250}
html[data-pal="duo"] #c3 .spark{color:#33215a}
html[data-pal="duo"] #c4{--bg:#D4F25A;--paper:#121405;--hl:#2B3BFF;--mute:#5E6B1F;--line:#b5d13f}
html[data-pal="duo"] #c4 .tally>div{color:#2f3510}
html[data-pal="duo"] #c5{--bg:#F4F1EA;--paper:#121210;--hl:#2B3BFF;--mute:#8A857A;--line:#ddd8cc}
html[data-pal="duo"] #c5 .qs i{color:#cfc9bb}
html[data-pal="duo"] #c6{--bg:#E8173A;--paper:#FFF3E8;--hl:#FFD23F;--mute:#FFB3A8;--line:#f2405f}
html[data-pal="duo"] #c6 .stackq{opacity:1!important;color:#FFC4B8}
html[data-pal="duo"] #c6 .stackq:last-child{color:var(--hl)}
html[data-pal="duo"] #c6 .stackq::before{color:#FF8E80}
html[data-pal="duo"] #c7{--bg:#0E3B2E;--paper:#E9F5EE;--hl:#7CF2B4;--mute:#6FA08C;--line:#1f5443;--ink2:#0a2c22}
html[data-pal="duo"] #c7 .dl.flat{color:#6FA08C}
html[data-pal="duo"] #c7 .dl.flat .dn{text-decoration-color:#6FA08C}
html[data-pal="duo"] #c8{--bg:#0D0D0B}
html[data-pal="duo"] #c8 .card{background:linear-gradient(135deg,#D4F25A 0%,#D4F25A 55%,#7CF2B4 100%)}
html[data-pal="duo"] .rg{color:var(--bg,var(--ink))}
nav{mix-blend-mode:difference}nav a{background:#777}nav a.on{background:#fff}
.palhint{position:fixed;left:22px;bottom:18px;z-index:20;font:500 11px "JetBrains Mono",monospace;letter-spacing:.12em;text-transform:uppercase;color:#fff;mix-blend-mode:difference;opacity:.55}

/* ---- warm palettes: one family across all chapters ---- */
html[data-pal="marigold"]{--w-bg:#F6EFE3;--w-ink:#2A1E14;--w-o:#E8692C;--w-g:#5E8A3A;--w-y:#EDB93E}
html[data-pal="terracotta"]{--w-bg:#EFE4D2;--w-ink:#2B1D16;--w-o:#C4553B;--w-g:#5C7A4E;--w-y:#F0B03A}
html[data-pal="citrus"]{--w-bg:#FFF8EC;--w-ink:#23201C;--w-o:#FF7A1A;--w-g:#3F9142;--w-y:#FFD43B}
html[data-pal="dusk"]{--w-bg:#1E1611;--w-ink:#F3E6D3;--w-o:#F26B3A;--w-g:#6E8A43;--w-y:#F5C451}
html:is([data-pal="marigold"],[data-pal="terracotta"],[data-pal="citrus"],[data-pal="dusk"]){background:var(--w-bg)}
html:is([data-pal="marigold"],[data-pal="terracotta"],[data-pal="citrus"],[data-pal="dusk"]) body{background:var(--w-bg)}
html:is([data-pal="marigold"],[data-pal="terracotta"],[data-pal="citrus"],[data-pal="dusk"]) .ch{
  --bg:var(--w-bg);--paper:var(--w-ink);--hl:var(--w-o);
  --mute:color-mix(in srgb,var(--paper) 55%,var(--bg));--line:color-mix(in srgb,var(--paper) 14%,var(--bg));
  --ink2:color-mix(in srgb,var(--paper) 6%,var(--bg));border-top:0}
html:is([data-pal="marigold"],[data-pal="terracotta"],[data-pal="citrus"],[data-pal="dusk"]) :is(#c1,#c6){--bg:var(--w-o);--paper:#1d130c;--hl:#FFF6E6}
html[data-pal="dusk"] :is(#c1,#c6){--paper:#1d130c;--hl:#FFF0D6}
html:is([data-pal="marigold"],[data-pal="terracotta"],[data-pal="citrus"],[data-pal="dusk"]) #c4{--bg:var(--w-y);--paper:#22190c;--hl:#22190c}
html:is([data-pal="marigold"],[data-pal="terracotta"],[data-pal="citrus"],[data-pal="dusk"]) :is(#c3,#c7){--bg:var(--w-g);--paper:#FBF5E8;--hl:var(--w-y)}
html:is([data-pal="marigold"],[data-pal="terracotta"],[data-pal="citrus"]) #c8{--bg:var(--w-ink);--paper:var(--w-bg);--hl:var(--w-y)}
html:is([data-pal="marigold"],[data-pal="terracotta"],[data-pal="citrus"],[data-pal="dusk"]) .ch .spark{color:color-mix(in srgb,var(--paper) 22%,var(--bg))}
html:is([data-pal="marigold"],[data-pal="terracotta"],[data-pal="citrus"],[data-pal="dusk"]) .ch .qs i{color:color-mix(in srgb,var(--paper) 22%,var(--bg))}
html:is([data-pal="marigold"],[data-pal="terracotta"],[data-pal="citrus"],[data-pal="dusk"]) .ch .qc:last-child .qs i{color:var(--hl)}
html:is([data-pal="marigold"],[data-pal="terracotta"],[data-pal="citrus"],[data-pal="dusk"]) .ch .tally>div{color:color-mix(in srgb,var(--paper) 80%,var(--bg))}
html:is([data-pal="marigold"],[data-pal="terracotta"],[data-pal="citrus"],[data-pal="dusk"]) .ch .row3:first-child .n{color:var(--hl)}
html:is([data-pal="marigold"],[data-pal="terracotta"],[data-pal="citrus"],[data-pal="dusk"]) .ch .dl.flat{color:var(--mute)}
html:is([data-pal="marigold"],[data-pal="terracotta"],[data-pal="citrus"],[data-pal="dusk"]) .ch .dl.flat .dn{text-decoration-color:var(--mute)}
html:is([data-pal="marigold"],[data-pal="terracotta"],[data-pal="citrus"],[data-pal="dusk"]) .ch .stackq{opacity:1;color:color-mix(in srgb,var(--hl) 78%,var(--bg))}
html:is([data-pal="marigold"],[data-pal="terracotta"],[data-pal="citrus"],[data-pal="dusk"]) .ch .stackq:last-child{color:var(--hl)}
html:is([data-pal="marigold"],[data-pal="terracotta"],[data-pal="citrus"],[data-pal="dusk"]) .card{background:linear-gradient(135deg,var(--w-y) 0%,var(--w-y) 50%,var(--w-o) 100%);box-shadow:0 30px 80px -30px color-mix(in srgb,var(--w-o) 60%,transparent)}
html:is([data-pal="marigold"],[data-pal="terracotta"],[data-pal="citrus"],[data-pal="dusk"]) .rg{color:var(--bg)}
html:is([data-pal="marigold"],[data-pal="terracotta"],[data-pal="citrus"]) body::before{opacity:.05;mix-blend-mode:multiply}

.savecard{align-self:flex-start;font:500 11px "JetBrains Mono",monospace;letter-spacing:.14em;text-transform:uppercase;color:var(--paper);background:transparent;border:1px solid color-mix(in srgb,var(--paper) 45%,transparent);border-radius:999px;padding:9px 14px;cursor:pointer;transition:background .2s,color .2s}
.savecard:hover{background:var(--paper);color:var(--bg,var(--ink))}
.savecard[disabled]{opacity:.5;cursor:wait}

.cardhold{position:fixed;left:-20000px;top:0;width:1080px;height:1350px;overflow:hidden;pointer-events:none}
.cardmode{position:relative!important;width:1080px!important;height:1350px!important;min-height:0!important;max-width:none!important;padding:110px 96px 150px 120px!important;justify-content:center!important;gap:30px!important;border:0!important}
.cardmode>*{opacity:1!important;transform:none!important}
.cardmode .private,.cardmode .rc,.cardmode .savecard,.cardmode .foot{display:none!important}
.cardmode h1{font-size:118px}.cardmode .big{font-size:118px}.cardmode .mid{font-size:76px}
.cardmode .q{font-size:42px}.cardmode .q.xl{font-size:92px}.cardmode .say{font-size:38px;max-width:none}
.cardmode .row3{grid-template-columns:300px 1fr;font-size:32px}.cardmode .row3 .n{font-size:120px}
.cardmode .tally{grid-template-columns:1fr 1fr;gap:34px 40px}.cardmode .tally>div{font-size:24px}.cardmode .tally .n{font-size:80px}
.cardmode .spark{font-size:80px}.cardmode .qrow{height:300px}.cardmode .diff{font-size:24px}
.cardmode .card{width:100%}.cardmode .title{font-size:110px}
.cardmode .kick{font-size:20px}.cardmode .big{font-size:104px}.cardmode .spark.axis{font-size:18px;margin-top:-4px}.cardmode .diff{font-size:20px}.cardmode .dl{gap:14px}
.cardmode .cardstamp{position:absolute;left:120px;bottom:70px;font:500 22px "JetBrains Mono",monospace;letter-spacing:.14em;text-transform:uppercase;color:var(--mute)}
.cardmode .safeline{color:var(--hl);font-size:56px}
@media (prefers-reduced-motion:reduce){.reveal>*{opacity:1;transform:none;transition:none}html{scroll-behavior:auto}}
@media (max-width:760px){.ch{padding:12vh 20px 9vh 40px}.row3{grid-template-columns:1fr;gap:4px}.tally{grid-template-columns:1fr 1fr}.cardg{grid-template-columns:1fr 1fr}.spark{font-size:26px}.qrow{height:26vh}nav{right:8px}.dl{grid-template-columns:18px 1fr;}.dl .dv,.dl .dvv{grid-column:2}}
"""

JS = r"""

(()=>{
 const W=1080,H=1350,P=96;
 const css=(el,p)=>getComputedStyle(el).getPropertyValue(p).trim();
 function wrap(ctx,text,maxW){const words=text.split(' ');const lines=[];let cur='';for(const w of words){const t=cur?cur+' '+w:w;if(ctx.measureText(t).width>maxW&&cur){lines.push(cur);cur=w}else cur=t}if(cur)lines.push(cur);return lines}
 function fit(ctx,lines,weight,family,maxW,start,min){let size=start;for(;size>min;size-=4){ctx.font=`${weight} ${size}px ${family}`;if(lines.every(l=>ctx.measureText(l).width<=maxW))break}return size}
 async function draw(spec,sec){
  await Promise.all([document.fonts.load('800 100px "Schibsted Grotesk"'),document.fonts.load('500 40px "Schibsted Grotesk"'),document.fonts.load('500 30px "JetBrains Mono"')]).catch(()=>{});
  const bg=getComputedStyle(sec).backgroundColor, fg=getComputedStyle(sec).color, hl=css(sec,'--hl')||fg;
  const c=document.createElement('canvas');c.width=W;c.height=H;const x=c.getContext('2d');
  const SANS='"Schibsted Grotesk", system-ui, sans-serif', MONO='"JetBrains Mono", ui-monospace, monospace';
  if(spec.title){x.fillStyle=bg;x.fillRect(0,0,W,H);const g=x.createLinearGradient(0,0,W,H);g.addColorStop(0,css(document.documentElement,'--w-y')||'#D4F25A');g.addColorStop(.55,css(document.documentElement,'--w-y')||'#D4F25A');g.addColorStop(1,css(document.documentElement,'--w-o')||'#7CF2B4');x.fillStyle=g;x.beginPath();x.roundRect(48,48,W-96,H-96,36);x.fill();}
  else{x.fillStyle=bg;x.fillRect(0,0,W,H);}
  const ink=spec.title?'#1d140c':fg, accent=spec.title?'#1d140c':hl;
  x.textBaseline='alphabetic';
  // kicker
  x.fillStyle=ink;x.globalAlpha=.6;x.font=`500 26px ${MONO}`;x.fillText(spec.kick.toUpperCase().split('').join(' '),P,P+40);x.globalAlpha=1;
  // big
  const bigSize=fit(x,spec.big,800,SANS,W-2*P,spec.title?200:260,60);
  x.font=`800 ${bigSize}px ${SANS}`;x.fillStyle=spec.title?ink:accent;
  let y=spec.title?H*0.42:P+80+bigSize*0.95;
  for(const l of spec.big){x.fillText(l,P-4,y);y+=bigSize*0.92}
  if(spec.big2){x.fillStyle=ink;const s2=fit(x,[spec.big2],800,SANS,W-2*P,120,40);x.font=`800 ${s2}px ${SANS}`;x.fillText(spec.big2,P-2,y+s2*0.1);y+=s2*1.1}
  if(spec.mono){x.font=`500 54px ${MONO}`;x.fillStyle=accent;x.fillText(spec.mono,P,y+30);y+=100}
  // charts
  if(spec.spark){const n=spec.spark.length,mx=Math.max(...spec.spark),bw=(W-2*P)/n,ch=220,base=y+ch+20;x.fillStyle=accent;spec.spark.forEach((v,i)=>{if(!v)return;const h=Math.max(10,v/mx*ch);x.fillRect(P+i*bw+6,base-h,bw-12,h)});y=base+40}
  if(spec.qs){const n=spec.qs.length,cw=(W-2*P)/n;x.font=`700 40px ${MONO}`;spec.qs.forEach((q,i)=>{const k=Math.round(q/10);x.fillStyle=i===n-1?accent:ink;x.globalAlpha=i===n-1?1:.28;for(let j=0;j<k;j++)x.fillText('?',P+i*cw,y+260-j*34);x.globalAlpha=1});y+=300}
  // sub
  if(spec.sub){x.fillStyle=ink;x.font=`500 46px ${SANS}`;const lines=wrap(x,spec.sub,W-2*P);let yy=Math.max(y+40,spec.title?H*0.58:y+40);for(const l of lines){x.fillText(l,P,yy);yy+=58}y=yy}
  // stats (title card)
  if(spec.stats){const sy=H-P-150;x.strokeStyle=ink;x.lineWidth=3;x.beginPath();x.moveTo(P,sy);x.lineTo(W-P,sy);x.stroke();const cw=(W-2*P)/spec.stats.length;spec.stats.forEach(([v,l],i)=>{x.fillStyle=ink;x.font=`800 64px ${SANS}`;x.fillText(v,P+i*cw,sy+80);x.font=`500 24px ${MONO}`;x.fillText(l,P+i*cw,sy+118)})}
  // footer
  if(!spec.title){if(spec.foot2){x.fillStyle=ink;x.globalAlpha=.75;x.font=`500 28px ${MONO}`;const fl=wrap(x,spec.foot2,W-2*P);let fy=H-P-60-(fl.length-1)*38;for(const l of fl){x.fillText(l,P,fy);fy+=38}x.globalAlpha=1}
   x.fillStyle=ink;x.globalAlpha=.5;x.font=`500 22px ${MONO}`;x.fillText(`CLAUDE CODE CRUNCHED · ${spec.year}`,P,H-P+10);x.globalAlpha=1}
  return c;
 }
 async function renderSlide(sec,spec){
  if(!window.htmlToImage) throw new Error('html-to-image not loaded');
  const clone=sec.cloneNode(true); clone.classList.add('cardmode','in');
  clone.querySelectorAll('[data-full]').forEach(el=>{el.textContent=el.dataset.full;el.classList.remove('typing')});
  clone.querySelectorAll('.count[data-n]').forEach(el=>{el.textContent=(+el.dataset.n).toLocaleString()+(el.dataset.suf||'')});
  clone.querySelectorAll('.private[data-safe]').forEach(el=>{const p=document.createElement('p');p.className='q safeline';p.textContent=el.dataset.safe;el.after(p)});
  clone.querySelectorAll('.private,.noshare').forEach(el=>el.remove());
  const stamp=document.createElement('p');stamp.className='cardstamp';stamp.textContent=`claude code crunched · ${spec.year}`;clone.appendChild(stamp);
  const hold=document.createElement('div');hold.className='cardhold';hold.appendChild(clone);document.body.appendChild(hold);
  try{ await document.fonts.ready;
    return await window.htmlToImage.toBlob(clone,{width:1080,height:1350,pixelRatio:1,backgroundColor:getComputedStyle(sec).backgroundColor});
  } finally { hold.remove(); }
 }
 window.__crunchedRender=renderSlide;
 document.querySelectorAll('.savecard').forEach(b=>b.addEventListener('click',async()=>{
  b.disabled=true;const old=b.textContent;b.textContent='making…';
  try{const spec=JSON.parse(b.dataset.card);const sec=b.closest('.ch');
   let blob=null; try{blob=await renderSlide(sec,spec)}catch(err){console.warn('[crunched] slide render failed, using drawn card',err)}
   const done=bl=>{const a=document.createElement('a');a.href=URL.createObjectURL(bl);a.download=`crunched-${spec.year}-${spec.name}.png`;document.body.appendChild(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(a.href),4000);b.textContent='saved ✓';setTimeout(()=>{b.textContent=old;b.disabled=false},1600)};
   if(blob) done(blob); else (await draw(spec,sec)).toBlob(done,'image/png');}
  catch(e){console.error('[crunched] card failed',e);b.textContent=old;b.disabled=false}
 }));
 window.__crunchedDraw=draw;
})();
(()=>{
 try{const p=localStorage.getItem('pal'); if(p){document.documentElement.dataset.pal=p;}}catch(_){}
 const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
 const chs=[...document.querySelectorAll('.ch')], dots=[...document.querySelectorAll('nav a')];
 chs.forEach(c=>c.classList.add('reveal'));
 const typeEl=(el,delay)=>{ if(el.dataset.done) return; el.dataset.done=1;
   const nodes=[...el.childNodes]; const txt=nodes.filter(n=>n.nodeType===3).map(n=>n.textContent).join('');
   const tail=nodes.filter(n=>n.nodeType===1); if(reduce||!txt.trim()) return;
   el.dataset.full=txt; el.textContent=''; el.classList.add('typing'); let i=0;
   const step=()=>{ el.textContent=txt.slice(0,++i); if(i<txt.length) setTimeout(step, 16+Math.random()*34);
     else { el.classList.remove('typing'); tail.forEach(n=>el.appendChild(n)); } };
   setTimeout(step,delay); };
 const countEl=el=>{ if(el.dataset.done) return; el.dataset.done=1; const n=+el.dataset.n, suf=el.dataset.suf||'';
   if(reduce||!n){return;} const t0=performance.now(), dur=1100;
   const f=t=>{ const k=Math.min(1,(t-t0)/dur), v=Math.round(n*(1-Math.pow(1-k,3)));
     el.textContent=v.toLocaleString()+suf; if(k<1) requestAnimationFrame(f); }; requestAnimationFrame(f); };
 const io=new IntersectionObserver(es=>es.forEach(en=>{ if(!en.isIntersecting) return; const c=en.target;
   c.classList.add('in'); const i=chs.indexOf(c); dots.forEach((d,j)=>d.classList.toggle('on',i===j));
   c.querySelectorAll('[data-type]').forEach((el,k)=>typeEl(el,350+k*900));
   c.querySelectorAll('.count').forEach(countEl); }),{threshold:.45});
 chs.forEach(c=>io.observe(c));
 addEventListener('keydown',ev=>{ const i=dots.findIndex(d=>d.classList.contains('on'));
   if(['ArrowDown','j','PageDown',' '].includes(ev.key)){ev.preventDefault(); chs[Math.min(chs.length-1,i+1)].scrollIntoView();}
   if(ev.key==='t'||ev.key==='T'){ const h=document.documentElement, L=['marigold','terracotta','citrus','dusk','duo','term'];
     h.dataset.pal=L[(L.indexOf(h.dataset.pal)+1)%L.length];  try{localStorage.setItem('pal',h.dataset.pal)}catch(_){} }
   if(['ArrowUp','k','PageUp'].includes(ev.key)){ev.preventDefault(); chs[Math.max(0,i-1)].scrollIntoView();} });
})();
"""

page = f"""<!doctype html><html lang="en" data-pal="marigold"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Claude Code Crunched</title>
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<script src="https://cdn.jsdelivr.net/npm/html-to-image@1.11.11/dist/html-to-image.js"></script>
<link href="https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;500;600&family=Schibsted+Grotesk:wght@400;500;700;800&display=swap" rel="stylesheet">
<style>{CSS}</style></head><body>
<nav>{nav}</nav>
{''.join(chapters)}
<script>{JS}</script></body></html>"""
open(os.path.join(ROOT, "story.html"), "w").write(page)
print("wrote", os.path.join(ROOT, "story.html"), "| catchphrase:", CP, "| top correction:", top_theme)
