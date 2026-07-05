"""Report generation.

Generates formatted reports from analysis results in multiple formats
(text, JSON, markdown).
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any

from gitpulse.authors import AuthorReport
from gitpulse.bus_factor import BusFactorReport
from gitpulse.churn import ChurnReport
from gitpulse.coupling import CouplingReport
from gitpulse.health import HealthReport
from gitpulse.timeline import TemporalReport


@dataclass
class FullReport:
    """Complete analysis report containing all modules."""

    repo_name: str = ""
    total_commits: int = 0
    authors: AuthorReport | None = None
    churn: ChurnReport | None = None
    coupling: CouplingReport | None = None
    bus_factor: BusFactorReport | None = None
    temporal: TemporalReport | None = None
    health: HealthReport | None = None


def generate_text_report(report: FullReport) -> str:
    """Generate a plain text report."""
    lines: list[str] = []
    sep = "=" * 60

    lines.append(sep)
    lines.append(f"  GitPulse Report: {report.repo_name}")
    lines.append(sep)
    lines.append(f"  Total commits analyzed: {report.total_commits}")
    lines.append("")

    # Health
    if report.health:
        lines.append("--- Repository Health ---")
        lines.append(
            f"  Overall Score: {report.health.overall_score:.1f}/100 "
            f"({report.health.grade})"
        )
        lines.append("")
        for ind in report.health.indicators:
            lines.append(f"  {ind.name}: {ind.score:.0f}/100 — {ind.description}")
        lines.append("")
        if report.health.recommendations:
            lines.append("  Recommendations:")
            for rec in report.health.recommendations:
                lines.append(f"    • {rec}")
        lines.append("")

    # Authors
    if report.authors:
        lines.append("--- Top Contributors ---")
        for author in report.authors.top_authors[:10]:
            lines.append(
                f"  {author.name:<30s} {author.total_commits:>5d} commits, "
                f"+{author.total_insertions}/-{author.total_deletions} lines, "
                f"{len(author.files_touched)} files"
            )
        lines.append("")

    # Churn / Hotspots
    if report.churn:
        lines.append("--- Hotspot Files (most active) ---")
        for fc in report.churn.hotspots[:10]:
            lines.append(
                f"  {fc.path:<50s} {fc.commit_count:>5d} commits, "
                f"score={fc.hotspot_score:.2f}"
            )
        lines.append("")

    # Coupling
    if report.coupling:
        lines.append("--- Strong Change Coupling ---")
        for pair in report.coupling.strong_couplings[:10]:
            lines.append(
                f"  {pair.file_a} <-> {pair.file_b} "
                f"(Jaccard={pair.jaccard_similarity:.3f}, "
                f"co-changes={pair.co_change_count})"
            )
        if not report.coupling.strong_couplings:
            lines.append("  (no strong couplings detected)")
        lines.append("")

    # Bus Factor
    if report.bus_factor:
        bf = report.bus_factor.overall
        lines.append(f"--- Bus Factor: {bf.bus_factor} ({bf.risk_level} risk) ---")
        lines.append(f"  Covers {bf.coverage_percentage:.1f}% of {bf.file_count} files")
        for ak in bf.authors[:5]:
            lines.append(
                f"    {ak.name}: {ak.files_owned} files owned, "
                f"{ak.ownership_ratio:.1%} of codebase"
            )
        lines.append("")

    # Temporal
    if report.temporal:
        t = report.temporal
        lines.append("--- Temporal Patterns ---")
        lines.append(f"  Activity level: {t.activity_level}")
        lines.append(f"  Commit frequency: {t.commit_frequency:.2f} commits/day")
        lines.append(f"  Peak hour: {t.peak_hour}, Peak weekday: {t.peak_weekday}")
        lines.append(f"  Longest streak: {t.longest_streak_days} days")
        lines.append(f"  Current streak: {t.current_streak_days} days")
        lines.append(f"  Days active: {t.total_days_active}/{t.date_range_days}")
        lines.append("")

    lines.append(sep)
    return "\n".join(lines)


def generate_markdown_report(report: FullReport) -> str:
    """Generate a markdown report."""
    lines: list[str] = []

    lines.append(f"# GitPulse Report: {report.repo_name}")
    lines.append("")
    lines.append(f"**Total commits analyzed:** {report.total_commits}")
    lines.append("")

    # Health
    if report.health:
        lines.append("## Repository Health")
        lines.append("")
        lines.append(
            f"**Overall Score: {report.health.overall_score:.1f}/100 "
            f"({report.health.grade})**"
        )
        lines.append("")
        lines.append("| Metric | Score | Details |")
        lines.append("|--------|-------|---------|")
        for ind in report.health.indicators:
            lines.append(f"| {ind.name} | {ind.score:.0f}/100 | {ind.description} |")
        lines.append("")
        if report.health.recommendations:
            lines.append("### Recommendations")
            lines.append("")
            for rec in report.health.recommendations:
                lines.append(f"- {rec}")
            lines.append("")

    # Authors
    if report.authors:
        lines.append("## Top Contributors")
        lines.append("")
        lines.append("| Author | Commits | +Lines | -Lines | Files |")
        lines.append("|--------|---------|--------|--------|-------|")
        for author in report.authors.top_authors[:10]:
            lines.append(
                f"| {author.name} | {author.total_commits} | "
                f"+{author.total_insertions} | -{author.total_deletions} | "
                f"{len(author.files_touched)} |"
            )
        lines.append("")

    # Hotspots
    if report.churn:
        lines.append("## Hotspot Files")
        lines.append("")
        lines.append("| File | Commits | Score |")
        lines.append("|------|---------|-------|")
        for fc in report.churn.hotspots[:10]:
            lines.append(f"| `{fc.path}` | {fc.commit_count} | {fc.hotspot_score:.2f} |")
        lines.append("")

    # Coupling
    if report.coupling:
        lines.append("## Change Coupling")
        lines.append("")
        if report.coupling.top_couplings:
            lines.append("| File A | File B | Jaccard | Co-changes | Strength |")
            lines.append("|--------|--------|---------|------------|----------|")
            for pair in report.coupling.top_couplings[:10]:
                lines.append(
                    f"| `{pair.file_a}` | `{pair.file_b}` | "
                    f"{pair.jaccard_similarity:.3f} | {pair.co_change_count} | "
                    f"{pair.strength} |"
                )
        else:
            lines.append("No significant change coupling detected.")
        lines.append("")

    # Bus Factor
    if report.bus_factor:
        bf = report.bus_factor.overall
        lines.append(f"## Bus Factor: {bf.bus_factor} ({bf.risk_level} risk)")
        lines.append("")
        lines.append(f"Covers **{bf.coverage_percentage:.1f}%** of {bf.file_count} files.")
        lines.append("")
        if bf.authors:
            lines.append("| Author | Files Owned | Coverage |")
            lines.append("|--------|-------------|----------|")
            for ak in bf.authors[:5]:
                lines.append(f"| {ak.name} | {ak.files_owned} | {ak.ownership_ratio:.1%} |")
        lines.append("")

    # Temporal
    if report.temporal:
        t = report.temporal
        lines.append("## Temporal Patterns")
        lines.append("")
        lines.append(f"- **Activity level:** {t.activity_level}")
        lines.append(f"- **Commit frequency:** {t.commit_frequency:.2f} commits/day")
        lines.append(f"- **Peak hour:** {t.peak_hour}")
        lines.append(f"- **Peak weekday:** {t.peak_weekday}")
        lines.append(f"- **Longest streak:** {t.longest_streak_days} days")
        lines.append(f"- **Current streak:** {t.current_streak_days} days")
        lines.append("")

    return "\n".join(lines)


def generate_json_report(report: FullReport) -> str:
    """Generate a JSON report."""
    data: dict[str, Any] = {
        "repo_name": report.repo_name,
        "total_commits": report.total_commits,
    }

    if report.health:
        data["health"] = {
            "overall_score": report.health.overall_score,
            "grade": report.health.grade,
            "indicators": [
                {
                    "name": i.name,
                    "score": i.score,
                    "description": i.description,
                    "details": i.details,
                }
                for i in report.health.indicators
            ],
            "recommendations": report.health.recommendations,
        }

    if report.authors:
        data["authors"] = {
            "total": len(report.authors.authors),
            "top": [
                {
                    "name": a.name,
                    "commits": a.total_commits,
                    "insertions": a.total_insertions,
                    "deletions": a.total_deletions,
                    "files_touched": len(a.files_touched),
                }
                for a in report.authors.top_authors[:10]
            ],
        }

    if report.churn:
        data["hotspots"] = [
            {
                "path": fc.path,
                "commits": fc.commit_count,
                "score": round(fc.hotspot_score, 2),
            }
            for fc in report.churn.hotspots[:10]
        ]

    if report.coupling:
        data["coupling"] = {
            "strong": [
                {
                    "file_a": p.file_a,
                    "file_b": p.file_b,
                    "jaccard": round(p.jaccard_similarity, 3),
                    "co_changes": p.co_change_count,
                }
                for p in report.coupling.strong_couplings[:10]
            ],
            "top": [
                {
                    "file_a": p.file_a,
                    "file_b": p.file_b,
                    "jaccard": round(p.jaccard_similarity, 3),
                    "co_changes": p.co_change_count,
                }
                for p in report.coupling.top_couplings[:10]
            ],
        }

    if report.bus_factor:
        bf = report.bus_factor.overall
        data["bus_factor"] = {
            "factor": bf.bus_factor,
            "risk_level": bf.risk_level,
            "coverage": round(bf.coverage_percentage, 1),
            "file_count": bf.file_count,
            "key_contributors": [
                {"name": a.name, "files_owned": a.files_owned}
                for a in bf.authors[:5]
            ],
        }

    if report.temporal:
        t = report.temporal
        data["temporal"] = {
            "activity_level": t.activity_level,
            "commit_frequency": round(t.commit_frequency, 2),
            "peak_hour": t.peak_hour,
            "peak_weekday": t.peak_weekday,
            "longest_streak_days": t.longest_streak_days,
            "current_streak_days": t.current_streak_days,
        }

    return json.dumps(data, indent=2, default=str)
