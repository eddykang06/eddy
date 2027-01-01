# Toward a representative /eddy benchmark

The first run (see `README.md`) shows `/eddy` adds cost and no measurable gain on 37 decision probes and 10 small edits. Those tasks mostly test rules the agents already get as standing directions, so they cannot show what `/eddy` adds. This page designs a benchmark that can.

## What similar work does

| Benchmark | Design we borrow |
| --- | --- |
| [AGENTbench](https://arxiv.org/abs/2602.11988) (repository context files) | Same tasks with no file, a generated file and a developer-written file. Reports success and cost together. Finds context files often raise cost 20% or more for no gain. |
| [SkillsBench](https://arxiv.org/abs/2602.12670) (agent skills) | Matched no-skill and curated-skill arms, deterministic verifiers, effects reported per domain. Finds focused skills help and self-generated skills do not. |
| [SWE-Skills-Bench](https://arxiv.org/pdf/2603.15401) | Skills per task type. Most skills give zero gain on software tasks, so sample where the skill should matter. |
| [PrefEval](https://arxiv.org/abs/2502.09597) and [PersonaMem](https://arxiv.org/abs/2504.14225) (personalization) | Score whether an answer follows a person's stated and implied preferences, including preferences that only apply to some queries. |
| LaMP | Hold out the person's own past outputs and score imitation. Needs per-person history, which Eddy's writing can supply. |

## Design

1. **Three arms, not two.** No skill, standing directions only (today's without arm), and `/eddy`. The middle arm isolates what `/eddy` adds beyond rules the agents already have.
2. **Tasks where `/eddy` should matter.** Today's tasks are README and style edits. Add four families, each with a deterministic or rubric grader:
   - **Research decisions.** Pick the experiment, baseline or plot for a described research situation. Graded against Eddy's recorded choice.
   - **Drafting in his voice.** Reply, abstract or post. Graded by a held-out-author classifier plus a rubric from `VOICE.md`, with a check against leaking `VOICE.md` text.
   - **Code and repo work in ML projects.** Hydra configs, dataset-agnostic eval scripts, standard matplotlib figures. Graded by running tests and linting for the stated conventions.
   - **Workflow choices.** Commit to main or open a pull request, branch cleanup, agent files off main. Graded against the captain's decisions.
3. **Include tasks where `/eddy` should stay out of the way.** Unrelated tasks catch a skill that adds cost or pushes its opinions everywhere, the failure AGENTbench reports.
4. **Hold out, then refresh.** Probes come only from decisions made after the pinned `/eddy` commit. Each refresh adds newer ones, so the distillation never trains on its test.
5. **Report judgment and cost together.** Agreement or pass rate, plus turns, tokens, cost and time, with paired bootstrap intervals and at least 5 runs per arm.
6. **Break results down.** By task family, by model, and by whether `/eddy` fired, since SkillsBench shows effects differ sharply by domain.

## Build order

1. Add the standing-directions-only arm to the runner.
2. Write 10 research-decision and 10 voice tasks from public posts and papers after the pin.
3. Add 10 ML-project code tasks with runnable checks.
4. Add the unrelated-task control set.
5. Rerun after `ENTRY.md`'s open sections are filled, then again on each daily refresh.
