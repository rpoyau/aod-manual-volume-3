#import "../preamble.typ": *

= Scope, Constituent Firewall, and Evidence Classes <manual3:scope>

== Main/Manual III Ownership and Single-Copy Compiler Discipline <manual3:subsec:ownership>

#aod-paragraph[Setup.]
Manual Volume III (*Molecular Matter & Two-Center Handoff*, `rpoyau/aod-manual-volume-3`) is a downstream sector execution package paired against frozen Alpha$arrow.l.r$Omega Dynamics (*#box[A$Omega$D]*) Main (#mainequation("main:eq:null-axiom"), #mainequation("main:eq:first-anchor")) and constituent atomic records bound from Manual Volume II (`rpoyau/aod-manual-volume-2@3fb9a670`). Main owns all foundational distinctions, certified return rules (#mainequation("main:eq:return-identity")), curling-curl support polynomials (#mainequation("main:eq:curling-support-model")), finite Stokes identities (#mainequation("main:eq:b-scoped-stokes")), fusion closure (#mainequation("main:eq:fusion-closure")), exoshedding lift (#mainequation("main:eq:exoshedding-lift")), and link-closure ladder equations (#mainequation("main:eq:link-closure-ladder")). Volume III introduces zero ontological primitives, zero duplicate `dec/` compiler trees, and zero retrofitted molecular bond or attraction postulates.

#aod-paragraph[Derivation.]
Under Main's Directed Acyclic Graph (*DAG*) execution order (#mainsection("main:sec:fusion-closure-chain-reclosure")), a molecular dimer claim cannot be inferred from stoichiometric carrier sums, scalar reflection-duration matching, or preset stopping cuts. Admitting a fused molecular support from two distinct atomic histories $F$ and $G$ requires the ordered chain

$ hat(F) = op("Compress")(F), wide hat(G) = op("Compress")(G), wide op("Fuse")_B (F, G) := op("Close")_B (hat(F) med mu med hat(G)), $ <eq:manual3-fusion-gate>

where both inner compressions carry complete inner construction certificates before consumption and an independent outer return certificate $op("Cert")(C_(upright("outer")))$ binds both constituent identities at an integer cut strictly exceeding both inner completion cuts (#mainequation("main:eq:fold-outer-closure"), #mainequation("main:eq:fusion-closure")).

== Bound Manual II Constituent Handoff and Evidence Classes <manual3:subsec:constituents>

#aod-paragraph[Specialization.]
Every record in this volume is evaluated by the self-hosted pure-#raw("num") #raw("manual3-engine") (`manual3/dec/cli.dec` compiled via `-I "$AOD_ROOT"`) and assigned to one of four non-overlapping evidence classes:
1. *Exact internal & bookkeeping fixtures (#raw("D0")):* Zero-float integer and rational ($bb(Z) slash bb(Q)$) evaluations of constituent structural inventories, #mainsection("main:sec:fusion-closure-chain-reclosure") fusion/exoshedding/link-closure equations (`imposed_shared_channel_control`, `nonclosing_contact_control`, `chain_link_dimer_to_trimer_bookkeeping`, `chain_link_without_lifted_admission_control`), and parent digest tamper rejection (`VOL3-TAMPER-NEGATIVE`). Every bookkeeping fold carries `is_physical_formation = 0`.
2. *Declared two-carrier chamber simulations (#raw("S3 = true")):* Passive committed-edge chamber walks (`dec::stdlib::chamber::run_chamber_committed_edges`) and 16-draw exact ensembles (`manual3/evidence/analyze_molecular_ensemble.py`) testing two-center approach, midpoint surface $B_(upright("contact"))$ signed flux, chiral contact shedding, one-center-only $1":"2$ controls, and window-end right censoring under explicit downstream #raw("Choice M3-TwoCenterSandbox") (#secref("manual3:contact")).
3. *Honest missing-premise dispositions (#raw("missing_premise")):* Physical formation records for `H2-two-center`, `HD-two-center`, and `LiH-two-center` (#secref("manual3:cohort")), where upstream Manual II supplies static primary/companion ledger rows and preset-cut (`(fin_st.cursor + 1) + struct_rd`) conditional pilots rather than free-running atomic closure certificates (`required_atomic_certificate_ref: null`) or an unparameterized joint atomic-to-molecular raw walk (`outer_certificate: null`).
4. *Withheld external diatomic quarantine (#raw("Q_ext")):* External dissociation energies, equilibrium internuclear separations, and rovibrational constants remain strictly withheld (`observation_map: null`) prior to a walk-witnessed native molecular closure (#mainsection("main:subsec:external-comparison-quarantine")).

#figure(
  kind: table, [
#manual3-csv-table(
  "/manual3/data/cases/constituent_atomic_handoff.csv",
  columns: (0.58fr, 1.32fr, 0.72fr, 0.38fr, 0.44fr, 0.80fr, 0.56fr, 0.62fr, 0.82fr, 1.58fr),
  align: (center, left, center, center, center, center, right, right, right, left),
  size: 6.5pt,
  inset: (x: 2.4pt, y: 2.3pt),
  headers: (
    [ID], [Manual II source], [Row key], [$Z$], [$A$], [$(n_(33),n_(34),n_(12))$], [$Pi_(upright("tot"))$], [$R D_(upright("core"))$], [M2 preset cut], [Upstream certificate / gate status],
  ),
  cells: (
    (kind: "raw", col: "constituent_id"),
    (kind: "raw-wrap", col: "source_file"),
    (kind: "raw", col: "source_row_key"),
    (kind: "minus", col: "z"),
    (kind: "minus", col: "mass_a"),
    (kind: "raw", col: "inventory_tuple"),
    (kind: "minus", col: "pi_total"),
    (kind: "minus", col: "rd_core_min"),
    (kind: "minus", col: "m2_coupled_outer_commit"),
    (kind: "raw-wrap", col: "hold_or_gate"),
  ),
)
  ],
  caption: [Immutable atomic constituent records bound by SHA-256 and Git blob digest from `rpoyau/aod-manual-volume-2@3fb9a670` (`constituent_atomic_handoff.csv`; all four carry `free_run_atomic_cert = null`).],
) <tab:manual3-constituents>

#aod-paragraph[Falsification.]
Any local mutation of the 60 frozen paired Main files, any vendored `dec/` tree inside `aod-manual-volume-3`, any unrejected corruption of a bound Manual II constituent SHA-256 or Git blob digest, any IEEE-754 floating-point token in `manual3/dec/*.dec` or `manual3/data/cases/*.json`, or any promotion of a preset/bookkeeping return to an observed physical molecule falsifies this volume (#appref("manual3:app:verification")).

#aod-provenance[#mainequation("main:eq:null-axiom")\; #mainequation("main:eq:first-anchor")\; #mainequation("main:eq:return-identity")\; #mainequation("main:eq:curling-support-model")\; #mainequation("main:eq:b-scoped-stokes")\; #mainequation("main:eq:fusion-closure")\; #mainsection("main:subsec:external-comparison-quarantine")\; #tabref("tab:manual3-constituents").]

#aod-literature-note[Epistemic protocol: Poyau #aod-cite("af-protocol"). Finite discrete Stokes calculus: Poyau #aod-cite("afc-paper"). Paired #box[A$Omega$D] Main treatise: Poyau #aod-cite("aod-main"). Upstream elementary ledger: Poyau #aod-cite("aod-manual2").]
