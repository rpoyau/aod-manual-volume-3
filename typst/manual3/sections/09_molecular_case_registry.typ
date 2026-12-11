#import "../preamble.typ": *

= Molecular Case, Control, and Premise Registry <manual3:registry>

== Live Verification Register (`VOL3` and `MOLECULE`) <manual3:subsec:live-register>

#aod-noteblock("Scope")[This registry binds every scaffold gate (`VOL3`), two-center physical formation record (`MOLECULE`), 16-draw ensemble audit, chamber control, and #mainsection("main:sec:fusion-closure-chain-reclosure") bookkeeping fixture in Manual Volume III to its support class, permanent #raw("S3") status, active disposition, and #raw("manual3-engine")-verified repository artifact.]

#figure(
  kind: table, [
#manual3-csv-table(
  "/manual3/data/cases/molecular_case_registry_live.csv",
  columns: (1.12fr, 0.58fr, 0.86fr, 0.34fr, 1.85fr, 0.78fr, 1.48fr),
  align: (left, center, center, center, left, center, left),
  size: 6.5pt,
  inset: (x: 2.0pt, y: 2.3pt),
  headers: (
    [Record ID], [Accept.], [Support class], [`S3`], [Active scope], [Disposition], [Verified artifact],
  ),
  cells: (
    (kind: "raw", col: "record_id"),
    (kind: "raw", col: "acceptance_id"),
    (kind: "raw", col: "support_class"),
    (kind: "minus", col: "s3_flag"),
    (kind: "wrap", col: "active_scope"),
    (kind: "raw", col: "disposition"),
    (kind: "raw-wrap", col: "verified_artifact"),
  ),
)
  ],
  caption: [Manual Volume III (`VOL3` and `MOLECULE`) live verification, simulation, and missing-premise registry reconstructed and checked byte-for-byte by `manual3-engine` (`molecular_case_registry_live.csv`).],
) <tab:manual3-registry>

#aod-provenance[#secref("manual3:scope")\; #secref("manual3:contact")\; #secref("manual3:cohort")\; #secref("manual3:chain-ladder")\; #appref("manual3:app:verification")\; #tabref("tab:manual3-registry").]
