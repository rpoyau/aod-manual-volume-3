# Alpha↔Omega Dynamics (`AΩD`) — Manual Volume III: Molecular Matter & Two-Center Handoff

**Manual Volume III (`rpoyau/aod-manual-volume-3`, Matter II — Molecular)** is a downstream Typst-first publication and declared pure-`num` execution package paired against frozen **Alpha↔Omega Dynamics Main (`rpoyau/aod@f52dabe6290f425ca58b994918c51a873be8495c`)**, the self-hosted **`dec`** compiler (`$AOD_ROOT/dec/src/dec.dec`, cold-start bootstrapped from `rpoyau/aod-dec@f8a01dd9e990ddb3d8339914828467b16ff2b46f`), and pinned constituent records from **Manual Volume II (`rpoyau/aod-manual-volume-2@e5008c3653b3a473ccd703f37940d3a2b3bcc2c3`)**.

## Scientific Scope & Epistemic Boundaries

1. **No Re-Axiomatization & Single-Copy `dec/`:** Main owns all foundational distinctions, closure-phase cycle definitions, curling-curl support forms, finite Stokes identities, fusion closure (`Main §5.13.1`), exoshedding lift (`Main §5.13.2`), and link-closure ladder relations (`Main §5.13.3`). This repository vendors zero copies of `dec/`; `manual3/dec/cli.dec` compiles strictly against upstream `-I "$AOD_ROOT"`.
2. **Two-Center Molecular Cohort (`H2-two-center`, `HD-two-center`, `LiH-two-center`):**
   - Binds distinguishable constituent histories from Manual Volume II (`¹H`, `²H`, `⁷Li`) by SHA-256 and Git blob digest while recording expected vs. observed upstream Git `HEAD` and `HEAD^{tree}` independently.
   - Evaluates two-center approach, shared midpoint surface (`B_contact`) crossings, chiral-alignment contact shedding, and passive committed-edge byte invariance (`trace_enabled = 1` vs `0`) in `dec::stdlib::chamber` directly from each case's external `ensemble_declaration`.
   - Distinguishes structurally disabled formation detection (`formation_detector_state = "disabled_pending_shared_support_and_independent_outer_closure"`, `empirical_formation_frequency: null`) from a measured empirical frequency of zero without fitting any new molecular attraction, bond law, spin assignment, dwell threshold, or preset synthetic outer return.
   - Records physical molecular formation honestly as `missing_premise` (`outer_certificate: null`) where upstream free-running atomic closure certificates, shared-support carrier transfer, and an independent joint outer-closure detector are absent, while retaining `no_contact_in_window`, `contact_without_certified_closure`, `one_center_only`, and `right_censored` native outcomes alongside explicitly labeled `D0` bookkeeping controls (`imposed_shared_channel_control`, `nonclosing_contact_control`, `chain_link_without_lifted_admission_control`).
3. **Independent Exact Ensemble Verification:** `manual3/evidence/analyze_molecular_ensemble.py` independently enumerates the 16-draw finite preparation ensemble per diatomic species in exact `sympy.Rational` arithmetic from the common JSON case declarations without invoking or importing native `.dec` outputs, while the compiled `manual3-engine` binary executes standalone without Python or SymPy.
4. **Open Volume IV Boundary:** Higher-scope chain links require both lifted-support admission (`eq:lifted-support-admission`) and an independent higher-scope outer closure (`eq:link-closure-ladder`). Biomolecular chaining and Volume IV repository scope remain explicitly open.

## Clean-Checkout Verification

```bash
python3 -B scripts/verify_manual3.py \
  --aod-root "$AOD_ROOT" \
  --manual2-root "$MANUAL2_ROOT" \
  --outdir _build/manual3
```

See [BUILD.md](BUILD.md) and [AGENTS.md](AGENTS.md) for complete toolchain, negative tamper-control, and pytest instructions.
