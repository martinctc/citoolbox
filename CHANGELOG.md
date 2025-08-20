# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added
- Initial project structure with R and Python packages
- Core causal inference functions:
  - `run_linear_dml()` - Linear Double Machine Learning
  - `run_causal_forest()` - Causal Forest for heterogeneous effects
  - `run_event_study_did()` - Event Study Difference-in-Differences
  - `check_covariate_balance()` - Covariate balance assessment
  - `explore_data()` - Comprehensive data exploration
- Sample data generation functionality:
  - `generate_sample_data()` - Create realistic panel datasets
  - `load_sample_data()` - Load pre-generated sample data
  - `describe_sample_data()` - Describe sample data structure
- Comprehensive documentation:
  - R vignette with complete walkthrough
  - Python Jupyter notebook tutorial
  - Sphinx documentation setup
  - API documentation for both languages
- Testing framework for both R and Python
- CI/CD pipeline with GitHub Actions
- Contributing guidelines and issue templates

### Changed
- N/A (initial release)

### Deprecated
- N/A (initial release)

### Removed
- N/A (initial release)

### Fixed
- N/A (initial release)

### Security
- N/A (initial release)

## [0.1.0] - 2025-08-20

### Added
- Initial release of CIToolbox
- Basic project structure
- Core functionality for causal inference with panel data
- Documentation and examples
- Sample data generation capabilities
- Cross-language support (R and Python)
