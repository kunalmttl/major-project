# Figures from the mid-term deck

Source: `DDET_MTD_MidTerm_Presentation.pptx` (18 slides, SHA-256 beginning `c9066f5da4e4`). Each file is a byte-for-byte copy of the embedded image. Nothing was edited. The deck contains no native PowerPoint charts, so nothing was re-plotted.

"Final results" means the recomputed values: 100% detection, 1.13% false positives, AUC 1.0000.

| File | Slide | What it shows | Agreement with final results |
|---|---|---|---|
| `slide01_fig01.jpeg` | 1 (also 2, 6, 13, 16, 17, 18) | College logo with centenary mark | No numbers |
| `slide08_fig01.png` | 8 | Synthetic 72-hour profile of IEEE 14-bus demand, solar generation with cloud dips, and net demand | No detection metrics. Identical to `figures/telemetry_profile_24h.png` (the file name says 24h, the plot covers 72 hours). No script in the repository generates it |
| `slide09_fig01.png` | 9 | Bad data detection (BDD) bypass on the linear DC model: clean and attacked bus angles, and residual statistic over 20 trials against the threshold 16.62 | No detector metrics. A different random draw from the current `figures/bdd_bypass_proof.png`. The shaded buses are 3, 4 and 5, while the slide text says 2, 3 and 4 |
| `slide10_fig01.png` | 10 | LSTM autoencoder results: anomaly score over time, ROC curve, per-channel residuals, detection comparison | **Older mid-term numbers only**: detection 93.5%, false positives **43.8%**, AUC 0.826, 99th-percentile threshold 3.391. The final version is `figures/lstm_ae_detection.png` |
| `slide17_fig01.jpeg` | 17 | Photographs of the Electrical Engineering Department building, corridor, computer room and machines laboratory | No numbers |

## Notes for the report

- `slide10_fig01.png` reports a 43.8% false positive rate (28 of 64 clean windows). A table in another deck, `Major Project Template.pptx`, gives 0.84% for the same mid-term evaluation. The graph does not support 0.84%.
- The "BDD Detection 0.0%" bar in `slide10_fig01.png` and in the final figure should not be read as a measurement from that evaluation. The current script hardcodes it (`scripts/evaluate_lstm_ae.py:206`). The mid-term script is not available.
- Slides 3, 4, 5, 7 to 12, 14 and 15 contain a logo placeholder ("Department Logo") whose image link is missing from the file. These could not be extracted and may display as broken pictures in PowerPoint.
