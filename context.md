# DDET-MTD Master Project Context & Operational Guide

> **Notice to Future AI Agents & Team Members:**  
> This file is the **single source of truth** for the entire capstone project. Read this file first upon opening the workspace to immediately load the project's complete technical formulation, verified live laboratory hardware results, SCPI firmware discoveries, controlled model benchmarks, solved engineering bugs, known caveats/pitfalls, laptop migration steps, and key file locations.

**Last Updated:** 2026-12-07  
**Project Status:** **COMPLETE** — Simulation benchmark, Open-Source SDP patch, Retrained LSTM-AE (`1.000` large / `81.45%` small-attack TPR), Real Hardware **`ITECH IT7912P-350-90`** Live Lab PHIL Validation (`06 Dec 2026`, `cb99948`), [DDET_MTD_Complete_Project_Handbook.pdf](file:///d:/Major%20Project/DDET_MTD_Complete_Project_Handbook.pdf), and post-lab code/report verification audit all completed.

---

## 1. Project Identity & Academic Metadata

* **Project Title:** Physics-Informed Machine Learning and Event-Triggered Moving Target Defence Against False Data Injection Attacks in Smart Grid State Estimation *(A Hybrid DDET-MTD Framework)*
* **Course / Program:** B.Tech Capstone Project — Department of Electrical Engineering, Punjab Engineering College (PEC), Chandigarh (Academic Year 2026–2027)
* **Group & Team Members (`Group No. 20`):**
  * **Kunal Mittal** (`23104066`) *(Note: legacy Mid-Term script `scripts/build_presentation.py` used `23104052` / `EE Group 7`; `GROUP_20.pptx` and the Final Project Report use `Group 20` + these 4 roll numbers — always confirm official PEC roll list if regenerating title slides.)*
  * **Lakshaya Sharma** (`23104059`)
  * **Dushyant Singh Taggar** (`23104077`)
  * **Priyanshu Soni** (`23104098`)
* **Faculty Supervisor:** Dr. Ajay Kumar (Department of Electrical Engineering, PEC Chandigarh)
* **GitHub Repository:** `https://github.com/kunalmttl/major-project.git` (branch `main`)
* **Verified Timeline (Document Metadata + Git History):**
  * **Planning / Proposal (`Research on Physics-ML Hybrid Defense Against Smar.docx` & `Project_Synopsis_DDET-MTD.pdf`):** Conceptual design initially envisioned a 2-layer `64->32` LSTM, 12-step window, `Gurobi`, `±20%` bounds, and 99th-pct threshold before switching to the concrete open-source `xuwkk/DDET-MTD` architecture (`Xu et al., 2022`).
  * **Half 1 / Mid-Term Review (`2026-09-16` to `2026-09-22`):** `DDET_MTD_MidTerm_Presentation.pptx` (`2026-09-16/17`), `Mid-Term Project Presentation Guidelines.docx` (`2026-09-17`), `Major Project Template.pptx` (`2026-09-22` rev 4). Verified Phase 1–2 simulation proofs, initial Phase 3 evaluation (`xu2022` pretrained weights on 500 steps), and offline Phase 4 DAQ mock (`192.168.0.100`).
  * **Half 2 / Final Development & Live Lab (`2026-12-05` to `2026-12-07`):** First repo commit `2faa233` (`2026-12-05`, open-source `CLARABEL` patch, parallel `2,016`-step IEEE-14 dataset, retrained `checkpoint_rnn.pt`, driverless `IT7912P` TCP stack & Virtual RL Load). Live lab Run 1 (`206f80e`, `2026-12-06` before `:LEV` fix), `:LEV` SCPI patch (`af20242`), and verified Run 2 (`cb99948`, `2026-12-06` zero SCPI errors).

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
* **Indexing & Angle Polarity Warning (Verified on `v_est_summary.npy`):**
  * Mean bus voltage phase angles in `v_est_summary.npy` are **negative** (lagging Slack Bus 1): Bus 2 = **`−0.0719 rad`**, Bus 3 = **`−0.1750 rad`**, Bus 4 = **`−0.1536 rad`**, Bus 5 = **`−0.1269 rad`**.
  * In `scripts/verify_bdd_bypass.py`, `c` has size `13` (slack Bus 1 excluded), so `target_indices = [1, 2, 3]` inject onto **Buses 3, 4, and 5** (even though comments say `2, 3, 4`).
  * In `scripts/evaluate_lstm_ae.py`, `c_vec` has size `14` (slack included at index `0`), so `c_vec[[1, 2, 3]]` inject onto **Buses 2, 3, and 4**.

### 2.2 Closed-Loop Co-Design Pipeline
$$\text{DAQ (IT7912P + IEEE-14)} \xrightarrow{\mathbf{Z}_t} \text{Stage 1: LSTM-AE} \xrightarrow{A(t) > \eta_{\text{det}}} \text{Recovery } (\hat{\mathbf{c}}) \xrightarrow{\text{CVXPY SDP}} \text{Stage 2: MTD } (b^*) \xrightarrow{\text{SCPI } \Delta L} \text{Verify } J_{\text{post}} \gtrless \tau$$

1. **Stage 1 — PyTorch `LSTM_AE` (`DDET-MTD/models/model.py`):**
   * Unsupervised 3-layer progressive LSTM autoencoder: `Encoder: 68 -> 48 -> 29 -> 10`, `Decoder: 10 -> 29 -> 48 -> 68`, lookback $T = 6$ steps (30 min @ 5-min intervals), Min-Max `[0, 1]` scaled strictly on clean training data (`scaler()` fits on first 60% = `1,209` steps).
   * Anomaly score is window MSE: $A(t) = \text{MSE}(\mathbf{Z}_t, \hat{\mathbf{Z}}_t) > \eta_{\text{det}} = \mathbf{0.019532}$ (`1.953199e-02`, calibrated 92nd percentile on clean validation data matching `models/evaluation.py:quantile_idx = 6`).
   * Per-channel absolute errors $e_j(t) = |z_{t,j} - \hat{z}_{t,j}|$ localize compromised channels ($\Omega_{\text{attack}}$).
2. **Bridge — Physics-Constrained Attack Recovery (`DDET-MTD/models/evaluation.py:recover()`):**
   * Backpropagates through the frozen `LSTM_AE` constrained by differentiable AC power-flow equations (`cartesian_state_to_measurement`) to estimate clean state `v_rec` and attack shift $\hat{\mathbf{c}}$ within uncertainty ball $\|\mathbf{c} - \hat{\mathbf{c}}\|_2 \le \varrho$ ($\varrho = 0.03$).
3. **Stage 2 — Bilevel Convex MTD Optimization (`DDET-MTD/optim/optimization.py`):**
   * **Stage One (Effectiveness):** Iterative linearized SDP (via S-procedure duality) maximizing worst-case post-MTD residual $\omega$ over $\varrho$ within branch susceptance bounds (`x_facts_ratio = 0.5` in `configs/config.py`).
   * **Stage Two (Hiddenness):** Minimizes $\|(b - b_{\text{ori}})^T H_{\text{hid}}^T\|_2^2$ subject to effectiveness $\ge \tau_{pf}$, protecting against Parameter-Confirming-First (PCF) attackers.
   * **Runtime Overrides in Live PHIL (`scripts/phil_closed_loop.py`):** For real-time execution speed, `phil_closed_loop.py` caps `mtd_multiruns = 2` (vs. `15` in `config.py`), `mtd_max_ite = 25` (vs. `100`), and `recover_max_steps = 250` (vs. `1000`). Pilot Branch `1–2` hardware inductance is clipped to `--delta-cap 0.20` ($\pm 20\%$, i.e., `400–600 uH` around `500 uH`). *(Note line 266: if `abs(capped_ratio) < 0.05`, the script forces `+20%` regardless of sign; neither FDIA cycle in Run 2 triggered that fallback.)*
4. **Physical Verification Verdict:**
   * If $J_{\text{post}} > \tau_{\text{full}}$ (`62.8918`): **Attack CONFIRMED** (`CONFIRMED FDIA`) and the compromised measurement in `window_buf[-1]` is replaced with recovered `z_rec_row`.
   * If $J_{\text{post}} \le \tau_{\text{full}}$: **False Alarm DISMISSED** (`DISMISSED (Benign) -> Reset L`) and inductance returns immediately to nominal `500 uH`.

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
* **Exact Working Headers (IT7900 Programming Guide `:LEV` Node):** Firmware `001.006.075` **rejects** guessed headers `OUTP:IMP:RES` / `OUTP:IMP:IND` (which caused errors in Run 1 / `206f80e`). It requires:
  * **Impedance Enable:** `OUTP:IMP` (query returns `'0'`/`'1'`, accepts `ON`/`OFF`)
  * **Virtual Resistance (Ohms):** `OUTP:IMP:RES:LEV` (e.g., `OUTP:IMP:RES:LEV 0.050000` for $50\text{ m}\Omega$)
  * **Virtual Inductance (Henrys):** `OUTP:IMP:IND:LEV` (e.g., `OUTP:IMP:IND:LEV 0.000500000` for $500\ \mu\text{H}$)
  * **Phase Suffix:** `None` (scalar syntax works directly in balanced 3-phase mode)
* **Voltage / Protection Commands:** `SYST:REM`, `SYST:FUNC THREE`, `FUNC AC`, `FREQ 50.00`, `VOLT <v_ln>` (automatic `VOLT:AC` fallback), `CURR:PROT:RMS <i_lim>`.
* **Telemetry Queries:** `MEAS:VOLT?`, `MEAS:CURR?`, `MEAS:POW?`, `MEAS:POW:REAC?`, `MEAS:FREQ?`.
* **Safe Disconnect:** `IT7912PController.close()` automatically sends `OUTP OFF` and `SYST:LOC`.
* **Known Read-Back Caveat:** `probe_impedance_scpi()` confirms `OUTP:IMP:IND:LEV?` query support initially, and `set_virtual_dfacts_impedance()` checks `SYST:ERR?` (`'0,"No error"'`) after every write, **but** does not query `OUTP:IMP:IND:LEV?` after stepping, so `l_uh` / `l_actuated_uh` in CSVs are the commanded software values.

### 3.3 Rear Panel Interfaces & Solo-Lab Unloaded Safety Mode
* **`LAN` (RJ45) — FREE (Primary Interface):** Manual IP **`192.168.29.167`**, Mask `255.255.255.0`, Gateway `192.168.29.1`, Raw TCP Socket Port **`30000`**, Web UI `http://192.168.29.167` (Port `80`). Laptop uses static IP **`192.168.29.10`**.
* **`CAN H / L` — OCCUPIED (DO NOT UNPLUG OR ALTER):** Connected with white twisted-pair wire + $120\ \Omega$ resistor (`.OPENCAN_SPECIAL`).
* **`IT-E177` (Slot 4 RS-232 + Analog Card) — INSTALLED:** Exposes $0\text{–}10\text{ V}$ analog `V_M/I_M` and `IN1..3` (free for optional oscilloscope use).
* **`Digital-IO` (Pins 1–7) & `USB` — FREE:** `USB` is currently `Device / VCP`; switch `VCP -> TMC` only if using PyVISA USBTMC.
* **No Internal Dummy Load (`--virtual-load auto`):** Confirmed across all 245 pages of the manual that `Volt Source` mode has **no built-in load bank**. During safe solo unloaded runs (`110 V_LN`, `5 A` limit, `Remote Sense = Off`, `Off mode = Open-Z`, open terminals with `hw_i_rms = 0.0 A`), `V_rms`, `freq_hz`, `-15%` physical sag (`110 -> 93.5 V`), and `:LEV` SCPI writes run live on hardware, while `resolve_virtual_rl_load()` computes coupled 3-phase RL load power ($Z_{\text{load}} = 18.0 + j6.0\ \Omega/\text{phase}$) from live ADC `V_rms` & `freq_hz`. Measured hardware `P_v / P_nom` scales Bus 3 load (`pilot_bus = 2`, quadratic constant-impedance `0.7225x` = `-27.8%` on `-15%` voltage sag).

---

## 4. Verified Results, Controlled Benchmarks & Audit Proofs

### 4.1 Offline Dataset & Phase 2/3 Verification (`2,016`-Step IEEE 14-Bus)
* **Telemetry Dataset (`DDET-MTD/gen_data/case14/`):** `2,016` steps (7 days @ 5-min intervals), `(2016, 68)` `z_noise_summary.npy`, `(2016, 14)` `v_est_summary.npy`, **`100.00%` AC-OPF convergence** via 10-worker `ProcessPoolExecutor`. (`generate_profiles.py` supports `35,136` steps; `2,016` steps = 1 week chosen vs `~45–60 min` full run.)
* **Phase 2 BDD Bypass (`scripts/verify_bdd_bypass.py`):** $\mathbf{H} \in \mathbb{R}^{20 \times 13}$, $\|\mathbf{S}\mathbf{H}\|_F = 7.37 \times 10^{-13}\text{ to }1.27 \times 10^{-12}$, $\|\mathbf{r}_a - \mathbf{r}\|_2 \sim 2.5 \times 10^{-14}$, **0 / 100 (`0.0%`) stealth FDIA detections** above `~2%` clean false positives (`1–3%` unseeded).
* **Phase 3 Retrained Detector (`scripts/evaluate_lstm_ae.py`, `checkpoint_rnn.pt`):**
  * Train Loss `0.00576`, Valid Loss `0.00945`; validation MSE mean `9.1597e-03`, max `6.5140e-02`, 92nd-pct threshold $\eta_{\text{det}} = \mathbf{1.9532 \times 10^{-2}}$.
  * **Large Nonlinear AC Attack (`c in [0.15, 0.25] rad` on Buses `2, 3, 4`):** **`100.00%` TPR (`133/133`)**, **`1.13%` FPR (`3/266` outer clean windows)**, **`AUC = 1.0000`**, top flagged channels `[58, 21, 34, 54, 56, 23]` (attack MSE `~14.1–42.9`, mean `27.08`). *(Note: `evaluate_lstm_ae.py:206` hardcodes `BDD Detection = 0.0%` visually; measured AC BDD alarm rate across the 399-window split is `2.51% (10/399)` clean vs `2.26% (3/133)` attacked — consistent with $\alpha = 0.02$.)*

### 4.2 Live Lab Hardware Run Results (`IT7912P-350-90`, 06 Dec 2026, Commit `cb99948`)
Executed via `powershell -ExecutionPolicy Bypass -File ".\scripts\run_lab_suite.ps1"` against live `192.168.29.167:30000` with zero firmware errors (`['0,"No error"']`):
* **Stage 2 — 30-Sample Physical DAQ (`data/physical_it7912p_telemetry.csv`):**
  * Hardware `V_rms = 109.9835–109.9993 V` (mean `109.9980 V`), `Freq = 49.9970–49.9974 Hz`, `i_rms (hw) = 0.0 A`.
  * Virtual RL Load: `500 uH` (samples `1–14, 24–30`, `n=21`) $\implies$ `5.7677 A / 1796.41 W / 598.80 var`; `600 uH` (samples `15–23`, `n=9`) $\implies$ `5.7647 A / 1794.51 W / 598.17 var`.
* **Stage 3 — 16-Cycle Closed-Loop Live PHIL (`data/phil_closed_loop_log.csv` & `figures/phil_closed_loop_demo.png`):**
  * `t = 0..4` (`WARMUP`): `110.00 V`, `5.77 A`, `500 uH`, `BDD = 31.47–52.09`.
  * `t = 5, 6, 9, 10, 11, 14, 15` (`NORMAL (No MTD)`): `110.00–110.01 V`, `500 uH`, `LSTM-AE = 0.0096–0.0152 <= 0.019532`. At `t=6`, noisy `BDD_pre = 64.41 > 62.8918`, yet LSTM-AE stayed at `0.0102`, preventing unnecessary switching.
  * `t = 7, 8` (`BENIGN_SAG`): Hardware physically dropped to `93.50 V` (`I_v = 4.905 / 4.900 A`); script forced `sag_triggered = True` (since Bus 3 sag MSE stayed `0.0112, 0.0129 <= 0.019532`) to test Stage 2 dismissal; MTD actuated `400.00 uH` (`t=7`) and `600.00 uH` (`t=8`); `BDD_post = 38.39 / 49.45 <= 62.8918` $\implies$ **`DISMISSED (Benign) -> Reset L`**.
  * `t = 12, 13` (`STEALTH_FDIA`, $c = [+0.22, -0.25, +0.18]\text{ rad}$): `BDD_pre` blind (`32.39 / 47.76 < 62.8918`); `LSTM-AE = 25.7474 / 25.6788`; `IT7912P` actuated `L = 471.96 uH (-5.61%)` and `536.71 uH (+7.34%)`; `BDD_post` exploded to **`29,516.30 / 38,371.45`** $\implies$ **`CONFIRMED FDIA (ch=[58, 21, 34, 54])`**.

### 4.3 Controlled Benchmarks & Sensitivity Checks (Post-Lab Audit Proofs)
These verified checks prevent misinterpreting Mid-Term vs. Final numbers or unexamined hardware assumptions:
1. **Mid-Term (`43.8%` FPR) vs. Final (`1.13%` vs `2.76%` FPR) Reconciliation:**
   * Mid-Term Slide 10 (`43.8%` `28/64` FPR, `93.55%` `29/31` TPR, `0.826` AUC) tested un-retrained `checkpoint_rnn_xu2022_pretrained.pt` on a `500`-step slice (`95` windows, `< 2 days`, nighttime validation vs. midday cloud test) using **99th-pct summed L2 error** (`eta = 3.3911`). *(Unrelated numbers `58/62 / 0.84%` came from `Major Project Template.pptx` Slide 14; `~6.8% - 11.4%` in stylized `terminal_phase3_lstm_ae.png` came from the conceptual table in `Research on Physics-ML...docx`.)*
   * **Apples-to-Apples on Same `2,016`-Step Split (92nd-pct MSE `eta = 0.019532` vs `0.067921`):**
     * **All `399` clean test windows:** Retrained `checkpoint_rnn.pt` gives **`2.76%` (`11/399`)** vs. original `xu2022` **`8.02%` (`32/399`)** (`4.1x` cleaner MSE: `7.728e-03` vs `3.145e-02`). (`Table 9/10`'s `1.13%` = `3/266` excludes the middle third `[133..265]` overwritten by attacks, where `8` of the `11` clean FPs lie.)
     * **Small 1-Bus Relative Attack (`ang_no=1, ang_str=0.2` via `gen_fdi_att`):** Retrained **`81.45% TPR / 2.76% FPR / 0.945 AUC`** vs. original `xu2022` **`67.42% TPR / 8.02% FPR / 0.895 AUC`**. Retraining clearly improves sensitivity near the threshold.
2. **Stage 2 Feasibility at `x_facts_ratio = 0.2` vs. `0.5` (Tested on `t = 12, 13`):**
   * At **`0.2` (`±20%` across all 20 lines)**: `mtd_optim` **fails Stage-1/Stage-2 feasibility (`fail = 1`, `obj1 = 0.00`, `obj2 = 1000.00`)** due to constrained IEEE-14 lines (e.g., radial Bus 8). At **`0.5`**, `fail = 0` (`obj1 = 4633.56 / 5377.89`).
3. **Removing Oracle `v_true` Assumption (`phil_closed_loop.py:256`):**
   * Passing AI-recovered **`v_rec`** instead of oracle `v_true` to `mtd_optim` succeeds cleanly (`fail = 0`, `BDD_post = 31,022.27` & `32,926.40 >> 62.89`), whereas passing attacked `v_est_rx` drops `BDD_post` to `67.81` (`t=12`) and **`45.30 <= 62.89` (missed at `t=13`)**.
4. **Single-Branch Only Perturbation (`Branch 1–2` alone):**
   * Applying only the live `-5.61%` (`t=12`) and `+7.34%` (`t=13`) ratios to IEEE-14 Branch `1–2` yields median post-MTD residuals **`108.18`** and **`145.65`** (`> 62.89`), confirming both attacks even without multi-branch actuation (`29,516 / 38,371` come from optimizing all 20 branches in simulation).
5. **Natural Clean False-Alarm Dismissal:**
   * Running the first 5 of the 11 natural clean Stage-1 FPs (`windows [222, 223, 224, 229, 230]`) through `recover()` + `mtd_optim` dismissed **4/5 (`BDD_post = 42.47, 33.89, 41.22, 25.31 <= 62.89`)** cleanly (`1` hit `69.10` from the `2%` Gaussian tail).

---

## 5. Repository Structure & Critical Engineering Fixes

### 5.1 Repository Map
```text
Major Project/
├── context.md                          # THIS MASTER CONTEXT FILE (Single Source of Truth)
├── project_state.md                    # Legacy milestone tracker (superseded by context.md)
├── DDET_MTD_Complete_Project_Handbook.pdf # 11-page complete team handbook (theory + hardware + results)
├── IT7900P User Manual-EN.pdf          # Official 245-page ITECH manual
├── Project_Synopsis_DDET-MTD.pdf       # Formal project synopsis PDF
├── requirements.txt                    # Portable Python dependencies for fresh Windows clones
├── DDET-MTD/                           # Core Xu et al. (IEEE TSG 2022) codebase (ONLY supports case14!)
│   ├── .gitignore                      # Includes `!gen_data/case14/*.npy` for clean git clones
│   ├── configs/config.py               # sys_config (case14 only), mtd_config (+ CLARABEL priority)
│   ├── configs/nn_setting.py           # LSTM-AE architecture & recovery hyperparameters
│   ├── configs/config_mea_idx.py       # 68-channel HALF_RTU sensor map
│   ├── gen_data/run_pipeline.py        # Parallel ProcessPoolExecutor AC-OPF pipeline (2,016 steps)
│   ├── gen_data/case14/*.npy           # 8 tracked numpy dataset files (load, pv, noise, v_est, z_noise, success)
│   ├── models/model.py                 # PyTorch LSTM_AE (68->48->29->10->29->48->68)
│   ├── models/early_stopping.py        # Patched NumPy 2.x np.inf compatibility
│   ├── models/evaluation.py            # Anomaly scoring + recover() attack estimator
│   ├── optim/optimization.py           # Patched multi-solver SDP (MOSEK -> CLARABEL -> SCS)
│   ├── utils/class_se.py               # AC/DC SE, Jacobian, BDD, H_hid (fixed tol=1e-5 tuple bug)
│   ├── evaluation_*.py                 # Original simulation benchmarks (event_trigger, fpr, ddd, convergence)
│   └── saved_model/case14/             # checkpoint_rnn.pt (retrained) + checkpoint_rnn_xu2022_pretrained.pt
├── scripts/
│   ├── it7912p_driver.py               # Driverless TCP 30000 + VISA + SCPI :LEV prober + compute_virtual_rl_load()
│   ├── it7912p_lan_probe.py            # Safe non-energizing LAN & SCPI probe (OUTP stays OFF)
│   ├── acquire_physical_telemetry.py   # Live/mock 30-sample DAQ + L-step CSV logger
│   ├── phil_closed_loop.py             # Closed-loop PHIL controller (--mode mock|live --virtual-load)
│   ├── verify_bdd_bypass.py            # Phase 2 ||SH||_F ~ 0 & 0% BDD proof
│   ├── evaluate_lstm_ae.py             # Phase 3 ROC/TPR/FPR/localization benchmark
│   ├── setup_laptop.ps1                # Fresh Windows laptop venv builder + offline checks
│   ├── run_lab_suite.ps1               # 1-command 3-stage runner (Probe -> DAQ -> Closed-Loop PHIL)
│   └── generate_terminal_screenshots.py # Synthetic console graphic generator (NOT real terminal logs!)
├── data/
│   ├── physical_it7912p_telemetry.csv  # Archived live 30-sample IT7912P DAQ CSV (06 Dec 2026)
│   └── phil_closed_loop_log.csv        # Archived live 16-cycle closed-loop PHIL trace (06 Dec 2026)
├── figures/
│   ├── bdd_bypass_proof.png            # Phase 2 proof figure
│   ├── lstm_ae_detection.png           # Phase 3 100%-TPR / 1.000-AUC figure
│   ├── phil_closed_loop_demo.png       # Live 06 Dec 2026 3-panel closed-loop PHIL verification plot
│   ├── telemetry_profile_24h.png       # 72-hour demand/PV PNG (no regenerating script in repo; embedded by build_presentation.py)
│   └── terminal_screenshots/           # Stylized renders from generate_terminal_screenshots.py (do NOT cite as raw logs)
├── WSYCUHK_FDIA/                       # Unused reference repo (incl. CNNfor118BusSystem.py)
└── power_system_operation/             # Unused helper repo (holds case39 / case118 xlsx/json templates)
```

### 5.2 Key Engineering Fixes & Cross-Machine Portability Patches
1. **Open-Source SDP Cascade (`DDET-MTD/optim/optimization.py`):** Replaced commercial `MOSEK`-only solver calls with `solve_sdp_problem()` cascading `MOSEK -> CLARABEL -> SCS`, plus `None` primal/dual checks and NumPy 2.x scalar conversions.
2. **Python 3.14 & NumPy 2.x Fixes:**
   * `scripts/phil_closed_loop.py`: Escaped `20%` -> `20%%` in `argparse` help text so Python 3.14 runs cleanly.
   * `DDET-MTD/models/early_stopping.py`: `np.Inf` -> `np.inf`.
   * `DDET-MTD/utils/class_se.py`: Removed stray comma in `tol = 1e-5,`.
   * `scripts/evaluate_lstm_ae.py`: `getattr(np, "trapezoid", np.trapz)`.
3. **Clean-Clone `.npy` Support (`DDET-MTD/.gitignore`):** Added `!gen_data/case14/*.npy` (`949cb39`) so fresh clones include all 8 dataset files.
4. **Driverless LAN Stack & Firmware `:LEV` Probe (`scripts/it7912p_driver.py`):** Uses raw Python sockets (`192.168.29.167:30000`) first; probes `OUTP:IMP:RES:LEV` / `OUTP:IMP:IND:LEV` first and sets `_imp_probe_attempted` guard.

---

## 6. Critical Rules & Pitfalls for Future AI Agents

1. **DO NOT overwrite live lab artifacts with mock runs:** Running `phil_closed_loop.py --mode mock`, `verify_bdd_bypass.py`, or `evaluate_lstm_ae.py` overwrites `data/` and `figures/`. Restore (`git checkout -- data/ figures/`) after any offline sanity test unless intentionally updating tracked results.
2. **DO NOT cite synthetic renders (`figures/terminal_screenshots/*.png`) as genuine lab captures:** They were drawn from hardcoded strings in `scripts/generate_terminal_screenshots.py`.
3. **DO NOT claim `DDET-MTD/` supports 39-bus or 118-bus out of the box:** Only `case14` exists across all 23 files inside `DDET-MTD/`; `case39`/`case118` configs sit unused in `power_system_operation/configs/` and `WSYCUHK_FDIA/`.
4. **DO NOT alter presentation/binary assets unprompted:** Leave `.pptx`, `.docx`, and `WhatsApp Unknown 2026-12-03 at 5.19.38 PM/` media files untouched unless specifically asked.
5. **DO NOT hardcode `OUTP:IMP:RES` or `OUTP:IMP:IND`:** Always go through `IT7912PController` (`OUTP:IMP`, `OUTP:IMP:RES:LEV`, `OUTP:IMP:IND:LEV`).
6. **Hardware Safety Non-Negotiables:** Never unplug `CAN H/L`; keep `Remote Sense = Off`, `Off mode = Open-Z`, solo caps `110 V_LN / 5 A`, `--virtual-load auto`, and always exit via `close()` (`OUTP OFF` + `SYST:LOC`).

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

# 3. Live lab run (Ethernet laptop IP = 192.168.29.10 -> IT7912P = 192.168.29.167:30000)
powershell -ExecutionPolicy Bypass -File ".\scripts\run_lab_suite.ps1"
```

### Optional Future Extensions
* Add a 2-line post-write `OUTP:IMP:IND:LEV?` query in `set_virtual_dfacts_impedance()` and switch `phil_closed_loop.py:256` from `v_true` to `v_rec` for zero-oracle closed-loop tests.
* Re-run with a staff-supervised 3-phase load bank (`--virtual-load never`) + oscilloscope on `IT-E177` `V_M/I_M`.
* Expand `DDET-MTD/configs/config.py` / `gen_data/` to `case39`/`case118` or run full `evaluation_event_trigger.py` / `evaluation_fpr.py` cost benchmarks.
