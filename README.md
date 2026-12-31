<h1 align="center">/eddy</h1>

<p align="center">
  <a href="https://agentskills.io"
    ><img
      alt="Agent Skill"
      src="https://img.shields.io/badge/Agent%20Skill-for%20my%20agents-blue?style=flat-square"
  /></a>
  <a href="https://x.com/eddykang06"
    ><img
      alt="X"
      src="https://img.shields.io/badge/X-@eddykang06-black?style=flat-square"
  /></a>
  <a href="https://eddykang.com"
    ><img
      alt="Website"
      src="https://img.shields.io/badge/web-eddykang.com-555?style=flat-square"
  /></a>
</p>

<!-- TODO(eddy): your one-line tagline. -->
<h3 align="center">Me, distilled, for my agents</h3>

<!-- TODO(eddy): add a photo as assets/eddy.jpg, then uncomment:
<p align="center">
  <img src="assets/eddy.jpg" alt="Eddy Kang" width="280" />
</p>
-->

<!-- TODO(eddy): rewrite this introduction in your own words. -->
Hi, I'm [Eddy](https://eddykang.com), a third-year undergraduate at Harvard
working on generative models.

This repo is me, distilled: my knowledge, research, opinions, tools and voice,
built from what I say, write and build in public. I give it to my agents as the
`/eddy` skill, so they can ask how I would approach a problem, apply my research
methods and tools, or draft something the way I would write it. It is a work in
progress that fills in as I go and as I take on more projects.

## Where this comes from

This project follows the idea and shape of Kun Chen's
[`kunchenguid/kun`](https://github.com/kunchenguid/kun), a "near-realtime
distillation" of Kun as an agent skill, refreshed daily from public posts and projects. The post
[I distilled myself, and you should too](https://kunchenguid.substack.com/p/i-distilled-myself-and-you-should)
explains why: agents that keep escalating decisions are bottlenecked on their
owner's judgment, a distillation lets them carry it, and the repeatable part of
a person is not their moat anyway. The living-doc method behind `OPINIONS.md`
comes from the earlier post
[Everyone Should Have an OPINIONS.md](https://kunchenguid.substack.com/p/everyone-should-have-an-opinionsmd).

<!-- TODO(eddy): add your own reason for distilling yourself. -->

What is the same as `kun`: a thin skill, a pull script with no LLM in it, the
`ENTRY.md` / `OPINIONS.md` / `VOICE.md` / `TOOLS.md` living docs and a raw
`content/` ledger with a manifest. What differs: `RESEARCH.md` maps papers,
since research is most of Eddy's public work, and `DISTILL.md` keeps the
refresh runbook in the repo instead of in an outside automation.

## Quick start

This is how I hand it to my agents. Installing needs Node for `npx`, and the pull
needs Python 3.9 or newer.

```sh
# install for my agents (I install it globally)
$ npx skills add eddykang06/eddy -g

# then, in an agent
/eddy how would you evaluate this diffusion model?
/eddy what would you try first to reproduce this paper?
/eddy draft a reply to this thread in my voice
/eddy <anything>
```

## Layout

| Path                         | What it is for                                                             |
| ---------------------------- | -------------------------------------------------------------------------- |
| `skills/eddy/SKILL.md`       | The skill my agents load. Thin on purpose: pull, read, follow `ENTRY.md`.  |
| `ENTRY.md`                   | How an agent answers as Eddy: which file to use for which kind of ask, and the Code, Plots and Notebook house style. |
| `RESEARCH.md`                | Papers and research directions, and when each is relevant.                 |
| `TOOLS.md`                   | Public tools and code Eddy built, and how to run them.                     |
| `OPINIONS.md`                | Compact map of Eddy's durable viewpoints, with sparse evidence links.      |
| `VOICE.md`                   | How Eddy writes, used only when speaking as Eddy.                          |
| `content/`                   | Raw public ledger, one file per post, page, paper or repo.                 |
| `content/MANIFEST.json`      | Path, id, date and sha256 of every content file, for incremental pulls.    |
| `DISTILL.md`                 | The refresh runbook: sources, filters, watchdog and commit steps.          |
| `scripts/pull_eddy.py`       | Incremental pull into a local cache. Python 3.9+, standard library only.   |
| `scripts/build_manifest.py`  | Rebuilds `content/MANIFEST.json`. `--check` fails when it is stale.        |
| `scripts/seed_private.py`    | Cleans private writing into a folder outside the repo, for `VOICE.md`.     |
| `scripts/check_private_leak.py` | Fails when 8 words in a row of that text are in any content git holds.  |
| `scripts/build_eval_suite.py` | Builds the with/without-/eddy eval suite from private probes. See `eval/README.md`. |
| `scripts/summarize_eval.py`  | Turns an eval run into `eval/results/summary.json` and a table.            |
| `eval/`                      | The replayed tasks and the aggregate results of measuring `/eddy`.         |
| `test/`                      | End-to-end check of the pull journey against a local server.               |
| `assets/`                    | Images for this README.                                                    |

## How it works

```
 refresh run (DISTILL.md)
          |
          v
 +---------------------+   commit    +---------------------------+
 | ingest sources      | ----------> | main on GitHub            |
 | -> content/ ledger  |             | ENTRY  RESEARCH  TOOLS    |
 | distill living docs |             | OPINIONS  VOICE  content/ |
 +---------------------+             +-------------+-------------+
                                                   |
                  /eddy <question> ---> python3 pull_eddy.py (no LLM)
                                                   |
                                                   v
                                     +---------------------------+
                                     | ~/.cache/eddy             |
                                     | (or $EDDY_PULL_DIR)       |
                                     +-------------+-------------+
                                                   |
                                                   v
                                     agent reads ENTRY + docs,
                                     opens single content/ items
                                                   |
                                                   v
                                            grounded answer
```

On `/eddy`, my agent:

1. Downloads `scripts/pull_eddy.py` (raw GitHub, jsDelivr fallback) and runs
   it with `--dir <cache>`.
2. Reads the full cached `ENTRY.md`, `RESEARCH.md`, `TOOLS.md`, `OPINIONS.md`
   and `VOICE.md`.
3. Opens single files under `content/` only when it needs Eddy's exact words.
4. Stops and says so if the pull fails, rather than guessing.

The pull compares each cached content file's sha256 with the manifest,
downloads only new or changed files, deletes files the manifest dropped, and
refuses a download whose bytes do not match. Root docs are fetched every run
and written only when they changed. No GitHub CLI or sign-in is needed.

```sh
python3 scripts/pull_eddy.py                 # into ~/.cache/eddy
python3 scripts/pull_eddy.py --dir ./cache   # anywhere else
```

## Development

Everything runs on Python 3.9 or newer with only the standard library, and it should
stay that way. On Windows, type `python` where these commands say `python3`.

```sh
python3 -m unittest discover -s test     # the gate: pull journey, seed scripts, manifest check
python3 scripts/check_private_leak.py    # the leak check, add --skip-if-empty when there is no private folder
python3 scripts/build_manifest.py        # after changing content/
```

To try the skill's pull against a local copy, serve the repo with any static
server (for example `python3 -m http.server 8000` in the repo root) and run:

```sh
EDDY_PULL_BASE=http://localhost:8000 python3 scripts/pull_eddy.py --dir ./cache
```

## Contribution

<!-- TODO(eddy): decide. Kun's repo takes issues but not pull requests, since it
is Kun's own knowledge base. -->
This repo is my own knowledge base, so it does not take pull requests.
Bug reports and suggestions are welcome as issues.
