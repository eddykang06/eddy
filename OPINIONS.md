# OPINIONS.md

A compact map of Eddy Kang's public viewpoints, distilled from Eddy's X posts,
website, papers and repos (see `content/`). It is written for an agent's
context: repeated signals are merged into one statement, and evidence links stay
sparse.

_Last updated: 2026-12-29 (Engineering and code only)_
_Latest source window: Eddy's statement of 2026-12-28; public code through 2026-12-17_

<!-- TODO(eddy): empty until the first distillation run (DISTILL.md). Do not
fill it by hand from memory: every opinion here should trace to something you
said or wrote in public. -->

## How to read and maintain this file

- Each `###` heading is one durable opinion, stated as a claim.
- The paragraph under it gives the belief, the reason behind it, and the
  caveat when there is one.
- `Evidence:` lists one to three links into the public record, not every
  mention.
- Technical details are evidence for an opinion, never the opinion itself.
- Sections reorganize when a better grouping appears; they are not kept by
  inertia, and the file is not an append-only log.

## Template

### <An opinion, stated as a claim>

<What Eddy believes, why, and the condition under which it stops holding.>
Evidence: <link>, <link>

## Engineering and code

Written from Eddy's own statement
([content/2026-12-28_eddy_engineering-principles.md](content/2026-12-28_eddy_engineering-principles.md)),
then the principles his public code shows and he confirmed. The first five are
his words; the rest are inferred from code and kept only because he agreed.

### Simplicity rules

Eddy wants "clean, readable, concise, and principled code" and implementations
that are "minimal yet effective", with no "overly complex solutions or
implementations when they aren't needed". He calls it a priority. When it
pulls against generality (next claim), simplicity wins everywhere except the
swap points named there.
Evidence: [his statement](content/2026-12-28_eddy_engineering-principles.md), [research-interns agent rules, "Keep code small: one direct path per operation, no speculative options"](content/2026-12-06_github_research-interns-agents.md)

### Pipelines are dataset- and model-agnostic

Training and eval pipelines should let "new datasets or models" slot in "with a
single change in the slurm or shell command". Generality is deliberate at the
swap points (dataset, model, objective, seed) and nowhere else: one direct code
path builds data, trains, samples and evaluates for every choice. In
noise-robust-flowmaps the flow map and corruption are "each chosen by config
alone"; each component is picked by name, so a new dataset is one module plus
one registry line; dotted `key=value` overrides and one `train.sbatch` run any
command; and the clean-only baseline is one flag, `data.keep_noisy=false`.
Evidence: [test_swap.py](content/2026-12-17_github_noise-robust-flowmaps-test-swap.md), [dataset registry](content/2026-12-17_github_noise-robust-flowmaps-datasets.md), [config overrides](content/2026-12-17_github_noise-robust-flowmaps-config.md)

### Hydra manages machine learning projects that use a cluster

Eddy wants Hydra for "all" of his machine learning projects that need a
cluster, and names [njwfish/big_things](https://github.com/njwfish/big_things)
as "a great example". That repository is not his; it is the model he points
to. noise-robust-flowmaps predates this rule and uses its own YAML loader with
dotted overrides, one file per whole setup, rather than Hydra; moving it over
has not been asked for.
Evidence: [his statement](content/2026-12-28_eddy_engineering-principles.md), [noise-robust-flowmaps config loader](content/2026-12-17_github_noise-robust-flowmaps-config.md)

### General code makes experiments reproducible and quick to iterate

Keeping pipelines and code general "enables reproducibility and easy iteration
on experiments". In noise-robust-flowmaps the run id hashes everything training
reads, so rerunning a command resumes the same run, and the clean-only baseline
is one override away.
Evidence: [run id in config.py](content/2026-12-17_github_noise-robust-flowmaps-config.md), [README, Outputs](content/2026-12-17_github_noise-robust-flowmaps-readme.md), [train.sbatch](content/2026-12-17_github_noise-robust-flowmaps-train-sbatch.md)

### Docs follow the same style

Writing and code documentation, READMEs included, should be "concise, readable,
clean, and clear for the person reading", the same standard as the code.
Evidence: [his statement](content/2026-12-28_eddy_engineering-principles.md), [noise-robust-flowmaps README](content/2026-12-17_github_noise-robust-flowmaps-readme.md)

### Check ported code against the original

When code is ported from a paper's official release, test it against the
official code itself, not against one's reading of it. noise-robust-flowmaps
tests its iMF port against golden outputs of the official implementation.
Inferred from code; Eddy confirmed it.
Evidence: [test_imf_reference.py](content/2026-12-17_github_noise-robust-flowmaps-test-imf-reference.md)

### Refactors keep results identical, and old runs keep loading

A layout change or upgrade should change no behavior, and a test says so.
noise-robust-flowmaps checks that its package layout change resolves the same
paths and starts every script; research-interns tests upgrades from earlier
releases. Inferred from code; Eddy confirmed it.
Evidence: [test_layout.py](content/2026-12-17_github_noise-robust-flowmaps-test-layout.md), [research-interns upgrade test](content/2026-12-06_github_research-interns-upgrade.md)

### Every number and setting traces to its source

A reported number traces to its run log and the commit that produced it, and a
config setting says where it came from. research-interns' lead audits results
this way and never fabricates a number, citation or run; the CIFAR-10 config
tags each setting as from the MeanFlow paper or code, this repository, a guess
or a user decision. Inferred from code; Eddy confirmed it.
Evidence: [research-interns agent rules](content/2026-12-06_github_research-interns-agents.md), [cifar10.yaml](content/2026-12-17_github_noise-robust-flowmaps-cifar10-yaml.md)

### Tools add little and leave your work alone

A tool Eddy builds adds one folder to a project, refuses to run over
uncommitted changes, preserves unrelated uncommitted work, and is undone by
reverting one commit. Inferred from code; Eddy confirmed it.
Evidence: [research-interns README](content/2026-12-06_github_research-interns-readme.md), [research-interns agent rules](content/2026-12-06_github_research-interns-agents.md)

### Cheap checks run before the cluster does

A pipeline gets a fast local check, such as a smoke test against a fake Slurm,
before any real cluster job. Inferred from code; Eddy confirmed it.
Evidence: [research-interns smoke test](content/2026-12-06_github_research-interns-smoke.md)

<!-- Possible first sections, to keep, rename or drop once real signals exist:
## Generative modeling research
## AI for science and medicine
## Research workflow and tooling
## Learning, school and career
-->
