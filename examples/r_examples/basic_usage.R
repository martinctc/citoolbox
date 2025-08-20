# CIToolbox R Examples

# Example 1: Basic Linear DML Analysis
# ====================================

library(citoolbox)

# Create sample panel data
set.seed(42)
n <- 200
data <- data.frame(
  unit_id = rep(1:40, each = 5),
  time = rep(1:5, times = 40),
  treatment = rbinom(n, 1, 0.4),
  x1 = rnorm(n, 0, 1),
  x2 = rnorm(n, 0, 1),
  x3 = rnorm(n, 0, 1)
)

# Add outcome with treatment effect
data$outcome <- 2 * data$treatment + 0.5 * data$x1 + 0.3 * data$x2 - 0.2 * data$x3 + rnorm(n, 0, 1)

# Run Linear DML
dml_result <- run_linear_dml(
  data = data,
  outcome = "outcome", 
  treatment = "treatment",
  confounders = c("x1", "x2", "x3"),
  return_type = "all"
)

print(dml_result)

# Example 2: Causal Forest Analysis
# =================================

cf_result <- run_causal_forest(
  data = data,
  outcome = "outcome",
  treatment = "treatment", 
  confounders = c("x1", "x2", "x3"),
  return_type = "summary"
)

print(cf_result)

# Example 3: Covariate Balance Check
# ==================================

balance_result <- check_covariate_balance(
  data = data,
  treatment = "treatment",
  confounders = c("x1", "x2", "x3"),
  return_type = "summary"
)

print(balance_result)

# Example 4: Exploratory Data Analysis
# ====================================

explore_result <- explore_data(
  data = data,
  variables = c("outcome", "x1", "x2", "x3"),
  group_vars = "treatment",
  return_type = "summary"
)

print(explore_result)

# Example 5: Event Study DiD (with panel structure)
# =================================================

# Create panel data with staggered treatment adoption
set.seed(42)
panel_data <- expand.grid(
  unit_id = 1:20,
  time = 1:10
)

panel_data$treatment <- 0
# Units 1-5 get treatment starting at time 6
panel_data$treatment[panel_data$unit_id <= 5 & panel_data$time >= 6] <- 1
# Units 6-10 get treatment starting at time 8  
panel_data$treatment[panel_data$unit_id >= 6 & panel_data$unit_id <= 10 & panel_data$time >= 8] <- 1

# Add controls and outcome
panel_data$x1 <- rnorm(nrow(panel_data), 0, 1)
panel_data$outcome <- 0.5 * panel_data$treatment + 0.2 * panel_data$x1 + 
                     0.1 * panel_data$time + rnorm(nrow(panel_data), 0, 0.5)

# Run Event Study DiD
event_study_result <- run_event_study_did(
  data = panel_data,
  outcome = "outcome",
  treatment = "treatment", 
  time = "time",
  unit_id = "unit_id",
  controls = "x1",
  window = c(-3, 3),
  return_type = "summary"
)

print(event_study_result)
