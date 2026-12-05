"""
Execute AC-OPF pipeline to generate SCADA telemetry (z_noise_summary)
and state estimates (v_est_summary) for the IEEE 14-bus system.
Supports multi-worker execution and runs cleanly from any working directory.
"""

import os
import sys
import argparse
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from tqdm import tqdm

# Resolve DDET-MTD root cleanly regardless of current working directory
DDET_MTD_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if DDET_MTD_DIR not in sys.path:
    sys.path.insert(0, DDET_MTD_DIR)
GEN_DATA_DIR = os.path.dirname(os.path.abspath(__file__))
if GEN_DATA_DIR not in sys.path:
    sys.path.insert(0, GEN_DATA_DIR)

from configs.config import sys_config
from configs.config_mea_idx import define_mea_idx_noise
from utils.class_se import SE
from gen_data import gen_case, gen_measure


_WORKER_CASE_CLASS = None
_WORKER_PV_BUS = None


def _init_worker(noise_sigma, pv_bus):
    global _WORKER_CASE_CLASS, _WORKER_PV_BUS
    case = gen_case(sys_config['case_name'])
    idx, _, _ = define_mea_idx_noise(case, choice=sys_config['measure_type'])
    _WORKER_CASE_CLASS = SE(case, noise_sigma, idx, fpr=sys_config['fpr'])
    _WORKER_PV_BUS = pv_bus


def _solve_step(task):
    step_idx, la_row, lr_row, pv_row = task
    np.random.seed(10000 + step_idx)
    pv_a_full = np.zeros_like(la_row)
    pv_a_full[_WORKER_PV_BUS] = pv_row

    result = _WORKER_CASE_CLASS.run_opf(
        load_active=la_row - pv_a_full,
        load_reactive=lr_row,
        verbose=False
    )
    if result['success']:
        _, z_noise, vang_ref, vmag_ref = _WORKER_CASE_CLASS.construct_mea(result)
        v_est = _WORKER_CASE_CLASS.ac_se_pypower(
            z_noise=z_noise, vang_ref=vang_ref, vmag_ref=vmag_ref
        )
        return step_idx, True, z_noise.flatten(), v_est
    return step_idx, False, None, None


def run_telemetry_pipeline(max_steps=None, workers=None):
    case_name = sys_config['case_name']
    case_dir = os.path.join(DDET_MTD_DIR, "gen_data", case_name)
    os.makedirs(case_dir, exist_ok=True)

    noise_sigma_dir = os.path.join(case_dir, "noise_sigma.npy")
    load_active_dir = os.path.join(case_dir, "load_active.npy")
    load_reactive_dir = os.path.join(case_dir, "load_reactive.npy")
    pv_active_dir = os.path.join(case_dir, "pv_active.npy")

    z_noise_summary_dir = os.path.join(case_dir, "z_noise_summary.npy")
    v_est_summary_dir = os.path.join(case_dir, "v_est_summary.npy")
    success_summary_dir = os.path.join(case_dir, "success_summary.npy")

    print(f"--- Running Telemetry Pipeline for {case_name} ---")

    # 1. Modify case and configure measurements
    case = gen_case(case_name)
    idx, no_mea, raw_noise = define_mea_idx_noise(case, choice=sys_config['measure_type'])
    print(f"Measurement configuration: {sys_config['measure_type']}, Total sensors m = {no_mea}")

    # Run baseline OPF to compute dynamic sensor noise covariance
    temp_case_class = SE(case, raw_noise, idx, fpr=sys_config['fpr'])
    base_result = temp_case_class.run_opf(verbose=False)
    if not base_result['success']:
        print("Warning: Base OPF with default load failed; retrying with scaled load...")
        base_result = temp_case_class.run_opf(load_active=case['bus'][:, 2]*0.8, load_reactive=case['bus'][:, 3]*0.8)

    z, _, _, _ = temp_case_class.construct_mea(base_result)
    noise_sigma = (np.abs(z * sys_config['noise_ratio_power']).flatten() + 1e-3)
    np.save(noise_sigma_dir, noise_sigma)
    print(f"Computed & saved noise_sigma ({len(noise_sigma)} sensors, mean noise = {np.mean(noise_sigma):.4f})")

    # 2. Load generated load and PV profiles
    load_active = np.load(load_active_dir)
    load_reactive = np.load(load_reactive_dir)
    pv_active = np.load(pv_active_dir)

    if max_steps is not None and max_steps < len(load_active):
        print(f"Restricting execution to first {max_steps} time steps...")
        load_active = load_active[:max_steps]
        load_reactive = load_reactive[:max_steps]
        pv_active = pv_active[:max_steps]

    total_steps = len(load_active)
    if workers is None:
        workers = max(1, min(8, (os.cpu_count() or 2) - 2))

    print(f"Executing AC-OPF and WLS State Estimation over {total_steps} time steps (workers={workers})...")

    if workers <= 1:
        case_class = SE(case, noise_sigma, idx, fpr=sys_config['fpr'])
        z_noise_summary, v_est_summary, success_summary = gen_measure(
            case=case_class,
            load_active=load_active,
            load_reactive=load_reactive,
            pv_active=pv_active,
            pv_reactive=0,
            pv_bus=sys_config['pv_bus']
        )
        z_arr = np.array(z_noise_summary)
        v_arr = np.array(v_est_summary)
        succ_arr = np.array(success_summary)
    else:
        tasks = [
            (i, load_active[i], load_reactive[i], pv_active[i])
            for i in range(total_steps)
        ]
        z_list = [None] * total_steps
        v_list = [None] * total_steps
        succ_list = [False] * total_steps

        with ProcessPoolExecutor(
            max_workers=workers,
            initializer=_init_worker,
            initargs=(noise_sigma, sys_config['pv_bus'])
        ) as ex:
            for step_idx, ok, z_row, v_row in tqdm(
                ex.map(_solve_step, tasks, chunksize=8),
                total=total_steps
            ):
                succ_list[step_idx] = ok
                z_list[step_idx] = z_row
                v_list[step_idx] = v_row

        # Forward-fill any rare non-convergent OPF step to match sequential gen_measure semantics
        for i in range(total_steps):
            if not succ_list[i] or z_list[i] is None:
                if i > 0 and z_list[i - 1] is not None:
                    z_list[i] = z_list[i - 1]
                    v_list[i] = v_list[i - 1]
                else:
                    case_class = SE(case, noise_sigma, idx, fpr=sys_config['fpr'])
                    res = case_class.run_opf(verbose=False)
                    _, zn, va, vm = case_class.construct_mea(res)
                    z_list[i] = zn.flatten()
                    v_list[i] = case_class.ac_se_pypower(zn, va, vm)

        z_arr = np.array(z_list)
        v_arr = np.array(v_list)
        succ_arr = np.array(succ_list)

    print(f"Completed! Convergence rate: {np.mean(succ_arr)*100:.2f}% ({np.sum(succ_arr)} / {total_steps})")
    print(f"Telemetry array shape: {z_arr.shape}")
    print(f"State estimates shape: {v_arr.shape}")

    np.save(z_noise_summary_dir, z_arr, allow_pickle=True)
    np.save(v_est_summary_dir, v_arr, allow_pickle=True)
    np.save(success_summary_dir, succ_arr, allow_pickle=True)
    print(f"Saved telemetry outputs to {case_dir}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--steps", type=int, default=None, help="Number of steps to run (default all)")
    parser.add_argument("--workers", type=int, default=None, help="Parallel worker processes (default auto)")
    args = parser.parse_args()
    run_telemetry_pipeline(max_steps=args.steps, workers=args.workers)
