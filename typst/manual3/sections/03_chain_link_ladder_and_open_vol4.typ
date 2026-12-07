#import "../preamble.typ": *

= Link-Closure Ladder Controls and Open Volume IV Boundary <manual3:chain-ladder>

== Bookkeeping Fusion, Exoshedding Lift, and Link-Closure Equations <manual3:subsec:ladder-equations>

#aod-paragraph[Setup.]
While physical $upright("H")_2$, $upright("HD")$, and $upright("LiH")$ formation remains held on upstream free-running constituent certificates and a joint raw walk (#secref("manual3:cohort")), Manual Volume III verifies the exact arithmetic and rejection gates of #mainsection("main:sec:fusion-closure-chain-reclosure") (#mainsection("main:subsec:fusion-closure"), #mainsection("main:subsec:exoshedding-lift"), #mainsection("main:subsec:link-closure-ladder")) via explicitly labeled `D0` bookkeeping fixtures (`control-imposed-fusion-and-chain-ladder.json`, `is_physical_formation = 0`).

#aod-paragraph[Derivation.]
For two compressed inner forms $hat(F), hat(G)$ with branch supports $Pi^-_(hat(F)) (B), Pi^+_(hat(G)) (B)$ and hinge $H_(mu, hat(F), hat(G)) (B)$, the fusion reflection duration (#mainequation("main:eq:fusion-branch-hinge-duration")), rung residual (#mainequation("main:eq:fusion-rung-residual")), and sheddic surplus (#mainequation("main:eq:fusion-rung-shedding-surplus")) satisfy

$ R D_(upright("fuse")) (F, G; B) &= Pi^-_(hat(F)) (B) + H_(mu, hat(F), hat(G)) (B) + Pi^+_(hat(G)) (B), \
  S_(n + 1) &= P^D_(n + 1) - C_(upright("close"), n + 1), wide X_(upright("shedding"), n + 1) = max(0, S_(n + 1)). $ <eq:manual3-rung-audit>

Advancing from a closed dimer at scope $B_r$ (completion cut $k_1$) to a next molecular chain link at scope $B_(r + 1)$ requires both (i) nonzero exoshedding lift $K^(r + 1)_(upright("prop")) = op("Lift")_(B_r arrow.r B_(r + 1)) (X_(upright("exo"), r))$ admitted via $H T(K; B_(r + 1))$ (#mainequation("main:eq:exoshedding-lift"), #mainequation("main:eq:lifted-support-admission")) and (ii) an independent higher-scope closure $L_(i, i + 1) = op("Close")_(B_(i, i + 1)) (hat(F)_i med mu med hat(F)_(i + 1))$ at cut $k_2 > k_1$ with nonnegative link residual $Delta_(upright("link")) = P^D_(upright("link")) - C_(upright("close,link"))$ (#mainequation("main:eq:higher-scope-fusion"), #mainequation("main:eq:link-closure-ladder"), #mainequation("main:eq:link-closure-residual")).

== Positive Bookkeeping Fixtures, Negative Rejection Controls, and Volume IV Scope <manual3:subsec:ladder-controls>

#aod-paragraph[Specialization.]
Evaluating all eight control rows in `fusion_and_chain_controls.csv` (#tabref("tab:manual3-chain-controls"), #figref("fig:manual3-chain-ladder")) establishes four strict boundaries:
1. *Imposed shared-channel fixture vs. physical product:* Binding two $1":"2$ branch supports ($Pi^- = Pi^+ = 4, H_mu = 1 arrow.r R D_(upright("fuse")) = 9$, $P^D = 18, C_(upright("close")) = 12 arrow.r S = +6, X_(upright("shedding")) = 6$) with a fixture-supplied outer return at cut $19 > 18$ and scale $2 > 1$ passes bookkeeping fold verification (`bookkeeping_fold_admitted`), while `physical_claim_disposition` is strictly `rejected_preset_outer_return` (`is_physical_formation = 0`).
2. *Nonclosing contact rejection:* Removing the outer return trace and keeping cut $18 lt.eq 18$ with deficit load $P^D = 9 < 12$ ($S = -3$) is rejected (`bookkeeping_or_window_status = rejected`).
3. *Next-link lift gate:* Routing `X_exo = 6` from a bookkeeping dimer (cut $24$, scale $2$) through admitted $K^(3)_(upright("adm"))$ into higher-scope cut $28 > 24$ ($P^D_(upright("link")) = 24, C_(upright("close,link")) = 18, Delta_(upright("link")) = +6$) succeeds as a `D0` bookkeeping link, whereas withholding `lifted_support_admitted` and reusing cut $24$ (`chain_link_without_lifted_admission_control`, $Delta_(upright("link")) = -6$) is rejected at the link gate.
4. *Open Volume IV subject boundary:* Longer molecular chains and biomolecular polymers (*Matter III*) require physically witnessed dimer and trimer certificates as inputs; Volume IV's repository and subject boundary remain explicitly open (`volume4_biomolecular_scope_gate`).

#figure(
  kind: table, [
#manual3-csv-table(
  "/manual3/data/cases/fusion_and_chain_controls.csv",
  columns: (1.28fr, 0.82fr, 0.38fr, 0.45fr, 0.45fr, 0.48fr, 0.48fr, 0.96fr, 1.55fr),
  align: (left, center, center, right, right, right, right, center, left),
  size: 6.3pt,
  inset: (x: 1.9pt, y: 2.2pt),
  headers: (
    [Control ID], [Scope], [Phys.], [$R D slash omega$], [$P^D$], [$C_(upright("close"))$], [Res.], [Bookkeeping / window], [Gating rule],
  ),
  cells: (
    (kind: "raw-wrap", col: "control_id"),
    (kind: "raw", col: "scope_kind"),
    (kind: "minus", col: "is_physical_formation"),
    (kind: "minus", col: "rd_or_window"),
    (kind: "minus", col: "p_d_load"),
    (kind: "minus", col: "c_close_bound"),
    (kind: "minus", col: "residual"),
    (kind: "raw-wrap", col: "bookkeeping_or_window_status"),
    (kind: "wrap", col: "gating_rule"),
  ),
)
  ],
  caption: [Chamber negative controls (`S3`), #mainsection("main:sec:fusion-closure-chain-reclosure") fusion/lift/link bookkeeping fixtures (`D0`), and the open Volume IV boundary gate verified by `manual3-engine` (`fusion_and_chain_controls.csv`).],
) <tab:manual3-chain-controls>

#figure(
  kind: image,
  include "../figures/fig_03_chain_ladder_and_premise_boundary.typ",
  caption: [Bookkeeping fusion/link load vs. closure bounds and the four-stage DAG prerequisite ladder separating `D0` fixtures from physical dimer/chain claims (`fusion_and_chain_controls.csv`).],
) <fig:manual3-chain-ladder>

#aod-paragraph[Falsification.]
Accepting `imposed_shared_channel_control` as a witnessed physical $upright("H")_2$ molecule, accepting a higher chain link when `lifted_support_admitted = 0` or $k_2 lt.eq k_1$, or claiming closed biomolecular coverage prior to binding Volume IV's drivers falsifies the chain-handoff contract.

#aod-provenance[#mainsection("main:subsec:fusion-closure")\; #mainsection("main:subsec:exoshedding-lift")\; #mainsection("main:subsec:link-closure-ladder")\; #mainequation("main:eq:fusion-branch-hinge-duration")\; #mainequation("main:eq:fusion-rung-residual")\; #mainequation("main:eq:fusion-rung-shedding-surplus")\; #mainequation("main:eq:lifted-support-admission")\; #mainequation("main:eq:link-closure-ladder")\; #mainequation("main:eq:link-closure-residual")\; #eqnref("eq:manual3-rung-audit")\; #tabref("tab:manual3-chain-controls")\; #figref("fig:manual3-chain-ladder").]

#aod-literature-note[Branch/hinge/branch fusion closure, exoshedding lift, and link-closure ladder: Poyau #aod-cite("aod-main"). Traceable modelling-choice and negative-control discipline: Poyau #aod-cite("af-protocol").]
