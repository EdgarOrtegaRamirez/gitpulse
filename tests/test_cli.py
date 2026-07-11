"""Tests for CLI commands."""

from click.testing import CliRunner

from gitpulse.cli import cli


class TestCLI:
    def test_version(self):
        runner = CliRunner()
        result = runner.invoke(cli, ["--version"])
        assert result.exit_code == 0
        assert "0.1.0" in result.output

    def test_help(self):
        runner = CliRunner()
        result = runner.invoke(cli, ["--help"])
        assert result.exit_code == 0
        assert "GitPulse" in result.output

    def test_summary_command(self):
        runner = CliRunner()
        result = runner.invoke(cli, ["-r", ".", "summary"])
        assert result.exit_code == 0

    def test_authors_command(self):
        runner = CliRunner()
        result = runner.invoke(cli, ["-r", ".", "authors"])
        assert result.exit_code == 0

    def test_churn_command(self):
        runner = CliRunner()
        result = runner.invoke(cli, ["-r", ".", "churn"])
        assert result.exit_code == 0

    def test_coupling_command(self):
        runner = CliRunner()
        result = runner.invoke(cli, ["-r", ".", "coupling"])
        assert result.exit_code == 0

    def test_bus_factor_command(self):
        runner = CliRunner()
        result = runner.invoke(cli, ["-r", ".", "bus-factor"])
        assert result.exit_code == 0

    def test_timeline_command(self):
        runner = CliRunner()
        result = runner.invoke(cli, ["-r", ".", "timeline"])
        assert result.exit_code == 0

    def test_heatmap_command(self):
        runner = CliRunner()
        result = runner.invoke(cli, ["-r", ".", "heatmap"])
        assert result.exit_code == 0

    def test_report_text(self):
        runner = CliRunner()
        result = runner.invoke(cli, ["-r", ".", "report", "-f", "text"])
        assert result.exit_code == 0
        assert "GitPulse Report" in result.output

    def test_report_json(self):
        runner = CliRunner()
        result = runner.invoke(cli, ["-r", ".", "report", "-f", "json"])
        assert result.exit_code == 0
        assert "repo_name" in result.output

    def test_report_markdown(self):
        runner = CliRunner()
        result = runner.invoke(cli, ["-r", ".", "report", "-f", "markdown"])
        assert result.exit_code == 0
        assert "# GitPulse Report" in result.output

    def test_report_to_file(self, tmp_path):
        output_file = tmp_path / "report.txt"
        runner = CliRunner()
        result = runner.invoke(cli, ["-r", ".", "report", "-o", str(output_file)])
        assert result.exit_code == 0
        assert output_file.exists()
        content = output_file.read_text()
        assert "GitPulse Report" in content

    def test_max_count_option(self):
        runner = CliRunner()
        result = runner.invoke(cli, ["-r", ".", "authors", "-n", "5"])
        assert result.exit_code == 0

    def test_repo_option(self):
        runner = CliRunner()
        result = runner.invoke(cli, ["--repo", ".", "summary"])
        assert result.exit_code == 0

    def test_subcommand_help(self):
        runner = CliRunner()
        for cmd in [
            "summary",
            "authors",
            "churn",
            "coupling",
            "bus-factor",
            "timeline",
            "heatmap",
            "report",
            "check",
        ]:
            result = runner.invoke(cli, [cmd, "--help"])
            assert result.exit_code == 0
