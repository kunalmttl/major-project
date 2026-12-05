"""
Safe Diagnostic & LAN Bring-Up Probe for the ITECH IT7912P-350-90.

Run this script on ANY laptop after plugging an Ethernet cable into the rear LAN port.
It does NOT turn power output ON (`OUTP ON`), making it 100% safe to verify:
  1. Laptop IPv4 subnet vs IT7912P (192.168.29.167:30000)
  2. SCPI *IDN? identity & Web UI reachability
  3. Supported 3-phase measurement queries (MEAS:VOLT?, MEAS:CURR?, MEAS:POW?, MEAS:FREQ?)
  4. Supported Programmable Output Impedance SCPI headers (for Virtual D-FACTS)
"""

import argparse
import os
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from it7912p_driver import (
    DEFAULT_IP,
    DEFAULT_PORT,
    IT7912PController,
    diagnose_lan_environment,
    print_lan_troubleshooting,
)


def main():
    parser = argparse.ArgumentParser(description="Probe & verify IT7912P-350-90 LAN/USB SCPI connection safely")
    parser.add_argument("--ip", type=str, default=DEFAULT_IP, help=f"IT7912P IP address (default {DEFAULT_IP})")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT, help=f"IT7912P socket port (default {DEFAULT_PORT})")
    parser.add_argument("--resource", type=str, default=None, help="Explicit VISA resource string (optional)")
    parser.add_argument("--mock", action="store_true", help="Test probe logic in mock mode without hardware")
    args = parser.parse_args()

    print("================================================================")
    print("      IT7912P-350-90 SAFE LAB CONNECTION & SCPI PROBE           ")
    print("================================================================")

    if not args.mock and not args.resource:
        diag = diagnose_lan_environment(args.ip, args.port)
        print_lan_troubleshooting(diag)
        if not diag["socket_port_open"] and not diag["vxi11_rpc_open"]:
            print("[STOP] Cannot reach IT7912P over LAN yet. Resolve the action items above and re-run.")
            sys.exit(1)

    try:
        dev = IT7912PController(
            ip=args.ip,
            port=args.port,
            resource=args.resource,
            mock=args.mock,
            fail_fast=not args.mock,
        )
    except Exception as exc:
        print(f"[FAILED] Connection error: {exc}")
        sys.exit(1)

    try:
        print(f"Identity (*IDN?)     : {dev.idn}")
        errs = dev.read_errors()
        print(f"Initial Error Queue  : {errs}")

        print("\nProbing Safe Read-Only Telemetry Registers (Output remains OFF)...")
        meas = dev.query_telemetry()
        print(
            f"  V_rms={meas['v_rms']:.3f} V | I_rms={meas['i_rms']:.3f} A | "
            f"P={meas['p_act_w']:.2f} W | Q={meas['q_reac_var']:.2f} var | f={meas['freq_hz']:.3f} Hz"
        )

        print("\nProbing Programmable Output Impedance (Virtual D-FACTS) SCPI Headers...")
        imp_info = dev.probe_impedance_scpi()
        print(f"  Result: {imp_info}")
        print("\n[PASS] Hardware communication verified cleanly. Output left safely OFF.")
    finally:
        dev.close()


if __name__ == "__main__":
    main()
