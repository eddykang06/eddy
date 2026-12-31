#!/usr/bin/env python3
"""Summarize `claude plugin eval --json` runs of the /eddy suite.

    python3 scripts/summarize_eval.py RESULT.json [RESULT.json ...] [--probes probes.jsonl]

Prints a markdown table and writes eval/results/summary.json. The summary holds
aggregates only: no prompts, options or card text, so it is safe to commit.
Cases named p* are decision probes and r* are replayed tasks.
"""
import argparse
import json
import random
import statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOKEN_KEYS = ("input_tokens", "output_tokens", "cache_creation_input_tokens", "cache_read_input_tokens")
METRICS = ("score", "turns", "costUsd", "durationSeconds", "tokens")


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


def case_means(case, arm):
    """Per-metric mean over a case's runs, skipping runs that errored."""
    runs = [r for r in case["arms"][arm] if not r.get("error")]
    if not runs:
        return None
    means = {}
    for metric in METRICS:
        values = [run_tokens(r) if metric == "tokens" else r[metric] for r in runs]
        values = [v for v in values if v is not None]
        means[metric] = statistics.fmean(values) if values else None
    means["fired"] = [
        g["passed"] for r in runs for g in r["graders"] if g["name"] == "skill-fired"
    ]
    means["runs"] = len(runs)
    return means


def bootstrap_ci(deltas, seed=58, rounds=4000):
    rng = random.Random(seed)
    means = sorted(statistics.fmean(rng.choices(deltas, k=len(deltas))) for _ in range(rounds))
    return means[int(rounds * 0.025)], means[int(rounds * 0.975)]


def summarize_group(cases):
    paired = []
    for case in cases:
        with_arm, without_arm = case_means(case, "with"), case_means(case, "without")
        if with_arm and without_arm:
            paired.append((with_arm, without_arm))
    out = {"cases": len(paired), "runs": sum(w["runs"] + o["runs"] for w, o in paired)}
    for metric in METRICS:
        pairs = [(w[metric], o[metric]) for w, o in paired if w[metric] is not None and o[metric] is not None]
        if not pairs:
            continue
        deltas = [w - o for w, o in pairs]
        low, high = bootstrap_ci(deltas)
        out[metric] = {
            "with": statistics.fmean(w for w, _ in pairs),
            "without": statistics.fmean(o for _, o in pairs),
            "delta": statistics.fmean(deltas),
            "ci95": [low, high],
        }
    fired = [f for w, _ in paired for f in w["fired"]]
    out["skill_fired_rate"] = statistics.fmean(fired) if fired else None
    return out


def recommended_agreement(path):
    """Share of probes where the crew's recommended option was Eddy's pick."""
    probes = [json.loads(line) for line in Path(path).read_text().splitlines() if line.strip()]
    marked = [p for p in probes if p.get("recommended")]
    return {
        "probes": len(probes),
        "with_recommendation": len(marked),
        "recommendation_matches_pick": sum(p["recommended"] == p["pick"] for p in marked),
    }


def summarize(results, probes_file=None):
    cases = [c for result in results for c in result["cases"]]
    summary = {
        "claude_version": results[0]["claudeVersion"],
        "model": results[0]["suite"]["modelOverride"],
        "cost_usd": sum(r["costUsd"] for r in results),
        "probes": summarize_group([c for c in cases if c["name"].startswith("p")]),
        "replays": summarize_group([c for c in cases if c["name"].startswith("r")]),
    }
    if probes_file:
        summary["recommendation_baseline"] = recommended_agreement(probes_file)
    return summary


def table(summary):
    rows = ["| Group | Metric | With /eddy | Without | Change | 95% interval |", "| --- | --- | --- | --- | --- | --- |"]
    labels = {"score": "agreement or rules passed", "turns": "turns", "costUsd": "cost (USD)",
              "durationSeconds": "seconds", "tokens": "tokens"}
    for group in ("probes", "replays"):
        for metric in METRICS:
            m = summary[group].get(metric)
            if m:
                low, high = m["ci95"]
                rows.append(f"| {group} ({summary[group]['cases']} cases) | {labels[metric]} | {m['with']:.3g} | "
                            f"{m['without']:.3g} | {m['delta']:+.3g} | {low:+.3g} to {high:+.3g} |")
    return "\n".join(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("results", nargs="+")
    parser.add_argument("--probes")
    parser.add_argument("--out", default=str(ROOT / "eval" / "results" / "summary.json"))
    args = parser.parse_args()
    summary = summarize([json.loads(Path(p).read_text()) for p in args.results], args.probes)
    Path(args.out).write_text(json.dumps(summary, indent=2) + "\n")
    print(table(summary))


if __name__ == "__main__":
    main()
