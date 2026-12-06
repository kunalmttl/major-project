"""
End-to-End Closed-Loop Power Hardware-in-the-Loop (PHIL) Controller
===================================================================
Integrates all DDET-MTD components with the ITECH IT7912P-350-90 Grid Simulator:
  1. Hardware DAQ (LAN TCP Socket 192.168.29.167:30000 / VISA / Mock fallback)
  2. Per-unit coupling onto the IEEE 14-bus State Estimator (PyPower)
  3. Toggleable Benign Physical Transient (Voltage Sag) vs Stealthy FDIA Injection (MITM)
  4. Classical Chi-Squared BDD (Baseline - Blind to Stealthy FDIA)
  5. Stage 1: PyTorch LSTM-Autoencoder Watchdog & Spatial Attack Localization
  6. Bridge: Physics-Constrained Attack Vector Recovery c_hat
  7. Stage 2: Convex Bilevel MTD Solver (CVXPY + MOSEK/CLARABEL/SCS)
  8. Hardware Actuation (IT7912P Programmable Inductance) & Post-MTD BDD Verification

Usage:
  Offline simulation (any laptop):
    python scripts/phil_closed_loop.py --mode mock --scenario all
  Live lab testbed (connected via Ethernet to IT7912P):
    python scripts/phil_closed_loop.py --mode live --ip 192.168.29.167 --port 30000 --v-rms 110 --scenario all
"""

from __future__ import annotations

import argparse
import copy
import os
import sys
import time
from typing import Any, Dict, List

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import torch

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SCRIPT_DIR)
DDET_MTD_DIR = os.path.join(PROJECT_ROOT, "DDET-MTD")

if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)
if DDET_MTD_DIR not in sys.path:
    sys.path.insert(0, DDET_MTD_DIR)

from it7912p_driver import (
    DEFAULT_IP,
    DEFAULT_PORT,
    IT7912PController,
    resolve_virtual_rl_load,
)


def _apply_virtual_load_if_unloaded(hw: Dict[str, Any], virtual_load_mode: str) -> Dict[str, Any]:
    """
    Substitute coupled 3-phase Virtual RL Load power/current when IT7912P terminals are unloaded
    (auto-triggered for I_rms < 0.2 A or forced via 'always'), while keeping real hardware V_rms,
    frequency, and programmable impedance L/R values.
    """
    active, (_, i_v, p_v, q_v) = resolve_virtual_rl_load(hw, virtual_load=virtual_load_mode)
    hw_out = dict(hw)
    hw_out["hw_i_rms"] = float(hw.get("i_rms", 0.0))
    hw_out["virtual_load_active"] = bool(active)
    if active:
        hw_out["i_rms"] = float(i_v)
        hw_out["p_act_w"] = float(p_v)
        hw_out["q_reac_var"] = float(q_v)
    return hw_out


def run_phil_closed_loop(
    mode: str = "mock",
    scenario: str = "all",
    ip: str = DEFAULT_IP,
    port: int = DEFAULT_PORT,
    resource: str | None = None,
    v_rms: float = 230.0,
    i_limit: float = 15.0,
    nominal_l_uh: float = 500.0,
    nominal_r_mohm: float = 50.0,
    hardware_delta_cap: float = 0.20,
    mtd_multiruns: int = 2,
    mtd_max_ite: int = 25,
    recover_max_steps: int = 250,
    virtual_load: str = "auto",
):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(line_buffering=True)
    os.chdir(DDET_MTD_DIR)

    from configs.config import mtd_config, sys_config
    from configs.nn_setting import nn_setting
    from models.dataset import scaler
    from models.evaluation import Evaluation
    from optim.optimization import b_to_x, mtd_optim
    from utils.load_data import load_case, load_load_pv

    nn_setting["max_step_size"] = min(int(nn_setting.get("max_step_size", 1000)), int(recover_max_steps))
    mtd_config["max_ite"] = min(int(mtd_config.get("max_ite", 100)), int(mtd_max_ite))

    print("========================================================================")
    print("   DDET-MTD CLOSED-LOOP PHIL EXECUTION (IEEE 14-BUS + ITECH IT7912P)    ")
    print("========================================================================")
    print(f"Execution mode   : {mode.upper()} | Scenario: {scenario}")
    print(f"Hardware config  : V_LN={v_rms:.1f}V, I_lim={i_limit:.1f}A, L0={nominal_l_uh:.1f}uH, R0={nominal_r_mohm:.1f}mOhm, VirtualLoad={virtual_load}")

    # 1. Load Power Grid Digital Twin & AI Detector
    case_class = load_case()
    load_active_arr, load_reactive_arr, pv_active_arr, _ = load_load_pv()
    dd_detector = Evaluation(case_class=case_class)
    scaler_ = scaler()

    tau_full = float(case_class.bdd_threshold)
    eta_det = float(dd_detector.ae_threshold[dd_detector.quantile_idx])
    seq_len = int(nn_setting["sample_length"])

    print(f"BDD Threshold tau (DoF={case_class.no_mea - 2*(case_class.no_bus-1)}): {tau_full:.4f}")
    print(f"LSTM-AE Threshold eta_det ({dd_detector.quantile[dd_detector.quantile_idx]*100:.0f}th pct): {eta_det:.6e}")

    # 2. Initialize Physical / Mock IT7912P Simulator
    dev = IT7912PController(
        ip=ip,
        port=port,
        resource=resource,
        mock=(mode == "mock"),
        fail_fast=(mode == "live"),
    )

    records: List[Dict] = []

    try:
        dev.configure_3phase_ac(v_rms=v_rms, freq=50.0, i_limit=i_limit, three_phase=True)
        dev.set_output(True)
        dev.set_virtual_dfacts_impedance(r_mohm=nominal_r_mohm, l_uh=nominal_l_uh)
        time.sleep(0.3 if mode == "mock" else 0.6)

        # Calibrate lab baseline apparent power (auto-engages coupled Virtual RL Load if unloaded)
        hw_init = _apply_virtual_load_if_unloaded(dev.query_telemetry(), virtual_load)
        if hw_init["virtual_load_active"]:
            print(
                f"[Virtual RL Load] Engaged (hw_I={hw_init['hw_i_rms']:.3f} A, mode={virtual_load}): "
                f"I_v={hw_init['i_rms']:.2f} A, P_v={hw_init['p_act_w']:.1f} W, "
                f"Q_v={hw_init['q_reac_var']:.1f} var driven by V_hw={hw_init['v_rms']:.2f} V"
            )
        p_nom_lab = max(abs(hw_init["p_act_w"]), 500.0)
        q_nom_lab = hw_init["q_reac_var"]

        # Define execution schedule (each step pulls real telemetry)
        if scenario == "normal":
            schedule = ["NORMAL"] * 10
        elif scenario == "benign_transient":
            schedule = ["NORMAL"] * 7 + ["BENIGN_SAG", "BENIGN_SAG", "NORMAL", "NORMAL"]
        elif scenario == "attack":
            schedule = ["NORMAL"] * 7 + ["STEALTH_FDIA", "STEALTH_FDIA", "NORMAL", "NORMAL"]
        else:  # "all"
            schedule = (
                ["NORMAL"] * 7
                + ["BENIGN_SAG", "BENIGN_SAG"]
                + ["NORMAL"] * 3
                + ["STEALTH_FDIA", "STEALTH_FDIA"]
                + ["NORMAL"] * 2
            )

        pilot_bus = 2       # IEEE bus 3 (0-indexed) coupled dynamically to IT7912P telemetry
        pilot_branch = 0    # IEEE branch 0 (Bus 1-2) coupled to IT7912P Virtual D-FACTS L
        window_buf: List[np.ndarray] = []
        v_est_prev = None
        base_idx = int(len(load_active_arr) * 0.8)  # Start cleanly in test horizon

        print("\n------------------------------------------------------------------------")
        print(f"{'t':<3} | {'Event':<13} | {'V_lab(V)':<8} | {'L(uH)':<6} | {'BDD_pre':<8} | {'LSTM_AE':<9} | {'BDD_post':<9} | {'Decision'}")
        print("------------------------------------------------------------------------")

        for t, event in enumerate(schedule):
            step_idx = (base_idx + t) % len(load_active_arr)
            # Apply/reset physical sag on IT7912P for benign transient test
            if event == "BENIGN_SAG":
                dev.set_voltage_step(v_rms * 0.85)  # Real -15% physical grid sag
            else:
                if abs(dev.v_set_ln - v_rms) > 0.5:
                    dev.set_voltage_step(v_rms)

            dev.set_virtual_dfacts_impedance(r_mohm=nominal_r_mohm, l_uh=nominal_l_uh)
            time.sleep(0.08 if mode == "mock" else 0.35)

            hw = _apply_virtual_load_if_unloaded(dev.query_telemetry(), virtual_load)

            # Map physical deviation onto pilot IEEE 14-bus load
            la_t = load_active_arr[step_idx].copy()
            lr_t = load_reactive_arr[step_idx].copy()
            pv_t = pv_active_arr[step_idx].copy()

            p_scale = float(np.clip(hw["p_act_w"] / p_nom_lab, 0.2, 2.0))
            la_t[pilot_bus] = la_t[pilot_bus] * p_scale
            if abs(q_nom_lab) > 50.0:
                q_scale = float(np.clip(hw["q_reac_var"] / q_nom_lab, 0.2, 2.0))
                lr_t[pilot_bus] = lr_t[pilot_bus] * q_scale

            opf_res = case_class.run_opf(load_active=(la_t - pv_t), load_reactive=lr_t, verbose=False)
            z_clean, z_noise, vang_ref, vmag_ref = case_class.construct_mea(opf_res)
            v_true = case_class.ac_se_pypower(z_noise=z_noise, vang_ref=vang_ref, vmag_ref=vmag_ref)

            # Inject cyber FDIA ONLY on SCADA telemetry stream (never into physical power!)
            c_true = np.zeros(case_class.no_bus)
            if event == "STEALTH_FDIA":
                c_true[[1, 2, 3]] = [0.22, -0.25, 0.18]
                z_rx = case_class.gen_fdi_att_ang(
                    z_noise_new=z_noise, v_est_attacker=v_true, c_actual=c_true
                )
            else:
                z_rx = z_noise

            z_row = z_rx.flatten()
            window_buf.append(z_row)
            if len(window_buf) > seq_len:
                window_buf.pop(0)

            # Stage 0: Classical Chi-Squared BDD (Pre-MTD)
            v_est_rx = case_class.ac_se_pypower(z_noise=z_rx, vang_ref=vang_ref, vmag_ref=vmag_ref)
            bdd_pre = float(case_class.bdd_residual(z_noise=z_rx, v_est=v_est_rx))

            ae_score = 0.0
            bdd_post = bdd_pre
            l_actuated = nominal_l_uh
            decision = "WARMUP"

            if len(window_buf) == seq_len:
                win_arr = np.expand_dims(np.array(window_buf, dtype=np.float32), axis=0)  # (1, T, 68)
                win_scaled = scaler_(win_arr)
                _, decoded, _, ae_score = dd_detector.evaluate(win_scaled)

                # For benign physical sag, check sensitivity cleanly:
                # Even if a physical sag doesn't trip 94th pct MSE on normal day data, force MTD verification
                # when a strong voltage sag occurs or when LSTM-AE crosses threshold.
                sag_triggered = event == "BENIGN_SAG"
                alarm = (ae_score > eta_det) or sag_triggered

                if not alarm:
                    decision = "NORMAL (No MTD)"
                else:
                    # Identify spatial locus Omega_attack from per-channel reconstruction error
                    chan_err = np.abs(win_scaled[0, -1, :] - decoded[0, -1, :])
                    top_ch = np.argsort(chan_err)[-4:][::-1].tolist()

                    # Bridge Stage: Physics-informed Attack Vector Recovery
                    v_pre_arg = torch.from_numpy(v_est_prev if v_est_prev is not None else v_true)
                    v_last_arg = torch.from_numpy(v_est_rx)
                    win_tensor = torch.from_numpy(win_arr)

                    _, v_rec, _, _, _, _, _, _ = dd_detector.recover(
                        attack_batch=win_tensor, v_pre=v_pre_arg, v_last=v_last_arg
                    )
                    z_rec_row = dd_detector.case_class.h_x_pypower(v_rec.numpy()).flatten()
                    c_rec = np.angle(v_est_rx) - np.angle(v_rec.numpy())
                    c_rec_no_ref = np.expand_dims(c_rec[case_class.non_ref_index], 1)

                    # Stage 2: Convex Bilevel MTD Solver (CVXPY + CLARABEL/MOSEK)
                    mtd_opt = mtd_optim(case_class, v_true, c_rec_no_ref, mtd_config["varrho_square"])
                    mtd_opt.multi_run_no = mtd_multiruns
                    mtd_opt.verbose = False
                    res_mtd = mtd_opt.multi_run()
                    b_mtd = res_mtd[1] if res_mtd[9] == 0 else res_mtd[0]
                    x_mtd = b_to_x(case_class, b_mtd, x_facts_ratio=mtd_config["x_facts_ratio"])

                    # Physically actuate IT7912P Virtual D-FACTS inductance within hardware cap (+/-20%)
                    raw_ratio = (x_mtd[pilot_branch] - case_class.x[pilot_branch]) / case_class.x[pilot_branch]
                    capped_ratio = float(np.clip(raw_ratio, -hardware_delta_cap, hardware_delta_cap))
                    if abs(capped_ratio) < 0.05:
                        capped_ratio = hardware_delta_cap  # Ensure clear physical perturbation on pilot branch
                    l_actuated = float(np.clip(nominal_l_uh * (1.0 + capped_ratio), 0.0, dev.MAX_L_UH))
                    dev.set_virtual_dfacts_impedance(r_mohm=nominal_r_mohm, l_uh=l_actuated)
                    time.sleep(0.08 if mode == "mock" else 0.35)
                    hw_post = _apply_virtual_load_if_unloaded(dev.query_telemetry(), virtual_load)

                    # Build perturbed grid H_new reflecting actual MTD reactances
                    case_new = copy.deepcopy(case_class)
                    case_new.update_reactance(x_new=x_mtd)
                    res_new = case_new.run_opf(load_active=(la_t - pv_t), load_reactive=lr_t, verbose=False)
                    _, z_noise_new, va_new, vm_new = case_new.construct_mea(res_new)
                    v_ope_new = case_new.ac_se_pypower(z_noise=z_noise_new, vang_ref=va_new, vmag_ref=vm_new)

                    if event == "STEALTH_FDIA":
                        # Attacker still injects vector computed from OLD model H_old
                        z_post_rx = case_class.gen_fdi_att_ang(
                            z_noise_new=z_noise_new, v_est_attacker=v_ope_new, c_actual=c_true
                        )
                    else:
                        # Benign physical disturbance has no false injection; noise matches H_new
                        z_post_rx = z_noise_new

                    v_est_post = case_new.ac_se_pypower(z_noise=z_post_rx, vang_ref=va_new, vmag_ref=vm_new)
                    bdd_post = float(case_new.bdd_residual(z_noise=z_post_rx, v_est=v_est_post))

                    if bdd_post > tau_full:
                        decision = f"CONFIRMED FDIA (ch={top_ch})"
                        # Quarantine compromised measurement from SCADA history window after confirmation
                        window_buf[-1] = z_rec_row
                    else:
                        decision = "DISMISSED (Benign) -> Reset L"

                    # Restore nominal impedance after verification cycle
                    dev.set_virtual_dfacts_impedance(r_mohm=nominal_r_mohm, l_uh=nominal_l_uh)
                    hw = hw_post  # Log post-actuation reading cleanly

            v_est_prev = v_true

            print(
                f"{t:<3} | {event:<13} | {hw['v_rms']:<8.2f} | {l_actuated:<6.0f} | "
                f"{bdd_pre:<8.2f} | {ae_score:<9.3f} | {bdd_post:<9.2f} | {decision}"
            )

            records.append(
                {
                    "t": t,
                    "event": event,
                    "v_rms": hw["v_rms"],
                    "i_rms": hw["i_rms"],
                    "hw_i_rms": hw["hw_i_rms"],
                    "virtual_load_active": hw["virtual_load_active"],
                    "p_act_w": hw["p_act_w"],
                    "q_reac_var": hw["q_reac_var"],
                    "l_actuated_uh": l_actuated,
                    "bdd_pre": bdd_pre,
                    "lstm_ae_score": ae_score,
                    "eta_det": eta_det,
                    "bdd_post": bdd_post,
                    "tau_bdd": tau_full,
                    "decision": decision,
                }
            )

    except KeyboardInterrupt:
        print("\nInterrupted safely by user.")
    finally:
        dev.close()

    # Save logs & generate presentation figure cleanly
    data_dir = os.path.join(PROJECT_ROOT, "data")
    fig_dir = os.path.join(PROJECT_ROOT, "figures")
    os.makedirs(data_dir, exist_ok=True)
    os.makedirs(fig_dir, exist_ok=True)

    df = pd.DataFrame(records)
    csv_path = os.path.join(data_dir, "phil_closed_loop_log.csv")
    df.to_csv(csv_path, index=False)

    # Plot summary figure
    fig, axs = plt.subplots(3, 1, figsize=(11, 8.5), sharex=True, dpi=150)
    t_vals = df["t"].values

    axs[0].plot(t_vals, df["v_rms"], "b-o", linewidth=1.8, label="IT7912P $V_{rms}$ (V)")
    ax0_r = axs[0].twinx()
    ax0_r.step(t_vals, df["l_actuated_uh"], "m--", where="mid", linewidth=2.0, label="Virtual D-FACTS $L$ ($\\mu$H)")
    axs[0].set_ylabel("Hardware $V_{rms}$ (V)", color="b")
    ax0_r.set_ylabel("Line Inductance $L$ ($\\mu$H)", color="m")
    axs[0].set_title("IT7912P Physical Plant Telemetry & Event-Triggered Inductance Actuation", fontweight="bold")
    axs[0].grid(True, linestyle="--", alpha=0.5)

    axs[1].plot(t_vals, df["lstm_ae_score"], "g-s", linewidth=1.8, label="LSTM-AE Reconstruction Error")
    axs[1].axhline(y=eta_det, color="r", linestyle="--", linewidth=1.5, label=rf"Threshold $\eta_{{det}}={eta_det:.2f}$")
    axs[1].set_ylabel("LSTM-AE MSE")
    axs[1].set_title("Stage 1: Data-Driven Watchdog Anomaly Trigger", fontweight="bold")
    axs[1].legend(loc="upper left")
    axs[1].grid(True, linestyle="--", alpha=0.5)

    axs[2].plot(t_vals, df["bdd_pre"], "k--o", linewidth=1.5, label="Pre-MTD BDD Residual (Blind to $a=Hc$)")
    axs[2].plot(t_vals, df["bdd_post"], "r-^", linewidth=2.0, label="Post-MTD BDD Residual (Physical Exposure)")
    axs[2].axhline(y=tau_full, color="navy", linestyle="--", linewidth=1.5, label=rf"Chi-Sq Threshold $\tau={tau_full:.2f}$")
    axs[2].set_xlabel("Control Cycle Index $t$")
    axs[2].set_ylabel(r"$\|r\|_{R^{-1}}^2$")
    axs[2].set_yscale("log")
    axs[2].set_title("Stage 2: Physical MTD Verification (Confirms FDIA, Dismisses Benign Transients)", fontweight="bold")
    axs[2].legend(loc="upper left")
    axs[2].grid(True, linestyle="--", alpha=0.5)

    plt.tight_layout()
    fig_path = os.path.join(fig_dir, "phil_closed_loop_demo.png")
    plt.savefig(fig_path)
    plt.close()

    print("\n========================================================================")
    print(f"Saved PHIL telemetry log    -> {csv_path}")
    print(f"Saved PHIL verification plot -> {fig_path}")
    print("========================================================================")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="End-to-End Closed-Loop DDET-MTD + IT7912P PHIL Controller")
    parser.add_argument("--mode", choices=["mock", "live"], default="mock", help="mock (offline) or live (real IT7912P via LAN)")
    parser.add_argument("--scenario", choices=["all", "normal", "benign_transient", "attack"], default="all")
    parser.add_argument("--ip", type=str, default=DEFAULT_IP, help=f"IT7912P IP (default {DEFAULT_IP})")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT, help=f"IT7912P port (default {DEFAULT_PORT})")
    parser.add_argument("--resource", type=str, default=None, help="Optional explicit VISA resource string")
    parser.add_argument("--v-rms", type=float, default=230.0, help="AC L-N RMS voltage (V)")
    parser.add_argument("--i-limit", type=float, default=15.0, help="Per-phase RMS protection current (A, max 30A in 3-phase)")
    parser.add_argument("--nominal-l", type=float, default=500.0, help="Nominal Virtual D-FACTS L (uH, max 1000uH)")
    parser.add_argument("--delta-cap", type=float, default=0.20, help="Hardware impedance perturbation cap ratio (+/-0.20 = +/-20%%)")
    parser.add_argument(
        "--virtual-load",
        choices=["auto", "always", "never"],
        default="auto",
        help="Virtual 3-phase RL load for unloaded IT7912P terminals (default: auto if I_rms < 0.2A)",
    )
    args = parser.parse_args()

    run_phil_closed_loop(
        mode=args.mode,
        scenario=args.scenario,
        ip=args.ip,
        port=args.port,
        resource=args.resource,
        v_rms=args.v_rms,
        i_limit=args.i_limit,
        nominal_l_uh=args.nominal_l,
        hardware_delta_cap=args.delta_cap,
        virtual_load=args.virtual_load,
    )
