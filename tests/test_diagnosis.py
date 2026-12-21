"""Tests for misconception diagnosis."""

from polynomial_tutor import diagnose


def test_correct_attempt():
    result = diagnose("x^2 - 5x + 6", "(x-2)(x-3)")
    assert result.is_correct
    assert result.misconception is None
    assert result.correct_factorization == "(x - 3)*(x - 2)"


def test_sign_error():
    result = diagnose("x^2 - 5x + 6", "(x+2)(x+3)")
    assert not result.is_correct
    assert result.misconception == "sign_error"
    assert result.misconception_label == "Sign error"
    # The hint must guide, not hand over the answer outright.
    assert "?" in result.hint


def test_sign_error_one_factor():
    result = diagnose("x^2 - 5x + 6", "(x-2)(x+3)")
    assert result.misconception == "sign_error"


def test_wrong_factor_pair():
    result = diagnose("x^2 + 5x + 6", "(x+1)(x+6)")
    # 1*6 = 6 but 1+6 = 7, not 5 — right product, wrong sum.
    assert result.misconception == "wrong_factor_pair"
    assert "add to 5" in result.explanation


def test_wrong_factor_pair_product_mismatch():
    result = diagnose("x^2 + 5x + 6", "(x+2)(x+4)")
    assert result.misconception == "wrong_factor_pair"


def test_gcf_missed():
    result = diagnose("2x^2 + 6x", "x(x+3)")
    assert result.misconception == "gcf_missed"
    assert "2" in result.explanation


def test_difference_of_squares_misapplied_as_square():
    result = diagnose("x^2 - 9", "(x-3)^2")
    assert result.misconception == "difference_of_squares"


def test_difference_of_squares_on_sum_of_squares():
    result = diagnose("x^2 + 9", "(x+3)(x-3)")
    assert result.misconception == "difference_of_squares"


def test_incomplete_factorization():
    result = diagnose("x^4 - 16", "(x^2-4)(x^2+4)")
    assert result.misconception == "incomplete_factorization"


def test_incomplete_factorization_no_attempt():
    result = diagnose("x^2 - 5x + 6", "x^2 - 5x + 6")
    assert result.misconception == "incomplete_factorization"


def test_not_equivalent():
    result = diagnose("x^2 - 5x + 6", "x^2 - 2x + 1")
    assert result.misconception == "not_equivalent"
    assert result.student_expanded == "x**2 - 2*x + 1"


def test_diagnose_rejects_bad_input():
    import pytest

    with pytest.raises(ValueError):
        diagnose("x^2 - 5x + 6", "not an expression !!!")
