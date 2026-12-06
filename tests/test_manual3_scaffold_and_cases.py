#!/usr/bin/env python3
"""Unit and integration test suite for Manual Volume III (`VOL3` & `MOLECULE`).

Runs cleanly under both `python3 -B -m pytest` and `python3 -OB -m pytest`.
"""
from __future__ import annotations

import csv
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
    evaluate_all,
    run_negative_self_tests,
    verify_against_native_csvs,
)
from scripts.verify_foundation_binding import verify_against_committed
from scripts.verify_manual3 import create_minimal_manual2_copy, verify_manual3


def resolve_test_upstreams() -> tuple[Path, Path]:
    aod_default = ROOT.parent / "wt-r04-aod-integrated" if (ROOT.parent / "wt-r04-aod-integrated").is_dir() else ROOT.parent / "aod"
    m2_default = ROOT.parent / "wt-r04-vol2" if (ROOT.parent / "wt-r04-vol2").is_dir() else ROOT.parent / "aod-manual-volume-2"
    aod_env = os.environ.get("AOD_ROOT", str(aod_default))
    m2_env = os.environ.get("MANUAL2_ROOT", str(m2_default))
    return Path(aod_env).resolve(), Path(m2_env).resolve()


class TestManual3ScaffoldAndMolecularCases(unittest.TestCase):
    def test_01_single_copy_dec_and_foundation_binding(self) -> None:
        self.assertFalse((ROOT / "dec").exists(), "Duplicate local dec/ directory is forbidden")
        aod_root, m2_root = resolve_test_upstreams()
        res = verify_against_committed(ROOT, aod_root, m2_root, require_upstreams=True)
        self.assertEqual(res["status"], "PASS")
        self.assertEqual(res["frozen_main_file_count"], 60)
        self.assertEqual(res["upstream_dec_file_count"], 22)
        self.assertEqual(res["manual2_constituent_file_count"], 5)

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
        self.assertEqual(rejected, 3)
        for cid in ("H2-two-center", "HD-two-center", "LiH-two-center"):
            sp = report["species"][cid]
            self.assertEqual(sp["formation_disposition"], "missing_premise")
            self.assertIsNone(sp["outer_certificate"])
            self.assertEqual(sp["outcome_bins"]["witnessed_outer_closure"], "0/1")
            self.assertEqual(sp["outcome_bins"]["no_contact_in_window"], "1/4")
            self.assertEqual(sp["outcome_bins"]["contact_without_certified_closure"], "1/2")
            self.assertEqual(sp["outcome_bins"]["right_censored"], "1/4")

    def test_05_full_clean_checkout_verifier_and_tamper_controls(self) -> None:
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
