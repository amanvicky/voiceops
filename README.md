# VoiceOps — talk while it works

![VoiceOps console](docs/screenshot.png)

Live demo: https://amanvicky.github.io/voiceops/

Most voice assistants make you wait in silence while a task runs, or blurt a
number before the lookup finishes. VoiceOps splits the job in two, following
X-Live: an **anchor** stream that answers immediately and keeps the
conversation going, and a **producer** stream that runs timers, research
fetches and checklists in the background. You can interrupt, steer or cancel
tasks mid-conversation, and under the commit policy the anchor will not state
a number or verdict until a task result actually supports it.

Paper: Wu, Liu, Wu, Duan, Chen, "X-Live: Concurrent Speaking and Acting in
Real-Time Voice Agents", arXiv:2612.14829, submitted 9 Dec 2026.
https://arxiv.org/abs/2612.14829

## How the paper maps to this app

| X-Live idea | VoiceOps |
|---|---|
| Action-gated dual-branch frontend | Anchor dialogue stream + producer task stream, side by side |
| Async background task execution | Timers, public-API research fetches, checklists run while you talk |
| Speaking while acting | Anchor replies in ~instant text/speech; latency meter shows time to first response |
| Steering during execution | Interrupt (barge-in), prioritise, cancel per task |
| AsyncVoiceBench-style evaluation | bench.py: dual vs sequential on scripted conversations |

Simplification, stated plainly: X-Live trains a dual-branch model. VoiceOps
uses browser Web Speech APIs plus a rule-based anchor and an async task
engine. No trained model, no API keys. The scheduling and commit-policy
behaviour is the point; speech quality is your browser's.

## Use it

Open the demo, allow the mic if you want voice (text always works), and try:
"research the top Hacker News stories and make a checklist for my morning",
then ask "how many stories were there?" before it finishes — watch the anchor
refuse to guess. Turn the commit policy off in Settings to see the failure
mode it prevents.

## CLI

    python3 voiceops.py demo
    python3 voiceops.py compare
    python3 voiceops.py run utterances.txt

## Benchmark (synthetic, labelled)

Scripted conversations, simulated clock. Dual-brain anchor latency stays at
the anchor's own ~180 ms; the sequential baseline blocks the user for the
full task duration.

| script | dual mean | sequential mean | user blocked (seq) | tasks |
|---|---|---|---|---|
| trip planning | 180 ms | 21,013 ms | 125 s | 4/4 both |
| work sprint | 180 ms | 1,763 ms | 9.5 s | 3/3 both |
| kitchen | 180 ms | 61,380 ms | 306 s | 3/3 both |

Commit policy off produced 2 premature numbers on the trip script; on, zero.
These are scheduling numbers on synthetic scripts, not model quality. The
paper's own results (AsyncVoiceBench Pass@1 0.470 vs 0.230 baseline) are
theirs, cited above, not claimed here.

## Limitations

- Anchor understanding is rule-based intent parsing, not an LLM.
- Speech recognition depends on browser support (Chrome best); text fallback always works.
- Research tasks fetch public APIs (Hacker News) — general web research needs your own backend.
- Background tasks run in the tab; closing it ends them.

MIT licence. Built by Aman Elugam.

## Source paper

[X-Live: Concurrent Speaking and Acting in Real-Time Voice Agents](https://arxiv.org/abs/2612.14829) — Hengtao Wu, Zhanxun Liu, Ningkai Wu, Yifan Duan, Xie Chen, arXiv:2612.14829. See [PAPER.md](PAPER.md). Clean-room build; simplifications stated above.
