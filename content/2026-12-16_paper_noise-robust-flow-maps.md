---
source: paper
id: "eddykang.com/images/noise-robust-flowmaps.pdf"
url: "https://eddykang.com/images/noise-robust-flowmaps.pdf"
created_at: "2026-12-16T03:59:11Z"
type: paper
title: Noise-Robust Flow Maps
---

# Noise-Robust Flow Maps

Authors as listed on eddykang.com/research: **Eddy Kang**\*, Joanna Kondylis\*,
Ruben Valenzuela\*, Puyuan Ye\*. The paper PDF and project page list Joanna
Kondylis first. \* Equal contribution.

Final Project for CS 2243: Algorithms for Data Science, Harvard, 2026.

[Paper](https://eddykang.com/images/noise-robust-flowmaps.pdf) /
[Project page](https://eddykang.com/noise-robust-flowmaps/) /
[Code](https://github.com/eddykang06/noise-robust-flowmaps)

## Abstract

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

## From the introduction

Modern generative models are trained with recipes that assume clean data. This
assumption rarely holds in scientific domains, where clean data are scarce, and
most samples carry noise from measurement error or experimental variation. A
practitioner is then left with two choices: (1) discard the noisy data and
train on the clean subset alone, which is often too small, may be a biased
sample, and invites memorization; or (2) treat the noisy data as clean, and
learn to generate samples from the corrupted distribution.

A third option is to learn the clean distribution from the noisy data directly.
Ambient diffusion and its successors do so by corrupting each sample further
and learning to undo only the added corruption, or by iteratively correcting
the learned transport. However, these methods learn a score or velocity field,
so generating a sample requires many network evaluations. Few-step generators
such as flow maps, MeanFlow and consistency models avoid this cost and train in
a single stage, but require clean data. Existing few-step methods for noisy
data instead distill a multi-step teacher, adding a second training stage. We
therefore ask: can a one-step generator be trained on noisy data from scratch?

We show that it can. A sample with Gaussian noise of known level σ already lies
on the interpolant path, at time t_σ = σ/(1 + σ). Adding only the missing noise
moves it to any later time and yields an unbiased estimate of the velocity,
which replaces the clean target ε − x₀ in a flow map loss. The clean subset
covers the times below t_σ, so training needs neither a teacher nor sampling.

Our contributions are:

- An unbiased velocity target constructed from noisy data alone, and its exact
  excess variance.
- A plug-in condition under which this target leaves a flow map loss's
  minimizer unchanged, which admits a wide family of flow map training methods.
- A simple recipe that permits σ estimation from a known clean subset of data.
- Experiments on CIFAR-10, where 90% noisy data improve one-step FID from 8.46
  to 5.92 over the clean 10% alone, and on real fluorescence microscopy data
  with camera noise.

## Conclusion

We show that a flow map can be trained from corrupted observations using a
self-contained, distillation recipe. Adding only the missing noise places each
noisy sample on the interpolant path and gives an unbiased velocity target that
plugs into any flow map loss with an affine target, at the cost of extra
variance near the data's own noise level. On CIFAR-10 and on fluorescence
microscopy with real camera noise, the noisy data improve one-step generation
over training on the clean subset alone. Our guarantee assumes Gaussian noise
of known or estimable level, but our blur experiments suggest that the recipe
extends approximately to other corruptions. Making the extension to
non-Gaussian corruptions exact, and applying the method to other scientific
data such as protein structures, are natural next steps.

## Author contributions

J.K. conducted the CIFAR-10 experiments and produced the corresponding figures.
E.K. developed the theory of the unbiased velocity target, ran the fluorescence
microscopy experiments, and built the training, sampling and evaluation
infrastructure. R.V. ran preliminary synthetic experiments on the method and
the noise-level estimator. P.Y. ran the CIFAR-10 experiments on estimated
versus known noise levels and the sampler-matched clean-only control. All
authors wrote the paper.
