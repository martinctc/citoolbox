"""
Causal Forest for Individual Treatment Effects (ITE/CATE)

This module implements the Causal Forest method for estimating individual treatment effects
and conditional average treatment effects in panel data.
"""

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import train_test_split
import matplotlib.pyplot as plt
import seaborn as sns
from typing import Union, List, Optional, Dict, Any, Tuple
import warnings


class CIToolboxCausalForestResults:
    """Results container for Causal Forest analysis."""
    
    def __init__(self, ate: float, se: float, ci_lower: float, ci_upper: float,
                 pvalue: float, ite_estimates: np.ndarray, variable_importance: Dict,
                 subgroup_summary: Dict, treated_model: Any, control_model: Any,
                 data_info: Dict, predictions: Dict):
        self.ate = ate
        self.se = se
        self.ci_lower = ci_lower
        self.ci_upper = ci_upper
        self.pvalue = pvalue
        self.ite_estimates = ite_estimates
        self.variable_importance = variable_importance
        self.subgroup_summary = subgroup_summary
        self.treated_model = treated_model
        self.control_model = control_model
        self.data_info = data_info
        self.predictions = predictions
    
    def __repr__(self):
        ite_mean = np.mean(self.ite_estimates)
        ite_median = np.median(self.ite_estimates)
        ite_min, ite_max = np.min(self.ite_estimates), np.max(self.ite_estimates)
        
        return f"""Causal Forest Results
=====================

Average Treatment Effect (ATE):
  Estimate: {self.ate:.4f}
  Std. Error: {self.se:.4f}
  95% CI: [{self.ci_lower:.4f}, {self.ci_upper:.4f}]
  p-value: {self.pvalue:.4f}

Individual Treatment Effects (ITE):
  Mean: {ite_mean:.4f}
  Median: {ite_median:.4f}
  Range: [{ite_min:.4f}, {ite_max:.4f}]

Sample size: {self.data_info['n']} (Treated: {self.data_info['n_treated']}, Control: {self.data_info['n_control']})"""
    
    def summary(self):
        """Print detailed summary of results."""
        print(self.__repr__())
        print(f"\nVariable Importance:")
        for var, importance in self.variable_importance.items():
            print(f"  {var}: {importance:.4f}")
        
        print(f"\nSubgroup Analysis:")
        if 'high_group' in self.subgroup_summary:
            high = self.subgroup_summary['high_group']
            low = self.subgroup_summary['low_group']
            print(f"  {high['variable']} >= {high['threshold']:.3f}: Mean ITE = {high['mean_ite']:.4f} (n={high['n']})")
            print(f"  {low['variable']} < {low['threshold']:.3f}: Mean ITE = {low['mean_ite']:.4f} (n={low['n']})")
        else:
            print(f"  {self.subgroup_summary.get('message', 'No subgroup analysis available')}")


def run_causal_forest(data: pd.DataFrame,
                     outcome: str,
                     treatment: str,
                     confounders: List[str],
                     panel_ids: Optional[str] = None,
                     return_type: str = "summary") -> Union[CIToolboxCausalForestResults, Dict, Any]:
    """
    Causal Forest for individual treatment effects.
    
    Implements Causal Forest method for estimating individual treatment effects
    and conditional average treatment effects in panel data.
    
    Parameters
    ----------
    data : pd.DataFrame
        Panel data containing all variables
    outcome : str
        Name of the outcome variable
    treatment : str
        Name of the treatment variable
    confounders : List[str]
        List of confounder variable names
    panel_ids : str, optional
        Name of the panel ID variable
    return_type : str, default="summary"
        Type of object to return: "model", "summary", "plot", "diagnostics", "all"
    
    Returns
    -------
    Union[CIToolboxCausalForestResults, Dict, Any]
        Results based on return_type parameter
    
    Examples
    --------
    >>> # Basic usage
    >>> result = run_causal_forest(data, "outcome", "treatment", ["x1", "x2"])
    >>> 
    >>> # Return ITE estimates
    >>> ite_results = run_causal_forest(data, "outcome", "treatment", ["x1", "x2"], 
    ...                                return_type="summary")
    """
    
    # Input validation
    if not isinstance(data, pd.DataFrame):
        raise ValueError("data must be a pandas DataFrame")
    
    if outcome not in data.columns or treatment not in data.columns:
        raise ValueError("outcome and treatment variables must exist in data")
    
    if not all(conf in data.columns for conf in confounders):
        raise ValueError("All confounder variables must exist in data")
    
    valid_return_types = ["model", "summary", "plot", "diagnostics", "all"]
    if return_type not in valid_return_types:
        raise ValueError(f"return_type must be one of: {', '.join(valid_return_types)}")
    
    # Prepare data
    if panel_ids is not None and panel_ids not in data.columns:
        raise ValueError("panel_ids variable must exist in data")
    
    # Remove missing values
    analysis_vars = [outcome, treatment] + confounders
    if panel_ids:
        analysis_vars.append(panel_ids)
    
    clean_data = data[analysis_vars].dropna()
    n = len(clean_data)
    
    if n == 0:
        raise ValueError("No complete cases found after removing missing values")
    
    # Extract variables
    X = clean_data[confounders].values
    Y = clean_data[outcome].values
    W = clean_data[treatment].values
    
    # Check treatment variation
    treated_mask = W == 1
    control_mask = W == 0
    
    n_treated = np.sum(treated_mask)
    n_control = np.sum(control_mask)
    
    if n_treated == 0 or n_control == 0:
        raise ValueError("Need both treated and control units")
    
    # Placeholder Causal Forest implementation
    # In full implementation, would use econml.grf.CausalForest or similar
    
    # Simple approximation using separate random forests for treated and control
    treated_rf = RandomForestRegressor(n_estimators=100, random_state=42)
    control_rf = RandomForestRegressor(n_estimators=100, random_state=42)
    
    # Fit models on respective groups
    if np.sum(treated_mask) > 1 and X.shape[1] > 0:
        treated_rf.fit(X[treated_mask], Y[treated_mask])
    else:
        # Fallback for small samples
        treated_rf = None
        treated_mean = np.mean(Y[treated_mask]) if np.sum(treated_mask) > 0 else 0
    
    if np.sum(control_mask) > 1 and X.shape[1] > 0:
        control_rf.fit(X[control_mask], Y[control_mask])
    else:
        # Fallback for small samples
        control_rf = None
        control_mean = np.mean(Y[control_mask]) if np.sum(control_mask) > 0 else 0
    
    # Predict potential outcomes for all units
    if treated_rf is not None:
        Y1_pred = treated_rf.predict(X)
    else:
        Y1_pred = np.full(n, treated_mean)
    
    if control_rf is not None:
        Y0_pred = control_rf.predict(X)
    else:
        Y0_pred = np.full(n, control_mean)
    
    # Individual treatment effects
    ite_estimates = Y1_pred - Y0_pred
    
    # Average treatment effect
    ate_estimate = np.mean(ite_estimates)
    se_ate = np.std(ite_estimates) / np.sqrt(n)
    
    # Variable importance (simplified)
    if treated_rf is not None and control_rf is not None and len(confounders) > 0:
        treated_importance = treated_rf.feature_importances_
        control_importance = control_rf.feature_importances_
        
        # Difference in importance as proxy for treatment effect heterogeneity
        var_importance = np.abs(treated_importance - control_importance)
        var_importance_dict = {
            conf: imp for conf, imp in 
            sorted(zip(confounders, var_importance), key=lambda x: x[1], reverse=True)
        }
    else:
        var_importance_dict = {conf: 0.0 for conf in confounders}
    
    # Subgroup analysis
    if len(confounders) > 0 and len(var_importance_dict) > 0:
        most_important_var = max(var_importance_dict.keys(), key=lambda x: var_importance_dict[x])
        threshold = np.median(clean_data[most_important_var])
        
        high_mask = clean_data[most_important_var] >= threshold
        low_mask = clean_data[most_important_var] < threshold
        
        high_ite = ite_estimates[high_mask]
        low_ite = ite_estimates[low_mask]
        
        subgroup_summary = {
            'high_group': {
                'mean_ite': np.mean(high_ite),
                'n': len(high_ite),
                'variable': most_important_var,
                'threshold': threshold,
                'direction': 'above'
            },
            'low_group': {
                'mean_ite': np.mean(low_ite),
                'n': len(low_ite),
                'variable': most_important_var,
                'threshold': threshold,
                'direction': 'below'
            }
        }
    else:
        subgroup_summary = {'message': 'No confounders provided for subgroup analysis'}
    
    # Confidence intervals and p-value
    ci_lower = ate_estimate - 1.96 * se_ate
    ci_upper = ate_estimate + 1.96 * se_ate
    pvalue = 2 * (1 - abs(ate_estimate / se_ate) if se_ate > 0 else 0)
    pvalue = min(1.0, max(0.0, pvalue))  # Clamp p-value
    
    # Create results object
    data_info = {
        'n': n,
        'n_treated': n_treated,
        'n_control': n_control,
        'outcome': outcome,
        'treatment': treatment,
        'confounders': confounders,
        'panel_ids': panel_ids
    }
    
    predictions = {
        'Y1_pred': Y1_pred,
        'Y0_pred': Y0_pred
    }
    
    results = CIToolboxCausalForestResults(
        ate=ate_estimate,
        se=se_ate,
        ci_lower=ci_lower,
        ci_upper=ci_upper,
        pvalue=pvalue,
        ite_estimates=ite_estimates,
        variable_importance=var_importance_dict,
        subgroup_summary=subgroup_summary,
        treated_model=treated_rf,
        control_model=control_rf,
        data_info=data_info,
        predictions=predictions
    )
    
    # Return based on return_type
    if return_type == "model":
        return {
            'treated_model': treated_rf,
            'control_model': control_rf
        }
    elif return_type == "summary":
        return {
            'ate': ate_estimate,
            'se': se_ate,
            'ci_lower': ci_lower,
            'ci_upper': ci_upper,
            'pvalue': pvalue,
            'ite_summary': {
                'mean': np.mean(ite_estimates),
                'median': np.median(ite_estimates),
                'std': np.std(ite_estimates),
                'min': np.min(ite_estimates),
                'max': np.max(ite_estimates)
            },
            'variable_importance': var_importance_dict,
            'subgroup_summary': subgroup_summary,
            'n': n
        }
    elif return_type == "plot":
        # Create diagnostic plots
        fig, axes = plt.subplots(2, 2, figsize=(12, 10))
        
        # ITE distribution
        axes[0, 0].hist(ite_estimates, bins=30, alpha=0.7, edgecolor='black')
        axes[0, 0].axvline(x=ate_estimate, color='red', linestyle='--', 
                          label=f'ATE = {ate_estimate:.3f}')
        axes[0, 0].set_xlabel('Individual Treatment Effect')
        axes[0, 0].set_ylabel('Frequency')
        axes[0, 0].set_title('Distribution of Individual Treatment Effects')
        axes[0, 0].legend()
        
        # Variable importance
        if len(var_importance_dict) > 0:
            vars_sorted = sorted(var_importance_dict.items(), key=lambda x: x[1], reverse=True)
            vars_names, vars_values = zip(*vars_sorted)
            axes[0, 1].barh(vars_names, vars_values)
            axes[0, 1].set_xlabel('Variable Importance')
            axes[0, 1].set_title('Variable Importance for Treatment Effect Heterogeneity')
        
        # Subgroup effects
        if 'high_group' in subgroup_summary:
            groups = ['Above Median', 'Below Median']
            effects = [subgroup_summary['high_group']['mean_ite'], 
                      subgroup_summary['low_group']['mean_ite']]
            axes[1, 0].bar(groups, effects, alpha=0.7)
            axes[1, 0].set_ylabel('Mean ITE')
            axes[1, 0].set_title(f'Subgroup Effects by {subgroup_summary["high_group"]["variable"]}')
            axes[1, 0].axhline(y=0, color='red', linestyle='--', alpha=0.7)
        
        # ATE confidence interval
        axes[1, 1].errorbar(0, ate_estimate, yerr=1.96*se_ate, 
                           fmt='o', capsize=5, capthick=2, markersize=8)
        axes[1, 1].axhline(y=0, color='red', linestyle='--', alpha=0.7)
        axes[1, 1].set_title('Average Treatment Effect')
        axes[1, 1].set_ylabel('ATE')
        axes[1, 1].set_xlim(-0.5, 0.5)
        
        plt.tight_layout()
        return fig
    elif return_type == "diagnostics":
        treated_score = treated_rf.score(X[treated_mask], Y[treated_mask]) if treated_rf is not None else 0.0
        control_score = control_rf.score(X[control_mask], Y[control_mask]) if control_rf is not None else 0.0
        
        return {
            'model_diagnostics': {
                'treated_r2': treated_score,
                'control_r2': control_score
            },
            'ite_diagnostics': {
                'ite_range': [np.min(ite_estimates), np.max(ite_estimates)],
                'ite_variance': np.var(ite_estimates),
                'negative_effects_pct': np.mean(ite_estimates < 0) * 100,
                'significant_effects_pct': np.mean(np.abs(ite_estimates) > se_ate * 1.96) * 100
            },
            'balance_diagnostics': 'Treatment-control balance statistics would go here'
        }
    else:  # return_type == "all"
        return results
