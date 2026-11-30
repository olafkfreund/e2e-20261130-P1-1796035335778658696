# Criterion (AC#1): count_words extracts [A-Za-z0-9]+ tokens, lowercases by
# default, preserves case when ignore_case=False, filters by min_len, sorts by
# (-count, word), and raises ValueError("min_len must be >= 1") when min_len < 1
# or ValueError("top must be >= 0") when top < 0.

import pytest

from wordfreq.cli import count_words


def test_count_words_extracts_alnum_tokens_splits_on_punctuation_returns_tokens():
    result = count_words("don't stop-believing, 42!")
    words = {word for word, _ in result}
    assert words == {"don", "t", "stop", "believing", "42"}


def test_count_words_default_lowercases_tokens_returns_lowercase():
    result = count_words("Hello HELLO hello")
    assert result == [("hello", 3)]


def test_count_words_ignore_case_false_preserves_case_returns_original_case():
    result = count_words("Hello hello", ignore_case=False)
    assert result == [("Hello", 1), ("hello", 1)]


def test_count_words_sorts_by_count_then_word_returns_ordered_pairs():
    result = count_words("b a c c b 42 42 42 42")
    assert result == [("42", 4), ("b", 2), ("c", 2), ("a", 1)]


def test_count_words_min_len_filters_short_tokens_returns_long_only():
    result = count_words("a bb ccc a bb", min_len=2)
    assert result == [("bb", 2), ("ccc", 1)]


def test_count_words_top_limits_results_returns_first_n_sorted():
    result = count_words("x y y z z z", top=2)
    assert result == [("z", 3), ("y", 2)]


def test_count_words_top_none_returns_all_tokens():
    result = count_words("x y y z z z", top=None)
    assert len(result) == 3


@pytest.mark.parametrize(
    "kwargs",
    [
        {"min_len": 0},
        {"min_len": -1},
        {"top": -1},
    ],
    ids=["min_len_zero", "min_len_negative", "top_negative"],
)
def test_count_words_invalid_min_len_or_top_raises_value_error(kwargs):
    with pytest.raises(ValueError):
        count_words("hello world", **kwargs)
