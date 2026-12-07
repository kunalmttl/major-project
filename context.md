# DDET-MTD Master Project Context & Operational Guide

> **Notice to Future AI Agents & Team Members:**  
> This file is the **single source of truth** for the entire capstone project. Read this file first upon opening the workspace to immediately load the project's complete technical formulation, verified live laboratory hardware results, SCPI firmware discoveries, solved engineering bugs, AI/repo pitfalls, laptop migration steps, and key file locations.

**Last Updated:** 2026-12-07  
**Project Status:** **COMPLETE** — Simulation benchmark, Open-Source SDP patch, Retrained 100%-TPR LSTM-AE, Real Hardware **`ITECH IT7912P-350-90`** Live Lab PHIL Validation (`06 Dec 2026`, `cb99948`), and [DDET_MTD_Complete_Project_Handbook.pdf](file:///d:/Major%20Project/DDET_MTD_Complete_Project_Handbook.pdf) all completed and verified.

---

## 1. Project Identity & Academic Metadata

* **Project Title:** Physics-Informed Machine Learning and Event-Triggered Moving Target Defense Against False Data Injection Attacks in Smart Grid State Estimation *(A Hybrid DDET-MTD Framework)*
* **Course / Program:** B.Tech Capstone Project — Department of Electrical Engineering, Punjab Engineering College (PEC), Chandigarh (Academic Year 2026–2027)
* **Team Members:** Kunal Mittal (23104052), Lakshaya Sharma, Dushyant Singh Taggar, Priyanshu Soni
* **Faculty Supervisor:** Dr. Ajay Kumar (Department of Electrical Engineering, PEC Chandigarh)
* **GitHub Repository:** `https://github.com/kunalmttl/major-project.git` (branch `main`)
* **Milestone Progression:**
  * **Half 1 (Mid-Term Defense — COMPLETED):** Phase 1 AC-OPF 500-step check, Phase 2 first-principles BDD bypass proof (`0%`), Phase 3 reference PyTorch LSTM-AE check (`93.55% TPR`, `0.8281 AUC`), Phase 4 offline/mock DAQ prototype (`192.168.0.100`), presentation slides (`DDET-MTD_MidTerm_Presentation.pptx`) and Mid-Term terminal screenshots (`figures/terminal_screenshots/`).
  * **Half 2 (Final Completion + Live Lab — COMPLETED):** Fixed `MOSEK` license crash (`MOSEK -> CLARABEL -> SCS`), accelerated parallel `2,016`-step IEEE 14-bus dataset generation, retrained LSTM-AE to **`100.00% TPR / 1.13% FPR / 1.0000 AUC`**, audited physical `IT7912P-350-90` lab hardware, engineered solo-lab unloaded Virtual RL Load coupling, cracked firmware `:LEV` SCPI syntax, executed **live 3-stage Power Hardware-in-the-Loop (PHIL) validation** on the real `IT7912P-350-90`, and compiled the 11-page team study guide [DDET_MTD_Complete_Project_Handbook.pdf](file:///d:/Major%20Project/DDET_MTD_Complete_Project_Handbook.pdf).

---

## 2. Core Technical Formulation (DDET-MTD Architecture)

### 2.1 Threat Model: Stealthy False Data Injection Attack (FDIA)
* **Measurement Model:** $\mathbf{z} = \mathbf{H}\mathbf{x} + \mathbf{e}$, where $\mathbf{e} \sim \mathcal{N}(\mathbf{0}, \mathbf{R})$, $\mathbf{z} \in \mathbb{R}^m$, $\mathbf{x} \in \mathbb{R}^n$:
  * **IEEE 14-Bus `HALF_RTU` Grid:** $m = 68 = 20\,P_f + 14\,P_i + 20\,Q_f + 14\,Q_i$, full AC states $n = 2(14 - 1) = 26$, DC branch-flow sub-model $m_{pf} = 20,\; n_{dc} = 13$.
* **WLS State Estimate:** $\hat{\mathbf{x}} = (\mathbf{H}^T \mathbf{R}^{-1} \mathbf{H})^{-1} \mathbf{H}^T \mathbf{R}^{-1} \mathbf{z}$.
* **Classical Bad Data Detection (BDD):** Evaluates residual $\mathbf{r} = \mathbf{z} - \mathbf{H}\hat{\mathbf{x}} = \mathbf{S}\mathbf{z}$, where $\mathbf{S} = \mathbf{I} - \mathbf{H}(\mathbf{H}^T \mathbf{R}^{-1} \mathbf{H})^{-1}\mathbf{H}^T \mathbf{R}^{-1}$:
  $$J(\mathbf{x}) = \mathbf{r}^T \mathbf{R}^{-1} \mathbf{r} \gtrless \tau = \chi^2_{1-\alpha,\, k}$$
  * DC active-flow threshold (`scripts/verify_bdd_bypass.py`): $k = 20 - 13 = 7,\; \alpha = 0.02 \implies \tau_{pf} = \chi^2_{0.98}(7) = \mathbf{16.6224}$.
  * Full `HALF_RTU` AC-SE threshold (`DDET-MTD/utils/class_se.py`): $k = 68 - 26 = 42,\; \alpha = 0.02 \implies \tau_{\text{full}} = \chi^2_{0.98}(42) = \mathbf{62.8918}$.
* **Stealth Condition:** Injecting $\mathbf{a} = \mathbf{H}\mathbf{c}$ (DC) or $\mathbf{a} = h(\mathbf{x} + \mathbf{c}) - h(\mathbf{x})$ (AC) satisfies $\mathbf{S}\mathbf{H} \equiv \mathbf{0} \implies \mathbf{r}_a = \mathbf{S}(\mathbf{z} + \mathbf{H}\mathbf{c}) = \mathbf{r}$, yielding **0.0% additional BDD detection**.

### 2.2 Closed-Loop Co-Design Pipeline
$$\text{DAQ (IT7912P + IEEE-14)} \xrightarrow{\mathbf{Z}_t} \text{Stage 1: LSTM-AE} \xrightarrow{A(t) > \eta_{\text{det}}} \text{Recovery } (\hat{\mathbf{c}}) \xrightarrow{\text{CVXPY SDP}} \text{Stage 2: MTD } (b^*) \xrightarrow{\text{SCPI } \Delta L} \text{Verify } J_{\text{post}} \gtrless \tau$$

1. **Stage 1 — PyTorch `LSTM_AE` (`DDET-MTD/models/model.py`):**
   * Unsupervised 3-layer progressive LSTM autoencoder: `Encoder: 68 -> 48 -> 29 -> 10`, `Decoder: 10 -> 29 -> 48 -> 68`, lookback $T = 6$ steps (30 min @ 5-min intervals), Min-Max `[0, 1]` scaled strictly on clean attack-free telemetry.
   * Flags anomaly when MSE reconstruction error $A(t) > \eta_{\text{det}} = \mathbf{1.9532 \times 10^{-2}}$ (calibrated 92nd percentile on validation data); per-channel residuals $e_j(t) = |z_{t,j} - \hat{z}_{t,j}|$ localize compromised channels ($\Omega_{\text{attack}}$).
   * Normal time steps never trigger Stage 2 (zero unnecessary hardware switching).
2. **Bridge — Physics-Constrained Attack Recovery (`DDET-MTD/models/evaluation.py:recover()`):**
   * Backpropagates through the frozen `LSTM_AE` constrained by differentiable AC power-flow equations (`cartesian_state_to_measurement`) to estimate state shift $\hat{\mathbf{c}}$ within uncertainty ball $\|\mathbf{c} - \hat{\mathbf{c}}\|_2 \le \varrho$ ($\varrho = 0.03$).
3. **Stage 2 — Bilevel Convex MTD Optimization (`DDET-MTD/optim/optimization.py`):**
   * **Stage One (Effectiveness):** Iterative linearized SDP (via S-procedure duality) maximizing worst-case post-MTD residual $\omega$ over uncertainty ball $\varrho$ within branch susceptance bounds (`x_facts_ratio = 0.5` in `DDET-MTD/configs/config.py` so radial Bus 8 stays feasible).
   * **Stage Two (Hiddenness):** Minimizes $\|(b - b_{\text{ori}})^T H_{\text{hid}}^T\|_2^2$ subject to exposure $\ge \tau_{pf}$, protecting against Parameter-Confirming-First (PCF) attackers.
   * **Pilot Hardware Actuation Cap:** The closed-loop controller applies a conservative `--delta-cap 0.20` ($\pm 20\%$, i.e., $400\text{–}600\ \mu\text{H}$ around $L_0 = 500\ \mu\text{H}$, $R_0 = 50\ \text{m}\Omega$) on the physical `IT7912P-350-90` line.
4. **Physical Verification Verdict:**
   * If $J_{\text{post}} > \tau_{\text{full}}$ ($62.8918$): **Attack CONFIRMED** & localized (`CONFIRMED FDIA`).
   * If $J_{\text{post}} \le \tau_{\text{full}}$: **False Alarm DISMISSED** (benign physical transient/voltage sag) and inductance immediately returns to nominal (`DISMISSED (Benign) -> Reset L`).

---

## 3. Verified Laboratory Hardware (`ITECH IT7912P-350-90`) & Locked SCPI Reference

Verified live on the PEC Electrical Engineering lab unit (`06 Dec 2026`), lab photographs (`WhatsApp Unknown 2026-12-03 at 5.19.38 PM/`), and [`IT7900P User Manual-EN.pdf`](file:///d:/Major%20Project/IT7900P%20User%20Manual-EN.pdf):

### 3.1 Exact Hardware Identity & Ratings
* **Instrument Model:** **ITECH `IT7912P-350-90`** Regenerative Grid Simulator (3U rack unit)
* **Live `*IDN?` String:** `ITECH Electronics,IT7912P-350-90,805127023817140001,001.006.075,2.26.1,32.R`
* **Serial / Firmware / MAC:** S/N `805127023817140001` | Firmware `001.006.075` | Special `.OPENCAN_SPECIAL` | MAC `8C:C8:F4:44:35:AB`
* **3-Phase AC Voltage Source Ratings:** $0\text{–}350\text{ V}_{LN}$ ($0\text{–}606\text{ V}_{LL}$), **$0\text{–}30\text{ A}_{rms}$/phase** 3-phase ($90\text{ A}_{rms}$ 1-phase only), **$4\text{ kVA}$/phase / $12\text{ kVA}$ total**, 4-quadrant bidirectional regenerative, $2\text{ ms}$ programming response.
* **Virtual D-FACTS (`Programmable Output Impedance`, Manual Sec. 5.10 p. 58 & Sec. 8.1 p. 121):**
  * 3-phase range: **$R = 0\text{–}1000\text{ m}\Omega$**, **$L = 0\text{–}1000\ \mu\text{H}$**.

### 3.2 Locked Firmware `001.006.075` SCPI Commands (Critical Discovery)
* **Why This Matters:** The 245-page User Manual omits SCPI impedance headers. Firmware `001.006.075` **rejects** guessed headers `OUTP:IMP:RES` and `OUTP:IMP:IND`, requiring the `:LEV` (level) node from the IT7900 Programming Guide:
  * **Impedance Enable:** `OUTP:IMP` (returns `0`/`1`, accepts `ON`/`OFF`)
  * **Virtual Resistance (Ohms):** `OUTP:IMP:RES:LEV` (e.g., `OUTP:IMP:RES:LEV 0.050000` for $50\text{ m}\Omega$)
  * **Virtual Inductance (Henrys):** `OUTP:IMP:IND:LEV` (e.g., `OUTP:IMP:IND:LEV 0.000500000` for $500\ \mu\text{H}$)
  * **Phase Suffix:** `None` (scalar form works directly in balanced 3-phase mode)
* **Voltage Command:** `VOLT <v_ln>` (automatic fallback to `VOLT:AC` built into `IT7912PController`).
* **Telemetry Queries:** `MEAS:VOLT?`, `MEAS:CURR?`, `MEAS:POW?`, `MEAS:POW:REAC?`, `MEAS:FREQ?`.
* **Safe Disconnect:** `IT7912PController.close()` automatically sends `OUTP OFF` and `SYST:LOC` (restoring the front touchscreen/rotary knob).

### 3.3 Rear Panel Interfaces & Solo-Lab Unloaded Safety Mode
* **`LAN` (RJ45) — FREE (Primary Interface):** Manual IP **`192.168.29.167`**, Mask `255.255.255.0`, Gateway `192.168.29.1`, Raw TCP Socket Port **`30000`**, Web UI `http://192.168.29.167` (Port `80`). Laptop uses static IP **`192.168.29.10`**.
* **`CAN H / L` — OCCUPIED (DO NOT UNPLUG OR ALTER):** Connected with white twisted-pair wire + $120\ \Omega$ resistor (`.OPENCAN_SPECIAL`).
* **`IT-E177` (Slot 4 RS-232 + Analog Card) — INSTALLED:** Exposes $0\text{–}10\text{ V}$ analog `V_M/I_M` and `IN1..3` (free for optional oscilloscope use).
* **`Digital-IO` (Pins 1–7) & `USB` — FREE:** `USB` is currently `Device / VCP`; switch `VCP -> TMC` only if using PyVISA USBTMC instead of LAN.
* **No Internal Dummy Load (`--virtual-load auto`):** Confirmed across all 245 pages of the manual that `Volt Source` mode has **no built-in load bank**. When solo testing safely with open/unloaded output terminals (`110 V_LN`, `5 A` limit, `Remote Sense = Off`, `Off mode = Open-Z`), real IT7912P ADC voltage (`V_rms`), `freq_hz`, `-15%` physical voltage sags (`110 -> 93.5 V`), and hardware SCPI impedance `R/L` actuation still run live on the machine, while `compute_virtual_rl_load()` automatically couples those real hardware voltage/frequency/impedance measurements into a balanced $Z_{\text{load}} = 18.0 + j6.0\ \Omega/\text{phase}$ model (`hw_i_rms = 0.0` logged distinctly).

---

## 4. Verified Results Archive (Simulation & Live Lab Proof)

### 4.1 Offline Simulation Benchmarks (Verified on `2,016`-Step Dataset)
* **Telemetry Dataset (`DDET-MTD/gen_data/case14/`):** `2,016` steps (7 days @ 5-min intervals), `(2016, 68)` measurements `z_noise_summary.npy`, `(2016, 14)` states `v_est_summary.npy`, **`100.00%` AC-OPF convergence** across 10 CPU workers (`ProcessPoolExecutor`). *(Note: `verify_bdd_bypass.py` & `evaluate_lstm_ae.py` use stochastic Monte Carlo / slice draws, so minor digit variations occur across re-runs).*
* **Phase 2 Mathematical Proof (`scripts/verify_bdd_bypass.py`):**
  * Jacobian $\mathbf{H}$ shape `(20, 13)`, $\|\mathbf{S}\mathbf{H}\|_F = \mathbf{7.37 \times 10^{-13} \text{ to } 1.27 \times 10^{-12}} \approx 0$.
  * Attack residual deviation $\|\mathbf{r}_a - \mathbf{r}\|_2 \sim 2.5 \times 10^{-14}$; **0 / 100 (`0.0%`) stealth FDIA detections** above `2.0%` baseline FPR.
* **Phase 3 Retrained Watchdog (`scripts/evaluate_lstm_ae.py` using `checkpoint_rnn.pt`):**
  * Original upstream weights archived safely as `DDET-MTD/saved_model/case14/checkpoint_rnn_xu2022_pretrained.pt`.
  * Active `checkpoint_rnn.pt` trained on current IEEE-14 profiles (`Train Loss = 0.00576`, `Valid Loss = 0.00945`; validation MSE mean `9.1597e-03`, 92nd-pct threshold $\eta_{\text{det}} = \mathbf{1.9532 \times 10^{-2}}$):
  * **Stealth FDIA TPR = `100.00%`**, **FPR = `1.13%`**, **ROC AUC = `1.0000`**, localized top suspicious sensors `[58, 21, 34, 54, 56, 23]`.

### 4.2 Live Lab Hardware Run Results (`IT7912P-350-90`, 06 Dec 2026, Commit `cb99948`)
Executed via single-command `powershell -ExecutionPolicy Bypass -File ".\scripts\run_lab_suite.ps1"` against live instrument `192.168.29.167:30000` with zero firmware errors (`['0,"No error"']`):

* **Stage 2 — 30-Sample Physical DAQ (`data/physical_it7912p_telemetry.csv`):**
  * Hardware ADC: `V_rms = 109.9835–109.9993 V` (mean `109.9980 V`), `Freq = 49.9970–49.9974 Hz`, `i_rms (hw) = 0.0 A`.
  * Coupled Virtual RL Load (`18 + j6 Ohm/phase`):
    * At $L = 500\ \mu\text{H}$ ($n=21$ samples): mean `I = 5.7677 A`, `P = 1796.41 W`, `Q = 598.80 var`.
    * At $L = 600\ \mu\text{H}$ ($n=9$ samples): mean `I = 5.7647 A`, `P = 1794.51 W`, `Q = 598.17 var` (restored cleanly to `500 uH`).
* **Stage 3 — 16-Cycle Closed-Loop Live PHIL (`data/phil_closed_loop_log.csv` & `figures/phil_closed_loop_demo.png`):**
  * **Warmup (`t = 0..4`):** `110.00 V`, `5.77 A`, `L = 500 uH`, `BDD = 31.47–52.09` (`WARMUP`).
  * **Normal (`t = 5, 6, 9, 10, 11, 14, 15`):** `110.00–110.01 V`, `L = 500 uH`, `LSTM-AE = 0.0096–0.0152 <= 0.01953` $\implies$ `NORMAL (No MTD)` (zero switching wear!). *(Note `t=6`: `BDD_pre = 64.41 > 62.8918` purely from natural 2% $\chi^2$ noise tail, yet LSTM-AE remained calm at `0.0102 <= 0.01953`, preventing false actuation.)*
  * **Physical `-15%` Voltage Sag (`t = 7, 8`):** Hardware physically stepped to `93.50 V` (`I_v = 4.91 / 4.90 A`); MTD perturbed `L` to `400.00 uH` (`t=7`) and `600.00 uH` (`t=8`); post-MTD BDD stayed below $\tau = 62.8918$ (`38.39` and `49.45`) $\implies$ **`DISMISSED (Benign) -> Reset L`**.
  * **Stealthy FDIA (`t = 12, 13`, $a = Hc$):** Pre-MTD BDD blind (`32.39` and `47.76 < 62.8918`); LSTM-AE spiked `~1,315x` above threshold (`25.7474` and `25.6788`); IT7912P actuated `L = 471.96 uH` (`t=12`) and `536.71 uH` (`t=13`); Post-MTD BDD exploded to **`29,516.30`** and **`38,371.45`** $\implies$ **`CONFIRMED FDIA (ch=[58, 21, 34, 54])`**.

---

## 5. Repository Structure & Critical Engineering Fixes

### 5.1 Repository Map
```text
Major Project/
├── context.md                          # THIS MASTER CONTEXT FILE (Single Source of Truth)
├── project_state.md                    # Milestone & command quick-reference tracker
├── DDET_MTD_Complete_Project_Handbook.pdf # 11-page full team study handbook (theory + hardware + live results)
├── IT7900P User Manual-EN.pdf          # Official 245-page ITECH manual
├── Project_Synopsis_DDET-MTD.pdf       # Formal project synopsis PDF
├── requirements.txt                    # Portable Python dependencies for fresh Windows clones
├── DDET-MTD/                           # Core Xu et al. (IEEE TSG 2022) codebase (patched)
│   ├── .gitignore                      # Includes `!gen_data/case14/*.npy` for clean git clones
│   ├── configs/config.py               # sys_config, mtd_config (+ CLARABEL priority, auto-mkdir)
│   ├── configs/nn_setting.py           # LSTM-AE architecture & recovery hyperparameters
│   ├── configs/config_mea_idx.py       # 68-channel HALF_RTU sensor map
│   ├── gen_data/run_pipeline.py        # Parallel ProcessPoolExecutor AC-OPF pipeline (2,016 steps)
│   ├── gen_data/case14/*.npy           # 8 tracked numpy dataset files (load, pv, noise, v_est, z_noise, success)
│   ├── models/model.py                 # PyTorch LSTM_AE (68->48->29->10->29->48->68)
│   ├── models/early_stopping.py        # Patched NumPy 2.x np.inf compatibility
│   ├── models/evaluation.py            # Anomaly scoring + recover() attack estimator
│   ├── optim/optimization.py           # Patched multi-solver SDP (MOSEK -> CLARABEL -> SCS)
│   ├── utils/class_se.py               # AC/DC SE, Jacobian, BDD, H_hid (fixed tol=1e-5 tuple bug)
│   └── saved_model/case14/             # checkpoint_rnn.pt (retrained) + checkpoint_rnn_xu2022_pretrained.pt
├── scripts/
│   ├── it7912p_driver.py               # Driverless TCP 30000 + VISA + SCPI :LEV prober + compute_virtual_rl_load()
│   ├── it7912p_lan_probe.py            # Safe non-energizing LAN & SCPI probe (OUTP stays OFF)
│   ├── acquire_physical_telemetry.py   # Live/mock 30-sample DAQ + L-step CSV logger
│   ├── phil_closed_loop.py             # Closed-loop PHIL controller (--mode mock|live --virtual-load)
│   ├── verify_bdd_bypass.py            # Phase 2 ||SH||_F ~ 0 & 0% BDD proof
│   ├── evaluate_lstm_ae.py             # Phase 3 ROC/TPR/FPR/localization benchmark
│   ├── setup_laptop.ps1                # Fresh Windows laptop venv builder + offline checks
│   └── run_lab_suite.ps1               # 1-command 3-stage runner (Probe -> DAQ -> Closed-Loop PHIL)
├── data/
│   ├── physical_it7912p_telemetry.csv  # Archived live 30-sample IT7912P DAQ CSV (06 Dec 2026)
│   └── phil_closed_loop_log.csv        # Archived live 16-cycle closed-loop PHIL trace (06 Dec 2026)
├── figures/
│   ├── bdd_bypass_proof.png            # Phase 2 proof figure
│   ├── lstm_ae_detection.png           # Phase 3 100%-TPR / 1.000-AUC figure
│   ├── phil_closed_loop_demo.png       # Live 06 Dec 2026 3-panel closed-loop PHIL verification plot
│   ├── telemetry_profile_24h.png       # Phase 1 72-hour load + solar cloud drop plot
│   └── terminal_screenshots/           # Mid-Term captured terminal PNGs (terminal_phase1..4.png)
├── WSYCUHK_FDIA/                       # Multi-label CNN/GBDT reference repo (Wang et al.)
└── power_system_operation/             # PyPower / CVXPY power grid operation utilities
```

### 5.2 Key Engineering Fixes & Cross-Machine Portability Patches
1. **Open-Source SDP Cascade (`DDET-MTD/optim/optimization.py`):** Replaced commercial `MOSEK`-only solver calls with `solve_sdp_problem()` cascading `MOSEK -> CLARABEL -> SCS`, plus `None` primal/dual checks and NumPy 2.x scalar conversions.
2. **Python 3.14 & NumPy 2.x Fixes:**
   * `scripts/phil_closed_loop.py`: Escaped `20%` -> `20%%` in `argparse` help text so Python 3.14 (lab laptop) runs without `ValueError`.
   * `DDET-MTD/models/early_stopping.py`: `np.Inf` -> `np.inf`.
   * `DDET-MTD/utils/class_se.py`: Removed stray comma in `tol = 1e-5,`.
   * `scripts/evaluate_lstm_ae.py`: `getattr(np, "trapezoid", np.trapz)`.
3. **Clean-Clone `.npy` Support (`DDET-MTD/.gitignore`):** Added `!gen_data/case14/*.npy` (commit `949cb39`) so `git clone` automatically includes all 8 dataset files.
4. **Driverless LAN Stack & Firmware `:LEV` Probe (`scripts/it7912p_driver.py`):** Uses raw Python sockets (`192.168.29.167:30000`) first so zero NI-VISA setup is needed on new laptops; probes `OUTP:IMP:RES:LEV` / `OUTP:IMP:IND:LEV` first and caches `_imp_probe_attempted` so loops stay error-free.

---

## 6. Critical Rules & Pitfalls for Future AI Agents

1. **DO NOT overwrite live lab artifacts with mock runs:** Running `phil_closed_loop.py --mode mock`, `verify_bdd_bypass.py`, or `evaluate_lstm_ae.py` overwrites files in `data/` and `figures/`. Always restore (`git checkout -- data/ figures/`) afterward if you only ran offline tests, so the archived `06 Dec 2026` live hardware data (`cb99948`) stays intact in git!
2. **DO NOT alter presentation/binary assets unprompted:** Leave `.pptx`, `.docx`, and `WhatsApp Unknown 2026-12-03 at 5.19.38 PM/` media files untouched unless specifically asked.
3. **DO NOT hardcode `OUTP:IMP:RES` or `OUTP:IMP:IND`:** Always go through `IT7912PController` (`OUTP:IMP`, `OUTP:IMP:RES:LEV`, `OUTP:IMP:IND:LEV`).
4. **DO NOT copy `DDET-MTD/venv/` across Windows laptops:** Always clone/pull and run `powershell -ExecutionPolicy Bypass -File ".\scripts\setup_laptop.ps1"`.
5. **Hardware Safety Non-Negotiables:** Never unplug `CAN H/L`; keep `Remote Sense = Off`, `Off mode = Open-Z`, solo caps `110 V_LN / 5 A`, `--virtual-load auto`, and always exit via `close()` (`OUTP OFF` + `SYST:LOC`).

---

## 7. Quick Reproduction Commands (Windows PowerShell)

```powershell
# 1. Fresh Windows laptop setup (installs DDET-MTD\venv + runs offline & mock smoke test)
git clone https://github.com/kunalmttl/major-project.git
cd major-project
powershell -ExecutionPolicy Bypass -File ".\scripts\setup_laptop.ps1"

# 2. Offline mathematical & AI benchmarks (remember to `git checkout -- figures/` after if preserving live plots)
& ".\DDET-MTD\venv\Scripts\python.exe" ".\scripts\verify_bdd_bypass.py"
& ".\DDET-MTD\venv\Scripts\python.exe" ".\scripts\evaluate_lstm_ae.py"
powershell -ExecutionPolicy Bypass -File ".\scripts\run_lab_suite.ps1" -Mock

# 3. Full DDET-MTD convergence evaluation (from inside DDET-MTD/)
Push-Location ".\DDET-MTD"; & ".\venv\Scripts\python.exe" "evaluate_convergence.py"; Pop-Location

# 4. Live lab run (Ethernet laptop IP = 192.168.29.10 -> IT7912P = 192.168.29.167:30000)
powershell -ExecutionPolicy Bypass -File ".\scripts\run_lab_suite.ps1"
```

### Optional Future Extensions (Not Required for Current Capstone Completion)
* Re-run with a staff-supervised physical 3-phase load bank using `--virtual-load never` and appropriate `--i-limit` to record physical $\Delta I / \Delta P / \Delta Q$.
* Wire an oscilloscope to `Digital IO-6` (`Trigger1`) and `IT-E177` (`V_M/I_M`) for microsecond-scale waveform captures.
* Expand `DDET-MTD/gen_data/run_pipeline.py` (no `--steps`) to full 1-year `35,136` steps (~45–60 min across 10 workers).
