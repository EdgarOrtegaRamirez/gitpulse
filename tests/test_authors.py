"""Tests for author statistics module."""

from gitpulse.authors import analyze_authors, get_author_activity_matrix
from tests.conftest import make_commit, make_commit_set


class TestAuthors:
    def test_empty_commits(self):
        report = analyze_authors([])
        assert len(report.authors) == 0
        assert report.total_commits == 0

    def test_single_author(self):
        commits = [
            make_commit("c1", "Alice", "alice@ex.com", days_ago=5, files=["a.py"], insertions=10),
            make_commit("c2", "Alice", "alice@ex.com", days_ago=3, files=["b.py"], insertions=20),
        ]
        report = analyze_authors(commits)
        assert len(report.authors) == 1
        assert "alice@ex.com" in report.authors
        alice = report.authors["alice@ex.com"]
        assert alice.total_commits == 2
        assert alice.total_insertions == 30
        assert len(alice.files_touched) == 2

    def test_multiple_authors(self):
        commits = make_commit_set()
        report = analyze_authors(commits)
        assert len(report.authors) == 3  # Alice, Bob, Charlie
        assert report.total_commits == 10

    def test_top_authors_sorted(self):
        commits = make_commit_set()
        report = analyze_authors(commits)
        top = report.top_authors
        # Alice has 4 commits, Bob has 3, Charlie has 2
        assert top[0].total_commits >= top[1].total_commits

    def test_files_touched(self):
        commits = make_commit_set()
        report = analyze_authors(commits)
        alice = report.authors["alice@ex.com"]
        assert "src/main.py" in alice.files_touched
        assert "docs/README.md" in alice.files_touched

    def test_time_tracking(self):
        commits = [
            make_commit("c1", "Alice", "alice@ex.com", days_ago=10),
            make_commit("c2", "Alice", "alice@ex.com", days_ago=2),
        ]
        report = analyze_authors(commits)
        alice = report.authors["alice@ex.com"]
        assert alice.first_commit is not None
        assert alice.last_commit is not None
        assert alice.activity_span_days >= 8

    def test_activity_matrix_hourly(self):
        commits = make_commit_set()
        report = analyze_authors(commits)
        matrix = get_author_activity_matrix(report, period="hour")
        assert "alice@ex.com" in matrix
        assert len(matrix["alice@ex.com"]) == 24

    def test_activity_matrix_weekday(self):
        commits = make_commit_set()
        report = analyze_authors(commits)
        matrix = get_author_activity_matrix(report, period="weekday")
        assert "alice@ex.com" in matrix
        assert len(matrix["alice@ex.com"]) == 7

    def test_averages_computed(self):
        commits = make_commit_set()
        report = analyze_authors(commits)
        alice = report.authors["alice@ex.com"]
        assert alice.avg_files_per_commit > 0
        assert alice.avg_insertions_per_commit > 0

    def test_net_lines(self):
        commits = [
            make_commit("c1", "Alice", "alice@ex.com", insertions=100, deletions=30),
        ]
        report = analyze_authors(commits)
        alice = report.authors["alice@ex.com"]
        assert alice.net_lines == 70
        assert alice.total_lines_changed == 130

    def test_most_active_by_lines(self):
        commits = make_commit_set()
        report = analyze_authors(commits)
        by_lines = report.most_active_by_lines
        assert len(by_lines) > 0
        assert by_lines[0].total_lines_changed >= by_lines[-1].total_lines_changed
