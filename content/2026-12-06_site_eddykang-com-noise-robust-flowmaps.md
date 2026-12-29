---
source: site
id: "eddykang.com/noise-robust-flowmaps"
url: "https://eddykang.com/noise-robust-flowmaps/"
created_at: "2026-12-06T20:12:38Z"
type: project-page
title: Noise-Robust Flow Maps (project page)
---

# Noise-Robust Flow Maps

Joanna Kondylis\* (Massachusetts Institute of Technology), Eddy Kang\*, Ruben
Valenzuela\*, Puyuan Ye\* (Harvard University); \* equal contribution

[Paper](https://eddykang.com/noise-robust-flowmaps/static/pdfs/noise-robust-flowmaps.pdf) /
[Code](https://github.com/eddykang06/noise-robust-flowmaps)

(a) A noisy sample y = x₀ + ση, rescaled to y/(1 + σ), lies on the interpolant
at time t_σ. Adding only the missing noise gives the renoised sample x̃_t at any
t > t_σ. (b) Noisy velocity targets v̂ at x̃_t (thin arrows) average to the
marginal velocity v(x̃_t, t) (bold), tangent to the ODE trajectory through x̃_t.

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
