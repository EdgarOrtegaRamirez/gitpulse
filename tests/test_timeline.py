"""Tests for temporal analysis."""

from gitpulse.timeline import analyze_temporal, get_commit_heatmap
from tests.conftest import make_commit, make_commit_set


class TestTemporal:
    def test_empty_commits(self):
        report = analyze_temporal([])
        assert report.commit_frequency == 0.0
        assert report.peak_hour == ""

    def test_single_commit(self):
        commits = [make_commit("c1")]
        report = analyze_temporal(commits)
        assert report.total_days_active == 1
        assert report.date_range_days == 1

    def test_multiple_commits(self):
        commits = make_commit_set()
        report = analyze_temporal(commits)
        assert report.total_days_active > 0
        assert report.commit_frequency > 0

    def test_hourly_distribution(self):
        commits = make_commit_set()
        report = analyze_temporal(commits)
        assert len(report.hourly_distribution) == 24
        total = sum(s.count for s in report.hourly_distribution)
        assert total == len(commits)

    def test_weekday_distribution(self):
        commits = make_commit_set()
        report = analyze_temporal(commits)
        assert len(report.weekday_distribution) == 7
        total = sum(s.count for s in report.weekday_distribution)
        assert total == len(commits)

    def test_monthly_distribution(self):
        commits = make_commit_set()
        report = analyze_temporal(commits)
        assert len(report.monthly_distribution) > 0
        total = sum(s.count for s in report.monthly_distribution)
        assert total == len(commits)

    def test_yearly_distribution(self):
        commits = make_commit_set()
        report = analyze_temporal(commits)
        assert len(report.yearly_distribution) > 0

    def test_peak_hour(self):
        # Create commits all at a specific hour
        commits = [
            make_commit("c1", days_ago=0),
            make_commit("c2", days_ago=1),
            make_commit("c3", days_ago=2),
        ]
        report = analyze_temporal(commits)
        assert report.peak_hour  # Should have a peak hour

    def test_peak_weekday(self):
        commits = make_commit_set()
        report = analyze_temporal(commits)
        assert report.peak_weekday
        assert report.peak_weekday in [
            "Monday",
            "Tuesday",
            "Wednesday",
            "Thursday",
            "Friday",
            "Saturday",
            "Sunday",
        ]

    def test_streak_calculation(self):
        commits = [
            make_commit("c1", days_ago=0),
            make_commit("c2", days_ago=1),
            make_commit("c3", days_ago=2),
        ]
        report = analyze_temporal(commits)
        assert report.longest_streak_days >= 3

    def test_activity_level(self):
        commits = make_commit_set()
        report = analyze_temporal(commits)
        assert report.activity_level in ["very active", "active", "moderate", "low", "inactive"]

    def test_commit_frequency(self):
        commits = make_commit_set()
        report = analyze_temporal(commits)
        assert report.commit_frequency > 0

    def test_heatmap(self):
        commits = make_commit_set()
        hm = get_commit_heatmap(commits)
        assert len(hm) == 7  # 7 days
        for day, hours in hm.items():
            assert len(hours) <= 24

    def test_percentage_calculated(self):
        commits = make_commit_set()
        report = analyze_temporal(commits)
        total_pct = sum(s.percentage for s in report.hourly_distribution)
        assert abs(total_pct - 100.0) < 0.1

    def test_commits_per_day(self):
        # 10 commits over 30 days = ~0.33/day
        commits = make_commit_set()
        report = analyze_temporal(commits)
        assert 0.01 < report.commit_frequency < 10.0

    def test_current_streak_from_today(self):
        commits = [
            make_commit("c1", days_ago=0),
            make_commit("c2", days_ago=1),
        ]
        report = analyze_temporal(commits)
        assert report.current_streak_days >= 2

    def test_off_hours_percentage(self):
        # Create commits at hour 3 (off-hours: before 8am)
        from datetime import datetime, timezone

        commits = [
            make_commit("c1", days_ago=0),
        ]
        # Override timestamp to be at 3am
        commits[0].timestamp = datetime.now(timezone.utc).replace(
            hour=3, minute=0, second=0, microsecond=0
        )
        report = analyze_temporal(commits)
        assert report.off_hours_percentage > 0

    def test_weekend_percentage(self):
        report = analyze_temporal(make_commit_set())
        assert 0 <= report.weekend_percentage <= 100

    def test_off_hours_range(self):
        report = analyze_temporal(make_commit_set())
        assert 0 <= report.off_hours_percentage <= 100

    def test_empty_off_hours(self):
        report = analyze_temporal([])
        assert report.off_hours_percentage == 0.0
        assert report.weekend_percentage == 0.0
