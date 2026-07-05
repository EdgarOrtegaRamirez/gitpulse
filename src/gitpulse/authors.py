"""Author statistics analysis.

Computes detailed statistics for each contributor including commit counts,
lines changed, files touched, and activity patterns.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime

from gitpulse.git import Commit


@dataclass
class AuthorStats:
    """Statistics for a single author."""

    name: str
    email: str
    total_commits: int = 0
    total_insertions: int = 0
    total_deletions: int = 0
    files_touched: set[str] = field(default_factory=set)
    first_commit: datetime | None = None
    last_commit: datetime | None = None
    commits_by_hour: dict[int, int] = field(default_factory=dict)
    commits_by_weekday: dict[int, int] = field(default_factory=dict)
    avg_files_per_commit: float = 0.0
    avg_insertions_per_commit: float = 0.0
    avg_deletions_per_commit: float = 0.0

    @property
    def total_lines_changed(self) -> int:
        return self.total_insertions + self.total_deletions

    @property
    def net_lines(self) -> int:
        return self.total_insertions - self.total_deletions

    @property
    def activity_span_days(self) -> int:
        if self.first_commit and self.last_commit:
            return (self.last_commit - self.first_commit).days
        return 0


@dataclass
class AuthorReport:
    """Aggregated author statistics for a repository."""

    authors: dict[str, AuthorStats] = field(default_factory=dict)
    total_commits: int = 0
    total_insertions: int = 0
    total_deletions: int = 0

    @property
    def top_authors(self) -> list[AuthorStats]:
        """Authors sorted by commit count (descending)."""
        return sorted(
            self.authors.values(),
            key=lambda a: a.total_commits,
            reverse=True,
        )

    @property
    def most_active_by_lines(self) -> list[AuthorStats]:
        """Authors sorted by total lines changed."""
        return sorted(
            self.authors.values(),
            key=lambda a: a.total_lines_changed,
            reverse=True,
        )

    @property
    def most_files_touched(self) -> list[AuthorStats]:
        """Authors sorted by number of unique files touched."""
        return sorted(
            self.authors.values(),
            key=lambda a: len(a.files_touched),
            reverse=True,
        )


def analyze_authors(commits: list[Commit]) -> AuthorReport:
    """Compute author statistics from a list of commits."""
    report = AuthorReport()
    author_map: dict[str, AuthorStats] = {}

    for commit in commits:
        # Use email as unique key, fall back to name
        key = commit.author_email or commit.author_name
        if key not in author_map:
            author_map[key] = AuthorStats(
                name=commit.author_name,
                email=commit.author_email,
            )

        author = author_map[key]
        author.total_commits += 1
        author.total_insertions += commit.insertions
        author.total_deletions += commit.deletions
        author.files_touched.update(commit.files)

        # Track time range
        if author.first_commit is None or commit.timestamp < author.first_commit:
            author.first_commit = commit.timestamp
        if author.last_commit is None or commit.timestamp > author.last_commit:
            author.last_commit = commit.timestamp

        # Track activity patterns
        hour = commit.timestamp.hour
        author.commits_by_hour[hour] = author.commits_by_hour.get(hour, 0) + 1

        weekday = commit.timestamp.weekday()
        author.commits_by_weekday[weekday] = author.commits_by_weekday.get(weekday, 0) + 1

        # Aggregate repo totals
        report.total_commits += 1
        report.total_insertions += commit.insertions
        report.total_deletions += commit.deletions

    # Compute averages
    for author in author_map.values():
        if author.total_commits > 0:
            author.avg_files_per_commit = len(author.files_touched) / author.total_commits
            author.avg_insertions_per_commit = author.total_insertions / author.total_commits
            author.avg_deletions_per_commit = author.total_deletions / author.total_commits

    report.authors = author_map
    return report


def get_author_commit_counts(report: AuthorReport) -> dict[str, int]:
    """Get commit counts per author."""
    return {name: stats.total_commits for name, stats in report.authors.items()}


def get_author_activity_matrix(
    report: AuthorReport, period: str = "weekday"
) -> dict[str, dict[str, int]]:
    """Get activity matrix (author x time period).

    Args:
        report: The author report.
        period: "hour" or "weekday".
    """
    matrix: dict[str, dict[str, int]] = {}
    weekdays = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]

    for name, stats in report.authors.items():
        if period == "hour":
            matrix[name] = {f"{h:02d}:00": stats.commits_by_hour.get(h, 0) for h in range(24)}
        elif period == "weekday":
            matrix[name] = {weekdays[d]: stats.commits_by_weekday.get(d, 0) for d in range(7)}

    return matrix
