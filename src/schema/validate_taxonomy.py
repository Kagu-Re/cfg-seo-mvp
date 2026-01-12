"""
Taxonomy validator - validates taxonomy.yaml structure and content.
"""
from __future__ import annotations
import sys
from typing import Dict, List, Set, Any
from pathlib import Path

from src.config.loader import load_yaml
from src.schema.models import ALLOWED_VARIATIONS


def validate_taxonomy(config: Dict[str, Any]) -> tuple[bool, List[str]]:
    """
    Validate taxonomy configuration.
    
    Returns:
        (is_valid, list_of_errors)
    """
    errors: List[str] = []
    
    # 1. Validate uniqueness of IDs within each category type
    errors.extend(_validate_unique_ids(config))
    
    # 2. Validate non-empty categories
    errors.extend(_validate_non_empty_categories(config))
    
    # 3. Validate menu_structure sums
    errors.extend(_validate_menu_structure(config))
    
    # 4. Validate allowed_variations enums
    errors.extend(_validate_allowed_variations(config))
    
    # 5. Validate archetype common_items reference valid proteins/noodles/broths
    errors.extend(_validate_archetype_references(config))
    
    is_valid = len(errors) == 0
    return is_valid, errors


def _validate_unique_ids(config: Dict[str, Any]) -> List[str]:
    """Validate that IDs are unique within each category type."""
    errors: List[str] = []
    
    # Proteins
    if "proteins" in config and "categories" in config["proteins"]:
        protein_ids: Set[str] = set()
        for item in config["proteins"]["categories"]:
            item_id = item.get("id")
            if not item_id:
                errors.append("Protein category missing 'id' field")
                continue
            if item_id in protein_ids:
                errors.append(f"Duplicate protein ID: {item_id}")
            protein_ids.add(item_id)
    
    # Noodles
    if "noodles" in config and "categories" in config["noodles"]:
        noodle_ids: Set[str] = set()
        for item in config["noodles"]["categories"]:
            item_id = item.get("id")
            if not item_id:
                errors.append("Noodle category missing 'id' field")
                continue
            if item_id in noodle_ids:
                errors.append(f"Duplicate noodle ID: {item_id}")
            noodle_ids.add(item_id)
    
    # Broths
    if "broths" in config and "base_types" in config["broths"]:
        broth_ids: Set[str] = set()
        for item in config["broths"]["base_types"]:
            item_id = item.get("id")
            if not item_id:
                errors.append("Broth type missing 'id' field")
                continue
            if item_id in broth_ids:
                errors.append(f"Duplicate broth ID: {item_id}")
            broth_ids.add(item_id)
    
    # Toppings
    if "toppings" in config and "categories" in config["toppings"]:
        topping_ids: Set[str] = set()
        for item in config["toppings"]["categories"]:
            item_id = item.get("id")
            if not item_id:
                errors.append("Topping category missing 'id' field")
                continue
            if item_id in topping_ids:
                errors.append(f"Duplicate topping ID: {item_id}")
            topping_ids.add(item_id)
    
    # Condiments
    if "condiments" in config and "categories" in config["condiments"]:
        condiment_ids: Set[str] = set()
        for item in config["condiments"]["categories"]:
            item_id = item.get("id")
            if not item_id:
                errors.append("Condiment category missing 'id' field")
                continue
            if item_id in condiment_ids:
                errors.append(f"Duplicate condiment ID: {item_id}")
            condiment_ids.add(item_id)
    
    # Menu archetypes
    if "menu_archetypes" in config:
        archetype_ids: Set[str] = set()
        for archetype in config["menu_archetypes"]:
            arch_id = archetype.get("id")
            if not arch_id:
                errors.append("Menu archetype missing 'id' field")
                continue
            if arch_id in archetype_ids:
                errors.append(f"Duplicate archetype ID: {arch_id}")
            archetype_ids.add(arch_id)
            
            # Validate common_items item_ids are unique within archetype
            if "common_items" in archetype:
                item_ids: Set[str] = set()
                for item in archetype["common_items"]:
                    item_id = item.get("item_id")
                    if not item_id:
                        errors.append(f"Archetype {arch_id} common_item missing 'item_id'")
                        continue
                    if item_id in item_ids:
                        errors.append(f"Duplicate item_id '{item_id}' in archetype '{arch_id}'")
                    item_ids.add(item_id)
    
    return errors


def _validate_non_empty_categories(config: Dict[str, Any]) -> List[str]:
    """Validate that categories are not empty."""
    errors: List[str] = []
    
    category_checks = [
        ("proteins", "categories"),
        ("noodles", "categories"),
        ("broths", "base_types"),
        ("toppings", "categories"),
        ("condiments", "categories"),
    ]
    
    for section, key in category_checks:
        if section in config:
            items = config[section].get(key, [])
            if not items or len(items) == 0:
                errors.append(f"{section}.{key} is empty")
    
    if "menu_archetypes" in config:
        archetypes = config["menu_archetypes"]
        if not archetypes or len(archetypes) == 0:
            errors.append("menu_archetypes is empty")
        else:
            for archetype in archetypes:
                arch_id = archetype.get("id", "unknown")
                if "common_items" not in archetype or not archetype["common_items"]:
                    errors.append(f"Archetype '{arch_id}' has no common_items")
    
    return errors


def _validate_menu_structure(config: Dict[str, Any]) -> List[str]:
    """Validate menu_structure sums (common_items + unique_items == total_items)."""
    errors: List[str] = []
    
    if "menu_structure" not in config:
        return errors
    
    ms = config["menu_structure"]
    common = ms.get("common_items", 0)
    unique = ms.get("unique_items", 0)
    total = ms.get("total_items", 0)
    
    if common + unique != total:
        errors.append(
            f"menu_structure sum invalid: common_items ({common}) + unique_items ({unique}) != total_items ({total})"
        )
    
    return errors


def _validate_allowed_variations(config: Dict[str, Any]) -> List[str]:
    """Validate allowed_variations enums (must be valid variation types)."""
    errors: List[str] = []
    
    if "menu_archetypes" not in config:
        return errors
    
    for archetype in config["menu_archetypes"]:
        arch_id = archetype.get("id", "unknown")
        if "common_items" not in archetype:
            continue
        
        for item in archetype["common_items"]:
            item_id = item.get("item_id", "unknown")
            allowed_vars = item.get("allowed_variations", [])
            
            for var in allowed_vars:
                if var not in ALLOWED_VARIATIONS:
                    errors.append(
                        f"Archetype '{arch_id}' item '{item_id}' has invalid variation '{var}' "
                        f"(must be one of {ALLOWED_VARIATIONS})"
                    )
    
    return errors


def _validate_archetype_references(config: Dict[str, Any]) -> List[str]:
    """Validate archetype common_items reference valid proteins/noodles/broths."""
    errors: List[str] = []
    
    # Build sets of valid IDs
    valid_proteins: Set[str] = set()
    if "proteins" in config and "categories" in config["proteins"]:
        valid_proteins = {item["id"] for item in config["proteins"]["categories"] if "id" in item}
    
    valid_noodles: Set[str] = set()
    if "noodles" in config and "categories" in config["noodles"]:
        valid_noodles = {item["id"] for item in config["noodles"]["categories"] if "id" in item}
    
    valid_broths: Set[str] = set()
    if "broths" in config and "base_types" in config["broths"]:
        valid_broths = {item["id"] for item in config["broths"]["base_types"] if "id" in item}
    
    # Validate archetype references
    if "menu_archetypes" not in config:
        return errors
    
    for archetype in config["menu_archetypes"]:
        arch_id = archetype.get("id", "unknown")
        if "common_items" not in archetype:
            continue
        
        for item in archetype["common_items"]:
            item_id = item.get("item_id", "unknown")
            
            protein = item.get("default_protein")
            if protein and protein not in valid_proteins:
                errors.append(
                    f"Archetype '{arch_id}' item '{item_id}' references invalid protein '{protein}'"
                )
            
            noodle = item.get("default_noodle")
            if noodle and noodle not in valid_noodles:
                errors.append(
                    f"Archetype '{arch_id}' item '{item_id}' references invalid noodle '{noodle}'"
                )
            
            broth = item.get("default_broth")
            if broth and broth not in valid_broths:
                errors.append(
                    f"Archetype '{arch_id}' item '{item_id}' references invalid broth '{broth}'"
                )
    
    return errors


def main():
    """CLI entrypoint."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Validate taxonomy.yaml configuration")
    parser.add_argument(
        "--config",
        type=str,
        default="configs/taxonomy.yaml",
        help="Path to taxonomy.yaml file (default: configs/taxonomy.yaml)"
    )
    args = parser.parse_args()
    
    config_path = Path(args.config)
    if not config_path.exists():
        print(f"Error: Config file not found: {config_path}", file=sys.stderr)
        sys.exit(1)
    
    try:
        config = load_yaml(str(config_path))
    except Exception as e:
        print(f"Error loading config: {e}", file=sys.stderr)
        sys.exit(1)
    
    is_valid, errors = validate_taxonomy(config)
    
    if is_valid:
        print(f"[OK] Taxonomy validation passed: {config_path}")
        sys.exit(0)
    else:
        print(f"[ERROR] Taxonomy validation failed: {config_path}", file=sys.stderr)
        for error in errors:
            print(f"  - {error}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
