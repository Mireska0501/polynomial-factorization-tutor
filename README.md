# Polynomial Factorization Tutor

Factor polynomials with SymPy and diagnose common factorization
misconceptions — returning a Socratic hint that guides the student,
not just the answer.

This is the open-source core of the adaptive tutoring system from my
KMUTT M.Eng. thesis. See [Background](#background) for the paper and
the pilot results.

## What it does

- **Factor** a single-variable polynomial in `x`, e.g. `x^2 - 5x + 6`
  → `(x - 3)*(x - 2)`, including GCF extraction, difference of squares,
  perfect squares, and cubics.
- **Diagnose** a student's factorization attempt: compare its expansion
  with the original, classify the misconception, and give a Socratic
  hint (a question) instead of handing over the answer.
- **Serve** the same logic over HTTP with FastAPI, plus a tiny demo page.

## Install

Requires Python 3.10+.

```bash
git clone https://github.com/Mireska0501/polynomial-factorization-tutor.git
cd polynomial-factorization-tutor
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

## CLI

```bash
PYTHONPATH=src python -m polynomial_tutor "x^2 - 5x + 6"
```

```
Original: x^2 - 5x + 6
Expanded: x**2 - 5*x + 6
Factored: (x - 3)*(x - 2)
Factors:  x - 3, x - 2
Degree:   2
```

Diagnose an attempt:

```bash
PYTHONPATH=src python -m polynomial_tutor diagnose "x^2 - 5x + 6" "(x+2)(x+3)"
```

```
Problem:   x**2 - 5*x + 6
Attempt:   x**2 + 5*x + 6
Correct:   False
Diagnosis: Sign error
Why:       Your factors have the right numbers but a wrong sign: flipping the sign of one constant term would make the expansion match the original.
Hint:      Expand your factors and compare the middle term with the original, middle coefficient -5. What two numbers multiply to the constant term and add to the middle coefficient?
Answer:    (x - 3)*(x - 2)
```

The `--attempt` spelling works too, and `--json` prints machine-readable output:

```bash
PYTHONPATH=src python -m polynomial_tutor "2x^2 + 6x" --attempt "x(x+3)"
```

```
Problem:   2*x**2 + 6*x
Attempt:   x**2 + 3*x
Correct:   False
Diagnosis: Greatest common factor missed
Why:       The terms of 2*x**2 + 6*x share a greatest common factor of 2, which is missing from your attempt.
Hint:      What is the greatest common factor of all the terms in 2*x**2 + 6*x? Factor that out first — what is left?
Answer:    2*x*(x + 3)
```

## API

```bash
PYTHONPATH=src:app uvicorn app.main:app --reload
# open http://127.0.0.1:8000/ for the demo page
```

| Endpoint | Description |
| --- | --- |
| `GET /health` | Liveness check, returns `{"status": "ok"}` |
| `GET /` | Tiny interactive demo page |
| `POST /factor` | `{"expression": "x^2 - 5x + 6"}` → factored form, factors, degree |
| `POST /diagnose` | `{"problem": "...", "attempt": "..."}` → diagnosis + hint |

```bash
curl -s -X POST http://127.0.0.1:8000/diagnose \
  -H 'Content-Type: application/json' \
  -d '{"problem": "x^2 - 5x + 6", "attempt": "(x+2)(x+3)"}'
```

```json
{
  "is_correct": false,
  "misconception": "sign_error",
  "misconception_label": "Sign error",
  "explanation": "Your factors have the right numbers but a wrong sign: flipping the sign of one constant term would make the expansion match the original.",
  "hint": "Expand your factors and compare the middle term with the original, middle coefficient -5. What two numbers multiply to the constant term and add to the middle coefficient?",
  "correct_factorization": "(x - 3)*(x - 2)",
  "student_expanded": "x**2 + 5*x + 6",
  "problem_expanded": "x**2 - 5*x + 6"
}
```

Invalid (non-polynomial) input returns HTTP 400 with a message.

## Misconceptions diagnosed

| Code | Meaning | Example |
| --- | --- | --- |
| `sign_error` | Right numbers, wrong sign | `x^2 - 5x + 6` → `(x+2)(x+3)` |
| `wrong_factor_pair` | Factors add/multiply to the wrong values | `x^2 + 5x + 6` → `(x+1)(x+6)` |
| `gcf_missed` | Greatest common factor left out | `2x^2 + 6x` → `x(x+3)` |
| `difference_of_squares` | Difference-of-squares pattern misapplied | `x^2 - 9` → `(x-3)^2`; `x^2 + 9` → `(x+3)(x-3)` |
| `incomplete_factorization` | Expands correctly, but a factor can be factored further | `x^4 - 16` → `(x^2-4)(x^2+4)` |
| `not_equivalent` | Attempt expands to a different polynomial | `x^2 - 5x + 6` → `x^2 - 2x + 1` |

How diagnosis works: the attempt is parsed with SymPy, expanded, and
compared with the original. Sign errors are detected by trying sign flips
of the linear factors' constants; a missed GCF is detected from the GCD
of the original's coefficients; incomplete factorization is detected by
checking whether any factor in the attempt is itself factorable.

## Tests

```bash
PYTHONPATH=src:app pytest tests/ -q
# 27 passed
```

The suite covers factoring (quadratics, difference of squares, GCF,
cubics, irreducible polynomials, `^` / implicit multiplication),
every misconception type above, and all API endpoints.

## Project layout

```
src/polynomial_tutor/
  core.py        # parse, canonicalize, factor, diagnose
  __init__.py    # public API
  __main__.py    # CLI
app/
  main.py        # FastAPI app
  static/index.html   # demo page
tests/
  test_factoring.py test_diagnosis.py test_api.py
```

## Tech stack

Python 3.10+, SymPy (symbolic factoring and canonicalization),
FastAPI + Uvicorn (HTTP API), pytest + httpx (tests).

## Background

Open-source core of the system in:

> Y. Khaung and N. Dejdumrong, "An Adaptive Tutoring System for
> Polynomial Factorization using Symbolic Analysis and Misconception
> Diagnosis", 30th International Conference on Information
> Visualisation (IV 2026), pp. 249–254.
> DOI: [10.23919/IVCPS00113.2026.00051](https://doi.org/10.23919/IVCPS00113.2026.00051)

Thesis pilot (N=20 Myanmar GED students, ages 14–18): diagnostic
precision 92.7%; learning gain 28.5% for the experimental group vs
9.0% for the control group. The full tutoring system (React frontend,
PostgreSQL misconception library) is not included here — this repo is
the symbolic core: factoring, canonicalization, and diagnosis.

## License

MIT — see [LICENSE](LICENSE).
