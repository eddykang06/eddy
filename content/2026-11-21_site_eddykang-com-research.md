---
source: site
id: "eddykang.com/research"
url: "https://eddykang.com/research"
created_at: "2026-11-21T15:06:56Z"
type: page
title: Research - Eddy Kang
---

# Research

\* Equal contribution

## On-Policy Distillation for Robot-Use Agents

**Eddy Kang**\*, Eric Ge\*, Sophie Zeng\*, Jennie Pan\*

*Final Project for CS 2420: Computing at Scale*, 2026

[paper](https://eddykang.com/images/robot-distillation.pdf) /
[project page](https://eddykang.com/robot-distillation/) /
[code](https://github.com/ericjkge/robot-distillation)

TL;DR: On-policy distillation for a recently developed
[robot-use LLM](https://mit-han-lab.github.io/pear-blog/) from 27B to 9B to
reduce reasoning latency.

Robot-use agents are vision-language models that reason in text and then
directly output the robot’s next end effector coordinates. This reasoning makes
them slow, yet reasoning less sharply reduces their success. We ask whether a
smaller model can keep most of a reasoning robot policy’s success at a fraction
of its cost. We distill PEAR, a 27B robot-use agent trained with reinforcement
learning, into a 9B student with supervised fine-tuning followed by on-policy
distillation, in which the teacher scores every token of the student’s own
episodes. On LIBERO, on-policy distillation significantly improves on
supervised fine-tuning, and the student decodes 1.6× faster than the teacher.
However, we find that the distilled student sometimes degenerates into loops,
repeating the same reasoning until its token budget runs out. A simple
inference-time thinking cap bounds the cost of each loop, keeping the student
at 84% of the teacher’s success and making it faster per episode. Our results
show that distillation can make reasoning robot policies substantially cheaper
to run.

## Noise-Robust Flow Maps

**Eddy Kang**\*, Joanna Kondylis\*, Ruben Valenzuela\*, Puyuan Ye\*

*Final Project for CS 2243: Algorithms for Data Science*, 2026

[paper](https://eddykang.com/images/noise-robust-flowmaps.pdf) /
[project page](https://eddykang.com/noise-robust-flowmaps/) /
[code](https://github.com/eddykang06/noise-robust-flowmaps)

TL;DR: A novel framework for few-step generation from corrupted training data.

Scientific data often consist of noisy measurements, while training a flow map
assumes access to clean training data. We provide a simple, self-contained,
distillation-free recipe for training flow maps from scratch on a mix of clean
and noisy data. For Gaussian noise of known level, a noisy sample already lies
on the interpolant path, and adding only the missing noise yields an unbiased
estimate of the velocity. This estimate replaces the clean target in any flow
map loss whose target is affine in the conditional velocity, including
MeanFlow, self-distillation, and continuous-time consistency models. When the
noise level is unknown, it can be estimated from the clean subset. On CIFAR-10
with 10% clean images and the rest noised at σ = 0.5, our method improves
one-step FID from 8.46 (clean subset only) to 5.92, closing 63% of the gap to
training on fully clean data. On fluorescence microscopy with real camera
noise, it lowers the one-step Fréchet distance on features of a microscopy
foundation model from 6.18 to 4.55.
