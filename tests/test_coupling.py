"""Tests for change coupling detection."""

from gitpulse.coupling import analyze_coupling, get_coupling_graph
from tests.conftest import make_commit


class TestCoupling:
    def test_empty_commits(self):
        report = analyze_coupling([])
        assert len(report.pairs) == 0

    def test_no_coupling_single_file(self):
        commits = [
            make_commit("c1", files=["a.py"]),
            make_commit("c2", files=["b.py"]),
            make_commit("c3", files=["c.py"]),
        ]
        report = analyze_coupling(commits, min_co_changes=2)
        # No file co-changes
        assert len(report.pairs) == 0

    def test_detects_coupling(self):
        # Files a.py and b.py always change together
        commits = [
            make_commit("c1", files=["a.py", "b.py"]),
            make_commit("c2", files=["a.py", "b.py"]),
            make_commit("c3", files=["a.py", "b.py"]),
            make_commit("c4", files=["a.py", "b.py"]),
            make_commit("c5", files=["a.py", "b.py"]),
        ]
        report = analyze_coupling(commits, min_co_changes=2)
        assert len(report.pairs) == 1
        pair = report.pairs[0]
        assert {pair.file_a, pair.file_b} == {"a.py", "b.py"}
        assert pair.jaccard_similarity == 1.0
        assert pair.strength == "strong"

    def test_partial_coupling(self):
        commits = [
            make_commit("c1", files=["a.py", "b.py"]),
            make_commit("c2", files=["a.py", "b.py"]),
            make_commit("c3", files=["a.py", "c.py"]),
            make_commit("c4", files=["a.py", "c.py"]),
            make_commit("c5", files=["a.py"]),
        ]
        report = analyze_coupling(commits, min_co_changes=2)
        assert len(report.pairs) >= 1
        # a.py and b.py co-change 2/5 times
        # a.py and c.py co-change 2/4 times
        for pair in report.pairs:
            assert pair.jaccard_similarity > 0

    def test_strong_couplings(self):
        commits = [
            make_commit("c1", files=["a.py", "b.py"]),
            make_commit("c2", files=["a.py", "b.py"]),
            make_commit("c3", files=["a.py", "b.py"]),
        ]
        report = analyze_coupling(commits, min_co_changes=2)
        assert len(report.strong_couplings) == 1

    def test_top_couplings_sorted(self):
        commits = [
            make_commit("c1", files=["a.py", "b.py", "c.py"]),
            make_commit("c2", files=["a.py", "b.py"]),
            make_commit("c3", files=["a.py", "c.py"]),
        ]
        report = analyze_coupling(commits, min_co_changes=1)
        top = report.top_couplings
        assert len(top) > 0
        for i in range(len(top) - 1):
            assert top[i].jaccard_similarity >= top[i + 1].jaccard_similarity

    def test_co_change_count(self):
        commits = [
            make_commit("c1", files=["a.py", "b.py"]),
            make_commit("c2", files=["a.py", "b.py"]),
            make_commit("c3", files=["a.py", "b.py"]),
        ]
        report = analyze_coupling(commits, min_co_changes=2)
        pair = report.pairs[0]
        assert pair.co_change_count == 3

    def test_strength_classification(self):
        commits = [
            make_commit("c1", files=["a.py", "b.py"]),
            make_commit("c2", files=["a.py", "b.py"]),
            make_commit("c3", files=["a.py", "b.py"]),
            make_commit("c4", files=["a.py"]),
            make_commit("c5", files=["b.py"]),
        ]
        report = analyze_coupling(commits, min_co_changes=2)
        # 3 co-changes out of 5 total commits
        # Jaccard = 3/(3+1+1) = 0.6 => moderate
        pair = report.pairs[0]
        assert pair.strength == "moderate"

    def test_coupling_graph(self):
        commits = [
            make_commit("c1", files=["a.py", "b.py"]),
            make_commit("c2", files=["a.py", "b.py"]),
            make_commit("c3", files=["a.py", "b.py"]),
        ]
        report = analyze_coupling(commits, min_co_changes=2)
        graph = get_coupling_graph(report, min_strength="strong")
        assert "a.py" in graph
        assert "b.py" in graph
        assert "b.py" in graph["a.py"]
        assert "a.py" in graph["b.py"]

    def test_moderate_couplings(self):
        commits = [
            make_commit("c1", files=["a.py", "b.py"]),
            make_commit("c2", files=["a.py", "b.py"]),
            make_commit("c3", files=["a.py"]),
            make_commit("c4", files=["b.py"]),
        ]
        report = analyze_coupling(commits, min_co_changes=2)
        # Jaccard = 2/4 = 0.5 => moderate
        assert len(report.moderate_couplings) == 1

    def test_most_connected_files(self):
        commits = [
            make_commit("c1", files=["a.py", "b.py"]),
            make_commit("c2", files=["a.py", "b.py"]),
            make_commit("c3", files=["a.py", "c.py"]),
            make_commit("c4", files=["a.py", "b.py"]),
            make_commit("c5", files=["a.py", "c.py"]),
        ]
        report = analyze_coupling(commits, min_co_changes=2)
        connected = report.most_connected_files
        # a.py is connected to b, c
        assert len(connected) > 0
        # a.py should be the most connected
        file_names = [f for f, _ in connected]
        assert "a.py" in file_names
