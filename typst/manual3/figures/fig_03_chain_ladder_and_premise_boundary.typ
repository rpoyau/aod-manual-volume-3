// Pure-vector live-CSV figure: Main §5.8 Fusion/Lift/Chain bookkeeping controls & Vol IV boundary.
#import "/typst/lib/aod_plots.typ": *
#import "../preamble.typ": mainequation, mainsection

#let fig-w = 15.0
#let fig-h = 9.4

#let ctrl-rows = csv("/manual3/data/cases/fusion_and_chain_controls.csv", row-type: dictionary)
#let by-id = (:)
#for r in ctrl-rows {
  by-id.insert(r.control_id, r)
}
#let f-imp = by-id.at("imposed_shared_channel_control")
#let f-non = by-id.at("nonclosing_contact_control")
#let c-ok = by-id.at("chain_link_dimer_to_trimer_bookkeeping")
#let c-bad = by-id.at("chain_link_without_lifted_admission_control")

#let xs = (1.0, 2.0, 3.0, 4.0)
#let load-ys = (
  float(f-imp.p_d_load),
  float(f-non.p_d_load),
  float(c-ok.p_d_load),
  float(c-bad.p_d_load),
)
#let cap-ys = (
  float(f-imp.c_close_bound),
  float(f-non.c_close_bound),
  float(c-ok.c_close_bound),
  float(c-bad.c_close_bound),
)

#aod-canvas(fig-w, fig-h)[
  #show raw: set text(size: 0.92em)
  #aod-box-tl(0.15, 0.15, 14.70, fig-h - 0.30, [], stroke: 0.85pt + aod-pal.axis, fill: white, radius: 2pt)
  #aod-figure-header(
    fig-w,
    [Bookkeeping Fusion/Chain Controls (`D0`) vs. Physical Formation & Open Volume IV Gates],
    subtitle: [Live CSV rows: `fusion_and_chain_controls.csv` (#mainsection("main:sec:fusion-closure-chain-reclosure") $op("Fuse")_B$, $op("Lift")$, & $L_(i,i+1)$ separation from observed products)],
    top-y: 0.24,
    pad-x: 0.35,
    title-size: 8.5pt,
    subtitle-size: 6.6pt,
    gap-cm: 0.12,
    rule: true,
  )

  #aod-box-tl(0.38, 1.40, 6.96, 6.72, [], stroke: 0.85pt + aod-pal.navy, fill: white, radius: 4pt)
  #aod-xy-plot(
    x0: 0.46,
    y0: 1.52,
    w: 6.80,
    h: 6.48,
    pad: (left: 1.02, right: 0.28, top: 0.72, bottom: 1.30),
    title: [(a) Rung load $P^D$ vs. closure bound $C_(upright("close"))$],
    title-size: 6.7pt,
    xlabel: [`D0` fixture controls (physical formation $= 0$)],
    ylabel: [Exact integer units],
    xlim: (0.4, 4.6),
    ylim: (0.0, 32.0),
    xticks: (
      (1.0, [Imposed \ $op("Fuse")_B$]),
      (2.0, [Nonclosing \ contact]),
      (3.0, [Admitted \ link]),
      (4.0, [Missing \ lift]),
    ),
    x-tick-dy: 0.36,
    xlabel-dy: 0.98,
    yticks: (0.0, 6.0, 12.0, 18.0, 24.0, 30.0),
    x-tick-size: 6.0pt,
    y-tick-size: 6.3pt,
    ylabel-dx: 0.74,
    grid-y: true,
    layers: (
      (
        type: "grouped-bars",
        xs: xs,
        group-w: 0.68,
        base: 0.0,
        series: (
          (ys: load-ys, fill: aod-pal.blue, stroke: 0.45pt + aod-pal.axis),
          (ys: cap-ys, fill: aod-pal.amber, stroke: 0.45pt + aod-pal.axis),
        ),
      ),
    ),
    legend: (
      pos: "top-left",
      col-w: 3.95,
      size: 6.0pt,
      items: (
        (kind: "patch", color: aod-pal.blue, label: [Rung/link load $P^D$ ($18, 9, 24, 12$)]),
        (kind: "patch", color: aod-pal.amber, label: [Closure bound $C_(upright("close"))$ ($12, 12, 18, 18$)]),
      ),
    ),
  )

  #aod-box-tl(7.52, 1.40, 7.10, 6.72, [], stroke: 0.85pt + aod-pal.purple, fill: aod-pal.tint-blue, radius: 4pt)
  #aod-text(11.07, 1.66, [*(b) Strict DAG gate ladder for molecular chaining*], size: 7.0pt, box-w: 6.80, box-h: 0.32)

  #aod-box-tl(
    7.72, 1.92, 6.70, 1.34,
    [#text(size: 5.9pt)[*Gate 1 — Constituent certificates (Manual II $arrow.r$ III):* \ Two distinct neutral atomic histories ($""^1 upright("H"), ""^2 upright("H"), ""^7 upright("Li")$). \ *Status:* `missing_premise` (`required_atomic_certificate_ref: null`).]],
    stroke: 0.75pt + aod-pal.crimson,
    fill: white,
    align-mode: left + horizon,
    inset: 3.8pt,
    leading: 0.34em,
  )
  #aod-arrow(11.07, 3.26, 11.07, 3.48, stroke: 0.85pt + aod-pal.navy)
  #aod-box-tl(
    7.72, 3.50, 6.70, 1.34,
    [#text(size: 6.0pt)[*Gate 2 — Dimer outer closure (#mainequation("main:eq:fusion-closure")):* \ Joint walk with shared $1":"2$ transfer & later $op("Cert")(C_(upright("outer")))$. \ `D0` fixture: $R D_(upright("fuse")) = #f-imp.rd_or_window$, $S = +#f-imp.residual$ (preset return rejected as product).]],
    stroke: 0.75pt + aod-pal.blue,
    fill: white,
    align-mode: left + horizon,
    inset: 3.8pt,
    leading: 0.34em,
  )
  #aod-arrow(11.07, 4.84, 11.07, 5.06, stroke: 0.85pt + aod-pal.navy)
  #aod-box-tl(
    7.72, 5.08, 6.70, 1.34,
    [#text(size: 6.0pt)[*Gate 3 — Exoshedding lift & next link (#mainequation("main:eq:lifted-support-admission")):* \ Route $X_(upright("exo")) = #c-ok.x_shed_or_lift > 0$ via $H T(K; B_(r+1))$ at cut $#c-ok.rd_or_window > 24$. \ Unadmitted lift rejected ($Delta_(upright("link")) = #c-bad.residual$).]],
    stroke: 0.75pt + aod-pal.teal,
    fill: aod-pal.tint-green,
    align-mode: left + horizon,
    inset: 3.8pt,
    leading: 0.34em,
  )
  #aod-arrow(11.07, 6.42, 11.07, 6.64, stroke: 0.85pt + aod-pal.slate)
  #aod-box-tl(
    7.72, 6.66, 6.70, 1.24,
    [#text(size: 6.0pt)[*Gate 4 — Biomolecular chaining & Volume IV boundary:* \ Subject scope held #raw("OPEN_BOUNDARY") until physical dimer and trimer certificates exist.]],
    stroke: 0.75pt + aod-pal.slate,
    fill: aod-pal.tint-gray,
    align-mode: left + horizon,
    inset: 3.8pt,
    leading: 0.34em,
  )

  #aod-box-tl(
    0.38, 8.30, 14.24, 0.82,
    [#text(size: 6.4pt, weight: "bold")[Firewall invariant: Every row in `fusion_and_chain_controls.csv` carries `is_physical_formation = 0`; bookkeeping `AwFold` fixtures never substitute for walk-witnessed molecular formation.]],
    stroke: 0.85pt + aod-pal.navy,
    fill: aod-pal.tint-gray,
    radius: 3pt,
    inset: 4pt,
  )
]
