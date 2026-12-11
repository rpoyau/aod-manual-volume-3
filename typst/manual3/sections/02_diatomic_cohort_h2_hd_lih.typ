#import "../preamble.typ": *

= Diatomic Cohort Execution: $"H"_2$, $"HD"$, and $"LiH"$ <manual3:cohort>

== Finite 16-Draw Preparation Ensemble and Producer Parity <manual3:subsec:ensemble-law>

#aod-paragraph[Setup.]
Each diatomic target in `manual3/data/cases/molecular_case_registry_live.csv`—homonuclear `H2-two-center` ($""^1 upright("H") + ""^1 upright("H")$), heteroisotopic `HD-two-center` ($""^1 upright("H") + ""^2 upright("H")$), and heteronuclear `LiH-two-center` ($""^7 upright("Li") + ""^1 upright("H")$)—is declared in an immutable zero-float JSON specification under `manual3/data/cases/` with $N = 16$ equiprobable preparation draws (`weight = 1/16` per path): four kinematic/window regimes (`convergent_mid`, `convergent_offset`, `wide_window_censored`, `divergent_noncontact`) crossed with two chiral polarity pairs (`(+1,-1)`, `(+1,+1)`) and two deterministic non-backtracking $Q_4$ seed pairs (`(17,31)`, `(23,41)`).

#aod-paragraph[Derivation.]
For any observable $Y(d)$ evaluated on draw $d in {0, dots.h, 15}$ with exact rational path mass $w_d = 1 slash 16$, the finite ensemble expectation and outcome-bin probability mass are evaluated without floating-point rounding as

$ bb(E)[Y] = sum_(d = 0)^(15) w_d med Y(d) in bb(Q), wide bb(P)[cal(O) = b] = sum_(d : cal(O)(d) = b) w_d in bb(Q), wide sum_(b) bb(P)[cal(O) = b] = 1. $ <eq:manual3-exact-ensemble>

Both the compiled pure-#raw("num") #raw("manual3-engine") (`cli.dec` + `molecular_calculus.dec`) and the independent `sympy.Rational` enumerator (`manual3/evidence/analyze_molecular_ensemble.py`) dynamically parse `ensemble_declaration` from `manual3/data/cases/*.json`—diagnosing any unsupported field—and evaluate #eqnref("eq:manual3-exact-ensemble") with $100%$ parity across all $48 slash 48$ full keyed draw records and $51 slash 51$ observer-on/off passivity checks (#tabref("tab:manual3-ensemble-summary"), #figref("fig:manual3-ensemble")).

== Species-Resolved Contact Outcomes vs. Physical Formation Dispositions <manual3:subsec:species-dispositions>

#aod-paragraph[Specialization.]
Separating supported passive chamber-window observables from structurally disabled formation detection yields exact, non-conflated results across all three cases:
1. *Supported contact, flux & censoring partition vs. disabled outer-closure bin:* Across `d0..d15`, every species yields exact rational window masses $bb(P)[upright("no_contact_in_window")] = 1 slash 4$ (`d12..d15`), $bb(P)[upright("contact_without_certified_closure")] = 1 slash 2$ (`d0..d7`, split evenly into $1 slash 4$ antiparallel resonant contact with mean $5 slash 2$ contacts and $1 slash 4$ parallel chiral passage with $0$ resonant contacts), and $bb(P)[upright("right_censored")] = 1 slash 4$ (`d8..d11`, censored at cut $16$). Because distinct carrier IDs hold shared-support transfer off by setup and no independent joint outer-closure detector is coupled, $bb(P)[upright("witnessed_outer_closure")] = 0 slash 1$ is paired with `formation_detector_state = "disabled_pending_shared_support_and_independent_outer_closure"` and `empirical_formation_frequency: null` rather than interpreted as an empirical zero rate.
2. *Asymmetric carrier-load shedding & returns:* Mean shedding-active ticks scale monotonically with declared carrier shell load—`38` (`H2-two-center`), `39` (`HD-two-center`), and `40` (`LiH-two-center`)—while mean individual $Q_4$ returns evaluate to $5 slash 4$ (`H2`, `HD`) and $7 slash 8$ (`LiH` under `hinge_after = 3` on Center Li).
3. *Physical formation dispositions (`missing_premise`):* All three physical formation claims remain `missing_premise` with `outer_certificate: null`. Establishing physical molecular formation requires `two_replayable_atomic_histories`, a `joint_raw_route` capable of shared-support transfer, and an independently witnessed outer closure (`Cert(C_outer)`); for `LiH-two-center`, $""^7 upright("Li")$ additionally inherits Manual Volume II's explicit `HOLD_MATTER_I_FULL_NUCLEAR_CHAIN_WITNESS` gate for $A = 7 gt.eq 3$ (#tabref("tab:manual3-constituents")). External spectroscopic constants remain withheld (`observation_map: null`).

#figure(
  kind: table, [
#manual3-csv-table(
  "/manual3/data/cases/diatomic_ensemble_summary.csv",
  columns: (0.95fr, 0.48fr, 0.52fr, 0.52fr, 0.52fr, 0.58fr, 0.58fr, 0.56fr, 0.52fr, 0.86fr, 1.55fr),
  align: (left, right, center, center, center, center, center, center, right, center, left),
  size: 6.4pt,
  inset: (x: 2.0pt, y: 2.3pt),
  headers: (
    [Case ID], [$N$], [$p_(upright("no"))$], [$p_(upright("nc"))$], [$p_(upright("cen"))$], [$p_(upright("out"))$], [$bb(E)[C_(upright("anti"))]$], [$bb(E)[R_(Q_4)]$], [$bb(E)[S_(upright("shd"))]$], [Formation], [Earliest missing premise],
  ),
  cells: (
    (kind: "raw", col: "case_id"),
    (kind: "minus", col: "draw_count"),
    (kind: "raw", col: "p_no_contact"),
    (kind: "raw", col: "p_contact_nonclosing"),
    (kind: "raw", col: "p_right_censored"),
    (kind: "raw", col: "p_outer_closure"),
    (kind: "raw", col: "mean_res_antiparallel"),
    (kind: "raw", col: "mean_returns"),
    (kind: "raw", col: "mean_shed_events"),
    (kind: "raw", col: "formation_disposition"),
    (kind: "raw-wrap", col: "earliest_missing_premise"),
  ),
)
  ],
  caption: [Exact 16-draw ensemble summary for `H2-two-center`, `HD-two-center`, and `LiH-two-center` verified identically by `manual3-engine` and `analyze_molecular_ensemble.py` (`diatomic_ensemble_summary.csv`; all 48 paths satisfy `all_passivity_ok = 1` and `any_shared_12 = 0`).],
) <tab:manual3-ensemble-summary>

#figure(
  kind: image,
  include "../figures/fig_02_diatomic_ensemble_and_surface_flux.typ",
  caption: [Same-preparation outcome probabilities (`d0..d15`) and species-resolved shedding, antiparallel contact, and $Q_4$ return expectations from `diatomic_ensemble_summary.csv`.],
) <fig:manual3-ensemble>

#aod-paragraph[Falsification.]
Any discrepancy between `manual3-engine` and `analyze_molecular_ensemble.py` on any of the $48$ path rows in `diatomic_ensemble_paths.csv`, any fabricated non-null `signed_residual` against external diatomic catalogs prior to native outer closure, or any silent omission of `HOLD_MATTER_I_FULL_NUCLEAR_CHAIN_WITNESS` on $""^7 upright("Li")$ falsifies this cohort analysis.

#aod-provenance[#mainequation("main:eq:fusion-closure")\; #mainequation("main:eq:cluster-chiral-parity-split")\; #mainsection("main:subsec:external-comparison-quarantine")\; #eqnref("eq:manual3-exact-ensemble")\; #tabref("tab:manual3-ensemble-summary")\; #figref("fig:manual3-ensemble").]

#aod-literature-note[Upstream H/D/T and $""^7 upright("Li")$ ledger records: Poyau #aod-cite("aod-manual2"). Quarantined external diatomic constants and variational $upright("H")_2$ reference (withheld prior to native closure): Huber & Herzberg #aod-cite("huber-herzberg-1979")\; Kołos & Wolniewicz #aod-cite("kolos-wolniewicz-1968").]
