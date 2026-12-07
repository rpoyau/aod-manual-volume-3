// Pure-vector live-CSV figure: Diatomic 16-draw ensemble bins & boundary shedding/return expectations.
#import "/typst/lib/aod_plots.typ": *

#let fig-w = 15.0
#let fig-h = 9.4

#let parse-rat(s) = {
  let parts = s.split("/")
  if parts.len() == 2 {
    float(parts.at(0)) / float(parts.at(1))
  } else {
    float(s)
  }
}

#let sum-rows = csv("/manual3/data/cases/diatomic_ensemble_summary.csv", row-type: dictionary)
#let r-h2 = sum-rows.at(0)
#let r-hd = sum-rows.at(1)
#let r-lih = sum-rows.at(2)

#let bin-xs = (1.0, 2.0, 3.0, 4.0)
#let bin-ys = (
  parse-rat(r-h2.p_no_contact),
  parse-rat(r-h2.p_contact_nonclosing),
  parse-rat(r-h2.p_right_censored),
  parse-rat(r-h2.p_outer_closure),
)

#let sp-xs = (1.0, 2.0, 3.0)
#let shed-ys = (
  parse-rat(r-h2.mean_shed_events),
  parse-rat(r-hd.mean_shed_events),
  parse-rat(r-lih.mean_shed_events),
)
#let ret10-ys = (
  parse-rat(r-h2.mean_returns) * 10.0,
  parse-rat(r-hd.mean_returns) * 10.0,
  parse-rat(r-lih.mean_returns) * 10.0,
)
#let res10-ys = (
  parse-rat(r-h2.mean_res_antiparallel) * 10.0,
  parse-rat(r-hd.mean_res_antiparallel) * 10.0,
  parse-rat(r-lih.mean_res_antiparallel) * 10.0,
)

#aod-canvas(fig-w, fig-h)[
  #show raw: set text(size: 0.92em)
  #aod-box-tl(0.15, 0.15, 14.70, fig-h - 0.30, [], stroke: 0.85pt + aod-pal.axis, fill: white, radius: 2pt)
  #aod-figure-header(
    fig-w,
    [Same-Preparation Diatomic Ensemble Outcomes & Carrier-Load Shedding Contrast],
    subtitle: [Live CSV rows: `diatomic_ensemble_summary.csv` & `diatomic_ensemble_paths.csv` ($48$ exact paths, weight $1 slash 16$)],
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
    pad: (left: 1.05, right: 0.28, top: 0.72, bottom: 1.28),
    title: [(a) Exact 16-draw window outcome mass ($bb(Q)$)],
    title-size: 6.7pt,
    xlabel: [Window disposition bin across `d0..d15`],
    ylabel: [Exact probability mass],
    xlim: (0.4, 4.6),
    ylim: (0.0, 0.65),
    xticks: (
      (1.0, [No \ contact]),
      (2.0, [Contact \ nonclosing]),
      (3.0, [Right \ censored]),
      (4.0, [Outer \ closure]),
    ),
    x-tick-dy: 0.36,
    xlabel-dy: 0.96,
    yticks: ((0.0, [$0$]), (0.25, [$1 slash 4$]), (0.50, [$1 slash 2$])),
    x-tick-size: 6.0pt,
    y-tick-size: 6.3pt,
    ylabel-dx: 0.76,
    grid-y: true,
    layers: (
      (
        type: "bars",
        xs: bin-xs,
        ys: bin-ys,
        bar-w: 0.56,
        fills: (aod-pal.slate, aod-pal.blue, aod-pal.amber, aod-pal.green),
        stroke: 0.5pt + aod-pal.axis,
        value-labels: ([$1 slash 4$], [$1 slash 2$], [$1 slash 4$], [$0 slash 1$]),
      ),
    ),
  )

  #aod-box-tl(7.52, 1.40, 7.10, 6.72, [], stroke: 0.85pt + aod-pal.purple, fill: white, radius: 4pt)
  #aod-xy-plot(
    x0: 7.62,
    y0: 1.52,
    w: 6.90,
    h: 6.48,
    pad: (left: 1.02, right: 0.28, top: 0.72, bottom: 1.28),
    title: [(b) Species means: shed ticks, returns, & contacts],
    title-size: 6.7pt,
    xlabel: [Diatomic cohort (`H2`, `HD`, `LiH` two-center cases)],
    ylabel: [Exact expectation],
    xlim: (0.4, 3.6),
    ylim: (0.0, 56.0),
    xticks: (
      (1.0, [`H2` \ $(1,1)$]),
      (2.0, [`HD` \ $(1,2)$]),
      (3.0, [`LiH` \ $(3,1)$]),
    ),
    x-tick-dy: 0.36,
    xlabel-dy: 0.96,
    yticks: (0.0, 12.0, 25.0, 38.0, 50.0),
    x-tick-size: 6.1pt,
    y-tick-size: 6.3pt,
    ylabel-dx: 0.74,
    grid-y: true,
    layers: (
      (
        type: "grouped-bars",
        xs: sp-xs,
        group-w: 0.72,
        base: 0.0,
        series: (
          (ys: shed-ys, fill: aod-pal.navy, stroke: 0.45pt + aod-pal.axis),
          (ys: res10-ys, fill: aod-pal.crimson, stroke: 0.45pt + aod-pal.axis),
          (ys: ret10-ys, fill: aod-pal.teal, stroke: 0.45pt + aod-pal.axis),
        ),
      ),
    ),
    legend: (
      pos: "top-left",
      col-w: 4.15,
      size: 6.0pt,
      items: (
        (kind: "patch", color: aod-pal.navy, label: [Mean shed ticks ($38, 39, 40$)]),
        (kind: "patch", color: aod-pal.crimson, label: [$10 times$ antiparallel contacts ($25$)]),
        (kind: "patch", color: aod-pal.teal, label: [$10 times$ individual $Q_4$ returns]),
      ),
    ),
  )

  #aod-box-tl(
    0.38, 8.30, 14.24, 0.82,
    [#text(size: 6.4pt, weight: "bold")[Producer parity: Pure-#raw("num") #raw("manual3-engine") and independent `sympy.Rational` enumerator match on all $48 slash 48$ 64-bit digests; `p_outer_closure = 0/1` across all three species.]],
    stroke: 0.85pt + aod-pal.navy,
    fill: aod-pal.tint-gray,
    radius: 3pt,
    inset: 4pt,
  )
]
