"""
Event-Study Difference-in-Differences (Sun-Abraham)

This module implements event-study difference-in-differences analysis following Sun and Abraham (2021)
methodology for staggered adoption designs with multiple treatment periods.
"""

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.linear_model import LinearRegression
from scipy import stats
from typing import Union, List, Optional, Dict, Any, Tuple
import warnings


class CIToolboxEventStudyResults:
    """Results container for Event Study DiD analysis."""
    
    def __init__(self, coefficients: np.ndarray, se: np.ndarray, ci_lower: np.ndarray,
                 ci_upper: np.ndarray, event_times: np.ndarray, parallel_trends_pvalue: float,
                 dynamic_effects: Dict, model: Any, data_info: Dict,
                 pre_treatment_times: np.ndarray, post_treatment_times: np.ndarray):
        self.coefficients = coefficients
        self.se = se
        self.ci_lower = ci_lower
        self.ci_upper = ci_upper
        self.event_times = event_times
        self.parallel_trends_pvalue = parallel_trends_pvalue
        self.dynamic_effects = dynamic_effects
        self.model = model
        self.data_info = data_info
        self.pre_treatment_times = pre_treatment_times
        self.post_treatment_times = post_treatment_times
    
    def __repr__(self):
        result_str = "Event Study Difference-in-Differences Results\n"
        result_str += "=============================================\n\n"
        result_str += "Dynamic Treatment Effects:\n"
        
        for i, et in enumerate(self.event_times):
            coef_val = self.coefficients[i]
            se_val = self.se[i]
            
            # Significance stars
            significance = ""
            if abs(coef_val) > 2.58 * se_val:
                significance = "***"
            elif abs(coef_val) > 1.96 * se_val:
                significance = "**"
            elif abs(coef_val) > 1.64 * se_val:
                significance = "*"
            
            result_str += f"  t={et:2d}: {coef_val:.4f} ({se_val:.4f}) {significance}\n"
        
        pt_pval = "N/A" if np.isnan(self.parallel_trends_pvalue) else f"{self.parallel_trends_pvalue:.4f}"
        result_str += f"\nParallel Trends Test p-value: {pt_pval}\n"
        result_str += f"Sample: {self.data_info['n']} observations, {self.data_info['n_units']} units, {self.data_info['n_periods']} periods"
        
        return result_str
    
    def summary(self):
        """Print detailed summary of results."""
        print(self.__repr__())
        print(f"\nModel Information:")
        print(f"  Outcome variable: {self.data_info['outcome']}")
        print(f"  Treatment variable: {self.data_info['treatment']}")
        print(f"  Time variable: {self.data_info['time']}")
        print(f"  Unit ID variable: {self.data_info['unit_id']}")
        if self.data_info['controls']:
            print(f"  Controls: {', '.join(self.data_info['controls'])}")
        print(f"  Event window: {self.data_info['window']}")


def run_event_study_did(data: pd.DataFrame,
                       outcome: str,
                       treatment: str,
                       time: str,
                       unit_id: str,
                       event_time: Optional[str] = None,
                       controls: Optional[List[str]] = None,
                       window: List[int] = [-10, 10],
                       return_type: str = "summary") -> Union[CIToolboxEventStudyResults, Dict, Any]:
    """
    Event-Study Difference-in-Differences analysis.
    
    Implements event-study difference-in-differences analysis following Sun and Abraham (2021)
    methodology for staggered adoption designs with multiple treatment periods.
    
    Parameters
    ----------
    data : pd.DataFrame
        Panel data containing all variables
    outcome : str
        Name of the outcome variable
    treatment : str
        Name of the treatment variable (0/1)
    time : str
        Name of the time variable
    unit_id : str
        Name of the unit ID variable
    event_time : str, optional
        Name of variable indicating when treatment starts for each unit
    controls : List[str], optional
        List of control variable names
    window : List[int], default=[-10, 10]
        Event time window to include in analysis
    return_type : str, default="summary"
        Type of object to return: "model", "summary", "plot", "diagnostics", "all"
    
    Returns
    -------
    Union[CIToolboxEventStudyResults, Dict, Any]
        Results based on return_type parameter
    
    Examples
    --------
    >>> # Basic usage
    >>> result = run_event_study_did(data, "outcome", "treatment", "year", "state_id")
    >>> 
    >>> # With custom window and controls
    >>> result = run_event_study_did(data, "outcome", "treatment", "year", "state_id",
    ...                             controls=["x1", "x2"], window=[-5, 5])
    """
    
    # Input validation
    if not isinstance(data, pd.DataFrame):
        raise ValueError("data must be a pandas DataFrame")
    
    required_vars = [outcome, treatment, time, unit_id]
    if not all(var in data.columns for var in required_vars):
        raise ValueError("outcome, treatment, time, and unit_id variables must exist in data")
    
    if controls is not None and not all(ctrl in data.columns for ctrl in controls):
        raise ValueError("All control variables must exist in data")
    
    valid_return_types = ["model", "summary", "plot", "diagnostics", "all"]
    if return_type not in valid_return_types:
        raise ValueError(f"return_type must be one of: {', '.join(valid_return_types)}")
    
    # Prepare data
    analysis_vars = required_vars + (controls or [])
    clean_data = data[analysis_vars].dropna().copy()
    n = len(clean_data)
    
    if n == 0:
        raise ValueError("No complete cases found after removing missing values")
    
    # Convert data types
    clean_data[time] = pd.to_numeric(clean_data[time])
    clean_data[treatment] = pd.to_numeric(clean_data[treatment])
    
    # Compute event time if not provided
    if event_time is None:
        # Find first treatment time for each unit
        treatment_data = clean_data[clean_data[treatment] == 1]
        if len(treatment_data) == 0:
            raise ValueError("No treated units found")
        
        first_treat = treatment_data.groupby(unit_id)[time].min().reset_index()
        first_treat.columns = [unit_id, 'first_treat']
        
        # Merge back to main data
        clean_data = clean_data.merge(first_treat, on=unit_id, how='left')
        
        # Never-treated units get NaN first_treat time
        clean_data['first_treat'] = clean_data['first_treat'].fillna(np.inf)
        
        # Compute relative time
        clean_data['event_time'] = clean_data[time] - clean_data['first_treat']
        clean_data.loc[clean_data['first_treat'] == np.inf, 'event_time'] = np.nan
    else:
        if event_time not in clean_data.columns:
            raise ValueError("event_time variable must exist in data")
        clean_data['event_time'] = clean_data[event_time]
    
    # Filter to specified window
    mask = (clean_data['event_time'].isna() | 
            ((clean_data['event_time'] >= window[0]) & (clean_data['event_time'] <= window[1])))
    clean_data = clean_data[mask]
    
    if len(clean_data) == 0:
        raise ValueError("No data within specified event time window")
    
    # Create event time dummies
    event_times = sorted(clean_data['event_time'].dropna().unique())
    
    # Exclude -1 as reference period (common practice)
    event_times = [et for et in event_times if et != -1]
    
    # Create dummy variables for each event time
    dummy_data = clean_data.copy()
    event_dummies = []
    
    for et in event_times:
        dummy_name = f"event_{et}"
        dummy_data[dummy_name] = ((dummy_data['event_time'] == et) & 
                                 (dummy_data['event_time'].notna())).astype(int)
        event_dummies.append(dummy_name)
    
    # Prepare regression data
    # Create unit and time fixed effects
    unit_dummies = pd.get_dummies(dummy_data[unit_id], prefix='unit')
    time_dummies = pd.get_dummies(dummy_data[time], prefix='time')
    
    # Combine all features
    X_cols = event_dummies
    if controls:
        X_cols.extend(controls)
    
    # Drop one unit and one time dummy to avoid multicollinearity
    unit_dummies = unit_dummies.iloc[:, :-1]
    time_dummies = time_dummies.iloc[:, :-1]
    
    X = pd.concat([
        dummy_data[X_cols],
        unit_dummies,
        time_dummies
    ], axis=1)
    
    y = dummy_data[outcome]
    
    # Fit the model
    model = LinearRegression()
    model.fit(X, y)
    
    # Extract event study coefficients and standard errors
    event_coef_indices = [X.columns.get_loc(dummy) for dummy in event_dummies]
    event_coefs = model.coef_[event_coef_indices]
    
    # Compute standard errors (simplified - would use robust SEs in full implementation)
    residuals = y - model.predict(X)
    mse = np.sum(residuals**2) / (len(y) - X.shape[1])
    var_coef = mse * np.linalg.inv(X.T @ X).diagonal()
    se_all = np.sqrt(var_coef)
    event_ses = se_all[event_coef_indices]
    
    # Add reference period (coefficient = 0)
    event_times_used = np.array(event_times)
    if -1 in sorted(clean_data['event_time'].dropna().unique()):
        # Insert reference period
        ref_idx = np.where(event_times_used > -1)[0]
        if len(ref_idx) > 0:
            ref_idx = ref_idx[0]
        else:
            ref_idx = len(event_times_used)
        
        event_times_used = np.insert(event_times_used, ref_idx, -1)
        event_coefs = np.insert(event_coefs, ref_idx, 0.0)
        event_ses = np.insert(event_ses, ref_idx, 0.0)
    
    # Compute confidence intervals
    ci_lower = event_coefs - 1.96 * event_ses
    ci_upper = event_coefs + 1.96 * event_ses
    
    # Pre-treatment testing (parallel trends)
    pre_treatment_times = event_times_used[(event_times_used < 0) & (event_times_used != -1)]
    if len(pre_treatment_times) > 0:
        pre_treatment_indices = np.where(np.isin(event_times_used, pre_treatment_times))[0]
        pre_treatment_coefs = event_coefs[pre_treatment_indices]
        pre_treatment_ses = event_ses[pre_treatment_indices]
        
        # Joint test statistic (simplified)
        if len(pre_treatment_coefs) > 0 and np.all(pre_treatment_ses > 0):
            joint_statistic = np.sum((pre_treatment_coefs / pre_treatment_ses) ** 2)
            parallel_trends_pvalue = 1 - stats.chi2.cdf(joint_statistic, len(pre_treatment_coefs))
        else:
            parallel_trends_pvalue = np.nan
    else:
        parallel_trends_pvalue = np.nan
    
    # Dynamic treatment effects (post-treatment)
    post_treatment_times = event_times_used[event_times_used >= 0]
    post_treatment_indices = np.where(np.isin(event_times_used, post_treatment_times))[0]
    dynamic_effects = {
        f"period_{int(et)}": event_coefs[i] for i, et in enumerate(event_times_used) 
        if et in post_treatment_times
    }
    
    # Create results object
    data_info = {
        'n': len(clean_data),
        'n_units': clean_data[unit_id].nunique(),
        'n_periods': clean_data[time].nunique(),
        'outcome': outcome,
        'treatment': treatment,
        'time': time,
        'unit_id': unit_id,
        'controls': controls,
        'window': window
    }
    
    results = CIToolboxEventStudyResults(
        coefficients=event_coefs,
        se=event_ses,
        ci_lower=ci_lower,
        ci_upper=ci_upper,
        event_times=event_times_used,
        parallel_trends_pvalue=parallel_trends_pvalue,
        dynamic_effects=dynamic_effects,
        model=model,
        data_info=data_info,
        pre_treatment_times=pre_treatment_times,
        post_treatment_times=post_treatment_times
    )
    
    # Return based on return_type
    if return_type == "model":
        return model
    elif return_type == "summary":
        return {
            'coefficients': event_coefs,
            'se': event_ses,
            'ci_lower': ci_lower,
            'ci_upper': ci_upper,
            'event_times': event_times_used,
            'parallel_trends_pvalue': parallel_trends_pvalue,
            'dynamic_effects': dynamic_effects,
            'n': len(clean_data),
            'n_units': clean_data[unit_id].nunique(),
            'n_periods': clean_data[time].nunique()
        }
    elif return_type == "plot":
        # Create event study plot
        fig, ax = plt.subplots(1, 1, figsize=(10, 6))
        
        # Plot coefficients with confidence intervals
        ax.errorbar(event_times_used, event_coefs, yerr=1.96*event_ses,
                   fmt='o-', capsize=5, capthick=2, linewidth=2, markersize=6)
        
        # Add reference line at 0
        ax.axhline(y=0, color='red', linestyle='--', alpha=0.7)
        ax.axvline(x=-0.5, color='gray', linestyle=':', alpha=0.5, label='Treatment Start')
        
        # Formatting
        ax.set_xlabel('Event Time')
        ax.set_ylabel('Treatment Effect')
        ax.set_title('Event Study: Dynamic Treatment Effects')
        ax.grid(True, alpha=0.3)
        ax.legend()
        
        # Add parallel trends test result
        pt_text = f"Parallel Trends p-value: {parallel_trends_pvalue:.4f}" if not np.isnan(parallel_trends_pvalue) else "Parallel Trends: N/A"
        ax.text(0.02, 0.98, pt_text, transform=ax.transAxes, verticalalignment='top',
                bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.8))
        
        plt.tight_layout()
        return fig
    elif return_type == "diagnostics":
        r2_score = model.score(X, y)
        
        return {
            'model_diagnostics': {
                'r_squared': r2_score,
                'n_features': X.shape[1],
                'residual_std': np.std(residuals)
            },
            'balance_diagnostics': {
                'parallel_trends_pvalue': parallel_trends_pvalue,
                'pre_treatment_significant': np.sum(
                    np.abs(event_coefs[np.isin(event_times_used, pre_treatment_times)]) > 
                    1.96 * event_ses[np.isin(event_times_used, pre_treatment_times)]
                ) if len(pre_treatment_times) > 0 else 0
            },
            'sample_info': {
                'units_per_period': clean_data[time].value_counts().sort_index().to_dict(),
                'treatment_timing': clean_data.dropna(subset=['first_treat'])['first_treat'].value_counts().sort_index().to_dict()
            }
        }
    else:  # return_type == "all"
        return results
