# audit-scanner-kit

Lightweight smart-contract static-analysis starter kit: run Slither over a Solidity
file or Foundry project, turn the JSON output into a severity-grouped markdown report
draft, keep a fingerprint-based seen-store so repeat findings are marked instead of
re-flagged, and watch a target repository for new commits that trigger a rescan diff.

Python 3.9+ standard library plus `slither-analyzer` (`pip install slither-analyzer`)
and, for projects with dependencies, Foundry (`foundryup`). No API keys, fully local.

## Files
- `scan.sh <file-or-dir>` — runs Slither (JSON) and calls `report.py`
- `report.py` — Slither JSON -> markdown report draft + `seen.json` dedup store
- `watch.py` — `git ls-remote` commit-watch on targets in `watch-targets.json`;
  on change: pull, rescan, diff fingerprints, append to `alerts.jsonl`
- `VulnerableBank.sol` — deliberately vulnerable demo (reentrancy + unchecked low-level call)

## Quick start
```bash
pip install slither-analyzer
solc-select install 0.8.20 && solc-select use 0.8.20
bash scan.sh VulnerableBank.sol
cat report_draft.md
```

## Scope
Static analysis + triage support only — a findings *draft*, not a substitute for a
professional audit. High/medium findings always need a human PoC before reporting.

MIT licensed. Part of an AI-assisted delivery workflow (human-verified output).
