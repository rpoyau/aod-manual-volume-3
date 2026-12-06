# Repository Instructions (`rpoyau/aod-manual-volume-3`)

Maintain **Manual Volume III — Molecular Matter & Two-Center Handoff** as a downstream Typst-first execution package paired against frozen **Alpha↔Omega Dynamics (`rpoyau/aod@76e5f2cdef620f77adf6ee16fb292d0a30a3b9d6`)**, the self-hosted pure-`num` **`dec`** compiler (`$AOD_ROOT/dec/src/dec.dec`, cold-start bootstrapped from `rpoyau/aod-dec@f8a01dd9e990ddb3d8339914828467b16ff2b46f`), and constituent records bound from **Manual Volume II (`rpoyau/aod-manual-volume-2@fc12ebd4e8f4cbb7b6ed402c8f7918993c0ced7e`)**.

## Core Firewalls

1. **Frozen Main, Upstream `dec/`, & Constituent Digest Guard:** Local paired Main files (`frozen_main_files` in `manual3/evidence/foundation_binding.json`: 60 files across `typst/main.typ`, `typst/preamble.typ`, `typst/lib/*`, `typst/sections/*`, `typst/appendices/*`, `figures_jpg/*`, `refs.bib`, `CANONICAL_VERSION.txt`) are byte-for-byte imports from `rpoyau/aod`. Never edit them locally and never vendor a duplicate `dec/` directory in this repository; `dec/` lives exclusively in upstream `rpoyau/aod` (`--aod-root` / `AOD_ROOT`). Verify all parent/constituent SHA-256 and Git blob digests via `python3 -B scripts/verify_foundation_binding.py --check --aod-root "$AOD_ROOT" --manual2-root "$MANUAL2_ROOT" --require-upstreams`.
2. **AF, Main/Manual Separation, & Scientific Honesty:** Use AF for derivation traceability, AFC for declared finite calculations, AOD Main (`§5.13`) for fusion/exoshedding/link-closure definitions, and General Mechanics Corollary Blocks (`Setup`, `Derivation`, `Specialization`, `Falsification`, `Provenance`, `Literature note`) for presentation. Fit **no** new molecular attraction, bond law, spin assignment, dwell threshold, or synthetic preset outer return to force `H₂`, `HD`, or `LiH` formation. Keep bookkeeping fold controls (`D0` fixture) strictly separated from physical formation claims (`missing_premise`, `outer_certificate: null`) and conditional sandbox runs (`S3 = true`).
3. **Zero-Float Pure-`num` Native Entry Point:** All `manual3/dec/*.dec` modules forbid IEEE-754 floating-point tokens, single-quoted strings, and non-`num` scalar aliases (`dec_audit strict_num`), while `manual3/dec/molecular_calculus.dec` additionally enforces `dec_audit pure_math` (zero `aod::sys` syscalls and zero `dec::stdlib::text` I/O imports). `manual3-engine` runs standalone without Python or SymPy.
4. **Independent Exact Analytical Producer:** `manual3/evidence/analyze_molecular_ensemble.py` consumes the common JSON case declarations under `manual3/data/cases/` and evaluates exact `sympy.Rational` path weights and outcome distributions independently of native `.dec` outputs.
5. **Git Hygiene:** Never commit `build/`, `_build/`, `__pycache__/`, `*.pyc`, ELF binaries, compiled PDFs, or rendered page PNGs.

## Required Verification Before Commit / PR

```bash
python3 -B scripts/verify_manual3.py \
  --aod-root "$AOD_ROOT" \
  --manual2-root "$MANUAL2_ROOT" \
  --outdir _build/manual3
AOD_ROOT="$AOD_ROOT" MANUAL2_ROOT="$MANUAL2_ROOT" \
  python3 -B -m pytest -q -o python_files="test_*.py *_test.py qa_*.py"
AOD_ROOT="$AOD_ROOT" MANUAL2_ROOT="$MANUAL2_ROOT" \
  python3 -OB -m pytest -q -o python_files="test_*.py *_test.py qa_*.py"
```
