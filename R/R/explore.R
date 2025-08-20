#' Descriptive and Exploratory Data Analysis
#'
#' Provides comprehensive descriptive statistics and exploratory analysis
#' for panel data used in causal inference studies.
#'
#' @param data A data.frame containing the panel data
#' @param variables Character vector of variable names to analyze (if NULL, uses all numeric variables)
#' @param group_vars Character vector of grouping variable names (optional)
#' @param return_type Character string specifying return type: "model", "summary", "plot", "diagnostics", "all"
#'
#' @return Object of class "citoolbox_explore" containing exploratory results based on return_type
#' @export
#' @examples
#' \dontrun{
#' # Basic exploration
#' explore_result <- explore_data(data)
#' 
#' # Explore specific variables by treatment group
#' explore_result <- explore_data(data, variables = c("outcome", "x1", "x2"), 
#'                               group_vars = "treatment")
#' }
explore_data <- function(data, variables = NULL, group_vars = NULL, return_type = "summary") {
  
  # Input validation
  if (!is.data.frame(data)) {
    stop("data must be a data.frame")
  }
  
  valid_return_types <- c("model", "summary", "plot", "diagnostics", "all")
  if (!return_type %in% valid_return_types) {
    stop("return_type must be one of: ", paste(valid_return_types, collapse = ", "))
  }
  
  # Select variables to analyze
  if (is.null(variables)) {
    # Use all numeric variables
    numeric_vars <- sapply(data, is.numeric)
    variables <- names(data)[numeric_vars]
  } else {
    # Check that specified variables exist
    if (!all(variables %in% names(data))) {
      missing_vars <- variables[!variables %in% names(data)]
      stop("Variables not found in data: ", paste(missing_vars, collapse = ", "))
    }
  }
  
  if (length(variables) == 0) {
    stop("No variables to analyze")
  }
  
  # Check group variables
  if (!is.null(group_vars)) {
    if (!all(group_vars %in% names(data))) {
      missing_vars <- group_vars[!group_vars %in% names(data)]
      stop("Group variables not found in data: ", paste(missing_vars, collapse = ", "))
    }
  }
  
  # Clean data
  analysis_vars <- c(variables, group_vars)
  clean_data <- data[, analysis_vars, drop = FALSE]
  
  # Summary statistics function
  compute_summary_stats <- function(x) {
    if (is.numeric(x)) {
      list(
        n = length(x[!is.na(x)]),
        mean = mean(x, na.rm = TRUE),
        median = median(x, na.rm = TRUE),
        sd = sd(x, na.rm = TRUE),
        min = min(x, na.rm = TRUE),
        max = max(x, na.rm = TRUE),
        q25 = quantile(x, 0.25, na.rm = TRUE),
        q75 = quantile(x, 0.75, na.rm = TRUE),
        missing = sum(is.na(x)),
        missing_pct = sum(is.na(x)) / length(x) * 100
      )
    } else {
      # For non-numeric variables
      tab <- table(x, useNA = "ifany")
      list(
        n = length(x[!is.na(x)]),
        unique_values = length(unique(x[!is.na(x)])),
        most_frequent = names(tab)[which.max(tab)],
        most_frequent_count = max(tab),
        missing = sum(is.na(x)),
        missing_pct = sum(is.na(x)) / length(x) * 100,
        value_counts = as.list(tab)
      )
    }
  }
  
  # Overall summary statistics
  overall_stats <- list()
  for (var in variables) {
    overall_stats[[var]] <- compute_summary_stats(clean_data[[var]])
  }
  
  # Group-wise statistics
  grouped_stats <- NULL
  if (!is.null(group_vars)) {
    grouped_stats <- list()
    
    # Create grouping combinations
    group_combinations <- unique(clean_data[, group_vars, drop = FALSE])
    group_combinations <- group_combinations[complete.cases(group_combinations), , drop = FALSE]
    
    for (i in seq_len(nrow(group_combinations))) {
      group_label <- paste(
        paste(names(group_combinations), group_combinations[i, ], sep = "="),
        collapse = ", "
      )
      
      # Filter data for this group
      mask <- rep(TRUE, nrow(clean_data))
      for (gvar in group_vars) {
        mask <- mask & (clean_data[[gvar]] == group_combinations[i, gvar] | 
                       (is.na(clean_data[[gvar]]) & is.na(group_combinations[i, gvar])))
      }
      
      group_data <- clean_data[mask, , drop = FALSE]
      
      if (nrow(group_data) > 0) {
        grouped_stats[[group_label]] <- list()
        for (var in variables) {
          grouped_stats[[group_label]][[var]] <- compute_summary_stats(group_data[[var]])
        }
      }
    }
  }
  
  # Correlation matrix (for numeric variables only)
  numeric_vars <- variables[sapply(clean_data[variables], is.numeric)]
  correlation_matrix <- NULL
  if (length(numeric_vars) > 1) {
    correlation_matrix <- cor(clean_data[, numeric_vars, drop = FALSE], use = "complete.obs")
  }
  
  # Missing data analysis
  missing_summary <- data.frame(
    Variable = variables,
    Missing_Count = sapply(variables, function(v) sum(is.na(clean_data[[v]]))),
    Missing_Percent = sapply(variables, function(v) sum(is.na(clean_data[[v]])) / nrow(clean_data) * 100),
    stringsAsFactors = FALSE
  )
  
  # Data types summary
  data_types <- data.frame(
    Variable = variables,
    Type = sapply(variables, function(v) class(clean_data[[v]])[1]),
    Unique_Values = sapply(variables, function(v) length(unique(clean_data[[v]], na.rm = TRUE))),
    stringsAsFactors = FALSE
  )
  
  # Create results object
  results <- list(
    overall_stats = overall_stats,
    grouped_stats = grouped_stats,
    correlation_matrix = correlation_matrix,
    missing_summary = missing_summary,
    data_types = data_types,
    sample_info = list(
      n_obs = nrow(data),
      n_complete = nrow(clean_data[complete.cases(clean_data), ]),
      n_variables = length(variables),
      n_numeric = length(numeric_vars),
      n_categorical = length(variables) - length(numeric_vars)
    ),
    data_info = list(
      variables = variables,
      group_vars = group_vars,
      numeric_vars = numeric_vars
    )
  )
  
  class(results) <- "citoolbox_explore"
  
  # Return based on return_type
  switch(return_type,
    "model" = list(
      summary_stats = overall_stats,
      correlation_matrix = correlation_matrix
    ),
    "summary" = {
      # Create summary tables for easy viewing
      if (length(numeric_vars) > 0) {
        numeric_summary <- do.call(rbind, lapply(numeric_vars, function(v) {
          stats <- overall_stats[[v]]
          data.frame(
            Variable = v,
            N = stats$n,
            Mean = stats$mean,
            Median = stats$median,
            SD = stats$sd,
            Min = stats$min,
            Max = stats$max,
            Missing = stats$missing,
            Missing_Pct = stats$missing_pct
          )
        }))
      } else {
        numeric_summary <- NULL
      }
      
      summary_obj <- list(
        numeric_summary = numeric_summary,
        missing_summary = missing_summary,
        data_types = data_types,
        correlation_matrix = correlation_matrix,
        sample_info = results$sample_info
      )
      class(summary_obj) <- "citoolbox_explore_summary"
      summary_obj
    },
    "plot" = {
      # Return plot data - would create actual plots in full implementation
      list(
        histogram_data = clean_data[, numeric_vars, drop = FALSE],
        correlation_data = correlation_matrix,
        missing_data = missing_summary,
        group_data = if (!is.null(group_vars)) clean_data[, c(variables, group_vars), drop = FALSE] else NULL
      )
    },
    "diagnostics" = {
      # Identify potential issues
      high_missing_vars <- missing_summary$Variable[missing_summary$Missing_Percent > 20]
      low_variance_vars <- numeric_vars[sapply(numeric_vars, function(v) {
        var_val <- var(clean_data[[v]], na.rm = TRUE)
        !is.na(var_val) && var_val < 1e-10
      })]
      
      # High correlation pairs
      high_corr_pairs <- NULL
      if (!is.null(correlation_matrix) && nrow(correlation_matrix) > 1) {
        corr_mat <- correlation_matrix
        corr_mat[upper.tri(corr_mat, diag = TRUE)] <- NA
        high_corr_idx <- which(abs(corr_mat) > 0.8, arr.ind = TRUE)
        
        if (nrow(high_corr_idx) > 0) {
          high_corr_pairs <- data.frame(
            Var1 = rownames(corr_mat)[high_corr_idx[, 1]],
            Var2 = colnames(corr_mat)[high_corr_idx[, 2]],
            Correlation = corr_mat[high_corr_idx],
            stringsAsFactors = FALSE
          )
        }
      }
      
      list(
        data_quality_flags = list(
          high_missing_variables = high_missing_vars,
          low_variance_variables = low_variance_vars,
          high_correlation_pairs = high_corr_pairs
        ),
        recommendations = list(
          missing_data = if (length(high_missing_vars) > 0) {
            "Consider imputation or exclusion for high missing variables"
          } else "No major missing data issues",
          multicollinearity = if (!is.null(high_corr_pairs) && nrow(high_corr_pairs) > 0) {
            "High correlation detected between some variables"
          } else "No major multicollinearity issues"
        )
      )
    },
    "all" = results
  )
}

#' Print method for citoolbox_explore objects
#' @param x A citoolbox_explore object
#' @param ... Additional arguments
#' @export
print.citoolbox_explore <- function(x, ...) {
  cat("Exploratory Data Analysis\n")
  cat("=========================\n\n")
  
  cat("Sample Information:\n")
  cat(sprintf("  Observations: %d\n", x$sample_info$n_obs))
  cat(sprintf("  Complete cases: %d\n", x$sample_info$n_complete))
  cat(sprintf("  Variables analyzed: %d\n", x$sample_info$n_variables))
  cat(sprintf("  Numeric variables: %d\n", x$sample_info$n_numeric))
  cat(sprintf("  Categorical variables: %d\n", x$sample_info$n_categorical))
  
  cat("\nMissing Data Summary:\n")
  print(x$missing_summary)
  
  if (!is.null(x$correlation_matrix)) {
    cat("\nCorrelation Matrix:\n")
    print(round(x$correlation_matrix, 3))
  }
  
  if (!is.null(x$grouped_stats)) {
    cat(sprintf("\nGrouped analysis available for %d groups\n", length(x$grouped_stats)))
  }
}

#' Summary method for citoolbox_explore objects
#' @param object A citoolbox_explore object
#' @param ... Additional arguments
#' @export
summary.citoolbox_explore <- function(object, ...) {
  cat("Exploratory Data Analysis Summary\n")
  cat("================================\n\n")
  print(object)
  
  cat("\nDetailed Statistics:\n")
  for (var in names(object$overall_stats)) {
    cat(sprintf("\n%s:\n", var))
    stats <- object$overall_stats[[var]]
    if (is.numeric(object$overall_stats[[var]]$mean)) {
      cat(sprintf("  Mean: %.3f, SD: %.3f\n", stats$mean, stats$sd))
      cat(sprintf("  Range: [%.3f, %.3f]\n", stats$min, stats$max))
      cat(sprintf("  Missing: %d (%.1f%%)\n", stats$missing, stats$missing_pct))
    } else {
      cat(sprintf("  Unique values: %d\n", stats$unique_values))
      cat(sprintf("  Most frequent: %s (%d)\n", stats$most_frequent, stats$most_frequent_count))
      cat(sprintf("  Missing: %d (%.1f%%)\n", stats$missing, stats$missing_pct))
    }
  }
}
