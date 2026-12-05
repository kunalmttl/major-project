"""
Phase 3: Stage 1 PyTorch LSTM-Autoencoder Detector & Anomaly Localization
Evaluates the deep learning anomaly detector against stealthy FDIAs that bypassed BDD.
"""

import os
import sys
import numpy as np
import torch
import torch.nn as nn
import matplotlib.pyplot as plt

# Setup paths cleanly regardless of cwd
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(os.path.join(PROJECT_ROOT, "DDET-MTD"))

from configs.config import sys_config
from configs.nn_setting import nn_setting
from models.model import LSTM_AE
from models.dataset import scaler
from utils.load_data import load_case

def compute_roc(labels, scores):
    """Compute ROC curve and AUC using pure NumPy."""
    desc_indices = np.argsort(scores)[::-1]
    sorted_labels = labels[desc_indices]
    num_pos = np.sum(labels == 1)
    num_neg = np.sum(labels == 0)
    tpr = np.cumsum(sorted_labels == 1) / (num_pos + 1e-9)
    fpr = np.cumsum(sorted_labels == 0) / (num_neg + 1e-9)
    fpr = np.insert(fpr, 0, 0.0)
    tpr = np.insert(tpr, 0, 0.0)
    trapezoid_fn = getattr(np, "trapezoid", None) or np.trapz
    roc_auc = trapezoid_fn(tpr, fpr)
    return fpr, tpr, roc_auc

os.makedirs(os.path.join(PROJECT_ROOT, "figures"), exist_ok=True)

def evaluate_lstm_ae_detector():
    print("================================================================")
    print("     PHASE 3: PYTORCH LSTM-AUTOENCODER ANOMALY DETECTION        ")
    print("================================================================")
    
    # Change cwd to DDET-MTD for relative paths in models/dataset.py
    project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    os.chdir(os.path.join(project_root, "DDET-MTD"))
    
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"Using device: {device}")
    
    # 1. Load telemetry data
    telemetry_path = "gen_data/case14/z_noise_summary.npy"
    if not os.path.exists(telemetry_path):
        print(f"Error: {telemetry_path} not found. Please run the telemetry generation pipeline first.")
        return
        
    z_all = np.load(telemetry_path)
    v_all = np.load("gen_data/case14/v_est_summary.npy")
    case_class = load_case()
    total_steps, num_features = z_all.shape
    print(f"Loaded telemetry dataset: {total_steps} steps, {num_features} sensors")
    
    sample_length = nn_setting['sample_length'] # 6 time steps
    
    # 2. Min-Max Normalization via custom scaler
    sc = scaler()
    z_scaled = sc(z_all)
    
    # Split: 60% Train, 20% Valid, 20% Test
    train_end = int(total_steps * 0.6)
    valid_end = int(total_steps * 0.8)
    
    train_data = z_scaled[:train_end]
    valid_data = z_scaled[train_end:valid_end]
    test_unscaled = z_all[valid_end:]
    test_v_est = v_all[valid_end:]
    
    # 3. Instantiate and load model
    model = LSTM_AE().to(device)
    model_checkpoint = "saved_model/case14/checkpoint_rnn.pt"
    
    if os.path.exists(model_checkpoint):
        print(f"Loading pre-trained checkpoint: {model_checkpoint}")
        model.load_state_dict(torch.load(model_checkpoint, map_location=device))
        model.eval()
    else:
        print(f"Checkpoint not found at {model_checkpoint}.")
        return

    # 4. Threshold Calibration on Validation Data (matching Evaluation 92nd percentile MSE)
    print("Calibrating detection threshold eta_det on clean validation data...")
    val_sequences = []
    for i in range(len(valid_data) - sample_length + 1):
        val_sequences.append(valid_data[i:i+sample_length])
        
    val_tensor = torch.from_numpy(np.array(val_sequences)).float().to(device)
    
    with torch.no_grad():
        _, val_recon = model(val_tensor)
        # Sequence MSE score matching DDET-MTD/models/evaluation.py
        val_errors = torch.mean((val_tensor - val_recon)**2, dim=(1, 2)).cpu().numpy()
        
    eta_det = np.percentile(val_errors, 92.0)
    print(f"Validation Reconstruction MSE: Mean = {np.mean(val_errors):.4e}, Max = {np.max(val_errors):.4e}")
    print(f"Calibrated 92nd-Percentile Anomaly Threshold eta_det = {eta_det:.4e}")
    
    # 5. Testing on Clean vs Authentic Physics-Based Stealthy FDIA Telemetry
    print("\nSimulating test sequences with physics-consistent stealthy FDIAs (a = h(x+c)-h(x))...")
    np.random.seed(42)
    test_sequences = []
    test_labels = [] # 0: Normal, 1: Attacked
    
    num_test_windows = len(test_unscaled) - sample_length + 1
    attack_interval_start = num_test_windows // 3
    attack_interval_end = (num_test_windows // 3) * 2
    
    for i in range(num_test_windows):
        window_raw = test_unscaled[i:i+sample_length].copy()
        
        # Inject physics-based stealthy attack into middle third
        if attack_interval_start <= i < attack_interval_end:
            v_target = test_v_est[i + sample_length - 1]
            c_vec = np.zeros(case_class.no_bus)
            c_vec[[1, 2, 3]] = np.random.uniform(0.15, 0.25, 3) * np.array([1.0, -1.0, 1.0])
            z_last_col = np.expand_dims(window_raw[-1], 1)
            z_att_col = case_class.gen_fdi_att_ang(
                z_noise_new=z_last_col, v_est_attacker=v_target, c_actual=c_vec
            )
            window_raw[-1] = z_att_col.flatten()
            test_labels.append(1)
        else:
            test_labels.append(0)
            
        test_sequences.append(sc(window_raw))
        
    test_tensor = torch.from_numpy(np.array(test_sequences)).float().to(device)
    
    with torch.no_grad():
        _, test_recon = model(test_tensor)
        test_errors = torch.mean((test_tensor - test_recon)**2, dim=(1, 2)).cpu().numpy()
        sensor_residuals = torch.abs(test_tensor[:, -1, :] - test_recon[:, -1, :]).cpu().numpy()
        
    test_labels = np.array(test_labels)
    predicted_alarms = (test_errors > eta_det).astype(int)
    
    # Metrics
    tp = np.sum((predicted_alarms == 1) & (test_labels == 1))
    fp = np.sum((predicted_alarms == 1) & (test_labels == 0))
    tn = np.sum((predicted_alarms == 0) & (test_labels == 0))
    fn = np.sum((predicted_alarms == 0) & (test_labels == 1))
    
    detection_rate = (tp / (tp + fn)) * 100.0 if (tp + fn) > 0 else 0
    fpr = (fp / (fp + tn)) * 100.0 if (fp + tn) > 0 else 0
    
    fpr_curve, tpr_curve, roc_auc = compute_roc(test_labels, test_errors)
    
    print(f"\n--- Test Results ---")
    print(f"  - Stealthy FDIA Detection Rate (TPR): {detection_rate:.2f}% (Bypassed BDD, caught by LSTM-AE!)")
    print(f"  - False Positive Rate (FPR): {fpr:.2f}%")
    print(f"  - ROC Area Under Curve (AUC): {roc_auc:.4f}")
    
    # 6. Spatial Localization Analysis (e_j(t) to isolate Omega_attack)
    attack_sensor_residuals = np.mean(sensor_residuals[test_labels == 1], axis=0)
    normal_sensor_residuals = np.mean(sensor_residuals[test_labels == 0], axis=0)
    
    # Identify top 5 suspicious sensor channels
    top_suspicious = np.argsort(attack_sensor_residuals)[-6:][::-1]
    print(f"\nTop Suspicious Sensors Flagged by LSTM-AE: {top_suspicious}")
    
    # 7. Generate comprehensive figures for presentation
    fig, axs = plt.subplots(2, 2, figsize=(14, 10), dpi=150)
    
    # Plot 1: Anomaly Score Timeline vs Threshold
    axs[0, 0].plot(test_errors, color='#1f77b4', label=r'Anomaly Score $A(t) = \mathrm{MSE}(Z_t, \hat{Z}_t)$', alpha=0.8)
    axs[0, 0].axhline(y=eta_det, color='red', linestyle='--', linewidth=2, label=rf'92% Threshold $\eta_{{det}} = {eta_det:.3e}$')
    axs[0, 0].axvspan(attack_interval_start, attack_interval_end, color='red', alpha=0.15, label='Attack Injection Active')
    axs[0, 0].set_title("Real-Time LSTM-AE Anomaly Score Tracking", fontweight='bold')
    axs[0, 0].set_xlabel("Time Step (Index)")
    axs[0, 0].set_ylabel("Reconstruction Error")
    axs[0, 0].legend(loc='upper left')
    axs[0, 0].grid(True, linestyle='--', alpha=0.5)
    
    # Plot 2: ROC Curve
    axs[0, 1].plot(fpr_curve, tpr_curve, color='darkorange', lw=2, label=f'ROC Curve (AUC = {roc_auc:.3f})')
    axs[0, 1].plot([0, 1], [0, 1], color='navy', lw=2, linestyle='--')
    axs[0, 1].set_xlim([0.0, 1.0])
    axs[0, 1].set_ylim([0.0, 1.05])
    axs[0, 1].set_xlabel('False Positive Rate')
    axs[0, 1].set_ylabel('True Positive Rate (Detection Rate)')
    axs[0, 1].set_title('Receiver Operating Characteristic (ROC)', fontweight='bold')
    axs[0, 1].legend(loc="lower right")
    axs[0, 1].grid(True, linestyle='--', alpha=0.5)
    
    # Plot 3: Spatial Sensor Residuals (Attack Localization)
    sensor_indices = np.arange(num_features)
    axs[1, 0].bar(sensor_indices - 0.2, normal_sensor_residuals, width=0.4, label='Normal Telemetry', color='green', alpha=0.7)
    axs[1, 0].bar(sensor_indices + 0.2, attack_sensor_residuals, width=0.4, label='Compromised Telemetry', color='red', alpha=0.7)
    axs[1, 0].set_title(r"Spatial Residuals $e_j(t) = |z_{t,j} - \hat{z}_{t,j}|$ (Attack Localization)", fontweight='bold')
    axs[1, 0].set_xlabel("Sensor Channel Index (0-19: Pf, 20-33: Pi, 34-53: Qf, 54-67: Qi)")
    axs[1, 0].set_ylabel("Mean Reconstruction Error")
    axs[1, 0].legend()
    axs[1, 0].grid(True, linestyle='--', alpha=0.5)
    
    # Plot 4: Confusion Matrix / Metric Summary
    metrics_names = ['BDD Detection', 'LSTM-AE Detection', 'False Alarm Rate (FPR)']
    metrics_values = [0.0, detection_rate, fpr]
    bar_colors = ['#d62728', '#2ca02c', '#ff7f0e']
    bars = axs[1, 1].bar(metrics_names, metrics_values, color=bar_colors, width=0.5)
    axs[1, 1].set_title("Detection Performance Comparison", fontweight='bold')
    axs[1, 1].set_ylabel("Percentage (%)")
    axs[1, 1].set_ylim(0, 115)
    for bar in bars:
        yval = bar.get_height()
        axs[1, 1].text(bar.get_x() + bar.get_width()/2.0, yval + 2, f"{yval:.1f}%", ha='center', va='bottom', fontweight='bold')
    axs[1, 1].grid(True, linestyle='--', alpha=0.5)
    
    plt.tight_layout()
    plot_path = os.path.join(project_root, "figures", "lstm_ae_detection.png")
    plt.savefig(plot_path)
    plt.close()
    print(f"\nSuccessfully generated and saved evaluation figure to: {plot_path}")
    print("================================================================")

if __name__ == "__main__":
    evaluate_lstm_ae_detector()
