"""
Test sample data functionality in Python
"""

import pytest
import pandas as pd
import numpy as np
from citoolbox.sample_data import generate_sample_data, load_sample_data, describe_sample_data
import citoolbox as ci


class TestSampleDataGeneration:
    """Test sample data generation functionality."""
    
    def test_default_parameters(self):
        """Test generate_sample_data with default parameters."""
        data = generate_sample_data(n_persons=10, n_periods=4, seed=42)
        
        # Check dimensions
        assert len(data) == 40  # 10 persons * 4 periods
        assert len(data.columns) >= 15  # At least 15 columns
        
        # Check panel structure
        assert data['PersonId'].nunique() == 10
        assert data['Date'].nunique() == 4
        
        # Check required columns
        required_cols = ['PersonId', 'Date', 'Treatment', 'Outcome', 'Age', 
                        'Gender', 'Education', 'Income', 'HealthStatus', 'Employed']
        assert all(col in data.columns for col in required_cols)
        
        # Check data types and ranges
        assert pd.api.types.is_numeric_dtype(data['PersonId'])
        assert pd.api.types.is_datetime64_any_dtype(data['Date'])
        assert set(data['Treatment'].unique()).issubset({0, 1})
        assert pd.api.types.is_numeric_dtype(data['Outcome'])
        assert (data['Age'] > 0).all()
        assert ((data['HealthStatus'] >= 0) & (data['HealthStatus'] <= 100)).all()
    
    def test_period_types(self):
        """Test different period types."""
        # Test monthly periods
        monthly_data = generate_sample_data(n_persons=5, n_periods=12, 
                                          period_type="monthly", seed=42)
        assert len(monthly_data) == 60
        
        # Test yearly periods
        yearly_data = generate_sample_data(n_persons=5, n_periods=3,
                                         period_type="yearly", seed=42)
        assert len(yearly_data) == 15
        
        # Check date differences
        monthly_dates = monthly_data['Date'].unique()
        yearly_dates = yearly_data['Date'].unique()
        
        assert len(monthly_dates) == 12
        assert len(yearly_dates) == 3
    
    def test_absorbing_treatment(self):
        """Test that treatment follows absorbing state property."""
        data = generate_sample_data(n_persons=20, n_periods=6, seed=42)
        
        # Check that treatment is absorbing for each person
        for person_id in data['PersonId'].unique():
            person_data = data[data['PersonId'] == person_id].sort_values('TimePeriod')
            treatment_sequence = person_data['Treatment'].values
            
            # If any treatment = 1, all subsequent should be 1
            if any(treatment_sequence == 1):
                first_treatment = np.where(treatment_sequence == 1)[0][0]
                assert all(treatment_sequence[first_treatment:] == 1)
    
    def test_load_sample_data_consistency(self):
        """Test that load_sample_data returns consistent data."""
        # Should return same data each time (fixed seed)
        data1 = load_sample_data()
        data2 = load_sample_data()
        
        assert len(data1) == len(data2)
        assert len(data1.columns) == len(data2.columns)
        pd.testing.assert_series_equal(data1['PersonId'], data2['PersonId'])
        pd.testing.assert_series_equal(data1['Treatment'], data2['Treatment'])
        
        # Check default dimensions
        assert data1['PersonId'].nunique() == 1000
        assert data1['Date'].nunique() == 8
    
    def test_with_citoolbox_functions(self):
        """Test sample data works with CIToolbox functions."""
        # Load small sample for testing
        data = generate_sample_data(n_persons=50, n_periods=4, seed=42)
        
        # Test with DML function
        dml_result = ci.run_linear_dml(
            data=data,
            treatment="Treatment",
            outcome="Outcome", 
            confounders=["Age", "Gender", "Income", "HealthStatus"],
            return_type="model"
        )
        assert dml_result is not None
        
        # Test with balance function
        balance_result = ci.check_covariate_balance(
            data=data,
            treatment="Treatment",
            confounders=["Age", "Gender", "Income", "HealthStatus"],
            return_type="summary"
        )
        assert balance_result is not None
        
        # Test with explore function
        explore_result = ci.explore_data(
            data=data,
            group_by="Treatment",
            return_type="summary"
        )
        assert explore_result is not None
    
    def test_edge_cases(self):
        """Test edge cases for sample data generation."""
        # Very small sample
        small_data = generate_sample_data(n_persons=2, n_periods=2, seed=42)
        assert len(small_data) == 4
        
        # Single period (cross-sectional)
        cross_data = generate_sample_data(n_persons=10, n_periods=1, seed=42)
        assert len(cross_data) == 10
        assert (cross_data['TimePeriod'] == 0).all()
        
        # High treatment probability
        high_treat_data = generate_sample_data(n_persons=100, n_periods=3, 
                                             treatment_prob=0.9, seed=42)
        assert high_treat_data['Treatment'].mean() > 0.7  # High but not exactly 0.9 due to selection
        
        # Low treatment probability
        low_treat_data = generate_sample_data(n_persons=100, n_periods=3,
                                            treatment_prob=0.1, seed=42)
        assert low_treat_data['Treatment'].mean() < 0.3  # Should be low
    
    def test_parameter_validation(self):
        """Test parameter validation."""
        # Invalid n_persons
        with pytest.raises(ValueError):
            generate_sample_data(n_persons=0)
        with pytest.raises(ValueError):
            generate_sample_data(n_persons=-1)
        
        # Invalid n_periods
        with pytest.raises(ValueError):
            generate_sample_data(n_periods=0)
        with pytest.raises(ValueError):
            generate_sample_data(n_periods=-1)
        
        # Invalid treatment_prob
        with pytest.raises(ValueError):
            generate_sample_data(treatment_prob=-0.1)
        with pytest.raises(ValueError):
            generate_sample_data(treatment_prob=1.1)
        
        # Invalid period_type
        with pytest.raises(ValueError):
            generate_sample_data(period_type="daily")
        with pytest.raises(ValueError):
            generate_sample_data(period_type="invalid")
    
    def test_missing_data_simulation(self):
        """Test that missing data is simulated correctly."""
        data = generate_sample_data(n_persons=100, n_periods=5, seed=42)
        
        # Should have some missing values
        assert data.isnull().sum().sum() > 0
        
        # Missing rate should be reasonable (around 5%)
        total_missing = data.isnull().sum().sum()
        total_values = len(data) * len(data.columns)
        missing_rate = total_missing / total_values
        assert 0.01 < missing_rate < 0.1  # Between 1% and 10%
    
    def test_data_attributes(self):
        """Test that data attributes are set correctly."""
        data = generate_sample_data(n_persons=100, n_periods=5, 
                                  treatment_prob=0.3, seed=42)
        
        # Check attributes
        assert 'description' in data.attrs
        assert data.attrs['n_persons'] == 100
        assert data.attrs['n_periods'] == 5
        assert data.attrs['treatment_prob'] == 0.3
        assert data.attrs['seed'] == 42
    
    def test_describe_sample_data(self):
        """Test describe_sample_data function."""
        data = load_sample_data()
        
        # Should run without error and print information
        # This is hard to test directly, but we can check it doesn't crash
        try:
            describe_sample_data(data)
            success = True
        except Exception as e:
            success = False
        
        assert success
    
    def test_categorical_variables(self):
        """Test that categorical variables are properly encoded."""
        data = generate_sample_data(n_persons=50, n_periods=3, seed=42)
        
        # Check categorical variables
        assert data['Gender'].dtype.name == 'category'
        assert data['Education'].dtype.name == 'category'
        assert data['Region'].dtype.name == 'category'
        
        # Check valid categories
        assert set(data['Gender'].cat.categories) == {'Male', 'Female'}
        assert set(data['Education'].cat.categories) == {'High School', 'Bachelor', 'Graduate'}
        assert set(data['Region'].cat.categories) == {'North', 'South', 'East', 'West'}
    
    def test_time_varying_variables(self):
        """Test that time-varying variables change appropriately over time."""
        data = generate_sample_data(n_persons=20, n_periods=6, seed=42)
        
        # Check that Age increases over time for each person
        for person_id in data['PersonId'].unique():
            person_data = data[data['PersonId'] == person_id].sort_values('TimePeriod')
            ages = person_data['Age'].values
            
            # Age should be non-decreasing (allowing for small rounding errors)
            age_diffs = np.diff(ages)
            assert (age_diffs >= -0.1).all()  # Allow small negative differences due to rounding
        
        # Check that some variables have variation within persons
        person_income_vars = []
        for person_id in data['PersonId'].unique():
            person_data = data[data['PersonId'] == person_id]
            income_var = person_data['Income'].var()
            person_income_vars.append(income_var)
        
        # Most people should have some income variation over time
        assert np.mean(person_income_vars) > 0


if __name__ == "__main__":
    # Run tests
    pytest.main([__file__, "-v"])
