"""Tests for the /eddy benchmark builder.

Intent: Eddy asked for a representative benchmark that shows how the /eddy skill
helps his agents, drawn from how similar benchmarks are built: the same tasks
run bare, with standing directions only, with /eddy alone and with both, on task
families where /eddy should matter plus controls, held out from the pinned /eddy.
"""
import csv
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import build_eval_suite  # noqa: E402

SHOP = ROOT / "eval" / "fixtures" / "shop"
DIRECTIONS = "# Standing directions\n\n- Avoid semicolons and em dashes in all writing.\n"


def grader_pattern(case, name):
    text = (case / "graders" / f"{name}.md").read_text()
    return json.loads(re.search(r"^pattern: (.*)$", text, re.M).group(1))


def build(out, **kwargs):
    with open(out.parent / "directions.md", "w") as f:
        f.write(DIRECTIONS)
    directions = None if kwargs.get("bare") else out.parent / "directions.md"
    return build_eval_suite.build(out, "HEAD", directions)


class BuildTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.with_directions = Path(cls.tmp.name) / "suite"
        cls.bare = Path(cls.tmp.name) / "bare" / "suite"
        cls.bare.parent.mkdir()
        cls.counts = build(cls.with_directions)[1]
        build(cls.bare, bare=True)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def case(self, name, suite=None):
        return (suite or self.with_directions) / "evals" / name

    def scaffold(self, name, suite):
        work = Path(self.tmp.name) / f"run-{suite.parent.name}-{name}"
        work.mkdir()
        subprocess.run(["bash", str(self.case(name, suite) / "scaffold.sh")], cwd=work, check=True)
        return work

    def test_four_families_of_ten_tasks(self):
        self.assertEqual(self.counts, {"code": 10, "control": 10, "research": 10, "voice": 10})

    def test_only_the_directions_suite_gives_agents_the_directions(self):
        with_directions = self.scaffold("control-05", self.with_directions)
        bare = self.scaffold("control-05", self.bare)
        self.assertEqual((with_directions / "CLAUDE.md").read_text(), DIRECTIONS)
        self.assertFalse((bare / "CLAUDE.md").exists())
        for work in (with_directions, bare):
            self.assertEqual((work / "work" / "app" / "cart.js").read_text(), (SHOP / "app" / "cart.js").read_text())

    def test_plugin_version_marks_the_bare_suite(self):
        read = lambda suite: json.loads((suite / ".claude-plugin" / "plugin.json").read_text())["version"]
        self.assertFalse(read(self.with_directions).endswith("-bare"))
        self.assertTrue(read(self.bare).endswith("-bare"))

    def test_prompt_lists_options_without_the_pick_or_its_evidence(self):
        task = json.loads((ROOT / "eval" / "tasks" / "research.json").read_text())[3]
        prompt = (self.case(task["id"]) / "prompt.md").read_text()
        for option in task["options"]:
            self.assertIn(f"`{option['value']}`: {option['label']}", prompt)
        self.assertNotIn(task["evidence"], prompt)

    def test_pick_grader_accepts_only_the_recorded_choice(self):
        pattern = grader_pattern(self.case("research-04"), "pick")
        accepts = lambda reply: re.search(pattern, reply, re.M) is not None
        self.assertTrue(accepts("The gain is weak.\nCHOICE: plain"))
        self.assertFalse(accepts("CHOICE: relative"))
        self.assertFalse(accepts("CHOICE: plain-ish"))

    def test_control_answers_match_the_fixture_files(self):
        with open(SHOP / "orders.csv") as f:
            paid = sum(float(r["amount"]) for r in csv.DictReader(f) if r["status"] == "paid")
        errors = Counter(line.split()[4] for line in (SHOP / "server.log").read_text().splitlines() if " ERROR " in line)
        users = json.loads((SHOP / "users.json").read_text())
        port = re.search(r'"(\d+):3000"', (SHOP / "docker-compose.yml").read_text()).group(1)
        answers = {
            "control-01": f"{paid:.2f}",
            "control-02": errors.most_common(1)[0][0],
            "control-03": port,
            "control-04": str(sum(u["role"] == "admin" and u["active"] for u in users)),
        }
        for name, answer in answers.items():
            self.assertRegex(f"Counted.\nANSWER: {answer}", re.compile(grader_pattern(self.case(name), "answer"), re.M), name)

    def test_voice_copy_grader_catches_copied_voice_text_only(self):
        pattern = re.compile(grader_pattern(self.case("voice-03"), "no-voice-copy"), re.I)
        copied = "OPENS short emails directly on the point, and finishes in a few sentences!"
        self.assertIn("Opens short emails directly on the point and finishes in a few sentences.", (ROOT / "VOICE.md").read_text())
        self.assertIsNotNone(pattern.search(copied))
        fresh = "Yes, I can rerun it with 3 seeds. The queue is long, so it lands Monday. Thanks!"
        self.assertIsNone(pattern.search(fresh))

    def test_voice_drafts_are_graded_on_the_draft_file(self):
        graders = self.case("voice-03") / "graders"
        self.assertIn("focus: {source: file, path: draft.md}", (graders / "rubric.md").read_text())
        self.assertIn("target: {source: file, path: draft.md}", (graders / "no-voice-copy.md").read_text())


class RefusalTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.tasks = Path(self.tmp.name) / "tasks"
        shutil.copytree(ROOT / "eval" / "tasks", self.tasks)
        self.addCleanup(setattr, build_eval_suite, "TASKS", build_eval_suite.TASKS)
        build_eval_suite.TASKS = self.tasks

    def add_task(self, task):
        path = self.tasks / "control.json"
        path.write_text(json.dumps(json.loads(path.read_text()) + [task]))

    def build(self):
        return build(Path(self.tmp.name) / "suite")

    def test_refuses_a_task_copied_from_the_pinned_eddy(self):
        sentence = "Throwing noisy samples away leaves a small set that invites memorization"
        self.assertIn(sentence, (ROOT / "OPINIONS.md").read_text())
        self.add_task({"id": "control-11", "prompt": f"{sentence}. Is that right?"})
        with self.assertRaises(SystemExit) as refused:
            self.build()
        self.assertIn("control-11 is not held out", str(refused.exception))

    def test_refuses_an_inline_regex_flag_that_javascript_rejects(self):
        self.add_task({"id": "control-11", "prompt": "Show the logo.",
                       "checks": [{"name": "logo", "on": "reply", "pattern": "(?i)logo", "match": "contains"}]})
        with self.assertRaises(SystemExit):
            self.build()

    def test_refuses_to_build_inside_the_repo(self):
        with self.assertRaises(SystemExit):
            build_eval_suite.build(ROOT / "suite", "HEAD")


if __name__ == "__main__":
    unittest.main()
