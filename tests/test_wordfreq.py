"""Visible smoke tests for the wordfreq package."""

from __future__ import annotations

import io
import json
import subprocess
import sys
from pathlib import Path

import pytest

from wordfreq.cli import count_words, format_table, main

REPO_ROOT = Path(__file__).resolve().parent.parent


def test_count_words_basic_ranking() -> None:
    text = "Apple banana apple, cherry! Banana apple."
    assert count_words(text) == [("apple", 3), ("banana", 2), ("cherry", 1)]


def test_format_table_tsv() -> None:
    assert format_table([("apple", 3), ("banana", 2)]) == "apple\t3\nbanana\t2"


def test_cli_top_and_min_len(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    sample = tmp_path / "sample.txt"
    sample.write_text("to be or not to be that is the question", encoding="utf-8")
    rc = main([str(sample), "--min-len", "3", "--top", "2"])
    assert rc == 0
    out = capsys.readouterr().out
    assert out.strip().splitlines() == ["not\t1", "question\t1"]


# --- count_words: tie-breaking, case handling, tokenising, filters ---


def test_count_words_breaks_ties_alphabetically() -> None:
    assert count_words("pear apple mango") == [
        ("apple", 1),
        ("mango", 1),
        ("pear", 1),
    ]


def test_count_words_orders_by_count_before_word() -> None:
    assert count_words("zebra zebra apple") == [("zebra", 2), ("apple", 1)]


def test_count_words_lowercases_by_default() -> None:
    assert count_words("Hello HELLO hello") == [("hello", 3)]


def test_count_words_preserves_case_when_ignore_case_is_false() -> None:
    assert count_words("Hello hello HELLO", ignore_case=False) == [
        ("HELLO", 1),
        ("Hello", 1),
        ("hello", 1),
    ]


def test_count_words_tie_break_uses_codepoint_order_when_case_preserved() -> None:
    # Uppercase sorts before lowercase, so "B" < "a" < "b".
    assert count_words("b a B", ignore_case=False) == [
        ("B", 1),
        ("a", 1),
        ("b", 1),
    ]


def test_count_words_extracts_only_ascii_alphanumeric_tokens() -> None:
    # Apostrophes, underscores, and non-ASCII letters split tokens.
    assert count_words("don't foo_bar naïve 42x") == [
        ("42x", 1),
        ("bar", 1),
        ("don", 1),
        ("foo", 1),
        ("na", 1),
        ("t", 1),
        ("ve", 1),
    ]


def test_count_words_min_len_filters_short_tokens() -> None:
    assert count_words("a bb ccc bb", min_len=2) == [("bb", 2), ("ccc", 1)]


def test_count_words_top_limits_rows_after_sorting() -> None:
    # "a" and "b" tie at 2; "c" is cut by the limit.
    assert count_words("a a b b c", top=2) == [("a", 2), ("b", 2)]


def test_count_words_top_zero_returns_no_rows() -> None:
    assert count_words("a b", top=0) == []


def test_count_words_empty_text_returns_no_rows() -> None:
    assert count_words("") == []


@pytest.mark.parametrize("min_len", [0, -1])
def test_count_words_rejects_min_len_below_one(min_len: int) -> None:
    with pytest.raises(ValueError, match="min_len must be >= 1"):
        count_words("a", min_len=min_len)


def test_count_words_rejects_negative_top() -> None:
    with pytest.raises(ValueError, match="top must be >= 0"):
        count_words("a", top=-1)


def test_format_table_empty_returns_empty_string() -> None:
    assert format_table([]) == ""


# --- main: stdin, flags, output framing ---


def test_main_reads_stdin_by_default(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(sys, "stdin", io.StringIO("apple Apple banana\n"))
    rc = main([])
    assert rc == 0
    assert capsys.readouterr().out == "apple\t2\nbanana\t1\n"


def test_main_reads_stdin_when_path_is_dash(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(sys, "stdin", io.StringIO("x y x\n"))
    rc = main(["-"])
    assert rc == 0
    assert capsys.readouterr().out == "x\t2\ny\t1\n"


def test_main_case_sensitive_flag_keeps_case_distinct(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(sys, "stdin", io.StringIO("Apple apple\n"))
    rc = main(["--case-sensitive"])
    assert rc == 0
    assert capsys.readouterr().out == "Apple\t1\napple\t1\n"


def test_main_default_is_case_insensitive(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(sys, "stdin", io.StringIO("Apple apple\n"))
    rc = main([])
    assert rc == 0
    assert capsys.readouterr().out == "apple\t2\n"


def test_main_tsv_output_ends_with_exactly_one_newline(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(sys, "stdin", io.StringIO("b a"))
    rc = main([])
    assert rc == 0
    out = capsys.readouterr().out
    assert out == "a\t1\nb\t1\n"
    assert not out.endswith("\n\n")


def test_main_empty_tsv_output_writes_nothing(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(sys, "stdin", io.StringIO(""))
    rc = main([])
    captured = capsys.readouterr()
    assert rc == 0
    assert captured.out == ""
    assert captured.err == ""


def test_main_top_zero_succeeds_with_no_rows(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(sys, "stdin", io.StringIO("a b"))
    rc = main(["--top", "0"])
    assert rc == 0
    assert capsys.readouterr().out == ""


def test_main_json_output_ends_with_newline(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(sys, "stdin", io.StringIO("b a a"))
    rc = main(["--json"])
    assert rc == 0
    assert capsys.readouterr().out == (
        '[{"word": "a", "count": 2}, {"word": "b", "count": 1}]\n'
    )


def test_main_json_empty_input_emits_empty_array(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(sys, "stdin", io.StringIO(""))
    rc = main(["--json"])
    assert rc == 0
    assert capsys.readouterr().out == "[]\n"


def test_main_json_top_zero_emits_empty_array(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(sys, "stdin", io.StringIO("a b"))
    rc = main(["--json", "--top", "0"])
    assert rc == 0
    assert capsys.readouterr().out == "[]\n"


def test_main_json_respects_case_sensitive_flag(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(sys, "stdin", io.StringIO("Apple apple"))
    rc = main(["--json", "--case-sensitive"])
    assert rc == 0
    assert json.loads(capsys.readouterr().out) == [
        {"word": "Apple", "count": 1},
        {"word": "apple", "count": 1},
    ]


# --- main: argument validation and error exit codes ---


@pytest.mark.parametrize(
    ("argv", "message"),
    [
        (["--min-len", "0"], "min_len must be >= 1"),
        (["--min-len", "-3"], "min_len must be >= 1"),
        (["--top", "-1"], "top must be >= 0"),
    ],
)
def test_main_rejects_out_of_range_numbers(
    argv: list[str],
    message: str,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setattr(sys, "stdin", io.StringIO("a b"))
    rc = main(argv)
    captured = capsys.readouterr()
    assert rc == 2
    assert message in captured.err
    assert captured.out == ""


@pytest.mark.parametrize(
    "argv",
    [
        ["--top", "abc"],
        ["--min-len", "x"],
        ["--no-such-flag"],
    ],
)
def test_main_rejects_malformed_arguments(
    argv: list[str],
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setattr(sys, "stdin", io.StringIO("a b"))
    rc = main(argv)
    captured = capsys.readouterr()
    assert rc == 2
    assert captured.err.strip() != ""
    assert captured.out == ""


def test_main_help_exits_zero(capsys: pytest.CaptureFixture[str]) -> None:
    rc = main(["--help"])
    assert rc == 0
    assert "usage" in capsys.readouterr().out


def test_main_missing_file_exits_2(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    missing = tmp_path / "missing.txt"
    rc = main([str(missing)])
    captured = capsys.readouterr()
    assert rc == 2
    assert "missing.txt" in captured.err
    assert captured.out == ""


def test_main_undecodable_file_exits_2(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    binary = tmp_path / "binary.bin"
    binary.write_bytes(b"\xff\xfe\xfa")
    rc = main([str(binary)])
    captured = capsys.readouterr()
    assert rc == 2
    assert captured.err.strip() != ""
    assert captured.out == ""


# --- python -m wordfreq: end-to-end through a real interpreter ---


def _run_module(*args: str, stdin: str = "") -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-m", "wordfreq", *args],
        input=stdin,
        capture_output=True,
        text=True,
        cwd=REPO_ROOT,
        timeout=60,
        check=False,
    )


def test_python_m_wordfreq_reads_stdin_and_emits_tsv() -> None:
    result = _run_module(stdin="x y x\n")
    assert result.returncode == 0
    assert result.stdout == "x\t2\ny\t1\n"
    assert result.stderr == ""


def test_python_m_wordfreq_emits_json_with_trailing_newline() -> None:
    result = _run_module("--json", stdin="b a a\n")
    assert result.returncode == 0
    assert result.stdout == ('[{"word": "a", "count": 2}, {"word": "b", "count": 1}]\n')


def test_python_m_wordfreq_missing_file_exits_2(tmp_path: Path) -> None:
    result = _run_module(str(tmp_path / "missing.txt"))
    assert result.returncode == 2
    assert result.stderr.strip() != ""
    assert result.stdout == ""
