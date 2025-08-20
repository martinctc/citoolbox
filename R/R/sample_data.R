#' Generate Sample Panel Data for CIToolbox
#'
#' Creates a simulated panel/longitudinal dataset suitable for causal inference analysis.
#' The dataset includes person identifiers, dates, treatment variables, outcomes, and confounders
#' that can be used to test and demonstrate the CIToolbox functions.
#'
#' @param n_persons Integer, number of individuals in the panel (default: 1000)
#' @param n_periods Integer, number of time periods per person (default: 8)
#' @param treatment_prob Numeric, probability of treatment assignment (default: 0.3)
#' @param start_date Character, starting date for the panel (default: "2020-01-01")
#' @param period_type Character, type of time periods: "monthly", "quarterly", "yearly" (default: "quarterly")
#' @param seed Integer, random seed for reproducibility (default: 42)
#'
#' @return A data.frame with panel structure containing PersonId, Date, treatment, outcome, and confounders
#' @export
#' @examples
#' \dontrun{
#' # Generate default sample data
#' sample_data <- generate_sample_data()
#' 
#' # Generate larger sample with monthly periods
#' large_sample <- generate_sample_data(n_persons = 2000, n_periods = 12, 
#'                                     period_type = "monthly")
#' }
generate_sample_data <- function(n_persons = 1000, n_periods = 8, treatment_prob = 0.3,
                                start_date = "2020-01-01", period_type = "quarterly", 
                                seed = 42) {
  
  # Set seed for reproducibility
  set.seed(seed)
  
  # Input validation
  if (n_persons <= 0 || n_periods <= 0) {
    stop("n_persons and n_periods must be positive integers")
  }
  
  if (treatment_prob < 0 || treatment_prob > 1) {
    stop("treatment_prob must be between 0 and 1")
  }
  
  if (!period_type %in% c("monthly", "quarterly", "yearly")) {
    stop("period_type must be 'monthly', 'quarterly', or 'yearly'")
  }
  
  # Create date sequence
  start_date <- as.Date(start_date)
  
  if (period_type == "monthly") {
    dates <- seq(from = start_date, by = "month", length.out = n_periods)
  } else if (period_type == "quarterly") {
    dates <- seq(from = start_date, by = "3 months", length.out = n_periods)
  } else { # yearly
    dates <- seq(from = start_date, by = "year", length.out = n_periods)
  }
  
  # Create panel structure
  panel_data <- expand.grid(
    PersonId = 1:n_persons,
    Date = dates,
    stringsAsFactors = FALSE
  )
  
  # Sort by PersonId and Date
  panel_data <- panel_data[order(panel_data$PersonId, panel_data$Date), ]
  
  # Generate time-invariant individual characteristics
  person_chars <- data.frame(
    PersonId = 1:n_persons,
    Age_Baseline = round(rnorm(n_persons, mean = 45, sd = 12)),
    Gender = sample(c("Male", "Female"), n_persons, replace = TRUE, prob = c(0.48, 0.52)),
    Education = sample(c("High School", "Bachelor", "Graduate"), n_persons, 
                      replace = TRUE, prob = c(0.4, 0.4, 0.2)),
    Income_Baseline = exp(rnorm(n_persons, mean = log(50000), sd = 0.5)),
    Region = sample(c("North", "South", "East", "West"), n_persons, replace = TRUE),
    stringsAsFactors = FALSE
  )
  
  # Convert categorical variables to factors for proper treatment
  person_chars$Gender <- as.factor(person_chars$Gender)
  person_chars$Education <- factor(person_chars$Education, 
                                  levels = c("High School", "Bachelor", "Graduate"),
                                  ordered = TRUE)
  person_chars$Region <- as.factor(person_chars$Region)
  
  # Merge individual characteristics
  panel_data <- merge(panel_data, person_chars, by = "PersonId")
  
  # Generate time-varying variables
  n_obs <- nrow(panel_data)
  
  # Create time period indicator (0, 1, 2, ...)
  panel_data$TimePeriod <- as.numeric(factor(panel_data$Date)) - 1
  
  # Age (increases with time)
  panel_data$Age <- panel_data$Age_Baseline + panel_data$TimePeriod * 
    ifelse(period_type == "monthly", 1/12, 
           ifelse(period_type == "quarterly", 0.25, 1))
  
  # Income (with growth and individual heterogeneity)
  income_growth <- rnorm(n_obs, mean = 0.02, sd = 0.01) # 2% average growth per period
  panel_data$Income <- panel_data$Income_Baseline * (1 + income_growth * panel_data$TimePeriod)
  
  # Health status (continuous, 0-100 scale)
  # Baseline health varies by individual characteristics
  health_baseline <- 75 + 
    5 * (panel_data$Gender == "Female") +  # Women slightly healthier
    3 * (panel_data$Education == "Bachelor") + 6 * (panel_data$Education == "Graduate") + # Education effect
    -0.2 * (panel_data$Age_Baseline - 45) + # Age effect
    log(panel_data$Income_Baseline / 50000) * 3 + # Income effect
    rnorm(n_obs, 0, 8) # Individual random component
  
  # Health evolves over time with some persistence
  panel_data <- panel_data[order(panel_data$PersonId, panel_data$Date), ]
  panel_data$HealthStatus <- NA
  
  for (person in 1:n_persons) {
    person_idx <- panel_data$PersonId == person
    person_obs <- sum(person_idx)
    
    health_series <- numeric(person_obs)
    health_series[1] <- health_baseline[person_idx][1]
    
    if (person_obs > 1) {
      for (t in 2:person_obs) {
        # AR(1) process with slight deterioration over time
        health_series[t] <- 0.8 * health_series[t-1] + 0.2 * health_baseline[person_idx][t] - 
          0.5 * (panel_data$TimePeriod[person_idx][t] - panel_data$TimePeriod[person_idx][t-1]) + 
          rnorm(1, 0, 3)
      }
    }
    
    panel_data$HealthStatus[person_idx] <- pmax(0, pmin(100, health_series))
  }
  
  # Employment status (binary)
  employment_prob <- plogis(-1 + 
                           0.1 * (panel_data$Age - 45) - 0.002 * (panel_data$Age - 45)^2 + # Age effect (inverted U)
                           0.5 * (panel_data$Education == "Bachelor") + 1.0 * (panel_data$Education == "Graduate") +
                           log(panel_data$Income / 50000) * 0.3 +
                           panel_data$HealthStatus * 0.01)
  
  panel_data$Employed <- rbinom(n_obs, 1, employment_prob)
  
  # Treatment assignment (with realistic selection)
  # Treatment more likely for certain groups and health conditions
  treatment_logit <- -2 + # Base low probability
    0.3 * (panel_data$Education == "Bachelor") + 0.6 * (panel_data$Education == "Graduate") +
    0.2 * (panel_data$Gender == "Female") +
    -0.01 * panel_data$HealthStatus + # Sicker people more likely to get treatment
    0.0001 * (panel_data$Income - 50000) + # Wealth effect
    0.1 * panel_data$Employed +
    rnorm(n_obs, 0, 0.5) # Random component
  
  treatment_prob_individual <- plogis(treatment_logit)
  panel_data$Treatment <- rbinom(n_obs, 1, treatment_prob_individual)
  
  # Staggered treatment adoption (some people get treated later)
  # Once treated, stay treated (absorbing state)
  panel_data <- panel_data[order(panel_data$PersonId, panel_data$Date), ]
  
  for (person in 1:n_persons) {
    person_idx <- which(panel_data$PersonId == person)
    treatments <- panel_data$Treatment[person_idx]
    
    # If ever treated, make it absorbing from first treatment onwards
    first_treatment <- which(treatments == 1)[1]
    if (!is.na(first_treatment)) {
      panel_data$Treatment[person_idx[first_treatment:length(person_idx)]] <- 1
    }
  }
  
  # Generate outcome variable with treatment effect
  # True treatment effect varies by individual characteristics
  true_ate_individual <- 5 + # Base treatment effect
    2 * (panel_data$Education == "Graduate") + # Higher education benefits more
    1 * (panel_data$Gender == "Female") + # Gender interaction
    -0.05 * panel_data$Age + # Age interaction (diminishing returns)
    rnorm(n_obs, 0, 2) # Individual heterogeneity in treatment effect
  
  # Outcome: Health improvement score (can be negative)
  panel_data$Outcome <- 10 + # Baseline
    panel_data$Treatment * true_ate_individual + # Treatment effect
    0.1 * panel_data$HealthStatus + # Health status effect
    2 * panel_data$Employed + # Employment effect
    0.0001 * (panel_data$Income - 50000) + # Income effect
    1 * (panel_data$Education == "Bachelor") + 2 * (panel_data$Education == "Graduate") + # Education
    0.5 * (panel_data$Gender == "Female") + # Gender effect
    -0.05 * panel_data$Age + # Age effect
    panel_data$TimePeriod * 0.2 + # Time trend
    rnorm(n_obs, 0, 4) # Random error
  
  # Create some additional confounders as combinations/transformations
  panel_data$Age_Squared <- panel_data$Age^2
  panel_data$Income_Log <- log(panel_data$Income)
  panel_data$Health_Employment_Interaction <- panel_data$HealthStatus * panel_data$Employed
  
  # Create lagged variables (useful for dynamic models)
  panel_data <- panel_data[order(panel_data$PersonId, panel_data$Date), ]
  panel_data$Outcome_Lag1 <- ave(panel_data$Outcome, panel_data$PersonId, 
                                FUN = function(x) c(NA, x[-length(x)]))
  panel_data$HealthStatus_Lag1 <- ave(panel_data$HealthStatus, panel_data$PersonId,
                                     FUN = function(x) c(NA, x[-length(x)]))
  
  # Add some missing values to make it realistic (5% missing)
  missing_indices <- sample(1:n_obs, size = floor(0.05 * n_obs))
  panel_data$Income[missing_indices[1:floor(length(missing_indices)/3)]] <- NA
  panel_data$HealthStatus[missing_indices[(floor(length(missing_indices)/3)+1):(2*floor(length(missing_indices)/3))]] <- NA
  
  # Reorder columns for better presentation
  column_order <- c("PersonId", "Date", "TimePeriod", "Treatment", "Outcome", 
                   "Age", "Gender", "Education", "Income", "Income_Log", 
                   "HealthStatus", "Employed", "Region",
                   "Age_Squared", "Health_Employment_Interaction",
                   "Outcome_Lag1", "HealthStatus_Lag1",
                   "Age_Baseline", "Income_Baseline")
  
  panel_data <- panel_data[, column_order]
  
  # Add attributes with metadata
  attr(panel_data, "description") <- "Simulated panel dataset for causal inference analysis"
  attr(panel_data, "n_persons") <- n_persons
  attr(panel_data, "n_periods") <- n_periods
  attr(panel_data, "treatment_prob") <- treatment_prob
  attr(panel_data, "period_type") <- period_type
  attr(panel_data, "true_ate_mean") <- 5 # Base treatment effect
  
  # Convert Date to Date class if it isn't already
  panel_data$Date <- as.Date(panel_data$Date)
  
  return(panel_data)
}

#' Load Sample Data for CIToolbox
#'
#' Convenience function to load a pre-generated sample dataset.
#' This creates the same dataset each time (with fixed seed) for reproducible examples.
#'
#' @return A data.frame with sample panel data
#' @export
#' @examples
#' \dontrun{
#' # Load sample data
#' data <- load_sample_data()
#' head(data)
#' }
load_sample_data <- function() {
  return(generate_sample_data(n_persons = 1000, n_periods = 8, seed = 42))
}

#' Print method for sample data summary
#' @param data Sample data generated by generate_sample_data
#' @export
describe_sample_data <- function(data) {
  cat("CIToolbox Sample Panel Data\n")
  cat("===========================\n\n")
  
  cat(sprintf("Dimensions: %d observations, %d variables\n", nrow(data), ncol(data)))
  cat(sprintf("Panel structure: %d persons, %d time periods\n", 
              attr(data, "n_persons") %||% length(unique(data$PersonId)),
              attr(data, "n_periods") %||% length(unique(data$Date))))
  
  cat(sprintf("Date range: %s to %s\n", min(data$Date), max(data$Date)))
  cat(sprintf("Treatment rate: %.1f%%\n", mean(data$Treatment, na.rm = TRUE) * 100))
  
  cat("\nKey Variables:\n")
  cat("  PersonId: Individual identifier\n")
  cat("  Date: Time period identifier\n") 
  cat("  Treatment: Binary treatment indicator (0/1)\n")
  cat("  Outcome: Health improvement score (continuous)\n")
  cat("  Age, Gender, Education, Income: Demographic confounders\n")
  cat("  HealthStatus, Employed: Health and economic confounders\n")
  cat("  Region: Geographic confounder\n")
  
  cat("\nSuitable for:\n")
  cat("  - Linear DML analysis\n")
  cat("  - Causal Forest (heterogeneous effects)\n") 
  cat("  - Event study DiD (staggered treatment)\n")
  cat("  - Covariate balance assessment\n")
  cat("  - Exploratory data analysis\n")
}

# Helper function for null coalescing
`%||%` <- function(x, y) {
  if (is.null(x)) y else x
}
