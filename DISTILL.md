# DISTILL.md

The runbook for refreshing this distillation. Kun Chen runs the equivalent for
`kun` as a daily automation outside the kun repo. Keeping it here means any agent
or scheduled job pointed at this file can run it.

It follows the process in Kun's posts
[I distilled myself, and you should too](https://kunchenguid.substack.com/p/i-distilled-myself-and-you-should)
and
[Everyone Should Have an OPINIONS.md](https://kunchenguid.substack.com/p/everyone-should-have-an-opinionsmd).

<!-- TODO(eddy): choose where and how often this runs (Kun's runs daily), and
which agent or job runs it. Nothing is scheduled yet. -->

## Sources

Only public material. Each source is synced separately, and opinions are
consolidated across all of them.

| `source` | Where                                                                 | Feeds                       |
| -------- | --------------------------------------------------------------------- | --------------------------- |
| `x`      | [x.com/eddykang06](https://x.com/eddykang06)                          | `OPINIONS.md`, `VOICE.md`   |
| `site`   | [eddykang.com](https://eddykang.com), `/research`, `/projects`, `/resume` | all docs                |
| `paper`  | [alphaXiv @eddy-kang](https://www.alphaxiv.org/@eddy-kang), Google Scholar, and the paper PDFs linked from [eddykang.com/research](https://eddykang.com/research) | `RESEARCH.md`          |
| `github` | [github.com/eddykang06](https://github.com/eddykang06): READMEs and release notes, with code files cited by commit-pinned link, not a copy | `TOOLS.md`, evidence in `OPINIONS.md` |
| `eddy`   | Statements Eddy writes for this repo, as dated items in `content/`, never ingested from elsewhere | `OPINIONS.md` |

X posts need no sign-in or key. List new post ids from the logged-out profile
page in a browser, then read each post's exact text from
`https://publish.x.com/oembed?url=https://x.com/eddykang06/status/<id>`. The
id gives `created_at`: `(id >> 22) + 1288834974657` is milliseconds since
1970. Replies need a sign-in, so they are left out.

LinkedIn is left out: it needs a sign-in, and this repo only holds what anyone
can read.

<!-- TODO(eddy): add or remove sources. Anything added must be public. -->

## Each run

1. **Ingest.** For each external source (not `eddy`, whose items are written
   by hand), fetch items published since the newest
   `created_at` already in `content/` for that source. Write one file per item
   following `content/README.md`. Re-ingesting an `id` replaces its file.
2. **Rebuild the manifest.** `python3 scripts/build_manifest.py`.
3. **Distill opinions** into `OPINIONS.md`, merging new signals into existing
   opinions first and adding a new one only when it is truly new.
   - Keep durable opinions, principles, taste, values, critiques, predictions,
     tradeoffs and recurring judgments.
   - Treat technical detail as evidence for an opinion, not content to copy:
     no code, commands, recipes, setup steps or one-off tricks unless they
     reveal a broader view.
   - State each view in general terms and in your own words: name none of
     Eddy's projects or other details specific to him, and do not quote him.
     His exact words stay in `content/`, which the `Evidence:` line points to.
   - Follow the layout of Kun's
     [`OPINIONS.md`](https://github.com/kunchenguid/kun/blob/main/OPINIONS.md):
     a `###` heading states the opinion as a claim. Under it, one sentence per
     line gives the belief, the reason and any caveat, and an `Evidence:` line
     ends it with one to three links or `content/` paths, not every mention.
   - Do not overfit to throwaway replies, jokes or posts that lack context.
   - After merging, ask whether the current sections are still the clearest
     grouping, and reorganize if not.
4. **Distill voice** into `VOICE.md`. Change it only when a new pattern is
   observed. Otherwise update just its `Last updated` and source window lines.
   Keep the seeded block's header (except its `Public sample` count and years)
   and trait lines as they are. Only a private seed run changes those.
   A public run updates only that count and those years.
5. **Refresh** `RESEARCH.md` from `paper` and `site` items and `TOOLS.md` from
   `github` items.
6. **Watchdog.** Do not silently edit these cases. Report them to Eddy:
   - Drift: a new item contradicts or materially refines an existing opinion.
     Show the old sentence, the new evidence and a suggested action (stale,
     contextual, or a changed mind).
   - Seeded conflict: a public item contradicts a seeded trait. Report it
     and never edit the seeded block.
   - Factual risk: a newly added opinion states something that looks wrong,
     or that the world has since made wrong.
7. **Check and commit.** Run `python3 -m unittest discover -s test`, stage the
   run's changes, then run the leak check as `AGENTS.md` says. A public-only
   run (cloud refresh) passes `--skip-if-empty` explicitly. Then commit the
   run's changes in one commit.

## First run

The first run is a full pull of every external source, ignoring the dates of the
items already seeded in `content/` (the `eddy` statements). Afterwards, Eddy reviews the new
`OPINIONS.md` and asks an agent which opinions look wrong, stale, too strong,
contradictory or unfalsifiable, as Kun's OPINIONS.md post describes.

## Private seed

`VOICE.md` can also be seeded from Eddy's private writing. This is a separate
lane from the public refresh, run by hand on the computer holding the private
home, and it feeds only `VOICE.md`. Eddy chose Docs he owns that Drive last
changed in 2025 or 2026, and about 150 of his sent emails from the same years. The daily refresh stays public-only
until a private pass is approved.

- **Private home.** `~/eddy-private` (or `$EDDY_PRIVATE`), outside any
  Infinitary folder. Every script read and write is refused when the real path,
  links followed, is inside a git repo (bare ones too) or an Infinitary folder
  (temp, evidence, downloads, hand-over).
- **Sources.** `raw/`, named `<kind>-<year>-<id>.txt` (`.tex` for papers), kind
  being `email`, `doc` or `paper`. The crew lists Docs with the Google
  integration into `meta/` (names, ids, owners and dates, no bodies), picks about
  150 owned ones last changed in 2025 or 2026 and skips drafts of text Eddy has
  published. Sent mail is listed with the Google integration (`in:sent`, own
  messages only) and read the same way into `email-*` files. It reads each by id. Every body passes through the crew's session
  once and is written only into `raw/`, never into evidence, temp, hand-over or
  download folders. Overleaf papers are skipped until a route lands files only
  in the private home. Later runs add items since the last run.
- **Clean.** `python3 scripts/seed_private.py` writes one file per item to
  `clean/` with kind, year and word count, stripping quotes, signatures and
  addresses. Names are removed reliably only from `names.txt` (one per line, in
  the private home) and, in mail, those found in the headers. Before cleaning,
  build `names.txt` from all of `raw/`, for example capitalized words that never
  appear lowercase, and review them only in the private home. It skips items
  already cleaned and uses no AI model.
  If a run is interrupted, a half-written file in `clean/` would be skipped as
  done: delete `clean/` and rerun, which redoes every item from `raw/`.
- **Draft traits** per `VOICE.md` section: mail to short-form, Docs to common
  patterns and long-form, papers to academic long-form. Mark a trait current
  only if it appears in items from 2025 or later.
- **Review.** Show the traits with their private excerpts to Eddy on a card
  only. Commit only approved traits: general words with no names, topics or
  facts, each one plain sentence of letters and basic punctuation (a test
  enforces it: no quotes, digits, links or markup), in one block in `VOICE.md`:

  ```
  <!-- seeded:start -->
  _Seeded from private writing: N items, YYYY-YYYY; approved by Eddy. Public sample: none yet._
  - <trait>
  <!-- seeded:end -->
  ```

  A public refresh leaves the block alone except the header's `Public sample`
  count and years. A test checks this form.
- **Check.** `python3 -m unittest discover -s test` and
  `python3 scripts/check_private_leak.py` must pass
  before the commit, the leak check after `git add`. It fails when 8
  consecutive words of private text appear in staged files or in any commit's
  files and commit and tag messages on any branch. With no private text it exits 2. A public-only run, such
  as a cloud refresh, passes `--skip-if-empty` explicitly.

Remove a Doc from `raw/` and `clean/` only when every 8-word run it shares with
the repo also appears in a published `content/` item (a Doc drafted that text).
Never edit `content/`. Any other hit, such as in a living doc or a kept draft
branch, is a leak: fix it at its source.
