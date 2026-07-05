# AGENTS.md

## Project Overview

GitPulse is a Git Repository Analytics & Intelligence CLI written in Python. It provides deep analysis of git repositories including author statistics, file churn, change coupling, bus factor, temporal patterns, and health metrics.

## Architecture

- `src/gitpulse/git.py` — Git data extraction layer (subprocess calls to git CLI)
- `src/gitpulse/authors.py` — Author statistics analysis (commit counts, lines, activity patterns)
- `src/gitpulse/churn.py` — File churn analysis and hotspot detection
- `src/gitpulse/coupling.py` — Change coupling detection (Jaccard similarity)
- `src/gitpulse/bus_factor.py` — Bus factor calculation (greedy coverage algorithm)
- `src/gitpulse/timeline.py` — Temporal pattern analysis (streaks, heatmaps)
- `src/gitpulse/health.py` — Repository health scoring (multi-factor weighted scoring)
- `src/gitpulse/report.py` — Report generation (text, markdown, JSON)
- `src/gitpulse/cli.py` — Click CLI interface with 8 commands

## Building

```bash
uv sync --dev
```

## Testing

```bash
uv run pytest tests/ -v
```

All 110 tests pass.

## Key Algorithms

- **Jaccard Similarity** — Set similarity for change coupling: `|A ∩ B| / |A ∪ B|`
- **Shannon Entropy** — `-Σ p(x) log₂ p(x)` for contributor diversity
- **Greedy Coverage** — Approximation for bus factor (select authors by files owned)
- **Phi Coefficient** — Correlation measure for paired file changes
- **Hotspot Score** — `log₂(commits + 1) × recency_bonus`

## Common Tasks

- **Add a new health indicator**: Add a `_check_*` function in `health.py`, register it in `analyze_health()`
- **Add a new analysis module**: Create a new file in `src/gitpulse/`, add CLI command in `cli.py`
- **Add a new output format**: Add a `generate_*_report()` function in `report.py`
- **Change coupling threshold**: Modify `min_co_changes` and `min_jaccard` parameters in `analyze_coupling()`

## Dependencies

- `click` — CLI framework
- `rich` — Terminal formatting (tables, panels)
- `pytest` / `pytest-cov` — Testing
