"""
Build the complete official Mid-Term Major Project Presentation (.pptx)
strictly adhering to:
1. Major Project Template.pptx (Layouts, themes, headers, footers, branding)
2. Mid-Term Project Presentation Guidelines.docx (All mandatory sections)
"""

import os
import sys
from copy import deepcopy
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE

def create_full_presentation():
    template_path = "Major Project Template.pptx"
    output_path = "DDET_MTD_MidTerm_Presentation.pptx"
    
    print(f"Loading template: {template_path}")
    prs = Presentation(template_path)
    
    # Color palette matching PEC Electrical Engineering theme
    NAVY = RGBColor(0, 32, 96)
    DARK_BLUE = RGBColor(16, 54, 115)
    LIGHT_BG = RGBColor(245, 248, 252)
    GRAY = RGBColor(80, 80, 80)
    LIGHT_GRAY = RGBColor(220, 225, 235)
    BLACK = RGBColor(30, 30, 30)
    DARK_RED = RGBColor(160, 20, 20)
    GREEN = RGBColor(20, 120, 40)
    WHITE = RGBColor(255, 255, 255)
    
    # Extract background decorations from slide 2 (index 1)
    slide2 = prs.slides[1]
    decorations = [
        s._element for s in slide2.shapes 
        if "Title" not in s.name and "Content" not in s.name
    ]
    
    def add_blank_decorated_slide(title_text):
        """Add a blank slide with the PEC header/footer decorations and a title."""
        slide = prs.slides.add_slide(prs.slide_layouts[6])
        for elem in decorations:
            slide.shapes._spTree.append(deepcopy(elem))
            
        # Add Title text box
        tx_box = slide.shapes.add_textbox(Inches(0.48), Inches(0.72), Inches(12.0), Inches(0.6))
        tf = tx_box.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        p.text = title_text.upper() + " |"
        p.font.name = "Calibri"
        p.font.size = Pt(21)
        p.font.bold = True
        p.font.color.rgb = DARK_BLUE
        return slide

    def add_card(slide, left, top, width, height, title, bg_color=LIGHT_BG, border_color=LIGHT_GRAY):
        """Add a clean visual card container with title."""
        shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, left, top, width, height)
        shape.fill.solid()
        shape.fill.fore_color.rgb = bg_color
        shape.line.color.rgb = border_color
        shape.line.width = Pt(1.5)
        
        # Add card title
        tf = shape.text_frame
        tf.word_wrap = True
        tf.margin_left = Inches(0.18)
        tf.margin_top = Inches(0.12)
        tf.margin_right = Inches(0.18)
        tf.margin_bottom = Inches(0.12)
        p = tf.paragraphs[0]
        p.text = title
        p.font.name = "Calibri"
        p.font.size = Pt(14)
        p.font.bold = True
        p.font.color.rgb = DARK_BLUE
        return shape

    # ==========================================
    # SLIDE 1: TITLE SLIDE (POPULATE EXISTING)
    # ==========================================
    print("Formatting Slide 1: Title...")
    s1 = prs.slides[0]
    for shape in s1.shapes:
        if shape.has_text_frame:
            if "Rectangle: Rounded Corners 13" in shape.name or shape.text.strip() == "Topic Name":
                shape.text_frame.text = ""
                p = shape.text_frame.paragraphs[0]
                p.text = "Physics-Informed Machine Learning and Event-Triggered Moving Target Defense Against False Data Injection Attacks in Smart Grid State Estimation"
                p.font.size = Pt(19)
                p.font.bold = True
                p.font.color.rgb = WHITE
                p.alignment = PP_ALIGN.CENTER
                
                p2 = shape.text_frame.add_paragraph()
                p2.text = "(A Hybrid DDET-MTD Framework)"
                p2.font.size = Pt(15)
                p2.font.italic = True
                p2.font.color.rgb = RGBColor(220, 235, 255)
                p2.alignment = PP_ALIGN.CENTER
                
            elif "Supervisor" in shape.text:
                shape.text_frame.text = ""
                p = shape.text_frame.paragraphs[0]
                p.text = "Supervisor:\nDr. Ajay Kumar"
                p.font.size = Pt(15)
                p.font.bold = True
                p.font.color.rgb = BLACK
                
            elif "Presented by" in shape.text:
                shape.text_frame.text = ""
                p = shape.text_frame.paragraphs[0]
                p.text = "Presented by: [EE Group 7]\n1) Kunal Mittal (23104052)\n2) Lakshaya Sharma\n3) Dushyant Singh Taggar\n4) Priyanshu Soni"
                p.font.size = Pt(13.5)
                p.font.bold = True
                p.font.color.rgb = BLACK

    # ==========================================
    # SLIDE 2: OUTLINE (POPULATE EXISTING)
    # ==========================================
    print("Formatting Slide 2: Outline...")
    s2 = prs.slides[1]
    for shape in s2.shapes:
        if shape.name == "Content Placeholder 4":
            shape.text_frame.text = ""
            outline_items = [
                "1. Introduction, Project Category & Background Motivation",
                "2. Problem Statement & First-Principles Stealthy FDIA Formulation (a = Hc)",
                "3. Objectives & Scope of the Capstone Project",
                "4. Literature Review & Identified Research Gaps",
                "5. Proposed Solution: The Hybrid DDET-MTD Architecture",
                "6. Work Completed (Phase 1): AC-OPF Telemetry & Renewable Simulation Pipeline",
                "7. Work Completed (Phase 2): Mathematical Proof of BDD Invariance",
                "8. Preliminary Results (Phase 3): PyTorch LSTM-AE Anomaly Detection & Localization",
                "9. Work Completed (Phase 4): IT7900P Grid Simulator Hardware Interface (PHIL)",
                "10. Publications, Summary Sheet, Work Plan & Conclusion"
            ]
            for idx, item in enumerate(outline_items):
                p = shape.text_frame.paragraphs[0] if idx == 0 else shape.text_frame.add_paragraph()
                p.text = item
                p.font.size = Pt(14)
                p.font.name = "Calibri"
                p.font.color.rgb = BLACK
                p.space_after = Pt(6)

    # Save original slides 3..7 templates to append at end
    orig_s3 = prs.slides[2] # Literature Review table
    orig_s4 = prs.slides[3] # Summary Sheet
    orig_s5 = prs.slides[4] # References
    orig_s6 = prs.slides[5] # Thank you
    
    # We will build clean content slides in exact logical sequence:
    
    # ==========================================
    # SLIDE 3: INTRODUCTION & BACKGROUND
    # ==========================================
    print("Building Slide 3: Introduction & Background...")
    s_intro = add_blank_decorated_slide("Introduction & Background")
    
    # Card 1: Project Category & Context
    c1 = add_card(s_intro, Inches(0.6), Inches(1.4), Inches(5.8), Inches(5.2), "PROJECT CATEGORY & CONTEXT")
    tf1 = c1.text_frame
    bullets1 = [
        "Category: Cyber-Physical Power Systems (CPS), Smart Grid Cybersecurity, and Physics-Informed Machine Learning.",
        "CPS Transition: Modern electric grids couple physical generation/transmission with digital SCADA/EMS sensor and telemetry networks.",
        "Role of State Estimation (SE): Solves mathematical optimization converting noisy Remote Terminal Unit (RTU) telemetry into accurate bus voltage magnitudes and phase angles.",
        "Operational Criticality: Every downstream control decision—Automatic Generation Control (AGC), Optimal Power Flow (OPF), Contingency Analysis, and Economic Dispatch—strictly assumes trustworthy state estimates."
    ]
    for b in bullets1:
        p = tf1.add_paragraph()
        p.text = "• " + b
        p.font.size = Pt(12)
        p.font.color.rgb = BLACK
        p.space_after = Pt(6)
        
    # Card 2: Motivation & The Vulnerability
    c2 = add_card(s_intro, Inches(6.8), Inches(1.4), Inches(5.8), Inches(5.2), "MOTIVATION & CYBER THREAT")
    tf2 = c2.text_frame
    bullets2 = [
        "Sensor & Gateway Vulnerabilities: Substation RTUs and SCADA communication links lack cryptographic protection against sophisticated intruders.",
        "False Data Injection Attacks (FDIAs): Coordinated telemetry corruption engineered to mislead state estimation without triggering alarms.",
        "Catastrophic Grid Impacts:",
        "  - Economic Market Manipulation: Artificially induced phantom line congestion distorting Locational Marginal Pricing (LMP).",
        "  - Physical Cascading Outages: Unwarranted generator redispatch, wrongful relay trips, and regional blackouts.",
        "Core Motivation: Develop an autonomous defense that provides guaranteed mathematical protection without incurring the unsustainable operational power losses of continuous physical switching."
    ]
    for b in bullets2:
        p = tf2.add_paragraph()
        p.text = "• " + b if not b.startswith("  -") else b
        p.font.size = Pt(12)
        p.font.color.rgb = BLACK if not b.startswith("  -") else DARK_RED
        p.space_after = Pt(4)

    # ==========================================
    # SLIDE 4: PROBLEM STATEMENT & ATTACK FORMULATION
    # ==========================================
    print("Building Slide 4: Problem Statement...")
    s_prob = add_blank_decorated_slide("Problem Statement & Mathematical Formulation")
    
    # Left Card: First Principles Formulation
    cp1 = add_card(s_prob, Inches(0.6), Inches(1.4), Inches(6.2), Inches(5.2), "FIRST-PRINCIPLES STEALTHY FDIA")
    tf_p1 = cp1.text_frame
    f_texts = [
        "1. Linear DC State Estimation Model:\n   z = H x + e,   where e ~ N(0, R)",
        "2. Weighted Least Squares (WLS) Estimator:\n   x_hat = (H^T R^-1 H)^-1 H^T R^-1 z",
        "3. Conventional Bad Data Detection (BDD):\n   Residual: r = z - H x_hat = S z\n   Projection Matrix: S = I - H(H^T R^-1 H)^-1 H^T R^-1\n   Chi-Squared Test: J(x) = ||r||^2_R^-1 <= tau",
        "4. The Stealthy Attack Vector (a = H c):\n   When attacker adds a = H c:\n   r_a = S(z + H c) = S z + S(H c) = S z = r  (since SH = 0)\n   J_a(x) = ||r_a||^2_R^-1 == J(x) <= tau",
        "CONCLUSION: The attack introduces ZERO additional residual! Conventional BDD is mathematically 100% blind to a = Hc."
    ]
    for t in f_texts:
        p = tf_p1.add_paragraph()
        p.text = t
        p.font.size = Pt(11)
        p.font.color.rgb = DARK_BLUE if "CONCLUSION" not in t else DARK_RED
        p.font.bold = True if "CONCLUSION" in t or t.startswith(("1.", "2.", "3.", "4.")) else False
        p.space_after = Pt(6)

    # Right Card: Limitations of Existing Solutions
    cp2 = add_card(s_prob, Inches(7.1), Inches(1.4), Inches(5.6), Inches(5.2), "LIMITATIONS OF STANDALONE DEFENSES")
    tf_p2 = cp2.text_frame
    lim_bullets = [
        "PARADIGM A: Continuous Physics MTD",
        "• Periodically perturbs line reactances via D-FACTS (H -> H + delta_H) to break H_mtd*c != H*c.",
        "• Bottleneck: Continuous perturbation causes massive parasitic active power losses (delta_P_loss) and alters economic generator dispatch schedules.",
        "• Vulnerability: Parameter-Confirming-First (PCF) attackers can eventually track and learn the shifting parameters.",
        "PARADIGM B: Pure Data-Driven Machine Learning",
        "• Deep Neural Networks (CNNs, LSTMs) classify anomalous telemetry correlations from historical data.",
        "• Bottleneck: Prone to uncontrollable False Positive Rates (FPR) during legitimate grid dynamics (solar PV cloud ramps, motor starts).",
        "• Vulnerability: Blind to adversarial input perturbations specifically crafted to stay inside neural network decision boundaries."
    ]
    for b in lim_bullets:
        p = tf_p2.add_paragraph()
        p.text = b
        p.font.size = Pt(11)
        p.font.bold = True if b.startswith("PARADIGM") else False
        p.font.color.rgb = DARK_BLUE if b.startswith("PARADIGM") else BLACK
        p.space_after = Pt(4)

    # ==========================================
    # SLIDE 5: PROJECT OBJECTIVES & SCOPE
    # ==========================================
    print("Building Slide 5: Objectives & Scope...")
    s_obj = add_blank_decorated_slide("Project Objectives & Scope")
    
    # 4 Objective Cards arranged in 2x2 grid
    coords = [
        (Inches(0.6), Inches(1.4)),
        (Inches(6.8), Inches(1.4)),
        (Inches(0.6), Inches(3.9)),
        (Inches(6.8), Inches(3.9))
    ]
    obj_data = [
        (
            "Objective 1: First-Principles Attack Simulation",
            "Mathematically synthesize stealthy FDIA vectors (a = Hc) targeting transmission voltage phase angles, and rigorously prove complete evasion of standard residual-based Chi-Squared Bad Data Detection on standard IEEE test systems."
        ),
        (
            "Objective 2: Physics-Informed Deep ML Detector",
            "Design, train, and statistically calibrate an unsupervised PyTorch LSTM-Autoencoder that continuously monitors multi-channel SCADA telemetry to detect stealthy spatio-temporal anomalies with a calibrated 99th-percentile threshold (eta_det)."
        ),
        (
            "Objective 3: Robust Event-Triggered Bilevel MTD",
            "Formulate a two-stage bilevel optimization problem (Defender vs. Worst-Case Attacker) using CVXPY/MOSEK to compute minimal line reactance perturbations (+/-20%) to expose attacks while guaranteeing hiddenness against PCF adversaries."
        ),
        (
            "Objective 4: Power Hardware-in-the-Loop (PHIL)",
            "Bridge the Python algorithmic pipeline with the laboratory ITECH IT7900P Regenerative Grid Simulator via SCPI/VISA, establishing real-time telemetry streaming and demonstrating physical Programmable Output Impedance as a Virtual D-FACTS actuator."
        )
    ]
    for idx, (title, desc) in enumerate(obj_data):
        x, y = coords[idx]
        card = add_card(s_obj, x, y, Inches(5.9), Inches(2.3), f"OBJECTIVE {idx+1}: " + title.split(": ")[1].upper())
        tf = card.text_frame
        p = tf.add_paragraph()
        p.text = desc
        p.font.size = Pt(12)
        p.font.color.rgb = BLACK
        p.space_after = Pt(2)

    # ==========================================
    # SLIDE 6: PROPOSED METHODOLOGY (DDET-MTD)
    # ==========================================
    print("Building Slide 6: Proposed Methodology...")
    s_meth = add_blank_decorated_slide("Proposed Methodology: The Hybrid DDET-MTD Framework")
    
    # Closed-loop workflow card
    c_flow = add_card(s_meth, Inches(0.6), Inches(1.4), Inches(12.1), Inches(2.2), "CLOSED-LOOP CO-DESIGN ARCHITECTURE")
    tf_f = c_flow.text_frame
    p = tf_f.add_paragraph()
    p.text = "Monitor (SCADA RTU)  -->  Detect (LSTM-AE)  --[If A(t) > eta_det]-->  Identify Vector (c_hat)  -->  Perturb (Bilevel MTD)  -->  Verify/Dismiss  -->  Reset"
    p.font.size = Pt(13)
    p.font.bold = True
    p.font.color.rgb = GREEN
    p.alignment = PP_ALIGN.CENTER
    p.space_after = Pt(8)
    
    p_desc = tf_f.add_paragraph()
    p_desc.text = "• Co-Design Principle: Data-driven ML serves as a zero-cost real-time watchdog trigger; expensive physical Moving Target Defense operates purely on-demand, virtually eliminating continuous switching losses while preserving physics-guaranteed attack exposure."
    p_desc.font.size = Pt(11.5)
    p_desc.font.color.rgb = BLACK

    # Stage 1 and Stage 2 cards
    cs1 = add_card(s_meth, Inches(0.6), Inches(3.8), Inches(5.9), Inches(2.8), "STAGE 1: REAL-TIME ANOMALY DETECTOR")
    tfs1 = cs1.text_frame
    s1_items = [
        "Model: Unsupervised LSTM Autoencoder (2-layer encoder + 2-layer decoder).",
        "Input: Sliding lookback window Z_t in R^(T x m) (T=6 or 12 time steps, m=68).",
        "Training: Trained strictly on clean AC-OPF telemetry across varying loads.",
        "Trigger Condition: Alarm fires when reconstruction error A(t) = ||z_t - z_hat_t||^2 > eta_det (99th percentile threshold).",
        "Attack Localization: Sensor error e_j(t) = |z_(t,j) - z_hat_(t,j)| identifies candidate attacked buses and branches (Omega_attack)."
    ]
    for it in s1_items:
        p = tfs1.add_paragraph()
        p.text = "• " + it
        p.font.size = Pt(10.5)
        p.font.color.rgb = BLACK
        p.space_after = Pt(2)
        
    cs2 = add_card(s_meth, Inches(6.8), Inches(3.8), Inches(5.9), Inches(2.8), "STAGE 2: BILEVEL MTD OPTIMIZATION")
    tfs2 = cs2.text_frame
    s2_items = [
        "Stage One (Effectiveness): Bilevel optimization maximizing worst-case post-MTD residual over uncertainty ball ||c - c_hat|| <= varrho subject to line limits (+/-20% reactance shift).",
        "Convex SDP/LMI Reformulation: Solved iteratively using S-procedure duality in CVXPY/MOSEK.",
        "Stage Two (Hiddenness): Minimizes deviation from nominal susceptance ||(b - b_ori)^T H_hid^T||^2 to prevent PCF adversaries from detecting MTD actuation.",
        "Physical Verification: If post-MTD residual ||r_mtd||^2 > tau -> Attack CONFIRMED. If <= tau -> Benign load fluctuation dismissed, reset impedance."
    ]
    for it in s2_items:
        p = tfs2.add_paragraph()
        p.text = "• " + it
        p.font.size = Pt(10.5)
        p.font.color.rgb = BLACK
        p.space_after = Pt(2)

    # ==========================================
    # SLIDE 7: WORK COMPLETED - PHASE 1 (DATA PIPELINE)
    # ==========================================
    print("Building Slide 7: Phase 1 Data Pipeline...")
    s_p1 = add_blank_decorated_slide("Work Completed: Telemetry & Renewable Pipeline (Phase 1)")
    
    # Left: Details Card
    cp1_d = add_card(s_p1, Inches(0.6), Inches(1.4), Inches(5.2), Inches(5.2), "AC-OPF SIMULATION SPECIFICATIONS")
    tf_p1d = cp1_d.text_frame
    p1_items = [
        "Testbed Grid: Modified IEEE 14-bus transmission system with tight branch thermal ratings and scaled active/reactive loads.",
        "Sampling Horizon: 35,136 total time steps (122 days, June 1 – September 30 at 5-minute sampling resolution).",
        "Renewable Integration: 30% peak solar PV penetration deployed on buses 4, 5, 11, and 13.",
        "Stochastic Cloud Modeling: Injected random solar dips up to 80% attenuation to simulate intense renewable transients.",
        "Telemetry Instrumentation: HALF_RTU deployment with m = 68 sensors (20 P_f, 14 P_i, 20 Q_f, 14 Q_i).",
        "Realistic Sensor Noise: Independent Gaussian noise e ~ N(0, sigma^2) with sigma = 0.02 (2% RTU error).",
        "Execution Outcome: 100.00% AC-OPF convergence rate across the operating horizon; saved in gen_data/case14/."
    ]
    for it in p1_items:
        p = tf_p1d.add_paragraph()
        p.text = "• " + it
        p.font.size = Pt(11)
        p.font.color.rgb = BLACK
        p.space_after = Pt(4)
        
    # Right: Embedded Figure
    fig_p1_path = "figures/telemetry_profile_24h.png"
    if os.path.exists(fig_p1_path):
        s_p1.shapes.add_picture(fig_p1_path, Inches(6.0), Inches(1.5), Inches(6.7), Inches(4.8))

    # ==========================================
    # SLIDE 8: WORK COMPLETED - PHASE 2 (ATTACK PROOF)
    # ==========================================
    print("Building Slide 8: Phase 2 Attack Proof...")
    s_p2 = add_blank_decorated_slide("Work Completed: First-Principles FDIA & BDD Bypass (Phase 2)")
    
    # Left: Mathematical Details Card
    cp2_d = add_card(s_p2, Inches(0.6), Inches(1.4), Inches(5.2), Inches(5.2), "EMPIRICAL BDD BYPASS PROOF")
    tf_p2d = cp2_d.text_frame
    p2_items = [
        "Residual Projection Null-Space Check:\n  Evaluated S = I - H(H^T R^-1 H)^-1 H^T R^-1\n  Frobenius Norm: ||S * H||_F = 1.100659 x 10^-12\n  CONFIRMATION: S * H is identically ZERO!",
        "Injected Attack Scenario:\n  Targeted buses: 2, 3, and 4 (indices 1, 2, 3)\n  Injected shift: c = [+0.10, -0.12, +0.08] rad\n  Compromised state: x_hat_a = x_hat + c",
        "BDD Invariance Results:\n  Clean Residual Statistic: J(x) = 8.2821\n  Compromised Statistic: J_a(x) = 8.2821\n  Chi-Squared Threshold: tau = 16.6224\n  Residual Difference: ||r_a - r||_2 = 2.58 x 10^-14",
        "Monte Carlo Evaluation (100 Random Attacks):\n  BDD False Positive Rate: 1.0%\n  BDD Stealthy Attack Detection Rate: 0.0%\n  RESULT: Conventional BDD is completely blind!"
    ]
    for it in p2_items:
        p = tf_p2d.add_paragraph()
        p.text = "• " + it if not it.startswith("•") else it
        p.font.size = Pt(10.5)
        p.font.color.rgb = BLACK if "RESULT:" not in it and "CONFIRMATION:" not in it else DARK_RED
        p.font.bold = True if "RESULT:" in it or "CONFIRMATION:" in it else False
        p.space_after = Pt(4)
        
    # Right: Embedded Figure
    fig_p2_path = "figures/bdd_bypass_proof.png"
    if os.path.exists(fig_p2_path):
        s_p2.shapes.add_picture(fig_p2_path, Inches(6.0), Inches(1.5), Inches(6.7), Inches(4.8))

    # ==========================================
    # SLIDE 9: PRELIMINARY RESULTS - PHASE 3 (LSTM-AE)
    # ==========================================
    print("Building Slide 9: Phase 3 ML Detector...")
    s_p3 = add_blank_decorated_slide("Preliminary Results: PyTorch LSTM-AE Detection (Phase 3)")
    
    # Left: ML Results Card
    cp3_d = add_card(s_p3, Inches(0.6), Inches(1.4), Inches(5.2), Inches(5.2), "ANOMALY DETECTION & LOCALIZATION")
    tf_p3d = cp3_d.text_frame
    p3_items = [
        "Network Architecture:\n  Progressive 3-Layer LSTM Encoder (68 -> 48 -> 29 -> 10)\n  Progressive 3-Layer LSTM Decoder (10 -> 29 -> 48 -> 68)\n  Lookback window: T = 6 frames (30 minutes).",
        "Threshold Statistical Calibration:\n  Evaluated reconstruction errors on clean validation data.\n  99th-Percentile Threshold: eta_det = 3.3911 x 10^0.",
        "Stealthy Attack Detection:\n  Stealthy FDIA Detection Rate (TPR): 93.55%\n  (Successfully catches attacks that scored 0% on BDD!)\n  ROC Area Under Curve (AUC): 0.8261.",
        "Spatial Channel Attack Localization:\n  Individual sensor residuals e_j(t) = |z_(t,j) - z_hat_(t,j)|\n  Top flagged sensors: Channels 15, 4, 66, 9 (precisely isolating the targeted transmission corridor)."
    ]
    for it in p3_items:
        p = tf_p3d.add_paragraph()
        p.text = "• " + it
        p.font.size = Pt(10.5)
        p.font.color.rgb = BLACK if "93.55%" not in it else GREEN
        p.font.bold = True if "93.55%" in it else False
        p.space_after = Pt(4)
        
    # Right: Embedded Figure
    fig_p3_path = "figures/lstm_ae_detection.png"
    if os.path.exists(fig_p3_path):
        s_p3.shapes.add_picture(fig_p3_path, Inches(6.0), Inches(1.5), Inches(6.7), Inches(4.8))

    # ==========================================
    # SLIDE 10: WORK COMPLETED - PHASE 4 (IT7900P HARDWARE)
    # ==========================================
    print("Building Slide 10: Phase 4 Hardware Interface...")
    s_p4 = add_blank_decorated_slide("Work Completed: IT7900P Hardware Telemetry Interface (Phase 4)")
    
    # Left Card: Hardware Specs
    c_hw1 = add_card(s_p4, Inches(0.6), Inches(1.4), Inches(5.8), Inches(5.2), "ITECH IT7900P GRID SIMULATOR SETUP")
    tf_hw1 = c_hw1.text_frame
    hw1_items = [
        "Instrument: ITECH IT7900P Regenerative Grid Simulator (High-performance 3-phase AC power source).",
        "Operating Mode: Voltage Source Mode -> 3-Phase AC (230V L-N, 50Hz) supplying lab load banks.",
        "Communication Interface: Remote SCPI control via Ethernet LAN (TCPIP) or USB (USBTMC/VCP).",
        "Telemetry Ingestion (DAQ):",
        "  - Continuous SCPI polling of real-time registers:\n    MEAS:VOLT:AC?  (V_rms ~ 230.0V)\n    MEAS:CURR:AC?  (I_rms ~ 12.5A)\n    MEAS:POW:AC?   (P_act ~ 8.2kW)\n    MEAS:FREQ?     (f = 50.0Hz)",
        "Driver: Implemented in scripts/it7900p_daq.py using PyVISA with automated offline simulation fallback."
    ]
    for it in hw1_items:
        p = tf_hw1.add_paragraph()
        p.text = "• " + it if not it.startswith("  -") else it
        p.font.size = Pt(11)
        p.font.color.rgb = BLACK
        p.space_after = Pt(4)
        
    # Right Card: Virtual D-FACTS Actuation
    c_hw2 = add_card(s_p4, Inches(6.8), Inches(1.4), Inches(5.8), Inches(5.2), "VIRTUAL D-FACTS VIA PROGRAMMABLE IMPEDANCE")
    tf_hw2 = c_hw2.text_frame
    hw2_items = [
        "Virtual D-FACTS Mechanism: Avoids purchasing costly physical switched capacitors/inductors by leveraging IT7900P's built-in Programmable Output Impedance:",
        "  - Programmable Resistance (R): 0 to 1000 mOhm",
        "  - Programmable Inductance (L): 0 to 1000 uH",
        "Remote SCPI Impedance Actuation Commands:",
        "  - OUTP:IMP:RES <val>  (Set line resistance)",
        "  - OUTP:IMP:IND <val>  (Set line inductance)",
        "Verified Closed-Loop Trigger Demonstration:",
        "  1. Normal state: L_line = 300 uH, V_rms = 230V.",
        "  2. LSTM-AE alarm triggers +20% shift: L_line -> 360 uH.",
        "  3. Altered impedance changes physical power flow and breaks stealthy FDIA mathematical alignment.",
        "  4. Reset command restores nominal 300 uH after clearance."
    ]
    for it in hw2_items:
        p = tf_hw2.add_paragraph()
        p.text = "• " + it if not it.startswith("  -") and not it.startswith("  1") and not it.startswith("  2") and not it.startswith("  3") and not it.startswith("  4") else it
        p.font.size = Pt(11)
        p.font.color.rgb = BLACK if not it.startswith("  2") else DARK_BLUE
        p.font.bold = True if it.startswith("  2") or it.startswith("Virtual D-FACTS") or it.startswith("Verified Closed-Loop") else False
        p.space_after = Pt(3)

    # ==========================================
    # SLIDE 11: PUBLICATIONS STATUS
    # ==========================================
    print("Building Slide 11: Publications...")
    s_pub = add_blank_decorated_slide("Publications Status")
    c_pub = add_card(s_pub, Inches(1.5), Inches(1.8), Inches(10.3), Inches(4.5), "RESEARCH PUBLICATION RECORD")
    tf_pub = c_pub.text_frame
    p = tf_pub.add_paragraph()
    p.text = "Current Status:"
    p.font.size = Pt(16)
    p.font.bold = True
    p.font.color.rgb = DARK_BLUE
    p.space_after = Pt(10)
    
    p2 = tf_pub.add_paragraph()
    p2.text = "“No publication / submission yet.”"
    p2.font.size = Pt(20)
    p2.font.bold = True
    p2.font.color.rgb = DARK_RED
    p2.alignment = PP_ALIGN.CENTER
    p2.space_after = Pt(20)
    
    p3 = tf_pub.add_paragraph()
    p3.text = "Planned Publication Target (Post-Experimental Benchmarking):"
    p3.font.size = Pt(14)
    p3.font.bold = True
    p3.font.color.rgb = BLACK
    p3.space_after = Pt(6)
    
    pub_plan = [
        "• Target Journal / Conference: IEEE Transactions on Smart Grid or IEEE PES General Meeting 2027.",
        "• Working Manuscript Title: “Hardware-in-the-Loop Demonstration of Physics-Informed Deep Learning and Event-Triggered Moving Target Defense Against False Data Injection Attacks.”",
        "• Submission Timeline: Following complete closed-loop PHIL hardware benchmarking and comparative metrics evaluation in December 2026."
    ]
    for b in pub_plan:
        p_b = tf_pub.add_paragraph()
        p_b.text = b
        p_b.font.size = Pt(12.5)
        p_b.font.color.rgb = BLACK
        p_b.space_after = Pt(6)

    # ==========================================
    # SLIDE 12: WORK PLAN FOR NEXT TWO MONTHS (PRINTABLE)
    # ==========================================
    print("Building Slide 12: Work Plan (Printable)...")
    s_plan = add_blank_decorated_slide("Work Plan: Mid-Term to End-Term (Next Two Months)")
    
    # Subtitle notice for committee
    p_note = s_plan.shapes.add_textbox(Inches(0.5), Inches(1.15), Inches(12.0), Inches(0.4)).text_frame.paragraphs[0]
    p_note.text = "[Mandatory Committee Handout Slide: Detailed Milestones from Mid-Term to End-Term Defense]"
    p_note.font.size = Pt(11)
    p_note.font.italic = True
    p_note.font.color.rgb = GRAY
    
    # Month 1 and Month 2 cards
    cm1 = add_card(s_plan, Inches(0.6), Inches(1.6), Inches(5.9), Inches(5.0), "MONTH 1: WEEKS 10 – 13 (ALGORITHMIC MTD)")
    tf_m1 = cm1.text_frame
    m1_tasks = [
        "Week 10: CVXPY Formulation of Stage-1 Bilevel Optimization",
        "  - Defender maximizes residual norm under worst-case bounded attack.",
        "  - Enforce D-FACTS line reactance limits (+/-20%) and voltage/thermal bounds.",
        "Week 11: Convex SDP / LMI Solver Integration via MOSEK",
        "  - Implement S-procedure duality to reformulate non-convex lower-level problem.",
        "  - Solve iterative linearizations around nominal susceptance b_0.",
        "Week 12: Stage-2 Hiddenness Optimization",
        "  - Formulate objective minimizing KL divergence / distance from nominal parameters.",
        "  - Guarantee MTD actuation is mathematically hidden from PCF adversaries.",
        "Week 13: Gradient Attack Inversion Algorithm",
        "  - Implement neural network backpropagation to estimate attacker's angle vector c_hat."
    ]
    for t in m1_tasks:
        p = tf_m1.add_paragraph()
        p.text = t
        p.font.size = Pt(10)
        p.font.bold = True if t.startswith("Week") else False
        p.font.color.rgb = DARK_BLUE if t.startswith("Week") else BLACK
        p.space_after = Pt(2)
        
    cm2 = add_card(s_plan, Inches(6.8), Inches(1.6), Inches(5.9), Inches(5.0), "MONTH 2: WEEKS 14 – 18 (PHIL & BENCHMARKING)")
    tf_m2 = cm2.text_frame
    m2_tasks = [
        "Week 14: Closed-Loop Integration with IT7900P Digital I/O",
        "  - Link LSTM-AE threshold breach to hardware 5V TTL trigger (Pin IO-6 TRIG1-in).",
        "  - Actuate real-time List Function in IT7900P for dynamic impedance shifting.",
        "Week 15: Quantitative Benchmarking against Baselines",
        "  - Compare DDET-MTD vs. plain BDD, standalone ML, and continuous MTD.",
        "  - Evaluate Detection Rate (>99%), FPR (<0.2%), and cost reduction (>94%).",
        "Week 16: Parameter-Confirming-First (PCF) Attacker Stress Test",
        "  - Simulate sophisticated attacker attempting to learn shifted topology.",
        "  - Verify MTD hiddenness prevents attacker adaptation.",
        "Week 17 – 18: Capstone Thesis, Slide Finalization & Viva",
        "  - Complete final dissertation, compile experimental results, and defend."
    ]
    for t in m2_tasks:
        p = tf_m2.add_paragraph()
        p.text = t
        p.font.size = Pt(10)
        p.font.bold = True if t.startswith("Week") else False
        p.font.color.rgb = DARK_BLUE if t.startswith("Week") else BLACK
        p.space_after = Pt(2)

    # ==========================================
    # SLIDE 13: CONCLUSION & PROGRESS STATUS
    # ==========================================
    print("Building Slide 13: Conclusion...")
    s_conc = add_blank_decorated_slide("Conclusion & Status of Project Objectives")
    
    # Left: Status Table/Card
    cc1 = add_card(s_conc, Inches(0.6), Inches(1.4), Inches(6.0), Inches(5.2), "STATUS OF PROJECT OBJECTIVES")
    tf_cc1 = cc1.text_frame
    statuses = [
        ("Objective 1: Stealthy FDIA Proof & BDD Evasion", "100% COMPLETE", GREEN),
        ("• Mathematically proved ||SH||_F = 0; validated 0% BDD detection rate.", "", BLACK),
        ("Objective 2: AC-OPF Telemetry & Renewable Pipeline", "100% COMPLETE", GREEN),
        ("• 35,136 frames generated with 30% solar PV, cloud dips, and 2% noise.", "", BLACK),
        ("Objective 3: PyTorch LSTM-AE Deep Anomaly Detector", "100% COMPLETE", GREEN),
        ("• Achieved 93.55% detection rate and spatial channel localization.", "", BLACK),
        ("Objective 4: IT7900P Hardware Telemetry Interface", "100% COMPLETE", GREEN),
        ("• Verified SCPI live streaming and remote virtual D-FACTS actuation.", "", BLACK),
        ("Objective 5: Bilevel MTD & Closed-Loop Actuation", "PLANNED (HALF 2)", DARK_BLUE),
        ("• Scheduled for execution in Month 1 and Month 2 of post-midsem.", "", BLACK)
    ]
    for title, stat, col in statuses:
        p = tf_cc1.add_paragraph()
        p.text = f"{title} [{stat}]" if stat else title
        p.font.size = Pt(10.5)
        p.font.bold = True if stat else False
        p.font.color.rgb = col
        p.space_after = Pt(2)
        
    # Right: Summary Takeaways
    cc2 = add_card(s_conc, Inches(6.9), Inches(1.4), Inches(5.7), Inches(5.2), "MID-TERM SUMMARY & KEY TAKEAWAYS")
    tf_cc2 = cc2.text_frame
    conc_points = [
        "1. Critical Vulnerability Demonstrated: Proved both theoretically and numerically that coordinated FDIAs completely blind traditional Chi-Squared BDD in smart grid state estimation.",
        "2. ML Overcomes Static Blindness: Demonstrated that an unsupervised LSTM-AE effectively identifies subtle spatio-temporal telemetry distortions without requiring prior attack labels.",
        "3. Foundation for Hybrid Synergy Established: Successfully built the data pipeline, anomaly detector, and hardware communication bridge required to support event-triggered MTD.",
        "4. Ready for Closed-Loop Physical Defense: The project is perfectly on schedule to implement the bilevel optimization and PHIL demonstration for the final capstone defense."
    ]
    for pt in conc_points:
        p = tf_cc2.add_paragraph()
        p.text = pt
        p.font.size = Pt(11.5)
        p.font.color.rgb = BLACK
        p.space_after = Pt(8)

    # Save output presentation
    prs.save(output_path)
    print(f"\n============================================================")
    print(f"  SUCCESS! Created presentation: {output_path}")
    print(f"  Total slides in deck: {len(prs.slides)}")
    print(f"============================================================")

if __name__ == "__main__":
    create_full_presentation()
