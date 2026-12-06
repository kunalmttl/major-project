"""
Portable Hardware & Simulation Driver for the ITECH IT7912P-350-90
Regenerative Grid Simulator (IT7900P Series).

Verified Instrument Details (Lab Unit):
  - Model: IT7912P-350-90 (0-350V L-N AC, 0-30A rms/phase in 3-phase, 12kVA total)
  - LAN Config: Manual IP 192.168.29.167, Mask 255.255.255.0, Gateway 192.168.29.1, Socket Port 30000
  - Rear Interfaces: LAN (RJ45, free), USB (Device VCP/TMC, free), Digital-IO 1..7 (free),
                     Optional IT-E177 RS-232 + Analog (installed), CAN H/L (DO NOT TOUCH - in use)
  - Virtual D-FACTS (Programmable Output Impedance, 3-phase): R = 0..1000 mOhm, L = 0..1000 uH

Supports zero-driver raw TCP Socket communication (port 30000) so switching laptops
requires NO NI-VISA installation, plus optional PyVISA (SOCKET / VXI-11 / USBTMC) and Mock simulation.
"""

from __future__ import annotations

import os
import re
import socket
import subprocess
import time
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

try:
    import pyvisa
    VISA_AVAILABLE = True
except ImportError:
    pyvisa = None
    VISA_AVAILABLE = False


DEFAULT_IP = os.environ.get("IT7912P_IP", "192.168.29.167")
DEFAULT_PORT = int(os.environ.get("IT7912P_PORT", "30000"))
DEFAULT_RESOURCE = os.environ.get("IT7912P_RESOURCE", "")


def compute_virtual_rl_load(
    v_rms: float,
    freq_hz: float,
    r_mohm: float,
    l_uh: float,
    r_load_ohm: float = 18.0,
    x_load_ohm: float = 6.0,
) -> Tuple[float, float, float, float]:
    """
    Compute balanced 3-phase RL load bank response `(v_load_rms, i_rms, p_3ph_w, q_3ph_var)`
    driven by a line-to-neutral source voltage `v_rms` through programmable output
    impedance `(r_mohm, l_uh)` into nominal benchtop load `R + jX = 18.0 + j6.0 Ohm/phase`.
    """
    if abs(float(v_rms)) <= 1e-3:
        return 0.0, 0.0, 0.0, 0.0

    omega = 2.0 * np.pi * float(freq_hz)
    r_line = float(r_mohm) * 1e-3
    x_line = omega * (float(l_uh) * 1e-6)

    z_line = r_line + 1j * x_line
    z_load = float(r_load_ohm) + 1j * float(x_load_ohm)
    z_tot = z_line + z_load

    i_phasor = float(v_rms) / z_tot
    v_load_phasor = i_phasor * z_load
    s_3ph = 3.0 * v_load_phasor * np.conj(i_phasor)

    return (
        float(abs(v_load_phasor)),
        float(abs(i_phasor)),
        float(np.real(s_3ph)),
        float(np.imag(s_3ph)),
    )


def resolve_virtual_rl_load(
    telemetry: Dict[str, Any],
    virtual_load: str = "auto",
    i_threshold_a: float = 0.2,
    r_load_ohm: float = 18.0,
    x_load_ohm: float = 6.0,
) -> Tuple[bool, Tuple[float, float, float, float]]:
    """
    Decide whether to engage Virtual RL Load coupling for unloaded IT7912P terminals.

    Returns `(active, (v_load_rms, i_rms, p_3ph_w, q_3ph_var))`.
    """
    if virtual_load not in ("auto", "always", "never"):
        raise ValueError(f"Unsupported virtual_load mode: {virtual_load!r}")

    hw_v = float(telemetry.get("v_rms", 0.0))
    hw_i = float(telemetry.get("i_rms", 0.0))
    hw_p = float(telemetry.get("p_act_w", 0.0))
    hw_q = float(telemetry.get("q_reac_var", 0.0))

    engage = (virtual_load == "always") or (
        virtual_load == "auto" and abs(hw_i) < float(i_threshold_a)
    )
    if not engage:
        return False, (hw_v, hw_i, hw_p, hw_q)

    vals = compute_virtual_rl_load(
        v_rms=hw_v,
        freq_hz=float(telemetry.get("freq_hz", 50.0)),
        r_mohm=float(telemetry.get("r_mohm", 50.0)),
        l_uh=float(telemetry.get("l_uh", 500.0)),
        r_load_ohm=r_load_ohm,
        x_load_ohm=x_load_ohm,
    )
    return True, vals


def get_local_ipv4_addresses() -> List[str]:
    """Return non-loopback IPv4 addresses currently active on this laptop."""
    ips: List[str] = []
    try:
        hostname = socket.gethostname()
        for info in socket.getaddrinfo(hostname, None, socket.AF_INET):
            addr = info[4][0]
            if not addr.startswith("127.") and addr not in ips:
                ips.append(addr)
    except Exception:
        pass

    if os.name == "nt":
        try:
            out = subprocess.check_output(["ipconfig"], text=True, stderr=subprocess.DEVNULL, timeout=3)
            for match in re.findall(r"IPv4 Address[.\s]*:\s*([0-9]+\.[0-9]+\.[0-9]+\.[0-9]+)", out):
                if not match.startswith("127.") and match not in ips:
                    ips.append(match)
        except Exception:
            pass
    return ips


def check_tcp_port(ip: str, port: int, timeout: float = 1.5) -> Tuple[bool, str]:
    """Fast TCP reachability check without external OS tools."""
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.settimeout(timeout)
    try:
        sock.connect((ip, port))
        return True, f"TCP {ip}:{port} reachable"
    except Exception as exc:
        return False, str(exc)
    finally:
        try:
            sock.close()
        except Exception:
            pass


def diagnose_lan_environment(ip: str = DEFAULT_IP, port: int = DEFAULT_PORT) -> Dict[str, Any]:
    """Inspect laptop network configuration relative to the IT7912P LAN subnet."""
    subnet_prefix = ".".join(ip.split(".")[:3]) + "."
    local_ips = get_local_ipv4_addresses()
    same_subnet_ips = [addr for addr in local_ips if addr.startswith(subnet_prefix)]
    port_open, port_msg = check_tcp_port(ip, port, timeout=1.5)
    web_open, web_msg = check_tcp_port(ip, 80, timeout=1.0)
    vxi_open, _ = check_tcp_port(ip, 111, timeout=1.0)

    return {
        "target_ip": ip,
        "target_port": port,
        "expected_subnet": f"{subnet_prefix}x",
        "laptop_ipv4s": local_ips,
        "on_target_subnet": len(same_subnet_ips) > 0,
        "matching_ips": same_subnet_ips,
        "socket_port_open": port_open,
        "socket_status": port_msg,
        "web_ui_open": web_open,
        "web_status": web_msg,
        "vxi11_rpc_open": vxi_open,
    }


def print_lan_troubleshooting(diag: Dict[str, Any]) -> None:
    """Print copy-pasteable Windows setup steps when moving to another laptop."""
    ip = diag["target_ip"]
    port = diag["target_port"]
    prefix = diag["expected_subnet"].rstrip("x")
    suggested_laptop_ip = f"{prefix}10" if not ip.endswith(".10") else f"{prefix}11"

    print("\n--- IT7912P LAN Connection Diagnostics ---")
    print(f"  Instrument target : {ip}:{port} (Socket) | Web UI: http://{ip}")
    print(f"  Laptop IPv4s      : {diag['laptop_ipv4s'] or ['None detected']}")
    print(f"  On {diag['expected_subnet']} subnet? : {diag['on_target_subnet']}")
    print(f"  Socket port {port}  : {'OPEN' if diag['socket_port_open'] else diag['socket_status']}")
    print(f"  Web UI port 80    : {'OPEN' if diag['web_ui_open'] else diag['web_status']}")

    if not diag["on_target_subnet"]:
        print("\n[ACTION REQUIRED ON THIS LAPTOP]")
        print("1. Plug Ethernet cable from laptop -> rear 'LAN' RJ45 port on IT7912P.")
        print(f"2. Set this laptop's Ethernet IPv4 to static {suggested_laptop_ip} (Mask 255.255.255.0):")
        print("   Option A (GUI): Settings -> Network & Internet -> Ethernet -> Edit IP -> Manual -> IPv4 ON")
        print(f"                   IP={suggested_laptop_ip}, Subnet prefix=24 (255.255.255.0), Gateway={prefix}1")
        print("   Option B (Admin PowerShell - verify your adapter name with `Get-NetAdapter`):")
        print(f'     netsh interface ip set address name="Ethernet" static {suggested_laptop_ip} 255.255.255.0 {prefix}1')
    elif not diag["socket_port_open"]:
        print("\n[CHECK INSTRUMENT / FIREWALL]")
        print("1. Verify on IT7912P screen: [Shift]+[System] -> Communication -> LAN = Manual, IP & Port.")
        print(f"2. Try opening http://{ip} in your browser to confirm physical Ethernet link.")
        print(f"3. Ensure Windows Firewall is not blocking outbound TCP port {port}.")
    print("------------------------------------------\n")


def _parse_scpi_float(raw: str) -> float:
    """
    Parse scalar or comma-separated per-phase SCPI numbers cleanly.
    In 3-phase mode, queries may return 'valA' or 'valA,valB,valC'.
    """
    text = raw.strip()
    if not text:
        raise ValueError("Empty SCPI response")
    parts = [p.strip() for p in text.split(",") if p.strip()]
    vals = [float(p) for p in parts]
    return float(np.mean(vals))


class _RawSocketTransport:
    """Zero-dependency TCP/IP raw SCPI socket transport (e.g. port 30000)."""

    def __init__(self, ip: str, port: int, timeout: float = 3.0):
        self.ip = ip
        self.port = port
        self.timeout = timeout
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.sock.settimeout(timeout)
        self.sock.connect((ip, port))
        self.kind = f"raw_socket:{ip}:{port}"

    def _drain_pending(self) -> None:
        self.sock.setblocking(False)
        try:
            while self.sock.recv(4096):
                pass
        except (BlockingIOError, socket.error):
            pass
        finally:
            self.sock.setblocking(True)
            self.sock.settimeout(self.timeout)

    def write(self, cmd: str) -> None:
        payload = (cmd.rstrip("\r\n") + "\n").encode("ascii")
        self.sock.sendall(payload)

    def read(self) -> str:
        chunks = []
        while True:
            data = self.sock.recv(4096)
            if not data:
                break
            chunks.append(data)
            joined = b"".join(chunks)
            if b"\n" in joined:
                break
        return b"".join(chunks).decode("ascii", errors="replace").strip()

    def query(self, cmd: str) -> str:
        self._drain_pending()
        self.write(cmd)
        return self.read()

    def close(self) -> None:
        try:
            self.sock.close()
        except Exception:
            pass


class _VisaTransport:
    """PyVISA transport supporting TCPIP SOCKET, VXI-11 inst0, USBTMC, and ASRL/VCP."""

    def __init__(self, resource_string: str, timeout_ms: int = 3000):
        if not VISA_AVAILABLE:
            raise RuntimeError("pyvisa is not installed")
        self.resource_string = resource_string
        self.rm = None
        self.inst = None

        last_err = None
        for backend in ("@py", None):
            try:
                rm = pyvisa.ResourceManager(backend) if backend else pyvisa.ResourceManager()
                inst = rm.open_resource(resource_string, timeout=timeout_ms)
                inst.read_termination = "\n"
                inst.write_termination = "\n"
                self.rm = rm
                self.inst = inst
                self.kind = f"visa({backend or 'default'}):{resource_string}"
                return
            except Exception as err:
                last_err = err
        raise RuntimeError(f"VISA connection failed for '{resource_string}': {last_err}")

    def write(self, cmd: str) -> None:
        self.inst.write(cmd)

    def query(self, cmd: str) -> str:
        return str(self.inst.query(cmd)).strip()

    def close(self) -> None:
        try:
            if self.inst is not None:
                self.inst.close()
        except Exception:
            pass
        try:
            if self.rm is not None:
                self.rm.close()
        except Exception:
            pass


class IT7912PController:
    """
    Unified controller for ITECH IT7912P-350-90 (and IT7900P series).
    Supports:
      - live mode via raw TCP socket / PyVISA LAN / USB (fails fast if fail_fast=True)
      - offline high-fidelity 3-phase AC circuit simulation fallback (mock=True)
    """

    MAX_V_LN = 350.0
    MAX_I_RMS_3PH = 30.0
    MAX_I_RMS_1PH = 90.0
    MAX_R_MOHM = 1000.0
    MAX_L_UH = 1000.0

    def __init__(
        self,
        ip: str = DEFAULT_IP,
        port: int = DEFAULT_PORT,
        resource: Optional[str] = None,
        transport: str = "auto",
        mock: bool = False,
        fail_fast: bool = False,
        timeout: float = 3.0,
        allow_impedance_writes: bool = True,
    ):
        self.ip = ip
        self.port = int(port)
        self.resource = resource or DEFAULT_RESOURCE or None
        self.transport_mode = transport
        self.mock = bool(mock)
        self.fail_fast = bool(fail_fast)
        self.timeout = float(timeout)
        self.allow_impedance_writes = allow_impedance_writes

        self.conn = None
        self.idn = "ITECH,IT7912P-350-90,MOCK_SIM,001.006.075"
        self.output_state = False

        # Nominal operating parameters (for tracking & realistic mock RL load physics)
        self.v_set_ln = 230.0
        self.freq_set = 50.0
        self.three_phase = True
        self.imp_enabled = False
        self.current_r_mohm = 50.0
        self.current_l_uh = 500.0

        # Probed SCPI headers (auto-detected on real hardware)
        self._imp_stat_cmd: Optional[str] = None
        self._imp_res_cmd: Optional[str] = None
        self._imp_ind_cmd: Optional[str] = None
        self._imp_phase_suffix: Optional[str] = None
        self._imp_probe_attempted: bool = False
        self._volt_cmd: str = "VOLT"

        if not self.mock:
            self._connect_live()
        else:
            print("[IT7912P] Initialized in HIGH-FIDELITY MOCK SIMULATION MODE.")

    def _connect_live(self) -> None:
        errors: List[str] = []
        candidates: List[Tuple[str, Any]] = []

        if self.resource:
            candidates.append(("visa_explicit", lambda: _VisaTransport(self.resource, int(self.timeout * 1000))))
        else:
            if self.transport_mode in ("auto", "socket"):
                candidates.append(("raw_socket", lambda: _RawSocketTransport(self.ip, self.port, self.timeout)))
            if self.transport_mode in ("auto", "visa_socket") and VISA_AVAILABLE:
                res = f"TCPIP0::{self.ip}::{self.port}::SOCKET"
                candidates.append(("visa_socket", lambda r=res: _VisaTransport(r, int(self.timeout * 1000))))
            if self.transport_mode in ("auto", "vxi11") and VISA_AVAILABLE:
                res = f"TCPIP0::{self.ip}::inst0::INSTR"
                candidates.append(("visa_vxi11", lambda r=res: _VisaTransport(r, int(self.timeout * 1000))))
            if self.transport_mode in ("auto", "visa") and VISA_AVAILABLE:
                # Try any auto-discovered VISA resource (e.g. USBTMC after switching VCP -> TMC)
                try:
                    rm = pyvisa.ResourceManager("@py")
                    for res in rm.list_resources():
                        if res.startswith("USB") or res.startswith("TCPIP"):
                            candidates.append((f"visa_auto:{res}", lambda r=res: _VisaTransport(r, int(self.timeout * 1000))))
                    rm.close()
                except Exception:
                    pass

        for name, factory in candidates:
            try:
                conn = factory()
                idn = conn.query("*IDN?")
                self.conn = conn
                self.idn = idn
                self.mock = False
                print(f"[IT7912P] Connected via {conn.kind} -> {idn}")
                return
            except Exception as exc:
                errors.append(f"{name}: {exc}")

        diag = diagnose_lan_environment(self.ip, self.port)
        if self.fail_fast:
            print_lan_troubleshooting(diag)
            raise ConnectionError(
                f"Failed to connect to physical IT7912P at {self.ip}:{self.port}. Attempts: {errors}"
            )

        print(f"[IT7912P Notice] Physical unit not reachable ({errors[-1] if errors else 'no interfaces'}).")
        print("[IT7912P] Falling back to HIGH-FIDELITY MOCK SIMULATION MODE.")
        self.mock = True

    def write(self, cmd: str) -> None:
        if self.mock or self.conn is None:
            return
        self.conn.write(cmd)

    def query(self, cmd: str) -> str:
        if self.mock or self.conn is None:
            return ""
        return self.conn.query(cmd)

    def clear_errors(self) -> None:
        if self.mock:
            return
        self.write("*CLS")
        self.write("SYST:CLE")

    def read_errors(self, max_items: int = 5) -> List[str]:
        if self.mock:
            return []
        errs = []
        for _ in range(max_items):
            try:
                resp = self.query("SYST:ERR?")
                errs.append(resp)
                if resp.startswith("0") or "no error" in resp.lower():
                    break
            except Exception:
                break
        return errs

    def check_last_error(self) -> Tuple[bool, str]:
        """Returns (is_ok, message)."""
        if self.mock:
            return True, "0,No error"
        try:
            resp = self.query("SYST:ERR?")
            ok = resp.startswith("0") or "no error" in resp.lower()
            return ok, resp
        except Exception as exc:
            return False, str(exc)

    def configure_3phase_ac(
        self,
        v_rms: float = 230.0,
        freq: float = 50.0,
        i_limit: float = 15.0,
        three_phase: bool = True,
        loop_speed: Optional[str] = None,
    ) -> None:
        """Configure Voltage Source mode cleanly with IT7912P safety caps."""
        self.three_phase = bool(three_phase)
        self.v_set_ln = float(np.clip(v_rms, 0.0, self.MAX_V_LN))
        self.freq_set = float(np.clip(freq, 16.0, 2400.0))
        i_cap = self.MAX_I_RMS_3PH if self.three_phase else self.MAX_I_RMS_1PH
        i_limit_safe = float(np.clip(i_limit, 0.1, i_cap))

        print(
            f"[IT7912P] Config {'3-Phase' if self.three_phase else '1-Phase'} AC: "
            f"V_LN={self.v_set_ln:.1f}V, f={self.freq_set:.2f}Hz, I_prot={i_limit_safe:.1f}A"
        )
        if self.mock:
            return

        self.write("SYST:REM")
        time.sleep(0.05)
        self.clear_errors()
        time.sleep(0.05)

        self.write("SYST:FUNC THREE" if self.three_phase else "SYST:FUNC ONE")
        self.write("FUNC AC")
        self.write(f"FREQ {self.freq_set:.2f}")

        # Manual Sec. 11.6 lists VOLT <val>; fallback to VOLT:AC if rejected
        self.write(f"VOLT {self.v_set_ln:.2f}")
        ok, _ = self.check_last_error()
        if not ok:
            self.clear_errors()
            self.write(f"VOLT:AC {self.v_set_ln:.2f}")
            self._volt_cmd = "VOLT:AC"
        else:
            self._volt_cmd = "VOLT"

        self.write(f"CURR:PROT:RMS {i_limit_safe:.2f}")
        # Check optional loop speed setting for inductive loads
        if loop_speed:
            self.write(f"SYST:LOOP {loop_speed}")
            ok_loop, _ = self.check_last_error()
            if not ok_loop:
                self.clear_errors()

    def set_voltage_step(self, v_rms: float) -> None:
        """Apply a controlled voltage step (useful for testing Surge/Sag transients on hardware)."""
        self.v_set_ln = float(np.clip(v_rms, 0.0, self.MAX_V_LN))
        if not self.mock:
            self.write(f"{self._volt_cmd} {self.v_set_ln:.2f}")

    def set_output(self, enabled: bool) -> None:
        state_str = "ON" if enabled else "OFF"
        if not self.mock:
            self.write(f"OUTP {state_str}")
            time.sleep(0.25)
        self.output_state = bool(enabled)
        print(f"[IT7912P] Output -> {state_str}")

    def probe_impedance_scpi(self) -> Dict[str, Any]:
        """
        Safely query candidate SCPI headers for Programmable Output Impedance
        (IT7900 Programming Guide uses OUTPut:IMPedance[:STATe], :RESistance:LEVel,
        :INDuctance:LEVel with optional [,A|B|C|CH1]) and return whichever syntax
        this firmware accepts without error.
        """
        self._imp_probe_attempted = True
        if self.mock:
            self._imp_stat_cmd = "OUTP:IMP"
            self._imp_res_cmd = "OUTP:IMP:RES:LEV"
            self._imp_ind_cmd = "OUTP:IMP:IND:LEV"
            self._imp_phase_suffix = None
            return {
                "supported": True,
                "stat_cmd": self._imp_stat_cmd,
                "res_cmd": self._imp_res_cmd,
                "ind_cmd": self._imp_ind_cmd,
                "phase_suffix": None,
                "note": "Mock mode",
            }

        stat_candidates = [
            "OUTP:IMP",
            "OUTP:IMP:STAT",
            "SOUR:IMP",
            "SOUR:IMP:STAT",
            "OUTP:IMP:STATE",
            "IMP:STAT",
        ]
        res_candidates = [
            "OUTP:IMP:RES:LEV",
            "OUTP:IMP:RES",
            "SOUR:IMP:RES:LEV",
            "SOUR:IMP:RES",
            "OUTP:IMP:R",
            "IMP:RES:LEV",
            "IMP:RES",
        ]
        ind_candidates = [
            "OUTP:IMP:IND:LEV",
            "OUTP:IMP:IND",
            "SOUR:IMP:IND:LEV",
            "SOUR:IMP:IND",
            "OUTP:IMP:L",
            "IMP:IND:LEV",
            "IMP:IND",
        ]

        def _find_working_query(cands: List[str]) -> Tuple[Optional[str], Optional[str], Optional[str]]:
            for suffix in (None, "A", "CH1"):
                q_tail = f" {suffix}" if suffix else ""
                for header in cands:
                    self.clear_errors()
                    try:
                        val = self.query(f"{header}?{q_tail}")
                        ok, _ = self.check_last_error()
                        if ok and val:
                            return header, val, suffix
                    except Exception:
                        pass
            return None, None, None

        stat_cmd, stat_val, stat_sfx = _find_working_query(stat_candidates)
        res_cmd, res_val, res_sfx = _find_working_query(res_candidates)
        ind_cmd, ind_val, ind_sfx = _find_working_query(ind_candidates)
        self.clear_errors()

        self._imp_stat_cmd = stat_cmd
        self._imp_res_cmd = res_cmd
        self._imp_ind_cmd = ind_cmd
        self._imp_phase_suffix = res_sfx or ind_sfx or stat_sfx

        return {
            "supported": (res_cmd is not None and ind_cmd is not None),
            "stat_cmd": stat_cmd,
            "stat_val": stat_val,
            "res_cmd": res_cmd,
            "res_val": res_val,
            "ind_cmd": ind_cmd,
            "ind_val": ind_val,
            "phase_suffix": self._imp_phase_suffix,
        }

    def set_virtual_dfacts_impedance(self, r_mohm: float, l_uh: float) -> bool:
        """
        Actuate Programmable Output Impedance (Virtual D-FACTS):
          R in [0, 1000] mOhm, L in [0, 1000] uH (3-phase rated bounds).
        """
        self.current_r_mohm = float(np.clip(r_mohm, 0.0, self.MAX_R_MOHM))
        self.current_l_uh = float(np.clip(l_uh, 0.0, self.MAX_L_UH))

        if self.mock or not self.allow_impedance_writes:
            self.imp_enabled = True
            return True

        if self._imp_res_cmd is None or self._imp_ind_cmd is None:
            if self._imp_probe_attempted:
                return False
            probe = self.probe_impedance_scpi()
            if not probe["supported"]:
                print(
                    "[Warning] Firmware did not recognize OUTP:IMP:*[:LEV] queries. "
                    "Software Virtual RL Load still tracks L/R steps; check IT7900 Programming Guide for exact SCPI header."
                )
                return False
            print(
                f"[IT7912P] Locked Virtual D-FACTS SCPI: stat={self._imp_stat_cmd}, "
                f"res={self._imp_res_cmd}, ind={self._imp_ind_cmd}, suffix={self._imp_phase_suffix}"
            )

        if self._imp_phase_suffix == "A":
            phase_tails = [",A", ",B", ",C"] if self.three_phase else [",A"]
        elif self._imp_phase_suffix == "CH1":
            phase_tails = [",CH1", ",CH2", ",CH3"] if self.three_phase else [",CH1"]
        else:
            phase_tails = [""]

        if self._imp_stat_cmd and not self.imp_enabled:
            for tail in phase_tails:
                self.write(f"{self._imp_stat_cmd} ON{tail}")
            self.imp_enabled = True

        r_ohm_val = self.current_r_mohm * 1e-3
        l_h_val = self.current_l_uh * 1e-6
        for tail in phase_tails:
            self.write(f"{self._imp_res_cmd} {r_ohm_val:.6f}{tail}")
            self.write(f"{self._imp_ind_cmd} {l_h_val:.9f}{tail}")

        ok, err_msg = self.check_last_error()
        if not ok:
            print(f"[IT7912P Warning] Impedance write error: {err_msg}")
            self.clear_errors()
            return False
        return True

    def query_telemetry(self) -> Dict[str, float]:
        """
        Query 3-phase RMS Voltage, Current, Active Power, Reactive Power, and Frequency.
        In mock mode, simulates realistic 3-phase RL load circuit response under Programmable Output Impedance.
        """
        if not self.mock and self.conn is not None:
            def _try_queries(cmds: List[str], default: Optional[float] = None) -> float:
                for c in cmds:
                    try:
                        resp = self.query(c)
                        val = _parse_scpi_float(resp)
                        ok, _ = self.check_last_error()
                        if ok:
                            return val
                    except Exception:
                        self.clear_errors()
                if default is not None:
                    return default
                raise RuntimeError(f"All measurement queries failed: {cmds}")

            v = _try_queries(["MEAS:VOLT?", "MEAS:VOLT:AC?"])
            i = _try_queries(["MEAS:CURR?", "MEAS:CURR:AC?"])
            p = _try_queries(["MEAS:POW?", "MEAS:POW:AC?"])
            q = _try_queries(["MEAS:POW:REAC?", "MEAS:REAC?"], default=0.0)
            f = _try_queries(["MEAS:FREQ?"], default=self.freq_set)

            return {
                "timestamp": time.time(),
                "v_rms": v,
                "i_rms": i,
                "p_act_w": p,
                "q_reac_var": q,
                "freq_hz": f,
                "r_mohm": self.current_r_mohm,
                "l_uh": self.current_l_uh,
            }

        # Realistic 3-phase RL benchtop circuit model (Source + Programmable Output Impedance -> RL Load Bank)
        e_src = self.v_set_ln if self.output_state else 0.0
        v_clean, i_clean, p_clean, q_clean = compute_virtual_rl_load(
            v_rms=e_src,
            freq_hz=self.freq_set,
            r_mohm=self.current_r_mohm,
            l_uh=self.current_l_uh,
        )
        if e_src <= 1e-3:
            v_term, i_mag, p_3ph, q_3ph = 0.0, 0.0, 0.0, 0.0
        else:
            v_term = v_clean + float(np.random.normal(0.0, 0.18))
            i_mag = i_clean + float(np.random.normal(0.0, 0.04))
            p_3ph = p_clean + float(np.random.normal(0.0, 12.0))
            q_3ph = q_clean + float(np.random.normal(0.0, 10.0))

        freq_meas = self.freq_set + float(np.random.normal(0.0, 0.01))
        return {
            "timestamp": time.time(),
            "v_rms": v_term,
            "i_rms": i_mag,
            "p_act_w": p_3ph,
            "q_reac_var": q_3ph,
            "freq_hz": freq_meas,
            "r_mohm": self.current_r_mohm,
            "l_uh": self.current_l_uh,
        }

    def close(self) -> None:
        if not self.mock and self.conn is not None:
            try:
                if self.output_state:
                    self.write("OUTP OFF")
                self.write("SYST:LOC")
            except Exception:
                pass
            self.conn.close()
            self.conn = None
        print("[IT7912P] Closed cleanly (output disabled & returned to local control).")
