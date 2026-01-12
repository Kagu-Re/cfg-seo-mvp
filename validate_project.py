#!/usr/bin/env python3
"""
Project validation script: checks for placeholder values and collects naming conventions.
"""
from pathlib import Path
from typing import Dict, List, Set, Tuple
import re
import json
import yaml

PLACEHOLDER_PATTERNS = [
    r'localhost',
    r'example\.com',
    r'placeholder',
    r'TODO',
    r'FIXME',
    r'XXX',
    r'TBD',
    r'CHANGEME',
    r'YOUR_',
    r'REPLACE',
]

def check_file_for_placeholders(filepath: Path) -> List[Tuple[int, str, str]]:
    """Check a file for placeholder patterns. Returns list of (line_num, pattern, line_content)."""
    issues = []
    try:
        with filepath.open('r', encoding='utf-8') as f:
            for line_num, line in enumerate(f, 1):
                for pattern in PLACEHOLDER_PATTERNS:
                    if re.search(pattern, line, re.IGNORECASE):
                        issues.append((line_num, pattern, line.strip()))
    except Exception as e:
        return [(0, "ERROR", f"Could not read file: {e}")]
    return issues

def collect_naming_conventions() -> Dict[str, any]:
    """Collect actual naming conventions from the codebase."""
    conventions = {
        "project_name": "noodle_hunter",
        "project_display_name": "CFG SEO MVP",
        "modules": [],
        "classes": [],
        "functions": [],
        "config_files": [],
        "personas": [],
        "traits": [],
        "areas": [],
        "url_patterns": [],
        "template_files": [],
    }
    
    # Collect from configs
    config_dir = Path("configs")
    if config_dir.exists():
        for cfg_file in config_dir.glob("*.yaml"):
            conventions["config_files"].append(cfg_file.name)
            
            try:
                with cfg_file.open('r', encoding='utf-8') as f:
                    data = yaml.safe_load(f)
                    
                    if cfg_file.name == "personas.yaml" and "personas" in data:
                        for p in data["personas"]:
                            conventions["personas"].append({
                                "id": p.get("id"),
                                "title": p.get("title"),
                            })
                    
                    if cfg_file.name == "traits.yaml" and "traits" in data:
                        for t in data["traits"]:
                            conventions["traits"].append(t.get("id"))
                    
                    if cfg_file.name == "site.yaml" and "generation" in data:
                        if "areas" in data["generation"]:
                            conventions["areas"] = data["generation"]["areas"]
            except Exception:
                pass
    
    # Collect from source code
    src_dir = Path("src")
    if src_dir.exists():
        for py_file in src_dir.rglob("*.py"):
            rel_path = py_file.relative_to(src_dir)
            module_name = str(rel_path.with_suffix('')).replace('\\', '.')
            if not module_name.startswith('__'):
                conventions["modules"].append(module_name)
            
            try:
                content = py_file.read_text(encoding='utf-8')
                
                # Extract class names
                class_matches = re.findall(r'^class\s+(\w+)', content, re.MULTILINE)
                conventions["classes"].extend([(module_name, cls) for cls in class_matches])
                
                # Extract function definitions
                func_matches = re.findall(r'^def\s+(\w+)', content, re.MULTILINE)
                conventions["functions"].extend([(module_name, func) for func in func_matches])
            except Exception:
                pass
    
    # Collect template files
    templates_dir = Path("templates")
    if templates_dir.exists():
        for template in templates_dir.rglob("*.html"):
            rel_path = str(template.relative_to(templates_dir))
            conventions["template_files"].append(rel_path)
    
    return conventions

def validate_config_structure() -> Dict[str, any]:
    """Validate that required config files exist and have expected structure."""
    validation = {
        "status": "ok",
        "missing_files": [],
        "structure_issues": [],
        "found_files": [],
    }
    
    required_configs = [
        "configs/site.yaml",
        "configs/personas.yaml",
        "configs/traits.yaml",
        "configs/keyword_map.yaml",
        "configs/injection_rules.yaml",
        "configs/claims_policy.yaml",
    ]
    
    for cfg_path in required_configs:
        path = Path(cfg_path)
        if path.exists():
            validation["found_files"].append(cfg_path)
            # Try to load and validate structure
            try:
                with path.open('r', encoding='utf-8') as f:
                    data = yaml.safe_load(f)
                    if not data:
                        validation["structure_issues"].append(f"{cfg_path}: Empty or invalid YAML")
            except Exception as e:
                validation["structure_issues"].append(f"{cfg_path}: {e}")
        else:
            validation["missing_files"].append(cfg_path)
            validation["status"] = "error"
    
    return validation

def main():
    """Main validation routine."""
    print("Validating project files...")
    print()
    
    # 1. Check for placeholders
    print("=" * 60)
    print("1. PLACEHOLDER VALUE CHECK")
    print("=" * 60)
    
    placeholder_issues = {}
    files_to_check = [
        Path("configs"),
        Path("src"),
        Path("README.md"),
        Path("requirements.txt"),
    ]
    
    for base_path in files_to_check:
        if base_path.is_file():
            issues = check_file_for_placeholders(base_path)
            if issues:
                placeholder_issues[str(base_path)] = issues
        elif base_path.is_dir():
            for filepath in base_path.rglob("*"):
                if filepath.is_file() and filepath.suffix in ['.py', '.yaml', '.yml', '.md', '.txt']:
                    issues = check_file_for_placeholders(filepath)
                    if issues:
                        placeholder_issues[str(filepath)] = issues
    
    if placeholder_issues:
        print("[!] Found potential placeholder values:")
        for filepath, issues in placeholder_issues.items():
            print(f"\n  File: {filepath}:")
            for line_num, pattern, line_content in issues:
                # Filter out intentional uses (like "Synthetic/demo content" which is by design)
                if "synthetic/demo content" in line_content.lower():
                    continue  # This is intentional
                print(f"    Line {line_num} (pattern: {pattern}): {line_content[:80]}")
    else:
        print("[OK] No placeholder values found")
    
    # Specific check for known placeholder
    site_cfg = Path("configs/site.yaml")
    if site_cfg.exists():
        with site_cfg.open('r', encoding='utf-8') as f:
            content = f.read()
            if 'localhost' in content:
                print("\n[!] Found 'localhost' in configs/site.yaml (marked for update in deployment)")
    
    print()
    
    # 2. Collect naming conventions
    print("=" * 60)
    print("2. NAMING CONVENTIONS COLLECTION")
    print("=" * 60)
    
    conventions = collect_naming_conventions()
    
    print(f"\nProject Name: {conventions['project_name']}")
    print(f"Display Name: {conventions['project_display_name']}")
    
    print(f"\nConfig Files ({len(conventions['config_files'])}):")
    for cfg in conventions['config_files']:
        print(f"  - {cfg}")
    
    print(f"\nPersonas ({len(conventions['personas'])}):")
    for p in conventions['personas']:
        print(f"  - {p['id']}: {p['title']}")
    
    print(f"\nTraits ({len(conventions['traits'])}):")
    for trait in conventions['traits'][:10]:  # Show first 10
        print(f"  - {trait}")
    if len(conventions['traits']) > 10:
        print(f"  ... and {len(conventions['traits']) - 10} more")
    
    print(f"\nAreas ({len(conventions['areas'])}):")
    for area in conventions['areas']:
        print(f"  - {area}")
    
    print(f"\nPython Modules ({len(conventions['modules'])}):")
    for mod in sorted(set(conventions['modules']))[:15]:
        print(f"  - {mod}")
    if len(set(conventions['modules'])) > 15:
        print(f"  ... and {len(set(conventions['modules'])) - 15} more")
    
    print(f"\nClasses ({len(conventions['classes'])}):")
    for mod, cls in conventions['classes']:
        print(f"  - {mod}.{cls}")
    
    print(f"\nKey Functions ({len(conventions['functions'])}):")
    key_funcs = [f for f in conventions['functions'] if not f[1].startswith('_')]
    for mod, func in key_funcs[:20]:
        print(f"  - {mod}.{func}()")
    if len(key_funcs) > 20:
        print(f"  ... and {len(key_funcs) - 20} more")
    
    print(f"\nTemplates ({len(conventions['template_files'])}):")
    for template in conventions['template_files']:
        print(f"  - {template}")
    
    print()
    
    # 3. Validate structure
    print("=" * 60)
    print("3. CONFIG STRUCTURE VALIDATION")
    print("=" * 60)
    
    validation = validate_config_structure()
    
    if validation["status"] == "ok" and not validation["structure_issues"]:
        print("[OK] All required config files present and valid")
    else:
        if validation["missing_files"]:
            print("[ERROR] Missing files:")
            for f in validation["missing_files"]:
                print(f"  - {f}")
        if validation["structure_issues"]:
            print("[!] Structure issues:")
            for issue in validation["structure_issues"]:
                print(f"  - {issue}")
    
    print(f"\nFound config files: {len(validation['found_files'])}")
    
    # 4. Generate report
    print()
    print("=" * 60)
    print("4. GENERATING VALIDATION REPORT")
    print("=" * 60)
    
    report = {
        "validation_date": str(Path.cwd()),
        "placeholder_issues": {
            k: [{"line": ln, "pattern": p, "content": c[:100]} for ln, p, c in v]
            for k, v in placeholder_issues.items()
        },
        "naming_conventions": conventions,
        "config_validation": validation,
        "summary": {
            "placeholder_count": sum(len([i for i in issues if "synthetic/demo" not in i[2].lower()]) 
                                    for issues in placeholder_issues.values()),
            "total_personas": len(conventions["personas"]),
            "total_traits": len(conventions["traits"]),
            "total_modules": len(set(conventions["modules"])),
            "total_classes": len(conventions["classes"]),
            "total_functions": len(conventions["functions"]),
        }
    }
    
    report_path = Path("validation_report.json")
    with report_path.open('w', encoding='utf-8') as f:
        json.dump(report, f, indent=2, ensure_ascii=False)
    
    print(f"[OK] Report saved to: {report_path}")
    
    # Summary
    print()
    print("=" * 60)
    print("SUMMARY")
    print("=" * 60)
    print(f"Placeholder issues: {report['summary']['placeholder_count']}")
    print(f"Personas: {report['summary']['total_personas']}")
    print(f"Traits: {report['summary']['total_traits']}")
    print(f"Modules: {report['summary']['total_modules']}")
    print(f"Classes: {report['summary']['total_classes']}")
    print(f"Functions: {report['summary']['total_functions']}")

if __name__ == "__main__":
    main()
