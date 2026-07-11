"""Temporal analysis of commit patterns.

Analyzes commit timing patterns including time-of-day distribution,
day-of-week patterns, commit velocity, and streak detection.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime, timezone

from gitpulse.git import Commit


@dataclass
class TimeSlot:
    """Commit count for a specific time slot."""

    label: str
    count: int
    percentage: float = 0.0


@dataclass
class TemporalReport:
    """Temporal analysis results."""

    hourly_distribution: list[TimeSlot] = field(default_factory=list)
    weekday_distribution: list[TimeSlot] = field(default_factory=list)
    monthly_distribution: list[TimeSlot] = field(default_factory=list)
    yearly_distribution: list[TimeSlot] = field(default_factory=list)

    commit_frequency: float = 0.0  # commits per day
    peak_hour: str = ""
    peak_weekday: str = ""
    longest_streak_days: int = 0
    current_streak_days: int = 0
    total_days_active: int = 0
    date_range_days: int = 0

    off_hours_percentage: float = 0.0  # commits before 8am or after 8pm
    weekend_percentage: float = 0.0  # commits on Saturday/Sunday

    @property
    def activity_level(self) -> str:
        """Classify activity level based on commit frequency."""
        if self.commit_frequency >= 5:
            return "very active"
        elif self.commit_frequency >= 2:
            return "active"
        elif self.commit_frequency >= 0.5:
            return "moderate"
        elif self.commit_frequency >= 0.1:
            return "low"
        return "inactive"


def analyze_temporal(commits: list[Commit]) -> TemporalReport:
    """Analyze temporal patterns in commit history.

    Args:
        commits: List of commits with timestamp information.

    Returns:
        TemporalReport with timing analysis.
    """
    report = TemporalReport()

    if not commits:
        return report

    # Count by hour, weekday, month, year
    hourly: dict[int, int] = defaultdict(int)
    weekday: dict[int, int] = defaultdict(int)
    monthly: dict[str, int] = defaultdict(int)
    yearly: dict[str, int] = defaultdict(int)

    dates: set[datetime] = set()

    for commit in commits:
        ts = commit.timestamp
        hourly[ts.hour] += 1
        weekday[ts.weekday()] += 1
        monthly[ts.strftime("%Y-%m")] += 1
        yearly[str(ts.year)] += 1
        dates.add(ts.date())  # type: ignore[arg-type]

    # Build time slot distributions
    total = len(commits)
    weekdays = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]

    report.hourly_distribution = [
        TimeSlot(
            label=f"{h:02d}:00",
            count=hourly.get(h, 0),
            percentage=(hourly.get(h, 0) / total * 100) if total > 0 else 0,
        )
        for h in range(24)
    ]

    report.weekday_distribution = [
        TimeSlot(
            label=weekdays[d],
            count=weekday.get(d, 0),
            percentage=(weekday.get(d, 0) / total * 100) if total > 0 else 0,
        )
        for d in range(7)
    ]

    report.monthly_distribution = sorted(
        [
            TimeSlot(
                label=m,
                count=c,
                percentage=(c / total * 100) if total > 0 else 0,
            )
            for m, c in monthly.items()
        ],
        key=lambda x: x.label,
    )

    report.yearly_distribution = sorted(
        [
            TimeSlot(
                label=y,
                count=c,
                percentage=(c / total * 100) if total > 0 else 0,
            )
            for y, c in yearly.items()
        ],
        key=lambda x: x.label,
    )

    # Peak times
    if hourly:
        peak_h = max(hourly.keys(), key=lambda h: hourly.get(h, 0))
        report.peak_hour = f"{peak_h:02d}:00"

    if weekday:
        peak_d = max(weekday.keys(), key=lambda d: weekday.get(d, 0))
        report.peak_weekday = weekdays[peak_d]

    # Commit frequency
    sorted_dates = sorted(dates)
    if len(sorted_dates) >= 2:
        date_range = (sorted_dates[-1] - sorted_dates[0]).days + 1
        report.date_range_days = date_range
        report.commit_frequency = total / date_range
    elif len(sorted_dates) == 1:
        report.commit_frequency = total
        report.date_range_days = 1

    report.total_days_active = len(dates)

    # Off-hours and weekend analysis
    off_hours_count = sum(1 for c in commits if c.timestamp.hour < 8 or c.timestamp.hour >= 20)
    weekend_count = sum(1 for c in commits if c.timestamp.weekday() >= 5)
    report.off_hours_percentage = (off_hours_count / total * 100) if total > 0 else 0.0
    report.weekend_percentage = (weekend_count / total * 100) if total > 0 else 0.0

    # Streak calculation
    if sorted_dates:
        streaks = _compute_streaks(sorted_dates)
        report.longest_streak_days = max(streaks) if streaks else 0
        # Current streak: count from the most recent date backwards
        report.current_streak_days = _current_streak(sorted_dates)

    return report


def _compute_streaks(sorted_dates: list[datetime]) -> list[int]:
    """Compute all commit streaks (consecutive days with commits)."""
    if not sorted_dates:
        return []

    streaks: list[int] = []
    current_streak = 1

    for i in range(1, len(sorted_dates)):
        diff = (sorted_dates[i] - sorted_dates[i - 1]).days
        if diff == 1:
            current_streak += 1
        elif diff > 1:
            streaks.append(current_streak)
            current_streak = 1

    streaks.append(current_streak)
    return streaks


def _current_streak(sorted_dates: list[datetime]) -> int:
    """Compute the current streak (from the most recent date)."""
    if not sorted_dates:
        return 0

    today = datetime.now().date()
    # Handle timezone-aware dates
    if hasattr(sorted_dates[-1], "tzinfo") and sorted_dates[-1].tzinfo:
        today = datetime.now(timezone.utc).date()
    streak = 1

    # Start from the most recent date
    last_date = sorted_dates[-1]

    # Check if the streak is still active (within 1 day of today)
    if (today - last_date).days > 1:
        return 0

    for i in range(len(sorted_dates) - 2, -1, -1):
        diff = (sorted_dates[i + 1] - sorted_dates[i]).days
        if diff == 1:
            streak += 1
        else:
            break

    return streak


def get_commit_heatmap(
    commits: list[Commit],
) -> dict[str, dict[int, int]]:
    """Generate a commit heatmap (weekday x hour).

    Returns a dictionary mapping weekday names to hour counts.
    """
    weekdays = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
    heatmap: dict[str, dict[int, int]] = {d: {} for d in weekdays}

    for commit in commits:
        day = weekdays[commit.timestamp.weekday()]
        hour = commit.timestamp.hour
        heatmap[day][hour] = heatmap[day].get(hour, 0) + 1

    return heatmap
