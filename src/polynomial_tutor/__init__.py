"""Polynomial Factorization Tutor — SymPy-based factoring and misconception diagnosis."""

from .core import (
    MISCONCEPTIONS,
    Diagnosis,
    Factorization,
    canonicalize,
    diagnose,
    factor_polynomial,
    parse_expression,
)

__version__ = "0.1.0"

__all__ = [
    "MISCONCEPTIONS",
    "Diagnosis",
    "Factorization",
    "canonicalize",
    "diagnose",
    "factor_polynomial",
    "parse_expression",
    "__version__",
]
