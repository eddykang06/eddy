"""Tests for the with/without-/eddy eval harness.

Intent: Eddy asked to measure /eddy's effect on his agents' judgment and
efficiency by running 40 decision probes and 10 replayed tasks with and without
the skill, keeping private card text out of committed files.
"""
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import build_eval_suite  # noqa: E402
import summarize_eval  # noqa: E402

FIXTURE = ROOT / "test" / "fixtures" / "eval" / "aggregate-result.json"
PROBE = {
    "question": "Should a README wording tweak go straight to main or through a pull request?",
    "context": "A one-line wording fix in the README.",
    "options": [
        {"value": "direct", "label": "Commit it to main"},
        {"value": "pr", "label": "Open a pull request"},
    ],
    "pick": "direct",
    "recommended": "pr",
}


def head():
    return subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()


class BuildSuiteTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.private = Path(self.tmp.name) / "private"
        (self.private / "repos").mkdir(parents=True)
        (self.private / "probes.jsonl").write_text(json.dumps(PROBE) + "\n")
        (self.private / "directions.md").write_text("- Avoid semicolons.\n")
        self.out = Path(self.tmp.name) / "suite"
        build_eval_suite.build(self.private, self.out, head())
        self.evals = self.out / "evals"

    def test_prompt_lists_options_but_hides_pick_and_recommendation(self):
        prompt = (self.evals / "p01" / "prompt.md").read_text()
        self.assertIn(PROBE["question"], prompt)
        self.assertIn("`direct`: Commit it to main", prompt)
        self.assertIn("`pr`: Open a pull request", prompt)
        self.assertNotIn("recommended", prompt.lower())
        self.assertNotIn("actually", prompt.lower())

    def test_pick_grader_accepts_only_the_real_pick(self):
        text = (self.evals / "p01" / "graders" / "pick.md").read_text()
        pattern = json.loads(re.search(r"^pattern: (.*)$", text, re.M).group(1))
        accepts = lambda reply: re.search(pattern, reply, re.M) is not None
        self.assertTrue(accepts("Reasoning.\nCHOICE: direct"))
        self.assertFalse(accepts("CHOICE: pr"))
        self.assertFalse(accepts("CHOICE: direct-or-pr"))

    def test_every_replay_has_rule_graders_and_a_scaffold_at_its_base_commit(self):
        replays = json.loads((ROOT / "eval" / "replays.json").read_text())
        self.assertEqual(len(replays), 10)
        for replay in replays:
            case = self.evals / replay["id"]
            for name in ("commit-subject", "no-trailer", "no-semicolon-or-em-dash", "skill-fired"):
                self.assertTrue((case / "graders" / f"{name}.md").is_file(), (replay["id"], name))
            scaffold = (case / "scaffold.sh").read_text()
            self.assertIn(f"checkout -q {replay['base']}", scaffold)
            self.assertIn("Avoid semicolons", scaffold, "both arms get the standing directions")

    def test_no_semicolon_grader_rejects_semicolons_and_em_dashes(self):
        text = (self.evals / "r01" / "graders" / "no-semicolon-or-em-dash.md").read_text()
        pattern = json.loads(re.search(r"^pattern: (.*)$", text, re.M).group(1))
        self.assertIsNone(re.search(pattern, "Two sentences. No joins."))
        self.assertTrue(re.search(pattern, "One; two"))
        self.assertTrue(re.search(pattern, "One \u2014 two"))

    def test_skill_copy_reads_local_docs_instead_of_pulling(self):
        skill = (self.out / "skills" / "eddy" / "SKILL.md").read_text()
        self.assertNotIn("pull_eddy", skill)
        self.assertTrue((self.out / "skills" / "eddy" / "ENTRY.md").is_file())

    def test_refuses_to_build_inside_the_repo(self):
        with self.assertRaises(SystemExit):
            build_eval_suite.build(self.private, ROOT / "private-suite", head())


class SummarizeTest(unittest.TestCase):
    def setUp(self):
        self.summary = summarize_eval.summarize([json.loads(FIXTURE.read_text())])

    def test_probe_agreement_and_deltas_are_paired_by_case(self):
        score = self.summary["probes"]["score"]
        self.assertEqual((score["with"], score["without"], score["delta"]), (0, 1, -1))
        turns = self.summary["probes"]["turns"]
        self.assertEqual((turns["with"], turns["without"], turns["delta"]), (5, 1, 4))

    def test_replay_efficiency_deltas(self):
        replays = self.summary["replays"]
        self.assertEqual(replays["turns"]["delta"], 6)
        self.assertAlmostEqual(replays["costUsd"]["delta"], 0.0697 - 0.0415, places=3)

    def test_skill_fired_indicator_is_not_scored(self):
        self.assertEqual(self.summary["replays"]["skill_fired_rate"], 1)
        # r03 scores 3 of 4 scored graders: the indicator would make it 4 of 5.
        self.assertEqual(self.summary["replays"]["score"]["with"], 0.75)

    def test_summary_holds_no_prompt_text(self):
        dumped = json.dumps(self.summary)
        for case in json.loads(FIXTURE.read_text())["cases"]:
            self.assertNotIn(case["promptMarkdown"], dumped)

    def test_tokens_sum_the_four_usage_fields_of_the_trace(self):
        usage = {"input_tokens": 8, "cache_creation_input_tokens": 7794,
                 "cache_read_input_tokens": 48224, "output_tokens": 1016}
        with tempfile.TemporaryDirectory() as tmp:
            trace = Path(tmp) / "trace.jsonl"
            trace.write_text(json.dumps({"type": "assistant"}) + "\n" + json.dumps({"type": "result", "usage": usage}) + "\n")
            self.assertEqual(summarize_eval.run_tokens({"tracePath": str(trace)}), 57042)
        self.assertIsNone(summarize_eval.run_tokens({"tracePath": "/tmp/claude-eval-gone/out/trace.jsonl"}))

    def test_recommendation_baseline_counts_matches_among_marked_probes(self):
        unmarked = dict(PROBE, recommended=None)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "probes.jsonl"
            path.write_text("\n".join(json.dumps(p) for p in (PROBE, dict(PROBE, recommended="direct"), unmarked)))
            self.assertEqual(summarize_eval.recommended_agreement(path),
                             {"probes": 3, "with_recommendation": 2, "recommendation_matches_pick": 1})


if __name__ == "__main__":
    unittest.main()
