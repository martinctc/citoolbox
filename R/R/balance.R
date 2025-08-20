#' Covariate Balance Assessment
#'
#' Assesses covariate balance between treatment and control groups using
#' standardized mean differences and other balance diagnostics.
#'
#' @param data A data.frame containing the panel data
#' @param treatment Character string specifying the treatment variable name
#' @param confounders Character vector of confounder variable names to check balance for
#' @param return_type Character string specifying return type: "model", "summary", "plot", "diagnostics", "all"
#'
#' @return Object of class "citoolbox_balance" containing balance diagnostics based on return_type
#' @export
#' @examples
#' \dontrun{
#' # Basic usage
#' balance_check <- check_covariate_balance(data, "treatment", c("age", "income", "education"))
#' 
#' # Return balance plots
#' plots <- check_covariate_balance(data, "treatment", c("age", "income"), return_type = "plot")
#' }
check_covariate_balance <- function(data, treatment, confounders, return_type = "summary") {
  
  # Input validation
  if (!is.data.frame(data)) {
    stop("data must be a data.frame")
  }
  
  if (!treatment %in% names(data)) {
    stop("treatment variable must exist in data")
  }
  
  if (!all(confounders %in% names(data))) {
    stop("All confounder variables must exist in data")
  }
  
  valid_return_types <- c("model", "summary", "plot", "diagnostics", "all")
  if (!return_type %in% valid_return_types) {
    stop("return_type must be one of: ", paste(valid_return_types, collapse = ", "))
  }
  
  # Prepare data
  analysis_vars <- c(treatment, confounders)
  clean_data <- data[complete.cases(data[analysis_vars]), ]
  n <- nrow(clean_data)
  
  if (n == 0) {
    stop("No complete cases found after removing missing values")
  }
  
  # Extract treatment variable
  W <- clean_data[[treatment]]
  unique_treatments <- unique(W)
  
  if (length(unique_treatments) != 2) {
    stop("Treatment variable must have exactly 2 values")
  }
  
  # Assume binary treatment (0/1)
  treated_group <- max(unique_treatments)
  control_group <- min(unique_treatments)
  
  treated_idx <- W == treated_group
  control_idx <- W == control_group
  
  n_treated <- sum(treated_idx)
  n_control <- sum(control_idx)
  
  if (n_treated == 0 || n_control == 0) {
    stop("Need observations in both treatment and control groups")
  }
  
  # Calculate balance statistics for each confounder
  balance_results <- data.frame(
    Variable = confounders,
    Mean_Treated = numeric(length(confounders)),
    Mean_Control = numeric(length(confounders)),
    Diff = numeric(length(confounders)),
    SMD = numeric(length(confounders)),
    Var_Ratio = numeric(length(confounders)),
    KS_Statistic = numeric(length(confounders)),
    KS_PValue = numeric(length(confounders)),
    stringsAsFactors = FALSE
  )
  
  for (i in seq_along(confounders)) {
    var_name <- confounders[i]
    x_treated <- clean_data[treated_idx, var_name]
    x_control <- clean_data[control_idx, var_name]
    
    # Remove missing values for this variable
    x_treated <- x_treated[!is.na(x_treated)]
    x_control <- x_control[!is.na(x_control)]
    
    if (length(x_treated) == 0 || length(x_control) == 0) {
      next
    }
    
    # Means
    mean_treated <- mean(x_treated)
    mean_control <- mean(x_control)
    diff <- mean_treated - mean_control
    
    # Standardized Mean Difference
    pooled_sd <- sqrt(((length(x_treated) - 1) * var(x_treated) + 
                      (length(x_control) - 1) * var(x_control)) / 
                      (length(x_treated) + length(x_control) - 2))
    
    smd <- if (pooled_sd > 0) diff / pooled_sd else 0
    
    # Variance ratio
    var_treated <- var(x_treated)
    var_control <- var(x_control)
    var_ratio <- if (var_control > 0) var_treated / var_control else NA
    
    # Kolmogorov-Smirnov test
    if (is.numeric(x_treated) && is.numeric(x_control)) {
      ks_test <- ks.test(x_treated, x_control)
      ks_stat <- ks_test$statistic
      ks_pval <- ks_test$p.value
    } else {
      ks_stat <- NA
      ks_pval <- NA
    }
    
    # Fill results
    balance_results[i, "Mean_Treated"] <- mean_treated
    balance_results[i, "Mean_Control"] <- mean_control
    balance_results[i, "Diff"] <- diff
    balance_results[i, "SMD"] <- smd
    balance_results[i, "Var_Ratio"] <- var_ratio
    balance_results[i, "KS_Statistic"] <- ks_stat
    balance_results[i, "KS_PValue"] <- ks_pval
  }
  
  # Overall balance assessment
  avg_abs_smd <- mean(abs(balance_results$SMD), na.rm = TRUE)
  max_abs_smd <- max(abs(balance_results$SMD), na.rm = TRUE)
  
  # Count variables with large imbalances
  large_imbalance_count <- sum(abs(balance_results$SMD) > 0.1, na.rm = TRUE)
  severe_imbalance_count <- sum(abs(balance_results$SMD) > 0.25, na.rm = TRUE)
  
  # Overall assessment
  balance_quality <- if (max_abs_smd <= 0.1) {
    "Good"
  } else if (max_abs_smd <= 0.25) {
    "Acceptable"
  } else {
    "Poor"
  }
  
  # Create results object
  results <- list(
    balance_table = balance_results,
    summary_stats = list(
      avg_abs_smd = avg_abs_smd,
      max_abs_smd = max_abs_smd,
      large_imbalance_count = large_imbalance_count,
      severe_imbalance_count = severe_imbalance_count,
      balance_quality = balance_quality
    ),
    sample_sizes = list(
      n_treated = n_treated,
      n_control = n_control,
      n_total = n
    ),
    data_info = list(
      treatment = treatment,
      confounders = confounders,
      treated_group = treated_group,
      control_group = control_group
    )
  )
  
  class(results) <- "citoolbox_balance"
  
  # Return based on return_type
  switch(return_type,
    "model" = balance_results,  # Return the balance table as "model"
    "summary" = {
      summary_obj <- list(
        balance_table = balance_results,
        avg_abs_smd = avg_abs_smd,
        max_abs_smd = max_abs_smd,
        balance_quality = balance_quality,
        n_treated = n_treated,
        n_control = n_control
      )
      class(summary_obj) <- "citoolbox_balance_summary"
      summary_obj
    },
    "plot" = {
      # Return plot data - would create actual plots in full implementation
      list(
        smd_plot_data = data.frame(
          Variable = balance_results$Variable,
          SMD = balance_results$SMD
        ),
        distribution_plot_data = clean_data[, c(treatment, confounders)]
      )
    },
    "diagnostics" = {
      list(
        balance_flags = list(
          variables_with_large_imbalance = balance_results$Variable[abs(balance_results$SMD) > 0.1],
          variables_with_severe_imbalance = balance_results$Variable[abs(balance_results$SMD) > 0.25],
          variables_with_high_ks = balance_results$Variable[balance_results$KS_PValue < 0.05 & !is.na(balance_results$KS_PValue)]
        ),
        recommendations = if (balance_quality == "Poor") {
          "Consider additional confounders, propensity score methods, or matching"
        } else if (balance_quality == "Acceptable") {
          "Balance is acceptable but monitor variables with high SMD"
        } else {
          "Good balance achieved"
        }
      )
    },
    "all" = results
  )
}

#' Print method for citoolbox_balance objects
#' @param x A citoolbox_balance object
#' @param ... Additional arguments
#' @export
print.citoolbox_balance <- function(x, ...) {
  cat("Covariate Balance Assessment\n")
  cat("===========================\n\n")
  
  cat("Sample Sizes:\n")
  cat(sprintf("  Treated: %d\n", x$sample_sizes$n_treated))
  cat(sprintf("  Control: %d\n", x$sample_sizes$n_control))
  cat(sprintf("  Total: %d\n", x$sample_sizes$n_total))
  
  cat("\nBalance Summary:\n")
  cat(sprintf("  Average |SMD|: %.3f\n", x$summary_stats$avg_abs_smd))
  cat(sprintf("  Maximum |SMD|: %.3f\n", x$summary_stats$max_abs_smd))
  cat(sprintf("  Balance Quality: %s\n", x$summary_stats$balance_quality))
  
  cat(sprintf("\nVariables with |SMD| > 0.1: %d\n", x$summary_stats$large_imbalance_count))
  cat(sprintf("Variables with |SMD| > 0.25: %d\n", x$summary_stats$severe_imbalance_count))
  
  cat("\nBalance Table:\n")
  print(x$balance_table, digits = 3)
}

#' Summary method for citoolbox_balance objects
#' @param object A citoolbox_balance object
#' @param ... Additional arguments
#' @export
summary.citoolbox_balance <- function(object, ...) {
  cat("Covariate Balance Summary\n")
  cat("========================\n\n")
  print(object)
}
