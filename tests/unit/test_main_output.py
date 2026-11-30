# Criterion (AC#3): main reads stdin by default, honors --case-sensitive/--top/--min-len/--json,
# trailing newline, --top 0 returns 0 with no rows.
#
# Subtask main-stdin-options-output: verify main reads stdin by default or for '-', honors
# --case-sensitive, --top (including 0), --min-len and --json, and terminates output with a
# final newline (nothing for empty TSV).

import io
import json
import sys

import pytest

from wordfreq.cli import main


def _run(argv, monkeypatch, capsys, text):
    """Feed `text` as stdin, invoke main(argv), return (return_code, stdout)."""
    monkeypatch.setattr(sys, "stdin", io.StringIO(text))
    try:
        rc = main(argv)
    except SystemExit as exc:
        rc = exc.code
    out = capsys.readouterr().out
    return rc, out


def _rows(out):
    """Parse TSV output into a list of (word, count-string) tuples."""
    rows = []
    for line in out.splitlines():
        if not line:
            continue
        word, count = line.split("\t")
        rows.append((word, count))
    return rows


def test_main_no_args_reads_stdin_and_counts_words(monkeypatch, capsys):
    _, out = _run([], monkeypatch, capsys, "apple banana apple\n")
    rows = dict(_rows(out))
    assert rows["apple"] == "2"


def test_main_dash_argument_reads_stdin_and_counts_words(monkeypatch, capsys):
    _, out = _run(["-"], monkeypatch, capsys, "apple banana apple\n")
    rows = dict(_rows(out))
    assert rows["banana"] == "1"


def test_main_default_is_case_insensitive_merges_cases(monkeypatch, capsys):
    _, out = _run([], monkeypatch, capsys, "The the THE\n")
    rows = dict(_rows(out))
    assert rows["the"] == "3"


def test_main_case_sensitive_flag_keeps_cases_separate(monkeypatch, capsys):
    _, out = _run(["--case-sensitive"], monkeypatch, capsys, "The the THE\n")
    rows = dict(_rows(out))
    assert rows["the"] == "1"
    assert rows["The"] == "1"


def test_main_top_n_limits_rows_to_n(monkeypatch, capsys):
    _, out = _run(["--top", "2"], monkeypatch, capsys, "a a a b b c d\n")
    assert len(_rows(out)) == 2


def test_main_top_zero_returns_zero_with_no_rows(monkeypatch, capsys):
    rc, out = _run(["--top", "0"], monkeypatch, capsys, "a a a b b c d\n")
    assert rc == 0
    assert _rows(out) == []


def test_main_min_len_filters_short_words(monkeypatch, capsys):
    _, out = _run(["--min-len", "3"], monkeypatch, capsys, "a a a cat cat it\n")
    words = {word for word, _ in _rows(out)}
    assert words == {"cat"}


def test_main_json_flag_emits_parseable_json(monkeypatch, capsys):
    _, out = _run(["--json"], monkeypatch, capsys, "apple banana apple\n")
    data = json.loads(out)
    assert data is not None


def test_main_default_output_ends_with_newline(monkeypatch, capsys):
    _, out = _run([], monkeypatch, capsys, "apple banana apple\n")
    assert out.endswith("\n")


def test_main_empty_stdin_tsv_outputs_nothing(monkeypatch, capsys):
    _, out = _run([], monkeypatch, capsys, "")
    assert out == ""


@pytest.mark.parametrize(
    "argv",
    [[], ["-"], ["--case-sensitive"], ["--top", "1"], ["--min-len", "1"]],
    ids=["default", "dash", "case-sensitive", "top-1", "min-len-1"],
)
def test_main_tsv_output_terminates_with_newline(argv, monkeypatch, capsys):
    _, out = _run(argv, monkeypatch, capsys, "apple banana apple\n")
    assert out.endswith("\n")
