"""Bus factor calculation.

Computes the minimum number of developers who would need to leave before
the project loses knowledge of critical parts of the codebase.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from gitpulse.git import Commit


@dataclass
class AuthorKnowledge:
    """Knowledge metrics for a single author."""

    name: str
    email: str
    files_owned: int = 0
    total_lines: int = 0
    ownership_ratio: float = 0.0
    primary_files: list[str] = field(default_factory=list)


@dataclass
class BusFactorResult:
    """Bus factor analysis result."""

    bus_factor: int = 0
    coverage_percentage: float = 0.0
    authors: list[AuthorKnowledge] = field(default_factory=list)
    file_count: int = 0
    uncovered_files: list[str] = field(default_factory=list)

    @property
    def risk_level(self) -> str:
        """Risk assessment based on bus factor."""
        if self.bus_factor <= 1:
            return "critical"
        elif self.bus_factor <= 2:
            return "high"
        elif self.bus_factor <= 3:
            return "moderate"
        elif self.bus_factor <= 5:
            return "low"
        return "very low"


@dataclass
class BusFactorReport:
    """Complete bus factor analysis."""

    overall: BusFactorResult = field(default_factory=BusFactorResult)
    by_directory: dict[str, BusFactorResult] = field(default_factory=dict)
    file_ownership: dict[str, dict[str, int]] = field(default_factory=dict)


def _compute_bus_factor(
    author_file_counts: dict[str, dict[str, int]],
    total_files: int,
) -> BusFactorResult:
    """Compute bus factor using greedy coverage algorithm.

    Algorithm: Greedily select the author who covers the most uncovered files
    until we reach the desired coverage threshold.

    Args:
        author_file_counts: Author -> file -> line count mapping.
        total_files: Total number of files in the repo.

    Returns:
        BusFactorResult with bus factor and coverage info.
    """
    if total_files == 0:
        return BusFactorResult(file_count=0)

    # Build file -> author line count mapping
    file_authors: dict[str, dict[str, int]] = {}
    for author, files in author_file_counts.items():
        for filepath, lines in files.items():
            if filepath not in file_authors:
                file_authors[filepath] = {}
            file_authors[filepath][author] = lines

    # Determine "owner" of each file (author with most lines)
    file_owners: dict[str, str] = {}
    for filepath, authors in file_authors.items():
        if authors:
            file_owners[filepath] = max(authors.keys(), key=lambda a: authors.get(a, 0))

    # Greedy bus factor computation
    uncovered_files = set(file_authors.keys())
    selected_authors: list[AuthorKnowledge] = []
    all_authors = set(author_file_counts.keys())

    # Sort authors by number of files they own
    author_file_ownership: dict[str, int] = {}
    for author in all_authors:
        owned = sum(1 for f, o in file_owners.items() if o == author)
        author_file_ownership[author] = owned

    sorted_authors = sorted(
        author_file_ownership.items(),
        key=lambda x: x[1],
        reverse=True,
    )

    for author_name, _ in sorted_authors:
        if not uncovered_files:
            break

        # Find files this author owns
        owned_files = {
            f for f, o in file_owners.items() if o == author_name
        }
        owned_files = owned_files & uncovered_files

        if not owned_files:
            continue

        # Compute knowledge for this author
        total_lines = sum(
            author_file_counts.get(author_name, {}).get(f, 0)
            for f in owned_files
        )

        selected_authors.append(AuthorKnowledge(
            name=author_name,
            email="",
            files_owned=len(owned_files),
            total_lines=total_lines,
            ownership_ratio=len(owned_files) / total_files,
            primary_files=sorted(owned_files)[:10],
        ))

        uncovered_files -= owned_files

    bus_factor = len(selected_authors)
    covered = total_files - len(uncovered_files)
    coverage = (covered / total_files * 100) if total_files > 0 else 0.0

    return BusFactorResult(
        bus_factor=bus_factor,
        coverage_percentage=coverage,
        authors=selected_authors,
        file_count=total_files,
        uncovered_files=sorted(uncovered_files)[:20],
    )


def analyze_bus_factor(
    commits: list[Commit],
    coverage_threshold: float = 80.0,
) -> BusFactorReport:
    """Compute bus factor for the repository.

    Args:
        commits: List of commits with file change information.
        coverage_threshold: Percentage of files to cover (default 80%).

    Returns:
        BusFactorReport with overall and per-directory bus factor.
    """
    report = BusFactorReport()

    # Build author -> file -> lines mapping
    author_file_counts: dict[str, dict[str, int]] = {}
    all_files: set[str] = set()

    for commit in commits:
        author = commit.author_name
        if author not in author_file_counts:
            author_file_counts[author] = {}

        lines_per_file = max(commit.insertions + commit.deletions, 1) // max(len(commit.files), 1)
        for filepath in commit.files:
            all_files.add(filepath)
            author_file_counts[author][filepath] = (
                author_file_counts[author].get(filepath, 0) + lines_per_file
            )

    # Compute overall bus factor
    report.overall = _compute_bus_factor(author_file_counts, len(all_files))
    report.file_ownership = {
        f: {
            a: author_file_counts.get(a, {}).get(f, 0)
            for a in author_file_counts
            if f in author_file_counts.get(a, {})
        }
        for f in all_files
    }

    # Compute per-directory bus factor (top 2 levels)
    dir_files: dict[str, set[str]] = {}
    dir_author_counts: dict[str, dict[str, dict[str, int]]] = {}

    for filepath in all_files:
        parts = filepath.split("/")
        dir_path = "/".join(parts[:2]) if len(parts) >= 2 else parts[0]

        if dir_path not in dir_files:
            dir_files[dir_path] = set()
            dir_author_counts[dir_path] = {}
        dir_files[dir_path].add(filepath)

        for author, files in author_file_counts.items():
            if filepath in files:
                if author not in dir_author_counts[dir_path]:
                    dir_author_counts[dir_path][author] = {}
                dir_author_counts[dir_path][author][filepath] = files[filepath]

    # Compute bus factor for top directories by file count
    top_dirs = sorted(dir_files.keys(), key=lambda d: len(dir_files[d]), reverse=True)[:10]
    for dir_path in top_dirs:
        if len(dir_files[dir_path]) >= 3:  # Skip tiny directories
            report.by_directory[dir_path] = _compute_bus_factor(
                dir_author_counts[dir_path],
                len(dir_files[dir_path]),
            )

    return report
