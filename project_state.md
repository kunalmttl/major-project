# DDET-MTD Project State & Revision Tracker

**Last Updated:** 2026-12-06  
**Project:** Physics-Informed ML & Event-Triggered MTD Against FDIA in Smart Grid State Estimation  
**Current Phase:** Half 2 Complete (incl. Solo-Lab Virtual RL Load & 1-Command Runner) -> Ready for Git Clone on Lab Laptop & Live Execution (`IT7912P-350-90`)

---

## 1. High-Level Milestone Status

| Phase | Milestone Description | Status | Primary Output / Scripts |
| :--- | :--- | :--- | :--- |
| **Phase 0** | **Environment & Codebase Audit** | **COMPLETED** | `context.md`, `requirements.txt`, `scripts/setup_laptop.ps1` |
| **Phase 1** | **AC-OPF Telemetry Pipeline (`2,016` steps / 7 days)** | **COMPLETED** | `DDET-MTD/gen_data/run_pipeline.py` (`100.00%` convergence) |
| **Phase 2** | **Stealthy FDIA Synthesis & BDD Bypass** | **COMPLETED** | `scripts/verify_bdd_bypass.py` (`0.0%` BDD detection, `||SH||_F ~ 6.4e-13`) |
| **Phase 3** | **PyTorch LSTM-AE Training & Evaluation** | **COMPLETED** | `DDET-MTD/models/model.py`, `scripts/evaluate_lstm_ae.py` (`100% TPR`, `1.13% FPR`, `AUC=1.000`) |
| **Phase 4** | **Portable IT7912P LAN Driver & Probe** | **COMPLETED** | `scripts/it7912p_driver.py`, `scripts/it7912p_lan_probe.py`, `scripts/it7900p_daq.py` |
| **Half 2 SW** | **Open-Source SDP Solver (`CLARABEL`) + Closed-Loop PHIL** | **COMPLETED (Mock Verified)** | `DDET-MTD/optim/optimization.py`, `scripts/phil_closed_loop.py`, `figures/phil_closed_loop_demo.png` |
| **Half 2 Lab** | **Live Lab `IT7912P-350-90` (`192.168.29.167:30000`) Run** | **READY FOR LAB** | `setup_laptop.ps1` -> `scripts/run_lab_suite.ps1` (110V, 5A, Virtual RL Load auto) |

---

## 2. Verified Outcomes (Latest Session)

1. **Multi-Core Telemetry Dataset (`DDET-MTD/gen_data/case14/`):**
   - Regenerated `2,016` steps (`(2016, 68)` sensors, `(2016, 14)` states) with `ProcessPoolExecutor(workers=10)` at `100.00%` AC-OPF convergence.
2. **Trained & Calibrated `LSTM_AE` (`DDET-MTD/saved_model/case14/checkpoint_rnn.pt`):**
   - Original checkpoint archived safely as `checkpoint_rnn_xu2022_pretrained.pt`.
   - Trained `LSTM_AE` on current dataset (`Train Loss: 0.00576`, `Valid Loss: 0.00945`).
   - Verified on `scripts/evaluate_lstm_ae.py`: **TPR = 100.00%**, **FPR = 1.13%**, **AUC = 1.0000**, `eta_det (92nd pct) = 1.953e-02`.
3. **Closed-Loop PHIL Controller (`scripts/phil_closed_loop.py --mode mock --scenario all`):**
   - `NORMAL` cycles (`t=5,6,9,10,11,14,15`): `LSTM_AE` `0.009–0.015 <= 0.0195` $\rightarrow$ stays at $L = 500\ \mu\text{H}$ (`NORMAL (No MTD)`).
   - `BENIGN_SAG` (`-15%` voltage sag, `t=7,8`): triggers MTD verification (`500 -> 400 uH`), post-MTD BDD residual stays $\le \tau = 62.89$ (`48.35`, `47.05`) $\rightarrow$ `DISMISSED (Benign) -> Reset L`.
   - `STEALTH_FDIA` ($a = Hc$, `t=12,13`): Pre-MTD BDD blind (`46.17, 38.91 < 62.89`), `LSTM_AE` spikes (`25.789, 25.672 >> 0.0195`), IT7912P shifts $L$ (`446 / 400 uH`), Post-MTD BDD explodes (`23759.52`, `29348.10 >> 62.89`) $\rightarrow$ `CONFIRMED FDIA (ch=[58, 21, 34, 54])`.
4. **Hardware Lab Readiness & Unloaded Solo-Lab Mode (`IT7912P-350-90`):**
   - Verified from lab photos/video: `LAN` IP `192.168.29.167`, Port `30000`, `IT-E177` Analog/RS-232 installed, `Digital-IO 1..7` free, `CAN H/L` occupied (**do not unplug**).
   - Verified across all 245 pages of `IT7900P User Manual-EN.pdf`: no built-in dummy load in `Volt Source` mode. Added `compute_virtual_rl_load()` / `--virtual-load auto` (default) + `scripts/run_lab_suite.ps1` (`110 V`, `5 A`) so solo unloaded lab tests still capture real hardware `V_rms`, `freq_hz`, physical `-15%` voltage sag, and SCPI `L` actuation cleanly.

---

## 3. Exact Verification Commands

```powershell
# On a new transferred/cloned laptop:
powershell -ExecutionPolicy Bypass -File ".\scripts\setup_laptop.ps1"

# Offline checks:
& ".\DDET-MTD\venv\Scripts\python.exe" ".\scripts\verify_bdd_bypass.py"
& ".\DDET-MTD\venv\Scripts\python.exe" ".\scripts\evaluate_lstm_ae.py"
& ".\DDET-MTD\venv\Scripts\python.exe" ".\scripts\it7912p_lan_probe.py" --mock
& ".\DDET-MTD\venv\Scripts\python.exe" ".\scripts\phil_closed_loop.py" --mode mock --scenario all
powershell -ExecutionPolicy Bypass -File ".\scripts\run_lab_suite.ps1" -Mock

# Live solo-lab 1-command run (Ethernet connected, laptop IPv4 = 192.168.29.10, Remote Sense = Off, Off mode = Open-Z):
powershell -ExecutionPolicy Bypass -File ".\scripts\run_lab_suite.ps1"

# Or invoke individual live stages manually:
& ".\DDET-MTD\venv\Scripts\python.exe" ".\scripts\it7912p_lan_probe.py"
& ".\DDET-MTD\venv\Scripts\python.exe" ".\scripts\acquire_physical_telemetry.py" --v-rms 110 --i-limit 5 --samples 30 --interval 0.5 --virtual-load auto
& ".\DDET-MTD\venv\Scripts\python.exe" ".\scripts\phil_closed_loop.py" --mode live --v-rms 110 --i-limit 5 --virtual-load auto --scenario all
```
