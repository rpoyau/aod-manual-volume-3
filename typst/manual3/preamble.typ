// Manual Volume III (Matter II: Molecular Matter & Two-Center Handoff) native Typst preamble.
// Imports frozen Main schema from ../lib/aod_schema.typ without mutating Main.
#import "../lib/aod_schema.typ": *

#let _manual3-csv-path-re = regex("^/manual3/data/cases/[a-z0-9_]+\\.csv$")

#let manual3-csv-table(
  csv-path,
  columns: (),
  align: (),
  headers: (),
  cells: (),
  size: 7.2pt,
  inset: (x: 2.8pt, y: 2.5pt),
  column-gutter: 0pt,
  filter-col: none,
  filter-values: none,
) = {
  if type(csv-path) != str or csv-path.match(_manual3-csv-path-re) == none {
    panic("Disallowed CSV path in manual3-csv-table: " + repr(csv-path))
  }
  let raw-rows = csv(csv-path, row-type: dictionary)
  let rows = if filter-col != none and filter-values != none {
    raw-rows.filter(r => r.at(filter-col) in filter-values)
  } else {
    raw-rows
  }
  let eff-inset = if type(inset) == dictionary {
    (x: calc.max(2.4pt, inset.at("x", default: 2.8pt)), y: inset.at("y", default: 2.4pt))
  } else {
    inset
  }
  let eff-raw-size = calc.max(5.8pt, size * 0.88)
  let eff-sub-size = calc.max(5.8pt, size * 0.90)
  let eff-leading = if size <= 7.5pt { 0.40em } else { 0.44em }
  set text(size: size)
  show raw: set text(size: eff-raw-size)
  set par(justify: false, leading: eff-leading)
  table(
    columns: columns,
    align: align,
    inset: eff-inset,
    column-gutter: column-gutter,
    ..(if headers.len() > 0 { (table.header(toprule, ..headers, midrule),) } else { (toprule,) }),
    ..rows.map(r => cells.map(spec => _aod-render-csv-cell(r, spec, eff-sub-size))).flatten(),
    bottomrule,
  )
}

// Explicit AF Downstream Modelling Choice block (Choice D discipline, AF3)
#let aod-choice(choice-id, scope-text, body) = {
  block(
    width: 100%,
    above: 0.65em,
    below: 0.65em,
    inset: (x: 8pt, y: 6pt),
    stroke: (left: 2pt + black, top: 0.4pt + luma(140), right: 0.4pt + luma(140), bottom: 0.4pt + luma(140)),
    fill: luma(249),
    breakable: false,
  )[
    #text(size: 9.5pt)[*\[Scope: #scope-text\] Choice #choice-id.* #h(0.35em) #body]
  ]
}

#let aod-manual3-doc(body) = aod-document(
  title: "Alpha↔Omega Dynamics (AΩD) - Manual Volume III: Molecular Matter & Two-Center Handoff",
  author: AODDocumentAuthor,
  subject: "Manual Volume III: Molecular Matter; Two-Center Contact Audits, Shared 1:2 Channel Hypothesis, H2/HD/LiH Ensembles, and Link-Closure Ladder",
  keywords: (
    "Axiomatic Fundamentalism",
    "AFC",
    "AOD",
    "AΩD",
    "Stokes",
    "SADAR",
    "Manual Volume III",
    "Matter II",
    "Molecular Matter",
    "Declared Edge Computation",
    "Fusion Closure",
  ),
  bib-path: "/typst/manual3/refs.bib",
  is-manual: true,
  main-registry-path: "/typst/lib/main_registry.json",
  expected-main-digest: sys.inputs.at("expected_main_digest", default: none),
  body,
)
