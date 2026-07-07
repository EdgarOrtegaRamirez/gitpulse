"""Repository health metrics.

Computes overall repository health scores based on multiple factors
including commit patterns, contributor diversity, file organization,
and code maintenance indicators.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from datetime import datetime, timezone

from gitpulse.git import Commit


@dataclass
class HealthIndicator:
    """A single health metric with score and description."""

    name: str
    score: float  # 0.0 to 100.0
    weight: float = 1.0
    description: str = ""
    details: dict[str, str] = field(default_factory=dict)


@dataclass
class HealthReport:
    """Repository health analysis results."""

    overall_score: float = 0.0
    grade: str = ""
    indicators: list[HealthIndicator] = field(default_factory=list)
    recommendations: list[str] = field(default_factory=list)

    def compute_overall(self) -> float:
        """Compute weighted overall score."""
        if not self.indicators:
            return 0.0
        total_weight = sum(i.weight for i in self.indicators)
        if total_weight == 0:
            return 0.0
        self.overall_score = sum(i.score * i.weight for i in self.indicators) / total_weight
        self.grade = _score_to_grade(self.overall_score)
        return self.overall_score


def _score_to_grade(score: float) -> str:
    """Convert numeric score to letter grade."""
    if score >= 90:
        return "A+"
    elif score >= 80:
        return "A"
    elif score >= 70:
        return "B"
    elif score >= 60:
        return "C"
    elif score >= 50:
        return "D"
    return "F"


def analyze_health(
    commits: list[Commit],
    file_list: list[str] | None = None,
) -> HealthReport:
    """Compute repository health metrics.

    Args:
        commits: List of commits.
        file_list: Optional list of all files in the repo.

    Returns:
        HealthReport with multiple health indicators.
    """
    report = HealthReport()

    if not commits:
        report.recommendations.append("No commits found — repository appears empty.")
        return report

    # 1. Commit regularity
    report.indicators.append(_check_commit_regularity(commits))

    # 2. Commit message quality
    report.indicators.append(_check_commit_messages(commits))

    # 3. Contributor diversity
    report.indicators.append(_check_contributor_diversity(commits))

    # 4. Change size distribution
    report.indicators.append(_check_change_sizes(commits))

    # 5. Recency of activity
    report.indicators.append(_check_recency(commits))

    # 6. File organization
    if file_list:
        report.indicators.append(_check_file_organization(file_list))

    # Compute overall
    report.compute_overall()

    # Generate recommendations
    report.recommendations = _generate_recommendations(report.indicators)

    return report


def _check_commit_regularity(commits: list[Commit]) -> HealthIndicator:
    """Check how regular commit activity is."""
    dates = sorted(set(c.timestamp.date() for c in commits))
    if len(dates) < 2:
        return HealthIndicator(
            name="Commit Regularity",
            score=50.0,
            description="Not enough data to assess commit regularity.",
        )

    # Compute gaps between active days
    gaps = [(dates[i + 1] - dates[i]).days for i in range(len(dates) - 1)]
    avg_gap = sum(gaps) / len(gaps) if gaps else 1
    max_gap = max(gaps) if gaps else 0

    # Score: lower average gap = better
    # Ideal: gap of 1-2 days
    if avg_gap <= 1.5:
        score = 100.0
    elif avg_gap <= 3:
        score = 80.0
    elif avg_gap <= 7:
        score = 60.0
    elif avg_gap <= 14:
        score = 40.0
    elif avg_gap <= 30:
        score = 20.0
    else:
        score = 10.0

    # Penalty for very long gaps
    if max_gap > 90:
        score *= 0.8

    return HealthIndicator(
        name="Commit Regularity",
        score=max(0, min(100, score)),
        weight=1.5,
        description=f"Average gap between active days: {avg_gap:.1f} days, max gap: {max_gap} days",
        details={
            "avg_gap_days": f"{avg_gap:.1f}",
            "max_gap_days": str(max_gap),
            "active_days": str(len(dates)),
        },
    )


def _check_commit_messages(commits: list[Commit]) -> HealthIndicator:
    """Check commit message quality (conventional commit patterns)."""
    conventional_pattern = 0
    has_body = 0
    short_messages = 0

    for commit in commits:
        msg = commit.message.strip()

        # Check for conventional commit format
        if any(
            msg.startswith(prefix)
            for prefix in [
                "feat:",
                "fix:",
                "docs:",
                "style:",
                "refactor:",
                "test:",
                "chore:",
                "ci:",
                "perf:",
                "build:",
                "revert:",
            ]
        ):
            conventional_pattern += 1

        # Check for body (multi-line)
        if "\n" in msg:
            has_body += 1

        # Check for very short messages
        if len(msg) < 10:
            short_messages += 1

    total = len(commits)
    conventional_ratio = conventional_pattern / total if total > 0 else 0
    short_ratio = short_messages / total if total > 0 else 0

    # Score based on conventional commit adoption
    score = conventional_ratio * 80 + (1 - short_ratio) * 20

    return HealthIndicator(
        name="Commit Message Quality",
        score=max(0, min(100, score)),
        weight=1.0,
        description=f"{conventional_pattern}/{total} commits follow conventional format",
        details={
            "conventional_ratio": f"{conventional_ratio:.1%}",
            "short_messages": str(short_messages),
            "with_body": str(has_body),
        },
    )


def _check_contributor_diversity(commits: list[Commit]) -> HealthIndicator:
    """Check contributor diversity using Shannon entropy."""
    author_counts: dict[str, int] = {}
    for commit in commits:
        author_counts[commit.author_name] = author_counts.get(commit.author_name, 0) + 1

    total = len(commits)
    if total == 0 or len(author_counts) == 0:
        return HealthIndicator(
            name="Contributor Diversity",
            score=0.0,
            description="No contributors found.",
        )

    # Shannon entropy
    entropy = 0.0
    for count in author_counts.values():
        p = count / total
        if p > 0:
            entropy -= p * math.log2(p)

    # Normalize: max entropy = log2(num_authors)
    max_entropy = math.log2(len(author_counts))
    diversity_ratio = entropy / max_entropy if max_entropy > 0 else 0

    # Score: higher diversity = better
    score = diversity_ratio * 100

    return HealthIndicator(
        name="Contributor Diversity",
        score=max(0, min(100, score)),
        weight=1.5,
        description=f"{len(author_counts)} contributors, diversity score: {diversity_ratio:.2f}",
        details={
            "num_contributors": str(len(author_counts)),
            "diversity_ratio": f"{diversity_ratio:.3f}",
            "entropy": f"{entropy:.3f}",
        },
    )


def _check_change_sizes(commits: list[Commit]) -> HealthIndicator:
    """Check if changes are appropriately sized (not too big, not too small)."""
    sizes = [c.insertions + c.deletions for c in commits]
    if not sizes:
        return HealthIndicator(name="Change Sizes", score=50.0, description="No data.")

    avg_size = sum(sizes) / len(sizes)
    big_commits = sum(1 for s in sizes if s > 500)

    # Ideal: average change < 200 lines, < 10% are big commits
    big_ratio = big_commits / len(sizes)
    score = 100.0

    if avg_size > 500:
        score -= 30
    elif avg_size > 200:
        score -= 15

    if big_ratio > 0.2:
        score -= 30
    elif big_ratio > 0.1:
        score -= 15

    return HealthIndicator(
        name="Change Sizes",
        score=max(0, min(100, score)),
        weight=1.0,
        description=(
            f"Avg change: {avg_size:.0f} lines, {big_commits} large commits ({big_ratio:.1%})"
        ),
        details={
            "avg_change_size": f"{avg_size:.0f}",
            "big_commits": str(big_commits),
            "big_commit_ratio": f"{big_ratio:.3f}",
        },
    )


def _check_recency(commits: list[Commit]) -> HealthIndicator:
    """Check how recently the project was updated."""
    if not commits:
        return HealthIndicator(name="Recency", score=0.0, description="No commits.")

    latest = max(c.timestamp for c in commits)
    now = datetime.now(timezone.utc) if latest.tzinfo else datetime.now()
    days_since = (now - latest).days

    if days_since <= 1:
        score = 100.0
    elif days_since <= 7:
        score = 90.0
    elif days_since <= 30:
        score = 75.0
    elif days_since <= 90:
        score = 50.0
    elif days_since <= 365:
        score = 25.0
    else:
        score = 5.0

    return HealthIndicator(
        name="Recency",
        score=score,
        weight=2.0,
        description=f"Last commit {days_since} days ago",
        details={"days_since_last_commit": str(days_since)},
    )


def _check_file_organization(file_list: list[str]) -> HealthIndicator:
    """Check file organization quality."""
    if not file_list:
        return HealthIndicator(name="File Organization", score=50.0, description="No files.")

    # Check for common project files
    has_readme = any(f.lower().startswith("readme") for f in file_list)
    has_license = any("license" in f.lower() for f in file_list)
    has_gitignore = any(f == ".gitignore" for f in file_list)
    has_tests = any("test" in f.lower() for f in file_list)
    has_ci = any(".github/workflows" in f or ".gitlab-ci" in f for f in file_list)

    score = 0.0
    checks = [
        (has_readme, "README", 25),
        (has_license, "LICENSE", 20),
        (has_gitignore, ".gitignore", 15),
        (has_tests, "Tests", 25),
        (has_ci, "CI/CD", 15),
    ]

    details = {}
    for has, name, points in checks:
        if has:
            score += points
        details[name] = "present" if has else "missing"

    return HealthIndicator(
        name="File Organization",
        score=min(100, score),
        weight=1.0,
        description=f"Project structure score: {score:.0f}/100",
        details=details,
    )


def _generate_recommendations(indicators: list[HealthIndicator]) -> list[str]:
    """Generate actionable recommendations from health indicators."""
    recommendations = []

    for indicator in indicators:
        if indicator.score < 50:
            if indicator.name == "Commit Regularity":
                recommendations.append(
                    "Maintain more regular commit activity. Aim for commits every 1-2 days."
                )
            elif indicator.name == "Commit Message Quality":
                recommendations.append(
                    "Adopt conventional commit format (feat:, fix:, docs:, etc.) "
                    "for better changelog generation."
                )
            elif indicator.name == "Contributor Diversity":
                recommendations.append(
                    "Consider onboarding more contributors to reduce bus factor risk."
                )
            elif indicator.name == "Change Sizes":
                recommendations.append(
                    "Break large changes into smaller, focused commits for easier review."
                )
            elif indicator.name == "Recency":
                recommendations.append(
                    "Project appears inactive. Consider merging open PRs or documenting status."
                )
            elif indicator.name == "File Organization":
                missing = [k for k, v in indicator.details.items() if v == "missing"]
                if missing:
                    recommendations.append(f"Add missing project files: {', '.join(missing)}")

    if not recommendations:
        recommendations.append("Repository health looks good! Keep up the great work.")

    return recommendations
