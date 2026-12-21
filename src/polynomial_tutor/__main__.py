"""Command-line interface for the Polynomial Factorization Tutor.

Usage:
    python -m polynomial_tutor "x^2 - 5x + 6"
    python -m polynomial_tutor "x^2 - 5x + 6" --attempt "(x+2)(x+3)"
    python -m polynomial_tutor diagnose "x^2 - 5x + 6" "(x+2)(x+3)"
"""

from __future__ import annotations

import argparse
import json
import sys

from .core import diagnose, factor_polynomial


def _factor_output(result, as_json: bool) -> None:
    if as_json:
        print(json.dumps(result.__dict__, indent=2))
        return
    print(f"Original: {result.original}")
    print(f"Expanded: {result.expanded}")
    print(f"Factored: {result.factored}")
    print(f"Factors:  {', '.join(result.factors)}")
    print(f"Degree:   {result.degree}")


def _diagnose_output(result, as_json: bool) -> None:
    if as_json:
        print(json.dumps(result.__dict__, indent=2))
        return
    print(f"Problem:   {result.problem_expanded}")
    print(f"Attempt:   {result.student_expanded}")
    print(f"Correct:   {result.is_correct}")
    if result.misconception_label:
        print(f"Diagnosis: {result.misconception_label}")
    print(f"Why:       {result.explanation}")
    print(f"Hint:      {result.hint}")
    print(f"Answer:    {result.correct_factorization}")


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)

    # `diagnose <problem> <attempt>` subcommand, handled before argparse
    # so the two positionals are unambiguous.
    if argv and argv[0] == "diagnose":
        parser = argparse.ArgumentParser(
            prog="polynomial-tutor diagnose",
            description="Diagnose a student factorization attempt.",
        )
        parser.add_argument("problem", help='e.g. "x^2 - 5x + 6"')
        parser.add_argument("attempt", help='e.g. "(x+2)(x+3)"')
        parser.add_argument("--json", action="store_true")
        args = parser.parse_args(argv[1:])
        try:
            _diagnose_output(diagnose(args.problem, args.attempt), args.json)
        except ValueError as exc:
            print(f"Error: {exc}", file=sys.stderr)
            return 2
        return 0

    parser = argparse.ArgumentParser(
        prog="polynomial-tutor",
        description="Factor polynomials and diagnose factorization misconceptions.",
    )
    parser.add_argument("expression", help='Polynomial to factor, e.g. "x^2 - 5x + 6"')
    parser.add_argument(
        "--attempt",
        default=None,
        help='Student factorization attempt to diagnose, e.g. "(x+2)(x+3)"',
    )
    parser.add_argument("--json", action="store_true", help="Print JSON output.")
    args = parser.parse_args(argv)
    try:
        if args.attempt is not None:
            _diagnose_output(diagnose(args.expression, args.attempt), args.json)
        else:
            _factor_output(factor_polynomial(args.expression), args.json)
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
