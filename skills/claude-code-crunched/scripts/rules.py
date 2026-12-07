"""Claude Code Crunched, step 4: dated rule analysis (corrections -> rule -> after).

Rules come into existence because of corrections, so a correction only
counts against a rule if it happened after that rule existed.
Writes data/rules.json. Imported numbers are rendered by build.py.
"""
import collections
import datetime as dt
import glob
import json
import os
import random
import re

ROOT = os.path.expanduser(os.environ.get("CRUNCHED_DIR", "~/claude-crunched"))
D = os.path.join(ROOT, "data")
CLAUDE = os.path.expanduser("~/.claude")
WIN = 42  # days before/after each memory


def day(ts):
    return dt.date.fromisoformat(ts[:10])


P = [json.loads(l) for l in open(os.path.join(D, "prompts.jsonl"))]
PB = [json.loads(l) for l in open(os.path.join(D, "pushbacks.jsonl"))]
MEM = [m for m in json.load(open(os.path.join(D, "memories.json"))) if m["type"] == "feedback"]
theme = {}
for f in glob.glob(os.path.join(D, "labels", "pushback_*.tsv")):
    for line in open(f):
        a = line.rstrip("\n").split("\t")
        if len(a) >= 2:
            theme[a[0]] = a[1]
mtheme = {}
_mp = os.path.join(D, "labels", "memories.tsv")
if os.path.exists(_mp):
    mtheme = dict(l.rstrip("\n").split("\t")[:2] for l in open(_mp) if "\t" in l)

START, END = day(P[0]["ts"]), day(P[-1]["ts"])
prompts_per_day = collections.Counter(day(p["ts"]) for p in P)
corr = collections.defaultdict(list)  # theme -> [date]
for r in PB:
    t = theme.get(r["id"])
    if t and t != "not_correction":
        corr[t].append(day(r["ts"]))

# memory date = first prompt of the session that created it
sess_first = {}
for line in open(os.path.join(CLAUDE, "history.jsonl"), errors="ignore"):
    try:
        r = json.loads(line)
    except Exception:
        continue
    if r.get("sessionId") and r.get("timestamp"):
        d = dt.datetime.fromtimestamp(r["timestamp"] / 1000).date()
        sess_first[r["sessionId"]] = min(sess_first.get(r["sessionId"], d), d)

mems = []
for m in MEM:
    f = glob.glob(os.path.join(CLAUDE, "projects", m["project"], "memory", m["file"]))
    txt = open(f[0], errors="ignore").read() if f else ""
    o = re.search(r"originSessionId:\s*([0-9a-f-]{36})", txt)
    if o and o.group(1) in sess_first:
        d, src = sess_first[o.group(1)], "session"
    else:
        d, src = dt.date.fromisoformat(m["date"]), "file mtime"
    mems.append({"file": m["file"], "name": m["name"], "theme": mtheme.get(m["file"], "?"), "date": d, "src": src})


def rate(t, a, b):
    """corrections on theme t per 1k prompts in [a, b)."""
    n = sum(v for k, v in prompts_per_day.items() if a <= k < b)
    k = sum(1 for x in corr[t] if a <= x < b)
    return (1000 * k / n if n else None), k, n


def event(t, d):
    before = rate(t, d - dt.timedelta(days=WIN), d)
    after = rate(t, d + dt.timedelta(days=1), d + dt.timedelta(days=WIN + 1))
    return before, after


THEMES = [t for t in corr if t != "domain_rule"]
out = {"window_days": WIN, "themes": {}, "memories": []}
random.seed(42)
span = (END - START).days

for t in sorted(THEMES, key=lambda t: -len(corr[t])):
    ms = sorted([m for m in mems if m["theme"] == t], key=lambda m: m["date"])
    first_rule = ms[0]["date"] if ms else None
    pre = [x for x in corr[t] if first_rule and x < first_rule]
    post = [x for x in corr[t] if first_rule and x >= first_rule]
    # event study over every memory on this theme (only full windows inside the data)
    ev = []
    for m in ms:
        if m["date"] - dt.timedelta(days=WIN) < START or m["date"] + dt.timedelta(days=WIN) > END:
            continue
        (b, bk, bn), (a, ak, an) = event(t, m["date"])
        ev.append({"b": b, "a": a, "bk": bk, "ak": ak})
    # placebo: random dates with full windows
    pl = []
    for _ in range(400 if span > 2 * WIN + 2 else 0):
        d = START + dt.timedelta(days=random.randint(WIN, span - WIN))
        (b, _, _), (a, _, _) = event(t, d)
        if b is not None and a is not None:
            pl.append(a - b)
    trig = None
    if ms:
        d = ms[0]["date"]
        trig = sum(1 for x in corr[t] if d - dt.timedelta(days=14) <= x <= d)
    out["themes"][t] = {
        "corrections": len(corr[t]),
        "memories": len(ms),
        "first_rule": first_rule.isoformat() if first_rule else None,
        "corrections_before_first_rule": len(pre),
        "corrections_after_first_rule": len(post),
        "days_first_correction_to_rule": (first_rule - min(corr[t])).days if first_rule and pre else None,
        "corrections_in_14d_before_first_rule": trig,
        "events": len(ev),
        "mean_before_per_1k": round(sum(e["b"] for e in ev) / len(ev), 1) if ev else None,
        "mean_after_per_1k": round(sum(e["a"] for e in ev) / len(ev), 1) if ev else None,
        "placebo_mean_change": round(sum(pl) / len(pl), 2) if pl else None,
        "events_with_drop": sum(1 for e in ev if e["a"] < e["b"]),
    }
for m in mems:
    out["memories"].append({"name": m["name"], "theme": m["theme"], "date": m["date"].isoformat(), "src": m["src"]})

json.dump(out, open(os.path.join(D, "rules.json"), "w"), indent=1, default=str)
for t, v in out["themes"].items():
    print(t, {k: v[k] for k in ("corrections", "memories", "first_rule", "corrections_before_first_rule", "corrections_after_first_rule", "corrections_in_14d_before_first_rule", "events", "mean_before_per_1k", "mean_after_per_1k", "placebo_mean_change", "events_with_drop")})
print("memory dates by source:", collections.Counter(m["src"] for m in mems))
