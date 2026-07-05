"""Tests for file churn analysis module."""

from gitpulse.churn import analyze_churn, get_churn_timeline
from tests.conftest import make_commit, make_commit_set


class TestChurn:
    def test_empty_commits(self):
        report = analyze_churn([])
        assert len(report.files) == 0

    def test_single_file_tracked(self):
        commits = [
            make_commit("c1", files=["a.py"], insertions=10),
            make_commit("c2", files=["a.py"], insertions=20),
        ]
        report = analyze_churn(commits)
        assert "a.py" in report.files
        assert report.files["a.py"].commit_count == 2

    def test_multiple_files(self):
        commits = make_commit_set()
        report = analyze_churn(commits)
        assert len(report.files) > 3
        assert "src/main.py" in report.files

    def test_hotspots_sorted(self):
        commits = make_commit_set()
        report = analyze_churn(commits)
        hotspots = report.hotspots
        assert len(hotspots) > 0
        for i in range(len(hotspots) - 1):
            assert hotspots[i].hotspot_score >= hotspots[i + 1].hotspot_score

    def test_most_changed(self):
        commits = make_commit_set()
        report = analyze_churn(commits)
        most = report.most_changed
        # src/main.py appears in most commits
        assert most[0].path == "src/main.py"
        assert most[0].commit_count >= 5

    def test_extensions(self):
        commits = make_commit_set()
        report = analyze_churn(commits)
        exts = report.get_extensions()
        assert ".py" in exts
        assert ".md" in exts

    def test_directories(self):
        commits = make_commit_set()
        report = analyze_churn(commits)
        dirs = report.get_directories(depth=1)
        assert "src" in dirs
        assert "tests" in dirs
        assert "docs" in dirs

    def test_turnover_ratio(self):
        commits = [
            make_commit("c1", files=["a.py"], insertions=100, deletions=0),
            make_commit("c2", files=["a.py"], insertions=10, deletions=90),
        ]
        report = analyze_churn(commits)
        fc = report.files["a.py"]
        # High turnover: lots of deletions relative to insertions
        assert fc.turnover_ratio > 0.4

    def test_churn_rate(self):
        commits = [
            make_commit("c1", files=["a.py"], insertions=50, deletions=50),
        ]
        report = analyze_churn(commits)
        fc = report.files["a.py"]
        assert fc.churn_rate == 100.0  # 100 lines / 1 commit

    def test_authors_per_file(self):
        commits = make_commit_set()
        report = analyze_churn(commits)
        fc = report.files["src/main.py"]
        assert len(fc.authors) >= 2  # Multiple authors touch main.py

    def test_churn_timeline_monthly(self):
        commits = make_commit_set()
        timeline = get_churn_timeline(commits, interval="month")
        assert len(timeline) > 0
        for period, files in timeline.items():
            assert isinstance(files, dict)

    def test_churn_timeline_weekly(self):
        commits = make_commit_set()
        timeline = get_churn_timeline(commits, interval="week")
        assert len(timeline) > 0

    def test_least_changed(self):
        commits = make_commit_set()
        report = analyze_churn(commits)
        least = report.least_changed
        assert len(least) > 0
        assert least[0].commit_count <= least[-1].commit_count
