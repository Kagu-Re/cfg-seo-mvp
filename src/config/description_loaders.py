"""
Config loader functions for description-related configs.
Provides validation and loading for phrase_templates, sentence_patterns, and seo_chips.
"""
from __future__ import annotations
from typing import Dict, Any, Optional
from pathlib import Path
import logging
from src.config.loader import load_yaml, suggest_similar_key
from src.config.errors import ConfigError, ValidationError

logger = logging.getLogger(__name__)


def load_phrase_templates(config_path: str = "configs/phrase_templates.yaml") -> Optional[Dict[str, Any]]:
    """
    Load phrase templates configuration.
    
    Args:
        config_path: Path to phrase_templates.yaml
    
    Returns:
        Dictionary with phrase templates or None if loading fails
    """
    try:
        config = load_yaml(config_path, raise_on_error=False)
        
        # Basic validation
        if not isinstance(config, dict):
            error_msg = f"{config_path} is not a valid dictionary"
            try:
                from src.cli.output import print_warning
                print_warning(
                    ConfigError(
                        message=error_msg,
                        file_path=str(config_path),
                        suggestion="Ensure the file contains valid YAML with a dictionary structure"
                    )._format_message()
                )
            except ImportError:
                print(f"Warning: {error_msg}")
            return None
        
        # Check for required sections with "Did you mean" suggestions
        required_sections = ["spice_levels", "oiliness_levels", "menu_item_templates"]
        missing = [s for s in required_sections if s not in config]
        if missing:
            # Get all keys in config for suggestions
            config_keys = list(config.keys())
            
            # Build error message with suggestions
            error_parts = [f"Missing required sections: {', '.join(missing)}"]
            
            # Add "Did you mean" for each missing section
            suggestions = []
            for missing_section in missing:
                suggestion = suggest_similar_key(missing_section, config_keys)
                if suggestion:
                    suggestions.append(f"  - '{missing_section}': {suggestion}")
            
            error_msg = "\n".join(error_parts)
            if suggestions:
                error_msg += "\n\nSuggestions:\n" + "\n".join(suggestions)
            
            try:
                from src.cli.output import print_warning
                print_warning(
                    ValidationError(
                        message=error_msg,
                        file_path=str(config_path),
                        suggestion=f"Add missing sections: {', '.join(missing)}"
                    )._format_message()
                )
            except ImportError:
                print(f"Warning: {error_msg}")
            # Still return config, but warn
        
        return config
    except FileNotFoundError:
        # Silent fallback - file not found is expected in some cases
        return None
    except ConfigError as e:
        # ConfigError from load_yaml (YAML parsing errors)
        try:
            from src.cli.output import print_error
            print_error(e._format_message())
        except ImportError:
            print(f"Error: {e}")
        return None
    except Exception as e:
        error_msg = f"Could not load {config_path}: {e}"
        try:
            from src.cli.output import print_warning
            print_warning(
                ConfigError(
                    message=error_msg,
                    file_path=str(config_path),
                    suggestion="Check YAML syntax and file permissions"
                )._format_message()
            )
        except ImportError:
            print(f"Warning: {error_msg}")
        return None


def load_sentence_patterns(config_path: str = "configs/sentence_patterns.yaml") -> Optional[Dict[str, Any]]:
    """
    Load sentence patterns configuration.
    
    Args:
        config_path: Path to sentence_patterns.yaml
    
    Returns:
        Dictionary with sentence patterns or None if loading fails
    """
    try:
        config = load_yaml(config_path, raise_on_error=False)
        
        # Basic validation
        if not isinstance(config, dict):
            error_msg = f"{config_path} is not a valid dictionary"
            try:
                from src.cli.output import print_warning
                print_warning(
                    ConfigError(
                        message=error_msg,
                        file_path=str(config_path),
                        suggestion="Ensure the file contains valid YAML with a dictionary structure"
                    )._format_message()
                )
            except ImportError:
                print(f"Warning: {error_msg}")
            return None
        
        # Check for required sections with "Did you mean" suggestions
        required_sections = ["menu_item_patterns"]
        missing = [s for s in required_sections if s not in config]
        if missing:
            # Get all keys in config for suggestions
            config_keys = list(config.keys())
            
            # Build error message with suggestions
            error_parts = [f"Missing required sections: {', '.join(missing)}"]
            
            # Add "Did you mean" for each missing section
            suggestions = []
            for missing_section in missing:
                suggestion = suggest_similar_key(missing_section, config_keys)
                if suggestion:
                    suggestions.append(f"  - '{missing_section}': {suggestion}")
            
            error_msg = "\n".join(error_parts)
            if suggestions:
                error_msg += "\n\nSuggestions:\n" + "\n".join(suggestions)
            
            try:
                from src.cli.output import print_warning
                print_warning(
                    ValidationError(
                        message=error_msg,
                        file_path=str(config_path),
                        suggestion=f"Add missing sections: {', '.join(missing)}"
                    )._format_message()
                )
            except ImportError:
                print(f"Warning: {error_msg}")
            # Still return config, but warn
        
        return config
    except FileNotFoundError:
        return None
    except ConfigError as e:
        # ConfigError from load_yaml (YAML parsing errors)
        try:
            from src.cli.output import print_error
            print_error(e._format_message())
        except ImportError:
            print(f"Error: {e}")
        return None
    except Exception as e:
        error_msg = f"Could not load {config_path}: {e}"
        try:
            from src.cli.output import print_warning
            print_warning(
                ConfigError(
                    message=error_msg,
                    file_path=str(config_path),
                    suggestion="Check YAML syntax and file permissions"
                )._format_message()
            )
        except ImportError:
            print(f"Warning: {error_msg}")
        return None


def validate_placeholder_syntax(pattern: str) -> bool:
    """
    Validate placeholder syntax in a pattern string.
    
    Args:
        pattern: Pattern string with placeholders
    
    Returns:
        True if syntax is valid, False otherwise
    """
    import re
    # Match {{var}} or {{var|filter}} patterns
    placeholder_re = r'\{\{([^}]+)\}\}'
    matches = re.findall(placeholder_re, pattern)
    
    for match in matches:
        # Check if it's var or var|filter format
        if '|' in match:
            var_name, filter_name = match.split('|', 1)
            var_name = var_name.strip()
            filter_name = filter_name.strip()
            # Validate filter name
            valid_filters = ["title", "capitalize", "lower", "upper"]
            if filter_name not in valid_filters:
                print(f"Warning: Invalid filter '{filter_name}' in pattern: {pattern}")
                return False
        else:
            var_name = match.strip()
            if not var_name:
                print(f"Warning: Empty variable name in pattern: {pattern}")
                return False
    
    return True


def validate_phrase_templates(config: Dict[str, Any]) -> bool:
    """
    Validate phrase templates configuration structure.
    
    Args:
        config: Phrase templates dictionary
    
    Returns:
        True if valid, False otherwise
    """
    if not isinstance(config, dict):
        return False
    
    # Check spice_levels
    if "spice_levels" in config:
        spice_levels = config["spice_levels"]
        required_levels = ["high", "medium_high", "medium", "low_medium", "low"]
        for level in required_levels:
            if level not in spice_levels:
                print(f"Warning: spice_levels missing level: {level}")
                return False
            level_data = spice_levels[level]
            if not isinstance(level_data, dict) or "adjectives" not in level_data:
                print(f"Warning: spice_levels.{level} missing adjectives")
                return False
    
    # Check oiliness_levels (similar structure)
    if "oiliness_levels" in config:
        oiliness_levels = config["oiliness_levels"]
        required_levels = ["high", "medium_high", "medium", "low_medium", "low"]
        for level in required_levels:
            if level not in oiliness_levels:
                print(f"Warning: oiliness_levels missing level: {level}")
                return False
    
    return True


def validate_sentence_patterns(config: Dict[str, Any]) -> bool:
    """
    Validate sentence patterns configuration structure.
    
    Args:
        config: Sentence patterns dictionary
    
    Returns:
        True if valid, False otherwise
    """
    if not isinstance(config, dict):
        return False
    
    # Check menu_item_patterns
    if "menu_item_patterns" in config:
        menu_patterns = config["menu_item_patterns"]
        if "base_description" in menu_patterns:
            base_patterns = menu_patterns["base_description"].get("patterns", [])
            for pattern in base_patterns:
                if not validate_placeholder_syntax(pattern):
                    return False
    
    return True


def load_seo_chips(config_path: str = "configs/seo_chips.yaml") -> Optional[Dict[str, Any]]:
    """
    Load SEO chips configuration with graceful fallback.
    
    Args:
        config_path: Path to seo_chips.yaml
    
    Returns:
        Dictionary with SEO chips or None if loading fails
    """
    try:
        config = load_yaml(config_path)
        
        # Validate version field
        if not isinstance(config, dict):
            logger.warning(f"{config_path} is not a valid dictionary")
            return None
        
        if "version" not in config:
            logger.warning(f"{config_path} missing version field")
            return None
        
        # Validate required sections
        required_sections = ["keywords"]
        missing = [s for s in required_sections if s not in config]
        if missing:
            logger.warning(f"{config_path} missing sections: {missing}")
            return None
        
        # Validate keywords structure
        keywords = config.get("keywords", {})
        if not isinstance(keywords, dict) or not keywords:
            logger.warning(f"{config_path} keywords section is empty or invalid")
            return None
        
        logger.info(f"Successfully loaded SEO chips from {config_path}")
        return config
        
    except FileNotFoundError:
        logger.info(f"{config_path} not found, SEO chips will not be used")
        return None
    except Exception as e:
        logger.warning(f"Could not load {config_path}: {e}")
        return None


def validate_seo_chips(config: Dict[str, Any]) -> bool:
    """
    Validate SEO chips configuration structure.
    
    Args:
        config: SEO chips dictionary
    
    Returns:
        True if valid, False otherwise
    """
    if not isinstance(config, dict):
        return False
    
    # Check version
    if "version" not in config:
        logger.warning("SEO chips config missing version field")
        return False
    
    # Check keywords
    if "keywords" not in config:
        logger.warning("SEO chips config missing keywords section")
        return False
    
    keywords = config["keywords"]
    if not isinstance(keywords, dict):
        return False
    
    # Validate each keyword entry
    for keyword, data in keywords.items():
        if not isinstance(data, dict):
            logger.warning(f"Keyword '{keyword}' has invalid structure")
            return False
        if "primary" not in data:
            logger.warning(f"Keyword '{keyword}' missing primary field")
            return False
    
    return True
