---
source: github
id: "471495879"
url: "https://github.com/eddykang06/research-interns/releases/tag/v0.2.1"
created_at: "2026-12-06T20:03:31Z"
type: release
title: "research-interns v0.2.1"
---

Fixes and safer updates. Nothing changes in how you write briefs or run agents.

**Upgrading from v0.2.0**: follow **Update** in the README with `v0.2.1`, then commit and push what `install` changed; the hosts reload on their own. Codex users: `install` keeps your `ri.conf`, so add `--disable daemon_auto_start` to your `AGENT_START` and `AGENT_RESUME` by hand (see the README's table).

- Safer updates: the README installs a release tag. `install` refuses to run over uncommitted changes in `interns/`, lists what it changed, records `interns/VERSION`, and migrates a v0.1 project. CI updates a project from every earlier release.
- `submit` reads GPU counts in gres lists (`gpu:2,vram:48G`) and ignores comments after the `#SBATCH` header.
- Codex, tested end to end on Slurm: the README's rows run one app server per session, so each agent sees its own direction, and the host pauses before pressing Enter on a nudge, so the nudge is sent.
- The README figure and demo show the lead steering through its own notes; the demo is a GIF with play/pause. The figures live in `assets/`.
