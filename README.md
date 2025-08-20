# CIToolbox: Causal Inference Toolbox

[![R Package](https://img.shields.io/badge/R-Package-blue)](./R/)
[![Python Package](https://img.shields.io/badge/Python-Package-blue)](./python/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

A comprehensive toolbox for conducting causal inference analysis on panel/longitudinal datasets, providing both R and Python APIs.

## Overview

CIToolbox is designed to facilitate causal inference analysis on panel and longitudinal data structures. The package provides implementations of popular causal inference methods with a focus on:

- **Panel Data Analysis**: Tools optimized for longitudinal/panel data structures
- **Causal Inference Methods**: Difference-in-differences, synthetic control, and other established methods
- **Cross-Language Support**: Consistent APIs in both R and Python
- **Reproducible Research**: Standardized workflows and documentation

## Features

- 🔬 **Causal Inference Methods**: Implementation of state-of-the-art causal inference techniques
- 📊 **Panel Data Focus**: Specialized tools for longitudinal and panel data analysis
- 🔄 **Cross-Platform**: Consistent functionality across R and Python
- 📚 **Comprehensive Documentation**: Detailed guides and examples
- 🧪 **Well-Tested**: Extensive test suites ensuring reliability

## Installation

### R Package

```r
# Install from source (development version)
devtools::install_github("martinctc/citoolbox", subdir = "R")
```

### Python Package

```bash
# Install from source (development version)
pip install -e ./python

# Or install from PyPI (when available)
pip install citoolbox
```

## Quick Start

### R Example

```r
library(citoolbox)

# Load sample data
data <- load_sample_data()

# Or generate custom sample data
data <- generate_sample_data(n_persons = 1000, n_periods = 8, 
                           treatment_prob = 0.3, period_type = "quarterly")

# Example usage will be added as functions are implemented
# Load your panel data
# data <- read.csv("your_panel_data.csv")

# Run difference-in-differences analysis
# result <- did_analysis(data, ...)
```

### Python Example

```python
import citoolbox as ci

# Load sample data
data = ci.load_sample_data()

# Or generate custom sample data  
data = ci.generate_sample_data(n_persons=1000, n_periods=8, 
                              treatment_prob=0.3, period_type="quarterly")

# Describe the sample data
ci.describe_sample_data(data)
```

## Repository Structure

```
/citoolbox/
│
├── /R/                 # R package
│    ├── DESCRIPTION
│    ├── NAMESPACE
│    ├── R/             # R source code
│    ├── man/           # R documentation
│    └── tests/         # R tests
│
├── /python/            # Python package
│    ├── setup.py
│    ├── pyproject.toml
│    ├── citoolbox/     # Python source code
│    └── tests/         # Python tests
│
├── /docs/              # Shared documentation  
├── /examples/          # Cross-language usage examples
├── README.md
├── LICENSE
└── .gitignore
```

## Documentation

### R Package
- **Vignette**: Comprehensive walkthrough in `R/vignettes/citoolbox-walkthrough.Rmd`
- **Help pages**: Use `?function_name` for detailed documentation
- **Examples**: See `examples/sample_data_usage.md`

### Python Package  
- **Jupyter Notebook**: Interactive walkthrough in `python/notebooks/citoolbox_walkthrough.ipynb`
- **Sphinx Documentation**: Professional docs setup guide in `python/docs/sphinx_setup_guide.md`
- **API Documentation**: Auto-generated from docstrings

## Functions (Planned)

The initial set of functions will be based on the specifications in `function-summary.csv`. Key areas include:

- **Difference-in-Differences**: Standard and advanced DiD implementations
- **Synthetic Control**: Synthetic control method variations  
- **Panel Data Utilities**: Data preparation and validation tools
- **Visualization**: Plotting and diagnostic tools
- **Statistical Tests**: Pre-treatment testing and robustness checks

## Contributing

We welcome contributions! Please see our [Contributing Guidelines](CONTRIBUTING.md) for more information.

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests for new functionality  
5. Submit a pull request

## Issues and Support

- **Bug Reports**: [Open an issue](https://github.com/martinctc/citoolbox/issues/new?template=bug_report.md)
- **Feature Requests**: [Request a feature](https://github.com/martinctc/citoolbox/issues/new?template=feature_request.md)
- **Questions**: [Start a discussion](https://github.com/martinctc/citoolbox/discussions)

## Development

### R Development

```r
# Install development dependencies
install.packages(c("devtools", "testthat", "roxygen2"))

# Load and test the package
devtools::load_all("R/")
devtools::test("R/")
devtools::document("R/")
```

### Python Development

```bash
# Install development dependencies
pip install -e ".[dev]"

# Run tests
pytest python/tests/

# Format code
black python/citoolbox/
```

## Documentation

- [R Package Documentation](./R/man/)
- [Python Package Documentation](./docs/)
- [Examples and Tutorials](./examples/)

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Citation

If you use CIToolbox in your research, please cite:

```
Chan, M. (2025). CIToolbox: Causal Inference Toolbox for Panel/Longitudinal Data Analysis. 
R package/Python package version 0.1.0. https://github.com/martinctc/citoolbox
```

## Acknowledgments

- Built with love for the causal inference community
- Inspired by best practices from R and Python ecosystems
- Thanks to all contributors and users

## Citation

If you use this package in your research, please cite:

```bibtex
@software{citoolbox,
  title={CIToolbox: Causal Inference Toolbox for Panel Data},
  author={Your Name},
  year={2025},
  url={https://github.com/yourusername/citoolbox}
}
```

## Support

- 📧 Email: [your.email@example.com](mailto:your.email@example.com)
- 🐛 Issues: [GitHub Issues](https://github.com/yourusername/citoolbox/issues)
- 💬 Discussions: [GitHub Discussions](https://github.com/yourusername/citoolbox/discussions)
