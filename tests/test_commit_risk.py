"""Tests for commit risk analysis module."""

from gitpulse.commit_risk import analyze_commit_risk, analyze_commit_size
from gitpulse.message_quality import analyze_message
from tests.conftest import make_commit


class TestCommitRisk:
    def test_empty_commit_size(self):
        commit = make_commit("c1", insertions=0, deletions=0, files=[])
        assert commit.files == []  # Verify files is truly empty
        size = analyze_commit_size(commit)
        assert size.files_changed == 0
        assert size.total_lines == 0
        assert size.risk_score == 0

    def test_small_commit_size(self):
        commit = make_commit("c1", insertions=10, deletions=5, files=["a.py"])
        size = analyze_commit_size(commit)
        assert size.files_changed == 1
        assert size.total_lines == 15
        assert size.risk_score == 0

    def test_large_commit_files(self):
        files = [f"f{i}.py" for i in range(15)]
        commit = make_commit("c1", insertions=100, deletions=50, files=files)
        size = analyze_commit_size(commit)
        assert size.files_changed == 15
        assert size.risk_score == 15  # >10 files = 15 risk

    def test_very_large_commit_files(self):
        files = [f"f{i}.py" for i in range(25)]
        commit = make_commit("c1", insertions=100, deletions=50, files=files)
        size = analyze_commit_size(commit)
        assert size.files_changed == 25
        assert size.risk_score == 30  # >20 files = 30 risk

    def test_large_lines_risk(self):
        commit = make_commit("c1", insertions=600, deletions=50, files=["a.py"])
        size = analyze_commit_size(commit)
        assert size.total_lines == 650
        assert size.risk_score >= 10  # >500 lines

    def test_very_large_lines_risk(self):
        commit = make_commit("c1", insertions=800, deletions=300, files=["a.py"])
        size = analyze_commit_size(commit)
        assert size.total_lines == 1100
        assert size.risk_score >= 25  # >1000 lines

    def test_analyze_commit_risk_no_message(self):
        commit = make_commit("c1", insertions=10, deletions=5, message="feat: add feature")
        analysis = analyze_commit_risk(commit)
        assert analysis.risk_score == 0
        assert len(analysis.risk_factors) == 0

    def test_analyze_commit_risk_vague_message(self):
        commit = make_commit("c1", insertions=10, deletions=5, message="fix")
        analysis = analyze_commit_risk(commit)
        assert analysis.risk_score > 0
        assert "Vague commit message" in str(analysis.risk_factors)

    def test_analyze_commit_risk_large(self):
        commit = make_commit(
            "c1",
            insertions=600,
            deletions=200,
            files=[f"f{i}.py" for i in range(15)],
            message="fix",
        )
        analysis = analyze_commit_risk(commit)
        assert analysis.risk_score > 20
        assert len(analysis.risk_factors) >= 2

    def test_risk_score_range(self):
        commits = [
            make_commit("c1", insertions=5, deletions=3, message="feat: nice feature"),
            make_commit(
                "c2",
                insertions=2000,
                deletions=500,
                files=[f"f{i}.py" for i in range(30)],
                message="fix",
            ),
            make_commit("c3", insertions=10, deletions=5, message=""),
            make_commit(
                "c4",
                insertions=100,
                deletions=50,
                files=[f"f{i}.py" for i in range(12)],
                message="wip",
            ),
        ]
        for commit in commits:
            analysis = analyze_commit_risk(commit)
            assert 0 <= analysis.risk_score <= 100

    def test_message_provided_externally(self):
        commit = make_commit("c1", insertions=10, deletions=5, message="feat: nice feature")
        msg_quality = analyze_message("fix")
        analysis = analyze_commit_risk(commit, msg_quality=msg_quality)
        assert analysis.risk_score > 0  # Should catch the "fix" message

    def test_commit_analysis_structure(self):
        commit = make_commit(
            "c1",
            insertions=10,
            deletions=5,
            files=["a.py", "b.py"],
            message="feat: add x",
        )
        analysis = analyze_commit_risk(commit)
        assert analysis.commit.hash == "c1"
        assert analysis.size is not None
        assert analysis.message_quality is not None
        assert analysis.size.files_changed == 2
