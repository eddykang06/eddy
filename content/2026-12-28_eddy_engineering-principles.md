---
source: eddy
id: "2026-12-28-engineering-principles"
created_at: "2026-12-28T17:17:06Z"
type: statement
title: Eddy's engineering principles
---

for the engineering principles, i want to emphasize clean, readable, concise, and principled code. i want implementations to be minimal yet effective. in other words, simplicity rules, and we don't need overly complex solutions or implementations when they aren't needed. this is a priority for me. i also want my code to be reproducible and pipelines to be fully general. for example, when i build a machine learning research project, the training/eval pipelines should be dataset and model agnostic. in other words, we should be able to slot in new datasets or models with a single change in the slurm or shell command. in particular, i want to use hydra to manage all my machine learning projects which require cluster usage. a great example is the big_things repository owned by njwfish and some aspects of my noise robust flow maps project. by keeping my pipelines and code general like this, it enables reproducibility and easy iteration on experiments. these are the thoughts i have so far. my writing and code documentation/READMEs should follow a similar style: concise, readable, clean, and clear for the person reading.
