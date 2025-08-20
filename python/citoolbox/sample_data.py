"""
Sample Data Generation for CIToolbox

This module provides functions to generate simulated panel/longitudinal datasets
suitable for causal inference analysis. The datasets include person identifiers,
dates, treatment variables, outcomes, and confounders.
"""

import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from typing import Optional, Literal
import warnings


def generate_sample_data(
    n_persons: int = 1000,
    n_periods: int = 8,
    treatment_prob: float = 0.3,
    start_date: str = "2020-01-01",
    period_type: Literal["monthly", "quarterly", "yearly"] = "quarterly",
    seed: int = 42
) -> pd.DataFrame:
    """
    Generate simulated panel data for causal inference analysis.
    
    Creates a simulated panel/longitudinal dataset suitable for causal inference analysis.
    The dataset includes person identifiers, dates, treatment variables, outcomes, and 
    confounders that can be used to test and demonstrate the CIToolbox functions.
    
    Parameters
    ----------
    n_persons : int, default=1000
        Number of individuals in the panel
    n_periods : int, default=8
        Number of time periods per person
    treatment_prob : float, default=0.3
        Probability of treatment assignment
    start_date : str, default="2020-01-01"
        Starting date for the panel
    period_type : {"monthly", "quarterly", "yearly"}, default="quarterly"
        Type of time periods
    seed : int, default=42
        Random seed for reproducibility
    
    Returns
    -------
    pd.DataFrame
        Panel dataset with PersonId, Date, treatment, outcome, and confounders
    
    Examples
    --------
    >>> # Generate default sample data
    >>> sample_data = generate_sample_data()
    >>> 
    >>> # Generate larger sample with monthly periods
    >>> large_sample = generate_sample_data(n_persons=2000, n_periods=12, 
    ...                                     period_type="monthly")
    """
    
    # Set seed for reproducibility
    np.random.seed(seed)
    
    # Input validation
    if n_persons <= 0 or n_periods <= 0:
        raise ValueError("n_persons and n_periods must be positive integers")
    
    if not 0 <= treatment_prob <= 1:
        raise ValueError("treatment_prob must be between 0 and 1")
    
    if period_type not in ["monthly", "quarterly", "yearly"]:
        raise ValueError("period_type must be 'monthly', 'quarterly', or 'yearly'")
    
    # Create date sequence
    start_date = pd.to_datetime(start_date)
    
    if period_type == "monthly":
        dates = pd.date_range(start=start_date, periods=n_periods, freq='M')
    elif period_type == "quarterly":
        dates = pd.date_range(start=start_date, periods=n_periods, freq='Q')
    else:  # yearly
        dates = pd.date_range(start=start_date, periods=n_periods, freq='Y')
    
    # Create panel structure
    person_ids = list(range(1, n_persons + 1))
    panel_data = pd.DataFrame([
        {'PersonId': person_id, 'Date': date}
        for person_id in person_ids
        for date in dates
    ])
    
    # Sort by PersonId and Date
    panel_data = panel_data.sort_values(['PersonId', 'Date']).reset_index(drop=True)
    
    # Generate time-invariant individual characteristics
    person_chars = pd.DataFrame({
        'PersonId': person_ids,
        'Age_Baseline': np.round(np.random.normal(45, 12, n_persons)).astype(int),
        'Gender': np.random.choice(['Male', 'Female'], n_persons, p=[0.48, 0.52]),
        'Education': np.random.choice(
            ['High School', 'Bachelor', 'Graduate'], 
            n_persons, p=[0.4, 0.4, 0.2]
        ),
        'Income_Baseline': np.exp(np.random.normal(np.log(50000), 0.5, n_persons)),
        'Region': np.random.choice(['North', 'South', 'East', 'West'], n_persons)
    })
    
    # Convert categorical variables to appropriate types
    person_chars['Gender'] = person_chars['Gender'].astype('category')
    person_chars['Education'] = pd.Categorical(
        person_chars['Education'], 
        categories=['High School', 'Bachelor', 'Graduate'], 
        ordered=True
    )
    person_chars['Region'] = person_chars['Region'].astype('category')
    
    # Merge individual characteristics
    panel_data = panel_data.merge(person_chars, on='PersonId', how='left')
    
    # Generate time-varying variables
    n_obs = len(panel_data)
    
    # Create time period indicator (0, 1, 2, ...)
    panel_data['TimePeriod'] = panel_data.groupby('PersonId')['Date'].transform(
        lambda x: range(len(x))
    )
    
    # Age (increases with time)
    time_increment = {
        'monthly': 1/12,
        'quarterly': 0.25,
        'yearly': 1.0
    }[period_type]
    
    panel_data['Age'] = panel_data['Age_Baseline'] + panel_data['TimePeriod'] * time_increment
    
    # Income (with growth and individual heterogeneity)
    income_growth = np.random.normal(0.02, 0.01, n_obs)  # 2% average growth per period
    panel_data['Income'] = panel_data['Income_Baseline'] * (1 + income_growth * panel_data['TimePeriod'])
    
    # Health status (continuous, 0-100 scale)
    # Baseline health varies by individual characteristics
    health_baseline = (75 + 
                      5 * (panel_data['Gender'] == 'Female').astype(int) +  # Women slightly healthier
                      3 * (panel_data['Education'] == 'Bachelor').astype(int) + 
                      6 * (panel_data['Education'] == 'Graduate').astype(int) +  # Education effect
                      -0.2 * (panel_data['Age_Baseline'] - 45) +  # Age effect
                      np.log(panel_data['Income_Baseline'] / 50000) * 3 +  # Income effect
                      np.random.normal(0, 8, n_obs))  # Individual random component
    
    # Health evolves over time with some persistence (AR(1) process)
    panel_data = panel_data.sort_values(['PersonId', 'Date']).reset_index(drop=True)
    panel_data['HealthStatus'] = np.nan
    
    for person in range(1, n_persons + 1):
        person_mask = panel_data['PersonId'] == person
        person_indices = panel_data.index[person_mask].tolist()
        person_obs = len(person_indices)
        
        health_series = np.zeros(person_obs)
        health_series[0] = health_baseline[person_indices[0]]
        
        if person_obs > 1:
            for t in range(1, person_obs):
                current_idx = person_indices[t]
                prev_idx = person_indices[t-1]
                
                # AR(1) process with slight deterioration over time
                health_series[t] = (0.8 * health_series[t-1] + 
                                  0.2 * health_baseline[current_idx] -
                                  0.5 * (panel_data.loc[current_idx, 'TimePeriod'] - 
                                        panel_data.loc[prev_idx, 'TimePeriod']) +
                                  np.random.normal(0, 3))
        
        # Constrain health status to [0, 100]
        health_series = np.clip(health_series, 0, 100)
        panel_data.loc[person_mask, 'HealthStatus'] = health_series
    
    # Employment status (binary)
    employment_logit = (-1 + 
                       0.1 * (panel_data['Age'] - 45) - 0.002 * (panel_data['Age'] - 45)**2 +  # Age effect
                       0.5 * (panel_data['Education'] == 'Bachelor').astype(int) + 
                       1.0 * (panel_data['Education'] == 'Graduate').astype(int) +
                       np.log(panel_data['Income'] / 50000) * 0.3 +
                       panel_data['HealthStatus'] * 0.01)
    
    employment_prob = 1 / (1 + np.exp(-employment_logit))  # logistic function
    panel_data['Employed'] = np.random.binomial(1, employment_prob)
    
    # Treatment assignment (with realistic selection)
    treatment_logit = (-2 +  # Base low probability
                      0.3 * (panel_data['Education'] == 'Bachelor').astype(int) + 
                      0.6 * (panel_data['Education'] == 'Graduate').astype(int) +
                      0.2 * (panel_data['Gender'] == 'Female').astype(int) +
                      -0.01 * panel_data['HealthStatus'] +  # Sicker people more likely treated
                      0.0001 * (panel_data['Income'] - 50000) +  # Wealth effect
                      0.1 * panel_data['Employed'] +
                      np.random.normal(0, 0.5, n_obs))  # Random component
    
    treatment_prob_individual = 1 / (1 + np.exp(-treatment_logit))
    panel_data['Treatment'] = np.random.binomial(1, treatment_prob_individual)
    
    # Staggered treatment adoption (absorbing state)
    panel_data = panel_data.sort_values(['PersonId', 'Date']).reset_index(drop=True)
    
    for person in range(1, n_persons + 1):
        person_mask = panel_data['PersonId'] == person
        person_indices = panel_data.index[person_mask]
        treatments = panel_data.loc[person_mask, 'Treatment'].values
        
        # If ever treated, make it absorbing from first treatment onwards
        first_treatment = np.where(treatments == 1)[0]
        if len(first_treatment) > 0:
            first_treatment_idx = first_treatment[0]
            treatment_indices = person_indices[first_treatment_idx:]
            panel_data.loc[treatment_indices, 'Treatment'] = 1
    
    # Generate outcome variable with treatment effect
    # True treatment effect varies by individual characteristics
    true_ate_individual = (5 +  # Base treatment effect
                          2 * (panel_data['Education'] == 'Graduate').astype(int) +  # Higher education benefits more
                          1 * (panel_data['Gender'] == 'Female').astype(int) +  # Gender interaction
                          -0.05 * panel_data['Age'] +  # Age interaction
                          np.random.normal(0, 2, n_obs))  # Individual heterogeneity
    
    # Outcome: Health improvement score
    panel_data['Outcome'] = (10 +  # Baseline
                           panel_data['Treatment'] * true_ate_individual +  # Treatment effect
                           0.1 * panel_data['HealthStatus'] +  # Health status effect
                           2 * panel_data['Employed'] +  # Employment effect
                           0.0001 * (panel_data['Income'] - 50000) +  # Income effect
                           1 * (panel_data['Education'] == 'Bachelor').astype(int) + 
                           2 * (panel_data['Education'] == 'Graduate').astype(int) +  # Education
                           0.5 * (panel_data['Gender'] == 'Female').astype(int) +  # Gender effect
                           -0.05 * panel_data['Age'] +  # Age effect
                           panel_data['TimePeriod'] * 0.2 +  # Time trend
                           np.random.normal(0, 4, n_obs))  # Random error
    
    # Create additional confounders as combinations/transformations
    panel_data['Age_Squared'] = panel_data['Age'] ** 2
    panel_data['Income_Log'] = np.log(panel_data['Income'])
    panel_data['Health_Employment_Interaction'] = panel_data['HealthStatus'] * panel_data['Employed']
    
    # Create lagged variables (useful for dynamic models)
    panel_data = panel_data.sort_values(['PersonId', 'Date']).reset_index(drop=True)
    panel_data['Outcome_Lag1'] = panel_data.groupby('PersonId')['Outcome'].shift(1)
    panel_data['HealthStatus_Lag1'] = panel_data.groupby('PersonId')['HealthStatus'].shift(1)
    
    # Add some missing values to make it realistic (5% missing)
    n_missing = int(0.05 * n_obs)
    missing_indices = np.random.choice(n_obs, size=n_missing, replace=False)
    
    # Distribute missing values across different variables
    income_missing = missing_indices[:n_missing//3]
    health_missing = missing_indices[n_missing//3:2*n_missing//3]
    
    panel_data.loc[income_missing, 'Income'] = np.nan
    panel_data.loc[health_missing, 'HealthStatus'] = np.nan
    
    # Reorder columns for better presentation
    column_order = [
        'PersonId', 'Date', 'TimePeriod', 'Treatment', 'Outcome',
        'Age', 'Gender', 'Education', 'Income', 'Income_Log',
        'HealthStatus', 'Employed', 'Region',
        'Age_Squared', 'Health_Employment_Interaction',
        'Outcome_Lag1', 'HealthStatus_Lag1',
        'Age_Baseline', 'Income_Baseline'
    ]
    
    panel_data = panel_data[column_order]
    
    # Add metadata as attributes
    panel_data.attrs = {
        'description': 'Simulated panel dataset for causal inference analysis',
        'n_persons': n_persons,
        'n_periods': n_periods,
        'treatment_prob': treatment_prob,
        'period_type': period_type,
        'true_ate_mean': 5,  # Base treatment effect
        'seed': seed
    }
    
    return panel_data


def load_sample_data() -> pd.DataFrame:
    """
    Load a pre-generated sample dataset.
    
    Convenience function to load a pre-generated sample dataset.
    This creates the same dataset each time (with fixed seed) for reproducible examples.
    
    Returns
    -------
    pd.DataFrame
        Sample panel data with fixed parameters
    
    Examples
    --------
    >>> # Load sample data
    >>> data = load_sample_data()
    >>> data.head()
    """
    return generate_sample_data(n_persons=1000, n_periods=8, seed=42)


def describe_sample_data(data: pd.DataFrame) -> None:
    """
    Print descriptive summary of sample data.
    
    Parameters
    ----------
    data : pd.DataFrame
        Sample data generated by generate_sample_data
    
    Examples
    --------
    >>> data = load_sample_data()
    >>> describe_sample_data(data)
    """
    
    print("CIToolbox Sample Panel Data")
    print("===========================\n")
    
    print(f"Dimensions: {len(data):,} observations, {len(data.columns)} variables")
    print(f"Panel structure: {data['PersonId'].nunique():,} persons, {data['Date'].nunique()} time periods")
    
    print(f"Date range: {data['Date'].min()} to {data['Date'].max()}")
    print(f"Treatment rate: {data['Treatment'].mean():.1%}")
    
    print("\nKey Variables:")
    print("  PersonId: Individual identifier")
    print("  Date: Time period identifier")
    print("  Treatment: Binary treatment indicator (0/1)")
    print("  Outcome: Health improvement score (continuous)")
    print("  Age, Gender, Education, Income: Demographic confounders")
    print("  HealthStatus, Employed: Health and economic confounders")
    print("  Region: Geographic confounder")
    
    print("\nSuitable for:")
    print("  - Linear DML analysis")
    print("  - Causal Forest (heterogeneous effects)")
    print("  - Event study DiD (staggered treatment)")
    print("  - Covariate balance assessment")
    print("  - Exploratory data analysis")
    
    # Show some basic statistics
    print(f"\nBasic Statistics:")
    print(f"  Mean outcome: {data['Outcome'].mean():.2f}")
    print(f"  Mean age: {data['Age'].mean():.1f}")
    print(f"  Employment rate: {data['Employed'].mean():.1%}")
    print(f"  Mean health status: {data['HealthStatus'].mean():.1f}")
    
    # Treatment timing analysis
    treatment_starts = data[data['Treatment'] == 1].groupby('PersonId')['TimePeriod'].min()
    if len(treatment_starts) > 0:
        print(f"\nTreatment Timing:")
        print(f"  First treatment period: {treatment_starts.min()}")
        print(f"  Last treatment period: {treatment_starts.max()}")
        print(f"  Most common treatment start: Period {treatment_starts.mode().iloc[0]}")


# Example usage and testing function
def test_sample_data():
    """Test function to verify sample data generation works correctly."""
    print("Testing sample data generation...")
    
    # Test basic generation
    data = generate_sample_data(n_persons=100, n_periods=5, seed=42)
    assert len(data) == 500, f"Expected 500 rows, got {len(data)}"
    assert data['PersonId'].nunique() == 100, f"Expected 100 unique persons"
    assert data['Date'].nunique() == 5, f"Expected 5 unique dates"
    
    # Test different period types
    monthly_data = generate_sample_data(n_persons=10, n_periods=12, period_type="monthly", seed=42)
    quarterly_data = generate_sample_data(n_persons=10, n_periods=4, period_type="quarterly", seed=42)
    yearly_data = generate_sample_data(n_persons=10, n_periods=3, period_type="yearly", seed=42)
    
    assert len(monthly_data) == 120
    assert len(quarterly_data) == 40
    assert len(yearly_data) == 30
    
    # Test data quality
    assert data['Treatment'].isin([0, 1]).all(), "Treatment should be binary"
    assert (data['Age'] >= 0).all(), "Age should be non-negative"
    assert (data['HealthStatus'] >= 0).all() and (data['HealthStatus'] <= 100).all(), "Health should be 0-100"
    
    print("All tests passed!")
    return True


if __name__ == "__main__":
    # Run tests if script is executed directly
    test_sample_data()
    
    # Generate and describe sample data
    sample_data = load_sample_data()
    describe_sample_data(sample_data)
