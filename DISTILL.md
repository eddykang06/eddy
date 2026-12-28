# DISTILL.md

The runbook for refreshing this distillation. Kun Chen runs the equivalent for
`kun` as a daily automation outside the kun repo; keeping it here means any agent
or scheduled job pointed at this file can run it.

It follows the process in Kun's posts
[I distilled myself, and you should too](https://kunchenguid.substack.com/p/i-distilled-myself-and-you-should)
and
[Everyone Should Have an OPINIONS.md](https://kunchenguid.substack.com/p/everyone-should-have-an-opinionsmd).

<!-- TODO(eddy): choose where and how often this runs (Kun's runs daily), and
which agent or job runs it. Nothing is scheduled yet. -->

## Sources

Only public material. Each source is synced separately; opinions are
consolidated across all of them.

| `source` | Where                                                                 | Feeds                       |
| -------- | --------------------------------------------------------------------- | --------------------------- |
| `x`      | [x.com/eddykang06](https://x.com/eddykang06)                          | `OPINIONS.md`, `VOICE.md`   |
| `site`   | [eddykang.com](https://eddykang.com), `/research`, `/projects`, `/resume` | all docs                |
| `paper`  | [alphaXiv @eddy-kang](https://www.alphaxiv.org/@eddy-kang), Google Scholar | `RESEARCH.md`          |
| `github` | [github.com/eddykang06](https://github.com/eddykang06): READMEs and release notes; cite code files by commit-pinned link, not a copy | `TOOLS.md`, evidence in `OPINIONS.md` |
| `eddy`   | Statements Eddy writes for this repo; dated items in `content/`, never ingested from elsewhere | `OPINIONS.md` |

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
2. **Rebuild the manifest.** `node scripts/build-manifest.mjs`.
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
     a `###` heading states the opinion as a claim; under it, one sentence per
     line gives the belief, the reason and any caveat; an `Evidence:` line
     ends it with one to three links or `content/` paths, not every mention.
   - Do not overfit to throwaway replies, jokes or posts that lack context.
   - After merging, ask whether the current sections are still the clearest
     grouping, and reorganize if not.
4. **Distill voice** into `VOICE.md`. Change it only when a new pattern is
   observed; otherwise update just its `Last updated` and source window lines.
   Keep the approved seeded header's private part and every `[seeded: ...]`
   trait line as they are; only a private seed run changes those. A public run
   updates only the header's `Public sample` count and years.
5. **Refresh** `RESEARCH.md` from `paper` and `site` items and `TOOLS.md` from
   `github` items.
6. **Watchdog.** Do not silently edit these cases; report them to Eddy:
   - Drift: a new item contradicts or materially refines an existing opinion.
     Show the old sentence, the new evidence and a suggested action (stale,
     contextual, or a changed mind).
   - Factual risk: a newly added opinion states something that looks wrong,
     or that the world has since made wrong.
7. **Check and commit.** Run `node --test` and `node scripts/check-private-leak.mjs`,
   then commit the run's changes in one commit.

## First run

The first run is a full pull of every external source, ignoring the dates of the
items already seeded in `content/` (the `eddy` statements). Afterwards, Eddy reviews the new
`OPINIONS.md` and asks an agent which opinions look wrong, stale, too strong,
contradictory or unfalsifiable, as Kun's OPINIONS.md post describes.

## Private seed

`VOICE.md` can also be seeded from Eddy's private writing: sent mail, Google
Docs Eddy owns and old papers. This is a separate lane from the public refresh,
run by hand on eddykang, and it feeds only `VOICE.md`.

- **Private home.** `C:\Users\eddyk\eddy-private` (or `$EDDY_PRIVATE`), outside
  every repo, Infinitary temp folder and evidence folder. `raw/` holds fetched
  items as `<kind>-<year>-<id>.txt` (`.tex` for papers), kind being `email`,
  `doc` or `paper`. `clean/` holds the output.
- **Where imports land.** Straight in `raw/`, never in Infinitary's temp,
  evidence or browser download folders. Redirect each Google integration
  answer to its `raw/` file so it is never printed; do not read it back into
  a report or card except as an excerpt Eddy reviews. Before writing each import,
  run `node scripts/seed-private.mjs --check-dest <file>`; it fails for a path
  inside a git repo or an Infinitary folder, links followed. The seed script
  applies the same check to every file it reads or writes.
- **Fetch.** Eddy connects Google in Settings, Integrations, and ticks the
  folders and mail scope to read. Use read actions only, scoped in the call
  itself: Gmail `search_mail` with `q` starting `in:sent` (add `after:` for
  later runs) and `read_message` on its results; Drive `search_files` with `q`
  `mimeType='application/vnd.google-apps.document' and 'me' in owners` and
  `read_doc` on its results. Write each answer straight into `raw/` by shell
  redirect. Overleaf papers are not downloaded by the crew: Eddy places the
  project zips in `raw/` himself, or Overleaf is skipped. Sample about 150
  items; later runs fetch items since the last run.
- **Clean.** `node scripts/seed-private.mjs` writes one file per item to
  `clean/` with kind, year and word count, stripping quoted replies,
  signatures, addresses and names. It skips items already cleaned, keeps short
  items, removes names listed in an optional `names.txt` in the private home,
  and uses no AI model.
- **Draft traits** per `VOICE.md` section: sent mail to short-form, Docs to
  common patterns and long-form, papers to academic long-form. Mark a trait
  current only if it appears in items from 2025 or later.
- **Review.** Show the traits with their private excerpts to Eddy on a card
  only. Commit only approved traits, in general words with no quotes, names,
  topics or facts. In `VOICE.md` put one header line, `_Seeded from private
  writing: N items, YYYY-YYYY; approved by Eddy. Public sample: none yet._`
  (or `M items, YYYY-YYYY` in place of `none yet`), and tag each trait line
  `- <trait> [seeded: <email|doc|paper> N items, YYYY-YYYY]`, adding `, current`
  only when the last year is 2025 or later. A test checks this form.
- **Check.** `node --test` and `node scripts/check-private-leak.mjs` must pass
  before the commit. The leak check fails when 8 consecutive words of private
  text appear in any file content git holds: staged, on any branch (merge-only
  history included) or unreachable. Run it after `git add`, so staged bytes
  are checked. With no private text it exits 2, since nothing was compared;
  `--skip-if-empty` makes that exit 0 on a machine with no private folder, and
  only a public-only run, such as a cloud refresh, uses it, naming it in the
  command, after staging.
