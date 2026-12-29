#!/usr/bin/env python3
"""Synthetic benchmark: dual-brain vs sequential on scripted conversations.
Labelled synthetic — measures scheduling behaviour, not model quality.
Paper numbers (X-Live, arXiv:2612.14829) are cited in README separately."""
from voiceops import simulate

SCRIPTS = {
 "trip planning": [(0,"Set a timer for 2 minutes and research flights to Goa"),(1,"Make a checklist for the trip"),(1,"How much is the cheapest flight?"),(2,"Status?"),(30,"Remind me to pack chargers"),(5,"Is it done yet?")],
 "work sprint": [(0,"Research competitor pricing"),(1,"Compute the quarterly total"),(1,"How many signups did we get?"),(1,"Make a checklist for launch"),(3,"Status?"),(10,"Who won the deal?")],
 "kitchen": [(0,"Timer for 5 minutes"),(1,"Research a substitute for buttermilk"),(1,"How much salt for 2 cups rice?"),(2,"Remind me to preheat"),(60,"Is it done yet?")],
}
for name, script in SCRIPTS.items():
    for mode in ("dual", "sequential"):
        m = simulate(script, mode)
        print(f"{name:15} {mode:11} mean anchor {m['mean_anchor_latency_ms']:>9} ms  p95 {m['p95_anchor_latency_ms']:>9} ms  blocked {m['user_blocked_s']:>6}s  tasks {m['tasks_done']}/{m['tasks_total']}  premature {m['premature_numbers']}")
print("\ncommit policy off (dual, trip):", simulate(SCRIPTS['trip planning'], 'dual', commit_policy=False)['premature_numbers'], "premature number(s)")
