#!/usr/bin/env python3
"""VoiceOps dual-brain scheduler.

Clean-room simplification of X-Live (arXiv:2612.14829): instead of a trained
action-gated dual-branch model, an anchor stream answers immediately while a
producer stream runs background tasks. The anchor may talk, but under the
commit policy it must not state numbers or verdicts until a task result
supports them.
"""
import argparse, json, re, statistics, sys, time
from dataclasses import dataclass, field, asdict

@dataclass
class Task:
    id: int
    kind: str
    title: str
    duration: float          # seconds of producer work
    result: str = ""
    status: str = "queued"   # queued|running|done|cancelled
    priority: int = 1
    started_at: float = None
    finished_at: float = None

@dataclass
class Turn:
    at: float
    user: str
    anchor: str
    anchor_latency_ms: float
    spawned: list = field(default_factory=list)

NUMBER_ASK = re.compile(r"\b(how many|how much|what is the (price|rate|score|count|temperature)|who won|is it (done|ready|safe|true))\b", re.I)

def parse_intent(text):
    """Return (kind, title, duration_seconds) tasks implied by an utterance."""
    t = text.lower(); out = []
    # repeated research verbs in separate clauses spawn separate tasks
    research_clauses = [c for c in re.split(r"\band\b|,", t) if re.search(r"\b(check|fetch|look up|research|find out|search)\b", c)]
    m = re.search(r"timer (?:for )?(\d+)\s*(second|minute|min|sec)s?", t)
    if m:
        n = int(m.group(1)) * (60 if m.group(2).startswith("min") else 1)
        out.append(("timer", f"Timer {n}s", float(n)))
    for clause in research_clauses:
        out.append(("research", "Research: " + clause.strip()[:60], 4.0))
    if re.search(r"\b(list|checklist|plan|steps for)\b", t):
        out.append(("checklist", "Checklist: " + text.strip()[:60], 3.0))
    if re.search(r"\b(remind|reminder)\b", t):
        out.append(("reminder", "Reminder: " + text.strip()[:60], 2.0))
    if re.search(r"\b(count|calculate|compute|total)\b", t):
        out.append(("compute", "Compute: " + text.strip()[:60], 2.5))
    return out

class DualBrain:
    """Anchor answers now; producer works in background (simulated clock)."""
    def __init__(self, commit_policy=True, anchor_ms=180):
        self.commit_policy = commit_policy
        self.anchor_ms = anchor_ms
        self.tasks = []; self.turns = []; self.clock = 0.0; self._next = 1

    def _spawn(self, kind, title, duration):
        task = Task(self._next, kind, title, duration, started_at=self.clock, status="running")
        self._next += 1; self.tasks.append(task); return task

    def pending(self):
        return [t for t in self.tasks if t.status == "running"]

    def advance(self, seconds):
        """Move simulated clock; finish tasks whose work is done."""
        self.clock += seconds; finished = []
        for t in sorted(self.pending(), key=lambda x: -x.priority):
            if self.clock - t.started_at >= t.duration:
                t.status = "done"; t.finished_at = t.started_at + t.duration
                t.result = t.result or f"{t.title} — done"
                finished.append(t)
        return finished

    def cancel(self, task_id):
        for t in self.tasks:
            if t.id == task_id and t.status == "running":
                t.status = "cancelled"; return True
        return False

    def steer(self, task_id, priority):
        for t in self.tasks:
            if t.id == task_id:
                t.priority = priority; return True
        return False

    def say(self, user_text, gap_before=0.0):
        """One user turn. Anchor latency is independent of task duration."""
        finished = self.advance(gap_before)
        start = time.perf_counter()
        intents = parse_intent(user_text)
        spawned = [self._spawn(k, title, d) for k, title, d in intents]
        done_notes = [f"Finished: {t.result}." for t in finished]
        if spawned:
            anchor = "On it — " + ", ".join(t.title.lower() for t in spawned) + ". Keep talking, I'll work in the background."
        elif NUMBER_ASK.search(user_text) and self.pending() and self.commit_policy:
            # Commit policy: no numbers/verdicts until producer supports them.
            anchor = "Still working on that — I won't guess a number before the result lands."
        elif NUMBER_ASK.search(user_text) and self.pending():
            anchor = "Probably around the usual figure."  # policy off: the failure mode
        elif re.search(r"\b(status|progress|done yet)\b", user_text, re.I):
            p = self.pending()
            anchor = (f"{len(p)} task(s) still running: " + ", ".join(t.title for t in p)) if p else "Nothing running. All clear."
        else:
            anchor = "Got it. " + ("Background work continues." if self.pending() else "What next?")
        if done_notes:
            anchor = " ".join(done_notes) + " " + anchor
        latency = self.anchor_ms + (time.perf_counter() - start) * 1000
        turn = Turn(self.clock, user_text, anchor, round(latency, 1), [t.id for t in spawned])
        self.turns.append(turn); return turn

    def transcript(self):
        return {"turns": [asdict(t) for t in self.turns],
                "tasks": [asdict(t) for t in self.tasks],
                "clock_s": self.clock}

def simulate(script, mode="dual", commit_policy=True):
    """script: list of (gap_seconds, utterance). Returns metrics dict.
    Sequential baseline: anchor blocks until spawned tasks finish, so the
    next turn's response waits for the longest task."""
    brain = DualBrain(commit_policy=commit_policy)
    latencies = []; blocked = 0.0
    for gap, text in script:
        if mode == "sequential":
            # user waits for all pending work before getting a response
            wait = max([t.duration - (brain.clock - t.started_at) for t in brain.pending()] or [0])
            blocked += wait
            turn = brain.say(text, gap_before=gap + wait)
            latencies.append(turn.anchor_latency_ms + wait * 1000)
        else:
            turn = brain.say(text, gap_before=gap)
            latencies.append(turn.anchor_latency_ms)
    brain.advance(10_000)
    done = [t for t in brain.tasks if t.status == "done"]
    return {"mode": mode, "turns": len(script),
            "mean_anchor_latency_ms": round(statistics.mean(latencies), 1) if latencies else 0,
            "p95_anchor_latency_ms": round(sorted(latencies)[max(0, -(-95 * len(latencies) // 100) - 1)], 1) if latencies else 0,
            "user_blocked_s": round(blocked, 2),
            "tasks_done": len(done), "tasks_total": len(brain.tasks),
            "premature_numbers": sum(1 for t in brain.turns if "Probably around" in t.anchor)}

DEMO = [(0, "Set a timer for 2 minutes and research flights to Goa"),
        (1, "While that runs, make a checklist for the trip"),
        (1, "How much is the cheapest flight?"),
        (2, "Status?"),
        (30, "Remind me to pack chargers"),
        (5, "Is it done yet?")]

def main(argv=None):
    ap = argparse.ArgumentParser(prog="voiceops", description="Dual-brain voice agent scheduler (X-Live inspired)")
    sub = ap.add_subparsers(dest="cmd")
    sub.add_parser("demo", help="run the scripted dual-brain demo")
    r = sub.add_parser("run", help="run utterances from a file, one per line")
    r.add_argument("file"); r.add_argument("--no-commit-policy", action="store_true")
    sub.add_parser("compare", help="dual vs sequential on the demo script")
    a = ap.parse_args(argv)
    if a.cmd == "compare":
        print(json.dumps([simulate(DEMO, "dual"), simulate(DEMO, "sequential")], indent=2)); return 0
    brain = DualBrain(commit_policy=not getattr(a, "no_commit_policy", False))
    lines = DEMO if a.cmd in (None, "demo") else [(1.0, l.strip()) for l in open(a.file) if l.strip()]
    for gap, text in lines:
        turn = brain.say(text, gap_before=gap)
        print(f"you> {text}\nanchor ({turn.anchor_latency_ms:.0f} ms)> {turn.anchor}")
    brain.advance(10_000)
    print("\ntasks:", json.dumps([asdict(t) for t in brain.tasks], indent=2))
    return 0

if __name__ == "__main__":
    sys.exit(main())
