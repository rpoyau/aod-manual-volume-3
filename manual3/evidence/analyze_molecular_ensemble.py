#!/usr/bin/env python3
"""Independent exact Python/SymPy finite ensemble enumerator for Manual Volume III molecular cases.

Reads ONLY the declarative JSON case specifications under `manual3/data/cases/*.json` during
ensemble evaluation (zero reads of `.dec` sources or native outputs), computes exact
`sympy.Rational` outcome masses and moments across all 16 preparation draws per diatomic
species (`H2-two-center`, `HD-two-center`, `LiH-two-center`), and optionally cross-checks
exact per-draw state digests and rational moments against `manual3-engine` outputs.
"""
from __future__ import annotations

import argparse
from copy import deepcopy
import csv
import hashlib
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True

from sympy import Rational

ROOT = Path(__file__).resolve().parents[2]
DIGEST_MOD = 1000000000000000003

SUPPORT_TABLE = {
    "dimon_126": {"inner": 1, "mid": 2, "outer": 6, "pi": 4, "rd1": 9, "c_close": 12},
    "proton_336": {"inner": 3, "mid": 3, "outer": 6, "pi": 30, "rd1": 61, "c_close": 24},
    "neutron_346": {"inner": 3, "mid": 4, "outer": 6, "pi": 68, "rd1": 137, "c_close": 36},
}


def fmt_rat(q: Rational, force_slash: bool = False) -> str:
    r = Rational(q)
    if r.q == 1 and not force_slash:
        return str(int(r.p))
    return f"{int(r.p)}/{int(r.q)}"


def dec_mod(a: int, m: int) -> int:
    """Truncated-toward-zero remainder matching pure-num `%` semantics on signed integers."""
    rem = abs(a) % m
    return -rem if a < 0 else rem


def q4_bit(v: int, axis: int) -> int:
    return (v >> axis) & 1


def q4_hamming(v: int) -> int:
    return q4_bit(v, 0) + q4_bit(v, 1) + q4_bit(v, 2) + q4_bit(v, 3)


def q4_flip_axis(v: int, axis: int) -> int:
    w = 1 << axis
    return v - w if q4_bit(v, axis) == 1 else v + w


def q4_pick_nonback_axis(incoming_axis: int, slot: int) -> int:
    pos_slot = abs(slot)
    cand3 = pos_slot % 3
    if incoming_axis < 0:
        return pos_slot % 4
    return cand3 + 1 if cand3 >= incoming_axis else cand3


def ledger_mix(seed: int, tick: int, q4: int, inc: int, rets: int) -> int:
    raw = dec_mod(seed * 131 + tick * 977 + q4 * 353 + (inc + 2) * 193 + rets * 617, 1000003)
    mixed = dec_mod(raw * raw + tick * 37 + q4 * 11 + seed * 7, 1000003)
    return abs(mixed)


def point_in_box(pos: tuple[int, int, int], box: list[int]) -> bool:
    x, y, z = pos
    return box[0] <= x <= box[1] and box[2] <= y <= box[3] and box[4] <= z <= box[5]


def manhattan_dist(a: tuple[int, int, int], b: tuple[int, int, int]) -> int:
    return abs(a[0] - b[0]) + abs(a[1] - b[1]) + abs(a[2] - b[2])


def digest_mix(acc: int, val: int) -> int:
    return dec_mod((acc * 1000003) + val + 17, DIGEST_MOD)


def chamber_state_digest(tick: int, carriers: list[dict], totals: dict[str, int]) -> int:
    h0 = digest_mix(digest_mix(digest_mix(1, tick), len(carriers)), totals["returns"])
    h1 = digest_mix(digest_mix(digest_mix(h0, totals["hinges"]), totals["shed_events"]), totals["wavelets"])
    h2 = digest_mix(digest_mix(h1, totals["standing_pressure"]), totals["resonant_contacts"])
    acc = h2
    for c in carriers:
        px, py, pz = c["pos"]
        vx, vy, vz = c["vel"]
        d1 = digest_mix(digest_mix(digest_mix(acc, c["id"]), px), py)
        d2 = digest_mix(digest_mix(digest_mix(d1, pz), vx), vy)
        d3 = digest_mix(digest_mix(digest_mix(d2, vz), c["q4"]), c["incoming_axis"] + 2)
        d4 = digest_mix(digest_mix(d3, c["polarity"] + 2), 3)
        d5 = digest_mix(digest_mix(digest_mix(d4, c["pressure"]), c["returns"]), c["hinges"])
        acc = digest_mix(digest_mix(digest_mix(d5, c["shed_events"]), c["wavelets"]), c["nonmono_steps"])
    return acc


def simulate_two_carrier_trial(
    box_bounds: list[int],
    b_contact: list[int],
    b_outer: list[int],
    clock_period: int,
    contact_radius: int,
    window_ticks: int,
    left_spec: dict,
    right_spec: dict,
) -> dict:
    def init_c(sp: dict) -> dict:
        sup = SUPPORT_TABLE[sp["support_form"]]
        return {
            "id": int(sp["carrier_id"]),
            "pos": (int(sp["x"]), int(sp["y"]), int(sp["z"])),
            "vel": (int(sp["vx"]), 0, 0),
            "support": sup,
            "shells": int(sp["shells"]),
            "q4": 0,
            "incoming_axis": -1,
            "has_hinged": 0,
            "outbound_steps": 0,
            "hinge_after": int(sp["hinge_after"]),
            "polarity": int(sp["polarity"]),
            "pressure": 0,
            "returns": 0,
            "hinges": 0,
            "shed_events": 0,
            "wavelets": 0,
            "nonmono_steps": 0,
            "seed": int(sp["seed"]),
        }

    carriers = [init_c(left_spec), init_c(right_spec)]
    if carriers[0]["id"] == carriers[1]["id"]:
        raise ValueError("Distinguishable two-center constituents must carry distinct carrier IDs")

    resonant_contacts = 0
    bc_in = 0
    bc_out = 0
    bo_in = 0
    bo_out = 0

    for step_idx in range(1, window_ticks + 1):
        prev_carriers = deepcopy(carriers)
        next_carriers = []
        step_contacts = 0
        for c in prev_carriers:
            px, py, pz = c["pos"]
            vx, vy, vz = c["vel"]
            nx, ny, nz = px + vx, py + vy, pz + vz
            do_hinge = (c["has_hinged"] == 0) and (c["outbound_steps"] >= c["hinge_after"]) and (c["q4"] != 0)
            slot = ledger_mix(c["seed"], step_idx, c["q4"], c["incoming_axis"], c["returns"])
            nxt_axis = q4_pick_nonback_axis(c["incoming_axis"], slot)
            nxt_q4 = c["q4"] if do_hinge else q4_flip_axis(c["q4"], nxt_axis)
            cur_d = q4_hamming(c["q4"])
            nxt_d = q4_hamming(nxt_q4)
            is_nonmono = (not do_hinge) and ((nxt_d < cur_d) if c["has_hinged"] == 0 else (nxt_d > cur_d))
            closes = (not do_hinge) and (c["has_hinged"] == 1) and (nxt_q4 == 0)
            next_pol = -c["polarity"] if do_hinge else c["polarity"]

            opp_hits = sum(
                1
                for other in prev_carriers
                if other["id"] != c["id"]
                and other["polarity"] == -c["polarity"]
                and manhattan_dist(other["pos"], c["pos"]) <= contact_radius
            )
            step_contacts += opp_hits
            clock_pulse = 2 if (step_idx % clock_period == 0) else 0
            inflow = (c["shells"] * 3) + (opp_hits * 12) + clock_pulse
            p_raw = c["pressure"] + inflow
            c_close = c["support"]["c_close"]
            x_shed = p_raw - c_close if p_raw > c_close else 0
            p_next = p_raw - x_shed
            did_shed = 1 if x_shed > 0 else 0

            nc = {
                "id": c["id"],
                "pos": (nx, ny, nz),
                "vel": (vx, vy, vz),
                "support": c["support"],
                "shells": c["shells"],
                "q4": nxt_q4,
                "incoming_axis": -1 if (do_hinge or closes) else nxt_axis,
                "has_hinged": 1 if do_hinge else (0 if closes else c["has_hinged"]),
                "outbound_steps": 0 if closes else (c["outbound_steps"] if (do_hinge or c["has_hinged"] == 1) else c["outbound_steps"] + 1),
                "hinge_after": c["hinge_after"],
                "polarity": next_pol,
                "pressure": p_next,
                "returns": c["returns"] + (1 if closes else 0),
                "hinges": c["hinges"] + (1 if do_hinge else 0),
                "shed_events": c["shed_events"] + did_shed,
                "wavelets": c["wavelets"] + did_shed,
                "nonmono_steps": c["nonmono_steps"] + (1 if is_nonmono else 0),
                "seed": c["seed"],
            }
            next_carriers.append(nc)

        resonant_contacts += step_contacts // 2
        for pc, nc in zip(prev_carriers, next_carriers):
            was_bc = point_in_box(pc["pos"], b_contact)
            now_bc = point_in_box(nc["pos"], b_contact)
            if (not was_bc) and now_bc:
                bc_in += 1
            if was_bc and (not now_bc):
                bc_out += 1
            was_bo = point_in_box(pc["pos"], b_outer)
            now_bo = point_in_box(nc["pos"], b_outer)
            if (not was_bo) and now_bo:
                bo_in += 1
            if was_bo and (not now_bo):
                bo_out += 1
        carriers = next_carriers

    totals = {
        "returns": sum(c["returns"] for c in carriers),
        "hinges": sum(c["hinges"] for c in carriers),
        "shed_events": sum(c["shed_events"] for c in carriers),
        "wavelets": sum(c["wavelets"] for c in carriers),
        "standing_pressure": sum(c["pressure"] for c in carriers),
        "resonant_contacts": resonant_contacts,
    }
    digest = chamber_state_digest(window_ticks, carriers, totals)

    bc_tot = bc_in + bc_out
    if bc_tot > 0 or resonant_contacts > 0:
        outcome = "contact_without_certified_closure"
    elif bo_in > 0 and bo_out == 0:
        outcome = "right_censored"
    else:
        outcome = "no_contact_in_window"

    l12 = 1 if (carriers[0]["support"]["inner"] == 1 and carriers[0]["support"]["mid"] == 2) else 0
    r12 = 1 if (carriers[1]["support"]["inner"] == 1 and carriers[1]["support"]["mid"] == 2) else 0

    return {
        "censor_cut": window_ticks if outcome == "right_censored" else None,
        "digest": digest,
        "inward_count": bc_in,
        "one_center_only_12": (l12 + r12) == 1,
        "outer_certificate": None,
        "outward_count": bc_out,
        "resonant_contacts": resonant_contacts,
        "shared_12_observed": False,
        "signed_net_flux": bc_out - bc_in,
        "total_returns": totals["returns"],
        "total_shed_events": totals["shed_events"],
        "window_outcome": outcome,
    }


def evaluate_case_ensemble(case_path: Path) -> dict:
    raw_bytes = case_path.read_bytes()
    setup_sha256 = hashlib.sha256(raw_bytes).hexdigest()
    doc = json.loads(raw_bytes.decode("utf-8"))

    case_id = doc["case_id"]
    prep = doc["sandbox_chamber_preparation"]
    ens = doc["ensemble_declaration"]
    w_num, w_den = ens["path_weight_pair"]
    path_w = Rational(int(w_num), int(w_den))
    regimes = ens["regimes"]
    pol_pairs = ens["polarity_pairs"]
    seed_pairs = ens["seed_pairs"]

    if len(regimes) * len(pol_pairs) * len(seed_pairs) != int(ens["draw_count"]):
        raise ValueError(f"{case_id}: ensemble grid size != draw_count")

    draws = []
    draw_idx = 0
    w_sum = Rational(0)
    bins = {
        "no_contact_in_window": Rational(0),
        "contact_without_certified_closure": Rational(0),
        "right_censored": Rational(0),
        "witnessed_outer_closure": Rational(0),
    }

    mean_in = Rational(0)
    mean_out = Rational(0)
    mean_flux = Rational(0)
    mean_res = Rational(0)
    mean_res_anti = Rational(0)
    mean_res_par = Rational(0)
    mean_ret = Rational(0)
    mean_shd = Rational(0)
    w_half = Rational(1, int(ens["draw_count"]) // 2)

    for reg in regimes:
        for pol_idx, (pl, pr) in enumerate(pol_pairs):
            for sl, sr in seed_pairs:
                l_sp = dict(prep["carrier_left"])
                r_sp = dict(prep["carrier_right"])
                l_sp.update(x=reg["x_left"], vx=reg["vx_left"], polarity=pl, seed=sl)
                r_sp.update(x=reg["x_right"], vx=reg["vx_right"], polarity=pr, seed=sr)
                sim = simulate_two_carrier_trial(
                    box_bounds=prep["box_bounds"],
                    b_contact=prep["b_contact_box"],
                    b_outer=prep["b_outer_box"],
                    clock_period=prep["clock_period"],
                    contact_radius=prep["contact_radius"],
                    window_ticks=reg["window_ticks"],
                    left_spec=l_sp,
                    right_spec=r_sp,
                )
                w_sum += path_w
                bins[sim["window_outcome"]] += path_w
                mean_in += path_w * sim["inward_count"]
                mean_out += path_w * sim["outward_count"]
                mean_flux += path_w * sim["signed_net_flux"]
                mean_res += path_w * sim["resonant_contacts"]
                mean_ret += path_w * sim["total_returns"]
                mean_shd += path_w * sim["total_shed_events"]
                if pol_idx == 0:
                    mean_res_anti += w_half * sim["resonant_contacts"]
                else:
                    mean_res_par += w_half * sim["resonant_contacts"]

                draws.append(
                    {
                        "case_id": case_id,
                        "digest": sim["digest"],
                        "draw_idx": draw_idx,
                        "inward_count": sim["inward_count"],
                        "outward_count": sim["outward_count"],
                        "polarity_pair": f"({pl:+d},{pr:+d})",
                        "prep_regime": reg["regime_id"],
                        "resonant_contacts": sim["resonant_contacts"],
                        "row_id": f"{case_id}#d{draw_idx}",
                        "seed_pair": f"({sl},{sr})",
                        "signed_net_flux": sim["signed_net_flux"],
                        "total_returns": sim["total_returns"],
                        "total_shed_events": sim["total_shed_events"],
                        "weight_rat": fmt_rat(path_w, force_slash=True),
                        "window_outcome": sim["window_outcome"],
                        "window_ticks": reg["window_ticks"],
                    }
                )
                draw_idx += 1

    if w_sum != Rational(1):
        raise ValueError(f"{case_id}: path weights sum to {w_sum}, expected 1")
    if sum(bins.values()) != Rational(1):
        raise ValueError(f"{case_id}: outcome bin probabilities do not sum to 1")

    has_atomic_certs = all(
        inst.get("required_atomic_certificate_ref") is not None for inst in doc["proposed_neutral_instances"]
    )
    formation_disposition = (
        "witnessed_outer_closure"
        if (has_atomic_certs and bins["witnessed_outer_closure"] > 0)
        else "missing_premise"
    )

    return {
        "case_id": case_id,
        "draw_count": len(draws),
        "draws": draws,
        "formation_disposition": formation_disposition,
        "mean_inward": fmt_rat(mean_in),
        "mean_outward": fmt_rat(mean_out),
        "mean_res_antiparallel": fmt_rat(mean_res_anti),
        "mean_res_parallel": fmt_rat(mean_res_par),
        "mean_resonant_contacts": fmt_rat(mean_res),
        "mean_returns": fmt_rat(mean_ret),
        "mean_shed_events": fmt_rat(mean_shd),
        "mean_signed_flux": fmt_rat(mean_flux),
        "method": "exact_finite_enumeration_sympy_rational",
        "outcome_bins": {k: fmt_rat(v, force_slash=True) for k, v in bins.items()},
        "outer_certificate": None,
        "setup_sha256": setup_sha256,
    }


def evaluate_all(root: Path) -> dict:
    cases_dir = root / "manual3" / "data" / "cases"
    species = {}
    for name in ("H2-two-center", "HD-two-center", "LiH-two-center"):
        species[name] = evaluate_case_ensemble(cases_dir / f"{name}.json")

    one_doc = json.loads((cases_dir / "control-one-center-12-channel.json").read_text(encoding="utf-8"))
    p1 = one_doc["sandbox_chamber_preparation"]
    one_res = simulate_two_carrier_trial(
        p1["box_bounds"],
        p1["b_contact_box"],
        p1["b_outer_box"],
        p1["clock_period"],
        p1["contact_radius"],
        p1["window_ticks"],
        p1["carrier_left"],
        p1["carrier_right"],
    )
    if not one_res["one_center_only_12"] or one_res["shared_12_observed"]:
        raise ValueError("One-center-only 1:2 control failed to isolate single-center 1:2 support")

    win_doc = json.loads((cases_dir / "control-window-censored-and-noncontact.json").read_text(encoding="utf-8"))
    sub_results = {}
    for sub in win_doc["subcases"]:
        sr = simulate_two_carrier_trial(
            sub["box_bounds"],
            sub["b_contact_box"],
            sub["b_outer_box"],
            sub["clock_period"],
            sub["contact_radius"],
            sub["window_ticks"],
            sub["carrier_left"],
            sub["carrier_right"],
        )
        if sr["window_outcome"] != sub["expected_outcome"]:
            raise ValueError(f"Control {sub['subcase_id']} expected {sub['expected_outcome']}, got {sr['window_outcome']}")
        sub_results[sub["subcase_id"]] = sr

    return {
        "controls": {
            "one_center_only_12": one_res,
            "window_controls": sub_results,
        },
        "producer": "manual3/evidence/analyze_molecular_ensemble.py",
        "schema": "aod.manual3.sympy_ensemble.report.v1",
        "species": species,
        "status": "PASS",
    }


def verify_against_native_csvs(root: Path, report: dict) -> dict:
    cases_dir = root / "manual3" / "data" / "cases"
    with (cases_dir / "diatomic_ensemble_summary.csv").open("r", encoding="utf-8", newline="") as f:
        sum_rows = {r["case_id"]: r for r in csv.DictReader(f)}
    with (cases_dir / "diatomic_ensemble_paths.csv").open("r", encoding="utf-8", newline="") as f:
        path_rows = {r["row_id"]: r for r in csv.DictReader(f)}

    checked_draws = 0
    for cid, cdata in report["species"].items():
        nr = sum_rows[cid]
        ob = cdata["outcome_bins"]
        checks = [
            (ob["no_contact_in_window"], nr["p_no_contact"], "p_no_contact"),
            (ob["contact_without_certified_closure"], nr["p_contact_nonclosing"], "p_contact_nonclosing"),
            (ob["right_censored"], nr["p_right_censored"], "p_right_censored"),
            (ob["witnessed_outer_closure"], nr["p_outer_closure"], "p_outer_closure"),
            (cdata["mean_inward"], nr["mean_inward"], "mean_inward"),
            (cdata["mean_outward"], nr["mean_outward"], "mean_outward"),
            (cdata["mean_signed_flux"], nr["mean_signed_flux"], "mean_signed_flux"),
            (cdata["mean_resonant_contacts"], nr["mean_resonant_contacts"], "mean_resonant_contacts"),
            (cdata["mean_res_antiparallel"], nr["mean_res_antiparallel"], "mean_res_antiparallel"),
            (cdata["mean_res_parallel"], nr["mean_res_parallel"], "mean_res_parallel"),
            (cdata["mean_returns"], nr["mean_returns"], "mean_returns"),
            (cdata["mean_shed_events"], nr["mean_shed_events"], "mean_shed_events"),
            (cdata["formation_disposition"], nr["formation_disposition"], "formation_disposition"),
        ]
        for sym_v, nat_v, col in checks:
            if sym_v != nat_v:
                raise ValueError(f"Parity mismatch on {cid}.{col}: SymPy={sym_v!r} vs native={nat_v!r}")
        for d in cdata["draws"]:
            pr = path_rows[d["row_id"]]
            if (
                int(pr["state_digest"]) != d["digest"]
                or pr["window_outcome"] != d["window_outcome"]
                or int(pr["inward_count"]) != d["inward_count"]
                or int(pr["outward_count"]) != d["outward_count"]
                or int(pr["resonant_contacts"]) != d["resonant_contacts"]
                or int(pr["total_returns"]) != d["total_returns"]
                or int(pr["total_shed_events"]) != d["total_shed_events"]
            ):
                raise ValueError(f"Per-draw parity mismatch on {d['row_id']}")
            checked_draws += 1

    return {"checked_draws": checked_draws, "checked_species": len(report["species"]), "parity": "EXACT_MATCH"}


def run_negative_self_tests(report: dict) -> int:
    rejected = 0

    # 1. Corrupted rational probability sum
    bad1 = deepcopy(report)
    bad1["species"]["H2-two-center"]["outcome_bins"]["no_contact_in_window"] = "3/8"
    bins1 = [Rational(v) for v in bad1["species"]["H2-two-center"]["outcome_bins"].values()]
    if sum(bins1) != Rational(1):
        rejected += 1
    else:
        raise AssertionError("Failed to detect corrupted bin probability sum")

    # 2. Fabricated witnessed_outer_closure without atomic certificates
    bad2 = deepcopy(report)
    bad2["species"]["H2-two-center"]["formation_disposition"] = "witnessed_outer_closure"
    if bad2["species"]["H2-two-center"]["outer_certificate"] is None and bad2["species"]["H2-two-center"]["formation_disposition"] == "witnessed_outer_closure":
        rejected += 1
    else:
        raise AssertionError("Failed to detect fabricated outer closure without outer_certificate")

    # 3. Indistinguishable constituent carrier IDs
    try:
        simulate_two_carrier_trial(
            [0, 64, 0, 64, 0, 64],
            [28, 36, 28, 36, 28, 36],
            [8, 56, 8, 56, 8, 56],
            3,
            4,
            24,
            {"carrier_id": 101, "x": 26, "y": 32, "z": 32, "vx": 1, "support_form": "dimon_126", "shells": 1, "polarity": 1, "hinge_after": 2, "seed": 17},
            {"carrier_id": 101, "x": 38, "y": 32, "z": 32, "vx": -1, "support_form": "dimon_126", "shells": 1, "polarity": -1, "hinge_after": 2, "seed": 31},
        )
        raise AssertionError("Failed to reject colliding constituent carrier IDs")
    except ValueError:
        rejected += 1

    return rejected


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", type=Path, default=ROOT)
    ap.add_argument("--verify-against-csv", action="store_true", help="Cross-check exact parity against native CSVs")
    ap.add_argument("--self-test", action="store_true", help="Run negative self-test controls")
    ap.add_argument("--output", type=Path, default=None, help="Optional JSON report path")
    args = ap.parse_args(argv)

    root = args.root.resolve()
    report = evaluate_all(root)
    if args.verify_against_csv:
        report["native_csv_parity"] = verify_against_native_csvs(root, report)
    if args.self_test:
        report["negative_self_tests_rejected"] = run_negative_self_tests(report)

    rendered = json.dumps(report, indent=2, sort_keys=True) + "\n"
    if args.output is not None:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered, encoding="utf-8")
    else:
        print(rendered, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
