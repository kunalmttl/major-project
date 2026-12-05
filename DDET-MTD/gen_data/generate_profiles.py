"""
Generate realistic 4-month (122 days, June 1 - Sept 30) load and PV profiles
at 5-minute resolution (35,136 time steps) for the IEEE 14-bus system.
"""

import os
import sys
import numpy as np
import pandas as pd

# Set seeds for reproducibility
np.random.seed(42)

TOTAL_STEPS = 35136 # 122 days * 288 steps/day (5-min intervals)
NUM_BUSES = 14
PV_BUSES = [3, 4, 10, 12] # 0-indexed corresponding to bus numbers 4, 5, 11, 13

# Ensure output directories exist relative to DDET-MTD
DDET_MTD_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CASE_DIR = os.path.join(DDET_MTD_DIR, "gen_data", "case14")
os.makedirs(CASE_DIR, exist_ok=True)
os.makedirs(os.path.join(DDET_MTD_DIR, "gen_data", "raw_data"), exist_ok=True)

print(f"Generating synthetic profiles for {TOTAL_STEPS} time steps (5-minute resolution)...")

# 1. Base diurnal curve (24 hours = 288 points)
# Typical dual-peak daily profile: morning pickup around 9am, evening peak around 7pm
t_day = np.linspace(0, 24, 288, endpoint=False)
base_diurnal = (
    0.65 
    + 0.18 * np.sin(2 * np.pi * (t_day - 6) / 24)
    + 0.12 * np.sin(4 * np.pi * (t_day - 11) / 24)
)
# Tile across 122 days
tiled_diurnal = np.tile(base_diurnal, 122)

# Add weekly cycle (weekends ~15% lower load)
days = np.repeat(np.arange(122) % 7, 288)
weekend_factor = np.where(days >= 5, 0.88, 1.0)

# Add seasonal drift (summer cooling peak mid-horizon)
seasonal_drift = 1.0 + 0.08 * np.sin(np.pi * np.arange(TOTAL_STEPS) / TOTAL_STEPS)

# Combine into system-wide load scaling factor
system_scale = tiled_diurnal * weekend_factor * seasonal_drift

# 2. Bus-specific active and reactive loads
# From IEEE 14-bus nominal values modified by gen_case in gen_data.py
# Default active load roughly ~580 MW total
bus_base_p = np.array([0.0, 54.25, 235.5, 119.5, 19.0, 28.0, 75.0, 75.0, 73.75, 22.5, 8.75, 15.25, 33.75, 37.25])

load_active = np.zeros((TOTAL_STEPS, NUM_BUSES))
load_reactive = np.zeros((TOTAL_STEPS, NUM_BUSES))

for b in range(NUM_BUSES):
    if bus_base_p[b] > 0:
        # Add random walk / white noise perturbation per bus
        bus_noise = 1.0 + np.random.normal(0, 0.02, TOTAL_STEPS)
        load_active[:, b] = bus_base_p[b] * system_scale * bus_noise
        
        # Power factor between 0.97 and 0.99
        pf = 0.97 + 0.02 * np.random.rand(TOTAL_STEPS)
        q_p_ratio = np.tan(np.arccos(pf))
        load_reactive[:, b] = load_active[:, b] * q_p_ratio

# Rescale total active load to peak at 560 MW (comfortably below 772 MW gen limit)
raw_peak = np.max(np.sum(load_active, axis=1))
scale_factor = 560.0 / raw_peak
load_active = load_active * scale_factor
load_reactive = load_reactive * scale_factor

# 3. Solar PV Generation (30% penetration on peak system load)
# Solar curve: half-sine wave between 6:00 AM (step 72) and 6:30 PM (step 222)
solar_daily = np.zeros(288)
sun_hours = (t_day >= 6.0) & (t_day <= 18.5)
solar_daily[sun_hours] = np.sin(np.pi * (t_day[sun_hours] - 6.0) / 12.5)

solar_profile = np.tile(solar_daily, 122)

# Cloud cover simulation: sharp stochastic dips
cloud_mask = np.random.rand(TOTAL_STEPS) < 0.20 # 20% probability of cloud passage
cloud_attenuation = 1.0 - (np.random.uniform(0.3, 0.8, TOTAL_STEPS) * cloud_mask)
solar_profile = solar_profile * cloud_attenuation

# Scale PV to 30% penetration of total peak load
peak_load = np.max(np.sum(load_active, axis=1))
total_pv_peak = 0.30 * peak_load # 30% peak penetration
pv_per_bus_peak = total_pv_peak / len(PV_BUSES)

pv_active = np.zeros((TOTAL_STEPS, len(PV_BUSES)))
for idx, bus in enumerate(PV_BUSES):
    # Slight microclimate variation per bus
    bus_solar_noise = 1.0 + np.random.normal(0, 0.02, TOTAL_STEPS)
    pv_active[:, idx] = pv_per_bus_peak * solar_profile * bus_solar_noise
    pv_active[:, idx] = np.clip(pv_active[:, idx], 0.0, None)

pv_reactive = np.zeros_like(pv_active) # In restricted mode (no reactive power regulation)

print(f"Peak total load: {peak_load:.2f} MW")
print(f"Peak total solar PV: {np.max(np.sum(pv_active, axis=1)):.2f} MW (Penetration: {np.max(np.sum(pv_active, axis=1))/peak_load*100:.1f}%)")

# Save files into DDET-MTD/gen_data/case14/
np.save(os.path.join(CASE_DIR, "load_active.npy"), load_active)
np.save(os.path.join(CASE_DIR, "load_reactive.npy"), load_reactive)
np.save(os.path.join(CASE_DIR, "pv_active.npy"), pv_active)
np.save(os.path.join(CASE_DIR, "pv_reactive.npy"), pv_reactive)

print(f"Saved load and PV arrays to {CASE_DIR}")
