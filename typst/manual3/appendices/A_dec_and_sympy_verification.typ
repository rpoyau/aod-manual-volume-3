#import "../preamble.typ": *

= Reproducible Clean-Checkout, Dual-Producer, and Tamper Verification <manual3:app:verification>

== Paired Main-First Compilation and Upstream `dec` Firewall <manual3:app:subsec:paired-build>

#aod-paragraph[Setup.]
`scripts/verify_manual3.py --aod-root "$AOD_ROOT" --manual2-root "$MANUAL2_ROOT" --outdir _build/manual3` executes the complete clean-checkout verification pipeline for `rpoyau/aod-manual-volume-3` without vendoring `dec/` or modifying any upstream repository.

#aod-paragraph[Derivation.]
First, `scripts/verify_foundation_binding.py` checks all $60$ frozen local Main files (`typst/main.typ`, `typst/lib/*`, `typst/sections/*`, `typst/appendices/*`, `figures_jpg/*`, `refs.bib`, `CANONICAL_VERSION.txt`) against `manual3/evidence/foundation_binding.json` and upstream `rpoyau/aod@e6723eb0`, records expected vs. observed Git `HEAD` and `HEAD^{tree}` independently (`git_checkout` vs. `exported_tree`, rejecting same-tree rebound commits by default), hashes all $22$ upstream `dec/` files while asserting `(root / "dec").exists() == False`, verifies the Stage-0 seed (`24521063...`) and Stage-2 self-hosted `dec` ELF64 digest (`edbd1b34...`), and checks SHA-256, Git blob OID, canonical row digests, compact `a;b;c:L` shorthand fields, and `constituent_atomic_handoff.csv` value parity across the $5$ bound Manual II files (`rpoyau/aod-manual-volume-2@0191ce4f`: `elements_1_118_primary_ledger.csv` with $118$ rows $Z = 1 dots.h 118$, `companion_and_target_isotopes.csv` with $10$ rows, `05_coupled_pilots_and_countermodel.dec`, `calculus.dec`, and `matter1_engine_report.json`).

== Deterministic Double Execution and Mandatory Tamper Rejection <manual3:app:subsec:tamper-control>

#aod-paragraph[Specialization.]
Second, `verify_manual3.py` compiles `manual3/dec/cli.dec` with `dec build -I "$AOD_ROOT"`, runs `dec_fmt check`, `dec_audit strict_num`, and `dec_audit pure_math`, executes `manual3-engine --check-data --verify-fixtures --check-zero-float` twice (`run1.json == run2.json`), runs `manual3/evidence/analyze_molecular_ensemble.py --verify-against-csv --verify-against-native-report _build/manual3/engine_run1.json --self-test` to confirm $48 slash 48$ exact keyed-draw parity and `51/51` passivity checks (complemented by `pytest` live `seed` and `window_ticks` perturbation challenges), compiles `typst/main.typ` *before* `typst/manual3/main.typ` twice (`pub1/` vs. `pub2/`) with `dec_audit_pdf` zero-raster verification, and executes a mandatory negative tamper control in an isolated temporary directory by corrupting a copied parent constituent file and proving that `verify_manual3.py` exits nonzero and rejects the tampered input.

#aod-paragraph[Falsification.]
Any run-to-run drift between `run1.json` and `run2.json` or between `pub1/manual3.pdf` and `pub2/manual3.pdf`, any raster `/Subtype /Image` stream in `manual3.pdf`, or a zero exit code on the corrupted-parent-digest control falsifies the `VOL3` scaffold gate.

#aod-provenance[#secref("manual3:scope")\; #secref("manual3:registry")\; #mainappendix("main:app:curling-curls").]
