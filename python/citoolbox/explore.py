"""
Descriptive and Exploratory Data Analysis

This module provides comprehensive descriptive statistics and exploratory analysis
for panel data used in causal inference studies.
"""

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from scipy import stats
from typing import Union, List, Optional, Dict, Any, Tuple
import warnings


class CIToolboxExploreResults:
    """Results container for Exploratory Data Analysis."""
    
    def __init__(self, overall_stats: Dict, grouped_stats: Optional[Dict],
                 correlation_matrix: Optional[pd.DataFrame], missing_summary: pd.DataFrame,
                 data_types: pd.DataFrame, sample_info: Dict, data_info: Dict):
        self.overall_stats = overall_stats
        self.grouped_stats = grouped_stats
        self.correlation_matrix = correlation_matrix
        self.missing_summary = missing_summary
        self.data_types = data_types
        self.sample_info = sample_info
        self.data_info = data_info
    
    def __repr__(self):
        result_str = "Exploratory Data Analysis\n"
        result_str += "=========================\n\n"
        
        result_str += "Sample Information:\n"
        result_str += f"  Observations: {self.sample_info['n_obs']}\n"
        result_str += f"  Complete cases: {self.sample_info['n_complete']}\n"
        result_str += f"  Variables analyzed: {self.sample_info['n_variables']}\n"
        result_str += f"  Numeric variables: {self.sample_info['n_numeric']}\n"
        result_str += f"  Categorical variables: {self.sample_info['n_categorical']}\n"
        
        result_str += "\nMissing Data Summary:\n"
        result_str += str(self.missing_summary)
        
        if self.correlation_matrix is not None:
            result_str += "\nCorrelation Matrix:\n"
            result_str += str(self.correlation_matrix.round(3))
        
        if self.grouped_stats is not None:
            result_str += f"\nGrouped analysis available for {len(self.grouped_stats)} groups"
        
        return result_str
    
    def summary(self):
        """Print detailed summary of results."""
        print(self.__repr__())
        
        print("\nDetailed Statistics:")
        for var, stats in self.overall_stats.items():
            print(f"\n{var}:")
            if 'mean' in stats and pd.notna(stats['mean']):
                print(f"  Mean: {stats['mean']:.3f}, SD: {stats['sd']:.3f}")
                print(f"  Range: [{stats['min']:.3f}, {stats['max']:.3f}]")
                print(f"  Missing: {stats['missing']} ({stats['missing_pct']:.1f}%)")
            else:
                print(f"  Unique values: {stats.get('unique_values', 'N/A')}")
                print(f"  Most frequent: {stats.get('most_frequent', 'N/A')} ({stats.get('most_frequent_count', 'N/A')})")
                print(f"  Missing: {stats['missing']} ({stats['missing_pct']:.1f}%)")


def compute_summary_stats(x: pd.Series) -> Dict:
    """Compute summary statistics for a pandas Series."""
    if pd.api.types.is_numeric_dtype(x):
        return {
            'n': x.notna().sum(),
            'mean': x.mean(),
            'median': x.median(),
            'sd': x.std(),
            'min': x.min(),
            'max': x.max(),
            'q25': x.quantile(0.25),
            'q75': x.quantile(0.75),
            'missing': x.isna().sum(),
            'missing_pct': x.isna().sum() / len(x) * 100
        }
    else:
        # For non-numeric variables
        value_counts = x.value_counts(dropna=False)
        return {
            'n': x.notna().sum(),
            'unique_values': x.nunique(),
            'most_frequent': value_counts.index[0] if len(value_counts) > 0 else None,
            'most_frequent_count': value_counts.iloc[0] if len(value_counts) > 0 else 0,
            'missing': x.isna().sum(),
            'missing_pct': x.isna().sum() / len(x) * 100,
            'value_counts': value_counts.to_dict()
        }


def explore_data(data: pd.DataFrame,
                variables: Optional[List[str]] = None,
                group_vars: Optional[List[str]] = None,
                return_type: str = "summary") -> Union[CIToolboxExploreResults, Dict, Any]:
    """
    Comprehensive descriptive and exploratory data analysis.
    
    Provides comprehensive descriptive statistics and exploratory analysis
    for panel data used in causal inference studies.
    
    Parameters
    ----------
    data : pd.DataFrame
        Panel data containing all variables
    variables : List[str], optional
        Variable names to analyze (if None, uses all numeric variables)
    group_vars : List[str], optional
        Grouping variable names for stratified analysis
    return_type : str, default="summary"
        Type of object to return: "model", "summary", "plot", "diagnostics", "all"
    
    Returns
    -------
    Union[CIToolboxExploreResults, Dict, Any]
        Results based on return_type parameter
    
    Examples
    --------
    >>> # Basic exploration
    >>> explore_result = explore_data(data)
    >>> 
    >>> # Explore specific variables by treatment group
    >>> explore_result = explore_data(data, variables=["outcome", "x1", "x2"], 
    ...                              group_vars=["treatment"])
    """
    
    # Input validation
    if not isinstance(data, pd.DataFrame):
        raise ValueError("data must be a pandas DataFrame")
    
    valid_return_types = ["model", "summary", "plot", "diagnostics", "all"]
    if return_type not in valid_return_types:
        raise ValueError(f"return_type must be one of: {', '.join(valid_return_types)}")
    
    # Select variables to analyze
    if variables is None:
        # Use all numeric variables
        variables = data.select_dtypes(include=[np.number]).columns.tolist()
    else:
        # Check that specified variables exist
        missing_vars = [v for v in variables if v not in data.columns]
        if missing_vars:
            raise ValueError(f"Variables not found in data: {', '.join(missing_vars)}")
    
    if len(variables) == 0:
        raise ValueError("No variables to analyze")
    
    # Check group variables
    if group_vars is not None:
        missing_group_vars = [v for v in group_vars if v not in data.columns]
        if missing_group_vars:
            raise ValueError(f"Group variables not found in data: {', '.join(missing_group_vars)}")
    
    # Clean data
    analysis_vars = variables + (group_vars or [])
    clean_data = data[analysis_vars].copy()
    
    # Overall summary statistics
    overall_stats = {}
    for var in variables:
        overall_stats[var] = compute_summary_stats(clean_data[var])
    
    # Group-wise statistics
    grouped_stats = None
    if group_vars is not None:
        grouped_stats = {}
        
        # Create all combinations of grouping variables
        group_combinations = clean_data[group_vars].drop_duplicates().dropna()
        
        for _, group_vals in group_combinations.iterrows():
            # Create group label
            group_label = ", ".join([f"{var}={val}" for var, val in zip(group_vars, group_vals)])
            
            # Filter data for this group
            mask = pd.Series([True] * len(clean_data))
            for gvar, gval in zip(group_vars, group_vals):
                mask = mask & (clean_data[gvar] == gval)
            
            group_data = clean_data[mask]
            
            if len(group_data) > 0:
                grouped_stats[group_label] = {}
                for var in variables:
                    grouped_stats[group_label][var] = compute_summary_stats(group_data[var])
    
    # Correlation matrix (for numeric variables only)
    numeric_vars = [var for var in variables if pd.api.types.is_numeric_dtype(clean_data[var])]
    correlation_matrix = None
    if len(numeric_vars) > 1:
        correlation_matrix = clean_data[numeric_vars].corr()
    
    # Missing data analysis
    missing_summary = pd.DataFrame({
        'Variable': variables,
        'Missing_Count': [clean_data[var].isna().sum() for var in variables],
        'Missing_Percent': [clean_data[var].isna().sum() / len(clean_data) * 100 for var in variables]
    })
    
    # Data types summary
    data_types = pd.DataFrame({
        'Variable': variables,
        'Type': [str(clean_data[var].dtype) for var in variables],
        'Unique_Values': [clean_data[var].nunique() for var in variables]
    })
    
    # Sample information
    sample_info = {
        'n_obs': len(data),
        'n_complete': len(clean_data.dropna()),
        'n_variables': len(variables),
        'n_numeric': len(numeric_vars),
        'n_categorical': len(variables) - len(numeric_vars)
    }
    
    data_info = {
        'variables': variables,
        'group_vars': group_vars,
        'numeric_vars': numeric_vars
    }
    
    # Create results object
    results = CIToolboxExploreResults(
        overall_stats=overall_stats,
        grouped_stats=grouped_stats,
        correlation_matrix=correlation_matrix,
        missing_summary=missing_summary,
        data_types=data_types,
        sample_info=sample_info,
        data_info=data_info
    )
    
    # Return based on return_type
    if return_type == "model":
        return {
            'summary_stats': overall_stats,
            'correlation_matrix': correlation_matrix
        }
    elif return_type == "summary":
        # Create summary tables for easy viewing
        if len(numeric_vars) > 0:
            numeric_summary = pd.DataFrame({
                'Variable': numeric_vars,
                'N': [overall_stats[v]['n'] for v in numeric_vars],
                'Mean': [overall_stats[v]['mean'] for v in numeric_vars],
                'Median': [overall_stats[v]['median'] for v in numeric_vars],
                'SD': [overall_stats[v]['sd'] for v in numeric_vars],
                'Min': [overall_stats[v]['min'] for v in numeric_vars],
                'Max': [overall_stats[v]['max'] for v in numeric_vars],
                'Missing': [overall_stats[v]['missing'] for v in numeric_vars],
                'Missing_Pct': [overall_stats[v]['missing_pct'] for v in numeric_vars]
            })
        else:
            numeric_summary = None
        
        return {
            'numeric_summary': numeric_summary,
            'missing_summary': missing_summary,
            'data_types': data_types,
            'correlation_matrix': correlation_matrix,
            'sample_info': sample_info
        }
    elif return_type == "plot":
        # Create comprehensive plots
        n_numeric = len(numeric_vars)
        if n_numeric == 0:
            # Only categorical variables
            fig, ax = plt.subplots(1, 1, figsize=(8, 6))
            ax.text(0.5, 0.5, 'No numeric variables to plot', 
                   ha='center', va='center', transform=ax.transAxes, fontsize=16)
            ax.axis('off')
            return fig
        
        # Calculate subplot layout
        n_cols = min(3, n_numeric)
        n_rows = (n_numeric + n_cols - 1) // n_cols
        
        # Add extra row for correlation matrix if we have multiple variables
        if n_numeric > 1:
            n_rows += 1
        
        fig, axes = plt.subplots(n_rows, n_cols, figsize=(5*n_cols, 4*n_rows))
        
        if n_rows == 1 and n_cols == 1:
            axes = [axes]
        elif n_rows == 1:
            axes = [axes]
        else:
            axes = axes.flatten()
        
        # Plot histograms for numeric variables
        for i, var in enumerate(numeric_vars):
            ax = axes[i] if i < len(axes) else None
            if ax is not None:
                if group_vars is not None and len(group_vars) == 1:
                    # Group by first group variable
                    group_var = group_vars[0]
                    for group_val in clean_data[group_var].unique():
                        if pd.notna(group_val):
                            subset = clean_data[clean_data[group_var] == group_val][var].dropna()
                            if len(subset) > 0:
                                ax.hist(subset, alpha=0.7, bins=20, label=f'{group_var}={group_val}')
                    ax.legend()
                else:
                    clean_data[var].dropna().hist(ax=ax, bins=20, alpha=0.7, edgecolor='black')
                
                ax.set_xlabel(var)
                ax.set_ylabel('Frequency')
                ax.set_title(f'Distribution of {var}')
                ax.grid(True, alpha=0.3)
        
        # Hide unused subplots
        for i in range(n_numeric, n_cols * (n_rows - (1 if n_numeric > 1 else 0))):
            if i < len(axes):
                axes[i].axis('off')
        
        # Plot correlation matrix if we have multiple numeric variables
        if n_numeric > 1 and correlation_matrix is not None:
            corr_ax_idx = n_cols * (n_rows - 1)
            if corr_ax_idx < len(axes):
                # Use the entire bottom row for correlation matrix
                for j in range(n_cols):
                    if corr_ax_idx + j < len(axes):
                        if j == 0:
                            # Plot correlation heatmap in first subplot of bottom row
                            im = axes[corr_ax_idx + j].imshow(correlation_matrix, cmap='coolwarm', 
                                                            vmin=-1, vmax=1, aspect='auto')
                            axes[corr_ax_idx + j].set_xticks(range(len(numeric_vars)))
                            axes[corr_ax_idx + j].set_yticks(range(len(numeric_vars)))
                            axes[corr_ax_idx + j].set_xticklabels(numeric_vars, rotation=45, ha='right')
                            axes[corr_ax_idx + j].set_yticklabels(numeric_vars)
                            axes[corr_ax_idx + j].set_title('Correlation Matrix')
                            
                            # Add colorbar
                            plt.colorbar(im, ax=axes[corr_ax_idx + j], shrink=0.8)
                            
                            # Add correlation values as text
                            for k in range(len(numeric_vars)):
                                for l in range(len(numeric_vars)):
                                    text = axes[corr_ax_idx + j].text(l, k, f'{correlation_matrix.iloc[k, l]:.2f}',
                                                                    ha="center", va="center", color="black")
                        else:
                            axes[corr_ax_idx + j].axis('off')
        
        plt.tight_layout()
        return fig
    elif return_type == "diagnostics":
        # Identify potential issues
        high_missing_vars = missing_summary[missing_summary['Missing_Percent'] > 20]['Variable'].tolist()
        
        # Low variance variables
        low_variance_vars = []
        for var in numeric_vars:
            var_val = clean_data[var].var()
            if pd.notna(var_val) and var_val < 1e-10:
                low_variance_vars.append(var)
        
        # High correlation pairs
        high_corr_pairs = None
        if correlation_matrix is not None and len(correlation_matrix) > 1:
            # Find pairs with high correlation (>0.8)
            corr_matrix = correlation_matrix.copy()
            # Set diagonal and upper triangle to NaN to avoid duplicates
            for i in range(len(corr_matrix)):
                for j in range(i, len(corr_matrix.columns)):
                    corr_matrix.iloc[i, j] = np.nan
            
            high_corr_mask = np.abs(corr_matrix) > 0.8
            high_corr_indices = np.where(high_corr_mask)
            
            if len(high_corr_indices[0]) > 0:
                high_corr_pairs = pd.DataFrame({
                    'Var1': [corr_matrix.index[i] for i in high_corr_indices[0]],
                    'Var2': [corr_matrix.columns[j] for j in high_corr_indices[1]],
                    'Correlation': [corr_matrix.iloc[i, j] for i, j in zip(high_corr_indices[0], high_corr_indices[1])]
                })
        
        # Recommendations
        missing_rec = ("Consider imputation or exclusion for high missing variables" 
                      if high_missing_vars else "No major missing data issues")
        collin_rec = ("High correlation detected between some variables" 
                     if high_corr_pairs is not None and len(high_corr_pairs) > 0 
                     else "No major multicollinearity issues")
        
        return {
            'data_quality_flags': {
                'high_missing_variables': high_missing_vars,
                'low_variance_variables': low_variance_vars,
                'high_correlation_pairs': high_corr_pairs
            },
            'recommendations': {
                'missing_data': missing_rec,
                'multicollinearity': collin_rec
            }
        }
    else:  # return_type == "all"
        return results
