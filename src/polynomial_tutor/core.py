"""Polynomial Factorization Tutor.

Core library: parse, canonicalize and factor single-variable polynomials
with SymPy, and diagnose common student misconceptions from a wrong
factorization attempt — returning a Socratic hint, not just the answer.

This is the open-source core of the KMUTT M.Eng. thesis system described in
Khaung & Dejdumrong, "An Adaptive Tutoring System for Polynomial
Factorization using Symbolic Analysis and Misconception Diagnosis",
30th International Conference on Information Visualisation (IV 2026).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from math import gcd
from typing import Optional

from sympy import Expr, Poly, Symbol, expand, factor, factor_list, sympify
from sympy.parsing.sympy_parser import (
    convert_xor,
    implicit_multiplication_application,
    parse_expr,
    standard_transformations,
)

__all__ = [
    "Diagnosis",
    "Factorization",
    "MISCONCEPTIONS",
    "canonicalize",
    "diagnose",
    "factor_polynomial",
    "parse_expression",
]

x = Symbol("x")

_TRANSFORMATIONS = standard_transformations + (
    convert_xor,
    implicit_multiplication_application,
)

#: Misconception codes -> human-readable label. Used by the CLI, API and README.
MISCONCEPTIONS: dict[str, str] = {
    "sign_error": "Sign error",
    "wrong_factor_pair": "Wrong factor pair",
    "gcf_missed": "Greatest common factor missed",
    "difference_of_squares": "Difference of squares misapplied",
    "incomplete_factorization": "Incomplete factorization",
    "not_equivalent": "Does not expand to the original polynomial",
}


@dataclass(frozen=True)
class Factorization:
    """Result of factoring one polynomial."""

    original: str
    expanded: str
    factored: str
    factors: list[str]
    degree: int
    is_fully_factored: bool


@dataclass(frozen=True)
class Diagnosis:
    """Result of diagnosing one student factorization attempt."""

    is_correct: bool
    misconception: Optional[str]
    misconception_label: Optional[str]
    explanation: str
    hint: str
    correct_factorization: str
    student_expanded: str
    problem_expanded: str


def parse_expression(text: str) -> Expr:
    """Parse a polynomial in ``x`` from text such as ``"x^2 - 5x + 6"``.

    Accepts ``^`` or ``**`` for powers and implicit multiplication
    (``2x``, ``(x+2)(x+3)``). Raises ``ValueError`` for anything that is
    not a polynomial in ``x``.
    """
    if not isinstance(text, str) or not text.strip():
        raise ValueError("Expression must be a non-empty string.")
    try:
        expr = parse_expr(
            text.strip(), local_dict={"x": x}, transformations=_TRANSFORMATIONS
        )
    except Exception as exc:  # noqa: BLE001 - re-raised as ValueError
        raise ValueError(f"Could not parse expression {text!r}: {exc}") from exc
    # Deliberately NOT expanded here: diagnosis needs to see the student's
    # factored form, e.g. (x-2)(x-3) rather than x**2 - 5*x + 6. Callers
    # that need the expanded form use expand() themselves.
    expr = sympify(expr)
    if expr.free_symbols - {x}:
        raise ValueError(f"Only polynomials in x are supported, got {text!r}.")
    try:
        Poly(expr, x)
    except Exception as exc:  # noqa: BLE001
        raise ValueError(f"Not a polynomial in x: {text!r} ({exc})") from exc
    return expr


def canonicalize(text: str) -> str:
    """Return the expanded, canonical form of a polynomial string."""
    return str(expand(parse_expression(text)))


def _readable_factors(expr: Expr) -> list[str]:
    coeff, factor_pairs = factor_list(expr, x)
    parts: list[str] = []
    if coeff != 1:
        parts.append(str(coeff))
    for fac, exp in factor_pairs:
        parts.append(str(fac) if exp == 1 else f"({fac})**{exp}")
    return parts or [str(expr)]


def _is_fully_factored(expr: Expr) -> bool:
    """True if no factor in the expression can itself be factored further."""
    if expr.is_Add:
        # A sum is not a factored form (unless it is a single irreducible term).
        return factor(expr) == expr
    if expr.is_Mul:
        return all(_is_fully_factored(arg) for arg in expr.args)
    if expr.is_Pow:
        return _is_fully_factored(expr.base)
    return factor(expr) == expr


def factor_polynomial(text: str) -> Factorization:
    """Factor a polynomial string and return the structured result."""
    expr = parse_expression(text)
    factored = factor(expr, x)
    return Factorization(
        original=text.strip(),
        expanded=str(expand(expr)),
        factored=str(factored),
        factors=_readable_factors(expr),
        degree=Poly(expr, x).degree() if expr != 0 else 0,
        is_fully_factored=_is_fully_factored(factored),
    )


def _linear_constants(expr: Expr) -> Optional[list[int]]:
    """Constant terms of the linear factors, e.g. [-2, -3] for (x-2)(x-3)."""
    _, pairs = factor_list(expr, x)
    constants: list[int] = []
    for fac, exp in pairs:
        poly = Poly(fac, x)
        if poly.degree() != 1 or exp != 1:
            return None
        # Linear factor a*x + b with a == 1 in the cases we diagnose.
        coeffs = poly.all_coeffs()
        if coeffs[0] != 1:
            return None
        constants.append(int(coeffs[1]))
    return constants or None


def _flipped_sign_variant(constants: list[int]) -> list[Expr]:
    """All products obtained by flipping the sign of >=1 constant term."""
    from itertools import combinations

    variants: list[Expr] = []
    n = len(constants)
    for r in range(1, n + 1):
        for idxs in combinations(range(n), r):
            flipped = [
                -c if i in idxs else c for i, c in enumerate(constants)
            ]
            product: Expr = sympify(1)
            for c in flipped:
                product = product * (x + c)
            variants.append(expand(product))
    return variants


def _is_square_of_binomial(expr: Expr) -> bool:
    _, pairs = factor_list(expr, x)
    return len(pairs) == 1 and pairs[0][1] == 2 and Poly(pairs[0][0], x).degree() == 1


def _is_difference_or_sum_of_squares(expr: Expr) -> Optional[str]:
    """'difference' for a^2 - b^2, 'sum' for a^2 + b^2, else None (degree 2)."""
    poly = Poly(expr, x)
    if poly.degree() != 2 or len(poly.terms()) != 2:
        return None
    coeffs = poly.all_coeffs()
    # Terms are a*x^2 + c (no x term); both a and |c| must be perfect squares.
    if poly.nth(1) != 0:
        return None
    a, c = int(coeffs[0]), int(coeffs[-1])
    a_root = int(a**0.5)
    c_root = int(abs(c) ** 0.5)
    if a_root * a_root != a or c_root * c_root != abs(c):
        return None
    return "difference" if c < 0 else "sum"


def diagnose(problem: str, attempt: str) -> Diagnosis:
    """Diagnose a student's factorization attempt for ``problem``.

    Returns a structured diagnosis with a Socratic hint — a question that
    guides the student, rather than simply giving the correct answer.
    """
    problem_expr = parse_expression(problem)
    attempt_expr = parse_expression(attempt)
    problem_expanded = expand(problem_expr)
    attempt_expanded = expand(attempt_expr)
    correct = str(factor(problem_expr, x))

    def result(
        is_correct: bool,
        code: Optional[str],
        explanation: str,
        hint: str,
    ) -> Diagnosis:
        return Diagnosis(
            is_correct=is_correct,
            misconception=code,
            misconception_label=MISCONCEPTIONS.get(code) if code else None,
            explanation=explanation,
            hint=hint,
            correct_factorization=correct,
            student_expanded=str(attempt_expanded),
            problem_expanded=str(problem_expanded),
        )

    # --- Attempt expands to the original: correct or incomplete. ---
    if attempt_expanded == problem_expanded:
        if factor(attempt_expr, x) == factor(problem_expr, x) and _is_fully_factored(
            attempt_expr
        ):
            return result(
                True,
                None,
                "Correct. The factorization expands to the original polynomial "
                "and every factor is irreducible.",
                "Can you explain why each factor cannot be factored further?",
            )
        return result(
            False,
            "incomplete_factorization",
            "Your expression expands to the original polynomial, but at least "
            "one factor can be factored further.",
            "Check each of your factors in turn — can any of them be broken "
            "down into smaller factors?",
        )

    # --- Greatest common factor missed, e.g. 2x^2 + 6x -> x(x + 3). ---
    poly = Poly(problem_expr, x)
    g = 0
    for c in poly.all_coeffs():
        g = gcd(g, abs(int(c)))
    if g > 1 and expand(attempt_expanded * g) == problem_expanded:
        return result(
            False,
            "gcf_missed",
            f"The terms of {problem_expanded} share a greatest common factor "
            f"of {g}, which is missing from your attempt.",
            f"What is the greatest common factor of all the terms in "
            f"{problem_expanded}? Factor that out first — what is left?",
        )

    # --- Difference / sum of squares misapplied. ---
    square_kind = _is_difference_or_sum_of_squares(problem_expr)
    if square_kind is not None:
        if _is_square_of_binomial(attempt_expr):
            return result(
                False,
                "difference_of_squares",
                f"{problem_expanded} is a {square_kind} of squares, but your "
                "attempt is the square of a binomial, (a ± b)^2.",
                "What are a and b here, so that the problem is a^2 - b^2 or "
                "a^2 + b^2? What does (a - b)(a + b) expand to — and does "
                "that pattern apply to a sum of squares?",
            )
        if square_kind == "sum" and _linear_constants(attempt_expr) is not None:
            return result(
                False,
                "difference_of_squares",
                f"{problem_expanded} is a sum of squares, which does not "
                "factor over the rationals — the difference-of-squares "
                "pattern (a - b)(a + b) = a^2 - b^2 does not apply here.",
                "Expand your attempt: do you get a^2 - b^2 or a^2 + b^2? "
                "Which one is the original problem?",
            )

    # --- Sign error: flipping the sign of a constant term fixes it. ---
    constants = _linear_constants(attempt_expr)
    if constants is not None:
        if any(variant == problem_expanded for variant in _flipped_sign_variant(constants)):
            coeffs = Poly(problem_expr, x).all_coeffs()
            middle = f", middle coefficient {coeffs[1]}" if len(coeffs) == 3 else ""
            return result(
                False,
                "sign_error",
                "Your factors have the right numbers but a wrong sign: "
                "flipping the sign of one constant term would make the "
                "expansion match the original.",
                "Expand your factors and compare the middle term with the "
                f"original{middle}. What two numbers multiply to the "
                "constant term and add to the middle coefficient?",
            )
        # --- Wrong factor pair: linear factors, but sum/product mismatch. ---
        if Poly(problem_expr, x).degree() == 2:
            coeffs = Poly(problem_expr, x).all_coeffs()
            b, c = int(coeffs[1]), int(coeffs[2])
            s_sum = sum(constants)
            s_prod = 1
            for k in constants:
                s_prod *= k
            return result(
                False,
                "wrong_factor_pair",
                f"Your factors add to {s_sum} and multiply to {s_prod}, but "
                f"the original needs two numbers that add to {b} and "
                f"multiply to {c}.",
                f"List the factor pairs of {c} first. Which pair adds to {b}?",
            )

    # --- Fallback: expands to something else entirely. ---
    return result(
        False,
        "not_equivalent",
        f"Your attempt expands to {attempt_expanded}, not to "
        f"{problem_expanded}.",
        "Expand your attempt step by step and compare it with the original, "
        "term by term. Which coefficient differs first?",
    )
