#!/usr/bin/env python3
"""
Cross-platform Makefile alternative for CFG SEO MVP.

Provides the same commands as Makefile but works on Windows, Linux, and Mac.

Usage:
    python make.py <command>
    python make.py help

Commands:
    install       - Setup virtual environment and install dependencies
    test          - Run all tests with pytest
    test-coverage - Run tests with coverage report
    generate      - Generate pages (default: output/)
    validate      - Validate project (check configs, placeholders)
    quality       - Run quality gates on generated output
    benchmark     - Run performance benchmarks
    clean         - Remove output directories and caches
    dev           - Quick development workflow (generate + quality)
    full-test     - Full test suite (test + generate + quality)
    help          - Show this help message
"""
from __future__ import annotations
import sys
import subprocess
import shutil
from pathlib import Path
from typing import Optional
import typer

# Store the Python executable that's running this script
_CURRENT_PYTHON = sys.executable

# Try to use enhanced CLI output
try:
    from src.cli.output import print_success, print_error, print_warning, print_info
    CLI_ENHANCED = True
except ImportError:
    CLI_ENHANCED = False
    def print_success(msg): print(f"[OK] {msg}")
    def print_error(msg): print(f"[ERROR] {msg}")
    def print_warning(msg): print(f"[WARN] {msg}")
    def print_info(msg): print(f"[INFO] {msg}")

app = typer.Typer(add_completion=False, help="CFG SEO MVP - Development Commands")


def run_command(cmd: list[str], description: str, check: bool = True) -> int:
    """Run a command and return exit code."""
    if CLI_ENHANCED:
        print_info(description)
    else:
        print(f"{description}...")
    
    try:
        result = subprocess.run(cmd, check=check)
        return result.returncode
    except FileNotFoundError:
        print_error(f"Command not found: {cmd[0]}")
        print_warning(f"Make sure Python is installed and in your PATH")
        return 1
    except subprocess.CalledProcessError as e:
        return e.returncode


def find_python() -> str:
    """Find Python executable."""
    # Use the same Python interpreter that's running this script
    # This ensures we use the same environment with all dependencies
    return _CURRENT_PYTHON


def find_pip() -> str:
    """Find pip executable, prefer venv if available."""
    venv_pip = Path(".venv") / "Scripts" / "pip.exe" if sys.platform == "win32" else Path(".venv") / "bin" / "pip"
    if venv_pip.exists():
        return str(venv_pip)
    
    # Try pip3, then pip
    for cmd in ["pip3", "pip"]:
        if shutil.which(cmd):
            return cmd
    return "pip"  # Fallback


@app.command()
def install(
    python: Optional[str] = typer.Option(None, "--python", help="Python executable to use")
):
    """
    Setup virtual environment and install dependencies.
    
    Creates a virtual environment (.venv) and installs all required packages from requirements.txt.
    
    Examples:
        # Setup with default Python
        python make.py install
        
        # Setup with specific Python version
        python make.py install --python python3.11
        
        # After installation, activate the venv:
        #   Windows: .venv\\Scripts\\activate
        #   Linux/Mac: source .venv/bin/activate
    """
    python_cmd = python or find_python()
    
    print_info("Setting up virtual environment...")
    venv_cmd = [python_cmd, "-m", "venv", ".venv"]
    exit_code = run_command(venv_cmd, "Creating virtual environment", check=False)
    
    if exit_code != 0:
        print_error("Failed to create virtual environment")
        return
    
    print_info("Installing dependencies...")
    pip_cmd = find_pip()
    install_cmd = [pip_cmd, "install", "-r", "requirements.txt"]
    exit_code = run_command(install_cmd, "Installing packages", check=False)
    
    if exit_code == 0:
        if sys.platform == "win32":
            activate_cmd = ".venv\\Scripts\\activate"
        else:
            activate_cmd = "source .venv/bin/activate"
        print_success(f"Setup complete! Activate with: {activate_cmd}")
    else:
        print_error("Failed to install dependencies")
        sys.exit(1)


@app.command()
def test(
    verbose: bool = typer.Option(False, "--verbose", "-v", help="Verbose output"),
    coverage: bool = typer.Option(False, "--coverage", help="Run with coverage"),
):
    """
    Run all tests with pytest.
    
    Examples:
        # Run all tests
        python make.py test
        
        # Run with verbose output
        python make.py test --verbose
        
        # Run with coverage report
        python make.py test --coverage
        
        # Run with both verbose and coverage
        python make.py test --verbose --coverage
    """
    python_cmd = find_python()
    cmd = [python_cmd, "-m", "pytest", "tests/"]
    
    if verbose:
        cmd.append("-v")
    
    if coverage:
        cmd.extend(["--cov=src", "--cov-report=html", "--cov-report=term"])
    
    exit_code = run_command(cmd, "Running tests", check=False)
    
    if exit_code == 0:
        if coverage:
            print_success("Tests passed! Coverage report generated in htmlcov/")
        else:
            print_success("All tests passed!")
    else:
        print_error("Some tests failed")
        sys.exit(exit_code)


@app.command()
def test_coverage():
    """
    Run tests with coverage report.
    
    Generates both terminal and HTML coverage reports. HTML report is saved to htmlcov/.
    
    Examples:
        # Run tests with coverage
        python make.py test-coverage
        
        # Equivalent to: python make.py test --coverage
    """
    python_cmd = find_python()
    cmd = [python_cmd, "-m", "pytest", "tests/", "-v", "--cov=src", "--cov-report=html", "--cov-report=term"]
    
    exit_code = run_command(cmd, "Running tests with coverage", check=False)
    
    if exit_code == 0:
        print_success("Tests passed! Coverage report generated in htmlcov/")
    else:
        print_error("Some tests failed")
        sys.exit(exit_code)


@app.command()
def generate(
    config: str = typer.Option("configs/site.yaml", "--config", "-c", help="Config file path"),
    out: str = typer.Option("output", "--out", "-o", help="Output directory"),
    verbose: bool = typer.Option(False, "--verbose", "-v", help="Verbose output"),
    quiet: bool = typer.Option(False, "--quiet", "-q", help="Quiet output"),
):
    """
    Generate pages (default: output/).
    
    Generates static HTML pages with SEO optimization, persona-driven content, and keyword integration.
    
    Examples:
        # Generate pages with default settings
        python make.py generate
        
        # Generate to a specific output directory
        python make.py generate --out output_test
        
        # Generate with verbose output (see detailed progress)
        python make.py generate --verbose
        
        # Generate quietly (minimal output)
        python make.py generate --quiet
        
        # Use a custom config file
        python make.py generate --config configs/custom_site.yaml
        
        # Combine options
        python make.py generate --out output_prod --config configs/prod.yaml --verbose
    """
    python_cmd = find_python()
    cmd = [python_cmd, "-m", "src.pipeline.generate_pages", "--config", config, "--out", out]
    
    if verbose:
        cmd.append("--verbose")
    if quiet:
        cmd.append("--quiet")
    
    if not quiet:
        if CLI_ENHANCED:
            print_info(f"Generating pages to {out}/...")
        else:
            print(f"Generating pages to {out}/...")
    
    exit_code = run_command(cmd, "", check=False)  # Empty description since we print above
    
    if exit_code == 0:
        if not quiet:
            print_success(f"Pages generated successfully in {out}/")
    else:
        print_error("Page generation failed")
        sys.exit(exit_code)


@app.command()
def validate():
    """
    Validate project (check configs, placeholders, etc.).
    
    Validates project structure, checks for placeholder values, and verifies config file integrity.
    
    Examples:
        # Validate project
        python make.py validate
        
        # This runs: python validate_project.py
    """
    python_cmd = find_python()
    cmd = [python_cmd, "validate_project.py"]
    
    exit_code = run_command(cmd, "Validating project", check=False)
    
    if exit_code == 0:
        print_success("Project validation passed!")
    else:
        print_error("Project validation failed")
        sys.exit(exit_code)


@app.command()
def quality(
    in_dir: str = typer.Option("output", "--in", help="Input directory"),
    manifest: Optional[str] = typer.Option(None, "--manifest", help="Manifest file path"),
    verbose: bool = typer.Option(False, "--verbose", "-v", help="Verbose output"),
    quiet: bool = typer.Option(False, "--quiet", "-q", help="Quiet output"),
):
    """
    Run quality gates on generated output.
    
    Validates keyword density, title/H1 presence, near-duplicate content, and shop-specific facts.
    Generates a quality_report.json file in the output directory.
    
    Examples:
        # Run quality gates on default output
        python make.py quality
        
        # Run on a different output directory
        python make.py quality --in output_test
        
        # Run with verbose output (see detailed errors)
        python make.py quality --verbose
        
        # Run quietly (only show errors)
        python make.py quality --quiet
        
        # Specify custom manifest path
        python make.py quality --in output_test --manifest output_test/custom_manifest.json
    """
    manifest_path = manifest or Path(in_dir) / "page_manifest.json"
    
    if not Path(manifest_path).exists():
        print_error(f"Manifest file not found: {manifest_path}")
        print_warning("Run 'python make.py generate' first")
        sys.exit(1)
    
    python_cmd = find_python()
    cmd = [python_cmd, "-m", "src.quality.run_all", "--in", in_dir, "--manifest", str(manifest_path)]
    
    if verbose:
        cmd.append("--verbose")
    if quiet:
        cmd.append("--quiet")
    
    exit_code = run_command(cmd, "Running quality gates", check=False)
    
    if exit_code == 0:
        print_success("Quality gates passed!")
    else:
        print_error("Quality gates failed")
        sys.exit(exit_code)


@app.command()
def benchmark():
    """
    Run performance benchmarks.
    
    Executes performance tests to measure generation speed and identify regressions.
    
    Examples:
        # Run performance benchmarks
        python make.py benchmark
        
        # This runs: pytest tests/benchmarks/test_generation_performance.py -v
    """
    python_cmd = find_python()
    cmd = [python_cmd, "-m", "pytest", "tests/benchmarks/test_generation_performance.py", "-v"]
    
    exit_code = run_command(cmd, "Running performance benchmarks", check=False)
    
    if exit_code == 0:
        print_success("Benchmarks completed!")
    else:
        print_error("Benchmarks failed")
        sys.exit(exit_code)


@app.command()
def clean(
    confirm: bool = typer.Option(False, "--yes", "-y", help="Skip confirmation prompt")
):
    """
    Remove output directories and caches.
    
    Deletes all output directories (output, output_*), test caches (.pytest_cache),
    coverage reports (htmlcov), and Python cache files (__pycache__, *.pyc).
    
    Examples:
        # Clean with confirmation prompt
        python make.py clean
        
        # Clean without confirmation (use with caution!)
        python make.py clean --yes
        
        # Equivalent: python make.py clean -y
    """
    if not confirm:
        response = typer.confirm("This will delete all output directories and caches. Continue?")
        if not response:
            print_info("Clean cancelled")
            return
    
    print_info("Cleaning output directories and caches...")
    
    # Directories to remove
    dirs_to_remove = [
        "output",
        "output_*",
        "output_baseline",
        "output_test_*",
        ".pytest_cache",
        "htmlcov",
        "__pycache__",
    ]
    
    # Files to remove
    files_to_remove = [
        ".coverage",
    ]
    
    removed_count = 0
    
    # Remove specific directories
    for pattern in ["output", "output_baseline", ".pytest_cache", "htmlcov"]:
        path = Path(pattern)
        if path.exists():
            try:
                if path.is_dir():
                    shutil.rmtree(path)
                else:
                    path.unlink()
                removed_count += 1
            except Exception as e:
                print_warning(f"Could not remove {pattern}: {e}")
    
    # Remove output_* directories
    for path in Path(".").glob("output_*"):
        if path.is_dir():
            try:
                shutil.rmtree(path)
                removed_count += 1
            except Exception as e:
                print_warning(f"Could not remove {path}: {e}")
    
    # Remove __pycache__ directories recursively
    for path in Path(".").rglob("__pycache__"):
        if path.is_dir():
            try:
                shutil.rmtree(path)
                removed_count += 1
            except Exception as e:
                print_warning(f"Could not remove {path}: {e}")
    
    # Remove .pyc files
    for path in Path(".").rglob("*.pyc"):
        try:
            path.unlink()
            removed_count += 1
        except Exception as e:
            print_warning(f"Could not remove {path}: {e}")
    
    # Remove specific files
    for pattern in files_to_remove:
        path = Path(pattern)
        if path.exists():
            try:
                path.unlink()
                removed_count += 1
            except Exception as e:
                print_warning(f"Could not remove {pattern}: {e}")
    
    print_success(f"Clean complete (removed {removed_count} items)")


@app.command()
def dev(
    config: str = typer.Option("configs/site.yaml", "--config", "-c", help="Config file path"),
    out: str = typer.Option("output", "--out", "-o", help="Output directory"),
):
    """
    Quick development workflow: generate + quality.
    
    Runs generation followed by quality gates - perfect for iterative development.
    
    Examples:
        # Run dev workflow with default settings
        python make.py dev
        
        # Run with custom output directory
        python make.py dev --out output_test
        
        # Run with custom config
        python make.py dev --config configs/custom_site.yaml
        
        # Equivalent to: python make.py generate && python make.py quality
    """
    print_info("Running development cycle (generate + quality)...")
    
    # Generate
    python_cmd = find_python()
    gen_cmd = [python_cmd, "-m", "src.pipeline.generate_pages", "--config", config, "--out", out]
    exit_code = run_command(gen_cmd, "", check=False)  # generate_pages handles its own output
    
    if exit_code != 0:
        print_error("Generation failed, skipping quality gates")
        sys.exit(exit_code)
    
    # Quality
    manifest_path = Path(out) / "page_manifest.json"
    if not manifest_path.exists():
        print_error(f"Manifest file not found: {manifest_path}")
        sys.exit(1)
    
    quality_cmd = [python_cmd, "-m", "src.quality.run_all", "--in", out, "--manifest", str(manifest_path)]
    exit_code = run_command(quality_cmd, "Running quality gates", check=False)
    
    if exit_code == 0:
        print_success("Development cycle complete!")
    else:
        sys.exit(exit_code)


@app.command()
def full_test(
    config: str = typer.Option("configs/site.yaml", "--config", "-c", help="Config file path"),
    out: str = typer.Option("output", "--out", "-o", help="Output directory"),
):
    """
    Full test suite (test + generate + quality).
    
    Runs the complete test suite: unit tests, page generation, and quality gates.
    Use this before committing changes to ensure everything works.
    
    Examples:
        # Run full test suite
        python make.py full-test
        
        # Run with custom output directory
        python make.py full-test --out output_test
        
        # Equivalent to: python make.py test && python make.py generate && python make.py quality
    """
    print_info("Running full test suite (test + generate + quality)...")
    
    python_cmd = find_python()
    
    # Test
    test_cmd = [python_cmd, "-m", "pytest", "tests/", "-v"]
    exit_code = run_command(test_cmd, "Running tests", check=False)
    if exit_code != 0:
        print_error("Tests failed, aborting")
        sys.exit(exit_code)
    
    # Generate
    gen_cmd = [python_cmd, "-m", "src.pipeline.generate_pages", "--config", config, "--out", out]
    exit_code = run_command(gen_cmd, "", check=False)  # generate_pages handles its own output
    if exit_code != 0:
        print_error("Generation failed, aborting")
        sys.exit(exit_code)
    
    # Quality
    manifest_path = Path(out) / "page_manifest.json"
    if not manifest_path.exists():
        print_error(f"Manifest file not found: {manifest_path}")
        sys.exit(1)
    
    quality_cmd = [python_cmd, "-m", "src.quality.run_all", "--in", out, "--manifest", str(manifest_path)]
    exit_code = run_command(quality_cmd, "Running quality gates", check=False)
    
    if exit_code == 0:
        print_success("Full test suite complete!")
    else:
        sys.exit(exit_code)


@app.command()
@app.command()
def help_cmd(
    examples: bool = typer.Option(False, "--examples", help="Show extended usage examples")
):
    """
    Show help message with usage examples.
    
    Examples:
        # Show basic help
        python make.py help
        
        # Show extended examples
        python make.py help --examples
    """
    print("CFG SEO MVP - Available Commands:")
    print("")
    print("  python make.py install       - Setup virtual environment and install dependencies")
    print("  python make.py test          - Run all tests with pytest")
    print("  python make.py test-coverage - Run tests with coverage report")
    print("  python make.py generate      - Generate pages (default: output/)")
    print("  python make.py validate      - Validate project (check configs, placeholders)")
    print("  python make.py quality       - Run quality gates on generated output")
    print("  python make.py benchmark     - Run performance benchmarks")
    print("  python make.py clean         - Remove output directories and caches")
    print("  python make.py dev           - Quick development workflow (generate + quality)")
    print("  python make.py full-test     - Full test suite (test + generate + quality)")
    print("  python make.py help          - Show this help message")
    print("")
    
    if examples:
        print("=" * 70)
        print("EXTENDED USAGE EXAMPLES")
        print("=" * 70)
        print("")
        print("SETUP:")
        print("  python make.py install")
        print("  # Creates .venv and installs dependencies")
        print("")
        print("TESTING:")
        print("  python make.py test                    # Run all tests")
        print("  python make.py test --verbose          # Verbose test output")
        print("  python make.py test --coverage         # With coverage report")
        print("  python make.py test-coverage           # Same as above")
        print("")
        print("GENERATION:")
        print("  python make.py generate                # Default: output/")
        print("  python make.py generate --out test     # Custom output dir")
        print("  python make.py generate --verbose      # See detailed progress")
        print("  python make.py generate --quiet        # Minimal output")
        print("")
        print("QUALITY & VALIDATION:")
        print("  python make.py quality                 # Check default output")
        print("  python make.py quality --verbose      # Detailed error info")
        print("  python make.py validate                # Validate project configs")
        print("")
        print("DEVELOPMENT WORKFLOW:")
        print("  python make.py dev                    # Generate + quality check")
        print("  python make.py full-test              # Test + generate + quality")
        print("")
        print("MAINTENANCE:")
        print("  python make.py clean                  # Remove outputs & caches")
        print("  python make.py clean --yes            # Skip confirmation")
        print("")
        print("TIPS:")
        print("  - Use --verbose to see detailed progress and debug info")
        print("  - Use --quiet for CI/CD pipelines or scripts")
        print("  - Run 'python make.py dev' for quick iteration")
        print("  - Run 'python make.py full-test' before committing")
        print("")
    else:
        print("Quick Examples:")
        print("  python make.py generate --out output_test")
        print("  python make.py quality --in output --verbose")
        print("  python make.py test --coverage")
        print("")
        print("For more examples, run: python make.py help --examples")
        print("")


# Map 'help' command to help_cmd
@app.command(name="help")
def help_alias(
    examples: bool = typer.Option(False, "--examples", help="Show extended usage examples")
):
    """Alias for help command."""
    help_cmd(examples=examples)


def main():
    """Main entry point."""
    if len(sys.argv) == 1:
        # No arguments, show help
        help_cmd(examples=False)
        return
    
    app()


if __name__ == "__main__":
    main()
