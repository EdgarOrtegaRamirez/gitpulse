"""Commit message quality analyzer.

Provides detailed analysis of commit messages including conventional commit
format detection, vague message detection, length validation, and quality scoring.
Ported from commit-scope and integrated into gitpulse.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

# Vague commit messages that indicate low quality
VAGUE_PATTERNS: list[str] = [
    r"^(fix|update|change|edit|adjust|modify|tweak|cleanup|clean|wip|temp|tmp|test|testing|stuff|things|misc|various|miscellaneous)[\s!.]*$",
    r"^(bug fix|bugfix|hotfix)$",
    r"^(minor|small|tiny|little)\s+(fix|change|update|edit)",
    r"^(asdf|qwer|zxcv|asdfgh|lorem|ipsum)",
    r"^[a-z]{1,3}$",  # Single short lowercase words
    r"^(ok|no|yes|done|fixed|working|works|try|trying|maybe|perhaps)$",
    r"^fix\s+\w+$",  # "fix stuff", "fix things"
    r"^update\s+\w+$",  # "update stuff"
    r"^changes?$",  # "change", "changes"
    r"^misc",  # "misc", "miscellaneous"
]

# Conventional commit types
CONVENTIONAL_TYPES: list[str] = [
    "feat",
    "fix",
    "docs",
    "style",
    "refactor",
    "perf",
    "test",
    "build",
    "ci",
    "chore",
    "revert",
    "init",
    "ver",
    "release",
]

# Good commit message patterns (indicates quality)
QUALITY_SIGNALS: list[tuple[str, str]] = [
    (r"^.{20,72}$", "Appropriate length (20-72 chars)"),
    (
        r"\b(fix|add|implement|improve|refactor|remove|update|upgrade|migrate|optimize|enhance)\b",
        "Action verb present",
    ),
    (r"\b(#\d+|issue|ticket|bug|feature)\b", "References an issue/feature"),
    (r"\b(breaking|BREAKING)\b", "Highlights breaking changes"),
    (r"\b(test|spec|coverage)\b", "Mentions testing"),
]


@dataclass
class CommitMessageQuality:
    """Quality assessment of a commit message."""

    score: int = 0  # 0-100
    issues: list[str] = field(default_factory=list)
    is_conventional: bool = False
    has_scope: bool = False
    has_body: bool = False
    length_ok: bool = True
    is_vague: bool = False


def analyze_message(subject: str, body: str = "") -> CommitMessageQuality:
    """Analyze commit message quality and return a score (0-100).

    Evaluates the subject line against multiple criteria:
    - Length appropriateness (10-80 chars)
    - Conventional commit format (type(scope): description)
    - Vague message detection
    - Proper capitalization and punctuation
    - Presence of body text
    - Repetitive characters

    Args:
        subject: The commit message subject line.
        body: Optional commit message body.

    Returns:
        CommitMessageQuality with score, issues, and flags.
    """
    issues: list[str] = []
    score = 100
    is_conventional = False
    has_scope = False
    has_body = bool(body.strip())
    length_ok = True
    is_vague = False

    subject_clean = subject.strip()

    # Check 1: Empty subject
    if not subject_clean:
        issues.append("Empty commit subject")
        return CommitMessageQuality(
            score=0,
            issues=issues,
            length_ok=False,
        )

    # Check 2: Length check
    if len(subject_clean) < 10:
        issues.append(f"Subject too short ({len(subject_clean)} chars, minimum 10)")
        length_ok = False
        score -= 20
    elif len(subject_clean) > 80:
        issues.append(
            f"Subject too long ({len(subject_clean)} chars, recommended max 72-80)"
        )
        length_ok = False
        score -= 10

    # Check 3: Starts with lowercase (minor issue)
    if subject_clean[0].islower():
        issues.append("Subject should start with uppercase or conventional commit type")
        score -= 5

    # Check 4: Ends with period (style issue)
    if subject_clean.endswith("."):
        issues.append("Subject should not end with period")
        score -= 5

    # Check 5: Conventional commit format
    conv_match = re.match(
        r"^(\w+)(?:\(([^)]+)\))?\s*!?:\s*(.+)$", subject_clean
    )
    if conv_match:
        commit_type = conv_match.group(1).lower()
        scope = conv_match.group(2)
        description = conv_match.group(3)

        if commit_type in CONVENTIONAL_TYPES:
            is_conventional = True
            score += 10  # Bonus for conventional commits
            if scope:
                has_scope = True
                score += 5  # Bonus for scope

            # Check description quality
            if len(description) < 5:
                issues.append("Conventional commit description too short")
                score -= 10
        else:
            issues.append(
                f"Unconventional commit type: '{commit_type}' "
                f"(consider feat/fix/docs/etc)"
            )
            score -= 5
    else:
        # Not conventional format
        issues.append("Not in conventional commit format (type(scope): description)")
        score -= 10

    # Check 6: Vague message detection
    for pattern in VAGUE_PATTERNS:
        if re.match(pattern, subject_clean, re.IGNORECASE):
            is_vague = True
            issues.append(f"Vague commit message: '{subject_clean}'")
            score -= 25
            break

    # Check 7: ALL CAPS (shouting)
    if subject_clean.isupper() and len(subject_clean) > 5:
        issues.append("Subject is ALL CAPS (avoid shouting)")
        score -= 10

    # Check 8: Has body
    if has_body:
        score += 5  # Bonus for having a body

    # Check 9: Repetitive characters
    if re.search(r"(.)\1{3,}", subject_clean):
        issues.append("Subject contains repetitive characters")
        score -= 10

    # Check 10: Starts with "fix" or "add" without conventional format
    if not is_conventional:
        simple_match = re.match(
            r"^(fix|add|update|remove|change)\s+", subject_clean, re.IGNORECASE
        )
        if simple_match:
            issues.append(
                "Consider using conventional commit format "
                "(e.g., 'fix: ...' or 'feat: ...')"
            )
            score -= 5

    # Ensure score is in bounds
    score = max(0, min(100, score))

    return CommitMessageQuality(
        score=score,
        issues=issues,
        is_conventional=is_conventional,
        has_scope=has_scope,
        has_body=has_body,
        length_ok=length_ok,
        is_vague=is_vague,
    )
