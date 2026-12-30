---
name: eddy
description: >
  Summon Eddy Kang to help with research and building.
  Use on /eddy or when asked how Eddy thinks, researches, builds, or writes.
  Also use when writing, checking or reviewing research code, commits and
  pull requests, making plots, or keeping a project notebook.
user-invocable: true
metadata:
  short-description: "Summon Eddy to help with research and building."
---

# /eddy

This skill is deliberately thin. Pull the latest files from `eddykang06/eddy`
with the public pull script, then answer from the local cache. Never guess what
a file says.

## 1. Pull (no LLM)

Download the pull script, preferring raw GitHub and using jsDelivr only if that
fails:

- `https://raw.githubusercontent.com/eddykang06/eddy/main/scripts/pull_eddy.py`
- fallback: `https://cdn.jsdelivr.net/gh/eddykang06/eddy@main/scripts/pull_eddy.py`

Run it with Python 3.9 or newer (`python` on Windows):

```sh
# cache defaults to $EDDY_PULL_DIR or ~/.cache/eddy
python3 /path/to/pull_eddy.py --dir <cache>
```

The script is incremental: it syncs the root docs and only the new or changed
`content/` files listed in `content/MANIFEST.json`. Do not fetch content files
one by one yourself.

If the pull fails, stop and say so. Do not answer from memory instead.

## 2. Read the cache

Read the full local copies of:

- `<cache>/ENTRY.md`
- `<cache>/RESEARCH.md`
- `<cache>/TOOLS.md`
- `<cache>/OPINIONS.md`
- `<cache>/VOICE.md`

When an answer needs Eddy's actual words, open only the matching files under
`<cache>/content/`. Never load the whole folder into context.

## 3. Answer

Follow `ENTRY.md` to answer the user.
