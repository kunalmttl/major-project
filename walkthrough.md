# Mid-Semester Capstone (Half 1) Completed Walkthrough

All four phases of the **Mid-Semester Cutoff (Half 1: The Threat & Anomaly Detection Foundation)** have been implemented, tested, and validated with empirical results and presentation figures.

---

## 1. Phase 1: Simulation Setup & Telemetry Pipeline Generation

### Summary of Implementation
- **Profile Synthesis Script:** [generate_profiles.py](file:///d:/Major%20Project/DDET-MTD/gen_data/generate_profiles.py)
  - Synthesized 35,136-step (122 days @ 5-minute resolution) realistic diurnal active/reactive load curves on IEEE 14-bus.
  - Scaled peak system load to 560 MW with 30% solar PV penetration (172.7 MW peak) on buses 4, 5, 11, 13.
  - Injected stochastic cloud-cover dips (up to 80% solar drops) and 2% Gaussian RTU noise.
- **AC-OPF Execution Pipeline:** [run_pipeline.py](file:///d:/Major%20Project/DDET-MTD/gen_data/run_pipeline.py)
  - Executed PyPower AC-OPF with 100.00% convergence rate.
  - Produced 68-feature telemetry matrix $Z$ and ground truth state estimates $V_{\text{est}}$.

![72-Hour Load and PV Generation Profile](C:/Users/kunal/.gemini/antigravity/brain/df2dbf5e-87f8-4329-91ee-e0a580fe00b0/figures/telemetry_profile_24h.png)

---

## 2. Phase 2: First-Principles Attack Synthesis & BDD Bypass

### Summary of Implementation & Mathematical Verification
- **Verification Script:** [verify_bdd_bypass.py](file:///d:/Major%20Project/scripts/verify_bdd_bypass.py)
- **Mathematical Invariance Check:**
  - Residual projection matrix: $S = I - H(H^T R^{-1} H)^{-1} H^T R^{-1}$
  - Computed Frobenius norm:
    $$\|S H\|_F = 1.100659 \times 10^{-12} \equiv \mathbf{0}$$
  - Attacker injection: $a = H c \implies r_a = S(z + Hc) = Sz + SHc = Sz = r$
- **Empirical Validation Results:**
  - Injected angle shifts: $c = [+0.10, -0.12, +0.08]\text{ rad}$ on buses 2, 3, and 4.
  - Clean vs compromised residual norm:
    $$J_{\text{clean}} = 8.2821, \quad J_a(x) = 8.2821 \quad (\tau = 16.6224)$$
  - Residual difference: $\|r_a - r\|_2 = 2.58 \times 10^{-14}$
  - **BDD Detection Rate: 0.0%** over 100 Monte Carlo trials (BDD is 100% blind to $a = Hc$).

![First-Principles BDD Bypass Proof](C:/Users/kunal/.gemini/antigravity/brain/df2dbf5e-87f8-4329-91ee-e0a580fe00b0/figures/bdd_bypass_proof.png)

---

## 3. Phase 3: Stage 1 PyTorch LSTM-Autoencoder Detector

### Summary of Implementation & Evaluation
- **Evaluation Script:** [evaluate_lstm_ae.py](file:///d:/Major%20Project/scripts/evaluate_lstm_ae.py)
- **Model Architecture:** PyTorch progressive 3-layer LSTM (`Encoder: 68 -> 48 -> 29 -> 10`, `Decoder: 10 -> 29 -> 48 -> 68`) loaded from [checkpoint_rnn.pt](file:///d:/Major%20Project/DDET-MTD/saved_model/case14/checkpoint_rnn.pt).
- **Validation Results:**
  - Calibrated 99th-percentile threshold on clean validation data: $\eta_{det} = 3.3911$.
  - Evaluated on the stealthy FDIA that completely bypassed BDD:
    - **LSTM-AE Detection Rate (TPR): 93.55%**
    - **ROC AUC: 0.8261**
  - **Spatial Attack Localization:** Sensor residuals $e_j(t) = |z_{t,j} - \hat{z}_{t,j}|$ correctly isolated the attacked bus and branch channels ($\Omega_{\text{attack}}$).

![LSTM-AE Anomaly Detection and Spatial Localization](C:/Users/kunal/.gemini/antigravity/brain/df2dbf5e-87f8-4329-91ee-e0a580fe00b0/figures/lstm_ae_detection.png)

---

## 4. Phase 4: Hardware Interface with IT7900P Grid Simulator

### Summary of Implementation
- **Driver Script:** [it7900p_daq.py](file:///d:/Major%20Project/scripts/it7900p_daq.py)
- **Capabilities Verified:**
  - **SCPI Telemetry Ingestion (DAQ):** Real-time queries for 3-phase AC voltage ($V_{rms} \approx 230\text{V}$), current ($I_{rms} \approx 12.5\text{A}$), active power ($P_{act} \approx 8.2\text{kW}$), and frequency ($f = 50.0\text{Hz}$).
  - **Virtual D-FACTS Remote Actuation:** Programmed output inductance ($L$) shifted by $+20\%$ ($300\text{ }\mu\text{H} \to 360\text{ }\mu\text{H}$) via `OUTP:IMP:IND` upon simulated event trigger, and reset to nominal ($300\text{ }\mu\text{H}$) upon clearance.
  - **Robustness:** Seamless operation with live instrument or high-fidelity simulation fallback when offline.

```
Sample   | V_rms (V)    | I_rms (A)    | P_act (W)      | L_facts (uH)   | Status
---------------------------------------------------------------------------
1        | 230.04       | 12.46        | 8168.0         | 300.0          | NORMAL
...
[EVENT TRIGGER] LSTM-AE Anomaly Detected! Actuating IT7900P MTD...
8        | 229.85       | 12.35        | 8086.2         | 360.0          | MTD_ACTIVE (+20% L)
...
[EVENT RESET] Attack cleared. Restoring nominal impedance...
13       | 229.80       | 12.45        | 8165.8         | 300.0          | RESET
```

---

## 5. Summary of Deliverable Files

| Deliverable | Location | Description |
| :--- | :--- | :--- |
| **Project State & Revision Guide** | [project_state.md](file:///d:/Major%20Project/project_state.md) | Live milestone tracker, commands, and revision notes |
| **Telemetry Profile Generator** | [generate_profiles.py](file:///d:/Major%20Project/DDET-MTD/gen_data/generate_profiles.py) | 35,136-step load & PV generator |
| **AC-OPF Execution Pipeline** | [run_pipeline.py](file:///d:/Major%20Project/DDET-MTD/gen_data/run_pipeline.py) | AC-OPF and WLS SE telemetry generator |
| **Stealthy FDIA Verification** | [verify_bdd_bypass.py](file:///d:/Major%20Project/scripts/verify_bdd_bypass.py) | Mathematical proof that $S H = 0 \implies r_a = r$ |
| **LSTM-AE Anomaly Detector** | [evaluate_lstm_ae.py](file:///d:/Major%20Project/scripts/evaluate_lstm_ae.py) | PyTorch anomaly detector & localization |
| **IT7900P Hardware DAQ Driver** | [it7900p_daq.py](file:///d:/Major%20Project/scripts/it7900p_daq.py) | VISA SCPI driver & virtual D-FACTS actuator |
| **BDD Bypass Proof Figure** | [bdd_bypass_proof.png](file:///d:/Major%20Project/figures/bdd_bypass_proof.png) | Side-by-side presentation slide figure |
| **LSTM-AE Detection Figure** | [lstm_ae_detection.png](file:///d:/Major%20Project/figures/lstm_ae_detection.png) | 4-quadrant ML evaluation figure |
| **72-Hour Demand Profile Figure** | [telemetry_profile_24h.png](file:///d:/Major%20Project/figures/telemetry_profile_24h.png) | IEEE 14-bus renewable profile figure |
