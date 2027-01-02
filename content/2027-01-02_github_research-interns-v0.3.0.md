---
source: github
id: "507350190"
url: "https://github.com/eddykang06/research-interns/releases/tag/v0.3.0"
created_at: "2027-01-02T07:20:43Z"
type: release
title: "research-interns v0.3.0"
---

Short `interns <command>` commands, a simpler install, and steadier agents. Your briefs and directions work as before.

**Upgrading from v0.2.1**: follow **Update** in the README with `v0.3.0`, then commit and push what `install` changed. The hosts reload on their own. `install` adds an `interns` function to your `~/.bashrc` or `~/.zshrc`, so open a new shell to use it. Your `ri.conf` is kept. The cluster needs bash 4.2 or newer.

- `interns <command>` runs any toolkit command, such as `interns attach` or `interns status`. Alone, it lists the commands. It works across several project clones and keeps `open` and `host` off your PATH.
- Simpler install and Quick start: one install step for macOS, Linux or WSL, and one push for the install and the notebook. `install` also works in a repo with no commits yet and refuses a detached HEAD before copying anything.
- New `interns status` shows each direction in one line, and `interns review` shows what an agent changed since your last review. `interns status` and `interns review` now fetch on macOS too.
- Agents are woken when a job ends or their instructions change. Fewer wasted agent calls, and clusters are coordinated through the lead.
- Every Slurm job is tied to a commit.
- Agents no longer touch the paper.
- Direction names that clash with another's job names (`demo--x` beside `demo`, a trailing hyphen, or `lead`) are refused, so one direction no longer counts or cancels another's jobs.
- A steadier smoke test and a quieter install.
