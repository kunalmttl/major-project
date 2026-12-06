# DDET-MTD Master Project Context & Operational Guide

> **Notice to Future AI Agents & Team Members:**  
> This file is the single source of truth for the entire capstone project. Read this file first upon opening the workspace to immediately load the complete technical formulation, verified lab hardware details, software patches, solver setup, laptop migration workflow, and remaining tasks.

**Last Updated:** 2026-12-06

---

## 1. Project Identity & Academic Metadata

* **Project Title:** Physics-Informed Machine Learning and Event-Triggered Moving Target Defense Against False Data Injection Attacks in Smart Grid State Estimation *(A Hybrid DDET-MTD Framework)*
* **Course / Program:** B.Tech Capstone Project — Department of Electrical Engineering, Punjab Engineering College (PEC), Chandigarh (Academic Year 2026–2027)
* **Team Members:** Kunal Mittal (23104052), Lakshaya Sharma, Dushyant Singh Taggar, Priyanshu Soni
* **Faculty Supervisor:** Dr. Ajay Kumar (Electrical Engineering, PEC Chandigarh)
* **Mid-Term Defense Status:** COMPLETED (Phases 1–4 baseline simulation, mathematical BDD proof, LSTM-AE anomaly detection, initial hardware interface, presentation deck).
* **Current Objective (End-Term / Half 2):** Execute full closed-loop DDET-MTD simulations on open-source/academic SDP solvers and integrate the **actual physical laboratory `ITECH IT7912P-350-90` Regenerative Grid Simulator** over Ethernet LAN via a **portable laptop setup** for real-time Power Hardware-in-the-Loop (PHIL) validation.

---

## 2. Core Technical Formulation (DDET-MTD Architecture)

### 2.1 Threat Model: Stealthy False Data Injection Attack (FDIA)
* **Measurement Model:** $\mathbf{z} = \mathbf{H}\mathbf{x} + \mathbf{e}$, where $\mathbf{e} \sim \mathcal{N}(\mathbf{0}, \mathbf{R})$, $\mathbf{z} \in \mathbb{R}^m$, $\mathbf{x} \in \mathbb{R}^n$ (IEEE 14-bus `HALF_RTU`: $m = 68 = 20\,P_f + 14\,P_i + 20\,Q_f + 14\,Q_i$, full AC states $n = 2(14-1) = 26$, DC flow sub-model $m_{pf}=20, n_{dc}=13$).
* **WLS State Estimate:** $\hat{\mathbf{x}} = (\mathbf{H}^T \mathbf{R}^{-1} \mathbf{H})^{-1} \mathbf{H}^T \mathbf{R}^{-1} \mathbf{z}$
* **Classical Bad Data Detection (BDD):** Evaluates residual $\mathbf{r} = \mathbf{z} - \mathbf{H}\hat{\mathbf{x}} = \mathbf{S}\mathbf{z}$ where $\mathbf{S} = \mathbf{I} - \mathbf{H}(\mathbf{H}^T \mathbf{R}^{-1} \mathbf{H})^{-1}\mathbf{H}^T \mathbf{R}^{-1}$:
  $$J(\mathbf{x}) = \mathbf{r}^T \mathbf{R}^{-1} \mathbf{r} \gtrless \tau = \chi^2_{1-\alpha, \, k}$$
  * DC active-flow threshold (`verify_bdd_bypass.py`): $k = m_{pf} - n_{dc} = 20 - 13 = 7$, $\alpha = 0.02 \implies \tau_{pf} = \chi^2_{0.98}(7) = \mathbf{16.6224}$.
  * Full `HALF_RTU` AC-SE threshold (`class_se.py`): $k = 68 - 26 = 42$, $\alpha = 0.02 \implies \tau_{\text{full}} = \chi^2_{0.98}(42) = \mathbf{62.89}$.
* **Stealth Condition:** Injecting $\mathbf{a} = \mathbf{H}\mathbf{c}$ satisfies $\mathbf{S}\mathbf{H} \equiv \mathbf{0} \implies \mathbf{r}_a = \mathbf{S}(\mathbf{z} + \mathbf{H}\mathbf{c}) = \mathbf{r}$, yielding **0.0% BDD detection**.

### 2.2 Closed-Loop Co-Design Pipeline
$$\text{DAQ (IT7912P + Grid)} \xrightarrow{\mathbf{Z}_t} \text{Stage 1: LSTM-AE} \xrightarrow{A(t) > \eta_{\text{det}}} \text{Attack Recovery } (\hat{\mathbf{c}}) \xrightarrow{\text{CVXPY SDP}} \text{Stage 2: Bilevel MTD } (b^*) \xrightarrow{\text{SCPI } \Delta L} \text{Verify } J_{\text{post}} \gtrless \tau$$

1. **Stage 1 — PyTorch `LSTM_AE` (`DDET-MTD/models/model.py`):**
   * Unsupervised 3-layer progressive LSTM (`Encoder: 68 -> 48 -> 29 -> 10`, `Decoder: 10 -> 29 -> 48 -> 68`, lookback $T=6$ steps @ 5 min = 30 min, Min-Max `[0, 1]` scaled on clean training telemetry).
   * Flag anomaly if reconstruction loss $> \eta_{\text{det}}$; inspect per-sensor residuals $e_j(t) = |z_{t,j} - \hat{z}_{t,j}|$ for spatial localization ($\Omega_{\text{attack}}$).
2. **Bridge — Physics-Constrained Attack Recovery (`DDET-MTD/models/evaluation.py:recover()`):**
   * Uses backpropagation through the frozen `LSTM_AE` + differentiable AC power flow equations (`cartesian_state_to_measurement`) to recover the approximate attack vector $\hat{\mathbf{c}}$ bounded within uncertainty ball $\| \mathbf{c} - \hat{\mathbf{c}} \|_2 \le \varrho$ ($\varrho = 0.03$).
3. **Stage 2 — Two-Stage Convex MTD (`DDET-MTD/optim/optimization.py`):**
   * **Stage One (Effectiveness):** Iterative linearized SDP/LMI (via S-procedure duality) maximizing worst-case post-MTD BDD residual norm $\omega$ within branch susceptance bounds $[b_{\min}, b_{\max}]$ (`x_facts_ratio = 0.5` in `configs/config.py` for full 14-bus feasibility; $\pm 20\%$ hardware cap applied to the pilot IT7912P line).
   * **Stage Two (Hiddenness):** Minimizes $\|(b - b_{\text{ori}})^T H_{\text{hid}}^T\|_2^2$ subject to effectiveness $\ge \tau_{pf}$, preventing Parameter-Confirming-First (PCF) attackers from detecting MTD actuation.
4. **Physical Verification & Dismissal:**
   * If post-MTD residual $J_{\text{post}} > \tau$: **Attack CONFIRMED** & localized.
   * If post-MTD residual $J_{\text{post}} \le \tau$: **False alarm DISMISSED** (benign load/PV transient) and physical line impedance returns immediately to nominal.

---

## 3. Verified Laboratory Hardware Audit (`ITECH IT7912P-350-90`)

Inspected from actual lab photographs, walkthrough video (`WhatsApp Unknown 2026-12-03 at 5.19.38 PM/`), and [`IT7900P User Manual-EN.pdf`](file:///d:/Major%20Project/IT7900P%20User%20Manual-EN.pdf) (Manual Section 1.3 p. 13 & Section 10.2 pp. 176–180):

### 3.1 Exact Instrument Identity & Ratings
* **Model:** **ITECH `IT7912P-350-90`** Regenerative Grid Simulator (3U rack unit)
* **Serial Number:** `805127023817140001` | **Firmware:** `001.006.075` | **Special Info:** `.OPENCAN_SPECIAL` | **MAC:** `8C:C8:F4:44:35:AB`
* **3-Phase AC Source Specs (Voltage Source Mode):**
  * Voltage: $0\text{–}350\text{ V}_{LN}$ ($0\text{–}606\text{ V}_{LL}$)
  * Current: **$0\text{–}30\text{ A}_{rms}$ per phase** ($90\text{ A}_{peak}$ in 3-phase; $90\text{ A}_{rms}$ only in 1-phase)
  * Power: **$4\text{ kVA}$ per phase / $12\text{ kVA}$ total** (4-quadrant bidirectional regenerative)
  * Programming response time: $2\text{ ms}$; Measurement resolution: $0.01\text{ V}, 0.01\text{ A}, 1\text{ W}$
* **Virtual D-FACTS (`Programmable Output Impedance`, Manual Sec. 5.10 p. 58, Sec. 8.1 p. 121):**
  * Confirmed present on unit touchscreen (`System -> Source -> Output impedance: Off | R: 0.000 mOhm | L: 0.000 uH`).
  * 3-Phase Range: **$R = 0\text{–}1000\text{ m}\Omega$**, **$L = 0\text{–}1000\ \mu\text{H}$**.

### 3.2 Rear Panel & Port Configuration (Exact Physical State)
* **Optional Card Slot 4 (Far Left):** **`IT-E177` (RS-232 + Analog Card) IS INSTALLED** — pins `TXD | RXD | DGND | GND | V_M | I_M | +10V | IN1 | IN2 | IN3`. Enables $0\text{–}10\text{ V}$ analog monitors (`V_M, I_M`) and 3-phase analog power amplification (`IN1..3`, Sec. 8.13, pp. 148–150).
* **`CAN H / L`:** **OCCUPIED** by a white twisted-pair cable + $120\ \Omega$ resistor (`.OPENCAN_SPECIAL`). **DO NOT UNPLUG OR MODIFY** — actively used by existing lab setup.
* **`LAN` (RJ45 Ethernet):** **FREE — Primary interface for this project.** Currently configured on instrument (`System -> Communication`) as:
  * Mode: **`Manual`**
  * IP Address: **`192.168.29.167`**
  * Subnet Mask: **`255.255.255.0`**
  * Gateway: **`192.168.29.1`**
  * Socket Port: **`30000`**
  * Built-in Web UI: `http://192.168.29.167` (Sec. 11.2, p. 238)
* **`USB` (Rear Type-B):** **FREE.** Currently set to `USB type = Device`, `USB device class = VCP` (Virtual COM Port). Switch `VCP -> TMC` on touchscreen if using PyVISA USBTMC instead of LAN.
* **`Digital-IO` (Pins 1–7 + GND):** **ALL 7 PINS FREE.** Accepts/outputs 5V TTL (`IO-6: Trigger1`, `IO-7: Trigger2`, `IO-1: Inhibit`, `IO-4: Sync`, Sec. 8.12, pp. 145–148).
* **3-Phase AC Output Terminals (`L1, L2, L3, PE`):** Wired with power cables behind rack shelf. **MANDATORY LAB CHECK BEFORE `OUTP ON`:** Confirm with lab staff what (if anything) is connected to those terminals! Keep `Remote Sense = Off` (unless `Sense ABCN` leads are physically wired, Sec. 3.2 p. 32) and `Off mode = Open-Z` or `High-Z` (never `Short`).
  * **Solo-Lab Unloaded Mode (No External 3-Phase Load Bank Available):** Verified across all 245 pages of [`IT7900P User Manual-EN.pdf`](file:///d:/Major%20Project/IT7900P%20User%20Manual-EN.pdf) that `IT7912P-350-90` in `Volt Source` mode has **no built-in internal dummy load**. When terminals are open (`I_rms < 0.2 A`), real hardware ADC `V_rms`, `freq_hz`, `-15%` physical voltage sags, and SCPI inductance `L` actuation still run on the instrument, while **`--virtual-load auto`** (default in `scripts/phil_closed_loop.py` and `scripts/acquire_physical_telemetry.py`) couples those real hardware measurements through `compute_virtual_rl_load()` ($Z_{\text{load}} = 18 + j6\;\Omega/\text{phase}$) so closed-loop PHIL operates safely without external high-power cabling.

---

## 4. Repository Map & Recent Engineering Patches

### 4.1 Directory Structure
```text
Major Project/
├── context.md                          # THIS MASTER CONTEXT & HANDOFF FILE
├── project_state.md                    # Milestone & command quick-reference tracker
├── requirements.txt                    # Portable Python dependencies for laptop transfers
├── IT7900P User Manual-EN.pdf          # Official ITECH 245-page manual (incl. IT7912P-350-90)
├── DDET-MTD/                           # Core Xu et al. (IEEE TSG 2022) codebase (patched)
│   ├── configs/config.py               # sys_config, mtd_config (+ solver_priority, auto-mkdir)
│   ├── configs/nn_setting.py           # LSTM-AE architecture & recovery hyperparameters
│   ├── configs/config_mea_idx.py       # 68-channel HALF_RTU sensor map & noise covariances
│   ├── gen_data/generate_profiles.py   # Portable synthetic diurnal load + 30% PV generator
│   ├── gen_data/run_pipeline.py        # Portable & parallel (ProcessPoolExecutor) AC-OPF pipeline
│   ├── gen_data/gen_data.py            # Core PyPower IEEE 14-bus setup & measurement functions
│   ├── models/model.py                 # PyTorch LSTM_AE (68->48->29->10->29->48->68)
│   ├── models/early_stopping.py        # Patched NumPy 2.x np.inf compatibility
│   ├── models/dataset.py               # MinMax scaler & sliding window DataLoader
│   ├── models/evaluation.py            # Anomaly scoring + physics-informed c_hat recovery
│   ├── optim/optimization.py           # Patched multi-solver SDP helper (MOSEK -> CLARABEL -> SCS)
│   ├── utils/class_se.py               # AC/DC SE, Jacobian, BDD, H_hid (fixed tol=1e-5 tuple bug)
│   ├── utils/fdi_att.py                # FDIA attack generation helpers
│   ├── evaluation_event_trigger.py     # Closed-loop DDET-MTD benchmark
│   ├── evaluation_fpr.py               # False-positive dismissal & cost overhead benchmark
│   ├── evaluation_ddd.py               # Standalone LSTM-AE & recovery evaluation
│   ├── evaluate_convergence.py         # Stage 1 & Stage 2 convergence verification
│   └── saved_model/case14/             # checkpoint_rnn.pt (and backup if retrained)
├── scripts/                            # Portable standalone & PHIL integration scripts
│   ├── it7912p_driver.py               # Shared driver (raw TCP 30000 + VISA + SCPI probe + Virtual RL Load)
│   ├── it7912p_lan_probe.py            # Safe lab LAN diagnostic & SCPI header verifier (OUTP stays OFF)
│   ├── phil_closed_loop.py             # End-to-End Closed-Loop PHIL controller (--mode mock|live --virtual-load)
│   ├── it7900p_daq.py                  # Phase 4 demo wrapper around it7912p_driver
│   ├── acquire_physical_telemetry.py   # Fail-fast real hardware CSV logger (+ vload_* columns when unloaded)
│   ├── verify_bdd_bypass.py            # Phase 2 mathematical proof (||SH||_F ~ 0, 0% BDD detection)
│   ├── evaluate_lstm_ae.py             # Phase 3 LSTM-AE ROC/TPR/localization evaluation
│   ├── setup_laptop.ps1                # One-click PowerShell setup script for new Windows laptops
│   └── run_lab_suite.ps1               # One-command 3-stage lab runner (Probe -> DAQ -> Closed-Loop PHIL)
├── figures/                            # Generated presentation & verification plots
├── data/                               # Live PHIL logs & acquired hardware telemetry CSVs
├── WSYCUHK_FDIA/                       # Multi-label CNN/GBDT FDIA reference repo (Wang et al.)
└── power_system_operation/             # PyPower / CVXPY power grid operation utilities
```

### 4.2 Critical Bugs & Gaps Resolved in Code
1. **Removed Hardcoded Commercial `MOSEK` Blocker (`DDET-MTD/optim/optimization.py`):**
   * Replaced `solver='MOSEK'` across `worst_attack()`, `stage_one()`, and `stage_two()` with shared `solve_sdp_problem()`, cascading **`MOSEK` (if licensed) $\to$ `CLARABEL` (open-source, installed) $\to$ `SCS`**.
   * Added `None` primal/dual guards and NumPy 2.x scalar casting (`float(np.asarray(omega.value).item())`).
   * *Note on Reactance Bounds:* `mtd_config['x_facts_ratio'] = 0.5` is retained in `configs/config.py` because `stage_one` SDP feasibility/convergence on IEEE 14-bus (especially radial Bus 8) requires wider bounds; the PHIL controller caps physical IT7912P actuation separately via `--delta-cap 0.20` ($\pm 20\%$).
2. **NumPy 2.x & Python Bugs Fixed:**
   * `DDET-MTD/models/early_stopping.py`: `np.Inf` $\to$ `np.inf`.
   * `DDET-MTD/utils/class_se.py`: `tol = 1e-5,` (stray comma tuple bug) $\to$ `tol = 1e-5`.
   * `DDET-MTD/gen_data/gen_data.py`: replaced Windows backslash strings with `os.path.join`.
   * `scripts/evaluate_lstm_ae.py`: used `getattr(np, "trapezoid", np.trapz)` + portable paths.
3. **Dataset Generation Accelerated & Expanded (`DDET-MTD/gen_data/run_pipeline.py`):**
   * Fixed working-directory path issues and added multi-core `ProcessPoolExecutor` (~10x speedup, `~7 it/s` across 10 workers instead of `0.8s/step`).
4. **Driverless Portable LAN Stack & Unloaded Virtual RL Load (`scripts/it7912p_driver.py`):**
   * Targets actual instrument config (`192.168.29.167`, port `30000`) by default (overridable via `--ip`, `--port`, `IT7912P_IP`, `IT7912P_PORT`).
   * Uses **pure Python TCP `socket` first**, so moving to another laptop works **without installing NI-VISA**, with PyVISA `SOCKET` / `VXI-11` / `USBTMC` fallbacks.
   * Built-in `probe_impedance_scpi()` safely tests candidate `OUTP:IMP:*` / `SOUR:IMP:*` SCPI headers against `SYST:ERR?` before sending writes; `configure_3phase_ac()` defaults `loop_speed=None` to avoid spurious `SYST:LOOP` queue errors unless requested.
   * Built-in `compute_virtual_rl_load()` and `resolve_virtual_rl_load()` automatically engage Virtual 3-phase RL Load coupling (`--virtual-load auto`) if terminals are unloaded (`I_rms < 0.2 A`), while logging `hw_i_rms` / raw ADC columns transparently.

---

## 5. Step-by-Step Laptop Transfer & Lab Bring-Up Protocol

When transferring `Major Project` to a **new Windows laptop** for lab testing:

1. **Clone Repo (or Copy Folder) & Rebuild Virtual Environment:**
   *(Do NOT rely on a copied `DDET-MTD/venv` — Windows venv launchers hardcode absolute paths.)*
   Open PowerShell inside the project folder and run:
   ```powershell
   git clone https://github.com/kunalmttl/major-project.git
   cd major-project
   powershell -ExecutionPolicy Bypass -File ".\scripts\setup_laptop.ps1"
   ```
   This installs `requirements.txt` into a fresh `DDET-MTD\venv` and verifies offline solvers + mock PHIL probe.

2. **Connect Ethernet & Match Subnet (`192.168.29.x`):**
   * Plug an RJ-45 Ethernet cable from the new laptop directly to the **rear `LAN` port** on the IT7912P (leave the white `CAN` wire untouched).
   * Configure the laptop Ethernet adapter IPv4 manually:
     * **IP:** `192.168.29.10` | **Subnet Mask:** `255.255.255.0` | **Gateway:** `192.168.29.1`
     * *(Admin PowerShell shortcut: `netsh interface ip set address name="Ethernet" static 192.168.29.10 255.255.255.0 192.168.29.1`)*
   * Verify in browser: `http://192.168.29.167` opens the ITECH Web Server.

3. **Run One-Command Solo Lab Suite (`110 V`, `5 A`, Unloaded-Safe Auto Virtual Load):**
   Check visually that AC output leads are safely insulated/open (or connected to a verified load bank), `Remote Sense = Off`, and `Off mode = Open-Z`, then run:
   ```powershell
   powershell -ExecutionPolicy Bypass -File ".\scripts\run_lab_suite.ps1"
   ```
   This automatically executes:
   1. `scripts/it7912p_lan_probe.py` (output stays OFF; aborts safely if LAN/SCPI fails)
   2. `scripts/acquire_physical_telemetry.py --v-rms 110 --i-limit 5 --samples 30 --interval 0.5 --virtual-load auto` $\to$ `data/physical_it7912p_telemetry.csv`
   3. `scripts/phil_closed_loop.py --mode live --v-rms 110 --i-limit 5 --virtual-load auto --scenario all` $\to$ `data/phil_closed_loop_log.csv` + `figures/phil_closed_loop_demo.png`

---

## 6. Useful Verification & Benchmark Commands

All commands work cleanly from the project root (or inside `DDET-MTD/`):
```powershell
# Phase 2: BDD bypass mathematical verification
& ".\DDET-MTD\venv\Scripts\python.exe" ".\scripts\verify_bdd_bypass.py"

# Phase 3: LSTM-AE anomaly detection & ROC plot
& ".\DDET-MTD\venv\Scripts\python.exe" ".\scripts\evaluate_lstm_ae.py"

# Phase 4: Hardware / Mock DAQ & Virtual D-FACTS demo
& ".\DDET-MTD\venv\Scripts\python.exe" ".\scripts\it7900p_daq.py" --mock --samples 15

# Full End-to-End Closed-Loop PHIL (offline mock or live LAN)
& ".\DDET-MTD\venv\Scripts\python.exe" ".\scripts\phil_closed_loop.py" --mode mock --scenario all

# Full DDET-MTD Convergence Check (run inside DDET-MTD/)
Push-Location ".\DDET-MTD"; & ".\venv\Scripts\python.exe" "evaluate_convergence.py"; Pop-Location
```

---

## 7. Current Verified Metrics & Pending Physical Lab Milestones

* **Telemetry Dataset (`DDET-MTD/gen_data/case14/`):** `2,016` steps (`(2016, 68)` sensors, `(2016, 14)` states, `100.00%` AC-OPF convergence). Run `python DDET-MTD/gen_data/run_pipeline.py` (no `--steps`) anytime to expand to the full `35,136` steps (~45–60 min across 10 workers).
* **Calibrated `LSTM_AE` Checkpoint:** Original repo weights backed up at `DDET-MTD/saved_model/case14/checkpoint_rnn_xu2022_pretrained.pt`; active `checkpoint_rnn.pt` trained cleanly on current IEEE 14-bus profiles (`Train Loss: 0.00576`, `Valid Loss: 0.00945`; `evaluate_lstm_ae.py`: **TPR = 100.00%**, **FPR = 1.13%**, **AUC = 1.0000**, `eta_det = 1.953e-02`).
* **Closed-Loop PHIL Mock Verification (`scripts/phil_closed_loop.py --mode mock --scenario all`):**
  * Normal cycles (`t=5,6,9,10,11,14,15`): `0` switching overhead (`NORMAL (No MTD)`, `LSTM_AE = 0.009–0.015 <= 0.0195`).
  * Physical `-15%` Voltage Sag (`t=7,8`): MTD shifts $L$ (`500 -> 400 uH`), post-MTD BDD remains `< 62.89` (`48.35, 47.05`) $\rightarrow$ `DISMISSED (Benign) -> Reset L`.
  * Stealthy FDIA ($a = Hc$, `t=12,13`): Pre-MTD BDD blind (`46.17, 38.91 < 62.89`), LSTM-AE triggers (`25.789, 25.672 >> 0.0195`), IT7912P actuates `L` (`446 / 400 uH`), Post-MTD BDD spikes (`23759.52, 29348.10 >> 62.89`) $\rightarrow$ `CONFIRMED FDIA (ch=[58, 21, 34, 54])`.
  * Outputs: `data/phil_closed_loop_log.csv` and `figures/phil_closed_loop_demo.png`.
* **Pending Physical Lab Milestones (On Campus With `IT7912P-350-90`):**
  1. Run `powershell -ExecutionPolicy Bypass -File ".\scripts\run_lab_suite.ps1"` connected to `IT7912P-350-90` (`192.168.29.167:30000`) with safe solo defaults (`110 V`, `5 A`, `Remote Sense = Off`, `Off mode = Open-Z`) and verify SCPI impedance header acceptance + live unloaded Virtual RL Load telemetry.
  2. Capture & archive the live `data/physical_it7912p_telemetry.csv`, `data/phil_closed_loop_log.csv`, `figures/phil_closed_loop_demo.png`, plus Web UI (`http://192.168.29.167`) / front-panel photos for Normal operation, Benign `-15%` physical voltage sag dismissal, and Stealthy FDIA confirmation.
  3. Optional follow-up (if lab staff assists with a wired 3-phase load bank later): re-run with `--virtual-load never` and appropriate `--i-limit` to measure live $\Delta I / \Delta P / \Delta Q$ directly on physical load hardware, or wire `Digital IO-6` + `IT-E177` `V_M/I_M` to an oscilloscope.
