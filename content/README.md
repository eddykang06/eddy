# content/

Raw public ledger of what Eddy Kang has said, written and built in public. One
markdown file per item. This is the evidence the living docs (`OPINIONS.md`,
`VOICE.md`, `TOOLS.md`, `RESEARCH.md`) are distilled from, and it is not a second
copy of them.

It starts with Eddy's own statements. The first distillation run (see
`../DISTILL.md`) fills in the rest. Public code is cited by link, not copied.

## File names

`YYYY-MM-DD_<source>_<slug>.md`, dated by when the item was published.

| `source`  | What goes in it                                              |
| --------- | ------------------------------------------------------------ |
| `x`       | X posts, replies and quotes from `@eddykang06`               |
| `site`    | Pages and posts on `eddykang.com`                            |
| `paper`   | Papers and abstracts (alphaXiv, arXiv, Google Scholar, PDFs linked from eddykang.com/research)     |
| `github`  | READMEs and release notes from public `eddykang06` repos, with code files cited by commit-pinned link instead |
| `eddy`    | Statements Eddy writes for this repo, such as his engineering principles |

<!-- TODO(eddy): add a source here and in DISTILL.md before ingesting it (a blog, talks, course notes). -->

## Front matter

Every file starts with a front matter block. `source`, `id` and `created_at`
are required. `id` is the item's id at its source, and the ledger is
idempotent by it (re-ingesting the same id replaces the file).

```markdown
---
source: x
id: "1234567890"
url: "https://x.com/eddykang06/status/1234567890"
created_at: "2026-12-27T18:00:00Z"
type: post
title: optional, for long-form items
---

The item's text, as published.
```

## MANIFEST.json

`MANIFEST.json` lists every content file with `path`, `source`, `id`,
`created_at` and `sha256` of the file's bytes. Consumers (`scripts/pull_eddy.py`)
download only files whose hash changed and delete files the manifest no
longer lists. Rebuild it after any change here:

```sh
python3 scripts/build_manifest.py          # from the repo root
python3 scripts/build_manifest.py --check  # fails if it is out of date
```

Only public material belongs here. Private writing that seeds `VOICE.md` never goes in `content/`. See "Private
seed" in `../DISTILL.md`. Never commit private messages, unpublished
drafts, grades or anything behind a sign-in.
