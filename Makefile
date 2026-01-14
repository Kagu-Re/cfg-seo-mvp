# Makefile for CFG SEO MVP
# Common commands for development workflow

.PHONY: help install test generate validate quality clean test-coverage benchmark

# Default target
help:
	@echo "CFG SEO MVP - Available Commands:"
	@echo ""
	@echo "  make install       - Setup virtual environment and install dependencies"
	@echo "  make test          - Run all tests with pytest"
	@echo "  make test-coverage - Run tests with coverage report"
	@echo "  make generate      - Generate pages (default: output/)"
	@echo "  make validate      - Validate project (check configs, placeholders)"
	@echo "  make quality       - Run quality gates on generated output"
	@echo "  make benchmark     - Run performance benchmarks"
	@echo "  make clean         - Remove output directories and caches"
	@echo "  make help          - Show this help message"
	@echo ""

# Setup virtual environment and install dependencies
install:
	@echo "Setting up virtual environment..."
	python -m venv .venv
	@echo "Installing dependencies..."
	.venv/Scripts/pip install -r requirements.txt || .venv/bin/pip install -r requirements.txt
	@echo "✅ Setup complete! Activate with: source .venv/bin/activate (Linux/Mac) or .venv\\Scripts\\activate (Windows)"

# Run all tests
test:
	@echo "Running tests..."
	python -m pytest tests/ -v

# Run tests with coverage
test-coverage:
	@echo "Running tests with coverage..."
	python -m pytest tests/ --cov=src --cov-report=html --cov-report=term
	@echo "Coverage report generated in htmlcov/"

# Generate pages (default output directory)
generate:
	@echo "Generating pages..."
	python -m src.pipeline.generate_pages --config configs/site.yaml --out output

# Validate project (check configs, placeholders, etc.)
validate:
	@echo "Validating project..."
	python validate_project.py

# Run quality gates
quality:
	@echo "Running quality gates..."
	@if [ ! -f output/page_manifest.json ]; then \
		echo "⚠️  Error: output/page_manifest.json not found. Run 'make generate' first."; \
		exit 1; \
	fi
	python -m src.quality.run_all --in output --manifest output/page_manifest.json

# Run performance benchmarks
benchmark:
	@echo "Running performance benchmarks..."
	python -m pytest tests/benchmarks/test_generation_performance.py -v

# Clean output directories and caches
clean:
	@echo "Cleaning output directories and caches..."
	rm -rf output output_* output_baseline output_test_*
	rm -rf .pytest_cache
	rm -rf htmlcov
	rm -rf .coverage
	find . -type d -name __pycache__ -exec rm -r {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete 2>/dev/null || true
	@echo "✅ Clean complete"

# Quick development workflow: generate + quality
dev: generate quality
	@echo "✅ Development cycle complete"

# Full test suite (tests + quality gates)
full-test: test generate quality
	@echo "✅ Full test suite complete"
