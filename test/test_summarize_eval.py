"""Tests for the /eddy benchmark summary.

Intent: Eddy asked for a direct measure of how much /eddy changes his agents'
decisions and efficiency. The fixture is two real results of the benchmark, one
from each suite, trimmed to the code-04 and research-04 cases and the fields the
summary reads. Three code-04 runs keep the usage line of their trace.
"""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import summarize_eval  # noqa: E402

FIXTURE = ROOT / "test" / "fixtures" / "eval"


def load(name):
    result = json.loads((FIXTURE / name).read_text())
    for case in result["cases"]:
        for runs in case["arms"].values():
            for run in runs:
                if "tracePath" in run:
                    run["tracePath"] = str(FIXTURE / "traces" / run["tracePath"])
    return result


class SummarizeTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.summary = summarize_eval.summarize([load("suite-d.json"), load("suite-b.json")])

    def test_each_suite_fills_its_own_two_arms(self):
        code = self.summary["families"]["code"]["arms"]
        self.assertEqual({arm: code[arm]["score"] for arm in code},
                         {"bare": 0.0, "directions": 0.0, "eddy_only": 1.0, "eddy": 1.0})

    def test_comparisons_pair_arms_by_case(self):
        comparison = self.summary["families"]["all"]["comparisons"]["eddy_vs_directions"]
        # code-04 turns: 17, 13 and 14 with /eddy against 4 each without. research-04: 9 against 1.
        self.assertAlmostEqual(comparison["turns"]["delta"], (32 / 3 + 8) / 2)
        self.assertEqual(comparison["score"]["delta"], 0.5)
        self.assertEqual(comparison["score"]["ci95"], [0.0, 1.0])

    def test_tokens_are_read_from_the_trace_result(self):
        arms = self.summary["families"]["code"]["arms"]
        runs = [12 + 3402 + 24198 + 122659, 8 + 2995 + 22947 + 63405, 10 + 2769 + 23102 + 78027]
        self.assertAlmostEqual(arms["eddy"]["tokens"], sum(runs) / 3)
        self.assertIsNone(arms["directions"]["tokens"])

    def test_summary_names_the_pinned_eddy_and_total_cost(self):
        self.assertEqual(self.summary["pin"], "a41e874")
        self.assertAlmostEqual(self.summary["cost_usd"], 17.1777285 + 17.2347794)


if __name__ == "__main__":
    unittest.main()
