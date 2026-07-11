"""Commit size risk analysis.

Analyzes commit size patterns and computes risk scores based on
file count and line count thresholds. Ported from commit-scope.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from gitpulse.git import Commit


@dataclass
class CommitSize:
    """Size metrics for a commit."""

    files_changed: int = 0
    insertions: int = 0
    deletions: int = 0
    total_lines: int = 0
    risk_score: int = 0  # 0-100


@dataclass
class CommitAnalysis:
    """Complete analysis of a single commit."""

    commit: Commit
    message_quality: CommitMessageQuality | None = None
    size: CommitSize | None = None
    risk_score: int = 0
    risk_factors: list[str] = field(default_factory=list)


# Avoid circular import by deferring the import
from gitpulse.message_quality import CommitMessageQuality  # noqa: E402


def analyze_commit_size(commit: Commit) -> CommitSize:
    """Analyze the size of a single commit.

    Args:
        commit: The commit to analyze.

    Returns:
        CommitSize with file/line counts and risk score.
    """
    total_lines = commit.insertions + commit.deletions
    files_count = len(commit.files)

    size = CommitSize(
        files_changed=files_count,
        insertions=commit.insertions,
        deletions=commit.deletions,
        total_lines=total_lines,
    )

    risk_score = 0

    if files_count > 20:
        risk_score += 30
    elif files_count > 10:
        risk_score += 15

    if total_lines > 1000:
        risk_score += 25
    elif total_lines > 500:
        risk_score += 10

    risk_score = min(100, max(0, risk_score))
    size.risk_score = risk_score
    return size


def analyze_commit_risk(
    commit: Commit,
    msg_quality: CommitMessageQuality | None = None,
) -> CommitAnalysis:
    """Perform full risk analysis on a single commit.

    Combines message quality, size analysis, and merge status
    into an overall risk score (0-100).

    Args:
        commit: The commit to analyze.
        msg_quality: Optional pre-computed message quality.

    Returns:
        CommitAnalysis with risk score and factors.
    """
    if msg_quality is None:
        from gitpulse.message_quality import analyze_message

        msg_quality = analyze_message(commit.message)

    size = analyze_commit_size(commit)
    risk_factors: list[str] = []
    risk_score = 0

    # Large commit risk
    if size.files_changed > 20:
        risk_score += 30
        risk_factors.append(f"Very large commit: {size.files_changed} files changed")
    elif size.files_changed > 10:
        risk_score += 15
        risk_factors.append(f"Large commit: {size.files_changed} files changed")

    # Line count risk
    if size.total_lines > 1000:
        risk_score += 25
        risk_factors.append(f"High line count: {size.total_lines} lines changed")
    elif size.total_lines > 500:
        risk_score += 10
        risk_factors.append(f"Moderate line count: {size.total_lines} lines changed")

    # Bad message risk
    if msg_quality.is_vague:
        risk_score += 20
        risk_factors.append("Vague commit message")
    if msg_quality.score < 50:
        risk_score += 10
        risk_factors.append("Low message quality score")

    risk_score = min(100, max(0, risk_score))

    return CommitAnalysis(
        commit=commit,
        message_quality=msg_quality,
        size=size,
        risk_score=risk_score,
        risk_factors=risk_factors,
    )
