"""
CLI tool to validate description config files.
Validates phrase_templates.yaml, sentence_patterns.yaml, and taxonomy.yaml descriptive attributes.
"""
from __future__ import annotations
import sys
from pathlib import Path
import typer
from src.config.loader import load_yaml
from src.config.errors import ConfigError, ValidationError
from src.config.description_loaders import (
    load_phrase_templates,
    load_sentence_patterns,
    validate_phrase_templates,
    validate_sentence_patterns,
    validate_placeholder_syntax
)

# Try to use enhanced CLI output
try:
    from src.cli.output import print_error, print_warning, print_success, print_info
    CLI_ENHANCED = True
except ImportError:
    CLI_ENHANCED = False
    def print_error(msg): print(f"[ERROR] {msg}")
    def print_warning(msg): print(f"[WARN] {msg}")
    def print_success(msg): print(f"[OK] {msg}")
    def print_info(msg): print(f"[INFO] {msg}")

app = typer.Typer()


@app.command()
def validate_all(
    phrase_templates_path: str = typer.Option("configs/phrase_templates.yaml", "--phrase-templates", help="Path to phrase_templates.yaml"),
    sentence_patterns_path: str = typer.Option("configs/sentence_patterns.yaml", "--sentence-patterns", help="Path to sentence_patterns.yaml"),
    taxonomy_path: str = typer.Option("configs/taxonomy.yaml", "--taxonomy", help="Path to taxonomy.yaml"),
    personas_path: str = typer.Option("configs/personas.yaml", "--personas", help="Path to personas.yaml")
):
    """
    Validate all description-related config files.
    
    Checks phrase_templates.yaml, sentence_patterns.yaml, taxonomy.yaml descriptive attributes,
    and personas.yaml language_style sections for structural correctness and completeness.
    
    Examples:
        # Validate all configs with default paths
        python -m src.schema.validate_description_configs
        
        # Validate with custom config paths
        python -m src.schema.validate_description_configs \\
            --phrase-templates configs/custom/phrase_templates.yaml \\
            --sentence-patterns configs/custom/sentence_patterns.yaml
        
        # Validate specific config file
        python -m src.schema.validate_description_configs \\
            --phrase-templates configs/phrase_templates.yaml
    
    Returns exit code 0 on success, non-zero on failure.
    """
    errors = []
    warnings = []
    
    # Validate phrase_templates.yaml
    if CLI_ENHANCED:
        print_info("Validating phrase_templates.yaml...")
    else:
        print("Validating phrase_templates.yaml...")
    
    try:
        phrase_templates = load_phrase_templates(phrase_templates_path)
        if phrase_templates is None:
            errors.append({
                "file": phrase_templates_path,
                "error": "Failed to load config file",
                "details": "File may be missing, invalid YAML, or have structural issues"
            })
        elif not validate_phrase_templates(phrase_templates):
            errors.append({
                "file": phrase_templates_path,
                "error": "Validation failed",
                "details": "Config structure does not match expected format"
            })
        else:
            if CLI_ENHANCED:
                print_success("phrase_templates.yaml is valid")
            else:
                print("  OK: phrase_templates.yaml is valid")
    except ConfigError as e:
        errors.append({
            "file": e.file_path or phrase_templates_path,
            "error": e.message,
            "line": e.line_number,
            "suggestion": e.suggestion
        })
    except Exception as e:
        errors.append({
            "file": phrase_templates_path,
            "error": f"Error validating: {e}",
            "details": str(e)
        })
    
    # Validate sentence_patterns.yaml
    if CLI_ENHANCED:
        print_info("Validating sentence_patterns.yaml...")
    else:
        print("\nValidating sentence_patterns.yaml...")
    
    try:
        sentence_patterns = load_sentence_patterns(sentence_patterns_path)
        if sentence_patterns is None:
            errors.append({
                "file": sentence_patterns_path,
                "error": "Failed to load config file",
                "details": "File may be missing, invalid YAML, or have structural issues"
            })
        elif not validate_sentence_patterns(sentence_patterns):
            errors.append({
                "file": sentence_patterns_path,
                "error": "Validation failed",
                "details": "Config structure does not match expected format"
            })
        else:
            if CLI_ENHANCED:
                print_success("sentence_patterns.yaml is valid")
            else:
                print("  OK: sentence_patterns.yaml is valid")
            
            # Validate placeholder syntax in all patterns
            menu_patterns = sentence_patterns.get("menu_item_patterns", {})
            shop_patterns = sentence_patterns.get("shop_description_patterns", {})
            
            for section_name, patterns_dict in [("menu_item_patterns", menu_patterns), ("shop_description_patterns", shop_patterns)]:
                for pattern_type, pattern_data in patterns_dict.items():
                    patterns = pattern_data.get("patterns", []) if isinstance(pattern_data, dict) else []
                    for i, pattern in enumerate(patterns):
                        if not validate_placeholder_syntax(pattern):
                            warnings.append({
                                "file": sentence_patterns_path,
                                "error": f"Invalid placeholder syntax in {section_name}.{pattern_type}[{i}]",
                                "pattern": pattern,
                                "details": "Check placeholder syntax: {{var}} or {{var|filter}}"
                            })
    except ConfigError as e:
        errors.append({
            "file": e.file_path or sentence_patterns_path,
            "error": e.message,
            "line": e.line_number,
            "suggestion": e.suggestion
        })
    except Exception as e:
        errors.append({
            "file": sentence_patterns_path,
            "error": f"Error validating: {e}",
            "details": str(e)
        })
    
    # Validate taxonomy.yaml descriptive attributes
    if CLI_ENHANCED:
        print_info("Validating taxonomy.yaml descriptive attributes...")
    else:
        print("\nValidating taxonomy.yaml descriptive attributes...")
    
    try:
        taxonomy = load_yaml(taxonomy_path, raise_on_error=False)
        
        # Check proteins
        proteins = taxonomy.get("proteins", {}).get("categories", [])
        for protein in proteins:
            protein_id = protein.get("id", "unknown")
            if "descriptive_adjectives" not in protein or len(protein.get("descriptive_adjectives", [])) == 0:
                warnings.append({
                    "file": taxonomy_path,
                    "error": f"Protein '{protein_id}' missing descriptive_adjectives",
                    "details": "Add descriptive_adjectives array to protein definition"
                })
            if "preparation_verbs" not in protein or len(protein.get("preparation_verbs", [])) == 0:
                warnings.append({
                    "file": taxonomy_path,
                    "error": f"Protein '{protein_id}' missing preparation_verbs",
                    "details": "Add preparation_verbs array to protein definition"
                })
        
        # Check noodles
        noodles = taxonomy.get("noodles", {}).get("categories", [])
        for noodle in noodles:
            noodle_id = noodle.get("id", "unknown")
            if "descriptive_adjectives" not in noodle or len(noodle.get("descriptive_adjectives", [])) == 0:
                warnings.append({
                    "file": taxonomy_path,
                    "error": f"Noodle '{noodle_id}' missing descriptive_adjectives",
                    "details": "Add descriptive_adjectives array to noodle definition"
                })
        
        # Check broths
        broths = taxonomy.get("broths", {}).get("base_types", [])
        for broth in broths:
            broth_id = broth.get("id", "unknown")
            if "descriptive_phrases" not in broth or len(broth.get("descriptive_phrases", [])) == 0:
                errors.append({
                    "file": taxonomy_path,
                    "error": f"Broth '{broth_id}' missing descriptive_phrases",
                    "details": "Add descriptive_phrases array to broth definition (required)"
                })
            if "flavor_profile" not in broth or len(broth.get("flavor_profile", [])) == 0:
                warnings.append({
                    "file": taxonomy_path,
                    "error": f"Broth '{broth_id}' missing flavor_profile",
                    "details": "Add flavor_profile array to broth definition"
                })
        
        if CLI_ENHANCED:
            print_success("taxonomy.yaml descriptive attributes validated")
        else:
            print("  OK: taxonomy.yaml descriptive attributes validated")
    except ConfigError as e:
        errors.append({
            "file": e.file_path or taxonomy_path,
            "error": e.message,
            "line": e.line_number,
            "suggestion": e.suggestion
        })
    except Exception as e:
        errors.append({
            "file": taxonomy_path,
            "error": f"Error validating: {e}",
            "details": str(e)
        })
    
    # Validate personas.yaml language_style
    if CLI_ENHANCED:
        print_info("Validating personas.yaml language_style...")
    else:
        print("\nValidating personas.yaml language_style...")
    
    try:
        personas = load_yaml(personas_path, raise_on_error=False)
        persona_list = personas.get("personas", [])
        
        for persona in persona_list:
            persona_id = persona.get("id", "unknown")
            if "language_style" not in persona:
                errors.append({
                    "file": personas_path,
                    "error": f"Persona '{persona_id}' missing language_style section",
                    "details": "Add language_style section with preferred_adjectives, emphasis_phrases, and tone"
                })
            else:
                lang_style = persona["language_style"]
                if "preferred_adjectives" not in lang_style or not isinstance(lang_style["preferred_adjectives"], list):
                    errors.append({
                        "file": personas_path,
                        "error": f"Persona '{persona_id}' language_style missing or invalid preferred_adjectives",
                        "details": "preferred_adjectives must be a list of strings"
                    })
                if "emphasis_phrases" not in lang_style or not isinstance(lang_style["emphasis_phrases"], list):
                    errors.append({
                        "file": personas_path,
                        "error": f"Persona '{persona_id}' language_style missing or invalid emphasis_phrases",
                        "details": "emphasis_phrases must be a list of strings"
                    })
                if "tone" not in lang_style or not isinstance(lang_style["tone"], str):
                    errors.append({
                        "file": personas_path,
                        "error": f"Persona '{persona_id}' language_style missing or invalid tone",
                        "details": "tone must be a string (e.g., 'casual', 'formal', 'enthusiastic')"
                    })
        
        if CLI_ENHANCED:
            print_success(f"{len(persona_list)} personas validated")
        else:
            print(f"  OK: {len(persona_list)} personas validated")
    except ConfigError as e:
        errors.append({
            "file": e.file_path or personas_path,
            "error": e.message,
            "line": e.line_number,
            "suggestion": e.suggestion
        })
    except Exception as e:
        errors.append({
            "file": personas_path,
            "error": f"Error validating: {e}",
            "details": str(e)
        })
    
    # Print summary with enhanced formatting
    if CLI_ENHANCED:
        from src.cli.output import show_error_table
        print()  # Add spacing
        
        if warnings:
            print_warning(f"Found {len(warnings)} warnings:")
            # Show warnings in a simple format
            for i, warning in enumerate(warnings[:10], 1):
                if isinstance(warning, dict):
                    print_warning(f"  {i}. {warning.get('file', 'unknown')}: {warning.get('error', 'warning')}")
                    if warning.get('details'):
                        print(f"     {warning['details']}")
                else:
                    print_warning(f"  {i}. {warning}")
            if len(warnings) > 10:
                print_warning(f"  ... and {len(warnings) - 10} more warnings")
        
        if errors:
            print_error(f"Validation FAILED: {len(errors)} errors found")
            # Use error table if available
            show_error_table(errors[:20])  # Limit to 20 for readability
            if len(errors) > 20:
                print_error(f"... and {len(errors) - 20} more errors")
            sys.exit(1)
        else:
            print_success("All validation checks passed!")
            if warnings:
                print_warning(f"({len(warnings)} warnings - review recommended)")
            sys.exit(0)
    else:
        # Fallback: simple text output
        print("\n" + "="*60)
        if warnings:
            print(f"\nWARNING: {len(warnings)} warnings:")
            for warning in warnings[:10]:
                if isinstance(warning, dict):
                    print(f"  - {warning.get('file', 'unknown')}: {warning.get('error', 'warning')}")
                else:
                    print(f"  - {warning}")
            if len(warnings) > 10:
                print(f"  ... and {len(warnings) - 10} more warnings")
        
        if errors:
            print(f"\nERROR: {len(errors)} errors:")
            for error in errors:
                if isinstance(error, dict):
                    file_path = error.get('file', 'unknown')
                    error_msg = error.get('error', 'error')
                    line = error.get('line')
                    suggestion = error.get('suggestion')
                    
                    print(f"  - {file_path}" + (f":{line}" if line else "") + f": {error_msg}")
                    if suggestion:
                        print(f"    💡 Suggestion: {suggestion}")
                else:
                    print(f"  - {error}")
            print("\nValidation FAILED")
            sys.exit(1)
        else:
            print("\nSUCCESS: All validation checks passed!")
            if warnings:
                print(f"   ({len(warnings)} warnings - review recommended)")
            sys.exit(0)


if __name__ == "__main__":
    app()
