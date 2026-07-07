"""Change coupling detection.

Detects files that tend to change together across commits, indicating
hidden dependencies and potential refactoring candidates.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

from gitpulse.git import Commit


@dataclass
class CouplingPair:
    """A pair of coupled files with their coupling metrics."""

    file_a: str
    file_b: str
    co_change_count: int = 0
    total_commits_a: int = 0
    total_commits_b: int = 0
    jaccard_similarity: float = 0.0
    correlation: float = 0.0

    @property
    def strength(self) -> str:
        """Coupling strength classification."""
        if self.jaccard_similarity >= 0.7:
            return "strong"
        elif self.jaccard_similarity >= 0.4:
            return "moderate"
        elif self.jaccard_similarity >= 0.2:
            return "weak"
        return "negligible"

    @property
    def label(self) -> str:
        return f"{self.file_a} <-> {self.file_b}"


@dataclass
class CouplingReport:
    """Change coupling analysis results."""

    pairs: list[CouplingPair] = field(default_factory=list)
    file_commit_sets: dict[str, set[str]] = field(default_factory=dict)
    total_commits: int = 0

    @property
    def strong_couplings(self) -> list[CouplingPair]:
        """Pairs with strong coupling (Jaccard >= 0.7)."""
        return [p for p in self.pairs if p.strength == "strong"]

    @property
    def moderate_couplings(self) -> list[CouplingPair]:
        """Pairs with moderate coupling (0.4 <= Jaccard < 0.7)."""
        return [p for p in self.pairs if p.strength == "moderate"]

    @property
    def top_couplings(self) -> list[CouplingPair]:
        """Top 20 coupled pairs by Jaccard similarity."""
        return sorted(self.pairs, key=lambda p: p.jaccard_similarity, reverse=True)[:20]

    @property
    def most_connected_files(self) -> list[tuple[str, int]]:
        """Files with the most coupling connections."""
        connection_counts: dict[str, int] = {}
        for pair in self.pairs:
            if pair.strength in ("strong", "moderate"):
                connection_counts[pair.file_a] = connection_counts.get(pair.file_a, 0) + 1
                connection_counts[pair.file_b] = connection_counts.get(pair.file_b, 0) + 1
        return sorted(connection_counts.items(), key=lambda x: x[1], reverse=True)


def analyze_coupling(
    commits: list[Commit],
    min_co_changes: int = 2,
    min_jaccard: float = 0.1,
) -> CouplingReport:
    """Detect change coupling between files.

    Uses Jaccard similarity on commit sets to measure coupling strength.

    Args:
        commits: List of commits with file change information.
        min_co_changes: Minimum co-change count to consider a pair.
        min_jaccard: Minimum Jaccard similarity to include a pair.

    Returns:
        CouplingReport with detected coupling pairs.
    """
    report = CouplingReport(total_commits=len(commits))

    # Build commit sets for each file
    file_commits: dict[str, set[str]] = {}
    for commit in commits:
        for filepath in commit.files:
            if filepath not in file_commits:
                file_commits[filepath] = set()
            file_commits[filepath].add(commit.hash)

    report.file_commit_sets = file_commits

    # Compute pairwise coupling
    files = sorted(file_commits.keys())
    pairs: list[CouplingPair] = []

    for i in range(len(files)):
        for j in range(i + 1, len(files)):
            file_a = files[i]
            file_b = files[j]

            commits_a = file_commits[file_a]
            commits_b = file_commits[file_b]

            # Compute intersection and Jaccard similarity
            intersection = commits_a & commits_b
            union = commits_a | commits_b

            if len(intersection) < min_co_changes:
                continue

            jaccard = len(intersection) / len(union) if union else 0.0

            if jaccard < min_jaccard:
                continue

            # Compute correlation using phi coefficient
            n = len(commits_a | commits_b)
            n11 = len(intersection)
            n10 = len(commits_a - commits_b)
            n01 = len(commits_b - commits_a)
            n00 = n - n11 - n10 - n01

            # Phi coefficient
            denom = math.sqrt(max((n11 + n10) * (n01 + n00) * (n11 + n01) * (n10 + n00), 1))
            correlation = (n11 * n00 - n10 * n01) / denom if denom > 0 else 0.0

            pairs.append(
                CouplingPair(
                    file_a=file_a,
                    file_b=file_b,
                    co_change_count=n11,
                    total_commits_a=len(commits_a),
                    total_commits_b=len(commits_b),
                    jaccard_similarity=jaccard,
                    correlation=correlation,
                )
            )

    # Sort by Jaccard similarity descending
    report.pairs = sorted(pairs, key=lambda p: p.jaccard_similarity, reverse=True)
    return report


def get_coupling_graph(report: CouplingReport, min_strength: str = "weak") -> dict[str, set[str]]:
    """Build an adjacency graph of coupled files.

    Returns a dictionary where keys are file paths and values are sets
    of files they are coupled with.
    """
    strength_order = {"negligible": 0, "weak": 1, "moderate": 2, "strong": 3}
    min_val = strength_order.get(min_strength, 1)

    graph: dict[str, set[str]] = {}
    for pair in report.pairs:
        if strength_order.get(pair.strength, 0) >= min_val:
            if pair.file_a not in graph:
                graph[pair.file_a] = set()
            if pair.file_b not in graph:
                graph[pair.file_b] = set()
            graph[pair.file_a].add(pair.file_b)
            graph[pair.file_b].add(pair.file_a)

    return graph
