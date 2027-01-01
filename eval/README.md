# /eddy benchmark

Measures what the `/eddy` skill changes for an agent: how often it makes
Eddy's call, and what that costs in turns, tokens and time.

```
                  ┌─ --directions suite ─┬─ with /eddy ──── Directions + /eddy
 eval/tasks (40) ─┤                      └─ without ─────── Directions only
 pinned /eddy ────┤
                  └─ --bare suite ───────┬─ with /eddy ──── /eddy alone
                                         └─ without ─────── Bare agent
                                  │
                        claude plugin eval --json
                                  │
                   scripts/summarize_eval.py ── results/summary.json
```

Two runs of `claude plugin eval` give all four arms, since it runs every case
with and without the plugin. The directions arms get Eddy's standing directions
as a `CLAUDE.md`. Every prompt opens with "Start by using the /eddy skill if it
is available", as those directions ask, so the arms differ only in what is
installed.

## Tasks

| Family | What the agent does | Graded by |
| --- | --- | --- |
| `research` (10) | Picks the plan, metric, report or check for a research situation. | The choice Eddy made in public, linked in each task's `evidence`. |
| `voice` (10) | Drafts a post, email, abstract, note or release notes as Eddy, into `draft.md`. | Format rules, no semicolons or em dashes, no 8-word run copied from `VOICE.md`, and an LLM rubric drawn from `VOICE.md`. |
| `code` (10) | Edits a small Hydra ML project: a dataset, a baseline, a plot, run naming, a setting, a sweep, a port, a smoke check, a refactor and a results table. | Regexes and file checks on the edited files, plus an LLM rubric where a regex cannot tell. |
| `control` (10) | Answers questions about, or fixes, a small web shop that has nothing to do with Eddy. | The exact answer or edit, and no files it was not asked for. |

A task is one object in `tasks/<family>.json`: an `id`, a `prompt`, then
`options` and `pick` for a choice, or `checks`, `exists` and `rubric` for
graders, an optional `fixture` copied to `work/`, and the public `evidence` a
research, voice or code grader rests on.

## Design

It borrows from benchmarks of agent context files, skills and personalization:

| Benchmark | What this borrows |
| --- | --- |
| [AGENTbench](https://arxiv.org/abs/2602.11988) | The same tasks with and without the context file, with success and cost reported together. |
| [SkillsBench](https://arxiv.org/abs/2602.12670) | Matched arms with and without the skill, deterministic graders, and results per task family. |
| [SWE-Skills-Bench](https://arxiv.org/abs/2603.15401) | Tasks sampled where the skill should matter, since most skills add nothing to generic work. Controls check that it stays out of the way. |
| [PrefEval](https://arxiv.org/abs/2502.09597), [PersonaMem](https://arxiv.org/abs/2504.14225) | Grading whether an answer follows one person's preferences on requests they never saw. |
| [LaMP](https://arxiv.org/abs/2304.11406) | New instances of one person's choices, held out from what the model was given. |

- **Held out.** Every task is a new situation written for the benchmark. The
  builder refuses a task or fixture that shares 8 words in a row with the pinned
  `/eddy`, and tasks never enter the skill.
- **Paired.** Each difference is a mean over tasks, with a 95% bootstrap
  interval over tasks.
- **Judgment and cost together.** Score, turns, cost, tokens and time, for each
  family and arm.

Research tasks test whether `/eddy` carries Eddy's recorded choices into new
situations. They cannot tell whether those choices still hold for him. Agents
in a run read and edit files but cannot run shell commands, so code tasks are
graded on the files, not by running tests.

## Layout

| Path | What it is for |
| --- | --- |
| `tasks/` | The 40 tasks, one file per family. |
| `fixtures/mlproj/` | The Hydra ML project the code tasks edit. |
| `fixtures/shop/` | The web shop the control tasks read and edit. |
| `results/summary.json` | Aggregates of the last run, with no prompts or replies. |
| `results/benchmark.png` | Score and cost per family and arm in the last run. |
| `../scripts/build_eval_suite.py` | Builds a suite from the tasks and a pinned `/eddy`. |
| `../scripts/summarize_eval.py` | Pairs the arms and writes the summary. |

## Quick start

Needs Python 3.9 or newer and Claude Code 2.1.358 or newer, which has
`claude plugin eval`. `directions.md` holds the standing directions to test, so
keep it and the suites outside this repo.

```sh
git clone https://github.com/eddykang06/eddy && cd eddy
python3 scripts/build_eval_suite.py --out ../suite --directions ../directions.md
python3 scripts/build_eval_suite.py --out ../suite-bare --bare
for suite in ../suite ../suite-bare; do
  (cd "$suite" && claude plugin eval . --scaffold --keep-temp --no-publish --trust-plugin \
    --allow-tools Write Edit --model sonnet --runs 3 -j 6 --max-cost-usd 22 --json result.json)
done
python3 scripts/summarize_eval.py ../suite/result.json ../suite-bare/result.json
```

`--pin` picks the `/eddy` commit to test (default `origin/main`). `--keep-temp`
keeps the traces the summary reads tokens from. `--no-publish` keeps the report
local.

## Results

Sonnet on Claude Code 2.1.358, `/eddy` pinned at `a41e874`, 3 runs of every
task in every arm: 960 runs for $34.41.

![Score and cost per run for each family and arm](results/benchmark.png)

| Family | Bare | Directions | /eddy alone | Directions + /eddy | /eddy added to directions |
| --- | --- | --- | --- | --- | --- |
| `research` | 1.00 | 1.00 | 1.00 | 1.00 | +0.00 |
| `voice` | 0.73 | 0.76 | 0.93 | 0.96 | +0.20 (+0.09 to +0.29) |
| `code` | 0.68 | 0.71 | 0.95 | 0.98 | +0.27 (+0.08 to +0.49) |
| `control` | 1.00 | 1.00 | 1.00 | 1.00 | +0.00 |
| All 40 | 0.85 | 0.87 | 0.97 | 0.98 | +0.12 (+0.06 to +0.19) |
| Cost per run | $0.033 | $0.033 | $0.110 | $0.110 | +$0.078 |

- `/eddy` raised voice and code scores with or without the directions. The
  directions alone moved them by 0.04 at most.
- Every arm made Eddy's choice on all 10 research tasks, so that family does
  not yet separate the arms.
- Controls stayed at 1.00, so `/eddy` did not hurt unrelated work.
- `/eddy` costs about 7 more turns and 56,000 more tokens per task, mostly reading
  its docs. Turns, tokens and time per arm are in `results/summary.json`.

Reproduce it with the Quick start commands, adding `--pin a41e874` to both
builds.
