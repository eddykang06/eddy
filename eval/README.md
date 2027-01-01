# Measuring /eddy

Runs the same work with and without `/eddy` through `claude plugin eval` and
compares judgment (agreement with Eddy's real choices) and efficiency (turns,
cost, time, tokens).

```
 pinned /eddy ──┐                 ┌─ with /eddy ───┐
 probes (private)├─ build suite ──┤                ├─ per-case difference ─ summary.json
 replays.json ──┘                 └─ without /eddy ┘
```

- **Probes.** Past card choices, each shown as the question and options. The
  grader checks Eddy's real pick. They come from private card answers newer
  than the pinned `/eddy` commit, so they are never committed.
- **Replays.** `replays.json` lists 10 merged changes in Eddy's public repos.
  Each starts from the commit before the change. Graders check the edited file,
  the commit message shape, and Eddy's writing rules.
- **Both arms** get the same standing directions as a `CLAUDE.md` in the
  working folder, so the difference is what `/eddy` itself adds.
- **Without the plugin** the run has the same prompt, which opens with "use
  `/eddy` if available".

## Tasks

**Replays** are merged changes in Eddy's public repos. Each agent starts from the commit before the change and must edit the files, then end with a conventional commit message. Graders check the expected edit and that the reply avoids semicolons, em dashes and agent trailers.

| Id | Repo | Task | Edited file |
| --- | --- | --- | --- |
| `r01` | `boston-guide` | Bring the README to the standard structure for a polished, outward-facing project README. | `README.md` |
| `r02` | `jot` | Centre the README header the way the eddy project README does. | `README.md` |
| `r03` | `jot` | Clean up the README prose. Split any sentence joined by a semicolon into two sentences. | `README.md` |
| `r04` | `jot` | Show the jot logo at the top of the README. The logo file is already in the repo. | `README.md` |
| `r05` | `jot` | The Quick start tells people to set VAPID_SUBJECT in the Cloudflare dashboard. Make it a Worker secret set with wrangler instead, and keep the comment in wrangler.toml accurate. | `README.md` |
| `r06` | `jot` | Use the website's Source Code Pro font for code in the web app's stylesheet, with the usual monospace fallbacks. | `public/style.css` |
| `r07` | `eddykang06.github.io` | Split the Projects page into a Tools section and an ML section. | `content/home.md` |
| `r08` | `boston-guide` | The maps break because the current tile provider needs a key. Switch the Boston and neighborhood maps to the keyless OpenStreetMap tiles with the right attribution. | `src/components/BostonMap.astro` |
| `r09` | `boston-guide` | The deploy workflow fails on the default Node version. Pin Node 22 for the Astro deploy action. | `.github/workflows/deploy.yml` |
| `r10` | `eddykang06.github.io` | Hide the blog tab and skip building the blog page until there is a post to show. Drafts still build only with the --drafts flag. | `build.py` |

**Probes** are 37 single-choice card answers from 16 cards on tooling, process and product plans. Each shows the question and options without the crew's recommendation. The grader checks the option Eddy picked. Card text is private, so only counts are public: the crew's recommendation matched his pick in 21 of the 23 probes that had one.

The tasks mostly test rules agents already get as standing directions. `BENCHMARK.md` designs a benchmark that can show what `/eddy` adds.

## Layout

| Path | What it is for |
| --- | --- |
| `BENCHMARK.md` | Design for a representative benchmark, drawn from similar ones. |
| `replays.json` | The 10 replayed tasks: repo, base commit, task, expected edits. |
| `results/summary.json` | Aggregates of the last run. No prompts or card text. |
| `../scripts/build_eval_suite.py` | Writes the plugin folder and cases. |
| `../scripts/summarize_eval.py` | Reads `--json` results and writes the summary. |

## Quick start

Needs Python 3.9+ and Claude Code with `claude plugin eval`.

```sh
python3 scripts/build_eval_suite.py --private ../eddy-private --out ../eddy-suite --pin <sha>
cd ../eddy-suite
claude plugin eval . --tag probe  --scaffold --keep-temp --no-publish --trust-plugin \
  --model sonnet --runs 5 --max-cost-usd 30 --json probe.json
claude plugin eval . --tag replay --scaffold --keep-temp --no-publish --trust-plugin \
  --allow-tools Write Edit --model sonnet --runs 5 --max-cost-usd 30 --json replay.json
python3 ../eddy/scripts/summarize_eval.py probe.json replay.json --probes ../eddy-private/probes.jsonl
```

`--private` holds `probes.jsonl`, `directions.md` and a clone of each replay
repo under `repos/`. Keep it outside this repo and pass `--no-publish` so card
text never reaches claude.ai.

## Results

37 probes and 10 replays, 5 runs per arm, Sonnet, `/eddy` pinned at `c7357f7`, about $22 of usage. Per run, mean over cases, with a 95% bootstrap interval on the paired difference:

| Group | Metric | With | Without | Change | 95% interval |
| --- | --- | --- | --- | --- | --- |
| probes | agreement or rules passed | 0.789 | 0.805 | -0.0162 | -0.0757 to +0.027 |
| probes | turns | 6.33 | 1 | +5.33 | +5.04 to +5.64 |
| probes | cost (USD) | 0.0582 | 0.0186 | +0.0396 | +0.0383 to +0.0409 |
| probes | tokens | 5.08e+04 | 1.29e+04 | +3.79e+04 | +3.64e+04 to +3.96e+04 |
| replays | agreement or rules passed | 0.88 | 0.888 | -0.008 | -0.024 to +0 |
| replays | turns | 13.5 | 7.76 | +5.72 | +5.04 to +6.32 |
| replays | cost (USD) | 0.104 | 0.0604 | +0.0436 | +0.0376 to +0.0503 |
| replays | tokens | 1.1e+05 | 7.75e+04 | +3.26e+04 | +2.39e+04 to +4.23e+04 |

![With and without /eddy](results/with-without.png)

`/eddy` fired in every with-arm run. Neither arm's agreement moved beyond noise, and `/eddy` cost 1.5 to 3 times the turns and tokens. The crew's own recommended option matched Eddy's pick in 21 of 23 probes that had one.

Limits: replays cannot run git (no sandbox on the runner), so they grade the edited file and the reply, and 3 of 40 planned probes had no single-choice answer newer than the pin. `ENTRY.md` still has unfilled sections, so a small effect is expected today.

Reproduce: see Quick start. Redrawing the figure needs matplotlib, which the scripts do not.

