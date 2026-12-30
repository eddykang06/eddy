# OPINIONS.md

This file is a compact map of Eddy Kang's public viewpoints, distilled from his X posts, website, papers and public code, and from statements he writes for this repo (see `content/`).
It is optimized for future LLM context, so it consolidates repeated signals and keeps evidence links sparse.

<!-- TODO(eddy): everything except "Engineering and code" is empty until the
first distillation run (DISTILL.md). Do not fill it by hand from memory: every opinion here should trace to something you
said or wrote in public. -->

## Engineering and code

### Simplicity comes first

Eddy treats clean, easy-to-read, compact code built on clear principles as a priority, not a preference.
He wants the smallest implementation that does the job well, with one direct path per operation and no options, layers or abstractions the problem does not need.
When simplicity pulls against generality, simplicity wins everywhere except at the few points an experiment is meant to vary.
Evidence: content/2026-12-28_eddy_engineering-principles.md, https://github.com/eddykang06/research-interns/blob/b930437d53da76de48a74c2436ffad4a25e37ee1/interns/AGENTS.md

### Look at existing work before building from scratch

Before designing or building a product or feature, Eddy wants similar apps and open-source projects looked at first.
They often hold ideas, patterns or whole parts that cut the work, and starting from nothing spends effort that reuse would save.
What gets borrowed still has to fit the problem, so reuse does not justify extra layers the project does not need.
Evidence: content/2026-12-29_eddy_reuse-before-building.md

### Products should be low friction and low noise

Eddy wants the products he engineers to be low friction for the person using them.
A user should reach what they want through few steps and controls, and should spend little thought on the parts that do not matter.
He wants little clutter and the most useful information possible in what he builds.
Evidence: content/2026-12-29_eddy_low-friction.md

### Writing avoids semicolons and em dashes

Eddy wants his writing to avoid semicolons and em dashes in general.
Two sentences joined by a semicolon can usually be split into two sentences, which reads cleaner.
Evidence: content/2026-12-30_eddy_no-semicolons-or-em-dashes.md

### Pipelines are dataset- and model-agnostic

Eddy builds machine learning training and evaluation pipelines so that a new dataset or model plugs in by changing one argument of the launch command, not by editing code.
Generality is deliberate at the swap points, such as dataset, model, objective and seed, and nowhere else: one code path loads data, trains, samples and evaluates for every choice.
Each component is chosen by name from a registry, so adding a dataset means one new module and one registry entry.
Settings are overridden from the command line, and one cluster job script runs any configuration.
Evidence: https://github.com/eddykang06/noise-robust-flowmaps/blob/1fcb456c86a676396a566ed8ce13b31314908047/tests/test_swap.py, https://github.com/eddykang06/noise-robust-flowmaps/blob/1fcb456c86a676396a566ed8ce13b31314908047/src/nrfm/datasets/__init__.py, https://github.com/eddykang06/noise-robust-flowmaps/blob/1fcb456c86a676396a566ed8ce13b31314908047/src/nrfm/config.py

### Cluster projects manage their config with Hydra

Eddy wants Hydra to manage configuration in every machine learning project that needs a cluster.
He ties it to the swappable pipelines above, where switching a dataset or model is a change to the command rather than to the code.
Evidence: content/2026-12-28_eddy_engineering-principles.md

### General code makes experiments reproducible and quick to iterate

Eddy keeps pipelines general because that is what makes experiments easy to reproduce and fast to iterate on.
A run is named by a hash of its settings, so rerunning the same command resumes that run from its checkpoint when one exists.
The hash covers configuration only, not code or data, so a matching name does not prove two runs used the same code.
A baseline is one override away rather than a separate script, which keeps comparisons cheap.
Evidence: https://github.com/eddykang06/noise-robust-flowmaps/blob/1fcb456c86a676396a566ed8ce13b31314908047/src/nrfm/config.py, https://github.com/eddykang06/noise-robust-flowmaps/blob/1fcb456c86a676396a566ed8ce13b31314908047/README.md, https://github.com/eddykang06/noise-robust-flowmaps/blob/1fcb456c86a676396a566ed8ce13b31314908047/scripts/train.sbatch

### Docs meet the same bar as code

Eddy wants writing and documentation, READMEs included, held to the same standard as his code.
That means short, plain and well organized, written for whoever has to read it.
Evidence: content/2026-12-28_eddy_engineering-principles.md, https://github.com/eddykang06/noise-robust-flowmaps/blob/1fcb456c86a676396a566ed8ce13b31314908047/README.md

### Agent work should not waste tokens

Eddy expects agents working for him to treat tokens as a cost and spend only what the work needs.
He states it as a rule for all agent work, not a setting for one project.
Evidence: content/2026-12-29_eddy_token-efficiency.md

### A coordinated agent workspace is worth recommending

Eddy does his engineering through an agent workspace and recommends that setup to others.
What he values is a workflow made efficient and low friction, with a lead agent that coordinates several projects at once.
Evidence: content/2026-12-29_x_agent-workspace.md

### Check ported code against the original

When code is ported from a paper's official release, Eddy tests it against outputs of the official implementation itself, not against his own reading of the paper or code.
Evidence: https://github.com/eddykang06/noise-robust-flowmaps/blob/1fcb456c86a676396a566ed8ce13b31314908047/tests/test_imf_reference.py

### Refactors keep results identical, and old runs keep loading

Eddy expects a refactor, layout change or upgrade to change no behavior: the same results, and earlier runs still usable.
The tests in his public code guard less than that: they check that paths still resolve, that every entry point still starts and that an upgrade keeps a project's own files.
Identical model outputs have been reported in the change itself, not guaranteed by a test, and nothing yet tests that old checkpoints still load.
Evidence: https://github.com/eddykang06/noise-robust-flowmaps/commit/1fcb456c86a676396a566ed8ce13b31314908047, https://github.com/eddykang06/noise-robust-flowmaps/blob/1fcb456c86a676396a566ed8ce13b31314908047/tests/test_layout.py, https://github.com/eddykang06/research-interns/blob/b930437d53da76de48a74c2436ffad4a25e37ee1/tests/upgrade.sh

### Every number and setting traces to its source

Eddy wants each reported number traceable to the run log and the commit that produced it.
Each config setting says where it came from: a paper, the paper's official code, the project itself, a guess, or a decision someone made.
Results are audited this way before anyone reports them, and a made-up number, citation or run is never acceptable.
Evidence: https://github.com/eddykang06/research-interns/blob/b930437d53da76de48a74c2436ffad4a25e37ee1/interns/AGENTS.md, https://github.com/eddykang06/noise-robust-flowmaps/blob/1fcb456c86a676396a566ed8ce13b31314908047/configs/cifar10.yaml

### Tools add little and leave your work alone

Eddy wants a tool to change the project it serves as little as it can, and reversibly.
A good tool keeps its files in one folder of its own, edits only the shared files it must, refuses to overwrite uncommitted work, and can be undone by reverting one commit.
Agents working in a project leave unrelated uncommitted work alone.
Evidence: https://github.com/eddykang06/research-interns/blob/b930437d53da76de48a74c2436ffad4a25e37ee1/README.md, https://github.com/eddykang06/research-interns/blob/b930437d53da76de48a74c2436ffad4a25e37ee1/interns/AGENTS.md

### Merged branches get deleted

Eddy wants a branch deleted once it is merged and no longer needed, both locally and on the remote.
It serves a wider aim: a git footprint kept clean in general.
Evidence: content/2026-12-29_eddy_git-footprint.md

### Cheap checks run before the cluster does

Eddy gives a pipeline a fast local check, such as a smoke test against a stand-in for the cluster scheduler, before any real cluster job runs.
Evidence: https://github.com/eddykang06/research-interns/blob/b930437d53da76de48a74c2436ffad4a25e37ee1/tests/smoke.sh

<!-- Possible first sections, to keep, rename or drop once real signals exist:
## Generative modeling research
## AI for science and medicine
## Research workflow and tooling
## Learning, school and career
-->
