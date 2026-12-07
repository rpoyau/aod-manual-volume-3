// Pure-vector live-CSV figure: Two-center H + H approach/contact timeline & midpoint B_contact flux.
#import "/typst/lib/aod_plots.typ": *

#let fig-w = 15.0
#let fig-h = 9.4

#let all-rows = csv("/manual3/data/cases/h2_approach_contact_timeline.csv", row-type: dictionary)
#let anti-rows = all-rows.filter(r => r.trace_id == "H2_antiparallel_rep")
#let par-rows = all-rows.filter(r => r.trace_id == "H2_parallel_control")

#let cuts = anti-rows.map(r => float(r.cut))
#let x-left = anti-rows.map(r => float(r.x_left))
#let x-right = anti-rows.map(r => float(r.x_right))
#let d-man = anti-rows.map(r => float(r.manhattan_dist))

#let cum-in = anti-rows.map(r => float(r.cum_inward))
#let cum-out = anti-rows.map(r => float(r.cum_outward))
#let res-anti = anti-rows.map(r => float(r.cum_resonant_contacts))
#let res-par = par-rows.map(r => float(r.cum_resonant_contacts))

#aod-canvas(fig-w, fig-h)[
  #show raw: set text(size: 0.92em)
  #aod-box-tl(0.15, 0.15, 14.70, fig-h - 0.30, [], stroke: 0.85pt + aod-pal.axis, fill: white, radius: 2pt)
  #aod-figure-header(
    fig-w,
    [Two-Center $"H" + "H"$ Approach, Midpoint $B_(upright("contact"))$ Crossings, & Chiral Contact Contrast],
    subtitle: [Live CSV rows: #raw("h2_approach_contact_timeline.csv") (`H2_antiparallel_rep` vs. `H2_parallel_control`, cuts $k = 0 dots.h 24$)],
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
    pad: (left: 1.05, right: 0.30, top: 0.72, bottom: 1.15),
    title: [(a) Positions $x_L (k), x_R (k)$ & separation $d_1 (k)$],
    title-size: 6.8pt,
    xlabel: [Integer chamber cut $k in (0, 24]$],
    ylabel: [Coordinate / Manhattan distance],
    xlim: (0.0, 24.0),
    ylim: (0.0, 60.0),
    xticks: (0.0, 4.0, 8.0, 12.0, 16.0, 20.0, 24.0),
    yticks: (0.0, 12.0, 28.0, 36.0, 48.0, 60.0),
    x-tick-size: 6.2pt,
    y-tick-size: 6.3pt,
    ylabel-dx: 0.78,
    grid-y: true,
    layers: (
      (type: "hline", y: 28.0, stroke: (paint: aod-pal.slate, thickness: 0.7pt, dash: "dashed")),
      (type: "hline", y: 36.0, stroke: (paint: aod-pal.slate, thickness: 0.7pt, dash: "dashed")),
      (type: "line", xs: cuts, ys: x-left, stroke: 1.25pt + aod-pal.blue),
      (type: "line", xs: cuts, ys: x-right, stroke: 1.25pt + aod-pal.orange),
      (type: "line", xs: cuts, ys: d-man, stroke: 1.2pt + aod-pal.teal),
    ),
    legend: (
      pos: "top-left",
      col-w: 3.65,
      size: 6.1pt,
      items: (
        (kind: "line", color: aod-pal.blue, label: [Center A $x_L (k)$ (`id=101`)]),
        (kind: "line", color: aod-pal.orange, label: [Center B $x_R (k)$ (`id=102`)]),
        (kind: "line", color: aod-pal.teal, label: [Separation $d_1 (k)$]),
      ),
    ),
  )

  #aod-box-tl(7.52, 1.40, 7.10, 6.72, [], stroke: 0.85pt + aod-pal.purple, fill: white, radius: 4pt)
  #aod-xy-plot(
    x0: 7.62,
    y0: 1.52,
    w: 6.90,
    h: 6.48,
    pad: (left: 1.05, right: 0.30, top: 0.72, bottom: 1.15),
    title: [(b) Cumulative $B_(upright("contact"))$ crossings & contacts],
    title-size: 6.8pt,
    xlabel: [Integer chamber cut $k in (0, 24]$],
    ylabel: [Cumulative count],
    xlim: (0.0, 24.0),
    ylim: (0.0, 7.2),
    xticks: (0.0, 4.0, 8.0, 12.0, 16.0, 20.0, 24.0),
    yticks: (0.0, 1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0),
    x-tick-size: 6.2pt,
    y-tick-size: 6.3pt,
    ylabel-dx: 0.74,
    grid-y: true,
    layers: (
      (type: "step", xs: cuts, ys: cum-in, stroke: 1.25pt + aod-pal.navy),
      (type: "step", xs: cuts, ys: cum-out, stroke: 1.25pt + aod-pal.amber),
      (type: "step", xs: cuts, ys: res-anti, stroke: 1.35pt + aod-pal.crimson),
      (type: "step", xs: cuts, ys: res-par, stroke: (paint: aod-pal.slate, thickness: 1.2pt, dash: "dashed")),
    ),
    legend: (
      pos: "top-left",
      col-w: 4.15,
      size: 6.0pt,
      items: (
        (kind: "line", color: aod-pal.navy, label: [Inward crossings ($N_(upright("in")) = 2$)]),
        (kind: "line", color: aod-pal.amber, label: [Outward crossings ($N_(upright("out")) = 2$)]),
        (kind: "line", color: aod-pal.crimson, label: [Antiparallel $(+1,-1)$ contacts ($5$)]),
        (kind: "line", color: aod-pal.slate, dash: "dashed", label: [Parallel $(+1,+1)$ contacts ($0$)]),
      ),
    ),
  )

  #aod-box-tl(
    0.38, 8.30, 14.24, 0.82,
    [#text(size: 6.4pt, weight: "bold")[Shared-channel test outcome: Both centers traverse $B_(upright("contact")) = [28,36]^3$ ($Phi_(partial B) = 0$) with $5$ resonant contacts under $(+1,-1)$, while `shared_12_lineage = 0` and `outer_closure_witness = 0` (`outer_certificate: null`).]],
    stroke: 0.85pt + aod-pal.navy,
    fill: aod-pal.tint-gray,
    radius: 3pt,
    inset: 4pt,
  )
]
