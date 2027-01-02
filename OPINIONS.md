# OPINIONS.md

This file is a compact map of Eddy Kang's public viewpoints, distilled from his X posts, website, papers and public code, and from statements he writes for this repo (see `content/`).
It is optimized for future LLM context, so it consolidates repeated signals and keeps evidence links sparse.

<!-- TODO(eddy): review each opinion: keep it, reword it or cut it. Most were
inferred from choices in published work, not stated as opinions, and the two
papers are four-author course projects, so treat each as a working position. -->

## Engineering and code

### Simplicity comes first

Eddy treats clean, easy-to-read, compact code built on clear principles as a priority, not a preference.
He wants the smallest implementation that does the job well, with one direct path per operation and no options, layers or abstractions the problem does not need.
When simplicity pulls against generality, simplicity wins everywhere except at the few points an experiment is meant to vary.
Evidence: content/2026-12-28_eddy_engineering-principles.md, https://github.com/eddykang06/research-interns/blob/b930437d53da76de48a74c2436ffad4a25e37ee1/interns/AGENTS.md

### Look at existing work before building from scratch

Before designing or building a product or feature, Eddy wants existing tools, similar apps, open-source projects and other creators' work looked at first.
They often hold ideas, patterns or whole parts that cut the work, and starting from nothing spends effort that reuse would save.
What gets borrowed still has to fit the problem, so reuse does not justify extra layers the project does not need.
Evidence: content/2026-12-29_eddy_reuse-before-building.md, content/2027-01-02_eddy_engineering-habits.md

### When generation is cheap, discrimination has to get better

Eddy sees a tradeoff in society between two eras.
Where a high bar for selection rules, producing things has to improve in quality or quantity to meet it.
Where producing is easy, as in the age of AI, the ability to select has to improve in stringency or acuity.
So filtering noise and isolating signal should drive everything AI touches.
In code, that means strong criteria and the skill to cut slop and excess.
In school, where AI can do any class, it means choosing carefully which classes or parts are valuable enough to do without it.
It extends his high-signal and simplicity principles from products and code to how a person spends effort.
Evidence: content/2026-12-30_eddy_discrimination-and-generation.md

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

### Agents do the work first and hand over only what needs him

Eddy expects his agents to try everything they can themselves before asking him.
What reaches him should be only the part that truly needs him.
Evidence: content/2027-01-02_eddy_engineering-habits.md

### A coordinated agent workspace is worth recommending

Eddy does his engineering through an agent workspace and recommends that setup to others.
What he values is a workflow made efficient and low friction, with a lead agent that coordinates several projects at once.
Evidence: content/2026-12-29_x_agent-workspace.md

### Stress test, then keep stress testing

Eddy wants work tested rigorously and repeatedly, not judged by one passing run.
Testing goes on as the work changes, rather than stopping once the tests first pass.
Evidence: content/2027-01-02_eddy_engineering-habits.md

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

### The git footprint stays clean, private and outward facing

Eddy wants every commit under his own name, and secrets never in a file a repository holds.
The history stays tidy: a branch is deleted once it is merged and no longer needed, both locally and on the remote.
Public repos are polished for an outside reader.
Evidence: content/2026-12-29_eddy_git-footprint.md, content/2027-01-02_eddy_engineering-habits.md

### Small changes go straight to main

Eddy wants minor changes committed directly to main rather than through a pull request.
That covers small layout tweaks to a website, small wording fixes in a README and changes of similar weight.
Pull requests are for medium to large changes that really shift a project's structure, layout or ideology.
Evidence: content/2026-12-30_eddy_direct-to-main.md

### Cheap checks run before the cluster does

Eddy gives a pipeline a fast local check, such as a smoke test against a stand-in for the cluster scheduler, before any real cluster job runs.
Evidence: https://github.com/eddykang06/research-interns/blob/b930437d53da76de48a74c2436ffad4a25e37ee1/tests/smoke.sh

## Research

### Generative models for science should learn from the noisy data they have

Eddy holds that scientific data is mostly noisy, and clean samples are scarce.
Throwing noisy samples away leaves a small set that invites memorization, and treating them as clean learns the corruption.
He prefers methods that use noisy samples as they are, with the noise modeled instead of removed first.
The guarantee behind this assumes noise of known or estimable level, so other corruptions are only approximately covered.
Evidence: https://eddykang.com/noise-robust-flowmaps/, https://eddykang.com/images/noise-robust-flowmaps.pdf

### What a model costs to run is worth designing for

Eddy treats inference cost as a design target, not an afterthought.
He is willing to give up some quality for a large cut in latency, and says the trade openly.
He favors few-step generators over methods that need many network evaluations per sample, for the same reason.
Evidence: https://eddykang.com/robot-distillation/, https://eddykang.com/noise-robust-flowmaps/

### Simple, self-contained methods with little compute are part of the contribution

Eddy frames a one-stage recipe with no teacher and no extra machinery as a result in itself.
A compact model that trains cheaply and reproduces easily counts in its favor.
Evidence: https://eddykang.com/noise-robust-flowmaps/, https://github.com/eddykang06/mini-gLM

### Evaluate on the conditions the claim is about

Eddy holds out whatever a result is claimed to generalize to, such as an unseen condition, an independent dataset or a later period, not only a random split.
A random split would flatter a claim about the unseen.
Evidence: https://github.com/eddykang06/phenotype-prediction, https://github.com/eddykang06/singlecell-CVAE

### State significance and limits plainly

Eddy reports a weak result as weak, gives the test behind it and lists what the evaluation could not cover.
Gains that are not significant are not dressed up, and a method's assumptions are stated next to its guarantee.
Evidence: https://eddykang.com/robot-distillation/, https://eddykang.com/images/noise-robust-flowmaps.pdf

## Agents and research workflow

### Coding agents can run research directions inside hard limits, and the researcher keeps the final say

Eddy lets agents run research directions in parallel, bounded by a compute budget gate and one branch per agent.
Software work can be handed off and abstracted away, but research cannot: the researcher keeps watching the exact experiments, theory and ideas being built.
The researcher writes the briefs, wins any conflict with the lead agent and alone ends a direction, and an agent that meets a stop condition waits.
His papers draw the same line: AI may help with code, analysis and editing, while the authors choose the direction and own the content.
Evidence: https://github.com/eddykang06/research-interns/releases/tag/v0.2.0, https://eddykang.com/images/robot-distillation.pdf, content/2027-01-02_eddy_engineering-habits.md

### Agent coordination belongs in plain markdown and git

Eddy keeps briefs, notes and shared agent instructions as markdown on git branches, so any editor and any agent works.
Coordination that lives in plain files stays inspectable and does not tie him to one orchestrator.
Evidence: https://github.com/eddykang06/research-interns/blob/b930437d53da76de48a74c2436ffad4a25e37ee1/README.md
