"""Tests for factoring and canonicalization."""

import pytest

from polynomial_tutor import canonicalize, factor_polynomial, parse_expression


def test_factor_quadratic():
    result = factor_polynomial("x^2 - 5x + 6")
    assert result.factored == "(x - 3)*(x - 2)"
    assert result.expanded == "x**2 - 5*x + 6"
    assert result.degree == 2
    assert result.is_fully_factored


def test_factor_difference_of_squares():
    assert factor_polynomial("x^2 - 9").factored == "(x - 3)*(x + 3)"


def test_factor_perfect_square():
    assert factor_polynomial("x^2 + 6x + 9").factored == "(x + 3)**2"


def test_factor_with_gcf():
    result = factor_polynomial("2x^2 + 6x")
    assert result.factored == "2*x*(x + 3)"
    assert "2" in result.factors


def test_factor_cubic():
    assert factor_polynomial("x^3 - x").factored == "x*(x - 1)*(x + 1)"


def test_factor_irreducible_quadratic():
    result = factor_polynomial("x^2 + 1")
    assert result.factored == "x**2 + 1"
    assert result.factors == ["x**2 + 1"]


def test_factor_caret_and_implicit_multiplication():
    assert factor_polynomial("2x^2+6x").factored == "2*x*(x + 3)"
    assert factor_polynomial("x**2 - 5x + 6").factored == "(x - 3)*(x - 2)"


def test_canonicalize():
    assert canonicalize("(x+2)(x+3)") == "x**2 + 5*x + 6"
    assert canonicalize("x^2 - 5x + 6") == "x**2 - 5*x + 6"


def test_parse_rejects_non_polynomial():
    with pytest.raises(ValueError):
        parse_expression("sin(x)")
    with pytest.raises(ValueError):
        parse_expression("")
    with pytest.raises(ValueError):
        parse_expression("x^2 + y")
    with pytest.raises(ValueError):
        parse_expression("1/x")
