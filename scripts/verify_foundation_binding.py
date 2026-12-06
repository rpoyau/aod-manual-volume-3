#!/usr/bin/env python3
"""Verify or write the cryptographic SHA-256 and Git-blob foundation binding for Manual Volume III."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parents[1]

SCHEMA_VERSION = "aod.manual3.foundation-binding.v2"
UPSTREAM_AOD_COMMIT = "f52dabe6290f425ca58b994918c51a873be8495c"
UPSTREAM_AOD_TREE = "74610b1cb4f9fb3436f73bb3df9d6595c1f2b158"
UPSTREAM_AOD_DEC_COMMIT = "f8a01dd9e990ddb3d8339914828467b16ff2b46f"
UPSTREAM_AOD_DEC_TREE = "05435fb595957fb8eeaa48c56281e74b3d9688d2"
UPSTREAM_SELFHOST_DEC_SHA256 = "da9c8330a61b2b714fc9dfd06591a6f336f023abf114c0fcf69701639bba30dd"
UPSTREAM_MANUAL2_COMMIT = "e5008c3653b3a473ccd703f37940d3a2b3bcc2c3"
UPSTREAM_MANUAL2_TREE = "85180e133c25288142f0868194068b62af4cc861"

MANUAL2_CONSTITUENT_PATHS = (
    "manual2/data/m1/elements_1_118_primary_ledger.csv",
    "manual2/data/m1/companion_and_target_isotopes.csv",
    "manual2/dec/05_coupled_pilots_and_countermodel.dec",
    "manual2/dec/calculus.dec",
    "manual2/data/m1/matter1_engine_report.json",
)


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def git_blob_bytes(data: bytes) -> str:
    header = f"blob {len(data)}\0".encode("ascii")
    return hashlib.sha1(header + data).hexdigest()


def digests_for_file(path: Path) -> tuple[str, str, int]:
    data = path.read_bytes()
    return sha256_bytes(data), git_blob_bytes(data), len(data)


def probe_git_checkout(repo_root: Path) -> tuple[str, str | None, str | None]:
    """Independently probe observed Git HEAD and HEAD^{tree}, or classify as exported_tree when .git is absent."""
    if not (repo_root / ".git").exists():
        return "exported_tree", None, None
    head_proc = subprocess.run(
        ["git", "-C", str(repo_root), "rev-parse", "HEAD"],
        capture_output=True,
        text=True,
    )
    tree_proc = subprocess.run(
        ["git", "-C", str(repo_root), "rev-parse", "HEAD^{tree}"],
        capture_output=True,
        text=True,
    )
    if head_proc.returncode != 0 or tree_proc.returncode != 0:
        raise RuntimeError(
            f"Failed to probe Git HEAD / HEAD^{{tree}} under {repo_root}: "
            f"{head_proc.stderr.strip()} {tree_proc.stderr.strip()}"
        )
    return "git_checkout", head_proc.stdout.strip(), tree_proc.stdout.strip()


def summarize_checkout_kind(aod_kind: str, m2_kind: str) -> str:
    kinds = {k for k in (aod_kind, m2_kind) if k != "unchecked"}
    if not kinds:
        return "unchecked"
    if len(kinds) == 1:
        return next(iter(kinds))
    return "mixed"


def collect_frozen_main_files(root: Path) -> list[Path]:
    files: list[Path] = [
        root / "CANONICAL_VERSION.txt",
        root / "refs.bib",
        root / "typst" / "main.typ",
        root / "typst" / "preamble.typ",
        root / "typst" / "figure_inventory.json",
        root / "typst" / "lib" / "aod_schema.typ",
        root / "typst" / "lib" / "aod_plots.typ",
        root / "typst" / "lib" / "main_registry.json",
    ]
    files.extend(sorted((root / "typst" / "sections").glob("*.typ")))
    files.extend(sorted((root / "typst" / "appendices").glob("*.typ")))
    files.extend(sorted((root / "typst" / "lib" / "figures" / "main").glob("*.typ")))
    files.extend(sorted(p for p in (root / "figures_jpg").iterdir() if p.is_file()))
    return sorted(set(files), key=lambda p: p.relative_to(root).as_posix())


def collect_upstream_dec_files(aod_root: Path) -> list[Path]:
    files: list[Path] = [
        aod_root / "dec" / "BOOTSTRAP_SEED.json",
        aod_root / "dec" / "bootstrap.sh",
        aod_root / "dec" / "README.md",
        aod_root / "dec" / "src" / "dec.dec",
    ]
    files.extend(sorted((aod_root / "dec" / "stdlib").glob("*.dec")))
    files.extend(sorted((aod_root / "dec" / "tools").glob("dec_*.dec")))
    return sorted(set(files), key=lambda p: p.relative_to(aod_root).as_posix())


def compute_main_entries(root: Path) -> tuple[dict[str, str], dict[str, str], str]:
    if (root / "dec").exists():
        raise RuntimeError(
            f"Forbidden duplicate dec/ directory exists at {root / 'dec'}; dec/ belongs exclusively in upstream rpoyau/aod"
        )
    main_files = collect_frozen_main_files(root)
    sha_entries: dict[str, str] = {}
    blob_entries: dict[str, str] = {}
    for p in main_files:
        if not p.is_file():
            raise FileNotFoundError(f"Missing frozen local Main file: {p}")
        sha, blob, _ = digests_for_file(p)
        rel = p.relative_to(root).as_posix()
        sha_entries[rel] = sha
        blob_entries[rel] = blob
    reg = json.loads((root / "typst" / "lib" / "main_registry.json").read_text(encoding="utf-8"))
    return sha_entries, blob_entries, reg["main_sources_sha256"]


def compute_upstream_dec_entries(aod_root: Path) -> tuple[dict[str, str], dict[str, str], str]:
    if not (aod_root / "dec" / "src" / "dec.dec").is_file():
        raise FileNotFoundError(f"Upstream dec/src/dec.dec not found under aod_root={aod_root}")
    dec_files = collect_upstream_dec_files(aod_root)
    sha_entries: dict[str, str] = {}
    blob_entries: dict[str, str] = {}
    for p in dec_files:
        if not p.is_file():
            raise FileNotFoundError(f"Missing upstream dec/ file: {p}")
        sha, blob, _ = digests_for_file(p)
        rel = p.relative_to(aod_root).as_posix()
        sha_entries[rel] = sha
        blob_entries[rel] = blob
    seed = json.loads((aod_root / "dec" / "BOOTSTRAP_SEED.json").read_text(encoding="utf-8"))
    if seed.get("origin_commit") != UPSTREAM_AOD_DEC_COMMIT:
        raise ValueError(
            f"dec/BOOTSTRAP_SEED.json origin_commit {seed.get('origin_commit')!r} != {UPSTREAM_AOD_DEC_COMMIT!r}"
        )
    return sha_entries, blob_entries, seed["seed_elf64_sha256"]


def compute_manual2_entries(manual2_root: Path) -> tuple[dict[str, dict], dict[str, dict]]:
    file_entries: dict[str, dict] = {}
    for rel in MANUAL2_CONSTITUENT_PATHS:
        p = manual2_root / rel
        if not p.is_file():
            raise FileNotFoundError(f"Missing Manual II constituent file: {p}")
        sha, blob, nbytes = digests_for_file(p)
        file_entries[rel] = {
            "bytes": nbytes,
            "git_blob": blob,
            "sha256": sha,
        }

    primary_path = manual2_root / "manual2/data/m1/elements_1_118_primary_ledger.csv"
    with primary_path.open("r", encoding="utf-8", newline="") as f:
        primary_rows = list(csv.DictReader(f))
    if len(primary_rows) != 118:
        raise ValueError(f"Expected 118 rows in {primary_path}, got {len(primary_rows)}")
    z_list = [int(r["z"]) for r in primary_rows]
    if z_list != list(range(1, 119)):
        raise ValueError("Primary ledger Z sequence does not strictly match 1..118")

    comp_path = manual2_root / "manual2/data/m1/companion_and_target_isotopes.csv"
    with comp_path.open("r", encoding="utf-8", newline="") as f:
        comp_rows = list(csv.DictReader(f))
    if len(comp_rows) != 10:
        raise ValueError(f"Expected 10 rows in {comp_path}, got {len(comp_rows)}")

    primary_by_z = {int(r["z"]): r for r in primary_rows}
    comp_by_id = {r["isotope_id"]: r for r in comp_rows}

    def canon_row_sha(row: dict[str, str]) -> str:
        payload = json.dumps(row, sort_keys=True, separators=(",", ":")).encode("utf-8")
        return sha256_bytes(payload)

    h1 = primary_by_z[1]
    li7 = primary_by_z[3]
    h2 = comp_by_id["H-2"]
    h3 = comp_by_id["H-3"]

    row_entries = {
        "1H": {
            "coord0_ring": h1["coord0_ring"],
            "inventory_tuple": h1["inventory_tuple"],
            "mass_a": int(h1["mass_a"]),
            "nuclide_label": h1["nuclide_label"],
            "outer_seat_frac": h1["outer_seat_frac"],
            "pi_bound": int(h1["pi_bound"]),
            "pi_core": int(h1["pi_core"]),
            "rd_core_min": int(h1["rd_core_min"]),
            "row_sha256": canon_row_sha(h1),
            "shorthand_compact": h1["shorthand_compact"],
            "shorthand_full": h1["shorthand_full"],
            "source": "manual2/data/m1/elements_1_118_primary_ledger.csv#z=1",
            "z": 1,
        },
        "2H": {
            "coord0_ring": h2["coord0_ring"],
            "hyperfine_34_contrast": h2["hyperfine_34_contrast"],
            "inventory_tuple": h2["inventory_tuple"],
            "isotope_id": "H-2",
            "mass_a": int(h2["mass_a"]),
            "outer_seat_frac": h2["outer_seat_frac"],
            "record_role": h2["record_role"],
            "row_sha256": canon_row_sha(h2),
            "shorthand_compact": h2["shorthand_compact"],
            "source": "manual2/data/m1/companion_and_target_isotopes.csv#isotope_id=H-2",
            "z": int(h2["z"]),
        },
        "3H": {
            "coord0_ring": h3["coord0_ring"],
            "hyperfine_34_contrast": h3["hyperfine_34_contrast"],
            "inventory_tuple": h3["inventory_tuple"],
            "isotope_id": "H-3",
            "mass_a": int(h3["mass_a"]),
            "outer_seat_frac": h3["outer_seat_frac"],
            "record_role": h3["record_role"],
            "row_sha256": canon_row_sha(h3),
            "shorthand_compact": h3["shorthand_compact"],
            "source": "manual2/data/m1/companion_and_target_isotopes.csv#isotope_id=H-3",
            "z": int(h3["z"]),
        },
        "7Li": {
            "anchor_role": li7["anchor_role"],
            "coord0_ring": li7["coord0_ring"],
            "inventory_tuple": li7["inventory_tuple"],
            "mass_a": int(li7["mass_a"]),
            "nuclide_label": li7["nuclide_label"],
            "outer_seat_frac": li7["outer_seat_frac"],
            "pi_bound": int(li7["pi_bound"]),
            "pi_core": int(li7["pi_core"]),
            "rd_core_min": int(li7["rd_core_min"]),
            "rd_core_tree": int(li7["rd_core_tree"]),
            "row_sha256": canon_row_sha(li7),
            "shorthand_compact": li7["shorthand_compact"],
            "shorthand_full": li7["shorthand_full"],
            "source": "manual2/data/m1/elements_1_118_primary_ledger.csv#z=3",
            "z": 3,
        },
    }
    return file_entries, row_entries


def verify_case_constituent_row_digests(root: Path, m2_rows: dict[str, dict]) -> None:
    by_source = {v["source"]: v["row_sha256"] for v in m2_rows.values()}
    cases_dir = root / "manual3" / "data" / "cases"
    for cname in ("H2-two-center", "HD-two-center", "LiH-two-center"):
        cpath = cases_dir / f"{cname}.json"
        if not cpath.is_file():
            continue
        doc = json.loads(cpath.read_text(encoding="utf-8"))
        for inst in doc.get("proposed_neutral_instances", []):
            src_ref = inst.get("constituent_ledger_ref")
            got_sha = inst.get("constituent_row_sha256")
            if src_ref not in by_source:
                raise ValueError(f"FOUNDATION BINDING MISMATCH: unknown constituent_ledger_ref {src_ref!r} in {cpath}")
            if got_sha != by_source[src_ref]:
                raise ValueError(
                    f"FOUNDATION BINDING MISMATCH: {cname} instance {inst.get('instance_id')!r} "
                    f"constituent_row_sha256 {got_sha!r} != Manual II {by_source[src_ref]!r}"
                )


def verify_constituent_handoff_csv(handoff_csv: Path, manual2_root: Path, m2_rows: dict[str, dict]) -> None:
    import re

    calc_text = (manual2_root / "manual2" / "dec" / "calculus.dec").read_text(encoding="utf-8")

    def req_int(pattern: str, label: str) -> int:
        m = re.search(pattern, calc_text)
        if not m:
            raise ValueError(f"FOUNDATION BINDING MISMATCH: missing {label} assertion in manual2/dec/calculus.dec")
        return int(m.group(1))

    expected_by_id = {
        "1H": {
            "z": m2_rows["1H"]["z"],
            "mass_a": m2_rows["1H"]["mass_a"],
            "inventory_tuple": m2_rows["1H"]["inventory_tuple"],
            "shorthand_compact": m2_rows["1H"]["shorthand_compact"],
            "pi_core": m2_rows["1H"]["pi_core"],
            "pi_bound": m2_rows["1H"]["pi_bound"],
            "rd_core_min": m2_rows["1H"]["rd_core_min"],
            "struct_rd_m2": req_int(
                r"assert h1_n_s\.branch_b == 34 and h1_n_s\.structural_rd == (\d+)", "h1_n_s.structural_rd"
            ),
            "m2_coupled_outer_commit": req_int(r"h1_n_s\.outer_commit == (\d+)", "h1_n_s.outer_commit"),
        },
        "2H": {
            "z": m2_rows["2H"]["z"],
            "mass_a": m2_rows["2H"]["mass_a"],
            "inventory_tuple": m2_rows["2H"]["inventory_tuple"],
            "shorthand_compact": m2_rows["2H"]["shorthand_compact"],
            "rd_core_min": req_int(r"assert h2_c\.rd_core == (\d+)", "h2_c.rd_core"),
            "struct_rd_m2": req_int(
                r"assert d2_n_s\.branch_b == 102 and d2_n_s\.structural_rd == (\d+)", "d2_n_s.structural_rd"
            ),
            "m2_coupled_outer_commit": req_int(r"d2_n_s\.outer_commit == (\d+)", "d2_n_s.outer_commit"),
        },
        "3H": {
            "z": m2_rows["3H"]["z"],
            "mass_a": m2_rows["3H"]["mass_a"],
            "inventory_tuple": m2_rows["3H"]["inventory_tuple"],
            "shorthand_compact": m2_rows["3H"]["shorthand_compact"],
            "rd_core_min": req_int(r"assert h3_c\.rd_core == (\d+)", "h3_c.rd_core"),
            "struct_rd_m2": req_int(
                r"assert t3_n_s\.branch_b == 170 and t3_n_s\.structural_rd == (\d+)", "t3_n_s.structural_rd"
            ),
            "m2_coupled_outer_commit": req_int(r"t3_n_s\.outer_commit == (\d+)", "t3_n_s.outer_commit"),
        },
        "7Li": {
            "z": m2_rows["7Li"]["z"],
            "mass_a": m2_rows["7Li"]["mass_a"],
            "inventory_tuple": m2_rows["7Li"]["inventory_tuple"],
            "shorthand_compact": m2_rows["7Li"]["shorthand_compact"],
            "pi_core": m2_rows["7Li"]["pi_core"],
            "pi_bound": m2_rows["7Li"]["pi_bound"],
            "rd_core_min": m2_rows["7Li"]["rd_core_min"],
            "struct_rd_m2": req_int(
                r"assert li7_n\.branch_b == 374 and li7_n\.structural_rd == (\d+)", "li7_n.structural_rd"
            ),
            "m2_coupled_outer_commit": req_int(r"li7_n\.outer_commit == (\d+)", "li7_n.outer_commit"),
        },
    }
    if req_int(r"assert h1_c\.rd_core == (\d+)", "h1_c.rd_core") != expected_by_id["1H"]["rd_core_min"]:
        raise ValueError("FOUNDATION BINDING MISMATCH: Manual II 1H rd_core mismatch")

    case_rec_path = manual2_root / "manual2" / "evidence" / "applications" / "hydrogen_and_z1_z3_case_records.json"
    if case_rec_path.is_file():
        case_doc = json.loads(case_rec_path.read_text(encoding="utf-8"))
        by_case = {c["case_id"]: c for c in case_doc.get("cases", [])}
        case_map = {
            "1H": "1H-neutral-free-run",
            "2H": "2H-neutral-free-run",
            "3H": "3H-neutral-free-run",
            "7Li": "7Li-neutral",
        }
        for cid, cname in case_map.items():
            if cname in by_case:
                cut = by_case[cname]["native_observation"]["scheduled_outer_stopping_cut"]
                if cut != expected_by_id[cid]["m2_coupled_outer_commit"]:
                    raise ValueError(
                        f"FOUNDATION BINDING MISMATCH: Manual II case record {cname} cut {cut} != {expected_by_id[cid]['m2_coupled_outer_commit']}"
                    )

    with handoff_csv.open("r", encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    if [r["constituent_id"] for r in rows] != ["1H", "2H", "3H", "7Li"]:
        raise ValueError(f"FOUNDATION BINDING MISMATCH: unexpected constituent_id order in {handoff_csv}")
    for row in rows:
        cid = row["constituent_id"]
        exp = expected_by_id[cid]
        for k, v in exp.items():
            got = row[k] if isinstance(v, str) else int(row[k])
            if got != v:
                raise ValueError(
                    f"FOUNDATION BINDING MISMATCH: constituent_atomic_handoff.csv row {cid} field {k}={got!r} != Manual II {v!r}"
                )
        if row["free_run_atomic_cert"] != "null":
            raise ValueError(f"FOUNDATION BINDING MISMATCH: row {cid} free_run_atomic_cert must be 'null'")


def inspect_optional_manual2_applications(apps_dir: Path | None) -> dict | None:
    if apps_dir is None:
        return None
    resolved = apps_dir.resolve()
    if not resolved.is_dir():
        raise FileNotFoundError(f"--manual2-applications directory does not exist: {resolved}")
    files = sorted(
        p for p in resolved.rglob("*") if p.is_file() and p.suffix.lower() in {".json", ".csv", ".jsonl"}
    )
    records: dict[str, dict] = {}
    for p in files:
        sha, blob, nbytes = digests_for_file(p)
        records[p.relative_to(resolved).as_posix()] = {
            "bytes": nbytes,
            "git_blob": blob,
            "sha256": sha,
        }
    return {
        "applications_root": str(resolved),
        "file_count": len(records),
        "files": records,
    }


def resolve_env_path(cli_val: Path | None, env_name: str) -> Path | None:
    if cli_val is not None:
        return cli_val.resolve()
    env_val = os.environ.get(env_name, "").strip()
    if env_val:
        return Path(env_val).resolve()
    return None


def _validate_checkout_observations(
    obs_aod_commit: str | None,
    obs_aod_tree: str | None,
    obs_m2_commit: str | None,
    obs_m2_tree: str | None,
    allow_exported_or_rebound_commit: bool,
) -> None:
    if obs_aod_tree is not None and obs_aod_tree != UPSTREAM_AOD_TREE:
        raise ValueError(
            f"FOUNDATION BINDING MISMATCH: observed_upstream_aod_tree {obs_aod_tree!r} != "
            f"expected_upstream_aod_tree {UPSTREAM_AOD_TREE!r}"
        )
    if obs_m2_tree is not None and obs_m2_tree != UPSTREAM_MANUAL2_TREE:
        raise ValueError(
            f"FOUNDATION BINDING MISMATCH: observed_upstream_manual2_tree {obs_m2_tree!r} != "
            f"expected_upstream_manual2_tree {UPSTREAM_MANUAL2_TREE!r}"
        )
    if obs_aod_commit is not None and obs_aod_commit != UPSTREAM_AOD_COMMIT and not allow_exported_or_rebound_commit:
        raise ValueError(
            f"FOUNDATION BINDING MISMATCH: observed_upstream_aod_commit {obs_aod_commit!r} != "
            f"expected_upstream_aod_commit {UPSTREAM_AOD_COMMIT!r}"
        )
    if obs_m2_commit is not None and obs_m2_commit != UPSTREAM_MANUAL2_COMMIT and not allow_exported_or_rebound_commit:
        raise ValueError(
            f"FOUNDATION BINDING MISMATCH: observed_upstream_manual2_commit {obs_m2_commit!r} != "
            f"expected_upstream_manual2_commit {UPSTREAM_MANUAL2_COMMIT!r}"
        )


def build_manifest(
    root: Path,
    aod_root: Path,
    manual2_root: Path,
    allow_exported_or_rebound_commit: bool = False,
) -> dict:
    main_shas, main_blobs, main_digest = compute_main_entries(root)
    dec_shas, dec_blobs, seed_sha = compute_upstream_dec_entries(aod_root)
    m2_files, m2_rows = compute_manual2_entries(manual2_root)
    aod_kind, obs_aod_commit, obs_aod_tree = probe_git_checkout(aod_root)
    m2_kind, obs_m2_commit, obs_m2_tree = probe_git_checkout(manual2_root)
    _validate_checkout_observations(
        obs_aod_commit=obs_aod_commit,
        obs_aod_tree=obs_aod_tree,
        obs_m2_commit=obs_m2_commit,
        obs_m2_tree=obs_m2_tree,
        allow_exported_or_rebound_commit=allow_exported_or_rebound_commit,
    )
    return {
        "aod_checkout_kind": aod_kind,
        "bootstrap_seed_elf64_sha256": seed_sha,
        "checkout_kind": summarize_checkout_kind(aod_kind, m2_kind),
        "expected_upstream_aod_commit": UPSTREAM_AOD_COMMIT,
        "expected_upstream_aod_tree": UPSTREAM_AOD_TREE,
        "expected_upstream_manual2_commit": UPSTREAM_MANUAL2_COMMIT,
        "expected_upstream_manual2_tree": UPSTREAM_MANUAL2_TREE,
        "frozen_main_file_count": len(main_shas),
        "frozen_main_files": main_shas,
        "frozen_main_git_blobs": main_blobs,
        "manual2_checkout_kind": m2_kind,
        "manual2_constituent_file_count": len(m2_files),
        "manual2_constituent_files": m2_files,
        "manual2_constituent_rows": m2_rows,
        "observed_upstream_aod_commit": obs_aod_commit,
        "observed_upstream_aod_tree": obs_aod_tree,
        "observed_upstream_manual2_commit": obs_m2_commit,
        "observed_upstream_manual2_tree": obs_m2_tree,
        "schema": SCHEMA_VERSION,
        "upstream_aod_commit": UPSTREAM_AOD_COMMIT,
        "upstream_aod_dec_commit": UPSTREAM_AOD_DEC_COMMIT,
        "upstream_aod_dec_repository": "https://github.com/rpoyau/aod-dec",
        "upstream_aod_dec_tree": UPSTREAM_AOD_DEC_TREE,
        "upstream_aod_main_sources_sha256": main_digest,
        "upstream_aod_repository": "https://github.com/rpoyau/aod",
        "upstream_aod_selfhost_dec_sha256": UPSTREAM_SELFHOST_DEC_SHA256,
        "upstream_aod_tree": UPSTREAM_AOD_TREE,
        "upstream_dec_file_count": len(dec_shas),
        "upstream_dec_files": dec_shas,
        "upstream_dec_git_blobs": dec_blobs,
        "upstream_manual2_commit": UPSTREAM_MANUAL2_COMMIT,
        "upstream_manual2_repository": "https://github.com/rpoyau/aod-manual-volume-2",
        "upstream_manual2_tree": UPSTREAM_MANUAL2_TREE,
    }


def verify_against_committed(
    root: Path,
    aod_root: Path | None,
    manual2_root: Path | None,
    require_upstreams: bool = False,
    manual2_apps: Path | None = None,
    allow_exported_or_rebound_commit: bool = False,
) -> dict:
    if (root / "dec").exists():
        raise RuntimeError(
            f"Forbidden duplicate dec/ directory exists at {root / 'dec'}; dec/ belongs exclusively in upstream rpoyau/aod"
        )
    if require_upstreams and (aod_root is None or manual2_root is None):
        raise RuntimeError("Both --aod-root (or AOD_ROOT) and --manual2-root (or MANUAL2_ROOT) are required")

    target = root / "manual3" / "evidence" / "foundation_binding.json"
    if not target.is_file():
        raise FileNotFoundError(f"Missing foundation binding manifest: {target}")

    committed_raw = target.read_text(encoding="utf-8")
    committed = json.loads(committed_raw)
    canonical_raw = json.dumps(committed, indent=2, sort_keys=True) + "\n"
    if committed_raw != canonical_raw:
        raise ValueError("FOUNDATION BINDING MISMATCH: non-canonical JSON formatting")

    main_shas, main_blobs, main_digest = compute_main_entries(root)
    if (
        committed.get("schema") != SCHEMA_VERSION
        or committed.get("upstream_aod_commit") != UPSTREAM_AOD_COMMIT
        or committed.get("upstream_aod_tree") != UPSTREAM_AOD_TREE
        or committed.get("expected_upstream_aod_commit") != UPSTREAM_AOD_COMMIT
        or committed.get("expected_upstream_aod_tree") != UPSTREAM_AOD_TREE
        or committed.get("upstream_aod_dec_commit") != UPSTREAM_AOD_DEC_COMMIT
        or committed.get("upstream_aod_dec_tree") != UPSTREAM_AOD_DEC_TREE
        or committed.get("upstream_aod_selfhost_dec_sha256") != UPSTREAM_SELFHOST_DEC_SHA256
        or committed.get("upstream_manual2_commit") != UPSTREAM_MANUAL2_COMMIT
        or committed.get("upstream_manual2_tree") != UPSTREAM_MANUAL2_TREE
        or committed.get("expected_upstream_manual2_commit") != UPSTREAM_MANUAL2_COMMIT
        or committed.get("expected_upstream_manual2_tree") != UPSTREAM_MANUAL2_TREE
        or committed.get("upstream_aod_main_sources_sha256") != main_digest
        or committed.get("frozen_main_file_count") != 60
        or len(main_shas) != 60
        or committed.get("frozen_main_files") != main_shas
        or committed.get("frozen_main_git_blobs") != main_blobs
    ):
        raise ValueError("FOUNDATION BINDING MISMATCH: frozen local Main files or expected pins were modified or out of sync")

    dec_map = committed.get("upstream_dec_files")
    if not isinstance(dec_map, dict) or len(dec_map) != 22 or committed.get("upstream_dec_file_count") != 22:
        raise ValueError("FOUNDATION BINDING MISMATCH: invalid upstream_dec_files table (expected 22 files)")

    committed_m2_rows = committed.get("manual2_constituent_rows")
    if not isinstance(committed_m2_rows, dict) or set(committed_m2_rows) != {"1H", "2H", "3H", "7Li"}:
        raise ValueError("FOUNDATION BINDING MISMATCH: invalid manual2_constituent_rows table")
    verify_case_constituent_row_digests(root, committed_m2_rows)

    aod_kind = "unchecked"
    obs_aod_commit: str | None = None
    obs_aod_tree: str | None = None
    m2_kind = "unchecked"
    obs_m2_commit: str | None = None
    obs_m2_tree: str | None = None

    if aod_root is not None:
        aod_kind, obs_aod_commit, obs_aod_tree = probe_git_checkout(aod_root)
        dec_shas, dec_blobs, seed_sha = compute_upstream_dec_entries(aod_root)
        if (
            committed.get("upstream_dec_files") != dec_shas
            or committed.get("upstream_dec_git_blobs") != dec_blobs
            or committed.get("bootstrap_seed_elf64_sha256") != seed_sha
        ):
            raise ValueError("FOUNDATION BINDING MISMATCH: upstream rpoyau/aod dec/ files drifted from binding")
        for rel_p, local_sha in main_shas.items():
            up_p = aod_root / rel_p
            if not up_p.is_file():
                raise ValueError(f"FOUNDATION BINDING MISMATCH: missing upstream Main file {up_p}")
            up_sha, up_blob, _ = digests_for_file(up_p)
            if up_sha != local_sha or up_blob != main_blobs[rel_p]:
                raise ValueError(f"FOUNDATION BINDING MISMATCH: local {rel_p} differs from upstream {up_p}")

    if manual2_root is not None:
        m2_kind, obs_m2_commit, obs_m2_tree = probe_git_checkout(manual2_root)
        m2_files, m2_rows = compute_manual2_entries(manual2_root)
        if committed.get("manual2_constituent_files") != m2_files:
            raise ValueError(
                "FOUNDATION BINDING MISMATCH: Manual II constituent file SHA-256 or Git blob drifted from binding"
            )
        if committed.get("manual2_constituent_rows") != m2_rows:
            raise ValueError(
                "FOUNDATION BINDING MISMATCH: Manual II constituent row digest drifted from binding"
            )
        handoff_csv = root / "manual3" / "data" / "cases" / "constituent_atomic_handoff.csv"
        if handoff_csv.is_file():
            verify_constituent_handoff_csv(handoff_csv, manual2_root, m2_rows)

    _validate_checkout_observations(
        obs_aod_commit=obs_aod_commit,
        obs_aod_tree=obs_aod_tree,
        obs_m2_commit=obs_m2_commit,
        obs_m2_tree=obs_m2_tree,
        allow_exported_or_rebound_commit=allow_exported_or_rebound_commit,
    )

    apps_summary = inspect_optional_manual2_applications(manual2_apps)
    return {
        "aod_checkout_kind": aod_kind,
        "checkout_kind": summarize_checkout_kind(aod_kind, m2_kind),
        "expected_upstream_aod_commit": committed["expected_upstream_aod_commit"],
        "expected_upstream_aod_tree": committed["expected_upstream_aod_tree"],
        "expected_upstream_manual2_commit": committed["expected_upstream_manual2_commit"],
        "expected_upstream_manual2_tree": committed["expected_upstream_manual2_tree"],
        "frozen_main_file_count": committed["frozen_main_file_count"],
        "main_sources_sha256": committed["upstream_aod_main_sources_sha256"],
        "manual2_applications_override": apps_summary,
        "manual2_checkout_kind": m2_kind,
        "manual2_constituent_file_count": committed["manual2_constituent_file_count"],
        "manual2_verified": manual2_root is not None,
        "observed_upstream_aod_commit": obs_aod_commit,
        "observed_upstream_aod_tree": obs_aod_tree,
        "observed_upstream_manual2_commit": obs_m2_commit,
        "observed_upstream_manual2_tree": obs_m2_tree,
        "status": "PASS",
        "upstream_aod_commit": committed["upstream_aod_commit"],
        "upstream_aod_dec_commit": committed["upstream_aod_dec_commit"],
        "upstream_dec_file_count": committed["upstream_dec_file_count"],
        "upstream_dec_verified": aod_root is not None,
        "upstream_manual2_commit": committed["upstream_manual2_commit"],
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", type=Path, default=ROOT)
    ap.add_argument("--aod-root", type=Path, default=None, help="Upstream rpoyau/aod root containing dec/")
    ap.add_argument("--manual2-root", type=Path, default=None, help="Upstream rpoyau/aod-manual-volume-2 root")
    ap.add_argument(
        "--manual2-applications",
        type=Path,
        default=None,
        help="Optional Manual II Wave-2 applications directory for rebind inspection",
    )
    ap.add_argument(
        "--allow-exported-or-rebound-commit",
        action="store_true",
        help="Permit verifying file & tree hashes on an exported tree or same-tree rebound commit while recording observed commit separately",
    )
    ap.add_argument("--require-upstreams", action="store_true", help="Fail closed if AOD_ROOT or MANUAL2_ROOT absent")
    ap.add_argument("--write", action="store_true", help="Write manual3/evidence/foundation_binding.json")
    ap.add_argument("--check", action="store_true", help="Verify committed foundation_binding.json")
    args = ap.parse_args(argv)

    root = args.root.resolve()
    aod_root = resolve_env_path(args.aod_root, "AOD_ROOT")
    manual2_root = resolve_env_path(args.manual2_root, "MANUAL2_ROOT")
    target = root / "manual3" / "evidence" / "foundation_binding.json"

    try:
        if args.write:
            if aod_root is None or manual2_root is None:
                raise RuntimeError("--write requires both --aod-root and --manual2-root")
            manifest = build_manifest(
                root,
                aod_root,
                manual2_root,
                allow_exported_or_rebound_commit=args.allow_exported_or_rebound_commit,
            )
            rendered = json.dumps(manifest, indent=2, sort_keys=True) + "\n"
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(rendered, encoding="utf-8")

        summary = verify_against_committed(
            root=root,
            aod_root=aod_root,
            manual2_root=manual2_root,
            require_upstreams=args.require_upstreams or args.write,
            manual2_apps=args.manual2_applications,
            allow_exported_or_rebound_commit=args.allow_exported_or_rebound_commit,
        )
    except Exception as exc:
        print(f"FOUNDATION BINDING ERROR: {exc}", file=sys.stderr)
        return 1

    print(json.dumps(summary, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
