"""Tests for bus factor calculation."""

from gitpulse.bus_factor import analyze_bus_factor
from tests.conftest import make_commit, make_commit_set


class TestBusFactor:
    def test_empty_commits(self):
        report = analyze_bus_factor([])
        assert report.overall.bus_factor == 0

    def test_single_author(self):
        commits = [
            make_commit("c1", "Alice", files=["a.py", "b.py"], insertions=50),
            make_commit("c2", "Alice", files=["c.py"], insertions=30),
        ]
        report = analyze_bus_factor(commits)
        assert report.overall.bus_factor == 1
        assert report.overall.risk_level == "critical"

    def test_two_authors_even_split(self):
        commits = [
            make_commit("c1", "Alice", files=["a.py", "b.py"], insertions=50),
            make_commit("c2", "Bob", files=["c.py", "d.py"], insertions=50),
        ]
        report = analyze_bus_factor(commits)
        assert report.overall.bus_factor == 2
        assert report.overall.risk_level == "high"

    def test_diverse_authors(self):
        commits = [
            make_commit("c1", "Alice", files=["a.py"], insertions=10),
            make_commit("c2", "Bob", files=["b.py"], insertions=10),
            make_commit("c3", "Charlie", files=["c.py"], insertions=10),
            make_commit("c4", "Dave", files=["d.py"], insertions=10),
            make_commit("c5", "Eve", files=["e.py"], insertions=10),
            make_commit("c6", "Frank", files=["f.py"], insertions=10),
        ]
        report = analyze_bus_factor(commits)
        assert report.overall.bus_factor >= 5
        assert report.overall.risk_level in ("low", "very low")

    def test_coverage_percentage(self):
        commits = make_commit_set()
        report = analyze_bus_factor(commits)
        assert 0 <= report.overall.coverage_percentage <= 100

    def test_file_count(self):
        commits = make_commit_set()
        report = analyze_bus_factor(commits)
        assert report.overall.file_count > 0

    def test_key_contributors(self):
        commits = make_commit_set()
        report = analyze_bus_factor(commits)
        assert len(report.overall.authors) > 0
        # Authors should be sorted by files owned
        for i in range(len(report.overall.authors) - 1):
            assert (
                report.overall.authors[i].files_owned >= report.overall.authors[i + 1].files_owned
            )

    def test_risk_levels(self):
        # Critical: 1 author
        commits1 = [make_commit("c1", "Alice", files=["a.py"])]
        report1 = analyze_bus_factor(commits1)
        assert report1.overall.risk_level == "critical"

        # High: 2 authors
        commits2 = [
            make_commit("c1", "Alice", files=["a.py"]),
            make_commit("c2", "Bob", files=["b.py"]),
        ]
        report2 = analyze_bus_factor(commits2)
        assert report2.overall.risk_level == "high"

    def test_per_directory_analysis(self):
        commits = make_commit_set()
        report = analyze_bus_factor(commits)
        # Should have directory-level analysis
        assert isinstance(report.by_directory, dict)

    def test_file_ownership(self):
        commits = make_commit_set()
        report = analyze_bus_factor(commits)
        # File ownership should map files to authors
        assert len(report.file_ownership) > 0

    def test_uncovered_files(self):
        commits = make_commit_set()
        report = analyze_bus_factor(commits)
        # All files should be covered by the bus factor authors
        assert isinstance(report.overall.uncovered_files, list)

    def test_bus_factor_at_least_one(self):
        commits = [
            make_commit("c1", "Alice", files=["a.py"]),
        ]
        report = analyze_bus_factor(commits)
        assert report.overall.bus_factor >= 1
