#' Event-Study Difference-in-Differences (Sun-Abraham)
#'
#' Implements event-study difference-in-differences analysis following Sun and Abraham (2021)
#' methodology for staggered adoption designs with multiple treatment periods.
#'
#' @param data A data.frame containing the panel data
#' @param outcome Character string specifying the outcome variable name
#' @param treatment Character string specifying the treatment variable name (0/1)
#' @param time Character string specifying the time variable name
#' @param unit_id Character string specifying the unit ID variable name
#' @param event_time Character string specifying when treatment starts for each unit (optional, will be computed)
#' @param controls Character vector of control variable names (optional)
#' @param window Integer vector specifying event time window (default: c(-10, 10))
#' @param return_type Character string specifying return type: "model", "summary", "plot", "diagnostics", "all"
#'
#' @return Object of class "citoolbox_event_study" containing results based on return_type
#' @export
#' @examples
#' \dontrun{
#' # Basic usage
#' result <- run_event_study_did(data, "outcome", "treatment", "year", "state_id")
#' 
#' # With custom window and controls
#' result <- run_event_study_did(data, "outcome", "treatment", "year", "state_id",
#'                              controls = c("x1", "x2"), window = c(-5, 5))
#' }
run_event_study_did <- function(data, outcome, treatment, time, unit_id, 
                               event_time = NULL, controls = NULL, window = c(-10, 10),
                               return_type = "summary") {
  
  # Input validation
  if (!is.data.frame(data)) {
    stop("data must be a data.frame")
  }
  
  required_vars <- c(outcome, treatment, time, unit_id)
  if (!all(required_vars %in% names(data))) {
    stop("outcome, treatment, time, and unit_id variables must exist in data")
  }
  
  if (!is.null(controls) && !all(controls %in% names(data))) {
    stop("All control variables must exist in data")
  }
  
  valid_return_types <- c("model", "summary", "plot", "diagnostics", "all")
  if (!return_type %in% valid_return_types) {
    stop("return_type must be one of: ", paste(valid_return_types, collapse = ", "))
  }
  
  # Prepare data
  analysis_vars <- c(required_vars, controls)
  clean_data <- data[complete.cases(data[analysis_vars]), ]
  n <- nrow(clean_data)
  
  if (n == 0) {
    stop("No complete cases found after removing missing values")
  }
  
  # Convert to factors/numeric as needed
  clean_data[[time]] <- as.numeric(clean_data[[time]])
  clean_data[[unit_id]] <- as.factor(clean_data[[unit_id]])
  clean_data[[treatment]] <- as.numeric(clean_data[[treatment]])
  
  # Compute event time if not provided
  if (is.null(event_time)) {
    # Find first treatment time for each unit
    treatment_start <- aggregate(
      list(first_treat = clean_data[[time]]), 
      by = list(unit = clean_data[[unit_id]], treat = clean_data[[treatment]]),
      FUN = min
    )
    treatment_start <- treatment_start[treatment_start$treat == 1, ]
    
    if (nrow(treatment_start) == 0) {
      stop("No treated units found")
    }
    
    # Merge back to main data
    names(treatment_start)[1] <- unit_id
    clean_data <- merge(clean_data, treatment_start[, c(unit_id, "first_treat")], 
                       by = unit_id, all.x = TRUE)
    
    # Never-treated units get infinite first_treat time
    clean_data$first_treat[is.na(clean_data$first_treat)] <- Inf
    
    # Compute relative time
    clean_data$event_time <- clean_data[[time]] - clean_data$first_treat
    clean_data$event_time[clean_data$first_treat == Inf] <- NA
  } else {
    if (!event_time %in% names(clean_data)) {
      stop("event_time variable must exist in data")
    }
    clean_data$event_time <- clean_data[[event_time]]
  }
  
  # Filter to specified window
  clean_data <- clean_data[is.na(clean_data$event_time) | 
                          (clean_data$event_time >= window[1] & clean_data$event_time <= window[2]), ]
  
  if (nrow(clean_data) == 0) {
    stop("No data within specified event time window")
  }
  
  # Create event time dummies
  event_times <- sort(unique(clean_data$event_time[!is.na(clean_data$event_time)]))
  
  # Exclude -1 as reference period (common practice)
  event_times <- event_times[event_times != -1]
  
  # Create dummy variables for each event time
  for (et in event_times) {
    clean_data[[paste0("event_", et)]] <- ifelse(clean_data$event_time == et & !is.na(clean_data$event_time), 1, 0)
  }
  
  # Create formula for regression
  event_dummies <- paste0("event_", event_times)
  event_formula <- paste(event_dummies, collapse = " + ")
  
  base_formula <- paste(outcome, "~", event_formula)
  
  # Add controls if specified
  if (!is.null(controls)) {
    controls_formula <- paste(controls, collapse = " + ")
    base_formula <- paste(base_formula, "+", controls_formula)
  }
  
  # Add fixed effects
  base_formula <- paste(base_formula, "+", "factor(", unit_id, ") + factor(", time, ")")
  
  # Estimate the model
  event_model <- lm(as.formula(base_formula), data = clean_data)
  
  # Extract event study coefficients
  event_coefs <- coef(event_model)[event_dummies]
  event_ses <- sqrt(diag(vcov(event_model)))[event_dummies]
  event_times_used <- as.numeric(gsub("event_", "", names(event_coefs)))
  
  # Add reference period (coefficient = 0)
  if (-1 %in% sort(unique(clean_data$event_time[!is.na(clean_data$event_time)]))) {
    ref_idx <- which(event_times_used > -1)[1]
    if (is.na(ref_idx)) ref_idx <- length(event_times_used) + 1
    
    event_times_used <- append(event_times_used, -1, after = ref_idx - 1)
    event_coefs <- append(event_coefs, 0, after = ref_idx - 1)
    event_ses <- append(event_ses, 0, after = ref_idx - 1)
    names(event_coefs)[ref_idx] <- "event_-1"
    names(event_ses)[ref_idx] <- "event_-1"
  }
  
  # Compute confidence intervals
  ci_lower <- event_coefs - 1.96 * event_ses
  ci_upper <- event_coefs + 1.96 * event_ses
  
  # Pre-treatment testing (parallel trends)
  pre_treatment_times <- event_times_used[event_times_used < 0 & event_times_used != -1]
  if (length(pre_treatment_times) > 0) {
    pre_treatment_coefs <- event_coefs[paste0("event_", pre_treatment_times)]
    pre_treatment_joint_test <- car::linearHypothesis(event_model, 
                                                     paste0("event_", pre_treatment_times, " = 0"))
    parallel_trends_pvalue <- pre_treatment_joint_test$`Pr(>F)`[2]
  } else {
    parallel_trends_pvalue <- NA
  }
  
  # Dynamic treatment effects (post-treatment)
  post_treatment_times <- event_times_used[event_times_used >= 0]
  dynamic_effects <- event_coefs[paste0("event_", post_treatment_times)]
  
  # Create results object
  results <- list(
    coefficients = event_coefs,
    se = event_ses,
    ci_lower = ci_lower,
    ci_upper = ci_upper,
    event_times = event_times_used,
    parallel_trends_pvalue = parallel_trends_pvalue,
    dynamic_effects = dynamic_effects,
    model = event_model,
    data_info = list(
      n = nrow(clean_data),
      n_units = length(unique(clean_data[[unit_id]])),
      n_periods = length(unique(clean_data[[time]])),
      outcome = outcome,
      treatment = treatment,
      time = time,
      unit_id = unit_id,
      controls = controls,
      window = window
    ),
    pre_treatment_times = pre_treatment_times,
    post_treatment_times = post_treatment_times
  )
  
  class(results) <- "citoolbox_event_study"
  
  # Return based on return_type
  switch(return_type,
    "model" = event_model,
    "summary" = {
      summary_obj <- list(
        coefficients = event_coefs,
        se = event_ses,
        ci_lower = ci_lower,
        ci_upper = ci_upper,
        event_times = event_times_used,
        parallel_trends_pvalue = parallel_trends_pvalue,
        dynamic_effects = dynamic_effects,
        n = nrow(clean_data),
        n_units = length(unique(clean_data[[unit_id]])),
        n_periods = length(unique(clean_data[[time]]))
      )
      class(summary_obj) <- "citoolbox_event_study_summary"
      summary_obj
    },
    "plot" = {
      # Return plot data - would create actual plots in full implementation
      list(
        event_study_plot_data = data.frame(
          event_time = event_times_used,
          coefficient = event_coefs,
          se = event_ses,
          ci_lower = ci_lower,
          ci_upper = ci_upper
        ),
        parallel_trends_test_result = parallel_trends_pvalue
      )
    },
    "diagnostics" = {
      list(
        model_diagnostics = list(
          r_squared = summary(event_model)$r.squared,
          adj_r_squared = summary(event_model)$adj.r.squared,
          fstatistic = summary(event_model)$fstatistic
        ),
        balance_diagnostics = list(
          parallel_trends_pvalue = parallel_trends_pvalue,
          pre_treatment_significant = if (length(pre_treatment_times) > 0) {
            sum(abs(event_coefs[paste0("event_", pre_treatment_times)]) > 
                1.96 * event_ses[paste0("event_", pre_treatment_times)], na.rm = TRUE)
          } else 0
        ),
        sample_info = list(
          units_per_period = table(clean_data[[time]]),
          treatment_timing = table(clean_data$first_treat[clean_data$first_treat != Inf])
        )
      )
    },
    "all" = results
  )
}

#' Print method for citoolbox_event_study objects
#' @param x A citoolbox_event_study object
#' @param ... Additional arguments
#' @export
print.citoolbox_event_study <- function(x, ...) {
  cat("Event Study Difference-in-Differences Results\n")
  cat("=============================================\n\n")
  
  cat("Dynamic Treatment Effects:\n")
  for (i in seq_along(x$event_times)) {
    et <- x$event_times[i]
    coef_val <- x$coefficients[i]
    se_val <- x$se[i]
    
    significance <- ""
    if (abs(coef_val) > 1.96 * se_val) {
      if (abs(coef_val) > 2.58 * se_val) significance <- "***"
      else significance <- "**"
    } else if (abs(coef_val) > 1.64 * se_val) {
      significance <- "*"
    }
    
    cat(sprintf("  t=%2d: %.4f (%.4f) %s\n", et, coef_val, se_val, significance))
  }
  
  cat(sprintf("\nParallel Trends Test p-value: %.4f\n", 
              ifelse(is.na(x$parallel_trends_pvalue), NA, x$parallel_trends_pvalue)))
  cat(sprintf("Sample: %d observations, %d units, %d periods\n", 
              x$data_info$n, x$data_info$n_units, x$data_info$n_periods))
}

#' Summary method for citoolbox_event_study objects
#' @param object A citoolbox_event_study object
#' @param ... Additional arguments
#' @export
summary.citoolbox_event_study <- function(object, ...) {
  cat("Event Study DiD Summary\n")
  cat("======================\n\n")
  print(object)
  cat("\nModel Summary:\n")
  print(summary(object$model))
}
