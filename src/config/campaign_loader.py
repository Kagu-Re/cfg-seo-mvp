"""
Campaign config loader with validation.
"""
from __future__ import annotations
from typing import List, Optional
from pathlib import Path
import logging

from src.config.loader import load_yaml
from src.config.errors import ConfigError, ValidationError
from src.schema.campaign_models import CampaignConfig

logger = logging.getLogger(__name__)


def load_campaigns(config_path: str = "configs/campaigns.yaml") -> List[CampaignConfig]:
    """
    Load campaigns configuration.
    
    Args:
        config_path: Path to campaigns.yaml
    
    Returns:
        List of CampaignConfig objects
    
    Raises:
        FileNotFoundError: If config file doesn't exist
        ValidationError: If config validation fails
    """
    try:
        config_data = load_yaml(config_path, raise_on_error=True)
        
        # Basic validation
        if not isinstance(config_data, dict):
            raise ValidationError(
                message=f"{config_path} is not a valid dictionary",
                file_path=str(config_path),
                suggestion="Ensure the file contains valid YAML with a dictionary structure"
            )
        
        if "campaigns" not in config_data:
            raise ValidationError(
                message=f"Missing required top-level key 'campaigns' in {config_path}",
                file_path=str(config_path),
                suggestion="Add 'campaigns:' key at the top level with a list of campaign definitions"
            )
        
        campaigns_raw = config_data["campaigns"]
        if not isinstance(campaigns_raw, list):
            raise ValidationError(
                message=f"'campaigns' must be a list, got {type(campaigns_raw).__name__}",
                file_path=str(config_path),
                suggestion="Ensure 'campaigns:' contains a YAML list (use '-' for each campaign)"
            )
        
        # Validate and convert each campaign
        campaigns: List[CampaignConfig] = []
        errors: List[str] = []
        
        for idx, campaign_dict in enumerate(campaigns_raw):
            if not isinstance(campaign_dict, dict):
                errors.append(f"Campaign at index {idx} is not a dictionary")
                continue
            
            try:
                campaign = CampaignConfig.model_validate(campaign_dict)
                campaigns.append(campaign)
            except Exception as e:
                campaign_id = campaign_dict.get("id", f"index_{idx}")
                errors.append(f"Campaign '{campaign_id}' validation failed: {e}")
                logger.warning(f"Failed to validate campaign '{campaign_id}': {e}")
        
        if errors:
            error_msg = f"Campaign validation errors in {config_path}:\n" + "\n".join(f"  - {e}" for e in errors)
            raise ValidationError(
                message=error_msg,
                file_path=str(config_path),
                suggestion="Check campaign definitions match CampaignConfig schema"
            )
        
        if not campaigns:
            logger.warning(f"No valid campaigns found in {config_path}")
        
        return campaigns
        
    except FileNotFoundError:
        # Re-raise FileNotFoundError as-is
        raise
    except ValidationError:
        # Re-raise ValidationError as-is
        raise
    except Exception as e:
        # Wrap other errors
        raise ValidationError(
            message=f"Error loading campaigns from {config_path}: {e}",
            file_path=str(config_path),
            suggestion="Check YAML syntax and file structure"
        ) from e


def validate_campaign_config(campaign: CampaignConfig, personas: List, templates_dir: Path) -> List[str]:
    """
    Validate a campaign config against personas and templates.
    
    Args:
        campaign: CampaignConfig to validate
        personas: List of persona objects (with .id attribute)
        templates_dir: Path to templates directory
    
    Returns:
        List of validation error messages (empty if valid)
    """
    errors: List[str] = []
    
    # Validate persona_id exists
    persona_ids = [p.id if hasattr(p, 'id') else p.get('id') for p in personas]
    if campaign.persona_id not in persona_ids:
        errors.append(f"Persona '{campaign.persona_id}' not found. Available personas: {persona_ids}")
    
    # Validate ad templates exist
    for template_path in campaign.ad_templates:
        template_file = templates_dir / template_path
        if not template_file.exists():
            errors.append(f"Ad template not found: {template_path}")
    
    # Validate landing templates exist
    for template_path in campaign.landing_templates:
        template_file = templates_dir / template_path
        if not template_file.exists():
            errors.append(f"Landing template not found: {template_path}")
    
    # Validate selection criteria
    if campaign.selection.top_n < 1:
        errors.append(f"selection.top_n must be >= 1, got {campaign.selection.top_n}")
    
    if campaign.selection.min_score < 0.0 or campaign.selection.min_score > 100.0:
        errors.append(f"selection.min_score must be 0-100, got {campaign.selection.min_score}")
    
    # Validate A/B test config
    if campaign.ab_test.enabled:
        if campaign.ab_test.variations_per_campaign < 1:
            errors.append(f"ab_test.variations_per_campaign must be >= 1, got {campaign.ab_test.variations_per_campaign}")
    
    return errors
