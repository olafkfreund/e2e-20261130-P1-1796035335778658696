# Criterion (AC#3): main returns exactly 2 with non-empty stderr on invalid
# arguments or missing files. Negative --top, --min-len 0, an unknown flag and a
# missing file all exit 2. --top 0 returns 0 with no rows. Only negative --top
# exits 2 among --top values.
import pytest

from wordfreq.cli import main


@pytest.fixture
def sample_text_file(tmp_path):
    path = tmp_path / "sample.txt"
    path.write_text("the quick brown fox jumps over the lazy dog the end\n", encoding="utf-8")
    return path


@pytest.mark.parametrize(
    "argv_builder",
    [
        lambda p: ["--top", "-1", str(p)],
        lambda p: ["--min-len", "0", str(p)],
        lambda p: ["--no-such-flag", str(p)],
        lambda p: ["--top", "5", str(p.parent / "does_not_exist.txt")],
    ],
    ids=[
        "negative_top_exits_2",
        "min_len_zero_exits_2",
        "unknown_flag_exits_2",
        "missing_file_exits_2",
    ],
)
def test_main_invalid_args_returns_2(sample_text_file, capsys, argv_builder):
    rc = main(argv_builder(sample_text_file))
    assert rc == 2


@pytest.mark.parametrize(
    "argv_builder",
    [
        lambda p: ["--top", "-1", str(p)],
        lambda p: ["--min-len", "0", str(p)],
        lambda p: ["--no-such-flag", str(p)],
        lambda p: ["--top", "5", str(p.parent / "does_not_exist.txt")],
    ],
    ids=[
        "negative_top_stderr_non_empty",
        "min_len_zero_stderr_non_empty",
        "unknown_flag_stderr_non_empty",
        "missing_file_stderr_non_empty",
    ],
)
def test_main_invalid_args_writes_nonempty_stderr(sample_text_file, capsys, argv_builder):
    main(argv_builder(sample_text_file))
    captured = capsys.readouterr()
    assert captured.err.strip() != ""


def test_main_top_zero_returns_0(sample_text_file, capsys):
    rc = main(["--top", "0", str(sample_text_file)])
    assert rc == 0


def test_main_top_zero_prints_no_rows(sample_text_file, capsys):
    main(["--top", "0", str(sample_text_file)])
    captured = capsys.readouterr()
    assert captured.out.strip() == ""
