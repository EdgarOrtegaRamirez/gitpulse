"""File churn analysis.

Analyzes how frequently files change and the magnitude of changes,
identifying hotspots and stable code.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone

from gitpulse.git import Commit


@dataclass
class FileChurn:
    """Churn metrics for a single file."""

    path: str
    commit_count: int = 0
    total_insertions: int = 0
    total_deletions: int = 0
    authors: set[str] = field(default_factory=set)
    first_changed: datetime | None = None
    last_changed: datetime | None = None
    commit_hashes: list[str] = field(default_factory=list)

    @property
    def total_changes(self) -> int:
        return self.total_insertions + self.total_deletions

    @property
    def churn_rate(self) -> float:
        """Changes per commit (higher = more volatile)."""
        if self.commit_count == 0:
            return 0.0
        return self.total_changes / self.commit_count

    @property
    def turnover_ratio(self) -> float:
        """Deletion ratio (higher = more rewriting)."""
        total = self.total_insertions + self.total_deletions
        if total == 0:
            return 0.0
        return self.total_deletions / total

    @property
    def age_days(self) -> int:
        if self.first_changed and self.last_changed:
            return (self.last_changed - self.first_changed).days
        return 0

    @property
    def hotspot_score(self) -> float:
        """Composite score combining churn count and recency.

        Higher score = more active/hotspot file.
        """
        if self.commit_count == 0:
            return 0.0
        # Base score is log of commit count
        import math
        base = math.log2(self.commit_count + 1)
        # Recency bonus: files changed recently score higher
        recency_bonus = 1.0
        if self.last_changed:
            now = datetime.now(timezone.utc) if self.last_changed.tzinfo else datetime.now()
            days_since = (now - self.last_changed).days
            if days_since < 30:
                recency_bonus = 2.0
            elif days_since < 90:
                recency_bonus = 1.5
            elif days_since < 365:
                recency_bonus = 1.2
        return base * recency_bonus


@dataclass
class ChurnReport:
    """Aggregated churn analysis for a repository."""

    files: dict[str, FileChurn] = field(default_factory=dict)
    total_commits_analyzed: int = 0

    @property
    def hotspots(self) -> list[FileChurn]:
        """Files with highest hotspot scores."""
        return sorted(
            self.files.values(),
            key=lambda f: f.hotspot_score,
            reverse=True,
        )

    @property
    def most_changed(self) -> list[FileChurn]:
        """Files with most commits."""
        return sorted(
            self.files.values(),
            key=lambda f: f.commit_count,
            reverse=True,
        )

    @property
    def most_active(self) -> list[FileChurn]:
        """Files with most total lines changed."""
        return sorted(
            self.files.values(),
            key=lambda f: f.total_changes,
            reverse=True,
        )

    @property
    def most_rewritten(self) -> list[FileChurn]:
        """Files with highest turnover ratio (most rewriting)."""
        return sorted(
            [f for f in self.files.values() if f.commit_count >= 3],
            key=lambda f: f.turnover_ratio,
            reverse=True,
        )

    @property
    def least_changed(self) -> list[FileChurn]:
        """Files with fewest changes (stable code)."""
        return sorted(
            self.files.values(),
            key=lambda f: f.commit_count,
        )

    def get_extensions(self) -> dict[str, int]:
        """Get commit counts grouped by file extension."""
        ext_counts: dict[str, int] = {}
        for file_churn in self.files.values():
            ext = _get_extension(file_churn.path)
            ext_counts[ext] = ext_counts.get(ext, 0) + file_churn.commit_count
        return dict(sorted(ext_counts.items(), key=lambda x: x[1], reverse=True))

    def get_directories(self, depth: int = 2) -> dict[str, int]:
        """Get commit counts grouped by directory (up to given depth)."""
        dir_counts: dict[str, int] = {}
        for file_churn in self.files.values():
            parts = file_churn.path.split("/")
            dir_path = "/".join(parts[:depth]) if len(parts) > depth else file_churn.path
            dir_counts[dir_path] = dir_counts.get(dir_path, 0) + file_churn.commit_count
        return dict(sorted(dir_counts.items(), key=lambda x: x[1], reverse=True))


def _get_extension(path: str) -> str:
    """Get file extension, or '(no ext)' for files without one."""
    parts = path.rsplit(".", 1)
    if len(parts) == 2 and parts[1]:
        return f".{parts[1]}"
    return "(no ext)"


def analyze_churn(commits: list[Commit]) -> ChurnReport:
    """Compute file churn metrics from commit history."""
    report = ChurnReport()
    file_map: dict[str, FileChurn] = {}

    for commit in commits:
        report.total_commits_analyzed += 1
        for filepath in commit.files:
            if filepath not in file_map:
                file_map[filepath] = FileChurn(path=filepath)

            fc = file_map[filepath]
            fc.commit_count += 1
            fc.total_insertions += commit.insertions // max(len(commit.files), 1)
            fc.total_deletions += commit.deletions // max(len(commit.files), 1)
            fc.authors.add(commit.author_name)
            fc.commit_hashes.append(commit.hash)

            if fc.first_changed is None or commit.timestamp < fc.first_changed:
                fc.first_changed = commit.timestamp
            if fc.last_changed is None or commit.timestamp > fc.last_changed:
                fc.last_changed = commit.timestamp

    report.files = file_map
    return report


def get_churn_timeline(
    commits: list[Commit], interval: str = "month"
) -> dict[str, dict[str, int]]:
    """Get file change counts over time.

    Args:
        commits: List of commits.
        interval: "day", "week", or "month".
    """
    timeline: dict[str, dict[str, int]] = {}

    for commit in commits:
        if interval == "day":
            key = commit.timestamp.strftime("%Y-%m-%d")
        elif interval == "week":
            key = commit.timestamp.strftime("%Y-W%W")
        else:  # month
            key = commit.timestamp.strftime("%Y-%m")

        if key not in timeline:
            timeline[key] = {}
        for filepath in commit.files:
            timeline[key][filepath] = timeline[key].get(filepath, 0) + 1

    return dict(sorted(timeline.items()))
