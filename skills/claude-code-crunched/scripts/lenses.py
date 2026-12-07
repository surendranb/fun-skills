"""Claude Code Crunched, step 3: join model labels onto the year's prompts.

Writes $CRUNCHED_DIR/data/lenses.json: monthly arc (question share, intent mix)
and correction-theme counts.
"""
import collections
import glob
import json
import os
import statistics

ROOT = os.path.expanduser(os.environ.get("CRUNCHED_DIR", "~/claude-crunched"))
D = os.path.join(ROOT, "data")
S = json.load(open(os.path.join(D, "stats.json")))
P = [json.loads(l) for l in open(os.path.join(D, "prompts.jsonl"))]
PB = [json.loads(l) for l in open(os.path.join(D, "pushbacks.jsonl"))]


def labels(pattern):
    out = {}
    for f in glob.glob(os.path.join(D, "labels", pattern)):
        for line in open(f):
            a = line.rstrip("\n").split("\t")
            if len(a) >= 2:
                out[a[0].strip()] = a[-1].strip().lower()
    return out


INTENT = labels("intent_*.tsv")
THEME = labels("pushback_*.tsv")
INTENTS = ["build", "write", "analyze", "understand", "advise", "steer", "correct", "operate"]
THINK, DO = ["analyze", "understand", "advise"], ["build", "write", "operate"]

arc = []
for a in S["arc"]:
    ps = [p for p in P if p["month"] == a["month"]]
    c = collections.Counter(INTENT.get(p["id"], "?") for p in ps)
    n = max(1, len(ps))
    arc.append(a | {"intent_llm": {k: round(100 * c[k] / n, 1) for k in INTENTS}})


def share(keys, a):
    return sum(a["intent_llm"][k] for k in keys)


half = max(1, len(arc) // 2)
h1, h2 = arc[:half], arc[half:] or arc[:half]
themes = collections.Counter(THEME[r["id"]] for r in PB if THEME.get(r["id"]) not in (None, "not_correction"))
out = {
    "coverage": {"intent": f"{sum(1 for p in P if p['id'] in INTENT)}/{len(P)}",
                 "pushback": f"{sum(1 for r in PB if r['id'] in THEME)}/{len(PB)}"},
    "arc": arc,
    "think_h1": round(statistics.mean(share(THINK, a) for a in h1), 1) if arc else 0,
    "think_h2": round(statistics.mean(share(THINK, a) for a in h2), 1) if arc else 0,
    "do_h1": round(statistics.mean(share(DO, a) for a in h1), 1) if arc else 0,
    "do_h2": round(statistics.mean(share(DO, a) for a in h2), 1) if arc else 0,
    "themes": dict(themes),
}
json.dump(out, open(os.path.join(D, "lenses.json"), "w"), indent=1)
print("coverage", out["coverage"], "| top themes", themes.most_common(3))
