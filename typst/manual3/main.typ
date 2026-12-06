// Native Typst Manual Volume III publication driver: Molecular Matter & Two-Center Handoff.
#import "preamble.typ": *
#show: aod-manual3-doc

#page(numbering: none)[
  #v(1fr)
  #align(center)[
    #text(size: 17pt)[Alpha$arrow.l.r$Omega Dynamics (#box[A$Omega$D])]
    #v(0.35em)
    #text(size: 14pt)[The Hidden Temporal Dynamics of Stokes]
    #v(0.45em)
    #text(size: 12pt, style: "italic")[The Art Of The Leprechaun: Fractal Calculus – #SADARop]
    #v(0.65em)
    #text(size: 12pt)[43 $""^(circle.tiny)upright("c")$]
    #v(0.35em)
    #text(size: 14pt)[Manual Volume III — Molecular Matter & Two-Center Handoff]
    #v(0.30em)
    #text(size: 10.5pt)[Two-Center Contact Audits, Shared $1":"2$ Channel Tests, Diatomic Ensembles & Link-Closure Controls]
    #v(0.45em)
    #text(size: 12pt)[#AODDocumentAuthor]
    #v(0.25em)
    #text(size: 10pt)[#AODDocumentDate]
    #v(0.55em)
    #math.equation(block: true, numbering: none, $ A scripts(arrow.l.r)_mu Omega med arrow.l.r.long med Omega scripts(arrow.l.r)_mu A $)
    #v(1.35em)
    #text(size: 10pt, style: "italic")[Epitaph]
    #v(0.2em)
    #math.equation(block: true, numbering: none, $ cal(N) equiv infinity wide cal(N) arrow.r cal(N) arrow.r cal(N) equiv cal(N) $)
    #text(size: 10pt, style: "italic")[Comprehension, cooperation, and presence are not prerequisites of AFC.]
    #v(0.2em)
    #text(size: 10pt, style: "italic")[Nuff said.]
  ]
  #v(2fr)
]
#counter(page).update(1)

#outline(title: "Contents", depth: 3, indent: 1.5em)

#include "sections/00_scope.typ"
#include "sections/01_two_center_contact_and_shared_channel.typ"
#include "sections/02_diatomic_cohort_h2_hd_lih.typ"
#include "sections/03_chain_link_ladder_and_open_vol4.typ"
#include "sections/09_molecular_case_registry.typ"

#aod-start-appendix()
#set heading(numbering: aod-appendix-numbering)
#include "appendices/A_dec_and_sympy_verification.typ"

#aod-render-bibliography(title: "References")
