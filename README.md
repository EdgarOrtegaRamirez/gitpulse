# GitPulse

**Git Repository Analytics & Intelligence CLI**

GitPulse analyzes git repositories to provide actionable insights about contributor activity, code churn, change coupling, bus factor risk, and repository health.

## Features

- **Repository Health Scoring** — Multi-factor health assessment (0-100 score with letter grade)
- **Author Statistics** — Commit counts, lines changed, files touched, activity patterns
- **File Churn Analysis** — Hotspot detection, churn rates, turnover ratios
- **Change Coupling** — Detect files that change together using Jaccard similarity
- **Bus Factor** — Knowledge concentration risk analysis
- **Temporal Patterns** — Commit timing analysis, streaks, heatmaps
- **Rich Reports** — Text, Markdown, and JSON output formats

## Installation

```bash
pip install gitpulse
```

Or from source:

```bash
git clone https://github.com/EdgarOrtegaRamirez/gitpulse.git
cd gitpulse
pip install -e .
```

## Quick Start

```bash
# Repository health summary
gitpulse summary

# Contributor statistics
gitpulse authors

# File churn analysis (find hotspots)
gitpulse churn

# Detect change coupling
gitpulse coupling

# Bus factor calculation
gitpulse bus-factor

# Temporal commit patterns
gitpulse timeline

# Commit heatmap
gitpulse heatmap

# Full report
gitpulse report -f markdown -o report.md
```

## Commands

| Command | Description |
|---------|-------------|
| `summary` | Repository info and health score |
| `authors` | Contributor statistics table |
| `churn` | File churn analysis and hotspot detection |
| `coupling` | Change coupling detection (Jaccard similarity) |
| `bus-factor` | Knowledge concentration risk |
| `timeline` | Temporal commit patterns |
| `heatmap` | ASCII commit heatmap (weekday × hour) |
| `report` | Full analysis report (text/markdown/json) |

## Options

```bash
# Analyze a specific repo
gitpulse -r /path/to/repo summary

# Limit commit history
gitpulse -n 100 authors

# Output to file
gitpulse report -f json -o report.json

# Generate markdown report
gitpulse report -f markdown -o ANALYSIS.md
```

## How It Works

### Health Scoring

GitPulse computes a weighted health score from multiple indicators:

- **Commit Regularity** (weight: 1.5) — How consistent is commit activity?
- **Commit Message Quality** (weight: 1.0) — Do commits follow conventional format?
- **Contributor Diversity** (weight: 1.5) — Shannon entropy of author distribution
- **Change Sizes** (weight: 1.0) — Are changes appropriately sized?
- **Recency** (weight: 2.0) — How recently was the project updated?
- **File Organization** (weight: 1.0) — Does the project have standard files?

### Change Coupling

Uses **Jaccard similarity** on commit sets to measure how often files change together:

```
Jaccard(A, B) = |commits(A) ∩ commits(B)| / |commits(A) ∪ commits(B)|
```

- Strong coupling (≥ 0.7): Files almost always change together
- Moderate coupling (0.4-0.7): Frequently co-changed
- Weak coupling (0.2-0.4): Occasionally co-changed

### Bus Factor

Uses a **greedy coverage algorithm** to find the minimum set of contributors who own most of the codebase:

1. Determine file ownership (who wrote the most lines)
2. Greedily select authors by files owned
3. Count until desired coverage threshold is met

### Hotspot Detection

Combines **commit count** with **recency** into a composite score:

```
score = log₂(commits + 1) × recency_bonus
```

Recency bonus: 2.0 (< 30 days), 1.5 (< 90 days), 1.2 (< 1 year), 1.0 (older)

## Architecture

```
src/gitpulse/
├── git.py          # Git data extraction (subprocess calls)
├── authors.py      # Author statistics analysis
├── churn.py        # File churn and hotspot detection
├── coupling.py     # Change coupling (Jaccard similarity)
├── bus_factor.py   # Bus factor calculation
├── timeline.py     # Temporal pattern analysis
├── health.py       # Repository health scoring
├── report.py       # Report generation (text/markdown/json)
└── cli.py          # Click CLI interface
```

## Algorithms

- **Jaccard Similarity** — Set similarity for change coupling detection
- **Shannon Entropy** — Information-theoretic measure for contributor diversity
- **Greedy Coverage** — Approximation algorithm for bus factor
- **Phi Coefficient** — Correlation measure for paired file changes

## License

MIT
