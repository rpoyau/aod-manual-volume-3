#!/usr/bin/env python3
"""Unit and integration test suite for Manual Volume III (`VOL3` & `MOLECULE`).

Runs cleanly under both `python3 -B -m pytest` and `python3 -OB -m pytest`.
"""
from __future__ import annotations

import csv
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from manual3.evidence.analyze_molecular_ensemble import (
    DISABLED_DETECTOR_STATE,
    evaluate_all,
    run_negative_self_tests,
    verify_against_native_csvs,
    verify_against_native_report,
)
from scripts.verify_foundation_binding import (
    UPSTREAM_AOD_COMMIT,
    UPSTREAM_AOD_TREE,
    UPSTREAM_MANUAL2_COMMIT,
    UPSTREAM_MANUAL2_TREE,
    verify_against_committed,
)
from scripts.verify_manual3 import create_minimal_manual2_copy, resolve_dec_compiler, verify_manual3


def resolve_test_upstreams() -> tuple[Path, Path]:
    aod_default = (
        ROOT.parent / "wt-r04-aod-integrated"
        if (ROOT.parent / "wt-r04-aod-integrated").is_dir()
        else ROOT.parent / "aod"
    )
    m2_default = (
        ROOT.parent / "wt-r04-vol2"
        if (ROOT.parent / "wt-r04-vol2").is_dir()
        else ROOT.parent / "aod-manual-volume-2"
    )
    aod_env = os.environ.get("AOD_ROOT", str(aod_default))
    m2_env = os.environ.get("MANUAL2_ROOT", str(m2_default))
    return Path(aod_env).resolve(), Path(m2_env).resolve()


def _make_same_tree_rebound_checkout(src_repo: Path, dst_repo: Path, expected_commit: str, msg: str) -> str:
    common_git = subprocess.check_output(
        ["git", "-C", str(src_repo), "rev-parse", "--path-format=absolute", "--git-common-dir"],
        text=True,
    ).strip()
    subprocess.run(["git", "clone", "--quiet", "--shared", "--no-checkout", common_git, str(dst_repo)], check=True)
    subprocess.run(["git", "-C", str(dst_repo), "checkout", "--quiet", expected_commit], check=True)
    git_env = {
        **os.environ,
        "GIT_AUTHOR_NAME": "R08 Test",
        "GIT_AUTHOR_EMAIL": "r08@example.invalid",
        "GIT_AUTHOR_DATE": "2026-12-06T12:00:00Z",
        "GIT_COMMITTER_NAME": "R08 Test",
        "GIT_COMMITTER_EMAIL": "r08@example.invalid",
        "GIT_COMMITTER_DATE": "2026-12-06T12:00:00Z",
    }
    rebound_sha = subprocess.check_output(
        ["git", "-C", str(dst_repo), "commit-tree", "HEAD^{tree}", "-m", msg],
        text=True,
        env=git_env,
    ).strip()
    subprocess.run(["git", "-C", str(dst_repo), "update-ref", "HEAD", rebound_sha], check=True)
    return rebound_sha


class TestManual3ScaffoldAndMolecularCases(unittest.TestCase):
    def test_01_single_copy_dec_and_foundation_binding(self) -> None:
        self.assertFalse((ROOT / "dec").exists(), "Duplicate local dec/ directory is forbidden")
        aod_root, m2_root = resolve_test_upstreams()
        res = verify_against_committed(ROOT, aod_root, m2_root, require_upstreams=True)
        self.assertEqual(res["status"], "PASS")
        self.assertEqual(res["frozen_main_file_count"], 60)
        self.assertEqual(res["upstream_dec_file_count"], 22)
        self.assertEqual(res["manual2_constituent_file_count"], 5)
        self.assertEqual(res["expected_upstream_aod_commit"], UPSTREAM_AOD_COMMIT)
        self.assertEqual(res["expected_upstream_aod_tree"], UPSTREAM_AOD_TREE)
        self.assertEqual(res["expected_upstream_manual2_commit"], UPSTREAM_MANUAL2_COMMIT)
        self.assertEqual(res["expected_upstream_manual2_tree"], UPSTREAM_MANUAL2_TREE)
        self.assertEqual(res["observed_upstream_aod_commit"], UPSTREAM_AOD_COMMIT)
        self.assertEqual(res["observed_upstream_manual2_commit"], UPSTREAM_MANUAL2_COMMIT)

    def test_02_optional_manual2_applications_rebind_hook(self) -> None:
        aod_root, m2_root = resolve_test_upstreams()
        with tempfile.TemporaryDirectory() as tmp:
            apps_dir = Path(tmp) / "applications"
            apps_dir.mkdir()
            (apps_dir / "h1_wave1_stub.json").write_text('{"case_id": "1H-neutral-free-run"}\n', encoding="utf-8")
            res = verify_against_committed(ROOT, aod_root, m2_root, require_upstreams=True, manual2_apps=apps_dir)
            self.assertIsNotNone(res["manual2_applications_override"])
            self.assertEqual(res["manual2_applications_override"]["file_count"], 1)

    def test_03_scientific_honesty_and_case_declarations(self) -> None:
        cases_dir = ROOT / "manual3" / "data" / "cases"
        for cid in ("H2-two-center", "HD-two-center", "LiH-two-center"):
            doc = json.loads((cases_dir / f"{cid}.json").read_text(encoding="utf-8"))
            self.assertEqual(doc["case_id"], cid)
            self.assertEqual(doc["acceptance_id"], "MOLECULE")
            self.assertIsNone(doc["observation_map"])
            self.assertEqual(len(doc["proposed_neutral_instances"]), 2)
            ids = [inst["instance_id"] for inst in doc["proposed_neutral_instances"]]
            self.assertNotEqual(ids[0], ids[1])
            for inst in doc["proposed_neutral_instances"]:
                self.assertEqual(inst["charge"], inst["Z"] - inst["E"])
                self.assertIsNone(inst["required_atomic_certificate_ref"])

        with (cases_dir / "fusion_and_chain_controls.csv").open("r", encoding="utf-8", newline="") as f:
            ctrl_rows = list(csv.DictReader(f))
        self.assertEqual(len(ctrl_rows), 8)
        for row in ctrl_rows:
            self.assertEqual(int(row["is_physical_formation"]), 0)

    def test_04_sympy_ensemble_and_48_draw_native_parity(self) -> None:
        report = evaluate_all(ROOT)
        self.assertEqual(report["status"], "PASS")
        parity = verify_against_native_csvs(ROOT, report)
        self.assertEqual(parity["checked_draws"], 48)
        self.assertEqual(parity["parity"], "EXACT_MATCH")
        rejected = run_negative_self_tests(report)
        self.assertEqual(rejected, 4)
        self.assertEqual(report["species"]["H2-two-center"]["draws"][0]["digest"], 428029647380632979)
        for cid in ("H2-two-center", "HD-two-center", "LiH-two-center"):
            sp = report["species"][cid]
            self.assertEqual(sp["formation_disposition"], "missing_premise")
            self.assertEqual(sp["formation_detector_state"], DISABLED_DETECTOR_STATE)
            self.assertIsNone(sp["empirical_formation_frequency"])
            self.assertIsNone(sp["outer_certificate"])
            self.assertEqual(sp["outcome_bins"]["witnessed_outer_closure"], "0/1")
            self.assertEqual(sp["outcome_bins"]["no_contact_in_window"], "1/4")
            self.assertEqual(sp["outcome_bins"]["contact_without_certified_closure"], "1/2")
            self.assertEqual(sp["outcome_bins"]["right_censored"], "1/4")

    def test_05_same_tree_different_commit_and_exported_tree_controls(self) -> None:
        aod_root, m2_root = resolve_test_upstreams()
        py_flags = ["-O", "-B"] if sys.flags.optimize else ["-B"]
        with tempfile.TemporaryDirectory(dir="/tmp") as tmp_s:
            tmp = Path(tmp_s)

            # Exported tree without .git records null observed commit/tree and exported_tree kind
            exp_m2 = tmp / "exported_m2"
            create_minimal_manual2_copy(m2_root, exp_m2)
            exp_res = verify_against_committed(ROOT, aod_root, exp_m2, require_upstreams=True)
            self.assertEqual(exp_res["manual2_checkout_kind"], "exported_tree")
            self.assertIsNone(exp_res["observed_upstream_manual2_commit"])
            self.assertIsNone(exp_res["observed_upstream_manual2_tree"])

            # Same-tree, different-commit control on Manual II and AOD
            rebound_m2 = tmp / "rebound_m2"
            rebound_m2_sha = _make_same_tree_rebound_checkout(
                m2_root, rebound_m2, UPSTREAM_MANUAL2_COMMIT, "same-tree-rebound-m2"
            )
            self.assertNotEqual(rebound_m2_sha, UPSTREAM_MANUAL2_COMMIT)

            with self.assertRaises(ValueError):
                verify_against_committed(ROOT, aod_root, rebound_m2, require_upstreams=True)

            cli_fail = subprocess.run(
                [
                    sys.executable,
                    *py_flags,
                    str(ROOT / "scripts" / "verify_foundation_binding.py"),
                    "--check",
                    "--aod-root",
                    str(aod_root),
                    "--manual2-root",
                    str(rebound_m2),
                    "--require-upstreams",
                ],
                cwd=ROOT,
                capture_output=True,
                text=True,
            )
            self.assertNotEqual(cli_fail.returncode, 0)
            self.assertIn("observed_upstream_manual2_commit", cli_fail.stderr)

            rebound_aod = tmp / "rebound_aod"
            rebound_aod_sha = _make_same_tree_rebound_checkout(
                aod_root, rebound_aod, UPSTREAM_AOD_COMMIT, "same-tree-rebound-aod"
            )
            self.assertNotEqual(rebound_aod_sha, UPSTREAM_AOD_COMMIT)

            with self.assertRaises(ValueError):
                verify_against_committed(ROOT, rebound_aod, m2_root, require_upstreams=True)

            # With --allow-exported-or-rebound-commit, verified tree & file bytes pass while recording actual observed SHAs
            allowed_res = verify_against_committed(
                ROOT,
                rebound_aod,
                rebound_m2,
                require_upstreams=True,
                allow_exported_or_rebound_commit=True,
            )
            self.assertEqual(allowed_res["status"], "PASS")
            self.assertEqual(allowed_res["expected_upstream_aod_commit"], UPSTREAM_AOD_COMMIT)
            self.assertEqual(allowed_res["observed_upstream_aod_commit"], rebound_aod_sha)
            self.assertEqual(allowed_res["observed_upstream_aod_tree"], UPSTREAM_AOD_TREE)
            self.assertEqual(allowed_res["expected_upstream_manual2_commit"], UPSTREAM_MANUAL2_COMMIT)
            self.assertEqual(allowed_res["observed_upstream_manual2_commit"], rebound_m2_sha)
            self.assertEqual(allowed_res["observed_upstream_manual2_tree"], UPSTREAM_MANUAL2_TREE)

    def test_06_live_ensemble_perturbations_and_disabled_detector_attribution(self) -> None:
        aod_root, m2_root = resolve_test_upstreams()
        with tempfile.TemporaryDirectory(dir="/tmp") as tmp_s:
            tmp = Path(tmp_s)
            dec_bin = resolve_dec_compiler(aod_root, ROOT, tmp, None)
            eng_bin = tmp / "manual3-engine"
            subprocess.run(
                [str(dec_bin), "build", "-I", str(aod_root), "manual3/dec/cli.dec", "-o", str(eng_bin)],
                cwd=ROOT,
                check=True,
                capture_output=True,
                text=True,
            )

            base_rep_path = tmp / "base-native.json"
            subprocess.run(
                [
                    str(eng_bin),
                    "--root",
                    str(ROOT),
                    "--aod-root",
                    str(aod_root),
                    "--manual2-root",
                    str(m2_root),
                    "--check-data",
                    "--verify-fixtures",
                    "--check-zero-float",
                    "--report",
                    str(base_rep_path),
                ],
                cwd=ROOT,
                check=True,
                capture_output=True,
                text=True,
            )
            base_sha = hashlib.sha256(base_rep_path.read_bytes()).hexdigest()
            base_nat = json.loads(base_rep_path.read_text(encoding="utf-8"))
            base_sym = evaluate_all(ROOT)
            self.assertEqual(base_nat["observer_passivity_verified_runs"], 51)
            self.assertEqual(base_nat["observer_passivity_ensemble_draws"], 48)
            self.assertEqual(base_nat["ensembles"]["H2-two-center"]["draws"][0]["digest"], 428029647380632979)
            self.assertEqual(
                base_nat["ensembles"]["H2-two-center"]["formation_detector_state"],
                DISABLED_DETECTOR_STATE,
            )
            self.assertIsNone(base_nat["ensembles"]["H2-two-center"]["empirical_formation_frequency"])
            self.assertEqual(verify_against_native_report(base_nat, base_sym)["checked_draws"], 48)

            # Perturbation 1: H2 seed_pairs[0][0] 17 -> 18
            c_seed = tmp / "pert_seed18"
            shutil.copytree(ROOT / "manual3", c_seed / "manual3")
            h2_seed_path = c_seed / "manual3" / "data" / "cases" / "H2-two-center.json"
            seed_doc = json.loads(h2_seed_path.read_text(encoding="utf-8"))
            seed_doc["ensemble_declaration"]["seed_pairs"][0][0] = 18
            h2_seed_path.write_text(json.dumps(seed_doc), encoding="utf-8")

            stale_proc = subprocess.run(
                [str(eng_bin), "--root", str(c_seed), "--check-data", "--report", str(tmp / "stale.json")],
                capture_output=True,
                text=True,
            )
            self.assertNotEqual(stale_proc.returncode, 0)
            self.assertIn("CSV drift", stale_proc.stdout)

            seed_rep_path = tmp / "seed18-native.json"
            subprocess.run(
                [str(eng_bin), "--root", str(c_seed), "--evaluate", "--report", str(seed_rep_path)],
                check=True,
                capture_output=True,
                text=True,
            )
            seed_sha = hashlib.sha256(seed_rep_path.read_bytes()).hexdigest()
            self.assertNotEqual(seed_sha, base_sha)
            seed_nat = json.loads(seed_rep_path.read_text(encoding="utf-8"))
            seed_sym = evaluate_all(c_seed)
            self.assertEqual(seed_nat["ensembles"]["H2-two-center"]["draws"][0]["digest"], 543966595896963124)
            self.assertEqual(seed_sym["species"]["H2-two-center"]["draws"][0]["digest"], 543966595896963124)
            self.assertEqual(verify_against_native_report(seed_nat, seed_sym)["checked_draws"], 48)

            # Perturbation 2: H2 regimes[0].window_ticks 24 -> 20
            c_win = tmp / "pert_win20"
            shutil.copytree(ROOT / "manual3", c_win / "manual3")
            h2_win_path = c_win / "manual3" / "data" / "cases" / "H2-two-center.json"
            win_doc = json.loads(h2_win_path.read_text(encoding="utf-8"))
            win_doc["ensemble_declaration"]["regimes"][0]["window_ticks"] = 20
            h2_win_path.write_text(json.dumps(win_doc), encoding="utf-8")

            win_rep_path = tmp / "win20-native.json"
            subprocess.run(
                [str(eng_bin), "--root", str(c_win), "--evaluate", "--report", str(win_rep_path)],
                check=True,
                capture_output=True,
                text=True,
            )
            win_sha = hashlib.sha256(win_rep_path.read_bytes()).hexdigest()
            self.assertNotEqual(win_sha, base_sha)
            self.assertNotEqual(win_sha, seed_sha)
            win_nat = json.loads(win_rep_path.read_text(encoding="utf-8"))
            win_sym = evaluate_all(c_win)
            self.assertEqual(win_nat["ensembles"]["H2-two-center"]["draws"][0]["window_ticks"], 20)
            self.assertEqual(win_nat["ensembles"]["H2-two-center"]["draws"][0]["digest"], 927269159159473362)
            self.assertEqual(win_nat["ensembles"]["H2-two-center"]["mean_shed_events"], "36")
            self.assertEqual(verify_against_native_report(win_nat, win_sym)["checked_draws"], 48)

            # Unsupported declaration field rejected explicitly by both producers
            c_bad = tmp / "pert_unsupported"
            shutil.copytree(ROOT / "manual3", c_bad / "manual3")
            h2_bad_path = c_bad / "manual3" / "data" / "cases" / "H2-two-center.json"
            bad_doc = json.loads(h2_bad_path.read_text(encoding="utf-8"))
            bad_doc["ensemble_declaration"]["unsupported_declaration_knob"] = 99
            h2_bad_path.write_text(json.dumps(bad_doc), encoding="utf-8")

            bad_proc = subprocess.run(
                [str(eng_bin), "--root", str(c_bad), "--evaluate", "--report", str(tmp / "bad.json")],
                capture_output=True,
                text=True,
            )
            self.assertNotEqual(bad_proc.returncode, 0)
            self.assertIn("unsupported_declaration_knob", bad_proc.stdout)
            with self.assertRaisesRegex(ValueError, "unsupported_declaration_knob"):
                evaluate_all(c_bad)

    def test_07_full_clean_checkout_verifier_and_tamper_controls(self) -> None:
        aod_root, m2_root = resolve_test_upstreams()
        with tempfile.TemporaryDirectory() as tmp:
            outdir = Path(tmp) / "verify_out"
            summary = verify_manual3(
                root=ROOT,
                aod_root=aod_root,
                manual2_root=m2_root,
                outdir=outdir,
                skip_tamper_self_test=False,
            )
            self.assertEqual(summary["status"], "PASS")
            self.assertTrue(summary["engine_double_run_identical"])
            self.assertEqual(summary["tamper_negative_control"]["result"], "detected")
            self.assertNotEqual(summary["tamper_negative_control"]["observed_exit"], 0)
            self.assertEqual(
                summary["publication_run1"]["manual3_pdf_sha256"],
                summary["publication_run2"]["manual3_pdf_sha256"],
            )

            # Additional tamper negative control: corrupt companion_and_target_isotopes.csv
            bad_m2 = Path(tmp) / "bad_m2_companion"
            create_minimal_manual2_copy(m2_root, bad_m2)
            comp = bad_m2 / "manual2/data/m1/companion_and_target_isotopes.csv"
            comp.write_text(comp.read_text(encoding="utf-8").replace("1233/9344", "1235/9344"), encoding="utf-8")
            py_flags = ["-O", "-B"] if sys.flags.optimize else ["-B"]
            proc = subprocess.run(
                [
                    sys.executable,
                    *py_flags,
                    str(ROOT / "scripts" / "verify_manual3.py"),
                    "--aod-root",
                    str(aod_root),
                    "--manual2-root",
                    str(bad_m2),
                    "--outdir",
                    str(Path(tmp) / "bad_out"),
                    "--skip-tamper-self-test",
                ],
                cwd=ROOT,
                capture_output=True,
                text=True,
            )
            self.assertNotEqual(proc.returncode, 0)
            self.assertIn("MISMATCH", proc.stderr)


if __name__ == "__main__":
    unittest.main()
