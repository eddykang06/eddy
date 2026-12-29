# AGENTS.md

This repo is a distillation of Eddy Kang into the `/eddy` agent skill, modeled
on [`kunchenguid/kun`](https://github.com/kunchenguid/kun). `README.md` explains
the layout and how the skill reads it.

- To refresh the living docs or the `content/` ledger, follow `DISTILL.md`.
- Only public material goes in this repo and its history. No private messages,
  unpublished drafts, grades, or anything that needs a sign-in to read. Private
  writing used to seed `VOICE.md` stays in a folder outside the repo (see
  `DISTILL.md`).
- Do not invent Eddy's opinions, voice or workflows. Every statement in the
  living docs traces to something public in `content/` or a commit-pinned public
  link, is written by Eddy, or, in `VOICE.md` only, is a style trait from Eddy's
  private writing that Eddy approved, worded without quotes, names or facts from
  it. Leave `TODO(eddy)` markers in place until Eddy fills them.
- Scripts use Node 18+ built-ins only. Do not add a `package.json` or npm
  dependencies.
- After changing anything in `content/`, run `node scripts/build-manifest.mjs`.
- Gate: `node --test` and `node scripts/check-private-leak.mjs` must pass before
  every commit, the leak check after `git add` so it sees staged bytes. It fails
  when there is no private folder; a public-only run says so with
  `node scripts/check-private-leak.mjs --skip-if-empty`.
