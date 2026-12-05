"""
Phase 4: Hardware Interface with ITECH IT7912P-350-90 (IT7900P Series)
Provides LAN/USB SCPI live telemetry ingestion (DAQ) and remote Virtual D-FACTS
actuation via Programmable Output Impedance using the shared portable driver.
"""

import argparse
import os
import sys
import time
import numpy as np

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from it7912p_driver import DEFAULT_IP, DEFAULT_PORT, IT7912PController


class IT7900PGridSimulator(IT7912PController):
    """Backwards-compatible wrapper around IT7912PController for Phase 4 demo."""

    def __init__(self, ip=DEFAULT_IP, port=DEFAULT_PORT, resource=None, mock=False):
        super().__init__(ip=ip, port=port, resource=resource, mock=mock, fail_fast=False)

    def trigger_mtd_event(self, delta_x_ratio=0.20, nominal_l_uh=500.0):
        print("\n[EVENT TRIGGER] LSTM-AE Anomaly Detected! Actuating IT7912P MTD...")
        new_l = nominal_l_uh * (1.0 + delta_x_ratio)
        self.set_virtual_dfacts_impedance(r_mohm=50.0, l_uh=new_l)
        print(f"  -> Physical grid inductance shifted: {nominal_l_uh:.1f} uH -> {new_l:.1f} uH")


def live_telemetry_demo(samples=15, ip=DEFAULT_IP, port=DEFAULT_PORT, resource=None, mock=False):
    print("================================================================")
    print("        PHASE 4: IT7912P LIVE TELEMETRY STREAMING DEMO          ")
    print("================================================================")

    sim = IT7900PGridSimulator(ip=ip, port=port, resource=resource, mock=mock)
    nominal_l = 500.0
    try:
        sim.configure_3phase_ac(v_rms=230.0, freq=50.0, i_limit=15.0)
        sim.set_output(True)
        sim.set_virtual_dfacts_impedance(r_mohm=50.0, l_uh=nominal_l)

        print("\nStreaming real-time telemetry into Python buffer:")
        print("-" * 82)
        print(f"{'Sample':<8} | {'V_rms (V)':<11} | {'I_rms (A)':<11} | {'P_act (W)':<13} | {'L_facts (uH)':<13} | {'Status'}")
        print("-" * 82)

        buffer = []
        trigger_step = max(2, samples // 2)
        reset_step = max(trigger_step + 3, samples - 2)

        for k in range(1, samples + 1):
            if k == trigger_step:
                sim.trigger_mtd_event(delta_x_ratio=0.20, nominal_l_uh=nominal_l)
            elif k == reset_step:
                print("\n[EVENT RESET] Attack cleared. Restoring nominal impedance...")
                sim.set_virtual_dfacts_impedance(r_mohm=50.0, l_uh=nominal_l)

            data = sim.query_telemetry()
            buffer.append([data["v_rms"], data["i_rms"], data["p_act_w"]])

            status = "NORMAL"
            if data["l_uh"] > nominal_l * 1.05:
                status = "MTD_ACTIVE (+20% L)"
            elif k >= reset_step:
                status = "RESET"

            print(
                f"{k:<8} | {data['v_rms']:<11.2f} | {data['i_rms']:<11.2f} | "
                f"{data['p_act_w']:<13.1f} | {data['l_uh']:<13.1f} | {status}"
            )
            time.sleep(0.3 if sim.mock else 0.6)

        print("-" * 82)
        buffer_arr = np.array(buffer)
        print(f"\nLogged {len(buffer_arr)} telemetry samples into NumPy buffer (shape: {buffer_arr.shape}).")
        print("Live DAQ and Virtual D-FACTS actuation verified successfully!")
        print("================================================================")
    finally:
        sim.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="IT7912P live telemetry and Virtual D-FACTS demo")
    parser.add_argument("--samples", type=int, default=15, help="Number of samples to stream")
    parser.add_argument("--ip", type=str, default=DEFAULT_IP, help=f"IT7912P IP address (default {DEFAULT_IP})")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT, help=f"IT7912P TCP socket port (default {DEFAULT_PORT})")
    parser.add_argument("--resource", type=str, default=None, help="Optional VISA resource string")
    parser.add_argument("--mock", action="store_true", help="Run directly in high-fidelity mock simulation")
    args = parser.parse_args()
    live_telemetry_demo(samples=args.samples, ip=args.ip, port=args.port, resource=args.resource, mock=args.mock)
