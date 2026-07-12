"""Shared test fixtures for GitPulse."""

from __future__ import annotations

import sys
from datetime import datetime, timedelta
from pathlib import Path

# Ensure src/ is on sys.path for editable installs
_src = str(Path(__file__).resolve().parent.parent / "src")
if _src not in sys.path:
    sys.path.insert(0, _src)

from gitpulse.git import Commit


def make_commit(
    hash: str = "abc123",
    author: str = "Alice",
    email: str = "alice@example.com",
    days_ago: int = 0,
    files: list[str] | None = None,
    insertions: int = 10,
    deletions: int = 5,
    message: str = "feat: add feature",
) -> Commit:
    """Create a test commit with sensible defaults."""
    return Commit(
        hash=hash,
        author_name=author,
        author_email=email,
        timestamp=datetime.now() - timedelta(days=days_ago),
        message=message,
        files=files if files is not None else ["src/main.py"],
        insertions=insertions,
        deletions=deletions,
    )


def make_commit_set() -> list[Commit]:
    """Create a realistic set of test commits."""
    return [
        make_commit(
            "c1",
            "Alice",
            "alice@ex.com",
            days_ago=30,
            files=["src/main.py", "src/utils.py"],
            insertions=50,
            deletions=10,
            message="feat: add main module",
        ),
        make_commit(
            "c2",
            "Alice",
            "alice@ex.com",
            days_ago=29,
            files=["src/main.py"],
            insertions=20,
            deletions=5,
            message="fix: handle edge case",
        ),
        make_commit(
            "c3",
            "Bob",
            "bob@ex.com",
            days_ago=28,
            files=["src/utils.py", "tests/test_utils.py"],
            insertions=30,
            deletions=0,
            message="test: add utils tests",
        ),
        make_commit(
            "c4",
            "Bob",
            "bob@ex.com",
            days_ago=27,
            files=["src/main.py", "src/utils.py"],
            insertions=15,
            deletions=20,
            message="refactor: clean up main",
        ),
        make_commit(
            "c5",
            "Alice",
            "alice@ex.com",
            days_ago=20,
            files=["docs/README.md"],
            insertions=40,
            deletions=0,
            message="docs: update readme",
        ),
        make_commit(
            "c6",
            "Charlie",
            "charlie@ex.com",
            days_ago=15,
            files=["src/main.py", "src/config.py"],
            insertions=25,
            deletions=5,
            message="feat: add config loading",
        ),
        make_commit(
            "c7",
            "Bob",
            "bob@ex.com",
            days_ago=10,
            files=["tests/test_utils.py"],
            insertions=10,
            deletions=2,
            message="test: add more tests",
        ),
        make_commit(
            "c8",
            "Alice",
            "alice@ex.com",
            days_ago=5,
            files=["src/main.py", "src/utils.py", "src/config.py"],
            insertions=60,
            deletions=15,
            message="feat: integrate config with main",
        ),
        make_commit(
            "c9",
            "Charlie",
            "charlie@ex.com",
            days_ago=3,
            files=["src/config.py"],
            insertions=8,
            deletions=3,
            message="fix: config validation",
        ),
        make_commit(
            "c10",
            "Bob",
            "bob@ex.com",
            days_ago=1,
            files=["src/main.py", "tests/test_main.py"],
            insertions=35,
            deletions=10,
            message="test: add main tests",
        ),
    ]
