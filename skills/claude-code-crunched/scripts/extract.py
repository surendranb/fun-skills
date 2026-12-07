"""Claude Code Crunched, step 1: deterministic extraction.

Reads your local Claude Code logs (~/.claude) and writes $CRUNCHED_DIR/data/:
stats.json, prompts.jsonl, pushbacks.jsonl, memories.json.
Runs fully offline. Never reads or copies tool results.

Env:
  CRUNCHED_DIR              output folder (default ~/claude-crunched)
  CRUNCHED_TZ_OFFSET        your UTC offset in hours, e.g. 5.5 or -7 (default: inferred
                            from your quietest 5 hours, assumed to be ~00:30-05:30 local)
  CRUNCHED_EXCLUDE_SESSION  a session id to leave out (default: the session that is
                            running this skill, detected as the transcript written to
                            in the last 15 minutes)
"""
import collections
import datetime as dt
import glob
import json
import os
import re
import statistics

HOME = os.path.expanduser("~")
CLAUDE = os.path.join(HOME, ".claude")
ROOT = os.path.expanduser(os.environ.get("CRUNCHED_DIR", "~/claude-crunched"))
OUT = os.path.join(ROOT, "data")
os.makedirs(OUT, exist_ok=True)


def _running_session():
    env = os.environ.get("CRUNCHED_EXCLUDE_SESSION")
    if env:
        return env
    newest, mt = None, 0
    for f in glob.glob(os.path.join(CLAUDE, "projects", "*", "*.jsonl")):
        m = os.path.getmtime(f)
        if m > mt:
            newest, mt = f, m
    import time
    if newest and time.time() - mt < 900:
        return os.path.basename(newest)[:-6]
    return None


def _infer_offset():
    env = os.environ.get("CRUNCHED_TZ_OFFSET")
    if env:
        return float(env)
    bins = [0] * 48
    try:
        for line in open(os.path.join(CLAUDE, "history.jsonl"), errors="ignore"):
            try:
                ts = json.loads(line).get("timestamp")
            except Exception:
                continue
            if ts:
                d = dt.datetime.fromtimestamp(ts / 1000, dt.timezone.utc)
                bins[d.hour * 2 + d.minute // 30] += 1
    except OSError:
        return 0.0
    if sum(bins) < 200:
        return 0.0
    best = min(range(48), key=lambda i: sum(bins[(i + k) % 48] for k in range(10)))
    quiet_mid_utc = ((best + 5) % 48) / 2          # middle of the quiet 5 hours, UTC
    off = (3.0 - quiet_mid_utc) % 24                # assume that is ~03:00 local
    return off - 24 if off > 14 else off


EXCLUDE_SESSION = _running_session()
OFFSET = _infer_offset()
TZ = dt.timezone(dt.timedelta(hours=OFFSET))
TZ_LABEL = "UTC" + ("+" if OFFSET >= 0 else "-") + f"{int(abs(OFFSET)):d}" + (":30" if abs(OFFSET) % 1 else "")

# ---------- redaction ----------
RED = [
    (re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+"), "<email>"),
    (re.compile(r"\b(sk|pk|ghp|gho|xox[bpa]|AKIA|AIza)[-_A-Za-z0-9]{10,}"), "<secret>"),
    (re.compile(r"\b[A-Za-z0-9_\-]{32,}\b"), "<token>"),
    (re.compile(r"https?://\S+"), "<url>"),
]


def redact(s):
    for rx, rep in RED:
        s = rx.sub(rep, s)
    return s


def local(ts_ms=None, iso=None):
    if iso:
        d = dt.datetime.fromisoformat(iso.replace("Z", "+00:00"))
    else:
        d = dt.datetime.fromtimestamp(ts_ms / 1000, dt.timezone.utc)
    return d.astimezone(TZ)


# ---------- prompt classification (deterministic, labeled Inference) ----------
SYSTEMISH = re.compile(r"^\s*(\[SYSTEM|<task-notification|<command-|\[Request interrupted|Caveat:)", re.I)
PUSHBACK = re.compile(
    r"^\s*(no\b|nope|wait\b|stop\b|don'?t\b|do not\b|why did|why are you|why would|i said|i asked|"
    r"that'?s not|thats not|not what|wrong|you didn'?t|you did not|you missed|again\b|still\b|"
    r"hold on|undo|revert|that is not|this is not|this isn'?t|you'?re not|you are not)",
    re.I,
)
INTENT = [
    ("decide", re.compile(r"\b(what do you think|your take|should (i|we)|recommend|which (one|option|is better)|is it worth|thoughts\??$)", re.I)),
    ("understand", re.compile(r"^\s*(what is|what are|what'?s|how does|how do|why does|why is|explain|do you know|tell me about|can you explain)", re.I)),
    ("analyze", re.compile(r"\b(analy[sz]e|audit|review|compare|research|investigate|check|find out|look into|dig|evaluate|assess|measure)\b", re.I)),
    ("build", re.compile(r"\b(build|create|write|make|implement|add|fix|ship|deploy|set ?up|draft|generate|update|edit|refactor|publish)\b", re.I)),
]


def intent(text):
    for name, rx in INTENT:
        if rx.search(text):
            return name
    return "other"


# ---------- 1. year index ----------
prompts = []
for line in open(os.path.join(CLAUDE, "history.jsonl"), encoding="utf-8", errors="ignore"):
    try:
        r = json.loads(line)
    except Exception:
        continue
    d = (r.get("display") or "").strip()
    if not d or not r.get("timestamp") or SYSTEMISH.match(d) or (EXCLUDE_SESSION and r.get("sessionId") == EXCLUDE_SESSION):
        continue
    t = local(r["timestamp"])
    prompts.append({
        "id": f"p{len(prompts)}",
        "text": d,
        "ts": t.isoformat(),
        "month": t.strftime("%Y-%m"),
        "hour": t.hour,
        "dow": t.strftime("%a"),
        "session": r.get("sessionId"),
        "project": os.path.basename(r.get("project") or ""),
        "slash": d.startswith("/"),
        "pasted": bool(r.get("pastedContents")),
    })

typed = [p for p in prompts if not p["slash"]]
for p in typed:
    p["q"] = "?" in p["text"]
    p["intent"] = intent(p["text"])
    p["pushback"] = bool(PUSHBACK.match(p["text"]))
    p["len"] = len(p["text"])

months = sorted({p["month"] for p in typed})
# drop partial edge months with < 30 prompts from trend lines
trend_months = [m for m in months if sum(1 for p in typed if p["month"] == m) >= 30]

by_month = collections.defaultdict(list)
for p in typed:
    by_month[p["month"]].append(p)

sessions = collections.defaultdict(list)
for p in prompts:
    sessions[p["session"]].append(p)

sess_month = {}
for sid, ps in sessions.items():
    sess_month[sid] = min(p["month"] for p in ps)

arc = []
for m in trend_months:
    ps = by_month[m]
    n = len(ps)
    sids = [s for s, mm in sess_month.items() if mm == m]
    sizes = [len(sessions[s]) for s in sids]
    ic = collections.Counter(p["intent"] for p in ps)
    arc.append({
        "month": m,
        "prompts": n,
        "q_share": round(100 * sum(p["q"] for p in ps) / n),
        "pushback_share": round(100 * sum(p["pushback"] for p in ps) / n, 1),
        "sessions_started": len(sids),
        "median_prompts_per_session": statistics.median(sizes) if sizes else 0,
        "median_prompt_len": statistics.median(p["len"] for p in ps),
        "intent": {k: round(100 * ic[k] / n) for k in ["build", "analyze", "understand", "decide", "other"]},
    })

multi_day = sum(1 for ps in sessions.values() if len({p["ts"][:10] for p in ps}) > 1)
hours = collections.Counter(p["hour"] for p in typed)
dows = collections.Counter(p["dow"] for p in typed)
slash = collections.Counter(p["text"].split()[0] for p in prompts if p["slash"])

# ---------- pushbacks (year) with prior prompt for context ----------
pushback_rows = []
prev_by_session = {}
for p in prompts:
    if not p["slash"] and p.get("pushback"):
        prev = prev_by_session.get(p["session"])
        pushback_rows.append({
            "id": p["id"], "month": p["month"], "session": p["session"], "ts": p["ts"],
            "text": redact(p["text"][:600]),
            "prev_prompt": redact(prev["text"][:300]) if prev else "",
        })
    prev_by_session[p["session"]] = p

# streaks: >=3 pushbacks in one session within 30 minutes
streaks = 0
for sid, ps in sessions.items():
    pts = [dt.datetime.fromisoformat(p["ts"]) for p in ps if p.get("pushback")]
    for i in range(len(pts) - 2):
        if (pts[i + 2] - pts[i]).total_seconds() <= 1800:
            streaks += 1
            break

# re-asks: near-duplicate consecutive prompts
def norm(s):
    return re.sub(r"\W+", " ", s.lower()).strip()

reasks = 0
for ps in sessions.values():
    for a, b in zip(ps, ps[1:]):
        if not a["slash"] and norm(a["text"]) and norm(a["text"]) == norm(b["text"]):
            reasks += 1

# ---------- vocabulary: n-grams in >=5 sessions across >=3 months ----------
STOP = set("the a an to of and or in on for is it this that be with as at by i you we me my your our can do please just so if then".split())
ng_sessions = collections.defaultdict(set)
ng_months = collections.defaultdict(set)
ng_count = collections.Counter()
for p in typed:
    words = re.findall(r"[a-z']+", p["text"].lower())
    seen = set()
    for n in (2, 3, 4):
        for i in range(len(words) - n + 1):
            g = tuple(words[i:i + n])
            if all(w in STOP for w in g) or g in seen:
                continue
            seen.add(g)
            ng_sessions[g].add(p["session"])
            ng_months[g].add(p["month"])
            ng_count[g] += 1
vocab = [
    {"phrase": " ".join(g), "uses": ng_count[g], "sessions": len(ng_sessions[g]), "months": len(ng_months[g])}
    for g in ng_count
    if len(ng_sessions[g]) >= 5 and len(ng_months[g]) >= 3
]
vocab.sort(key=lambda v: (-v["sessions"] * len(v["phrase"].split()), -v["uses"]))
vocab = vocab[:200]

# ---------- 2. transcripts (deep window) ----------
perm = collections.Counter()
perm_src = collections.Counter()
modes = collections.Counter()
tool_calls = collections.Counter()
tool_errors = collections.Counter()
interrupts_by_tool = collections.Counter()
interrupts = 0
asks = []  # AskUserQuestion: (asked_ts, answered_ts)
agent_calls = []
assistant_msgs = collections.Counter()
reply_latency = []
fast_after_long = 0
long_answers = 0
window_days = set()
main_human = 0

files = glob.glob(os.path.join(CLAUDE, "projects", "*", "**", "*.jsonl"), recursive=True)
for f in files:
    if EXCLUDE_SESSION and EXCLUDE_SESSION in f:
        continue
    is_sub = "/subagents/" in f
    pending_tools = {}
    last_tool_name = None
    last_assistant_text = None
    last_assistant_ts = None
    try:
        fh = open(f, encoding="utf-8", errors="ignore")
    except OSError:
        continue
    for line in fh:
        try:
            r = json.loads(line)
        except Exception:
            continue
        t = r.get("type")
        if t == "permission-mode":
            modes[r.get("permissionMode")] += 1
            continue
        if t not in ("user", "assistant"):
            continue
        ts = r.get("timestamp")
        side = bool(r.get("isSidechain")) or is_sub
        if ts:
            window_days.add(ts[:10])
        msg = r.get("message") or {}
        content = msg.get("content") if isinstance(msg, dict) else None
        if t == "assistant":
            assistant_msgs["sidechain" if side else "main"] += 1
            if isinstance(content, list):
                for b in content:
                    if b.get("type") == "tool_use":
                        name = b.get("name", "?")
                        tool_calls[name] += 1
                        pending_tools[b.get("id")] = name
                        last_tool_name = name
                        if name == "AskUserQuestion" and not side:
                            asks.append({"id": b.get("id"), "ts": ts, "ans": None})
                        if name in ("Agent", "Task") and not side:
                            inp = b.get("input") or {}
                            pr = inp.get("prompt") or ""
                            agent_calls.append({
                                "model": inp.get("model") or "inherit",
                                "type": inp.get("subagent_type") or "general",
                                "len": len(pr),
                                "scope": bool(re.search(r"\b(scope|do not|don't|only|out of scope)\b", pr, re.I)),
                                "rung": bool(re.search(r"\b(fact|inference|hypothesis|speculation)\b", pr, re.I)),
                                "verify": bool(re.search(r"\b(verify|don't assume|do not assume|cite|source)\b", pr, re.I)),
                            })
                    elif b.get("type") == "text" and not side:
                        last_assistant_text = b.get("text", "")
                        last_assistant_ts = ts
            continue
        # user records
        pd = r.get("permissionDecision")
        if pd:
            perm[pd.get("decision")] += 1
            perm_src[f'{pd.get("decision")}:{pd.get("source")}'] += 1
        if isinstance(content, list):
            for b in content:
                if b.get("type") == "tool_result":
                    name = pending_tools.get(b.get("tool_use_id"), "?")
                    if b.get("is_error"):
                        tool_errors[name] += 1
                    for a in asks:
                        if a["id"] == b.get("tool_use_id") and ts:
                            a["ans"] = ts
                elif b.get("type") == "text" and "[Request interrupted" in b.get("text", "") and not side:
                    interrupts += 1
                    interrupts_by_tool[last_tool_name or "none"] += 1
        human_text = None
        if isinstance(content, str) and not r.get("isMeta") and not side:
            human_text = content
        elif isinstance(content, list) and not side and not r.get("isMeta"):
            txt = [b.get("text", "") for b in content if b.get("type") == "text"]
            if txt and not any("tool_result" == b.get("type") for b in content):
                human_text = " ".join(txt)
        if human_text and not SYSTEMISH.match(human_text) and "<system-reminder>" not in human_text[:40]:
            main_human += 1
            if last_assistant_ts and ts:
                lat = (dt.datetime.fromisoformat(ts.replace("Z", "+00:00")) -
                       dt.datetime.fromisoformat(last_assistant_ts.replace("Z", "+00:00"))).total_seconds()
                if 0 < lat < 3 * 3600:
                    reply_latency.append(lat)
                    if last_assistant_text and len(last_assistant_text) >= 2500:
                        long_answers += 1
                        if lat < 30:
                            fast_after_long += 1
            last_assistant_ts = None

def lat_s(a):
    return (dt.datetime.fromisoformat(a["ans"].replace("Z", "+00:00")) -
            dt.datetime.fromisoformat(a["ts"].replace("Z", "+00:00"))).total_seconds()

ask_lat = [lat_s(a) for a in asks if a["ans"]]
total_calls = sum(tool_calls.values())

# ---------- 3. stated self: CLAUDE.md + memories ----------
memories = []
for f in glob.glob(os.path.join(CLAUDE, "projects", "*", "memory", "*.md")):
    if f.endswith("MEMORY.md"):
        continue
    try:
        txt = open(f, encoding="utf-8", errors="ignore").read()
    except OSError:
        continue
    m_type = re.search(r"\btype:\s*(feedback|user|project|reference)\b", txt)
    m_name = re.search(r"name:\s*(.+)", txt)
    m_desc = re.search(r"description:\s*(.+)", txt)
    memories.append({
        "file": os.path.basename(f),
        "project": os.path.basename(os.path.dirname(os.path.dirname(f))),
        "type": m_type.group(1) if m_type else "?",
        "name": (m_name.group(1).strip() if m_name else os.path.basename(f))[:80],
        "description": redact((m_desc.group(1).strip() if m_desc else "")[:240]),
        "date": dt.datetime.fromtimestamp(os.path.getmtime(f), TZ).strftime("%Y-%m-%d"),
    })

stats = {
    "generated": dt.datetime.now(TZ).isoformat(timespec="minutes"),
    "timezone": TZ_LABEL,
    "tz_source": "CRUNCHED_TZ_OFFSET" if os.environ.get("CRUNCHED_TZ_OFFSET") else "inferred from your quietest 5 hours",
    "year": {
        "first": typed[0]["ts"][:10] if typed else None,
        "last": typed[-1]["ts"][:10] if typed else None,
        "prompts_all": len(prompts),
        "prompts_typed": len(typed),
        "slash_commands": len(prompts) - len(typed),
        "sessions": len(sessions),
        "multi_day_sessions": multi_day,
        "q_share": round(100 * sum(p["q"] for p in typed) / len(typed)),
        "pushbacks": sum(p["pushback"] for p in typed),
        "pushback_streak_sessions": streaks,
        "reasks": reasks,
        "intent": dict(collections.Counter(p["intent"] for p in typed)),
        "hours": [hours[h] for h in range(24)],
        "dow": {d: dows[d] for d in ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]},
        "top_slash": slash.most_common(12),
        "top_projects": collections.Counter(p["project"] for p in typed).most_common(8),
    },
    "arc": arc,
    "window": {
        "days_with_logs": len(window_days),
        "first": min(window_days) if window_days else None,
        "last": max(window_days) if window_days else None,
        "transcript_files": len(files),
        "main_human_prompts": main_human,
        "assistant_msgs": dict(assistant_msgs),
        "permission": dict(perm),
        "permission_by_source": dict(perm_src),
        "modes": dict(modes),
        "tool_calls_total": total_calls,
        "top_tools": tool_calls.most_common(12),
        "tool_errors_total": sum(tool_errors.values()),
        "top_tool_errors": tool_errors.most_common(8),
        "interrupts": interrupts,
        "interrupts_by_tool": interrupts_by_tool.most_common(6),
        "ask_user_question": len(asks),
        "ask_answer_median_s": statistics.median(ask_lat) if ask_lat else None,
        "ask_answered_after_30min": sum(1 for x in ask_lat if x > 1800),
        "reply_latency_median_s": statistics.median(reply_latency) if reply_latency else None,
        "long_answers": long_answers,
        "fast_after_long": fast_after_long,
        "agent_calls": len(agent_calls),
        "agent_models": dict(collections.Counter(a["model"] for a in agent_calls)),
        "agent_types": collections.Counter(a["type"] for a in agent_calls).most_common(8),
        "brief_len_median": statistics.median(a["len"] for a in agent_calls) if agent_calls else 0,
        "brief_scope_pct": round(100 * sum(a["scope"] for a in agent_calls) / max(1, len(agent_calls))),
        "brief_rung_pct": round(100 * sum(a["rung"] for a in agent_calls) / max(1, len(agent_calls))),
        "brief_verify_pct": round(100 * sum(a["verify"] for a in agent_calls) / max(1, len(agent_calls))),
    },
    "memories": {
        "total": len(memories),
        "by_type": dict(collections.Counter(m["type"] for m in memories)),
        "by_month": dict(sorted(collections.Counter(m["date"][:7] for m in memories).items())),
    },
    "vocab_candidates": vocab,
}

json.dump(stats, open(os.path.join(OUT, "stats.json"), "w"), indent=1)
json.dump(memories, open(os.path.join(OUT, "memories.json"), "w"), indent=1)
with open(os.path.join(OUT, "pushbacks.jsonl"), "w") as fh:
    for r in pushback_rows:
        fh.write(json.dumps(r) + "\n")
with open(os.path.join(OUT, "prompts.jsonl"), "w") as fh:
    for p in typed:
        fh.write(json.dumps({k: p[k] for k in ("id", "month", "session", "ts", "intent", "q", "pushback", "len")} | {"text": redact(p["text"][:400])}) + "\n")

Y_ = stats["year"]
print(f"prompts typed: {Y_['prompts_typed']:,}  sessions: {Y_['sessions']}  span: {Y_['first']} -> {Y_['last']}")
print(f"timezone: {TZ_LABEL} ({stats['tz_source']})  excluded session: {EXCLUDE_SESSION or 'none'}")
print(f"full transcripts: {stats['window']['days_with_logs']} days  corrections: {len(pushback_rows)}  memories: {len(memories)}")
