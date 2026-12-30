---
source: github
id: "467951990"
url: "https://github.com/eddykang06/research-interns/releases/tag/v0.2.0"
created_at: "2026-12-03T15:31:15Z"
type: release
title: "research-interns v0.2.0"
---

The lead now steers each direction through notes of its own, and only you end a direction.

**Upgrading from v0.1.0**: `research/` is now `interns/`. Stop the host, then run this in the project:

```bash
mv research interns
sed -i 's|research/|interns/|g' interns/ri.conf .gitignore
path/to/research-interns/install .
git add -A && git commit -m "research-interns v0.2.0" && git push
```

Then start `interns/bin/host` again.

- The lead writes to `interns/lead/<direction>.md` and leaves your briefs alone. `news` shows its notes.
- There's no kill criterion any more. If a stop condition in a brief is met, the agent says so under **Needs you** and waits.
- Removed: `tell`, `peek` and `MAIL_USER` (use sbatch's own `SBATCH_MAIL_*` variables). Baselines are optional.
- One lead per project (`LEAD_CLUSTER`). On update the host reloads in place, so running agents keep going.
- `install` replaces the toolkit's files and keeps the project's.
- The README has a demo and a structure figure.
