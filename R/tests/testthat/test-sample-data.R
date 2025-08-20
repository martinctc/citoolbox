# Test sample data functionality in R
library(testthat)

# Test basic sample data generation
test_that("generate_sample_data works with default parameters", {
  # Generate small sample for testing
  data <- generate_sample_data(n_persons = 10, n_periods = 4, seed = 42)
  
  # Check dimensions
  expect_equal(nrow(data), 40)  # 10 persons * 4 periods
  expect_true(ncol(data) >= 15)  # At least 15 columns
  
  # Check panel structure
  expect_equal(length(unique(data$PersonId)), 10)
  expect_equal(length(unique(data$Date)), 4)
  
  # Check required columns
  required_cols <- c("PersonId", "Date", "Treatment", "Outcome", "Age", 
                     "Gender", "Education", "Income", "HealthStatus", "Employed")
  expect_true(all(required_cols %in% colnames(data)))
  
  # Check data types and ranges
  expect_true(is.numeric(data$PersonId))
  expect_true(inherits(data$Date, "Date"))
  expect_true(all(data$Treatment %in% c(0, 1)))
  expect_true(is.numeric(data$Outcome))
  expect_true(all(data$Age > 0))
  expect_true(all(data$HealthStatus >= 0 & data$HealthStatus <= 100))
})

test_that("generate_sample_data works with different period types", {
  # Test monthly periods
  monthly_data <- generate_sample_data(n_persons = 5, n_periods = 12, 
                                      period_type = "monthly", seed = 42)
  expect_equal(nrow(monthly_data), 60)
  
  # Test yearly periods  
  yearly_data <- generate_sample_data(n_persons = 5, n_periods = 3,
                                     period_type = "yearly", seed = 42)
  expect_equal(nrow(yearly_data), 15)
  
  # Check date differences
  monthly_dates <- unique(monthly_data$Date)
  expect_equal(length(monthly_dates), 12)
  
  yearly_dates <- unique(yearly_data$Date)
  expect_equal(length(yearly_dates), 3)
})

test_that("generate_sample_data creates absorbing treatment", {
  data <- generate_sample_data(n_persons = 20, n_periods = 6, seed = 42)
  
  # Check that treatment is absorbing for each person
  for(person_id in unique(data$PersonId)) {
    person_data <- data[data$PersonId == person_id, ]
    person_data <- person_data[order(person_data$TimePeriod), ]
    
    # If any treatment = 1, all subsequent should be 1
    treatment_sequence <- person_data$Treatment
    if(any(treatment_sequence == 1)) {
      first_treatment <- min(which(treatment_sequence == 1))
      expect_true(all(treatment_sequence[first_treatment:length(treatment_sequence)] == 1))
    }
  }
})

test_that("load_sample_data returns consistent data", {
  # Should return same data each time (fixed seed)
  data1 <- load_sample_data()
  data2 <- load_sample_data()
  
  expect_equal(nrow(data1), nrow(data2))
  expect_equal(ncol(data1), ncol(data2))
  expect_equal(data1$PersonId, data2$PersonId)
  expect_equal(data1$Treatment, data2$Treatment)
  
  # Check default dimensions
  expect_equal(length(unique(data1$PersonId)), 1000)
  expect_equal(length(unique(data1$Date)), 8)
})

test_that("sample data works with citoolbox functions", {
  # Load small sample for testing
  data <- generate_sample_data(n_persons = 50, n_periods = 4, seed = 42)
  
  # Test with DML function
  expect_no_error({
    dml_result <- run_linear_dml(
      data = data,
      treatment = "Treatment",
      outcome = "Outcome",
      confounders = c("Age", "Gender", "Income", "HealthStatus"),
      return_type = "model"
    )
  })
  
  # Test with balance function
  expect_no_error({
    balance_result <- check_covariate_balance(
      data = data,
      treatment = "Treatment", 
      confounders = c("Age", "Gender", "Income", "HealthStatus"),
      return_type = "summary"
    )
  })
  
  # Test with explore function
  expect_no_error({
    explore_result <- explore_data(
      data = data,
      group_by = "Treatment",
      return_type = "summary"
    )
  })
})

test_that("generate_sample_data handles edge cases", {
  # Very small sample
  small_data <- generate_sample_data(n_persons = 2, n_periods = 2, seed = 42)
  expect_equal(nrow(small_data), 4)
  
  # Single period (cross-sectional)
  cross_data <- generate_sample_data(n_persons = 10, n_periods = 1, seed = 42)
  expect_equal(nrow(cross_data), 10)
  expect_true(all(cross_data$TimePeriod == 0))
  
  # High treatment probability
  high_treat_data <- generate_sample_data(n_persons = 100, n_periods = 3, 
                                          treatment_prob = 0.9, seed = 42)
  expect_true(mean(high_treat_data$Treatment) > 0.7)  # Should be high but not exactly 0.9 due to selection
  
  # Low treatment probability
  low_treat_data <- generate_sample_data(n_persons = 100, n_periods = 3,
                                        treatment_prob = 0.1, seed = 42)
  expect_true(mean(low_treat_data$Treatment) < 0.3)  # Should be low
})

test_that("generate_sample_data parameter validation", {
  # Invalid n_persons
  expect_error(generate_sample_data(n_persons = 0))
  expect_error(generate_sample_data(n_persons = -1))
  
  # Invalid n_periods
  expect_error(generate_sample_data(n_periods = 0))
  expect_error(generate_sample_data(n_periods = -1))
  
  # Invalid treatment_prob
  expect_error(generate_sample_data(treatment_prob = -0.1))
  expect_error(generate_sample_data(treatment_prob = 1.1))
  
  # Invalid period_type
  expect_error(generate_sample_data(period_type = "daily"))
  expect_error(generate_sample_data(period_type = "invalid"))
})

# Run all tests
cat("Running sample data tests...\n")
test_results <- test_dir(".", reporter = "summary")
cat("Sample data tests completed.\n")
