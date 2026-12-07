#import "../preamble.typ": *

= Two-Center Contact Audits and Shared $1":"2$ Channel Hypothesis <manual3:contact>

== Midpoint Observation Surface $B_(upright("contact"))$ and Passive Committed-Edge Walk <manual3:subsec:midpoint-surface>

#aod-paragraph[Setup.]
Consider two distinguishable neutral hydrogen preparations (`H1_center_A` with `carrier_id = 101` and `H1_center_B` with `carrier_id = 102`, each bound to `(1,0,1)` in #tabref("tab:manual3-constituents")) placed in the finite integer lattice box $[0, 64]^3$ with shared midpoint observation region $B_(upright("contact")) = [28, 36]^3$, enclosing outer region $B_(upright("outer")) = [8, 56]^3$, outward boundary sign $+1$ on exit and $-1$ on entry, and finite integer cut window $omega = (0, 24]$.

#aod-choice("M3-TwoCenterSandbox", "Manual III conditional chamber projection")[
  In the absence of an upstream multi-constituent atomic-to-molecular raw stepper, each center's outer $1":"2$ boundary channel (`dimon_126`, $Pi = 4$, $R D^((1)) = 9$, $C_(upright("close")) = 12$) is evolved in `dec::stdlib::chamber::run_chamber_committed_edges` with shell count equal to active boundary multiplicity $E$ (`shells = 1` for $""^1 upright("H")$, `2` for $""^2 upright("H")$ core-loaded channel control, `3` for $""^7 upright("Li")$), contact Manhattan radius $r_c = 4$, and clock period $3$. Every output under this choice carries permanent #raw("S3 = true") sandbox qualification (`ModelProvenance::DeclaredSandboxNotS3Authenticated`).
]

#aod-paragraph[Derivation.]
Over each step $k arrow.r k + 1$ in $omega$, `run_chamber_committed_edges` advances the complete chamber state *before* invoking any passive sensor fold (#mainequation("main:eq:b-scoped-stokes")). Let $chi_(B)(p) in {0, 1}$ denote indicator membership in $B_(upright("contact"))$. The stepwise inward crossing count, outward crossing count, and oriented net crossing flux across $partial B_(upright("contact"))$ satisfy

$ d_(upright("in")) (k) = sum_(i in {L, R}) (1 - chi_B (p_i (k - 1))) chi_B (p_i (k)), wide d_(upright("out")) (k) = sum_(i in {L, R}) chi_B (p_i (k - 1)) (1 - chi_B (p_i (k))), $ <eq:manual3-step-crossings>

$ Phi_(partial B_(upright("contact"))) (omega) = sum_(k = 1)^(|omega|) (d_(upright("out")) (k) - d_(upright("in")) (k)) = N_(upright("out")) (omega) - N_(upright("in")) (omega), $ <eq:manual3-net-contact-flux>

while observer passivity requires exact byte-for-byte committed-edge identity between trace-enabled (`trace_on = 1`) and trace-disabled (`trace_on = 0`) runs:

$ op("SHA256") (Gamma_(upright("edges")) (omega; upright("trace") = 1)) = op("SHA256") (Gamma_(upright("edges")) (omega; upright("trace") = 0)). $ <eq:manual3-observer-passivity>

== Explicit Test of the Shared $1":"2$ Channel Hypothesis <manual3:subsec:shared-12-test>

#aod-paragraph[Specialization.]
For $upright("H")_2$, the *shared $1":"2$ channel* is tested as an explicit observable hypothesis rather than assumed as a bond postulate:
1. *Convergent approach and contact (`H2_antiparallel_rep` vs. `H2_parallel_control`, #figref("fig:manual3-h2-timeline")):* Starting from $x_L (0) = 26, x_R (0) = 38$ with $v_L = +1, v_R = -1$, both carriers cross inward into $B_(upright("contact"))$ at cut $k = 2$ ($N_(upright("in")) = 2$), enter mutual contact $d_1 (p_L, p_R) lt.eq 4$ across cuts $k = 4 dots.h 8$ (coinciding at $x = 32$ at $k = 6$), and exit $B_(upright("contact"))$ at $k = 11$ ($N_(upright("out")) = 2$, $Phi_(partial B_(upright("contact"))) = 0$). Antiparallel chirality $(+1, -1)$ registers $5$ resonant contact events, whereas parallel chirality $(+1, +1)$ traverses the identical geometric path with $0$ resonant contacts.
2. *Disabled formation-detector attribution vs. supported chamber observables:* Throughout $k = 0 dots.h 24$, carriers `101` and `102` preserve distinct lineage IDs by structural setup (`shared_12_lineage = 0`, `shared_12_channel_reached = 0`) and `outer_closure_witness` is not yet coupled to an independent joint closure detector (`outer_certificate: null`). Each trial therefore records `formation_detector_state = "disabled_pending_shared_support_and_independent_outer_closure"` (`empirical_formation_frequency: null`) rather than claiming a measured empirical formation frequency of zero, while contact crossings, oriented boundary flux, resonant contacts, and observer-on/off passivity remain supported observables.
3. *One-center-only & censoring controls:* Replacing Center B with a bare $3":"3$ core (`proton_336`, `control-one-center-12-channel.json`) isolates `one_center_only_12 = 1` with `shared_12_observed = 0`. Divergent velocities (`vx = (-1, +1)`) yield `no_contact_in_window` ($N_(upright("in")) = N_(upright("out")) = 0$), while wide-beam preparation $x(0) = (4, 60)$ clipped at cut $k = 16$ enters $B_(upright("outer"))$ ($N_(upright("in,outer")) = 2$) without reaching $B_(upright("contact"))$, yielding `right_censored` at cut $16$.

#figure(
  kind: image,
  include "../figures/fig_01_two_center_approach_and_flux.typ",
  caption: [Representative native two-center `H + H` approach, $B_(upright("contact"))$ crossings, and antiparallel vs. parallel contact count from `h2_approach_contact_timeline.csv` (`H2_antiparallel_rep`, `H2_parallel_control`).],
) <fig:manual3-h2-timeline>

#aod-paragraph[Falsification.]
Any difference in `chamber_state_digest` or committed-edge SHA-256 between `trace_on = 1` and `trace_on = 0` in #eqnref("eq:manual3-observer-passivity"), any claim that geometric overlap at $k = 6$ establishes shared $1":"2$ lineage when carrier IDs remain disjoint, or any omission of nonclosing and right-censored outcomes falsifies the observation lane.

#aod-provenance[#mainequation("main:eq:b-scoped-stokes")\; #mainequation("main:eq:hinge-chirality-flip")\; #mainsection("main:subsec:curling-curl-support-forms")\; #eqnref("eq:manual3-step-crossings")\; #eqnref("eq:manual3-net-contact-flux")\; #eqnref("eq:manual3-observer-passivity")\; #figref("fig:manual3-h2-timeline").]

#aod-literature-note[Discrete Stokes boundary accounting: Poyau #aod-cite("afc-paper"). Curling-curl $1":"2$ and $3":"3$ support forms: Poyau #aod-cite("aod-main").]
