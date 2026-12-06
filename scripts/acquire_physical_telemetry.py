"""
Dedicated Hardware Data Acquisition (DAQ) Tool for ITECH IT7912P-350-90.
Strictly acquires REAL physical measurements from the lab instrument via LAN Socket / VISA (fails fast offline).
No mock fallback: use scripts/it7912p_lan_probe.py first to verify Ethernet reachability on a new laptop.
"""

import argparse
import os
import sys
import time
import pandas as pd

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SCRIPT_DIR)
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from it7912p_driver import (
    DEFAULT_IP,
    DEFAULT_PORT,
    IT7912PController,
    VISA_AVAILABLE,
    pyvisa,
    resolve_virtual_rl_load,
)


def discover_instruments():
    """Scan all connected VISA buses (USB, TCPIP, GPIB, Serial)."""
    if not VISA_AVAILABLE:
        print("PyVISA not available; raw LAN socket transport remains available via --ip / --port.")
        return []
    resources = []
    for backend in ("@py", None):
        try:
            rm = pyvisa.ResourceManager(backend) if backend else pyvisa.ResourceManager()
            found = list(rm.list_resources())
            rm.close()
            for r in found:
                if r not in resources:
                    resources.append(r)
        except Exception:
            pass
    print(f"Found {len(resources)} VISA resource(s):")
    for r in resources:
        print(f"  -> {r}")
    return resources


def run_physical_acquisition(
    ip=DEFAULT_IP,
    port=DEFAULT_PORT,
    resource=None,
    samples=60,
    sample_interval_s=1.0,
    v_rms=230.0,
    i_limit=15.0,
    nominal_l_uh=500.0,
    output_csv=None,
    virtual_load="auto",
):
    if output_csv is None:
        output_csv = os.path.join(PROJECT_ROOT, "data", "physical_it7912p_telemetry.csv")
    os.makedirs(os.path.dirname(os.path.abspath(output_csv)), exist_ok=True)

    dev = IT7912PController(
        ip=ip,
        port=port,
        resource=resource,
        mock=False,
        fail_fast=True,
    )

    records = []
    try:
        dev.configure_3phase_ac(v_rms=v_rms, freq=50.0, i_limit=i_limit, three_phase=True)
        dev.set_output(True)
        dev.set_virtual_dfacts_impedance(r_mohm=50.0, l_uh=nominal_l_uh)

        print("\n" + "=" * 99)
        print(f" STREAMING REAL PHYSICAL TELEMETRY FROM IT7912P ({samples} samples)")
        print("=" * 99)
        print(
            f"{'Sample':<7} | {'V_rms (V)':<10} | {'I_rms (A)':<10} | "
            f"{'P_act (W)':<11} | {'Q_var (var)':<11} | {'Freq (Hz)':<10} | {'VLoad_P(W)':<11}"
        )
        print("-" * 99)

        trig_step = max(3, samples // 2)
        reset_step = max(trig_step + 5, int(samples * 0.8))
        vload_banner_printed = False

        for k in range(1, samples + 1):
            if k == trig_step:
                new_l = nominal_l_uh * 1.20
                print(f"\n>>> [PHYSICAL MTD ACTUATION] Shifting L by +20% ({nominal_l_uh:.0f} uH -> {new_l:.0f} uH) <<<")
                dev.set_virtual_dfacts_impedance(r_mohm=50.0, l_uh=new_l)
            elif k == reset_step:
                print(f"\n>>> [PHYSICAL MTD RESET] Restoring nominal L ({nominal_l_uh:.0f} uH) <<<")
                dev.set_virtual_dfacts_impedance(r_mohm=50.0, l_uh=nominal_l_uh)

            data = dev.query_telemetry()
            vload_active, (_, i_v, p_v, q_v) = resolve_virtual_rl_load(data, virtual_load=virtual_load)
            if vload_active and not vload_banner_printed:
                print(
                    f"[Virtual RL Load] Engaged (hw_I={data['i_rms']:.3f} A, mode={virtual_load}): "
                    "keeping raw ADC columns intact and logging coupled vload_* columns."
                )
                vload_banner_printed = True

            data["sample_index"] = k
            data["virtual_load_active"] = bool(vload_active)
            data["vload_i_rms"] = float(i_v)
            data["vload_p_act_w"] = float(p_v)
            data["vload_q_reac_var"] = float(q_v)
            records.append(data)

            print(
                f"{k:<7} | {data['v_rms']:<10.3f} | {data['i_rms']:<10.3f} | "
                f"{data['p_act_w']:<11.2f} | {data['q_reac_var']:<11.2f} | "
                f"{data['freq_hz']:<10.3f} | {data['vload_p_act_w']:<11.2f}"
            )
            time.sleep(sample_interval_s)

    except KeyboardInterrupt:
        print("\nAcquisition stopped safely by user.")
    finally:
        dev.close()

    if records:
        df = pd.DataFrame(records)
        df.to_csv(output_csv, index=False)
        print("=" * 86)
        print(f"[SUCCESS] Acquired {len(df)} physical telemetry records -> {output_csv}")
        print("=" * 86)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Acquire real data from physical ITECH IT7912P-350-90")
    parser.add_argument("--scan", action="store_true", help="Scan VISA buses for connected instruments")
    parser.add_argument("--ip", type=str, default=DEFAULT_IP, help=f"IT7912P LAN IP (default {DEFAULT_IP})")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT, help=f"IT7912P TCP socket port (default {DEFAULT_PORT})")
    parser.add_argument("--resource", type=str, default=None, help="Explicit VISA resource (optional)")
    parser.add_argument("--samples", type=int, default=30, help="Number of telemetry samples to acquire")
    parser.add_argument("--interval", type=float, default=1.0, help="Sampling interval in seconds")
    parser.add_argument("--v-rms", type=float, default=230.0, help="Phase-to-neutral AC RMS voltage (V)")
    parser.add_argument("--i-limit", type=float, default=15.0, help="RMS over-current limit per phase (A, max 30A in 3-phase)")
    parser.add_argument("--out", type=str, default=None, help="Output CSV path")
    parser.add_argument(
        "--virtual-load",
        choices=["auto", "always", "never"],
        default="auto",
        help="Virtual 3-phase RL load calculation when unloaded (default: auto if I_rms < 0.2A)",
    )
    args = parser.parse_args()

    if args.scan:
        discover_instruments()
        sys.exit(0)

    run_physical_acquisition(
        ip=args.ip,
        port=args.port,
        resource=args.resource,
        samples=args.samples,
        sample_interval_s=args.interval,
        v_rms=args.v_rms,
        i_limit=args.i_limit,
        output_csv=args.out,
        virtual_load=args.virtual_load,
    )
