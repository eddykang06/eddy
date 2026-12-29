# RESEARCH.md

Eddy Kang's papers and research directions. Use this file to answer research
questions with what Eddy actually found, and to point people to the paper.

Kun's distillation has no equivalent file because Kun's public work is mostly
software. A researcher's main output is papers, so they get their own map here.

_Last updated: 2026-12-29 (first public distillation run)_

Sources: [eddykang.com/research](https://eddykang.com/research) and the paper
PDFs it links. Each run also checks
[alphaXiv @eddy-kang](https://www.alphaxiv.org/@eddy-kang) and Google Scholar
(neither lists a paper yet).

<!-- TODO(eddy): drafted from the site and paper items in content/. Review the
claims and the "Eddy's part" lines, and add what you are working on next and
what would change your mind. -->

## Research directions

- **Foundations of diffusion and flow-based generative models**, and their use
  in biology, language and robotics. This is the interest eddykang.com states.
- **Hierarchical diffusion models (current).** Undergraduate research at
  Harvard Medical School (Zitnik Lab) since September 2026. Nothing from it is public yet.
- **Few-step generation from noisy scientific data.** Flow maps trained on a
  mix of clean and noisy samples. The named next steps are an exact treatment
  of non-Gaussian corruption and other scientific data such as protein
  structures.
- **Cheaper reasoning models.** Distilling a large reasoning robot policy into
  a smaller, faster one.
- **ML for drug response (previous).** At Boston Children's Hospital, January
  to August 2026: bulk and single-cell models of how a bacterium responds to
  antibiotics. See `TOOLS.md`.

## Papers

### Noise-Robust Flow Maps (course project, 2026)

[Paper](https://eddykang.com/images/noise-robust-flowmaps.pdf) /
[project page](https://eddykang.com/noise-robust-flowmaps/) /
[code](https://github.com/eddykang06/noise-robust-flowmaps)

- Claim: a flow map can be trained in one stage, with no teacher, on mostly
  noisy data. With Gaussian noise of known level, adding only the missing noise
  gives an unbiased velocity target that fits flow map losses whose target is
  affine in the conditional velocity. On CIFAR-10 with 10% clean images, the
  one-step FID falls from 8.46 to 5.92, closing 63% of the gap to fully clean
  data. On fluorescence microscopy with real camera noise, the one-step Fréchet
  distance on microscopy foundation-model features falls from 6.18 to 4.55.
- Eddy's part: equal-contribution author with three others. He developed the
  theory of the target, ran the microscopy experiments and built the training,
  sampling and evaluation code.
- Use it when: few-step generation is wanted but most training data is noisy,
  or when weighing ambient diffusion against distillation for noisy data.
- Caveat: the guarantee needs Gaussian noise of known or estimable level, and
  other corruptions are covered only approximately.
- Status: Harvard CS 2243 final project, posted on eddykang.com. The site lists
  Eddy first; the PDF lists another author first.

### On-Policy Distillation for Robot-Use Agents (course project, 2026)

[Paper](https://eddykang.com/images/robot-distillation.pdf) /
[project page](https://eddykang.com/robot-distillation/) /
[code](https://github.com/ericjkge/robot-distillation)

- Claim: a 27B reasoning robot agent distills into a 9B student by supervised
  fine-tuning followed by on-policy distillation. On 400 LIBERO episodes this
  lifts success from 53.50% to 58.75% (exact McNemar p = 0.031). The student
  decodes about 1.6 times faster but sometimes loops, and a thinking cap brings
  success to 61.50%, 84% of the teacher's, with a shorter mean episode time.
- Eddy's part: equal-contribution author with three others. The paper has no
  contribution statement, so his share is not public.
- Use it when: making a reasoning policy cheaper, comparing the two distillation
  stages, or handling reasoning loops in a distilled model.
- Caveat: most test episodes share starting states with the training pool,
  seed variation is unmeasured, the setting is simulation only, and the
  generalization gain is not significant.
- Status: Harvard CS 2420 final project, posted on eddykang.com. The site lists
  Eddy first; the PDF lists another author first.

## Projects without a paper

Listed on [eddykang.com/projects](https://eddykang.com/projects); details are in
`TOOLS.md`: `/eddy`, `research-interns`, `mini-gLM`, and a forecasting pipeline
for drug-related emergency department visits (Eddy built the XGBoost expert in
a four-expert team ensemble).
