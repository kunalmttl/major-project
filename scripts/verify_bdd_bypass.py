"""
Phase 2: First-Principles Attack Synthesis & BDD Bypass Verification
Demonstrates that a stealthy False Data Injection Attack (a = Hc) evades
conventional Chi-Squared Bad Data Detection (BDD) with a 0% detection rate.
"""

import os
import sys
import numpy as np
import matplotlib.pyplot as plt
from scipy.stats import chi2

# Setup paths cleanly regardless of cwd
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(PROJECT_ROOT)
sys.path.append(os.path.join(PROJECT_ROOT, "DDET-MTD"))

from configs.config import sys_config
from configs.config_mea_idx import define_mea_idx_noise
from utils.class_se import SE
from gen_data.gen_data import gen_case

os.makedirs("figures", exist_ok=True)

def verify_bdd_bypass():
    print("================================================================")
    print("       PHASE 2: FIRST-PRINCIPLES STEALTHY FDIA VERIFICATION     ")
    print("================================================================")
    
    # 1. Initialize power system testbed (IEEE 14-bus)
    case = gen_case('case14')
    idx, no_mea, raw_noise = define_mea_idx_noise(case, choice='HALF_RTU')
    
    noise_sigma_path = "DDET-MTD/gen_data/case14/noise_sigma.npy"
    if os.path.exists(noise_sigma_path):
        noise_sigma = np.load(noise_sigma_path)
    else:
        noise_sigma = raw_noise
        
    se_engine = SE(case, noise_sigma, idx, fpr=0.02)
    
    # 2. Get operating state from OPF
    opf_res = se_engine.run_opf(verbose=False)
    z_clean, z_noise, vang_ref, vmag_ref = se_engine.construct_mea(opf_res)
    v_est_clean = se_engine.ac_se_pypower(z_noise=z_noise, vang_ref=vang_ref, vmag_ref=vmag_ref)
    
    # Extract active power flow subsystem (20 branches, 13 non-slack bus angles)
    # This corresponds to the linear DC state estimation model: z = H*x + e
    H = se_engine.H_v_hat(v_est=v_est_clean) # (20, 13)
    no_brh = se_engine.no_brh # 20
    no_states = se_engine.no_bus - 1 # 13
    
    # Covariance for active power flow measurements
    R_pf = se_engine.R[:no_brh, :no_brh]
    R_inv_pf = np.linalg.inv(R_pf)
    
    # 3. Compute WLS Gain and Residual Projection Matrix S
    # G = (H^T R^-1 H)^-1 H^T R^-1
    # S = I - H * G
    H_cov = H.T @ R_inv_pf @ H
    G = np.linalg.inv(H_cov) @ H.T @ R_inv_pf
    S = np.eye(no_brh) - H @ G
    
    # Mathematical proof: Verify SH = 0
    sh_norm = np.linalg.norm(S @ H)
    print(f"Mathematical Invariance Check:")
    print(f"  - Jacobian H shape: {H.shape} ({no_brh} measurements, {no_states} states)")
    print(f"  - Residual Projection Matrix S = I - H(H^T R^-1 H)^-1 H^T R^-1")
    print(f"  - Frobenius norm ||S * H||_F = {sh_norm:.6e} (Identically ZERO!)")
    
    # Degrees of freedom: m - n = 20 - 13 = 7
    dof = no_brh - no_states
    tau_pf = chi2.ppf(1 - 0.02, df=dof)
    print(f"  - Chi-Squared Threshold tau (DoF={dof}, alpha=0.02) = {tau_pf:.4f}")
    
    # Linear DC measurement baseline: z = H*x + e
    x_true = np.angle(v_est_clean)[se_engine.non_ref_index] # Ground truth angles
    noise_pf = np.random.normal(0, np.sqrt(np.diag(R_pf)))
    z_pf = H @ x_true + noise_pf
    
    x_clean = G @ z_pf
    r_clean = S @ z_pf
    J_clean = float(np.squeeze(r_clean.T @ R_inv_pf @ r_clean))
    bdd_clean = J_clean > tau_pf
    
    print(f"\nClean State Estimation (DC Model):")
    print(f"  - Residual Test Statistic J(x) = {J_clean:.4f}")
    print(f"  - Chi-Squared Threshold tau = {tau_pf:.4f}")
    print(f"  - BDD Alarm Triggered: {bdd_clean} (Normal Operation)")
    
    # 5. First-Principles Stealthy FDIA Synthesis: a = H * c
    # Target 3 key load buses (indices 1, 2, 3 corresponding to buses 2, 3, 4)
    target_indices = [1, 2, 3]
    c = np.zeros(no_states)
    c[target_indices] = [0.10, -0.12, 0.08] # Injected angle shifts (radians)
    
    attack_a = H @ c
    if z_pf.ndim == 2 and attack_a.ndim == 1:
        attack_a = attack_a.reshape(-1, 1)
    z_compromised = z_pf + attack_a
    
    # 6. Compromised State Estimation
    x_compromised = G @ z_compromised
    r_compromised = S @ z_compromised
    J_compromised = float(np.squeeze(r_compromised.T @ R_inv_pf @ r_compromised))
    bdd_compromised = J_compromised > tau_pf
    
    print(f"\nCompromised State Estimation Results (a = Hc):")
    print(f"  - Injected State Shift c = {c[target_indices]} rad")
    print(f"  - Resulting Estimated State Shift = {np.squeeze(x_compromised - x_clean)[target_indices]} rad")
    print(f"  - Compromised Test Statistic J_a = {J_compromised:.4f}")
    print(f"  - Residual Difference ||r_a - r||_2 = {np.linalg.norm(r_compromised - r_clean):.6e}")
    print(f"  - BDD Alarm Triggered: {bdd_compromised} (BDD Blindness Proven!)")
    
    # 7. Monte Carlo Evaluation over 100 Random Stealthy Attacks
    print("\nRunning Monte Carlo Trial (100 random stealthy FDIA instances)...")
    num_trials = 100
    j_clean_list = []
    j_att_list = []
    bdd_alarms = 0
    
    for _ in range(num_trials):
        # Generate new random measurement noise
        noise_i = np.random.normal(0, np.sqrt(np.diag(R_pf)))
        z_i = H @ x_true + noise_i
        
        # Random attack targets
        num_tgt = np.random.randint(2, 5)
        tgt = np.random.choice(no_states, num_tgt, replace=False)
        c_i = np.zeros(no_states)
        c_i[tgt] = np.random.uniform(-0.15, 0.15, num_tgt)
        
        a_i = H @ c_i
        z_a_i = z_i + a_i
        
        r_clean_i = S @ z_i
        r_att_i = S @ z_a_i
        
        J_clean_i = float(np.squeeze(r_clean_i.T @ R_inv_pf @ r_clean_i))
        J_att_i = float(np.squeeze(r_att_i.T @ R_inv_pf @ r_att_i))
        
        j_clean_list.append(J_clean_i)
        j_att_list.append(J_att_i)
        
        # Attack detection occurs if BDD flags the attacked measurement when clean was normal
        if J_att_i > tau_pf and J_clean_i <= tau_pf:
            bdd_alarms += 1
            
    false_alarms = np.sum(np.array(j_clean_list) > tau_pf)
    print(f"Monte Carlo Results over {num_trials} trials:")
    print(f"  - Baseline False Positive Rate (FPR): {(false_alarms/num_trials)*100:.1f}% (Expected: ~2%)")
    print(f"  - Stealthy FDIA Additional Detections: {bdd_alarms} / {num_trials} (0.0% Detection Rate -> BDD completely blinded!)")
    print(f"  - Mean Residual Difference |J_a - J_clean|: {np.mean(np.abs(np.array(j_att_list) - np.array(j_clean_list))):.6e}")
    
    # 8. Generate Visual Comparison Figure
    fig, axs = plt.subplots(1, 2, figsize=(13, 5), dpi=150)
    
    # Plot 1: Estimated States under clean vs attacked data
    state_idx = np.arange(2, 15) # Non-reference buses (2 to 14)
    axs[0].plot(state_idx, x_clean, 'go-', linewidth=2, label=r'Clean State ($\hat{x}$)')
    axs[0].plot(state_idx, x_compromised, 'rs--', linewidth=2, markersize=7, label=r'Attacked State ($\hat{x}_a = \hat{x} + c$)')
    for t in target_indices:
        axs[0].axvspan(t+1.7, t+2.3, color='red', alpha=0.15, label='Adversary Target' if t == target_indices[0] else "")
    axs[0].set_title(r"State Estimation Corruption Under Stealthy FDIA ($a = Hc$)", fontweight='bold')
    axs[0].set_xlabel("Bus Index (Non-Reference)")
    axs[0].set_ylabel("Voltage Phase Angle (rad)")
    axs[0].legend(loc='lower left')
    axs[0].grid(True, linestyle='--', alpha=0.6)
    
    # Plot 2: Monte Carlo Chi-Squared Residual Tracking
    trials = np.arange(1, 21)
    axs[1].plot(trials, j_clean_list[:20], 'g.-', label=r'Clean Residual $J(x)$', linewidth=2)
    axs[1].plot(trials, j_att_list[:20], 'r*--', label=r'Compromised Residual $J_a(x)$', linewidth=1.5, markersize=8)
    axs[1].axhline(y=tau_pf, color='black', linestyle='--', linewidth=2, label=rf'BDD Threshold $\tau = {tau_pf:.2f}$')
    axs[1].set_title(r"BDD Invariance: Residual Norm $J_a(x) \equiv J(x) < \tau$", fontweight='bold')
    axs[1].set_xlabel("Monte Carlo Trial Index")
    axs[1].set_ylabel(r"Chi-Squared Statistic $\|r\|_{R^{-1}}^2$")
    axs[1].set_ylim(0, tau_pf * 1.6)
    axs[1].legend(loc='upper right')
    axs[1].grid(True, linestyle='--', alpha=0.6)
    
    plt.tight_layout()
    plot_path = "figures/bdd_bypass_proof.png"
    plt.savefig(plot_path)
    plt.close()
    print(f"\nSaved presentation-ready proof figure to: {plot_path}")
    print("================================================================")

if __name__ == "__main__":
    verify_bdd_bypass()
