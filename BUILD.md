# Reproducible Build & Verification Guide (`aod-manual-volume-3`)

## Pinned Toolchain & Surface Hygiene

- **Typst:** `0.15.1` (`typst 0.15.1 (9dfd3a08)`) + `fonts-lmodern`.
- **Upstream Self-Hosted Pure-`num` `dec` Compiler (`AOD_ROOT=/path/to/aod`):** `$AOD_ROOT/dec/src/dec.dec` (locked to `rpoyau/aod@50ff2d3911a9a660ec4dede9768db595eb6d6edd` via `manual3/evidence/foundation_binding.json`), cold-start bootstrapped from `rpoyau/aod-dec@f8a01dd9e990ddb3d8339914828467b16ff2b46f` (`$AOD_ROOT/dec/BOOTSTRAP_SEED.json`, seed ELF64 SHA-256 `24521063f6fb419df52ae6f80c5cd07de86b9658361ef5c4ae344a1849e2a9c4`) to the fixed-point static `x86_64-linux` ELF64 binary (`cefad4cd8ccae8cb06f1cc6f1777e8eaf5397b670e46a50272458f9552e6a401`).
- **Upstream Constituent Volume (`MANUAL2_ROOT=/path/to/aod-manual-volume-2`):** Locked to `rpoyau/aod-manual-volume-2@9f144cf8a3e75d8df29791e6f2e40917eb3857a9` (`elements_1_118_primary_ledger.csv`, `companion_and_target_isotopes.csv`, `05_coupled_pilots_and_countermodel.dec`, `calculus.dec`, `matter1_engine_report.json`), with independent expected vs. observed Git `HEAD` / `HEAD^{tree}` probing (`git_checkout` vs. `exported_tree`) and optional `--manual2-applications <dir>` support.
- **Single-Copy `dec/` Invariant:** `dec/` does not exist in this repository; `manual3/dec/cli.dec` compiles strictly via `"$DEC_BIN" build -I "$AOD_ROOT" manual3/dec/cli.dec -o _build/manual3/bin/manual3-engine`.
- **Python Orchestration & Independent Exact Ensemble:** Python `3.12+` (`sympy`, `pytest`) runs `scripts/verify_foundation_binding.py`, `scripts/build_manual3_publication.py`, `scripts/verify_manual3.py`, `manual3/evidence/analyze_molecular_ensemble.py`, and `tests/*.py`. Always invoke with `-B` (and `-OB`) to keep read-only checkouts free of `__pycache__/`.

## 1. One-Command Clean-Checkout Verification Gate

```bash
export AOD_ROOT=/path/to/aod
export MANUAL2_ROOT=/path/to/aod-manual-volume-2

python3 -B scripts/verify_manual3.py \
  --aod-root "$AOD_ROOT" \
  --manual2-root "$MANUAL2_ROOT" \
  --outdir _build/manual3
```

`scripts/verify_manual3.py` executes in strict order:
1. Verifies all 60 frozen local Main files, 22 upstream `dec/` files (with zero local `dec/` directory), Stage-0/Stage-2 compiler identity, and Manual II constituent SHA-256 + Git blob + row digests.
2. Compiles upstream `dec_fmt`, `dec_audit`, `dec_audit_pdf`, and `manual3/dec/cli.dec` using `-I "$AOD_ROOT"`, running `dec_fmt check`, `dec_audit strict_num` across all `manual3/dec/*.dec` files, and `dec_audit pure_math` on `manual3/dec/molecular_calculus.dec`.
3. Executes `manual3-engine` **twice** (`--check-data --verify-fixtures --check-zero-float`) and asserts byte-identical JSON reports (`run1.json == run2.json`).
4. Runs the independent exact Python/SymPy ensemble enumerator (`manual3/evidence/analyze_molecular_ensemble.py`) against `manual3/data/cases/*.json` and verifies 100% rational and per-draw digest parity with `manual3-engine`.
5. Compiles paired `typst/main.typ` **before** `typst/manual3/main.typ` **twice** (`pub1/` and `pub2/`), asserts deterministic PDF byte identity (`main.pdf` and `manual3.pdf`), verifies zero raster images via `dec_audit_pdf`, and runs `tests/qa_typst_handoff.py --require-typst`.
6. Executes the mandatory tamper negative control inside an isolated temporary directory by corrupting a bound Manual II constituent digest and confirming `verify_manual3.py` exits nonzero (`exit != 0`) with an explicit digest-mismatch rejection.

## 2. Test Suite (`-B` and `-OB`) & Visual Page Inspection (Gitignored)

```bash
AOD_ROOT="$AOD_ROOT" MANUAL2_ROOT="$MANUAL2_ROOT" \
  python3 -B -m pytest -q -o python_files="test_*.py *_test.py qa_*.py"
AOD_ROOT="$AOD_ROOT" MANUAL2_ROOT="$MANUAL2_ROOT" \
  python3 -OB -m pytest -q -o python_files="test_*.py *_test.py qa_*.py"

mkdir -p _build/manual3/pages
pdftoppm -png -r 150 _build/manual3/pub1/manual3.pdf _build/manual3/pages/page
```
