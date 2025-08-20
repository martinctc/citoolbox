# Contributing to CIToolbox

Thank you for your interest in contributing to CIToolbox! This document provides guidelines for contributing to the project.

## Development Setup

### Python Development

1. **Clone the repository**:
   ```bash
   git clone https://github.com/martinctc/citoolbox.git
   cd citoolbox
   ```

2. **Set up Python environment**:
   ```bash
   # Create virtual environment
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   
   # Install in development mode
   pip install -e ./python[dev]
   ```

3. **Run tests**:
   ```bash
   cd python
   pytest tests/
   ```

### R Development

1. **Install R dependencies**:
   ```r
   install.packages(c("devtools", "testthat", "knitr", "rmarkdown"))
   devtools::install_deps("./R", dependencies = TRUE)
   ```

2. **Check package**:
   ```r
   devtools::check("./R")
   ```

3. **Run tests**:
   ```r
   devtools::test("./R")
   ```

## Contributing Workflow

1. **Fork the repository** on GitHub
2. **Create a feature branch**:
   ```bash
   git checkout -b feature/your-feature-name
   ```
3. **Make your changes** and add tests
4. **Run the test suite** to ensure everything works
5. **Commit your changes**:
   ```bash
   git commit -m "Add your feature description"
   ```
6. **Push to your fork**:
   ```bash
   git push origin feature/your-feature-name
   ```
7. **Submit a pull request** on GitHub

## Code Standards

### Python

- **Formatting**: Use `black` for code formatting
- **Linting**: Code should pass `flake8` checks
- **Type hints**: Use type hints where appropriate
- **Docstrings**: Follow NumPy docstring conventions
- **Testing**: Write tests for all new functionality

```bash
# Format code
black citoolbox/

# Check linting
flake8 citoolbox/

# Run tests
pytest tests/ --cov=citoolbox
```

### R

- **Style**: Follow the [Tidyverse Style Guide](https://style.tidyverse.org/)
- **Documentation**: Use `roxygen2` for function documentation
- **Testing**: Write tests using `testthat`
- **Vignettes**: Update vignettes if adding new functionality

```r
# Check package
devtools::check("./R")

# Generate documentation
devtools::document("./R")

# Run tests
devtools::test("./R")
```

## Types of Contributions

### Bug Reports

When filing a bug report, please include:
- **Operating system** and version
- **R/Python version**
- **Package version**
- **Minimal reproducible example**
- **Expected vs. actual behavior**

### Feature Requests

For feature requests, please describe:
- **Use case** and motivation
- **Proposed implementation** (if you have ideas)
- **Potential alternatives** you've considered

### Code Contributions

We welcome contributions including:
- **Bug fixes**
- **New causal inference methods**
- **Performance improvements**
- **Documentation improvements**
- **Test coverage improvements**

## Documentation

### Python Documentation

- **Docstrings**: All functions should have comprehensive docstrings
- **Notebooks**: Update example notebooks when adding features
- **Sphinx**: Documentation is built with Sphinx

### R Documentation

- **roxygen2**: Use roxygen2 comments for function documentation
- **Vignettes**: Update vignettes for new functionality
- **Examples**: Include examples in function documentation

## Testing

### Python Testing

- **pytest**: Use pytest for all tests
- **Coverage**: Maintain high test coverage
- **Integration tests**: Test function integration
- **Sample data**: Use the built-in sample data for tests

### R Testing

- **testthat**: Use testthat framework
- **Examples**: Ensure all examples run successfully
- **Vignettes**: Ensure vignettes knit successfully

## Release Process

1. **Version bump**: Update version numbers in all relevant files
2. **Changelog**: Update CHANGELOG.md with changes
3. **Tests**: Ensure all tests pass
4. **Documentation**: Update documentation
5. **Tag release**: Create git tag and GitHub release

## Questions?

- **Issues**: Open an issue on GitHub for questions or problems
- **Discussions**: Use GitHub Discussions for general questions
- **Email**: Contact the maintainer at martinchan53@gmail.com

## Code of Conduct

This project follows a standard Code of Conduct. Please be respectful and inclusive in all interactions.

## License

By contributing to CIToolbox, you agree that your contributions will be licensed under the MIT License.
