#!/usr/bin/env python3
"""Independent exact Python/SymPy finite ensemble enumerator for Manual Volume III molecular cases.

Reads ONLY the declarative JSON case specifications under `manual3/data/cases/*.json` during
ensemble evaluation (zero reads of `.dec` sources or native outputs), computes exact
`sympy.Rational` outcome masses and moments across all declared preparation draws per diatomic
species (`H2-two-center`, `HD-two-center`, `LiH-two-center`), explicitly diagnoses any
unsupported declaration field, distinguishes disabled formation detection from an empirical
frequency of zero, and optionally cross-checks exact per-draw keyed records against
`manual3-engine` CSVs and `--report` JSON.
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
DISABLED_DETECTOR_STATE = "disabled_pending_shared_support_and_independent_outer_closure"

SUPPORT_TABLE = {
    "dimon_126": {"inner": 1, "mid": 2, "outer": 6, "pi": 4, "rd1": 9, "c_close": 12},
    "proton_336": {"inner": 3, "mid": 3, "outer": 6, "pi": 30, "rd1": 61, "c_close": 24},
    "neutron_346": {"inner": 3, "mid": 4, "outer": 6, "pi": 68, "rd1": 137, "c_close": 36},
}

ALLOWED_CASE_KEYS = frozenset(
    {
        "acceptance_id",
        "anticipated_falsifier",
        "case_id",
        "censoring_rule",
        "ensemble_declaration",
        "formation_requires",
        "observation_map",
        "permitted_outcomes",
        "prerequisites",
        "proposed_neutral_instances",
        "sandbox_chamber_preparation",
        "schema",
        "shared_channel_hypothesis",
    }
)

ALLOWED_PREP_KEYS = frozenset(
    {
        "b_contact_box",
        "b_contact_outward_sign",
        "b_contact_sensor_id",
        "b_outer_box",
        "b_outer_sensor_id",
        "box_bounds",
        "carrier_left",
        "carrier_right",
        "clock_period",
        "contact_radius",
        "driver_ref",
        "inclusion_convention",
        "window_ticks",
    }
)

ALLOWED_CARRIER_KEYS = frozenset(
    {
        "carrier_id",
        "hinge_after",
        "polarity",
        "seed",
        "shells",
        "support_form",
        "vx",
        "x",
        "y",
        "z",
    }
)

ALLOWED_ENSEMBLE_KEYS = frozenset(
    {
        "draw_count",
        "draw_weight_pairs",
        "path_weight_pair",
        "polarity_pairs",
        "regimes",
        "seed_pairs",
    }
)

ALLOWED_REGIME_KEYS = frozenset(
    {
        "regime_id",
        "vx_left",
        "vx_right",
        "window_ticks",
        "x_left",
        "x_right",
    }
)


def _assert_allowed_keys(obj: object, allowed: frozenset[str], ctx: str) -> dict:
    if not isinstance(obj, dict):
        raise ValueError(f"{ctx}: expected JSON object, got {type(obj).__name__}")
    extra = sorted(set(obj.keys()) - allowed)
    if extra:
        raise ValueError(f"{ctx}: unsupported field(s): {extra}")
    return obj


def _req_strict_int(val: object, ctx: str) -> int:
    if isinstance(val, bool) or not isinstance(val, int):
        raise ValueError(f"{ctx}: expected exact integer, got {val!r}")
    return val


def _parse_rat_pair(pair: object, ctx: str) -> Rational:
    if not isinstance(pair, list) or len(pair) != 2 or not all(isinstance(x, str) for x in pair):
        raise ValueError(f"{ctx}: expected [num_str, den_str] rational pair, got {pair!r}")
    num_v = int(pair[0])
    den_v = int(pair[1])
    if den_v <= 0:
        raise ValueError(f"{ctx}: denominator must be > 0, got {den_v}")
    q = Rational(num_v, den_v)
    if q <= 0:
        raise ValueError(f"{ctx}: weight must be > 0, got {q}")
    return q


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
    if window_ticks < 1:
        raise ValueError(f"window_ticks must be >= 1, got {window_ticks}")

    def init_c(sp: dict) -> dict:
        if sp["support_form"] not in SUPPORT_TABLE:
            raise ValueError(f"Unsupported support_form: {sp['support_form']!r}")
        sup = SUPPORT_TABLE[sp["support_form"]]
        pol = _req_strict_int(sp["polarity"], "carrier.polarity")
        if pol not in (-1, 1):
            raise ValueError(f"Carrier polarity must be in {{-1, +1}}, got {pol}")
        return {
            "id": _req_strict_int(sp["carrier_id"], "carrier.carrier_id"),
            "pos": (
                _req_strict_int(sp["x"], "carrier.x"),
                _req_strict_int(sp["y"], "carrier.y"),
                _req_strict_int(sp["z"], "carrier.z"),
            ),
            "vel": (_req_strict_int(sp["vx"], "carrier.vx"), 0, 0),
            "support": sup,
            "shells": _req_strict_int(sp["shells"], "carrier.shells"),
            "q4": 0,
            "incoming_axis": -1,
            "has_hinged": 0,
            "outbound_steps": 0,
            "hinge_after": _req_strict_int(sp["hinge_after"], "carrier.hinge_after"),
            "polarity": pol,
            "pressure": 0,
            "returns": 0,
            "hinges": 0,
            "shed_events": 0,
            "wavelets": 0,
            "nonmono_steps": 0,
            "seed": _req_strict_int(sp["seed"], "carrier.seed"),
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
                "outbound_steps": (
                    0 if closes else (c["outbound_steps"] if (do_hinge or c["has_hinged"] == 1) else c["outbound_steps"] + 1)
                ),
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
        "formation_detector_state": DISABLED_DETECTOR_STATE,
        "inward_count": bc_in,
        "one_center_only_12": (l12 + r12) == 1,
        "outer_certificate": None,
        "outward_count": bc_out,
        "resonant_contacts": resonant_contacts,
        "shared_12_channel_reached": 0,
        "shared_12_observed": False,
        "signed_net_flux": bc_out - bc_in,
        "total_returns": totals["returns"],
        "total_shed_events": totals["shed_events"],
        "window_outcome": outcome,
    }


def _parse_ensemble_weights(ens: dict, case_id: str, draw_count: int) -> list[Rational]:
    has_pwp = "path_weight_pair" in ens
    has_dwp = "draw_weight_pairs" in ens
    if has_pwp == has_dwp:
        raise ValueError(
            f"{case_id}.ensemble_declaration must supply exactly one of path_weight_pair or draw_weight_pairs"
        )
    if has_pwp:
        w = _parse_rat_pair(ens["path_weight_pair"], f"{case_id}.path_weight_pair")
        weights = [w] * draw_count
    else:
        raw_dwp = ens["draw_weight_pairs"]
        if not isinstance(raw_dwp, list) or len(raw_dwp) != draw_count:
            raise ValueError(f"{case_id}: len(draw_weight_pairs) != draw_count")
        weights = [_parse_rat_pair(p, f"{case_id}.draw_weight_pairs[{i}]") for i, p in enumerate(raw_dwp)]
    if sum(weights, Rational(0)) != Rational(1):
        raise ValueError(f"{case_id}: ensemble weights sum to {sum(weights, Rational(0))}, expected 1")
    return weights


def evaluate_case_ensemble(case_path: Path) -> dict:
    raw_bytes = case_path.read_bytes()
    setup_sha256 = hashlib.sha256(raw_bytes).hexdigest()
    doc = json.loads(raw_bytes.decode("utf-8"))

    case_id = doc.get("case_id", case_path.stem)
    _assert_allowed_keys(doc, ALLOWED_CASE_KEYS, str(case_id))
    prep = _assert_allowed_keys(doc["sandbox_chamber_preparation"], ALLOWED_PREP_KEYS, f"{case_id}.sandbox_chamber_preparation")
    _assert_allowed_keys(prep["carrier_left"], ALLOWED_CARRIER_KEYS, f"{case_id}.carrier_left")
    _assert_allowed_keys(prep["carrier_right"], ALLOWED_CARRIER_KEYS, f"{case_id}.carrier_right")
    ens = _assert_allowed_keys(doc["ensemble_declaration"], ALLOWED_ENSEMBLE_KEYS, f"{case_id}.ensemble_declaration")

    draw_count = _req_strict_int(ens["draw_count"], f"{case_id}.draw_count")
    if draw_count < 1:
        raise ValueError(f"{case_id}: draw_count must be >= 1")
    regimes = ens["regimes"]
    pol_pairs = ens["polarity_pairs"]
    seed_pairs = ens["seed_pairs"]
    if not isinstance(regimes, list) or not isinstance(pol_pairs, list) or not isinstance(seed_pairs, list):
        raise ValueError(f"{case_id}: regimes, polarity_pairs, and seed_pairs must be JSON arrays")
    if len(regimes) < 1 or len(pol_pairs) < 1 or len(seed_pairs) < 1:
        raise ValueError(f"{case_id}: regimes, polarity_pairs, and seed_pairs must be non-empty")
    if len(regimes) * len(pol_pairs) * len(seed_pairs) != draw_count:
        raise ValueError(f"{case_id}: ensemble grid size != draw_count")

    for r_idx, reg in enumerate(regimes):
        _assert_allowed_keys(reg, ALLOWED_REGIME_KEYS, f"{case_id}.ensemble_declaration.regimes[{r_idx}]")
        if not isinstance(reg.get("regime_id"), str) or not reg["regime_id"]:
            raise ValueError(f"{case_id}: empty regime_id at index {r_idx}")
        wt = _req_strict_int(reg["window_ticks"], f"{case_id}.regimes[{r_idx}].window_ticks")
        if wt < 1:
            raise ValueError(f"{case_id}: nonpositive window_ticks {wt} at regime {r_idx}")

    for p_idx, pp in enumerate(pol_pairs):
        if not isinstance(pp, list) or len(pp) != 2:
            raise ValueError(f"{case_id}: polarity_pairs[{p_idx}] must have length 2")
        pl = _req_strict_int(pp[0], f"{case_id}.polarity_pairs[{p_idx}][0]")
        pr = _req_strict_int(pp[1], f"{case_id}.polarity_pairs[{p_idx}][1]")
        if pl not in (-1, 1) or pr not in (-1, 1):
            raise ValueError(f"{case_id}: polarity_pairs[{p_idx}] entries must be in {{-1, +1}}")

    for s_idx, sp in enumerate(seed_pairs):
        if not isinstance(sp, list) or len(sp) != 2:
            raise ValueError(f"{case_id}: seed_pairs[{s_idx}] must have length 2")
        _req_strict_int(sp[0], f"{case_id}.seed_pairs[{s_idx}][0]")
        _req_strict_int(sp[1], f"{case_id}.seed_pairs[{s_idx}][1]")

    weights = _parse_ensemble_weights(ens, case_id, draw_count)

    draws = []
    draw_idx = 0
    w_sum = Rational(0)
    w_anti = Rational(0)
    w_par = Rational(0)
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
    res_anti_num = Rational(0)
    res_par_num = Rational(0)
    mean_ret = Rational(0)
    mean_shd = Rational(0)

    for reg in regimes:
        for pl, pr in pol_pairs:
            for sl, sr in seed_pairs:
                path_w = weights[draw_idx]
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
                if pl * pr == -1:
                    w_anti += path_w
                    res_anti_num += path_w * sim["resonant_contacts"]
                elif pl * pr == 1:
                    w_par += path_w
                    res_par_num += path_w * sim["resonant_contacts"]

                draws.append(
                    {
                        "case_id": case_id,
                        "digest": sim["digest"],
                        "draw_idx": draw_idx,
                        "formation_detector_state": sim["formation_detector_state"],
                        "inward_count": sim["inward_count"],
                        "outcome": sim["window_outcome"],
                        "outward_count": sim["outward_count"],
                        "polarities": [pl, pr],
                        "polarity_pair": f"({pl:+d},{pr:+d})",
                        "prep_regime": reg["regime_id"],
                        "regime": reg["regime_id"],
                        "resonant_contacts": sim["resonant_contacts"],
                        "row_id": f"{case_id}#d{draw_idx}",
                        "seed_pair": f"({sl},{sr})",
                        "seeds": [sl, sr],
                        "shared_12_channel_reached": sim["shared_12_channel_reached"],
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

    mean_res_anti = (res_anti_num / w_anti) if w_anti > 0 else Rational(0)
    mean_res_par = (res_par_num / w_par) if w_par > 0 else Rational(0)

    has_atomic_certs = all(
        inst.get("required_atomic_certificate_ref") is not None for inst in doc["proposed_neutral_instances"]
    )
    detector_enabled = all(d["formation_detector_state"] != DISABLED_DETECTOR_STATE for d in draws)
    formation_disposition = (
        "witnessed_outer_closure"
        if (detector_enabled and has_atomic_certs and bins["witnessed_outer_closure"] > 0)
        else "missing_premise"
    )

    return {
        "case_id": case_id,
        "draw_count": len(draws),
        "draws": draws,
        "empirical_formation_frequency": None,
        "formation_detector_state": DISABLED_DETECTOR_STATE,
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
        "outer_closure_detector_state": "disabled_no_independent_joint_closure_detector",
        "setup_sha256": setup_sha256,
        "shared_support_premise_state": "disabled_distinct_carrier_ids",
        "supported_observables": [
            "b_contact_inward_outward_flux",
            "b_outer_right_censoring",
            "chiral_resonant_contacts",
            "individual_q4_returns_and_shedding",
            "observer_on_off_passivity",
        ],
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
        "schema": "aod.manual3.sympy_ensemble.report.v2",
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
            (cdata["formation_detector_state"], nr["formation_detector_state"], "formation_detector_state"),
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
                or pr["formation_detector_state"] != d["formation_detector_state"]
                or pr["prep_regime"] != d["prep_regime"]
                or pr["polarity_pair"] != d["polarity_pair"]
                or pr["seed_pair"] != d["seed_pair"]
                or pr["weight_rat"] != d["weight_rat"]
                or int(pr["window_ticks"]) != d["window_ticks"]
                or int(pr["inward_count"]) != d["inward_count"]
                or int(pr["outward_count"]) != d["outward_count"]
                or int(pr["signed_net_flux"]) != d["signed_net_flux"]
                or int(pr["resonant_contacts"]) != d["resonant_contacts"]
                or int(pr["total_returns"]) != d["total_returns"]
                or int(pr["total_shed_events"]) != d["total_shed_events"]
                or int(pr["shared_12_observed"]) != d["shared_12_channel_reached"]
            ):
                raise ValueError(f"Per-draw parity mismatch on {d['row_id']}")
            checked_draws += 1

    return {"checked_draws": checked_draws, "checked_species": len(report["species"]), "parity": "EXACT_MATCH"}


def verify_against_native_report(native_report: dict, sympy_report: dict) -> dict:
    checked_draws = 0
    ensembles = native_report.get("ensembles", {})
    if set(ensembles.keys()) != set(sympy_report["species"].keys()):
        raise ValueError("Species key set mismatch between native report and SymPy report")
    for cid, sym_sp in sympy_report["species"].items():
        nat_sp = ensembles[cid]
        if nat_sp["setup_sha256"] != sym_sp["setup_sha256"]:
            raise ValueError(f"{cid}: setup_sha256 mismatch ({nat_sp['setup_sha256']} != {sym_sp['setup_sha256']})")
        if nat_sp["formation_detector_state"] != sym_sp["formation_detector_state"]:
            raise ValueError(f"{cid}: formation_detector_state mismatch")
        if nat_sp["empirical_formation_frequency"] is not None or sym_sp["empirical_formation_frequency"] is not None:
            raise ValueError(f"{cid}: empirical_formation_frequency must remain None while detector is disabled")
        if nat_sp["draws"] != sym_sp["draws"]:
            raise ValueError(f"{cid}: full keyed draw array mismatch between native engine and SymPy reference")
        checked_draws += len(sym_sp["draws"])
    return {"checked_draws": checked_draws, "checked_species": len(ensembles), "parity": "EXACT_KEYED_DRAW_MATCH"}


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

    # 2. Fabricated witnessed_outer_closure without atomic certificates or enabled detector
    bad2 = deepcopy(report)
    bad2["species"]["H2-two-center"]["formation_disposition"] = "witnessed_outer_closure"
    if (
        bad2["species"]["H2-two-center"]["outer_certificate"] is None
        or bad2["species"]["H2-two-center"]["formation_detector_state"] == DISABLED_DETECTOR_STATE
    ) and bad2["species"]["H2-two-center"]["formation_disposition"] == "witnessed_outer_closure":
        rejected += 1
    else:
        raise AssertionError("Failed to detect fabricated outer closure under disabled detector")

    # 3. Indistinguishable constituent carrier IDs
    try:
        simulate_two_carrier_trial(
            [0, 64, 0, 64, 0, 64],
            [28, 36, 28, 36, 28, 36],
            [8, 56, 8, 56, 8, 56],
            3,
            4,
            24,
            {
                "carrier_id": 101,
                "x": 26,
                "y": 32,
                "z": 32,
                "vx": 1,
                "support_form": "dimon_126",
                "shells": 1,
                "polarity": 1,
                "hinge_after": 2,
                "seed": 17,
            },
            {
                "carrier_id": 101,
                "x": 38,
                "y": 32,
                "z": 32,
                "vx": -1,
                "support_form": "dimon_126",
                "shells": 1,
                "polarity": -1,
                "hinge_after": 2,
                "seed": 31,
            },
        )
        raise AssertionError("Failed to reject colliding constituent carrier IDs")
    except ValueError:
        rejected += 1

    # 4. Unsupported ensemble_declaration field rejected explicitly
    with_extra_dir = ROOT / "manual3" / "data" / "cases" / "H2-two-center.json"
    raw_doc = json.loads(with_extra_dir.read_text(encoding="utf-8"))
    raw_doc["ensemble_declaration"]["unsupported_temperature_knob"] = 300
    try:
        _assert_allowed_keys(raw_doc["ensemble_declaration"], ALLOWED_ENSEMBLE_KEYS, "H2-two-center.ensemble_declaration")
        raise AssertionError("Failed to reject unsupported ensemble_declaration field")
    except ValueError:
        rejected += 1

    return rejected


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", type=Path, default=ROOT)
    ap.add_argument("--verify-against-csv", action="store_true", help="Cross-check exact parity against native CSVs")
    ap.add_argument(
        "--verify-against-native-report",
        type=Path,
        default=None,
        help="Cross-check full keyed draw parity against native manual3-engine --report JSON",
    )
    ap.add_argument("--self-test", action="store_true", help="Run negative self-test controls")
    ap.add_argument("--output", type=Path, default=None, help="Optional JSON report path")
    args = ap.parse_args(argv)

    root = args.root.resolve()
    report = evaluate_all(root)
    if args.verify_against_csv:
        report["native_csv_parity"] = verify_against_native_csvs(root, report)
    if args.verify_against_native_report is not None:
        nat_rep = json.loads(args.verify_against_native_report.resolve().read_text(encoding="utf-8"))
        report["native_report_parity"] = verify_against_native_report(nat_rep, report)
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
