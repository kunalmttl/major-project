# Decision log: event-triggered moving target defence against false data injection (DDET-MTD)

## How to read this log

- Evidence is cited as file paths (with line numbers where useful) and commit hashes. Line numbers refer to commit `cf387a9`.
- **Confidence** describes the recorded rationale. **High**: stated explicitly in the project or confirmed by the team. **Medium**: strongly implied. **Low**: inferred, or unknown.
- "Rationale unknown" means that no reason is recorded and the team could not supply one.
- Statements marked "Inference" are readings of the evidence, not records of intent.
- The first commit (`2faa233`, 2026-12-05) already contains most of the work. Dates before it are approximate and are taken from document metadata or presentation text.
- Three presentation files cited below were deleted from the working folder and remain in git at `cf387a9`.
- Values described as "recomputed" were obtained while preparing this log, from the committed data and model weights. The scripts used for recomputation are not part of the repository.

## 1. Project overview

**What it is.** A final-year capstone project in the Department of Electrical Engineering, Punjab Engineering College, Chandigarh (Group 20), supervised by Dr Ajay Kumar. The project was carried out jointly by the team.

**Goal.** To detect and confirm stealthy false data injection attacks (FDIA) on power system state estimation. Such an attack passes the conventional residual-based bad data detector (BDD). The defence uses a learned anomaly detector as a trigger and perturbs line reactances only when the detector raises an alarm (moving target defence, MTD).

**Basis.** The core method and most of the core code come from Xu et al., IEEE Transactions on Smart Grid, 2022 (`DDET-MTD/`), patched by the team. The team added the data pipeline for its own load profiles, the evaluation scripts, and a power hardware-in-the-loop (PHIL) layer for an ITECH IT7912P-350-90 grid simulator (`scripts/`).

**Technology.** Python, PyTorch, PyPower, NumPy, SciPy, CVXPY with CLARABEL, MOSEK or SCS, Matplotlib, SCPI over TCP, PyVISA, PowerShell setup and run scripts (`requirements.txt`, `scripts/`).

**Use of AI tools.** AI coding assistants were used in the project. Traces include links into an assistant's working directory in `walkthrough.md`, notices addressed to AI agents in `context.md`, and citation markup left in `Research on Physics-ML Hybrid Defense Against Smar.docx`. This log was also drafted with an AI coding assistant.

## 2. Timeline of decisions

### 2.1 Planning and base code (on or before 2026-09-16, approximate)

#### D1. Combine a learned detector with event-triggered MTD
- **Date:** before the mid-term presentation (approximate).
- **Decision:** Use an anomaly detector as a trigger for physical MTD, instead of either one alone.
- **Context:** BDD cannot see attacks of the form a = Hc.
- **Rationale:** Continuous MTD causes extra losses and changes dispatch, and can be learned by an attacker who confirms parameters first. A detector alone is prone to false positives during legitimate grid changes.
- **Alternatives:** BDD only, continuous MTD, machine learning only.
- **Evidence:** mid-term deck slides 4 and 7; `Project_Synopsis_DDET-MTD.pdf`; the research document.
- **Impact:** Defines the whole pipeline.
- **Confidence:** High.

#### D2. Build on Xu et al.'s published code, not on the design in the planning document
- **Date:** before `2faa233` (approximate).
- **Decision:** Adopt the Xu et al. repository as the core. The research document had planned a 12-step window, a two-layer autoencoder with 64 and 32 units, Gurobi, a 99th-percentile threshold and reactance limits of 20%.
- **Context:** The planned design and the built system differ on each of these points.
- **Rationale:** Rationale unknown.
- **Alternatives:** Implementing the planned design.
- **Evidence:** research document; `DDET-MTD/configs/nn_setting.py:12-14`; `DDET-MTD/configs/config.py:49`.
- **Impact:** Network shape, window length, threshold quantile and MTD limits are inherited from the base code. Parts of the mid-term slides still describe the plan (slide 7: "2-layer encoder + 2-layer decoder", "T=6 or 12"), while slide 10 describes the code.
- **Confidence:** Low.

#### D3. IEEE 14-bus system with 68 measurements
- **Date:** before `2faa233` (approximate).
- **Decision:** Test on IEEE 14-bus with 20 branch active flows, 14 bus active injections, 20 branch reactive flows and 14 bus reactive injections.
- **Context:** Inherited configuration of the base code, which also carries files for larger cases.
- **Rationale:** Rationale unknown beyond inheritance.
- **Alternatives:** The 39-bus and 118-bus cases (configuration files exist in `power_system_operation/configs/`).
- **Evidence:** `DDET-MTD/configs/config.py:37`; `DDET-MTD/configs/config_mea_idx.py`.
- **Impact:** All results are for this one system.
- **Confidence:** Low.

#### D4. Keep the base detector architecture
- **Date:** before `2faa233` (approximate).
- **Decision:** Three-layer LSTM autoencoder, 68 to 48 to 29 to 10 and back, over 6 time steps, trained on clean data.
- **Context:** See D2.
- **Rationale:** Rationale unknown.
- **Alternatives:** The planned two-layer network with a 12-step window.
- **Evidence:** `DDET-MTD/models/model.py:26-100`; `DDET-MTD/configs/nn_setting.py:12-15`.
- **Impact:** Xu et al.'s pretrained weights could be loaded directly (D9).
- **Confidence:** Low.

#### D5. Keep the base MTD formulation and its reactance range
- **Date:** before `2faa233` (approximate).
- **Decision:** Two-stage optimisation (effectiveness, then hiddenness) with reactance range 0.5 and identification uncertainty 0.03.
- **Context:** The slides and planning documents state 20%.
- **Rationale:** The value 0.5 matches the base code: `DDET-MTD/draw_metric.ipynb` draws the D-FACTS limit at 0.5. `context.md` adds that 0.5 keeps the radial bus 8 feasible. The team confirms that 0.2 was never tested.
- **Alternatives:** A range of 0.2 (stated in documents, not run).
- **Evidence:** `DDET-MTD/configs/config.py:49-50`; `context.md` section 2.2; mid-term deck slides 5 and 7.
- **Impact:** The optimiser works with a 50% range. The 20% figure applies only to the cap on the hardware branch (D19). Whether the optimisation is feasible at 20% is not known.
- **Confidence:** Medium that the value is inherited; High that 0.2 was not tested.

#### D6. Generate synthetic load and solar profiles
- **Date:** before `2faa233` (approximate).
- **Decision:** Produce 35,136 five-minute steps from sinusoidal load shapes and a solar curve with random cloud dips, seed 42, 30% solar peak at buses 4, 5, 11 and 13.
- **Context:** The base code expects public load and solar data; the raw data folder is empty.
- **Rationale:** For synthetic data, rationale unknown. For the 560 MW peak, a code comment says it is comfortably below the 772 MW generation limit.
- **Alternatives:** The public data sources used by the base code.
- **Evidence:** `DDET-MTD/gen_data/generate_profiles.py:12-14, 66-68, 87`.
- **Impact:** Results describe synthetic operating conditions. This is a likely reason to retrain (D15, inference).
- **Confidence:** Low.

#### D7. Run the data pipeline in parallel
- **Date:** before `2faa233` (approximate).
- **Decision:** Solve AC optimal power flow and state estimation per time step in worker processes, with a per-step random seed and forward filling of failed steps.
- **Context:** One solve per time step over a long horizon.
- **Rationale:** Speed (`context.md` calls the generation "accelerated parallel").
- **Alternatives:** The sequential path, still available with one worker.
- **Evidence:** `DDET-MTD/gen_data/run_pipeline.py:42, 105-146`.
- **Impact:** Runs are repeatable per step. The documents say 10 workers; the code default is at most 8.
- **Confidence:** Medium.

### 2.2 Mid-term work (around 2026-09-16)

#### D8. Show the BDD bypass on the linear DC model
- **Date:** by 2026-09-16 (approximate).
- **Decision:** Demonstrate a = Hc on the 20 active-flow measurements and 13 angle states (threshold 16.62), with attack c = [0.10, -0.12, 0.08] rad and 100 random trials.
- **Context:** The identity SH = 0 holds exactly for a linear model.
- **Rationale:** Inference: the linear model allows an exact numerical check of the identity.
- **Alternatives:** The AC model with 68 measurements (threshold 62.89), used later in the PHIL loop.
- **Evidence:** `scripts/verify_bdd_bypass.py`; mid-term deck slide 9.
- **Impact:** The trial count reports additional detections only. The state vector excludes the reference bus, so indices 1 to 3 are buses **3, 4 and 5**, although the script comment and slide say buses 2, 3 and 4. The later AC attacks do target buses 2, 3 and 4.
- **Confidence:** Medium.

#### D9. Evaluate the mid-term detector with the pretrained weights on 500 steps
- **Date:** by 2026-09-16 (approximate).
- **Decision:** Use Xu et al.'s weights on a 500-step set.
- **Context:** A first working result was needed for the mid-term.
- **Rationale:** The handbook describes it as a quick demonstration slice of the upstream weights.
- **Alternatives:** Retraining first (done later, D15).
- **Evidence:** handbook, question 8; mid-term deck slide 10 and its graph. The graph has 95 test windows (31 attacked), which corresponds to a 500-step set.
- **Impact:** Detection 93.55% (29 of 31), false positives 43.8% (28 of 64), AUC 0.8261. The evaluation script is not in the repository; the team confirms that only the graphs remain.
- **Confidence:** Medium.

#### D10. Use a 99th-percentile threshold at mid-term
- **Date:** by 2026-09-16 (approximate).
- **Decision:** Alarm threshold at the 99th percentile of validation error (3.3911). This **departs from Xu et al.'s 92nd percentile**.
- **Context:** The synopsis and research document both specify the 99th percentile.
- **Rationale:** Inference: the mid-term followed the written plan. Why the plan chose 99 is not recorded.
- **Alternatives:** The 92nd percentile of the base code.
- **Evidence:** synopsis; research document; `DDET-MTD/models/evaluation.py:61-65`; deck slide 10.
- **Impact:** The percentile did not bound false positives on the test data (43.8% in the graph). Reversed in D16.
- **Confidence:** Medium.

#### D11. Use the grid simulator's output impedance as a virtual D-FACTS device
- **Date:** by 2026-09-16 (approximate).
- **Decision:** Represent reactance perturbation by the programmable output resistance and inductance of the IT7912P.
- **Context:** The laboratory has the simulator; no D-FACTS hardware is described.
- **Rationale:** It avoids buying physical switched capacitors or inductors.
- **Alternatives:** Physical D-FACTS components.
- **Evidence:** deck slide 11; `scripts/it7912p_driver.py`.
- **Impact:** The hardware represents one branch only (D19).
- **Confidence:** High.

#### D12. Present the hardware interface as an offline prototype at mid-term
- **Date:** by 2026-09-16 (approximate).
- **Decision:** Demonstrate data acquisition and impedance steps with a simulation fallback (230 V, 300 to 360 µH, `OUTP:IMP:IND`, placeholder address 192.168.0.100).
- **Context:** Live validation had not yet taken place.
- **Rationale:** `context.md` and the handbook record this phase as offline or mock.
- **Alternatives:** None recorded.
- **Evidence:** `context.md` line 19; `walkthrough.md` section 4; deck slide 11.
- **Impact:** Slides 11 and 15 describe live streaming and actuation as verified. That wording is not supported by the later project record.
- **Confidence:** High.

#### D13. Present terminal output as rendered images
- **Date:** before `2faa233` (approximate).
- **Decision:** Produce four terminal-style PNG files from text written into a script.
- **Context:** The team states that the screenshots are real captures. The committed files, however, are **reconstructions**: running `scripts/generate_terminal_screenshots.py` with Matplotlib 3.10.9 reproduces all four files byte for byte from hardcoded strings.
- **Rationale:** Rationale unknown for rendering the images. The team's statement concerns the origin of the text; no raw console log is in the repository to confirm it.
- **Alternatives:** Screen captures or saved console logs.
- **Evidence:** `scripts/generate_terminal_screenshots.py`; `figures/terminal_screenshots/`.
- **Impact:** These files should be labelled as reconstructed terminal output and not used as primary evidence. Some of their text conflicts with other records: false positives "~6.8% - 11.4%" (the same range as a literature figure in the research document; the mid-term graph shows 43.8%), top channels 1, 2, 3, 21, 22, 23 (slide 10 gives 15, 4, 66, 9), and AUC 0.8281 (the graph shows 0.826).
- **Confidence:** Low.

#### D14. Generate slides from the department template, then prepare a second deck
- **Date:** 2026-09-16 to 2026-09-22 (file metadata).
- **Decision:** `scripts/build_presentation.py` builds `DDET_MTD_MidTerm_Presentation.pptx`. A fuller deck exists as `Major Project Template.pptx` (Group 20, modified 2026-09-22). Three other `.pptx` files were later deleted deliberately.
- **Context:** The two decks carry different group and student numbers. The Group 20 deck carries the correct ones.
- **Rationale:** The team confirms the deletion was deliberate; no further reason is recorded.
- **Alternatives:** None recorded.
- **Evidence:** files at `cf387a9`; the working tree shows the three deletions as uncommitted.
- **Impact:** The Group 20 deck reports detection "58 / 62" and false positives 0.84%. Neither matches the graph embedded in the same deck (31 attacked windows, 43.8%).
- **Confidence:** High for the deletion; Low for which deck was presented.

### 2.3 Between mid-term and the first commit (2026-09-17 to 2026-12-05, order approximate)

#### D15. Retrain the detector and keep the original weights
- **Date:** before `2faa233`.
- **Decision:** Train on the team's own data; store the original as `checkpoint_rnn_xu2022_pretrained.pt`.
- **Context:** The original weights were trained on different load data.
- **Rationale:** Inference, supported by the handbook: the model should match the team's profiles.
- **Alternatives:** Keeping the pretrained weights.
- **Evidence:** `DDET-MTD/saved_model/case14/`; `context.md` section 4.1; handbook question 8.
- **Impact:** The benefit appears on small attacks. With Xu et al.'s relative attack generator on one bus at strength 0.2, recomputed detection is **81.2% with retrained weights and 68.9% with the original weights** (92nd percentile; false positives 2.8% and 8.0%; AUC 0.950 and 0.894). Retraining is **not** the reason detection rose from 93.55% to 100%: the original weights also reach 100% on the final test attack (see D18).
- **Confidence:** Medium.

#### D16. Return to the 92nd percentile
- **Date:** before `2faa233`.
- **Decision:** Use the 92nd percentile of validation error, which is Xu et al.'s setting (threshold 0.019532, mean squared error).
- **Context:** Mid-term had used the 99th percentile with a differently scaled score.
- **Rationale:** A code comment says the threshold matches the base evaluation class.
- **Alternatives:** The 99th percentile (recomputed on the final test: 100% detection, 0.38% false positives).
- **Evidence:** `scripts/evaluate_lstm_ae.py:90-103`; `DDET-MTD/models/evaluation.py:61-65`.
- **Impact:** Final figures: detection 100%, false positives 1.13% (3 of 266), AUC 1.0000.
- **Confidence:** High.

#### D17. Use 2,016 time steps for the final data
- **Date:** before `2faa233`.
- **Decision:** One week of five-minute data, split 60/20/20.
- **Context:** The profile generator produces 35,136 steps and the mid-term slides cite that number.
- **Rationale:** Rationale unknown.
- **Alternatives:** The full horizon, listed in `context.md` as an optional extension.
- **Evidence:** `DDET-MTD/gen_data/case14/z_noise_summary.npy`; `scripts/evaluate_lstm_ae.py:70-71`.
- **Impact:** All final metrics rest on one week of synthetic data. Statements that 35,136 measurement frames were generated are not supported by the committed data.
- **Confidence:** Low.

#### D18. Test with a large attack stated in radians
- **Date:** before `2faa233`.
- **Decision:** Shift the angles of buses 2, 3 and 4 by +, - and + a random 0.15 to 0.25 rad, in the last step of each window, for the middle third of the test set.
- **Context:** Xu et al.'s generator scales each angle by a relative strength.
- **Rationale:** Rationale unknown.
- **Alternatives:** The relative generator (`DDET-MTD/utils/fdi_att.py`).
- **Evidence:** `scripts/evaluate_lstm_ae.py:109-126`.
- **Impact:** The mean angles of these buses are about 0.07, 0.18 and 0.15 rad, so the shifts are of the order of the angles themselves or larger. This made detection easy: anomaly scores for attacked windows are about a thousand times the threshold. The attack remains stealthy to AC BDD (recomputed alarm rate 4.0%, the same as for clean data).
- **Confidence:** Low.

#### D19. Couple the hardware to one bus and one branch, and cap the perturbation
- **Date:** before `2faa233`.
- **Decision:** Map measured voltage changes to the load at bus 3 and the commanded inductance to branch 1-2. Cap the command at 20% around 500 µH. If the optimiser asks for less than 5% on that branch, command +20%.
- **Context:** One simulator cannot represent a 14-bus network.
- **Rationale:** The handbook calls the cap a conservative safety limit. A code comment says the 20% substitution ensures a clear physical perturbation. For 500 µH, rationale unknown.
- **Alternatives:** None recorded.
- **Evidence:** `scripts/phil_closed_loop.py:162-163, 264-268, 394-395`.
- **Impact:** The post-MTD residual is computed on a simulated network that uses the optimiser's uncapped reactances, not the commanded inductance (`phil_closed_loop.py:274-290`).
- **Confidence:** High for the cap and substitution; Low for 500 µH.

#### D20. Force the alarm for the benign voltage sag
- **Date:** before `2faa233`.
- **Decision:** During the sag event the script raises the alarm regardless of the detector score.
- **Context:** The sag was meant to demonstrate that a benign disturbance is dismissed after MTD.
- **Rationale:** A code comment states that MTD verification is forced even if the sag does not cross the detector threshold.
- **Alternatives:** Letting the detector decide.
- **Evidence:** `scripts/phil_closed_loop.py:230-234`.
- **Impact:** In the live run the detector scores during the sag were **below threshold** (0.0112 and 0.0129 against 0.0195). The sag therefore does not show a detector false alarm being corrected. The script comment mentions the 94th percentile; the value in use is the 92nd.
- **Confidence:** High.

#### D21. Remove a confirmed attack from the detector's history
- **Date:** before `2faa233`.
- **Decision:** After confirmation, replace the attacked measurement in the sliding window with the recovered one.
- **Context:** Later windows would otherwise contain the attacked step.
- **Rationale:** A code comment says the compromised measurement is quarantined from the history window.
- **Alternatives:** Keeping the raw window.
- **Evidence:** `scripts/phil_closed_loop.py` (confirmation branch).
- **Impact:** Alarms refer to new data.
- **Confidence:** High.

#### D22. Add open-source solvers in place of a MOSEK requirement
- **Date:** before `2faa233`.
- **Decision:** Try MOSEK, then CLARABEL, then SCS; allow an environment override; skip SCS when an interior-point solver is installed.
- **Context:** The base code requires the commercial MOSEK solver.
- **Rationale:** MOSEK needs a paid licence and failed offline on student computers. A code comment explains that SCS is skipped because it is very slow after an infeasible check.
- **Alternatives:** MOSEK academic licence; Gurobi (named in the plan).
- **Evidence:** `DDET-MTD/optim/optimization.py:18-58`; handbook; `requirements.txt`.
- **Impact:** The pipeline runs without a licence. A failed worst-case solve returns zeros (`optimization.py:242`).
- **Confidence:** High.

#### D23. Patch compatibility faults in the base code
- **Date:** before `2faa233`.
- **Decision:** Replace `np.Inf` with `np.inf`, remove a stray comma in `tol = 1e-5,`, and fix path handling.
- **Context:** Newer NumPy and Windows.
- **Rationale:** Portability to the team's computers.
- **Alternatives:** Pinning old library versions.
- **Evidence:** `context.md` section 5.2.
- **Impact:** The base code runs on the current setup.
- **Confidence:** High.

#### D24. Control the instrument over a raw TCP socket, with a mock mode
- **Date:** before `2faa233`.
- **Decision:** Send SCPI to 192.168.29.167:30000 directly, with PyVISA as an alternative and a simulated instrument for offline work.
- **Context:** Mid-term material describes PyVISA over LAN or USB.
- **Rationale:** No NI-VISA installation is needed on a new laptop.
- **Alternatives:** VISA over LAN or USB.
- **Evidence:** `scripts/it7912p_driver.py:35-37`; `context.md` section 5.2.
- **Impact:** Any run without `--mode live` produces mock data. Commits before the live runs contain mock logs in `data/`.
- **Confidence:** High.

### 2.4 Repository and laboratory period

#### D25. Commit the project as one repository including the third-party code
- **Date:** 2026-12-05 15:05 IST, `2faa233`.
- **Decision:** One branch, with the base code and two reference folders (`power_system_operation/`, `WSYCUHK_FDIA/`) alongside the team's scripts.
- **Context:** First commit.
- **Rationale:** Rationale unknown for committing everything together. For the two unused folders the team reports no specific reason.
- **Alternatives:** Submodules or external references.
- **Evidence:** `2faa233`; `.gitignore`.
- **Impact:** A reader must not assume that all code present is used or written by the team. `WSYCUHK_FDIA/` imports a module that is not present.
- **Confidence:** Low.

#### D26. Do not use a load bank; compute the load in software
- **Date:** 2026-12-06 13:48 IST, `3d1d886`.
- **Decision:** Run with open output terminals. When measured current is below 0.2 A, compute current and power for an 18 + j6 Ω per phase load from the measured voltage and frequency and the commanded impedance. Log the real current separately.
- **Context:** The simulator has no internal load in voltage source mode. The earlier plan was to connect a three-phase load bank.
- **Rationale:** Safety. For the 18 + j6 Ω value, rationale unknown.
- **Alternatives:** A supervised physical load bank, listed as a future extension.
- **Evidence:** `scripts/it7912p_driver.py:40-81`; `context.md` section 3.3.
- **Impact:** **Current, active power and reactive power in the live results are computed, not measured.** Voltage and frequency are instrument readings.
- **Confidence:** High for the safety reason; Low for the load value.

#### D27. Run the laboratory sequence from one script at 110 V and 5 A
- **Date:** 2026-12-06 13:48 IST, `3d1d886`.
- **Decision:** `run_lab_suite.ps1` runs a probe with output off, a 30-sample acquisition with an inductance step, and a 16-cycle closed loop. The loop speed command is no longer sent by default.
- **Context:** Limited laboratory time.
- **Rationale:** The documents call 110 V and 5 A safe defaults for working alone and say that the script makes execution straightforward and fail-safe. For the specific values, rationale unknown. The loop speed default changed from `LOW` to none; no reason is recorded (inference: to avoid instrument errors).
- **Alternatives:** Running each script by hand at the script defaults of 230 V and 15 A.
- **Evidence:** `scripts/run_lab_suite.ps1`; handbook; `scripts/phil_closed_loop.py:392-393`.
- **Impact:** `scripts/setup_laptop.ps1` still suggests a live command without `--v-rms`, which would use 230 V. This should be corrected before reuse.
- **Confidence:** High for the single script; Low for the values.

#### D28. Fix the argument parser for Python 3.14
- **Date:** 2026-12-06 14:46 IST, `8e09d28`.
- **Decision:** Escape a percent sign in help text.
- **Context:** The script failed on the laboratory laptop's Python version.
- **Rationale:** Remove the crash.
- **Alternatives:** An older Python.
- **Evidence:** `8e09d28`.
- **Impact:** The closed-loop script starts.
- **Confidence:** High.

#### D29. Track the dataset in git
- **Date:** 2026-12-06 14:51 IST, `949cb39`.
- **Decision:** Add an exception for `gen_data/case14/*.npy` and commit eight files.
- **Context:** A fresh clone lacked the data.
- **Rationale:** Stated in the commit message: include the data for fresh clones.
- **Alternatives:** Regenerating on each computer.
- **Evidence:** `949cb39`; `DDET-MTD/.gitignore`.
- **Impact:** Larger repository; identical data across computers.
- **Confidence:** High.

#### D30. Use the `:LEV` impedance commands and probe once
- **Date:** 2026-12-06 15:24 IST, `af20242`.
- **Decision:** Try `OUTP:IMP`, `OUTP:IMP:RES:LEV` and `OUTP:IMP:IND:LEV` first and cache the result of the probe.
- **Context:** The handbook reports that firmware 001.006.075 rejected `OUTP:IMP:RES` and `OUTP:IMP:IND` in the first live run.
- **Rationale:** The programming guide requires the `:LEV` node.
- **Alternatives:** The headers used in the mid-term material.
- **Evidence:** `af20242`; `scripts/it7912p_driver.py:533-600`.
- **Impact:** The documents report no instrument errors afterwards. No console log is committed.
- **Confidence:** High.

#### D31. Take the second live run as the final laboratory result
- **Date:** 2026-12-06, `206f80e` (first run, 15:28) and `cb99948` (second run, 15:43, a merge).
- **Decision:** The data in `cb99948` replaces the first run.
- **Context:** The first run was made on code without the `:LEV` commands (its parent is `949cb39`).
- **Rationale:** `context.md` identifies `cb99948` as the verified live result.
- **Alternatives:** Keeping both runs as separate files.
- **Evidence:** `data/physical_it7912p_telemetry.csv`; `data/phil_closed_loop_log.csv`; `figures/phil_closed_loop_demo.png`.
- **Impact:** Voltage about 110.0 V, frequency about 50.0 Hz, sag to 93.5 V, measured current 0 A. **Commanded** inductance 471.96 and 536.71 µH during the attack steps. Post-MTD residuals 29,516 and 38,371 against a threshold of 62.89 (simulated, see D19). The first run's log also shows 600 µH although its commands are reported as rejected, which shows that the logged inductance is the program's own value and not a read-back.
- **Confidence:** High.

#### D32. Record the project state in a master context file and a handbook
- **Date:** 2026-12-07 11:21 IST, `cf387a9`.
- **Decision:** Rewrite `context.md` as the single source of truth, add an 11-page handbook, and set rules: do not overwrite live results with mock runs, and observe the hardware safety settings.
- **Context:** Handover after the laboratory session.
- **Rationale:** Stated in the file's opening notice.
- **Alternatives:** `project_state.md`, now out of date and still reporting mock results.
- **Evidence:** `cf387a9`.
- **Impact:** Some statements in these files are corrected by this log, notably the explanation of the rise to 100% detection.
- **Confidence:** High.

#### D33. Leave several planned items out of the final system
- **Date:** between the mid-term and `cf387a9` (approximate).
- **Decision:** Not implemented: the digital I/O hardware trigger and list function, comparison against baselines, a stress test with a parameter-confirming attacker, the targets of false positives below 0.2% and cost reduction above 94%, and a publication.
- **Context:** All appear in the mid-term work plan or planning documents. `context.md` marks the project complete.
- **Rationale:** Rationale unknown.
- **Alternatives:** Completing the work plan.
- **Evidence:** deck slides 12 and 14; research document; synopsis; `context.md` section 7.
- **Impact:** No claim can be made about performance relative to other defences or about operating cost.
- **Confidence:** Low.

## 3. Architecture explained

1. **Data.** `generate_profiles.py` creates load and solar series. `run_pipeline.py` solves AC optimal power flow for each step, adds measurement noise to 68 quantities and runs weighted least squares state estimation. Output is stored in `DDET-MTD/gen_data/case14/`.
2. **Attack.** The attacker adds a = h(x + c) - h(x), the AC form of a = Hc, so that the corrupted measurements remain consistent with some grid state.
3. **Detection.** The LSTM autoencoder (`models/model.py`) reconstructs a window of 6 steps. The mean squared reconstruction error is compared with the 92nd-percentile threshold. The channels with the largest errors indicate where the attack lies.
4. **Recovery.** `models/evaluation.py` searches, through the frozen network and the AC power flow equations, for a plausible uncorrupted state. The difference gives an estimate of c.
5. **MTD.** `optim/optimization.py` chooses new line susceptances that make the estimated attack visible, then reduces how noticeable the change is.
6. **Verification.** The residual of the perturbed system is compared with the BDD threshold. Above it, the attack is confirmed; otherwise the alarm is dismissed.
7. **Hardware layer.** `scripts/phil_closed_loop.py` reads voltage and frequency from the IT7912P, applies them to one bus of the simulated grid, and commands output impedance to stand for one branch. `scripts/it7912p_driver.py` handles communication and the software load.

Steps 1 to 6 are simulation. In step 7 the instrument supplies voltage and frequency and receives commands; load current and power and the post-MTD residual are computed.

## 4. Reversals and abandoned approaches

| Item | From | To | Entry |
|---|---|---|---|
| Design basis | Planned two-layer network, 12 steps, Gurobi | Xu et al.'s code | D2, D4, D22 |
| Threshold | 99th percentile (departure from the base code) | 92nd percentile (Xu et al.'s setting) | D10, D16 |
| Weights | Pretrained | Retrained, original archived | D9, D15 |
| Dataset | 500 steps | 2,016 steps | D9, D17 |
| Solver | MOSEK only | MOSEK, CLARABEL, SCS | D22 |
| Impedance commands | `OUTP:IMP:IND` | `OUTP:IMP:IND:LEV` | D30 |
| Load | Physical load bank | Software load | D26 |
| Electrical settings | 230 V, 15 A, 300 µH nominal | 110 V, 5 A, 500 µH nominal | D12, D27 |
| Reactance limit | 20% in documents | 0.5 in the optimiser, 20% cap on hardware only | D5, D19 |
| Planned items | Trigger line, baselines, attacker stress test, publication | Not implemented | D33 |

## 5. Limitations

1. **The final detection test is easy.** The attack shifts angles by 0.15 to 0.25 rad. Both the retrained and the original weights detect all of it. On Xu et al.'s smallest tested attack, detection is 81.2% (retrained) against 68.9% (original). The result of 100% should be quoted together with the attack size.
2. **Retraining does not explain the change from 93.55% to 100%.** Threshold, score definition, data set and test attack all changed between the two evaluations.
3. **The mid-term false positive rate was 43.8%** according to its own graph. The figures of 0.84% and 6.8% to 11.4% in other material are not supported. The mid-term evaluation script is missing.
4. **The benign sag alarm was forced** (`phil_closed_loop.py:230-234`). Detector scores were below threshold. Its dismissal also follows from the construction, since the post-MTD measurements for a benign event contain no injected data.
5. **Inductance values are commanded, not measured.** No read-back was saved, and whether a change was seen on the instrument is unknown. As a check, applying the same percentage change to the reactance of branch 1-2 alone in simulation still detects the attack, but with median residuals of about 109 and 145, not 29,516 and 38,371. This assumes that the percentage change in inductance equals the percentage change in branch reactance.
6. **Load current and power are computed** from a software load, because no load bank was used for safety reasons.
7. **The closed loop uses simulation ground truth** as the operating state passed to the MTD optimiser (`phil_closed_loop.py`, `mtd_optim` call).
8. **Terminal screenshot files are reconstructions** rendered from text in a script.
9. **The BDD bypass figure targets buses 3, 4 and 5**, not 2, 3 and 4 as labelled.
10. **Data are synthetic and cover one week** of one 14-bus system.
11. **No baseline comparison or cost analysis was carried out.**

## 6. Open questions

Rationale unknown:

- Why the build follows Xu et al.'s code and not the planned design (D2, D4).
- Why synthetic profiles were used, and why 2,016 steps (D6, D17).
- Why the test attack was set in absolute radians at that size (D18).
- Why 500 µH, 110 V, 5 A and 18 + j6 Ω (D19, D26, D27).
- Why the planned items were dropped (D33).

Facts not established:

- Whether the inductance change was observed on the front panel, in a photograph or in a console log. `context.md` mentions a folder of laboratory photographs that is excluded from git and not present in the project folder.
- Whether the optimisation works with a 20% reactance range (not tested).
- Which mid-term deck was presented.
- How the mid-term figures of 58 of 62 and 0.84% were obtained.
- Which of AUC 0.8261 (deck, graph) and 0.8281 (screenshot, handbook, context file) is the source of the other. The graph supports 0.8261.
- The `||SH||` value (1.10e-12 or 7.87e-13) and the Monte Carlo false positive rate (1.0% or 3.0%) differ between records. Unseeded noise in `verify_bdd_bypass.py` can account for differences of this kind (inference).
- How `figures/telemetry_profile_24h.png` was produced.
