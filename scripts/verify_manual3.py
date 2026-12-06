#!/usr/bin/env python3
"""Clean-checkout verifier for Manual Volume III (`rpoyau/aod-manual-volume-3`, VOL3 & MOLECULE).

Canonical invocation (`spec/MATTER.md:67`):
  python3 scripts/verify_manual3.py --aod-root "$AOD_ROOT" --manual2-root "$MANUAL2_ROOT" --outdir _build/manual3
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.build_manual3_publication import build_all, find_typst
from scripts.verify_foundation_binding import (
    MANUAL2_CONSTITUENT_PATHS,
    UPSTREAM_SELFHOST_DEC_SHA256,
    resolve_env_path,
    sha256_bytes,
    verify_against_committed,
)
from tests.qa_typst_handoff import run_all_checks


def sha256_file(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


def resolve_dec_compiler(aod_root: Path, root: Path, outdir: Path, explicit_dec: Path | None) -> Path:
    strict_candidates: list[Path] = []
    if explicit_dec is not None:
        strict_candidates.append(explicit_dec.resolve())
    for env_key in ("AOD_DEC_BIN", "DEC_BIN"):
        env_dec = os.environ.get(env_key, "").strip()
        if env_dec:
            strict_candidates.append(Path(env_dec).resolve())
    strict_candidates.extend(
        [
            root / "_build" / "bin" / "dec",
            outdir / "bin" / "dec",
            aod_root / "_build" / "bin" / "dec",
        ]
    )

    for cand in strict_candidates:
        if cand.is_file() and os.access(cand, os.X_OK):
            got_sha = sha256_file(cand)
            if got_sha != UPSTREAM_SELFHOST_DEC_SHA256:
                raise ValueError(
                    f"Pinned upstream compiler SHA-256 mismatch at {cand}: {got_sha} != {UPSTREAM_SELFHOST_DEC_SHA256}"
                )
            return cand

    fallback_candidates: list[Path] = [
        root.parent / "r08_swarm_delivery" / "aod_compiler" / "dec_r08",
    ]
    which_dec = shutil.which("dec")
    if which_dec:
        fallback_candidates.append(Path(which_dec).resolve())

    for cand in fallback_candidates:
        if cand.is_file() and os.access(cand, os.X_OK):
            if sha256_file(cand) == UPSTREAM_SELFHOST_DEC_SHA256:
                return cand

    # Bootstrap from seed if available
    seed_candidates = [
        Path(os.environ["DEC_SEED_BIN"]).resolve()
        for k in ("DEC_SEED_BIN",)
        if os.environ.get(k, "").strip()
    ] + [
        root.parent / "r08_swarm_delivery" / "toolchain" / "seed",
        root.parent / "r04_swarm_delivery" / "toolchain" / "seed",
    ]
    for seed in seed_candidates:
        if seed.is_file() and os.access(seed, os.X_OK):
            boot_out = outdir / "bin" / "dec"
            boot_out.parent.mkdir(parents=True, exist_ok=True)
            subprocess.run(
                [str(aod_root / "dec" / "bootstrap.sh"), str(seed), str(boot_out)],
                cwd=root,
                check=True,
                capture_output=True,
                text=True,
            )
            if sha256_file(boot_out) != UPSTREAM_SELFHOST_DEC_SHA256:
                raise ValueError("Bootstrapped dec binary SHA-256 did not match pinned fixed point")
            return boot_out

    raise FileNotFoundError(
        "Pinned self-hosted dec compiler not found; supply --dec-bin / AOD_DEC_BIN / DEC_BIN or bootstrap via $AOD_ROOT/dec/bootstrap.sh"
    )


def run_checked(cmd: list[str], cwd: Path) -> subprocess.CompletedProcess[str]:
    proc = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(
            f"Command failed (exit {proc.returncode}): {' '.join(cmd)}\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}"
        )
    return proc


def create_minimal_manual2_copy(src_manual2: Path, dst_manual2: Path) -> None:
    for rel in MANUAL2_CONSTITUENT_PATHS:
        sp = src_manual2 / rel
        dp = dst_manual2 / rel
        dp.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(sp, dp)


def execute_tamper_negative_control(
    script_path: Path,
    root: Path,
    aod_root: Path,
    manual2_root: Path,
    dec_bin: Path,
    typst_bin: str,
) -> dict:
    """Copy bound Manual II constituent inputs to a temporary directory, corrupt one byte, and prove rejection."""
    py_flags = ["-O", "-B"] if sys.flags.optimize else ["-B"]
    with tempfile.TemporaryDirectory(prefix="manual3_tamper_ctrl_") as tmp:
        tmp_path = Path(tmp)
        tampered_m2 = tmp_path / "manual2_tampered"
        tampered_out = tmp_path / "out"
        create_minimal_manual2_copy(manual2_root, tampered_m2)

        target_rel = "manual2/data/m1/elements_1_118_primary_ledger.csv"
        target_file = tampered_m2 / target_rel
        orig_bytes = target_file.read_bytes()
        tampered_bytes = orig_bytes[:-2] + (b"9\n" if orig_bytes[-2:] != b"9\n" else b"8\n")
        target_file.write_bytes(tampered_bytes)

        cmd = [
            sys.executable,
            *py_flags,
            str(script_path),
            "--root",
            str(root),
            "--aod-root",
            str(aod_root),
            "--manual2-root",
            str(tampered_m2),
            "--dec-bin",
            str(dec_bin),
            "--typst-bin",
            typst_bin,
            "--outdir",
            str(tampered_out),
            "--skip-tamper-self-test",
        ]
        proc = subprocess.run(cmd, cwd=root, capture_output=True, text=True)
        if proc.returncode == 0:
            raise RuntimeError("TAMPER CONTROL FAILURE: verify_manual3.py exited 0 on corrupted Manual II digest!")
        combined_err = (proc.stderr + "\n" + proc.stdout).strip()
        if "MISMATCH" not in combined_err and "Expected" not in combined_err and "ERROR" not in combined_err:
            raise RuntimeError(f"Tamper control failed without explicit integrity message: {combined_err}")
        return {
            "corrupted_rel_path": target_rel,
            "corrupted_sha256": sha256_bytes(tampered_bytes),
            "expected_nonzero_exit": True,
            "observed_exit": proc.returncode,
            "observed_stderr_excerpt": combined_err.splitlines()[0][:200],
            "original_sha256": sha256_bytes(orig_bytes),
            "result": "detected",
        }


def verify_manual3(
    root: Path,
    aod_root: Path,
    manual2_root: Path,
    outdir: Path,
    dec_bin_arg: Path | None = None,
    typst_bin_arg: str | None = None,
    manual2_apps: Path | None = None,
    skip_tamper_self_test: bool = False,
) -> dict:
    if (root / "dec").exists():
        raise RuntimeError(f"Single-copy dec violation: {root / 'dec'} must not exist")

    binding_summary = verify_against_committed(
        root=root,
        aod_root=aod_root,
        manual2_root=manual2_root,
        require_upstreams=True,
        manual2_apps=manual2_apps,
    )

    outdir.mkdir(parents=True, exist_ok=True)
    bin_dir = outdir / "bin"
    bin_dir.mkdir(parents=True, exist_ok=True)

    dec_bin = resolve_dec_compiler(aod_root, root, outdir, dec_bin_arg)
    typst_bin = find_typst(typst_bin_arg)

    dec_fmt_bin = bin_dir / "dec_fmt"
    dec_audit_bin = bin_dir / "dec_audit"
    dec_audit_pdf_bin = bin_dir / "dec_audit_pdf"
    engine_bin = bin_dir / "manual3-engine"

    run_checked(
        [str(dec_bin), "build", "-I", str(aod_root), str(aod_root / "dec/tools/dec_fmt.dec"), "-o", str(dec_fmt_bin)],
        root,
    )
    run_checked(
        [str(dec_bin), "build", "-I", str(aod_root), str(aod_root / "dec/tools/dec_audit.dec"), "-o", str(dec_audit_bin)],
        root,
    )
    run_checked(
        [
            str(dec_bin),
            "build",
            "-I",
            str(aod_root),
            str(aod_root / "dec/tools/dec_audit_pdf.dec"),
            "-o",
            str(dec_audit_pdf_bin),
        ],
        root,
    )
    run_checked([str(dec_bin), "build", "-I", str(aod_root), "manual3/dec/cli.dec", "-o", str(engine_bin)], root)

    dec_files = sorted(p.relative_to(root).as_posix() for p in (root / "manual3" / "dec").glob("*.dec"))
    run_checked([str(dec_fmt_bin), "check", *dec_files], root)
    audit_results = {}
    for rel_dec in dec_files:
        p_strict = run_checked([str(dec_audit_bin), rel_dec, "strict_num"], root)
        audit_results[rel_dec] = json.loads(p_strict.stdout.splitlines()[0])
    p_pure = run_checked([str(dec_audit_bin), "manual3/dec/molecular_calculus.dec", "pure_math"], root)
    audit_results["manual3/dec/molecular_calculus.dec#pure_math"] = json.loads(p_pure.stdout.splitlines()[0])

    run1_json = outdir / "engine_run1.json"
    run2_json = outdir / "engine_run2.json"
    common_flags = [
        "--root",
        str(root),
        "--aod-root",
        str(aod_root),
        "--manual2-root",
        str(manual2_root),
        "--check-data",
        "--verify-fixtures",
        "--check-zero-float",
    ]
    run_checked([str(engine_bin), *common_flags, "--report", str(run1_json)], root)
    run_checked([str(engine_bin), *common_flags, "--report", str(run2_json)], root)
    r1_bytes = run1_json.read_bytes()
    r2_bytes = run2_json.read_bytes()
    if r1_bytes != r2_bytes:
        raise RuntimeError("Determinism failure: engine_run1.json != engine_run2.json")
    engine_sha = sha256_bytes(r1_bytes)
    engine_report = json.loads(r1_bytes.decode("utf-8"))

    py_flags = ["-O", "-B"] if sys.flags.optimize else ["-B"]
    sympy_report_path = outdir / "sympy_ensemble_report.json"
    run_checked(
        [
            sys.executable,
            *py_flags,
            str(root / "manual3" / "evidence" / "analyze_molecular_ensemble.py"),
            "--root",
            str(root),
            "--verify-against-csv",
            "--verify-against-native-report",
            str(run1_json),
            "--self-test",
            "--output",
            str(sympy_report_path),
        ],
        root,
    )
    sympy_sha = sha256_file(sympy_report_path)

    pub1_dir = outdir / "pub1"
    pub2_dir = outdir / "pub2"
    pub1 = build_all(root=root, outdir=pub1_dir, typst_bin=typst_bin, check_registry=True)
    pub2 = build_all(root=root, outdir=pub2_dir, typst_bin=typst_bin, check_registry=True)
    if pub1["main_pdf_sha256"] != pub2["main_pdf_sha256"]:
        raise RuntimeError("Main PDF hash drifted across two runs")
    if pub1["manual3_pdf_sha256"] != pub2["manual3_pdf_sha256"]:
        raise RuntimeError("Manual III PDF hash drifted across two runs")

    pdf_audit_proc = run_checked(
        [str(dec_audit_pdf_bin), str(pub1_dir / "manual3.pdf"), str(pub2_dir / "manual3.pdf")],
        root,
    )
    pdf_audit = json.loads(pdf_audit_proc.stdout.splitlines()[0])

    qa_summary = run_all_checks(root, require_typst=True)

    tamper_control = None
    if not skip_tamper_self_test:
        tamper_control = execute_tamper_negative_control(
            script_path=Path(__file__).resolve(),
            root=root,
            aod_root=aod_root,
            manual2_root=manual2_root,
            dec_bin=dec_bin,
            typst_bin=typst_bin,
        )

    summary = {
        "dec_audits": audit_results,
        "dec_compiler_path": str(dec_bin),
        "dec_compiler_sha256": sha256_file(dec_bin),
        "engine_binary_sha256": sha256_file(engine_bin),
        "engine_double_run_identical": True,
        "engine_report": engine_report,
        "engine_run1_sha256": engine_sha,
        "engine_run2_sha256": sha256_bytes(r2_bytes),
        "foundation_binding": binding_summary,
        "local_dec_directory_absent": not (root / "dec").exists(),
        "pdf_audit": pdf_audit,
        "publication_run1": pub1,
        "publication_run2": pub2,
        "qa_typst_handoff": qa_summary,
        "schema": "aod.manual3.verification.report.v1",
        "status": "PASS",
        "sympy_ensemble_report_sha256": sympy_sha,
        "tamper_negative_control": tamper_control,
    }
    (outdir / "verify_manual3_report.json").write_text(
        json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return summary


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", type=Path, default=ROOT)
    ap.add_argument("--aod-root", type=Path, default=None, help="Upstream rpoyau/aod checkout root (or AOD_ROOT)")
    ap.add_argument(
        "--manual2-root",
        type=Path,
        default=None,
        help="Upstream rpoyau/aod-manual-volume-2 checkout root (or MANUAL2_ROOT)",
    )
    ap.add_argument("--outdir", type=Path, default=Path("_build/manual3"), help="Verification build/report directory")
    ap.add_argument(
        "--dec-bin",
        type=Path,
        default=None,
        help="Optional pinned self-hosted dec binary path (or AOD_DEC_BIN / DEC_BIN)",
    )
    ap.add_argument("--typst-bin", default=None, help="Optional typst binary path")
    ap.add_argument(
        "--manual2-applications",
        type=Path,
        default=None,
        help="Optional Wave-2 Manual II applications directory override",
    )
    ap.add_argument("--skip-tamper-self-test", action="store_true", help="Internal recursion guard for tamper child run")
    args = ap.parse_args(argv)

    root = args.root.resolve()
    aod_root = resolve_env_path(args.aod_root, "AOD_ROOT")
    manual2_root = resolve_env_path(args.manual2_root, "MANUAL2_ROOT")
    outdir = args.outdir.resolve() if args.outdir.is_absolute() else (root / args.outdir).resolve()

    try:
        if aod_root is None or manual2_root is None:
            raise RuntimeError("Both --aod-root (or AOD_ROOT) and --manual2-root (or MANUAL2_ROOT) are required")
        summary = verify_manual3(
            root=root,
            aod_root=aod_root,
            manual2_root=manual2_root,
            outdir=outdir,
            dec_bin_arg=args.dec_bin,
            typst_bin_arg=args.typst_bin,
            manual2_apps=args.manual2_applications,
            skip_tamper_self_test=args.skip_tamper_self_test,
        )
    except Exception as exc:
        print(f"VERIFY_MANUAL3 FAILED: {exc}", file=sys.stderr)
        return 1

    print(
        json.dumps(
            {
                "engine_double_run_sha256": summary["engine_run1_sha256"],
                "main_pdf_sha256": summary["publication_run1"]["main_pdf_sha256"],
                "manual3_pdf_sha256": summary["publication_run1"]["manual3_pdf_sha256"],
                "report_path": str(outdir / "verify_manual3_report.json"),
                "status": summary["status"],
                "tamper_control": (
                    summary["tamper_negative_control"]["result"]
                    if summary["tamper_negative_control"] is not None
                    else "skipped"
                ),
            },
            indent=2,
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
