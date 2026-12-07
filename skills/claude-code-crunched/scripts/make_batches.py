"""Claude Code Crunched, step 2: split rows into labeling batches.

Writes $CRUNCHED_DIR/data/batches/*.tsv and prints the list of labeling jobs.
Each job is one subagent; prompts are in references/labeling.md.
"""
import json
import os

ROOT = os.path.expanduser(os.environ.get("CRUNCHED_DIR", "~/claude-crunched"))
D = os.path.join(ROOT, "data")
B = os.path.join(D, "batches")
os.makedirs(B, exist_ok=True)
os.makedirs(os.path.join(D, "labels"), exist_ok=True)


def clean(s, n):
    return s[:n].replace("\n", " ").replace("\t", " ")


P = [json.loads(l) for l in open(os.path.join(D, "prompts.jsonl"))]
PB = [json.loads(l) for l in open(os.path.join(D, "pushbacks.jsonl"))]
M = [m for m in json.load(open(os.path.join(D, "memories.json"))) if m["type"] == "feedback"]

jobs = []
SIZE = 1300
for i in range(0, len(P), SIZE):
    name = f"intent_{i // SIZE}"
    with open(os.path.join(B, name + ".tsv"), "w") as f:
        for p in P[i:i + SIZE]:
            f.write(p["id"] + "\t" + clean(p["text"], 160) + "\n")
    jobs.append(("intent", name, min(SIZE, len(P) - i)))

PB_SIZE = 280
for i in range(0, len(PB), PB_SIZE):
    name = f"pushback_{i // PB_SIZE}"
    with open(os.path.join(B, name + ".tsv"), "w") as f:
        for r in PB[i:i + PB_SIZE]:
            f.write(r["id"] + "\tPREV: " + clean(r["prev_prompt"], 150) + "\tNOW: " + clean(r["text"], 300) + "\n")
    jobs.append(("pushback", name, min(PB_SIZE, len(PB) - i)))

if M:
    with open(os.path.join(B, "memories.tsv"), "w") as f:
        for m in M:
            f.write(m["file"] + "\t" + m["date"] + "\t" + clean(m["name"] + " — " + m["description"], 400) + "\n")
    jobs.append(("memories", "memories", len(M)))

print(f"batches in {B}")
for kind, name, n in jobs:
    print(f"  {kind:9} {name:12} rows={n:5}  -> labels/{name}.tsv")
print("\nDispatch one subagent per line above, in parallel, using the prompt for its kind in references/labeling.md.")
