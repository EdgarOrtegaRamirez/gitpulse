"""Tests for report generation."""

import json

from gitpulse.authors import analyze_authors
from gitpulse.bus_factor import analyze_bus_factor
from gitpulse.churn import analyze_churn
from gitpulse.coupling import analyze_coupling
from gitpulse.health import analyze_health
from gitpulse.report import (
    FullReport,
    generate_json_report,
    generate_markdown_report,
    generate_text_report,
)
from gitpulse.timeline import analyze_temporal
from tests.conftest import make_commit_set


class TestReport:
    def _make_report(self) -> FullReport:
        commits = make_commit_set()
        return FullReport(
            repo_name="test-repo",
            total_commits=len(commits),
            authors=analyze_authors(commits),
            churn=analyze_churn(commits),
            coupling=analyze_coupling(commits),
            bus_factor=analyze_bus_factor(commits),
            temporal=analyze_temporal(commits),
            health=analyze_health(commits),
        )

    def test_text_report(self):
        report = self._make_report()
        text = generate_text_report(report)
        assert "GitPulse Report" in text
        assert "test-repo" in text
        assert "Repository Health" in text
        assert "Top Contributors" in text

    def test_markdown_report(self):
        report = self._make_report()
        md = generate_markdown_report(report)
        assert "# GitPulse Report" in md
        assert "test-repo" in md
        assert "## Repository Health" in md
        assert "## Top Contributors" in md

    def test_json_report(self):
        report = self._make_report()
        json_str = generate_json_report(report)
        data = json.loads(json_str)
        assert data["repo_name"] == "test-repo"
        assert data["total_commits"] == 10
        assert "health" in data
        assert "authors" in data
        assert "hotspots" in data
        assert "coupling" in data
        assert "bus_factor" in data
        assert "temporal" in data

    def test_json_health_structure(self):
        report = self._make_report()
        data = json.loads(generate_json_report(report))
        health = data["health"]
        assert "overall_score" in health
        assert "grade" in health
        assert "indicators" in health
        assert "recommendations" in health

    def test_json_authors_structure(self):
        report = self._make_report()
        data = json.loads(generate_json_report(report))
        authors = data["authors"]
        assert "total" in authors
        assert "top" in authors
        assert len(authors["top"]) > 0

    def test_json_hotspots(self):
        report = self._make_report()
        data = json.loads(generate_json_report(report))
        assert len(data["hotspots"]) > 0
        for h in data["hotspots"]:
            assert "path" in h
            assert "commits" in h
            assert "score" in h

    def test_json_bus_factor(self):
        report = self._make_report()
        data = json.loads(generate_json_report(report))
        bf = data["bus_factor"]
        assert "factor" in bf
        assert "risk_level" in bf
        assert "coverage" in bf

    def test_json_temporal(self):
        report = self._make_report()
        data = json.loads(generate_json_report(report))
        t = data["temporal"]
        assert "activity_level" in t
        assert "commit_frequency" in t
        assert "peak_hour" in t

    def test_empty_report(self):
        report = FullReport(repo_name="empty", total_commits=0)
        text = generate_text_report(report)
        assert "empty" in text
        md = generate_markdown_report(report)
        assert "empty" in md
        data = json.loads(generate_json_report(report))
        assert data["repo_name"] == "empty"

    def test_text_report_coupling(self):
        report = self._make_report()
        text = generate_text_report(report)
        assert "Change Coupling" in text

    def test_text_report_bus_factor(self):
        report = self._make_report()
        text = generate_text_report(report)
        assert "Bus Factor" in text

    def test_text_report_temporal(self):
        report = self._make_report()
        text = generate_text_report(report)
        assert "Temporal Patterns" in text

    def test_markdown_table_format(self):
        report = self._make_report()
        md = generate_markdown_report(report)
        # Should contain markdown tables
        assert "| " in md

    def test_json_is_valid(self):
        report = self._make_report()
        json_str = generate_json_report(report)
        # Should parse without error
        data = json.loads(json_str)
        assert isinstance(data, dict)
