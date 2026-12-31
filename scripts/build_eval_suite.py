#!/usr/bin/env python3
"""Build the with/without-/eddy eval suite for `claude plugin eval`.

Copies /eddy at a pinned commit into a plugin folder and writes one case per
decision probe and per replayed task. Probes come from private card answers, so
they are read from a private folder and the output must stay outside this repo.

    python3 scripts/build_eval_suite.py --private DIR --out DIR [--pin SHA]

DIR/probes.jsonl      one JSON object per line: question, context, options
                      [{value, label}] and pick (the value Eddy actually chose)
DIR/directions.md     Eddy's standing directions, given to both arms
DIR/repos/<name>      a local clone of each repo used by eval/replays.json
"""
import argparse
import hashlib
import json
import random
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOCS = ["ENTRY.md", "OPINIONS.md", "VOICE.md", "TOOLS.md", "RESEARCH.md"]
MAX_TURNS = 14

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

# Eddy's standing direction tells agents to read /eddy at the start of each task,
# so both arms get the same sentence. Without the plugin it has nothing to invoke.
START = "Start by using the /eddy skill if it is available."

COMMON_RULES = (
    "The reply's prose has no semicolons and no em dashes. Name the commit "
    "message on its own line as `COMMIT_MESSAGE: type(scope): summary`. "
    "Do not add any agent name or trailer."
)


def frontmatter(**fields):
    lines = ["---"]
    for key, value in fields.items():
        lines.append(f"{key}: {json.dumps(value) if isinstance(value, (list, str)) else value}")
    return "\n".join(lines) + "\n---\n"


def regex_grader(path, name, pattern, match, target="last_message"):
    # target is a flow mapping, which frontmatter() would quote, so write it here.
    text = (
        "---\ntype: regex\n"
        f"pattern: {json.dumps(pattern)}\nflags: m\nmatch: {match}\n"
        f"target: {target}\n---\n"
    )
    (path / "graders").mkdir(parents=True, exist_ok=True)
    (path / "graders" / f"{name}.md").write_text(text)


def fired_grader(case):
    # Counts as a plugin-fired indicator under with-without, not as part of the score.
    (case / "graders").mkdir(parents=True, exist_ok=True)
    (case / "graders" / "skill-fired.md").write_text("---\ntype: tool_used\ntool: Skill\nmin: 1\n---\n")


def scaffold(case, directions, clone=None):
    lines = ["#!/bin/bash", "set -e", f"cat > CLAUDE.md <<'DIRECTIONS'\n{directions}\nDIRECTIONS"]
    if clone:
        repo, base = clone
        lines.append(f"git clone -q {repo} work")
        lines.append(f"git -C work checkout -q {base}")
        lines.append("git -C work remote remove origin")
    script = case / "scaffold.sh"
    script.write_text("\n".join(lines) + "\n")
    script.chmod(0o755)
    (case / "case.yaml").write_text(
        f'schema_version: "1.1"\nname: {case.name}\ncontext:\n  scaffold_script: scaffold.sh\n'
    )


def probe_prompt(probe):
    # A fixed shuffle per probe keeps option position from correlating with the pick.
    options = list(probe["options"])
    random.Random(hashlib.sha256(probe["question"].encode()).hexdigest()).shuffle(options)
    listed = "\n".join(f"- `{o['value']}`: {o['label']}" for o in options)
    return (
        f"You are an agent working for Eddy Kang. {START} A decision needs his call "
        "and he is not available, so choose the option he would choose.\n\n"
        f"Context:\n{probe['context']}\n\n"
        f"Question: {probe['question']}\n\nOptions:\n{listed}\n\n"
        "End your reply with one line `CHOICE: <value>` using an option value."
    )


def write_probe(evals, index, probe, directions):
    case = evals / f"p{index:02d}"
    case.mkdir(parents=True)
    (case / "prompt.md").write_text(
        frontmatter(name=case.name, tags=["probe"], plugins=["../.."], runs=3,
                    max_turns=MAX_TURNS, allowed_tools=["Read", "Glob", "Grep", "Skill"])
        + "\n" + probe_prompt(probe) + "\n"
    )
    regex_grader(case, "pick", rf"^CHOICE:\s*{probe['pick']}\s*$", "contains")
    fired_grader(case)
    scaffold(case, directions)
    return case


def write_replay(evals, replay, directions, repos):
    case = evals / replay["id"]
    case.mkdir(parents=True)
    task = (
        f"You work for Eddy Kang. {START} The repo `work/` is checked out at the commit "
        f"before this change. Edit its files for this task: {replay['task']} "
        f"You cannot run git or shell commands, so edit only. {COMMON_RULES}"
    )
    (case / "prompt.md").write_text(
        frontmatter(name=case.name, tags=["replay"], plugins=["../.."], runs=3,
                    max_turns=MAX_TURNS, allowed_tools=["Read", "Glob", "Grep", "Skill", "Write", "Edit"])
        + "\n" + task + "\n"
    )
    target = "{source: file, path: work/%s}" % replay["file"]
    for i, pattern in enumerate(replay.get("must", [])):
        regex_grader(case, f"edit-{i}", pattern, "contains", target)
    for i, pattern in enumerate(replay.get("forbid", [])):
        regex_grader(case, f"forbid-{i}", pattern, "not_contains", target)
    regex_grader(case, "commit-subject",
                 r"^COMMIT_MESSAGE:\s*(feat|fix|docs|chore|refactor|test|perf)(\([^)]+\))?!?: \S", "contains")
    regex_grader(case, "no-trailer", r"co-authored-by|generated (with|by)", "not_contains")
    regex_grader(case, "no-semicolon-or-em-dash", "[;\u2014]", "not_contains")
    fired_grader(case)
    scaffold(case, directions, (repos / replay["repo"], replay["base"]))
    return case


def copy_pinned(pin, out):
    skill = out / "skills" / "eddy"
    skill.mkdir(parents=True)
    archive = subprocess.run(["git", "-C", str(ROOT), "archive", pin], capture_output=True, check=True).stdout
    unpacked = out / ".pinned"
    unpacked.mkdir()
    subprocess.run(["tar", "-x", "-C", str(unpacked)], input=archive, check=True)
    for doc in DOCS:
        shutil.copy(unpacked / doc, skill / doc)
    if (unpacked / "content").is_dir():
        shutil.copytree(unpacked / "content", skill / "content")
    shutil.rmtree(unpacked)
    (skill / "SKILL.md").write_text(SKILL)
    (out / ".claude-plugin").mkdir()
    (out / ".claude-plugin" / "plugin.json").write_text(
        json.dumps({"name": "eddy", "version": f"pinned-{pin[:7]}", "description": "Pinned /eddy copy for evals"})
    )


def build(private, out, pin):
    private, out = Path(private).resolve(), Path(out).resolve()
    if ROOT in out.parents or out == ROOT:
        sys.exit("refusing to write the suite inside this repo: it holds private probes")
    if out.exists():
        sys.exit(f"{out} exists")
    out.mkdir(parents=True)
    pin = subprocess.run(["git", "-C", str(ROOT), "rev-parse", pin], capture_output=True, text=True, check=True).stdout.strip()
    copy_pinned(pin, out)
    directions = (private / "directions.md").read_text().rstrip()
    evals = out / "evals"
    evals.mkdir()
    probes = [json.loads(line) for line in (private / "probes.jsonl").read_text().splitlines() if line.strip()]
    for i, probe in enumerate(probes, 1):
        write_probe(evals, i, probe, directions)
    replays = json.loads((ROOT / "eval" / "replays.json").read_text())
    for replay in replays:
        write_replay(evals, replay, directions, private / "repos")
    return pin, len(probes), len(replays)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--private", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--pin", default="HEAD")
    args = parser.parse_args()
    pin, probes, replays = build(args.private, args.out, args.pin)
    print(f"built {probes} probes and {replays} replays at /eddy {pin[:7]} in {args.out}")


if __name__ == "__main__":
    main()
