"""Tests for commit message quality analysis."""

from gitpulse.message_quality import (
    CONVENTIONAL_TYPES,
    analyze_message,
)


class TestMessageQuality:
    def test_empty_subject(self):
        result = analyze_message("")
        assert result.score == 0
        assert "Empty commit subject" in result.issues
        assert not result.length_ok

    def test_perfect_conventional(self):
        result = analyze_message("feat: add user authentication")
        assert result.score >= 80
        assert result.is_conventional
        assert not result.is_vague
        assert result.length_ok

    def test_conventional_with_scope(self):
        result = analyze_message("feat(auth): implement OAuth2 flow")
        assert result.score >= 85
        assert result.is_conventional
        assert result.has_scope

    def test_vague_message(self):
        result = analyze_message("fix")
        assert result.score < 60
        assert result.is_vague
        assert "Vague commit message" in str(result.issues)

    def test_too_short(self):
        result = analyze_message("hi")
        assert not result.length_ok
        assert "too short" in str(result.issues)

    def test_too_long(self):
        result = analyze_message("x" * 81)
        assert not result.length_ok
        assert "too long" in str(result.issues)

    def test_ends_with_period(self):
        result = analyze_message("feat: add feature.")
        assert "period" in str(result.issues).lower()

    def test_all_caps(self):
        result = analyze_message("THIS IS A VERY LOUD COMMIT MESSAGE")
        assert result.score < 90
        assert "ALL CAPS" in str(result.issues)

    def test_has_body_bonus(self):
        result = analyze_message("feat: add feature", "This is a detailed body")
        assert result.has_body
        assert result.score > 90

    def test_non_conventional_format(self):
        result = analyze_message("added new feature")
        assert not result.is_conventional
        assert "conventional commit format" in str(result.issues).lower()

    def test_repetitive_characters(self):
        result = analyze_message("feat: aaaaaaaa")
        assert "repetitive" in str(result.issues).lower()

    def test_unconventional_type(self):
        result = analyze_message("xyz: some description")
        assert "Unconventional commit type" in str(result.issues)

    def test_lowercase_start(self):
        result = analyze_message("added new feature for users")
        # Score will be penalized for not being in conventional format
        assert result.score < 100

    def test_score_range(self):
        messages = [
            "",
            "fix",
            "feat: great feature",
            "feat(scope): detailed description with body",
            "WIP: thing",
            "refactor(core): improve performance of data pipeline",
        ]
        for msg in messages:
            result = analyze_message(msg)
            assert 0 <= result.score <= 100, f"Score {result.score} out of range for '{msg}'"

    def test_all_conventional_types(self):
        for ctype in CONVENTIONAL_TYPES:
            result = analyze_message(f"{ctype}: some description")
            assert result.is_conventional, f"Type '{ctype}' should be recognized as conventional"

    def test_vague_patterns(self):
        for pattern in [
            "fix",
            "update",
            "wip",
            "temp",
            "stuff",
            "misc",
            "bugfix",
        ]:
            result = analyze_message(pattern)
            assert result.is_vague, f"'{pattern}' should be detected as vague"

    def test_body_is_optional(self):
        result = analyze_message("docs: update readme")
        assert result.score >= 70
        assert not result.has_body

    def test_whitespace_stripped(self):
        result = analyze_message("  feat: add feature  ")
        assert result.is_conventional
        assert result.score >= 80

    def test_description_quality(self):
        result = analyze_message("feat: ab")
        assert "description too short" in str(result.issues)
