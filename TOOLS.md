# TOOLS.md

Public tools and code Eddy Kang owns. Use this file to know what exists and
what it is for before reaching for something else.

Eligibility: owned by `eddykang06`, public, not archived, not a fork.
<!-- TODO(eddy): add a bar if the list grows (Kun's is at least 80 stars and
self-starred), and name any entries to keep regardless of the rule. -->

_Last updated: 2026-12-30 (daily public refresh)_

<!-- TODO(eddy): drafted from the github items in content/. Tools and research
code get a section. Coursework and personal repos get one line. -->

## /eddy

https://github.com/eddykang06/eddy

This distillation of Eddy as an agent skill: ask it how Eddy approaches a
problem, which of his tools to use, or to draft in his voice. Listed on
eddykang.com/projects as a tool.

## research-interns

https://github.com/eddykang06/research-interns

Runs research ideas as coding agents on a Slurm cluster. Each research
direction is a short markdown brief with its own agent, git worktree and
branch, kept alive in tmux by one long-running CPU job. Agents write and submit
experiments through a gate that caps minutes, memory, GPUs and queued jobs, and
a lead agent follows every direction. MIT licensed. Latest release v0.3.0.

Use it when you have Slurm access and want several directions explored in
parallel without giving agents free rein. It works with any terminal agent and
needs Slurm, bash 4.2 or newer, git 2.31 or newer and tmux. Install from a release tag into a
project, commit the new `interns/` folder, and upgrade by rerunning the
installer from a newer tag.

## noise-robust-flowmaps

https://github.com/eddykang06/noise-robust-flowmaps

Code for the Noise-Robust Flow Maps paper (see `RESEARCH.md`): trains a
few-step generative model on a mix of clean and noisy data and samples clean
data in one or a few steps. Configs cover CIFAR-10, fluorescence microscopy,
ImageNet latents, MNIST and a toy spiral. A routine estimates the noise level
from the clean subset when it is unknown. The clean-only baseline of any config
is one setting away.

Use it to reproduce the paper or to train a flow map when most data is noisy.
It needs Python 3.11. The README lists data preparation, training, scoring and
sampling commands.

## mini-gLM

https://github.com/eddykang06/mini-gLM

A minimal genomic language model: an encoder-only model with linear and dense
attention, pre-trained with masked token prediction on 400 million tokens of the
human genome. The annotated pre-training data is on Hugging Face. Weights,
setup and fine-tuning instructions are marked as coming soon.

## phenotype-prediction

https://github.com/eddykang06/phenotype-prediction

Linear models (PLS and ElasticNet) that predict a bacterium's survival and drug
synergy under antibiotics from bulk RNA-seq, from the Boston Children's Hospital
work. It shows how to test on an unseen drug pair and exposure time and on an
independent published dataset. The data is not public. Run its notebooks in
order.

## singlecell-CVAE

https://github.com/eddykang06/singlecell-CVAE

A conditional variational autoencoder that generates single-cell expression
profiles for a given antibiotic dose and exposure time, tested on a held-out
dose and time. The data is not in the repo. Run the training and evaluation
notebooks.

## jot

https://github.com/eddykang06/jot

A capture app for random ideas, once named quick-dump: save a thought or
screenshot in about two taps or keys from any device, then get one evening push
listing what is still open. A Today page adds a morning check-off routine and a
short daily digest of linked headlines. Runs as a Cloudflare Worker with a Web
Push reminder cron. Items parked as "later" come back after a week, then a
month, then stop. Needs Node 22 and a free Cloudflare account. Listed on
eddykang.com/projects as a tool.

## good-latents

https://github.com/eddykang06/good-latents

Companion code for Eddy's blog post on making good latents for diffusion:
experiments and visualizations run from one notebook, with a Colab badge.

## latex-templates

https://github.com/eddykang06/latex-templates

LaTeX templates for notes, research, problem sets, slides, resume and CV with a
shared preamble. `new.py` copies a template into a new folder and zips it for
Overleaf.

## dotfiles

https://github.com/eddykang06/dotfiles

WSL dev environment configs, based on Kun Chen's setup. Runs on Nix, WezTerm and
Herdr.

## Also public

One line each. These are the website and personal repos, not tools.

- [eddykang06.github.io](https://github.com/eddykang06/eddykang06.github.io):
  the source of eddykang.com.
- [robot-distillation](https://github.com/eddykang06/robot-distillation): the
  project page for the robot distillation paper. The code is at
  [ericjkge/robot-distillation](https://github.com/ericjkge/robot-distillation).
- [boston-guide](https://github.com/eddykang06/boston-guide): a personal guide
  to Boston. The README is still the starter template.
- [neetcode-submissions](https://github.com/eddykang06/neetcode-submissions):
  problem submissions, synced automatically.
- [eddykang06](https://github.com/eddykang06/eddykang06): the profile README.
