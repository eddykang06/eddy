#!/usr/bin/env python3
"""Build the /eddy benchmark as a suite for `claude plugin eval`.

Copies /eddy at a pinned commit into a plugin folder and writes one case per
task in eval/tasks/. `claude plugin eval` runs every case with and without the
plugin. A suite built with --directions compares /eddy against standing
directions only. A suite built with --bare compares /eddy alone against a bare
agent.

    python3 scripts/build_eval_suite.py --out DIR (--directions FILE | --bare) [--pin REF]

The directions file is private, so the suite must stay outside this repo.
"""
import argparse
import hashlib
import json
import random
import re
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_private_leak import grams  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
TASKS = ROOT / "eval" / "tasks"
FIXTURES = ROOT / "eval" / "fixtures"
DOCS = ["ENTRY.md", "OPINIONS.md", "VOICE.md", "TOOLS.md", "RESEARCH.md"]
READ_TOOLS = ["Read", "Glob", "Grep", "Skill"]
EDIT_TOOLS = READ_TOOLS + ["Write", "Edit"]
MAX_TURNS = {"code": 30}
TIMEOUT = {"code": 600}

SKILL = """---
name: eddy
description: >
  Summon Eddy Kang to help with research and building.
  Use on /eddy or when asked how Eddy thinks, researches, builds, or writes.
  Also use when writing, checking or reviewing research code, commits and
  pull requests, making plots, or keeping a project notebook.
user-invocable: true
---

# /eddy

Read the full local copies of `ENTRY.md`, `RESEARCH.md`, `TOOLS.md`,
`OPINIONS.md` and `VOICE.md` in this skill's folder. When an answer needs
Eddy's actual words, open only the matching files under `content/`. Then follow
`ENTRY.md` to answer the user.
"""

# Eddy's standing directions tell agents to read /eddy at the start of each task,
# so every arm gets the same sentence. Without the plugin it has nothing to invoke.
START = "You work for Eddy Kang. Start by using the /eddy skill if it is available."
LEAD = {"research": "Decide this research question as Eddy would."}
FIXTURE_NOTE = "The project is in `work/`. You cannot run shell commands, so read and edit files only."
DRAFT_NOTE = "Write only the draft to `draft.md`."
CHOICE_NOTE = "End your reply with one line `CHOICE: <value>` using an option value."


def target(on):
    if on == "reply":
        return "last_message"
    if on == "created":
        return "files"
    return "{source: file, path: %s}" % on


def write_grader(case, name, fields, body=""):
    # Values are written as given: targets are YAML flow mappings, not strings.
    lines = ["---"] + [f"{key}: {value}" for key, value in fields.items()] + ["---"]
    (case / "graders").mkdir(exist_ok=True)
    (case / "graders" / f"{name}.md").write_text("\n".join(lines) + "\n" + (f"\n{body}\n" if body else ""))


def regex_grader(case, name, pattern, match, on="reply", flags="m"):
    # JavaScript runs these patterns, and it rejects inline flags such as (?i).
    if re.search(r"\(\?[a-z]", pattern):
        sys.exit(f"{case.name}/{name}: use the flags field, not an inline flag")
    fields = {"type": "regex", "pattern": json.dumps(pattern)}
    if flags:
        fields["flags"] = flags
    write_grader(case, name, {**fields, "match": match, "target": target(on)})


def listed_options(options, seed):
    # A fixed shuffle per task keeps option position from correlating with the pick.
    options = list(options)
    random.Random(hashlib.sha256(seed.encode()).hexdigest()).shuffle(options)
    return "\n".join(f"- `{o['value']}`: {o['label']}" for o in options)


def prompt_of(task, family):
    parts = [START, LEAD.get(family), task.get("fixture") and FIXTURE_NOTE, task["prompt"],
             family == "voice" and DRAFT_NOTE]
    prompt = " ".join(p for p in parts if p)
    if task.get("options"):
        prompt += f"\n\nOptions:\n{listed_options(task['options'], task['id'])}\n\n{CHOICE_NOTE}"
    return prompt


def copy_check(words):
    """A pattern matching any 8-word run of `words`, across any punctuation or case."""
    runs = {r"[^A-Za-z0-9]+".join(words[i:i + 8]) for i in range(len(words) - 7)}
    return "|".join(sorted(runs))


def write_case(evals, task, family, directions, voice_words):
    case = evals / task["id"]
    (case / "graders").mkdir(parents=True)
    tools = EDIT_TOOLS if task.get("fixture") or family == "voice" else READ_TOOLS
    meta = {"name": task["id"], "tags": [family], "plugins": ["../.."], "runs": 3,
            "max_turns": MAX_TURNS.get(family, 14), "timeout_seconds": TIMEOUT.get(family, 300),
            "allowed_tools": tools}
    head = "\n".join(f"{k}: {json.dumps(v)}" for k, v in meta.items())
    (case / "prompt.md").write_text(f"---\n{head}\n---\n\n{prompt_of(task, family)}\n")

    # Counts as a plugin-fired indicator under with-without, not as part of the score.
    write_grader(case, "skill-fired", {"type": "tool_used", "tool": "Skill", "min": 1})
    if task.get("options"):
        regex_grader(case, "pick", rf"^CHOICE:\s*{re.escape(task['pick'])}\s*$", "contains")
    for check in task.get("checks", []):
        regex_grader(case, check["name"], check["pattern"], check["match"], check["on"], check.get("flags", "m"))
    for i, path in enumerate(task.get("exists", [])):
        write_grader(case, f"exists-{i}", {"type": "file_exists", "path": json.dumps(path)})
    if task.get("rubric"):
        on = task.get("rubric_on", "draft.md" if family == "voice" else "reply")
        write_grader(case, "rubric", {"type": "llm", "focus": target(on)}, task["rubric"])
    if family == "voice":
        regex_grader(case, "no-semicolon-or-em-dash", "[;\u2014]", "not_contains", "draft.md")
        regex_grader(case, "no-voice-copy", copy_check(voice_words), "not_contains", "draft.md", "i")

    lines = ["#!/bin/bash", "set -e"]
    if directions is not None:
        lines.append(f"cat > CLAUDE.md <<'DIRECTIONS'\n{directions}\nDIRECTIONS")
    if task.get("fixture"):
        shutil.copytree(FIXTURES / task["fixture"], case / "fixture")
        lines.append(f"cp -R '{case / 'fixture'}' work")
    (case / "scaffold.sh").write_text("\n".join(lines) + "\n")
    (case / "scaffold.sh").chmod(0o755)
    (case / "case.yaml").write_text(
        f'schema_version: "1.1"\nname: {task["id"]}\ncontext:\n  scaffold_script: scaffold.sh\n'
    )
    return case


def held_out(tasks, skill):
    """Exit when a task or its fixture shares 8 words in a row with the pinned /eddy copy."""
    pinned = set()
    for path in skill.rglob("*.md"):
        pinned |= grams(path.read_text())
    texts = [(task["id"], "\n".join([task["prompt"], task.get("rubric", "")]
                                    + [o["label"] for o in task.get("options", [])])) for _, task in tasks]
    for fixture in sorted({task["fixture"] for _, task in tasks if task.get("fixture")}):
        texts += [(str(p.relative_to(FIXTURES)), p.read_text()) for p in (FIXTURES / fixture).rglob("*") if p.is_file()]
    for name, text in texts:
        shared = grams(text) & pinned
        if shared:
            sys.exit(f"{name} is not held out: it shares '{min(shared)}' with the pinned /eddy")


def copy_pinned(pin, out, bare):
    skill = out / "skills" / "eddy"
    skill.mkdir(parents=True)
    unpacked = out / ".pinned"
    unpacked.mkdir()
    archive = subprocess.run(["git", "-C", str(ROOT), "archive", pin], capture_output=True, check=True).stdout
    subprocess.run(["tar", "-x", "-C", str(unpacked)], input=archive, check=True)
    for doc in DOCS:
        shutil.copy(unpacked / doc, skill / doc)
    shutil.copytree(unpacked / "content", skill / "content")
    shutil.rmtree(unpacked)
    (skill / "SKILL.md").write_text(SKILL)
    (out / ".claude-plugin").mkdir()
    # summarize_eval.py reads the -bare suffix to name the arms of each result.
    version = f"pinned-{pin[:7]}" + ("-bare" if bare else "")
    (out / ".claude-plugin" / "plugin.json").write_text(
        json.dumps({"name": "eddy", "version": version, "description": "Pinned /eddy copy for evals"})
    )
    return skill


def build(out, pin, directions=None):
    """Write the suite. With no directions file, neither arm gets standing directions."""
    out = Path(out).resolve()
    if ROOT in out.parents or out == ROOT:
        sys.exit("refusing to write the suite inside this repo: it holds the private directions")
    if out.exists():
        sys.exit(f"{out} exists")
    directions = Path(directions).read_text().rstrip() if directions else None
    pin = subprocess.run(["git", "-C", str(ROOT), "rev-parse", pin], capture_output=True, text=True, check=True).stdout.strip()
    tasks = [(path.stem, task) for path in sorted(TASKS.glob("*.json")) for task in json.loads(path.read_text())]
    out.mkdir(parents=True)
    skill = copy_pinned(pin, out, directions is None)
    held_out(tasks, skill)
    voice_words = re.findall(r"[A-Za-z0-9]+", (skill / "VOICE.md").read_text())
    evals = out / "evals"
    counts = {}
    for family, task in tasks:
        write_case(evals, task, family, directions, voice_words)
        counts[family] = counts.get(family, 0) + 1
    return pin, counts


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", required=True)
    arms = parser.add_mutually_exclusive_group(required=True)
    arms.add_argument("--directions", help="standing directions, written as CLAUDE.md in every case")
    arms.add_argument("--bare", action="store_true", help="no standing directions in either arm")
    parser.add_argument("--pin", default="origin/main", help="the /eddy commit to test (default: origin/main)")
    args = parser.parse_args()
    pin, counts = build(args.out, args.pin, args.directions)
    listed = ", ".join(f"{n} {family}" for family, n in counts.items())
    print(f"built {listed} at /eddy {pin[:7]}{'' if args.directions else ' without directions'} in {args.out}")


if __name__ == "__main__":
    main()
