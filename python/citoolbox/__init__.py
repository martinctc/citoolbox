"""
Causal Inference Toolbox for Panel/Longitudinal Data Analysis

This package provides tools for conducting causal inference analysis on panel
and longitudinal datasets, including difference-in-differences, synthetic control,
and other methods commonly used with panel data structures.
"""

__version__ = "0.1.0"
__author__ = "Martin Chan"
__email__ = "martinchan53@gmail.com"

# Import main functions
from .dml import run_linear_dml
from .causal_forest import run_causal_forest
from .event_study_did import run_event_study_did
from .balance import check_covariate_balance
from .explore import explore_data

# Import sample data functions
from .sample_data import generate_sample_data, load_sample_data, describe_sample_data

# Define what gets imported with "from citoolbox import *"
__all__ = [
    'run_linear_dml',
    'run_causal_forest', 
    'run_event_study_did',
    'check_covariate_balance',
    'explore_data',
    'generate_sample_data',
    'load_sample_data',
    'describe_sample_data'
]
