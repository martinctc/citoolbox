# Sample Data Usage Examples for CIToolbox

This document demonstrates how to use the sample data generation functions
in the CIToolbox package for both R and Python.

**Repository**: https://github.com/martinctc/citoolbox

## R Examples

### Basic Sample Data Generation

```r
library(citoolbox)

# Load pre-generated sample data (recommended for reproducible examples)
data <- load_sample_data()

# View structure
str(data)
head(data)

# Summary statistics
summary(data)
```

### Custom Sample Data Generation

```r
# Generate custom sample data
custom_data <- generate_sample_data(
  n_persons = 500,      # Number of individuals
  n_periods = 12,       # Number of time periods
  treatment_prob = 0.4, # Treatment probability
  start_date = "2018-01-01",
  period_type = "monthly",
  seed = 123
)

# Examine the data
dim(custom_data)
table(custom_data$Treatment)
```

### Using Sample Data with CIToolbox Functions

```r
# Load sample data
data <- load_sample_data()

# Define treatment and outcome variables
treatment_var <- "Treatment"
outcome_var <- "Outcome"
confounders <- c("Age", "Gender", "Education", "Income", "HealthStatus", 
                 "Employed", "Region")

# Run Linear DML analysis
dml_result <- run_linear_dml(
  data = data,
  treatment = treatment_var,
  outcome = outcome_var, 
  confounders = confounders,
  return_type = "all"
)

# Print results
print(dml_result)
summary(dml_result)

# Run Causal Forest
forest_result <- run_causal_forest(
  data = data,
  treatment = treatment_var,
  outcome = outcome_var,
  confounders = confounders,
  return_type = "summary"
)

# Event Study DiD (using time periods)
did_result <- run_event_study_did(
  data = data,
  outcome = outcome_var,
  unit_id = "PersonId",
  time_id = "TimePeriod", 
  treatment = treatment_var,
  return_type = "all"
)

# Check covariate balance
balance_result <- check_covariate_balance(
  data = data,
  treatment = treatment_var,
  confounders = confounders,
  return_type = "summary"
)

# Explore the data
explore_result <- explore_data(
  data = data,
  group_by = "Treatment",
  return_type = "all"
)
```

## Python Examples

### Basic Sample Data Generation

```python
import citoolbox as ci
import pandas as pd

# Load pre-generated sample data (recommended for reproducible examples)
data = ci.load_sample_data()

# View structure
print(data.info())
print(data.head())

# Describe the data
ci.describe_sample_data(data)
print(data.describe())
```

### Custom Sample Data Generation

```python
# Generate custom sample data
custom_data = ci.generate_sample_data(
    n_persons=500,         # Number of individuals  
    n_periods=12,          # Number of time periods
    treatment_prob=0.4,    # Treatment probability
    start_date="2018-01-01",
    period_type="monthly",
    seed=123
)

# Examine the data
print(f"Data shape: {custom_data.shape}")
print(f"Treatment distribution:\n{custom_data['Treatment'].value_counts()}")
print(f"Date range: {custom_data['Date'].min()} to {custom_data['Date'].max()}")
```

### Using Sample Data with CIToolbox Functions

```python
# Load sample data
data = ci.load_sample_data()

# Define variables
treatment_var = "Treatment"
outcome_var = "Outcome"
confounders = ["Age", "Gender", "Education", "Income", "HealthStatus", 
               "Employed", "Region"]

# Run Linear DML analysis
dml_result = ci.run_linear_dml(
    data=data,
    treatment=treatment_var,
    outcome=outcome_var,
    confounders=confounders,
    return_type="all"
)

print(dml_result)

# Run Causal Forest
forest_result = ci.run_causal_forest(
    data=data,
    treatment=treatment_var,
    outcome=outcome_var,
    confounders=confounders,
    return_type="summary"
)

# Event Study DiD (using time periods)
did_result = ci.run_event_study_did(
    data=data,
    outcome=outcome_var,
    unit_id="PersonId",
    time_id="TimePeriod",
    treatment=treatment_var,
    return_type="all"
)

# Check covariate balance
balance_result = ci.check_covariate_balance(
    data=data,
    treatment=treatment_var,
    confounders=confounders,
    return_type="summary"
)

# Explore the data
explore_result = ci.explore_data(
    data=data,
    group_by="Treatment",
    return_type="all"
)
```

## Data Structure

The sample dataset includes the following key variables:

### Identifiers
- `PersonId`: Individual identifier (1, 2, 3, ...)
- `Date`: Time period identifier (quarterly by default)
- `TimePeriod`: Sequential time period (0, 1, 2, ...)

### Treatment and Outcome
- `Treatment`: Binary treatment indicator (0/1), absorbing state
- `Outcome`: Health improvement score (continuous outcome)

### Demographic Confounders
- `Age`: Age in years (time-varying)
- `Gender`: Male/Female (time-invariant)
- `Education`: High School/Bachelor/Graduate (time-invariant)
- `Income`: Annual income (time-varying with growth)
- `Region`: North/South/East/West (time-invariant)

### Health and Economic Variables
- `HealthStatus`: Health score 0-100 (time-varying, AR(1) process)
- `Employed`: Employment status (time-varying binary)

### Additional Variables
- `Age_Squared`: Quadratic age term
- `Income_Log`: Log-transformed income
- `Health_Employment_Interaction`: Interaction term
- `Outcome_Lag1`: Lagged outcome (for dynamic models)
- `HealthStatus_Lag1`: Lagged health status

### Baseline Variables
- `Age_Baseline`: Age at first period
- `Income_Baseline`: Income at first period

## Data Features

1. **Panel Structure**: Complete balanced panel with individuals observed over time
2. **Realistic Confounders**: Variables follow realistic distributions and correlations
3. **Treatment Assignment**: Non-random treatment with selection on observables
4. **Absorbing Treatment**: Once treated, individuals remain treated (staggered adoption)
5. **Heterogeneous Effects**: Treatment effects vary by individual characteristics
6. **Missing Data**: Realistic missing data patterns (5% missing)
7. **Time Trends**: Variables evolve realistically over time

## Usage Tips

1. **Reproducibility**: Use `load_sample_data()` for consistent examples
2. **Customization**: Use `generate_sample_data()` with different parameters for specific scenarios
3. **Sample Size**: Start with smaller samples (n_persons=100) for testing, scale up for analysis
4. **Missing Data**: The dataset includes realistic missing data - handle appropriately in analysis
5. **Variable Selection**: Choose confounders based on your research question
6. **Time Structure**: Use `TimePeriod` for event study analysis, `Date` for calendar time effects

This sample data is designed to work seamlessly with all CIToolbox functions and provides a realistic testing environment for causal inference methods.
