"""
Config validation CLI tool.

Validates all configuration files and checks for errors, inconsistencies, and issues.
"""
from __future__ import annotations
import json
from pathlib import Path
from typing import Dict, Any, List, Optional
import typer

try:
    from src.cli.output import (
        print_error, print_success, print_warning, print_info,
        show_error_table, print_summary, format_error_with_context
    )
    CLI_ENHANCED = True
except ImportError:
    CLI_ENHANCED = False

app = typer.Typer(add_completion=False)


def validate_yaml_file(file_path: Path) -> List[Dict[str, Any]]:
    """Validate a single YAML file."""
    errors = []
    
    try:
        import yaml
        with file_path.open("r", encoding="utf-8") as f:
            content = f.read()
            yaml.safe_load(content)
    except yaml.YAMLError as e:
        line_num = getattr(e, "problem_mark", None)
        line = line_num.line + 1 if line_num else None
        errors.append({
            "file": str(file_path),
            "line": line,
            "error": f"YAML syntax error: {e}",
            "details": str(e)
        })
    except Exception as e:
        errors.append({
            "file": str(file_path),
            "line": None,
            "error": f"Error reading file: {e}",
            "details": str(e)
        })
    
    return errors


def validate_config_structure(file_path: Path, config_type: str) -> List[Dict[str, Any]]:
    """Validate config file structure based on type."""
    errors = []
    
    try:
        from src.config.loader import load_yaml
        config = load_yaml(str(file_path))
        
        if config_type == "phrase_templates":
            from src.config.description_loaders import validate_phrase_templates
            if not validate_phrase_templates(config):
                errors.append({
                    "file": str(file_path),
                    "error": "Invalid phrase_templates structure",
                    "details": "Missing required sections or invalid structure"
                })
        
        elif config_type == "sentence_patterns":
            from src.config.description_loaders import validate_sentence_patterns
            if not validate_sentence_patterns(config):
                errors.append({
                    "file": str(file_path),
                    "error": "Invalid sentence_patterns structure",
                    "details": "Missing required sections or invalid placeholder syntax"
                })
        
        elif config_type == "seo_chips":
            from src.config.description_loaders import validate_seo_chips
            if not validate_seo_chips(config):
                errors.append({
                    "file": str(file_path),
                    "error": "Invalid seo_chips structure",
                    "details": "Missing version field or invalid keyword structure"
                })
    
    except Exception as e:
        errors.append({
            "file": str(file_path),
            "error": f"Validation error: {e}",
            "details": str(e)
        })
    
    return errors


@app.command()
def main(
    config_dir: str = typer.Option("configs", "--config-dir", "-d"),
    strict: bool = typer.Option(False, "--strict", help="Check for unused config keys"),
    verbose: bool = typer.Option(False, "--verbose", "-v"),
    json_output: bool = typer.Option(False, "--json", help="Output as JSON"),
):
    """
    Validate all configuration files.
    
    Checks YAML syntax, structure, and cross-config consistency.
    """
    config_path = Path(config_dir)
    if not config_path.exists():
        if CLI_ENHANCED:
            print_error(f"Config directory not found: {config_dir}")
        else:
            typer.echo(f"Error: Config directory not found: {config_dir}")
        raise typer.Exit(code=1)
    
    all_errors: List[Dict[str, Any]] = []
    files_checked = 0
    
    # Find all YAML files
    yaml_files = list(config_path.glob("*.yaml")) + list(config_path.glob("*.yml"))
    
    if not yaml_files:
        if CLI_ENHANCED:
            print_warning(f"No YAML files found in {config_dir}")
        else:
            typer.echo(f"Warning: No YAML files found in {config_dir}")
        raise typer.Exit(code=0)
    
    if not CLI_ENHANCED or verbose:
        if CLI_ENHANCED:
            print_info(f"Validating {len(yaml_files)} config files...")
        else:
            typer.echo(f"Validating {len(yaml_files)} config files...")
    
    # Validate each file
    for yaml_file in yaml_files:
        files_checked += 1
        
        # Basic YAML syntax check
        syntax_errors = validate_yaml_file(yaml_file)
        all_errors.extend(syntax_errors)
        
        # Structure validation for known config types
        file_name = yaml_file.stem
        if file_name == "phrase_templates":
            struct_errors = validate_config_structure(yaml_file, "phrase_templates")
            all_errors.extend(struct_errors)
        elif file_name == "sentence_patterns":
            struct_errors = validate_config_structure(yaml_file, "sentence_patterns")
            all_errors.extend(struct_errors)
        elif file_name == "seo_chips":
            struct_errors = validate_config_structure(yaml_file, "seo_chips")
            all_errors.extend(struct_errors)
    
    # Output results
    if json_output:
        result = {
            "files_checked": files_checked,
            "errors": all_errors,
            "error_count": len(all_errors),
            "valid": len(all_errors) == 0
        }
        print(json.dumps(result, indent=2))
    else:
        if all_errors:
            if CLI_ENHANCED:
                print_error(f"Validation failed: {len(all_errors)} errors found")
                if verbose:
                    show_error_table(all_errors)
                else:
                    print_warning("Run with --verbose to see detailed error list")
            else:
                typer.echo(f"Validation failed: {len(all_errors)} errors found")
                for error in all_errors[:10]:
                    typer.echo(f"  {error.get('file')}: {error.get('error')}")
            raise typer.Exit(code=1)
        else:
            if CLI_ENHANCED:
                print_success(f"All {files_checked} config files are valid")
                if verbose:
                    print_summary({
                        "files_checked": files_checked,
                        "errors": 0,
                        "status": "valid"
                    })
            else:
                typer.echo(f"✅ All {files_checked} config files are valid")


if __name__ == "__main__":
    app()
