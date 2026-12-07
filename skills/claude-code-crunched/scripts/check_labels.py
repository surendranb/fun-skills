"""Claude Code Crunched: check that every batch row has a valid label.

Exit code 0 when complete. Otherwise lists the batches to re-run.
"""
import glob
import os
import sys

ROOT = os.path.expanduser(os.environ.get("CRUNCHED_DIR", "~/claude-crunched"))
D = os.path.join(ROOT, "data")
VALID = {
    "intent": {"build", "write", "analyze", "understand", "advise", "steer", "correct", "operate"},
    "pushback": {"scope_creep", "stopped_short", "acted_without_consent", "unverified_claim", "misread_intent",
                 "framing_tone", "writing_clarity", "format_form", "quality_bug", "process_method", "not_correction"},
    "memories": {"scope_creep", "stopped_short", "acted_without_consent", "unverified_claim", "misread_intent",
                 "framing_tone", "writing_clarity", "format_form", "quality_bug", "process_method", "domain_rule"},
}
bad = []
for bf in sorted(glob.glob(os.path.join(D, "batches", "*.tsv"))):
    name = os.path.basename(bf)[:-4]
    kind = "memories" if name == "memories" else name.split("_")[0]
    ids = [l.split("\t", 1)[0] for l in open(bf) if l.strip()]
    lf = os.path.join(D, "labels", name + ".tsv")
    got = {}
    if os.path.exists(lf):
        for l in open(lf):
            a = l.rstrip("\n").split("\t")
            if len(a) >= 2:
                got[a[0].strip()] = a[-1].strip().lower()
    missing = [i for i in ids if i not in got]
    invalid = [i for i in ids if i in got and got[i] not in VALID[kind]]
    status = "ok" if not missing and not invalid else f"missing={len(missing)} invalid={len(invalid)}"
    print(f"{name:12} {len(ids):5} rows  {status}")
    if status != "ok":
        bad.append(name)
if bad:
    print("\nRe-run these batches:", ", ".join(bad))
    sys.exit(1)
print("\nAll labels present.")
