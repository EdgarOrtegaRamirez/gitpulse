"""Tests for health metrics."""

from gitpulse.health import analyze_health
from tests.conftest import make_commit, make_commit_set


class TestHealth:
    def test_empty_commits(self):
        report = analyze_health([])
        assert report.overall_score == 0.0
        assert len(report.recommendations) > 0

    def test_healthy_repo(self):
        commits = make_commit_set()
        report = analyze_health(commits)
        assert 0 <= report.overall_score <= 100
        assert report.grade in ("A+", "A", "B", "C", "D", "F")

    def test_indicators_present(self):
        commits = make_commit_set()
        report = analyze_health(commits)
        assert (
            len(report.indicators) >= 6
        )  # At least 6 indicators (regularity, messages, diversity, expertise, sizes, recency)  # noqa: E501

    def test_indicator_scores(self):
        commits = make_commit_set()
        report = analyze_health(commits)
        for ind in report.indicators:
            assert 0 <= ind.score <= 100

    def test_recommendations_generated(self):
        commits = make_commit_set()
        report = analyze_health(commits)
        assert isinstance(report.recommendations, list)
        assert len(report.recommendations) > 0

    def test_commit_regularity(self):
        commits = make_commit_set()
        report = analyze_health(commits)
        names = [ind.name for ind in report.indicators]
        assert "Commit Regularity" in names

    def test_commit_message_quality(self):
        commits = make_commit_set()
        report = analyze_health(commits)
        names = [ind.name for ind in report.indicators]
        assert "Commit Message Quality" in names

    def test_contributor_diversity(self):
        commits = make_commit_set()
        report = analyze_health(commits)
        names = [ind.name for ind in report.indicators]
        assert "Contributor Diversity" in names

    def test_change_sizes(self):
        commits = make_commit_set()
        report = analyze_health(commits)
        names = [ind.name for ind in report.indicators]
        assert "Change Sizes" in names

    def test_recency(self):
        commits = make_commit_set()
        report = analyze_health(commits)
        names = [ind.name for ind in report.indicators]
        assert "Recency" in names

    def test_file_organization(self):
        commits = make_commit_set()
        report = analyze_health(commits, file_list=["src/main.py", "README.md", ".gitignore"])
        names = [ind.name for ind in report.indicators]
        assert "File Organization" in names

    def test_file_organization_checks(self):
        commits = make_commit_set()
        # With all project files
        report = analyze_health(
            commits,
            file_list=[
                "README.md",
                "LICENSE",
                ".gitignore",
                "tests/test_main.py",
                ".github/workflows/ci.yml",
            ],
        )
        org = next(i for i in report.indicators if i.name == "File Organization")
        assert org.score == 100.0

    def test_file_organization_missing(self):
        commits = make_commit_set()
        # Without any project files
        report = analyze_health(commits, file_list=["src/main.py"])
        org = next(i for i in report.indicators if i.name == "File Organization")
        assert org.score < 100.0

    def test_grade_mapping(self):
        commits = make_commit_set()
        report = analyze_health(commits)
        # Just verify grade is set and valid
        assert report.grade

    def test_weighted_score(self):
        commits = make_commit_set()
        report = analyze_health(commits)
        # Overall should be between min and max indicator scores
        scores = [ind.score for ind in report.indicators]
        assert min(scores) <= report.overall_score <= max(scores)

    def test_single_commit(self):
        commits = [make_commit("c1", days_ago=0)]
        report = analyze_health(commits)
        assert 0 <= report.overall_score <= 100

    def test_many_commits(self):
        commits = [make_commit(f"c{i}", days_ago=i, files=[f"file{i}.py"]) for i in range(100)]
        report = analyze_health(commits)
        assert report.overall_score > 0
