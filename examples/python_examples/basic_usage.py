"""
CIToolbox Python Examples

This script demonstrates basic usage of the citoolbox package functions.
"""

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

# Import citoolbox functions
from citoolbox import (run_linear_dml, run_causal_forest, run_event_study_did, 
                       check_covariate_balance, explore_data)

# Example 1: Basic Linear DML Analysis
# ====================================

print("Example 1: Linear DML Analysis")
print("=" * 40)

# Create sample panel data
np.random.seed(42)
n = 200
data = pd.DataFrame({
    'unit_id': np.repeat(range(40), 5),
    'time': np.tile(range(5), 40),
    'treatment': np.random.binomial(1, 0.4, n),
    'x1': np.random.normal(0, 1, n),
    'x2': np.random.normal(0, 1, n),
    'x3': np.random.normal(0, 1, n)
})

# Add outcome with treatment effect
data['outcome'] = (2 * data['treatment'] + 0.5 * data['x1'] + 
                  0.3 * data['x2'] - 0.2 * data['x3'] + np.random.normal(0, 1, n))

# Run Linear DML
dml_result = run_linear_dml(
    data=data,
    outcome='outcome',
    treatment='treatment',
    confounders=['x1', 'x2', 'x3'],
    return_type='summary'
)

print("DML Results:")
print(dml_result)
print("\n")

# Example 2: Causal Forest Analysis
# =================================

print("Example 2: Causal Forest Analysis")
print("=" * 40)

cf_result = run_causal_forest(
    data=data,
    outcome='outcome',
    treatment='treatment',
    confounders=['x1', 'x2', 'x3'],
    return_type='summary'
)

print("Causal Forest Results:")
print(cf_result)
print("\n")

# Example 3: Covariate Balance Check
# ==================================

print("Example 3: Covariate Balance Check")
print("=" * 40)

balance_result = check_covariate_balance(
    data=data,
    treatment='treatment',
    confounders=['x1', 'x2', 'x3'],
    return_type='summary'
)

print("Balance Check Results:")
print(balance_result)
print("\n")

# Example 4: Exploratory Data Analysis
# ====================================

print("Example 4: Exploratory Data Analysis")
print("=" * 40)

explore_result = explore_data(
    data=data,
    variables=['outcome', 'x1', 'x2', 'x3'],
    group_vars=['treatment'],
    return_type='summary'
)

print("Exploratory Analysis Results:")
print(explore_result)
print("\n")

# Example 5: Event Study DiD (with panel structure)
# =================================================

print("Example 5: Event Study DiD")
print("=" * 40)

# Create panel data with staggered treatment adoption
np.random.seed(42)
units = list(range(1, 21))
times = list(range(1, 11))

panel_data = pd.DataFrame([
    {'unit_id': unit, 'time': time} 
    for unit in units for time in times
])

panel_data['treatment'] = 0

# Units 1-5 get treatment starting at time 6
mask1 = (panel_data['unit_id'] <= 5) & (panel_data['time'] >= 6)
panel_data.loc[mask1, 'treatment'] = 1

# Units 6-10 get treatment starting at time 8
mask2 = (panel_data['unit_id'] >= 6) & (panel_data['unit_id'] <= 10) & (panel_data['time'] >= 8)
panel_data.loc[mask2, 'treatment'] = 1

# Add controls and outcome
panel_data['x1'] = np.random.normal(0, 1, len(panel_data))
panel_data['outcome'] = (0.5 * panel_data['treatment'] + 0.2 * panel_data['x1'] + 
                        0.1 * panel_data['time'] + np.random.normal(0, 0.5, len(panel_data)))

# Run Event Study DiD
event_study_result = run_event_study_did(
    data=panel_data,
    outcome='outcome',
    treatment='treatment',
    time='time',
    unit_id='unit_id',
    controls=['x1'],
    window=[-3, 3],
    return_type='summary'
)

print("Event Study DiD Results:")
print(event_study_result)
print("\n")

# Example 6: Creating Plots
# =========================

print("Example 6: Creating Plots")
print("=" * 40)

# Get plots from balance check
balance_plot = check_covariate_balance(
    data=data,
    treatment='treatment',
    confounders=['x1', 'x2', 'x3'],
    return_type='plot'
)

plt.show()  # Display the balance plot

# Get plots from exploratory analysis
explore_plot = explore_data(
    data=data,
    variables=['outcome', 'x1', 'x2', 'x3'],
    return_type='plot'
)

plt.show()  # Display the exploratory plots

print("Plots created successfully!")

# Example 7: Using Different Return Types
# =======================================

print("Example 7: Different Return Types")
print("=" * 40)

# Get just the model object
dml_model = run_linear_dml(
    data=data,
    outcome='outcome',
    treatment='treatment',
    confounders=['x1', 'x2', 'x3'],
    return_type='model'
)

print(f"Model returned: {type(dml_model)}")

# Get diagnostics
dml_diagnostics = run_linear_dml(
    data=data,
    outcome='outcome',
    treatment='treatment',
    confounders=['x1', 'x2', 'x3'],
    return_type='diagnostics'
)

print("Diagnostics:")
print(dml_diagnostics)
print("\n")

print("All examples completed successfully!")
