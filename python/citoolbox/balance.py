"""
Covariate Balance Assessment

This module provides tools for assessing covariate balance between treatment and control groups
using standardized mean differences and other balance diagnostics.
"""

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from scipy import stats
from typing import Union, List, Optional, Dict, Any, Tuple
import warnings


class CIToolboxBalanceResults:
    """Results container for Covariate Balance assessment."""
    
    def __init__(self, balance_table: pd.DataFrame, summary_stats: Dict,
                 sample_sizes: Dict, data_info: Dict):
        self.balance_table = balance_table
        self.summary_stats = summary_stats
        self.sample_sizes = sample_sizes
        self.data_info = data_info
    
    def __repr__(self):
        result_str = "Covariate Balance Assessment\n"
        result_str += "===========================\n\n"
        
        result_str += "Sample Sizes:\n"
        result_str += f"  Treated: {self.sample_sizes['n_treated']}\n"
        result_str += f"  Control: {self.sample_sizes['n_control']}\n"
        result_str += f"  Total: {self.sample_sizes['n_total']}\n"
        
        result_str += "\nBalance Summary:\n"
        result_str += f"  Average |SMD|: {self.summary_stats['avg_abs_smd']:.3f}\n"
        result_str += f"  Maximum |SMD|: {self.summary_stats['max_abs_smd']:.3f}\n"
        result_str += f"  Balance Quality: {self.summary_stats['balance_quality']}\n"
        
        result_str += f"\nVariables with |SMD| > 0.1: {self.summary_stats['large_imbalance_count']}\n"
        result_str += f"Variables with |SMD| > 0.25: {self.summary_stats['severe_imbalance_count']}\n"
        
        result_str += "\nBalance Table:\n"
        result_str += str(self.balance_table.round(3))
        
        return result_str
    
    def summary(self):
        """Print detailed summary of results."""
        print(self.__repr__())


def check_covariate_balance(data: pd.DataFrame,
                           treatment: str,
                           confounders: List[str],
                           return_type: str = "summary") -> Union[CIToolboxBalanceResults, Dict, Any]:
    """
    Assess covariate balance between treatment and control groups.
    
    Assesses covariate balance between treatment and control groups using
    standardized mean differences and other balance diagnostics.
    
    Parameters
    ----------
    data : pd.DataFrame
        Panel data containing all variables
    treatment : str
        Name of the treatment variable
    confounders : List[str]
        List of confounder variable names to check balance for
    return_type : str, default="summary"
        Type of object to return: "model", "summary", "plot", "diagnostics", "all"
    
    Returns
    -------
    Union[CIToolboxBalanceResults, Dict, Any]
        Results based on return_type parameter
    
    Examples
    --------
    >>> # Basic usage
    >>> balance_check = check_covariate_balance(data, "treatment", ["age", "income", "education"])
    >>> 
    >>> # Return balance plots
    >>> plots = check_covariate_balance(data, "treatment", ["age", "income"], return_type="plot")
    """
    
    # Input validation
    if not isinstance(data, pd.DataFrame):
        raise ValueError("data must be a pandas DataFrame")
    
    if treatment not in data.columns:
        raise ValueError("treatment variable must exist in data")
    
    if not all(conf in data.columns for conf in confounders):
        raise ValueError("All confounder variables must exist in data")
    
    valid_return_types = ["model", "summary", "plot", "diagnostics", "all"]
    if return_type not in valid_return_types:
        raise ValueError(f"return_type must be one of: {', '.join(valid_return_types)}")
    
    # Prepare data
    analysis_vars = [treatment] + confounders
    clean_data = data[analysis_vars].dropna()
    n = len(clean_data)
    
    if n == 0:
        raise ValueError("No complete cases found after removing missing values")
    
    # Extract treatment variable
    W = clean_data[treatment].values
    unique_treatments = np.unique(W)
    
    if len(unique_treatments) != 2:
        raise ValueError("Treatment variable must have exactly 2 values")
    
    # Assume binary treatment (0/1 or any two values)
    treated_group = np.max(unique_treatments)
    control_group = np.min(unique_treatments)
    
    treated_mask = W == treated_group
    control_mask = W == control_group
    
    n_treated = np.sum(treated_mask)
    n_control = np.sum(control_mask)
    
    if n_treated == 0 or n_control == 0:
        raise ValueError("Need observations in both treatment and control groups")
    
    # Calculate balance statistics for each confounder
    balance_data = {
        'Variable': confounders,
        'Mean_Treated': [],
        'Mean_Control': [],
        'Diff': [],
        'SMD': [],
        'Var_Ratio': [],
        'KS_Statistic': [],
        'KS_PValue': []
    }
    
    for var_name in confounders:
        x_treated = clean_data.loc[treated_mask, var_name].dropna()
        x_control = clean_data.loc[control_mask, var_name].dropna()
        
        if len(x_treated) == 0 or len(x_control) == 0:
            # Fill with NaNs if no data available
            balance_data['Mean_Treated'].append(np.nan)
            balance_data['Mean_Control'].append(np.nan)
            balance_data['Diff'].append(np.nan)
            balance_data['SMD'].append(np.nan)
            balance_data['Var_Ratio'].append(np.nan)
            balance_data['KS_Statistic'].append(np.nan)
            balance_data['KS_PValue'].append(np.nan)
            continue
        
        # Means
        mean_treated = np.mean(x_treated)
        mean_control = np.mean(x_control)
        diff = mean_treated - mean_control
        
        # Standardized Mean Difference
        pooled_var = ((len(x_treated) - 1) * np.var(x_treated, ddof=1) + 
                     (len(x_control) - 1) * np.var(x_control, ddof=1)) / \
                     (len(x_treated) + len(x_control) - 2)
        pooled_sd = np.sqrt(pooled_var)
        
        smd = diff / pooled_sd if pooled_sd > 0 else 0
        
        # Variance ratio
        var_treated = np.var(x_treated, ddof=1)
        var_control = np.var(x_control, ddof=1)
        var_ratio = var_treated / var_control if var_control > 0 else np.nan
        
        # Kolmogorov-Smirnov test
        try:
            if pd.api.types.is_numeric_dtype(x_treated) and pd.api.types.is_numeric_dtype(x_control):
                ks_stat, ks_pval = stats.ks_2samp(x_treated, x_control)
            else:
                ks_stat, ks_pval = np.nan, np.nan
        except:
            ks_stat, ks_pval = np.nan, np.nan
        
        # Store results
        balance_data['Mean_Treated'].append(mean_treated)
        balance_data['Mean_Control'].append(mean_control)
        balance_data['Diff'].append(diff)
        balance_data['SMD'].append(smd)
        balance_data['Var_Ratio'].append(var_ratio)
        balance_data['KS_Statistic'].append(ks_stat)
        balance_data['KS_PValue'].append(ks_pval)
    
    # Create balance table
    balance_table = pd.DataFrame(balance_data)
    
    # Overall balance assessment
    smd_values = balance_table['SMD'].dropna()
    if len(smd_values) > 0:
        avg_abs_smd = np.mean(np.abs(smd_values))
        max_abs_smd = np.max(np.abs(smd_values))
        
        # Count variables with large imbalances
        large_imbalance_count = np.sum(np.abs(smd_values) > 0.1)
        severe_imbalance_count = np.sum(np.abs(smd_values) > 0.25)
        
        # Overall assessment
        if max_abs_smd <= 0.1:
            balance_quality = "Good"
        elif max_abs_smd <= 0.25:
            balance_quality = "Acceptable"
        else:
            balance_quality = "Poor"
    else:
        avg_abs_smd = np.nan
        max_abs_smd = np.nan
        large_imbalance_count = 0
        severe_imbalance_count = 0
        balance_quality = "Unable to assess"
    
    # Create results object
    summary_stats = {
        'avg_abs_smd': avg_abs_smd,
        'max_abs_smd': max_abs_smd,
        'large_imbalance_count': large_imbalance_count,
        'severe_imbalance_count': severe_imbalance_count,
        'balance_quality': balance_quality
    }
    
    sample_sizes = {
        'n_treated': n_treated,
        'n_control': n_control,
        'n_total': n
    }
    
    data_info = {
        'treatment': treatment,
        'confounders': confounders,
        'treated_group': treated_group,
        'control_group': control_group
    }
    
    results = CIToolboxBalanceResults(
        balance_table=balance_table,
        summary_stats=summary_stats,
        sample_sizes=sample_sizes,
        data_info=data_info
    )
    
    # Return based on return_type
    if return_type == "model":
        return balance_table  # Return the balance table as "model"
    elif return_type == "summary":
        return {
            'balance_table': balance_table,
            'avg_abs_smd': avg_abs_smd,
            'max_abs_smd': max_abs_smd,
            'balance_quality': balance_quality,
            'n_treated': n_treated,
            'n_control': n_control
        }
    elif return_type == "plot":
        # Create balance plots
        fig, axes = plt.subplots(2, 2, figsize=(12, 10))
        
        # SMD plot
        smd_data = balance_table[['Variable', 'SMD']].dropna()
        if len(smd_data) > 0:
            axes[0, 0].barh(smd_data['Variable'], smd_data['SMD'])
            axes[0, 0].axvline(x=0, color='black', linestyle='-', alpha=0.8)
            axes[0, 0].axvline(x=0.1, color='red', linestyle='--', alpha=0.7, label='|SMD| = 0.1')
            axes[0, 0].axvline(x=-0.1, color='red', linestyle='--', alpha=0.7)
            axes[0, 0].axvline(x=0.25, color='orange', linestyle='--', alpha=0.7, label='|SMD| = 0.25')
            axes[0, 0].axvline(x=-0.25, color='orange', linestyle='--', alpha=0.7)
            axes[0, 0].set_xlabel('Standardized Mean Difference')
            axes[0, 0].set_title('Covariate Balance (SMD)')
            axes[0, 0].legend()
        
        # Distribution comparison for first few variables
        numeric_confounders = [col for col in confounders if pd.api.types.is_numeric_dtype(clean_data[col])]
        if len(numeric_confounders) >= 1:
            var1 = numeric_confounders[0]
            clean_data[clean_data[treatment] == treated_group][var1].hist(
                ax=axes[0, 1], alpha=0.7, bins=20, label=f'Treated ({treated_group})'
            )
            clean_data[clean_data[treatment] == control_group][var1].hist(
                ax=axes[0, 1], alpha=0.7, bins=20, label=f'Control ({control_group})'
            )
            axes[0, 1].set_xlabel(var1)
            axes[0, 1].set_ylabel('Frequency')
            axes[0, 1].set_title(f'Distribution of {var1}')
            axes[0, 1].legend()
        
        if len(numeric_confounders) >= 2:
            var2 = numeric_confounders[1]
            clean_data[clean_data[treatment] == treated_group][var2].hist(
                ax=axes[1, 0], alpha=0.7, bins=20, label=f'Treated ({treated_group})'
            )
            clean_data[clean_data[treatment] == control_group][var2].hist(
                ax=axes[1, 0], alpha=0.7, bins=20, label=f'Control ({control_group})'
            )
            axes[1, 0].set_xlabel(var2)
            axes[1, 0].set_ylabel('Frequency')
            axes[1, 0].set_title(f'Distribution of {var2}')
            axes[1, 0].legend()
        
        # Summary statistics
        axes[1, 1].text(0.1, 0.9, f"Balance Quality: {balance_quality}", transform=axes[1, 1].transAxes, fontsize=12)
        axes[1, 1].text(0.1, 0.8, f"Average |SMD|: {avg_abs_smd:.3f}", transform=axes[1, 1].transAxes, fontsize=11)
        axes[1, 1].text(0.1, 0.7, f"Maximum |SMD|: {max_abs_smd:.3f}", transform=axes[1, 1].transAxes, fontsize=11)
        axes[1, 1].text(0.1, 0.6, f"Variables with |SMD| > 0.1: {large_imbalance_count}", transform=axes[1, 1].transAxes, fontsize=11)
        axes[1, 1].text(0.1, 0.5, f"Variables with |SMD| > 0.25: {severe_imbalance_count}", transform=axes[1, 1].transAxes, fontsize=11)
        axes[1, 1].text(0.1, 0.3, f"Sample sizes:", transform=axes[1, 1].transAxes, fontsize=11)
        axes[1, 1].text(0.1, 0.2, f"  Treated: {n_treated}", transform=axes[1, 1].transAxes, fontsize=10)
        axes[1, 1].text(0.1, 0.1, f"  Control: {n_control}", transform=axes[1, 1].transAxes, fontsize=10)
        axes[1, 1].set_title('Balance Summary')
        axes[1, 1].set_xlim(0, 1)
        axes[1, 1].set_ylim(0, 1)
        axes[1, 1].axis('off')
        
        plt.tight_layout()
        return fig
    elif return_type == "diagnostics":
        # Identify problematic variables
        large_imbalance_vars = balance_table.loc[
            np.abs(balance_table['SMD']) > 0.1, 'Variable'
        ].tolist()
        severe_imbalance_vars = balance_table.loc[
            np.abs(balance_table['SMD']) > 0.25, 'Variable'
        ].tolist()
        high_ks_vars = balance_table.loc[
            (balance_table['KS_PValue'] < 0.05) & (balance_table['KS_PValue'].notna()), 'Variable'
        ].tolist()
        
        # Recommendations
        if balance_quality == "Poor":
            recommendation = "Consider additional confounders, propensity score methods, or matching"
        elif balance_quality == "Acceptable":
            recommendation = "Balance is acceptable but monitor variables with high SMD"
        else:
            recommendation = "Good balance achieved"
        
        return {
            'balance_flags': {
                'variables_with_large_imbalance': large_imbalance_vars,
                'variables_with_severe_imbalance': severe_imbalance_vars,
                'variables_with_high_ks': high_ks_vars
            },
            'recommendations': recommendation
        }
    else:  # return_type == "all"
        return results
