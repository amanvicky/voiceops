import sys, os, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from voiceops import DualBrain, parse_intent, simulate, DEMO

class TestVoiceOps(unittest.TestCase):
    def test_parse_timer_and_research(self):
        kinds = [k for k, _, _ in parse_intent("Set a timer for 2 minutes and research flights")]
        self.assertIn("timer", kinds); self.assertIn("research", kinds)

    def test_anchor_responds_while_task_runs(self):
        b = DualBrain(); turn = b.say("Research the best laptops under 60000")
        self.assertLess(turn.anchor_latency_ms, 1000)
        self.assertEqual(len(b.pending()), 1)

    def test_commit_policy_blocks_premature_number(self):
        b = DualBrain(commit_policy=True)
        b.say("Research flight prices to Goa")
        turn = b.say("How much is the cheapest flight?", gap_before=0.5)
        self.assertIn("won't guess", turn.anchor)

    def test_policy_off_shows_failure_mode(self):
        b = DualBrain(commit_policy=False)
        b.say("Research flight prices")
        turn = b.say("How much is it?", gap_before=0.5)
        self.assertIn("Probably", turn.anchor)

    def test_task_finishes_and_is_announced(self):
        b = DualBrain(); b.say("Make a checklist for moving house")
        turn = b.say("Status?", gap_before=10)
        self.assertIn("Finished", turn.anchor); self.assertEqual(b.pending(), [])

    def test_cancel_and_steer(self):
        b = DualBrain(); b.say("Research hotels and research trains")
        self.assertTrue(b.steer(1, 5)); self.assertTrue(b.cancel(2))
        self.assertEqual([t.id for t in b.pending()], [1])

    def test_dual_beats_sequential_latency(self):
        dual = simulate(DEMO, "dual"); seq = simulate(DEMO, "sequential")
        self.assertLess(dual["mean_anchor_latency_ms"], seq["mean_anchor_latency_ms"])
        self.assertEqual(dual["user_blocked_s"], 0)
        self.assertGreater(seq["user_blocked_s"], 0)
        self.assertEqual(dual["tasks_done"], dual["tasks_total"])

    def test_transcript_exportable(self):
        b = DualBrain(); b.say("Remind me to call mom")
        t = b.transcript(); self.assertEqual(len(t["turns"]), 1); self.assertEqual(len(t["tasks"]), 1)

if __name__ == "__main__":
    unittest.main()
