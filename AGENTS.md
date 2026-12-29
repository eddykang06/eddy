# AGENTS.md

This repo is a distillation of Eddy Kang into the `/eddy` agent skill, modeled
on [`kunchenguid/kun`](https://github.com/kunchenguid/kun). `README.md` explains
the layout and how the skill reads it.

- To refresh the living docs or the `content/` ledger, follow `DISTILL.md`.
- Only public material goes in this repo. No private messages, unpublished
  drafts, grades, or anything that needs a sign-in to read.
- Do not invent Eddy's opinions, voice or workflows. Every statement in the
  living docs traces to something public in `content/` or a commit-pinned public link, or is written by Eddy.
  Leave `TODO(eddy)` markers in place until Eddy fills them.
- Scripts use Node 18+ built-ins only. Do not add a `package.json` or npm
  dependencies.
- After changing anything in `content/`, run `node scripts/build-manifest.mjs`.
- Gate: `node --test` must pass before every commit.
