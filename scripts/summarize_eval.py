#!/usr/bin/env python3
"""Summarize `claude plugin eval --json` results of the /eddy benchmark.

    python3 scripts/summarize_eval.py RESULT.json [RESULT.json ...] [--out FILE]

A result from a suite built with --directions holds the `eddy` (directions and
/eddy) and `directions` arms. One built with --bare holds `eddy_only` and
`bare`. The summary pairs arms by case and family, with a 95% bootstrap
interval over cases for each difference, and holds no prompts or replies.
"""
import argparse
import json
import random
import re
import statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOKEN_KEYS = ("input_tokens", "output_tokens", "cache_creation_input_tokens", "cache_read_input_tokens")
METRICS = ("score", "turns", "costUsd", "durationSeconds", "tokens")
ARMS = ("bare", "directions", "eddy_only", "eddy")
COMPARISONS = (("eddy", "directions"), ("directions", "bare"), ("eddy_only", "bare"))


def run_tokens(run):
    """Tokens read from the run's kept trace, or None when the trace is gone."""
    path = run.get("tracePath")
    if not path or not Path(path).is_file():
        return None
    for line in Path(path).read_text().splitlines():
        event = json.loads(line)
        if event.get("type") == "result":
            return sum(event.get("usage", {}).get(key, 0) for key in TOKEN_KEYS)
    return None


def arm_names(result):
    bare = result["suite"]["plugins"][0]["version"].endswith("-bare")
    return {"with": "eddy_only", "without": "bare"} if bare else {"with": "eddy", "without": "directions"}


def case_means(runs):
    """Per-metric mean over a case's runs, skipping runs that errored."""
    runs = [r for r in runs if not r.get("error")]
    if not runs:
        return None
    means = {"runs": len(runs)}
    for metric in METRICS:
        values = [run_tokens(r) if metric == "tokens" else r[metric] for r in runs]
        values = [v for v in values if v is not None]
        means[metric] = statistics.fmean(values) if values else None
    fired = [g["passed"] for r in runs for g in r["graders"] if g["name"] == "skill-fired"]
    means["fired"] = statistics.fmean(fired) if fired else None
    return means


def bootstrap_ci(deltas, seed=61, rounds=4000):
    rng = random.Random(seed)
    means = sorted(statistics.fmean(rng.choices(deltas, k=len(deltas))) for _ in range(rounds))
    return [means[int(rounds * 0.025)], means[int(rounds * 0.975)]]


def mean_of(cases, arm, key):
    values = [c[arm][key] for c in cases if arm in c and c[arm][key] is not None]
    return statistics.fmean(values) if values else None


def summarize_family(cases):
    out = {"cases": len(cases), "arms": {}, "comparisons": {}}
    for arm in ARMS:
        if any(arm in c for c in cases):
            out["arms"][arm] = {key: mean_of(cases, arm, key) for key in METRICS + ("fired",)}
            out["arms"][arm]["runs"] = sum(c[arm]["runs"] for c in cases if arm in c)
    for a, b in COMPARISONS:
        paired = [c for c in cases if a in c and b in c]
        if not paired:
            continue
        comparison = {"cases": len(paired)}
        for metric in METRICS:
            deltas = [c[a][metric] - c[b][metric] for c in paired
                      if c[a][metric] is not None and c[b][metric] is not None]
            if deltas:
                comparison[metric] = {"delta": statistics.fmean(deltas), "ci95": bootstrap_ci(deltas)}
        out["comparisons"][f"{a}_vs_{b}"] = comparison
    return out


def summarize(results):
    cases = {}
    for result in results:
        names = arm_names(result)
        for case in result["cases"]:
            for arm, runs in case["arms"].items():
                means = case_means(runs)
                if means:
                    cases.setdefault(case["name"], {})[names[arm]] = means
    families = {}
    for name, arms in sorted(cases.items()):
        families.setdefault(re.sub(r"-\d+$", "", name), []).append(arms)
    version = results[0]["suite"]["plugins"][0]["version"]
    summary = {
        "claude_version": results[0]["claudeVersion"],
        "model": results[0]["suite"]["modelOverride"],
        "pin": version.removeprefix("pinned-").removesuffix("-bare"),
        "cost_usd": sum(r["costUsd"] for r in results),
        "families": {family: summarize_family(group) for family, group in families.items()},
    }
    summary["families"]["all"] = summarize_family([c for group in families.values() for c in group])
    return summary


def table(summary):
    labels = {"bare": "Bare", "directions": "Directions", "eddy_only": "/eddy alone", "eddy": "Directions + /eddy"}
    arms = [a for a in ARMS if a in summary["families"]["all"]["arms"]]
    rows = ["| Family | " + " | ".join(labels[a] for a in arms) + " |", "| --- |" + " --- |" * len(arms)]
    for family, data in summary["families"].items():
        cells = []
        for arm in arms:
            m = data["arms"].get(arm)
            cells.append(f"{m['score']:.2f} (${m['costUsd']:.3f})" if m else "")
        rows.append(f"| {family} ({data['cases']}) | " + " | ".join(cells) + " |")
    rows += ["", "| Family | Comparison | Score change | 95% interval | Cost change (USD) |", "| --- | --- | --- | --- | --- |"]
    for family, data in summary["families"].items():
        for name, c in data["comparisons"].items():
            score, cost = c.get("score"), c.get("costUsd")
            rows.append(f"| {family} | {name.replace('_vs_', ' vs ')} | {score['delta']:+.3f} | "
                        f"{score['ci95'][0]:+.3f} to {score['ci95'][1]:+.3f} | {cost['delta']:+.4f} |")
    return "\n".join(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("results", nargs="+")
    parser.add_argument("--out", default=str(ROOT / "eval" / "results" / "summary.json"))
    args = parser.parse_args()
    summary = summarize([json.loads(Path(p).read_text()) for p in args.results])
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(summary, indent=2) + "\n")
    print(table(summary))


if __name__ == "__main__":
    main()
