"""Git data extraction layer.

Extracts commit history, file changes, and author information from git repositories
using subprocess calls to the git CLI. No external git libraries required.
"""

from __future__ import annotations

import subprocess
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path


@dataclass
class Commit:
    """A single git commit with metadata."""

    hash: str
    author_name: str
    author_email: str
    timestamp: datetime
    message: str
    files: list[str] = field(default_factory=list)
    insertions: int = 0
    deletions: int = 0


@dataclass
class FileChange:
    """A file change within a commit."""

    path: str
    insertions: int
    deletions: int
    status: str  # A=added, M=modified, D=deleted, R=renamed


@dataclass
class RepoInfo:
    """Basic repository information."""

    root: str
    name: str
    default_branch: str
    total_commits: int
    first_commit_date: datetime | None
    last_commit_date: datetime | None


def _run_git(args: list[str], cwd: str, check: bool = True) -> str:
    """Run a git command and return stdout."""
    result = subprocess.run(
        ["git"] + args,
        cwd=cwd,
        capture_output=True,
        text=True,
        check=check,
    )
    return result.stdout.strip()


def _run_git_lines(args: list[str], cwd: str) -> list[str]:
    """Run a git command and return non-empty lines."""
    output = _run_git(args, cwd, check=False)
    if not output:
        return []
    return [line for line in output.split("\n") if line]


def get_repo_root(path: str) -> str | None:
    """Find the git repository root for the given path."""
    try:
        root = _run_git(["rev-parse", "--show-toplevel"], cwd=path)
        return root if root else None
    except (subprocess.CalledProcessError, FileNotFoundError):
        return None


def get_repo_info(path: str) -> RepoInfo:
    """Get basic repository information."""
    root = get_repo_root(path) or path
    name = Path(root).name

    # Get default branch
    try:
        branch = _run_git(["symbolic-ref", "--short", "HEAD"], cwd=root)
    except subprocess.CalledProcessError:
        branch = "main"

    # Get total commit count
    count_output = _run_git(["rev-list", "--count", "HEAD"], cwd=root, check=False)
    total_commits = int(count_output) if count_output.isdigit() else 0

    # Get first and last commit dates
    first_date = _get_first_commit_date(root)
    last_date = _get_last_commit_date(root)

    return RepoInfo(
        root=root,
        name=name,
        default_branch=branch,
        total_commits=total_commits,
        first_commit_date=first_date,
        last_commit_date=last_date,
    )


def _get_first_commit_date(root: str) -> datetime | None:
    """Get the date of the first commit."""
    try:
        output = _run_git(
            ["log", "--reverse", "--format=%aI", "--max-count=1"],
            cwd=root,
            check=False,
        )
        if output:
            return datetime.fromisoformat(output)
    except (ValueError, subprocess.CalledProcessError):
        pass
    return None


def _get_last_commit_date(root: str) -> datetime | None:
    """Get the date of the most recent commit."""
    try:
        output = _run_git(
            ["log", "--format=%aI", "--max-count=1"],
            cwd=root,
            check=False,
        )
        if output:
            return datetime.fromisoformat(output)
    except (ValueError, subprocess.CalledProcessError):
        pass
    return None


def get_commits(
    path: str,
    since: str | None = None,
    until: str | None = None,
    max_count: int | None = None,
) -> list[Commit]:
    """Extract commit history with file change information.

    Uses a custom format to extract all needed fields in a single pass.
    File lists are extracted separately for efficiency.
    """
    root = get_repo_root(path) or path
    commits: list[Commit] = []

    # Get commits with metadata
    format_str = "%H%n%an%n%ae%n%aI%n%s%n---END---"
    args = ["log", f"--format={format_str}", "--numstat"]
    if since:
        args.append(f"--since={since}")
    if until:
        args.append(f"--until={until}")
    if max_count:
        args.append(f"--max-count={max_count}")

    output = _run_git(args, cwd=root, check=False)
    if not output:
        return commits

    lines = output.split("\n")
    i = 0

    while i < len(lines):
        line = lines[i]

        # Skip empty lines
        if not line.strip():
            i += 1
            continue

        # Check if this is a commit header (next line should be ---END---)
        # A commit header starts with a 40-char hex hash
        if len(line) == 40 and all(c in "0123456789abcdef" for c in line):
            # This is a commit hash - read the header
            if i + 5 < len(lines):
                commit_hash = line
                author_name = lines[i + 1]
                author_email = lines[i + 2]
                try:
                    timestamp = datetime.fromisoformat(lines[i + 3])
                except ValueError:
                    timestamp = datetime.now(timezone.utc)
                message = lines[i + 4]
                # lines[i + 5] should be ---END---

                current_commit = Commit(
                    hash=commit_hash,
                    author_name=author_name,
                    author_email=author_email,
                    timestamp=timestamp,
                    message=message,
                )

                # Skip header + ---END--- marker
                i += 6

                # Now read numstat lines until next commit or end
                while i < len(lines):
                    numstat_line = lines[i]
                    # Check if this is the start of the next commit
                    if len(numstat_line) == 40 and all(
                        c in "0123456789abcdef" for c in numstat_line
                    ):
                        break
                    # Parse numstat line: "insertions\tdeletions\tfile"
                    if numstat_line.strip():
                        parts = numstat_line.split("\t")
                        if len(parts) == 3:
                            ins_str, del_str, filepath = parts
                            try:
                                ins = int(ins_str) if ins_str != "-" else 0
                                deletions = int(del_str) if del_str != "-" else 0
                            except ValueError:
                                ins = 0
                                deletions = 0
                            current_commit.files.append(filepath)
                            current_commit.insertions += ins
                            current_commit.deletions += deletions
                    i += 1

                commits.append(current_commit)
                continue

        i += 1

    return commits


def get_file_changes(path: str, filepath: str) -> list[FileChange]:
    """Get change history for a specific file."""
    root = get_repo_root(path) or path
    output = _run_git(
        ["log", "--format=%H", "--follow", "--diff-filter=ADMRC", "--", filepath],
        cwd=root,
        check=False,
    )
    if not output:
        return []

    changes: list[FileChange] = []
    for commit_hash in output.split("\n"):
        if not commit_hash.strip():
            continue
        # Get the diff for this commit
        diff_output = _run_git(
            [
                "diff-tree",
                "--no-commit-id",
                "-r",
                "--stat",
                commit_hash,
                "--",
                filepath,
            ],
            cwd=root,
            check=False,
        )
        # Parse stat output
        for line in diff_output.split("\n"):
            if "=>" in line or "|" in line:
                parts = line.split("|")
                if len(parts) == 2:
                    status = "M"
                    if "=>" in line:
                        status = "R"
                    changes.append(
                        FileChange(
                            path=filepath,
                            insertions=0,
                            deletions=0,
                            status=status,
                        )
                    )

    return changes


def get_file_list(path: str, ref: str = "HEAD") -> list[str]:
    """Get list of all files at a given ref."""
    root = get_repo_root(path) or path
    output = _run_git(["ls-tree", "-r", "--name-only", ref], cwd=root, check=False)
    if not output:
        return []
    return [f for f in output.split("\n") if f.strip()]


def get_author_for_file(path: str, filepath: str) -> dict[str, int]:
    """Get lines of code per author for a specific file using git blame."""
    root = get_repo_root(path) or path
    output = _run_git(
        ["blame", "--line-porcelain", filepath],
        cwd=root,
        check=False,
    )
    if not output:
        return {}

    author_lines: dict[str, int] = {}
    current_author = None

    for line in output.split("\n"):
        if line.startswith("author "):
            current_author = line[7:]
        elif line.startswith("author-time ") and current_author:
            author_lines[current_author] = author_lines.get(current_author, 0) + 1

    return author_lines


def get_merge_commits(path: str) -> list[str]:
    """Get list of merge commit hashes."""
    root = get_repo_root(path) or path
    output = _run_git(
        ["log", "--merges", "--format=%H"],
        cwd=root,
        check=False,
    )
    if not output:
        return []
    return [h for h in output.split("\n") if h.strip()]
