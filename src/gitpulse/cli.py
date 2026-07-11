"""GitPulse CLI — Git Repository Analytics & Intelligence.

Provides commands for analyzing git repositories including author statistics,
file churn, change coupling, bus factor, temporal patterns, health metrics,
and commit message quality.
"""

from __future__ import annotations

from pathlib import Path

import click
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from gitpulse import __version__
from gitpulse.authors import analyze_authors
from gitpulse.bus_factor import analyze_bus_factor
from gitpulse.churn import analyze_churn
from gitpulse.coupling import analyze_coupling
from gitpulse.git import get_commits, get_repo_info
from gitpulse.health import analyze_health
from gitpulse.message_quality import analyze_message
from gitpulse.report import (
    FullReport,
    generate_json_report,
    generate_markdown_report,
    generate_text_report,
)
from gitpulse.timeline import analyze_temporal

console = Console()


def _get_commits(path: str, max_count: int | None = None) -> list:
    """Helper to get commits from a path."""
    return get_commits(path, max_count=max_count)


@click.group()
@click.version_option(__version__, prog_name="gitpulse")
@click.option("--repo", "-r", default=".", help="Path to git repository")
@click.pass_context
def cli(ctx: click.Context, repo: str) -> None:
    """GitPulse: Git Repository Analytics & Intelligence."""
    ctx.ensure_object(dict)
    ctx.obj["repo"] = str(Path(repo).resolve())


@cli.command()
@click.option("--max-count", "-n", default=None, type=int, help="Limit commit count")
@click.pass_context
def summary(ctx: click.Context, max_count: int | None) -> None:
    """Show repository summary with health score."""
    repo = ctx.obj["repo"]
    info = get_repo_info(repo)
    commits = _get_commits(repo, max_count)

    console.print(
        Panel(
            f"[bold]{info.name}[/bold]\n"
            f"Branch: {info.default_branch}\n"
            f"Commits: {info.total_commits}\n"
            f"First commit: {info.first_commit_date}\n"
            f"Last commit: {info.last_commit_date}",
            title="Repository Info",
        )
    )

    if commits:
        health = analyze_health(commits)
        if health.overall_score >= 70:
            color = "green"
        elif health.overall_score >= 50:
            color = "yellow"
        else:
            color = "red"
        console.print(
            f"\n[bold {color}]Health Score: "
            f"{health.overall_score:.1f}/100 ({health.grade})[/bold {color}]"
        )
        for ind in health.indicators:
            console.print(f"  {ind.name}: {ind.score:.0f}/100")
        console.print("\n[bold]Recommendations:[/bold]")
        for rec in health.recommendations:
            console.print(f"  • {rec}")


@cli.command()
@click.option("--max-count", "-n", default=None, type=int, help="Limit commit count")
@click.option("--top", "-t", default=15, type=int, help="Number of authors to show")
@click.pass_context
def authors(ctx: click.Context, max_count: int | None, top: int) -> None:
    """Show contributor statistics."""
    commits = _get_commits(ctx.obj["repo"], max_count)
    report = analyze_authors(commits)

    table = Table(title="Contributors")
    table.add_column("Author", style="cyan")
    table.add_column("Commits", justify="right", style="green")
    table.add_column("+Lines", justify="right")
    table.add_column("-Lines", justify="right")
    table.add_column("Files", justify="right")
    table.add_column("Avg Files/Commit", justify="right")

    for author in report.top_authors[:top]:
        table.add_row(
            author.name,
            str(author.total_commits),
            f"+{author.total_insertions}",
            f"-{author.total_deletions}",
            str(len(author.files_touched)),
            f"{author.avg_files_per_commit:.1f}",
        )

    console.print(table)
    console.print(f"\nTotal: {len(report.authors)} contributors, {report.total_commits} commits")


@cli.command()
@click.option("--max-count", "-n", default=None, type=int, help="Limit commit count")
@click.option("--top", "-t", default=15, type=int, help="Number of files to show")
@click.pass_context
def churn(ctx: click.Context, max_count: int | None, top: int) -> None:
    """Show file churn analysis and hotspots."""
    commits = _get_commits(ctx.obj["repo"], max_count)
    report = analyze_churn(commits)

    table = Table(title="File Hotspots (by activity score)")
    table.add_column("#", justify="right", style="dim")
    table.add_column("File", style="cyan", max_width=50)
    table.add_column("Commits", justify="right", style="green")
    table.add_column("Changes", justify="right")
    table.add_column("Score", justify="right", style="yellow")
    table.add_column("Authors", justify="right")

    for i, fc in enumerate(report.hotspots[:top], 1):
        table.add_row(
            str(i),
            fc.path,
            str(fc.commit_count),
            str(fc.total_changes),
            f"{fc.hotspot_score:.2f}",
            str(len(fc.authors)),
        )

    console.print(table)

    # Extension breakdown
    exts = report.get_extensions()
    if exts:
        console.print("\n[bold]Changes by file type:[/bold]")
        for ext, count in list(exts.items())[:10]:
            console.print(f"  {ext}: {count}")


@cli.command()
@click.option("--max-count", "-n", default=None, type=int, help="Limit commit count")
@click.option("--min-co-changes", default=3, type=int, help="Minimum co-changes to report")
@click.option("--top", "-t", default=15, type=int, help="Number of pairs to show")
@click.pass_context
def coupling(ctx: click.Context, max_count: int | None, min_co_changes: int, top: int) -> None:
    """Detect files that change together (change coupling)."""
    commits = _get_commits(ctx.obj["repo"], max_count)
    report = analyze_coupling(commits, min_co_changes=min_co_changes)

    table = Table(title="Change Coupling (files that change together)")
    table.add_column("File A", style="cyan", max_width=40)
    table.add_column("File B", style="cyan", max_width=40)
    table.add_column("Jaccard", justify="right", style="yellow")
    table.add_column("Co-changes", justify="right", style="green")
    table.add_column("Strength", style="bold")

    for pair in report.top_couplings[:top]:
        style = {"strong": "red", "moderate": "yellow", "weak": "dim"}.get(pair.strength, "")
        table.add_row(
            pair.file_a,
            pair.file_b,
            f"{pair.jaccard_similarity:.3f}",
            str(pair.co_change_count),
            f"[{style}]{pair.strength}[/{style}]",
        )

    console.print(table)
    console.print(
        f"\nTotal coupled pairs: {len(report.pairs)} "
        f"(strong: {len(report.strong_couplings)}, "
        f"moderate: {len(report.moderate_couplings)})"
    )


@cli.command()
@click.option("--max-count", "-n", default=None, type=int, help="Limit commit count")
@click.pass_context
def bus_factor(ctx: click.Context, max_count: int | None) -> None:
    """Calculate bus factor (knowledge concentration risk)."""
    commits = _get_commits(ctx.obj["repo"], max_count)
    report = analyze_bus_factor(commits)
    bf = report.overall

    color = {
        "critical": "red",
        "high": "red",
        "moderate": "yellow",
        "low": "green",
        "very low": "green",
    }
    risk_color = color.get(bf.risk_level, "white")

    console.print(
        Panel(
            f"[bold]Bus Factor: {bf.bus_factor}[/bold]\n"
            f"Risk Level: [{risk_color}]{bf.risk_level.upper()}[/{risk_color}]\n"
            f"Coverage: {bf.coverage_percentage:.1f}% of {bf.file_count} files",
            title="Bus Factor Analysis",
        )
    )

    if bf.authors:
        console.print("\n[bold]Key Contributors (by files owned):[/bold]")
        for ak in bf.authors[:10]:
            console.print(f"  {ak.name:<30s} {ak.files_owned:>5d} files ({ak.ownership_ratio:.1%})")

    if bf.uncovered_files:
        console.print(
            f"\n[dim]...and {len(bf.uncovered_files)} files without clear ownership[/dim]"
        )


@cli.command()
@click.option("--max-count", "-n", default=None, type=int, help="Limit commit count")
@click.pass_context
def timeline(ctx: click.Context, max_count: int | None) -> None:
    """Show temporal commit patterns."""
    commits = _get_commits(ctx.obj["repo"], max_count)
    report = analyze_temporal(commits)

    console.print(
        Panel(
            f"Activity Level: [bold]{report.activity_level}[/bold]\n"
            f"Frequency: {report.commit_frequency:.2f} commits/day\n"
            f"Peak Hour: {report.peak_hour}\n"
            f"Peak Day: {report.peak_weekday}\n"
            f"Longest Streak: {report.longest_streak_days} days\n"
            f"Current Streak: {report.current_streak_days} days\n"
            f"Days Active: {report.total_days_active}/{report.date_range_days}\n"
            f"Off-Hours: {report.off_hours_percentage:.1f}%\n"
            f"Weekend: {report.weekend_percentage:.1f}%",
            title="Temporal Patterns",
        )
    )

    # Show weekday distribution
    if report.weekday_distribution:
        console.print("\n[bold]Commits by Day of Week:[/bold]")
        max_count_weekday = max(s.count for s in report.weekday_distribution) or 1
        for slot in report.weekday_distribution:
            bar_len = int(slot.count / max_count_weekday * 30)
            bar = "█" * bar_len
            console.print(f"  {slot.label:<10s} {bar} {slot.count}")


@cli.command()
@click.option("--max-count", "-n", default=None, type=int, help="Limit commit count")
@click.option(
    "--format",
    "-f",
    "fmt",
    type=click.Choice(["text", "json", "markdown"]),
    default="text",
    help="Output format",
)
@click.option("--output", "-o", type=click.Path(), help="Output file (default: stdout)")
@click.pass_context
def report(ctx: click.Context, max_count: int | None, fmt: str, output: str | None) -> None:
    """Generate full analysis report."""
    repo = ctx.obj["repo"]
    commits = _get_commits(repo, max_count)

    console.print("[dim]Analyzing repository...[/dim]")

    full_report = FullReport(
        repo_name=Path(repo).name,
        total_commits=len(commits),
        authors=analyze_authors(commits),
        churn=analyze_churn(commits),
        coupling=analyze_coupling(commits),
        bus_factor=analyze_bus_factor(commits),
        temporal=analyze_temporal(commits),
        health=analyze_health(commits),
    )

    if fmt == "json":
        content = generate_json_report(full_report)
    elif fmt == "markdown":
        content = generate_markdown_report(full_report)
    else:
        content = generate_text_report(full_report)

    if output:
        Path(output).write_text(content)
        console.print(f"[green]Report written to {output}[/green]")
    else:
        console.print(content)


@cli.command()
@click.option("--max-count", "-n", default=50, type=int, help="Limit commit count")
@click.pass_context
def heatmap(ctx: click.Context, max_count: int) -> None:
    """Show commit heatmap (weekday x hour)."""
    from gitpulse.timeline import get_commit_heatmap

    commits = _get_commits(ctx.obj["repo"], max_count)
    hm = get_commit_heatmap(commits)

    if not commits:
        console.print("[yellow]No commits found.[/yellow]")
        return

    # Find max for scaling
    max_val = max(
        (v for day_data in hm.values() for v in day_data.values()),
        default=1,
    )
    if max_val == 0:
        max_val = 1

    blocks = " ░▒▓█"

    console.print("[bold]Commit Heatmap (weekday × hour):[/bold]\n")

    # Header
    console.print("       ", end="")
    for h in range(24):
        console.print(f"{h:>3d}", end="")
    console.print()

    for day in ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]:
        console.print(f"  {day} ", end="")
        for h in range(24):
            val = hm.get(day, {}).get(h, 0)
            idx = min(int(val / max_val * (len(blocks) - 1)), len(blocks) - 1)
            console.print(f"  {blocks[idx]}", end="")
        console.print()

    console.print(f"\n  [dim]Scale: ░=low ... █=high (max={max_val})[/dim]")


@cli.command()
@click.option("--max-count", "-n", default=50, type=int, help="Limit commit count")
@click.option("--top", "-t", default=10, type=int, help="Number of commits to show")
@click.option("--min-score", default=0, type=int, help="Minimum quality score to highlight")
@click.pass_context
def check(ctx: click.Context, max_count: int, top: int, min_score: int) -> None:
    """Analyze commit message quality for recent commits."""
    commits = _get_commits(ctx.obj["repo"], max_count)
    if not commits:
        console.print("[yellow]No commits found.[/yellow]")
        return

    console.print(f"[dim]Analyzing {len(commits)} commits...[/dim]\n")
    table = Table(title="Commit Message Quality Check")
    table.add_column("Hash", style="dim", no_wrap=True, max_width=10)
    table.add_column("Author", style="cyan", no_wrap=True, max_width=16)
    table.add_column("Score", justify="right")
    table.add_column("Subject", max_width=50)
    table.add_column("Issues")

    at_risk = 0
    for commit in commits[:top]:
        parts = commit.message.split("\n", 1)
        result = analyze_message(parts[0], parts[1] if len(parts) > 1 else "")

        if result.score >= 80:
            score_str = f"[green]{result.score}[/green]"
        elif result.score >= 50:
            score_str = f"[yellow]{result.score}[/yellow]"
        else:
            score_str = f"[red]{result.score}[/red]"
            at_risk += 1

        issues = result.issues[:3]
        issue_str = "; ".join(issues) if issues else "[dim]ok[/dim]"
        subject = parts[0]
        display_subject = subject[:47] + "..." if len(subject) > 50 else subject
        table.add_row(
            commit.hash[:8],
            commit.author_name[:15],
            score_str,
            display_subject,
            issue_str,
        )

    console.print(table)

    all_scores: list[int] = []
    for commit in commits:
        parts = commit.message.split("\n", 1)
        r = analyze_message(parts[0], parts[1] if len(parts) > 1 else "")
        all_scores.append(r.score)

    avg = sum(all_scores) / len(all_scores) if all_scores else 0
    conventional_count = sum(1 for c in commits
                             for p in [c.message.split("\n", 1)]
                             for r in [analyze_message(p[0], p[1] if len(p) > 1 else "")]
                             if r.is_conventional)
    vague_count = sum(1 for c in commits
                      for p in [c.message.split("\n", 1)]
                      for r in [analyze_message(p[0], p[1] if len(p) > 1 else "")]
                      if r.is_vague)

    console.print(
        f"\n[bold]Summary:[/bold] "
        f"Avg score [bold]{avg:.0f}[/bold]/100, "
        f"{conventional_count}/{len(commits)} conventional, "
        f"{vague_count} vague"
    )
    if at_risk > 0:
        console.print(f"\n[yellow]{at_risk} commits need attention (score < 50)[/yellow]")


def main() -> None:
    """Entry point for the CLI."""
    cli(obj={})


if __name__ == "__main__":
    main()
