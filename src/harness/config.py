"""
Configuration loading for harness (PolicyBundle and LexiconBundle).

Provides fallback to existing configs for backward compatibility.
"""
from __future__ import annotations
from pathlib import Path
from typing import Dict, Any, Optional
import logging

from src.config.loader import load_yaml

logger = logging.getLogger(__name__)


def load_policy_bundle(
    config_path: Optional[str] = None,
    fallback_to_legacy: bool = True
) -> Dict[str, Any]:
    """
    Load PolicyBundle from config file, with fallback to legacy configs.
    
    Args:
        config_path: Path to policy_bundle_v1.yaml (default: configs/policy_bundle_v1.yaml)
        fallback_to_legacy: If True, fallback to campaigns.yaml + claims_policy.yaml
    
    Returns:
        PolicyBundle dictionary
    """
    if config_path is None:
        config_path = "configs/policy_bundle_v1.yaml"
    
    policy_path = Path(config_path)
    
    # Try loading new PolicyBundle
    if policy_path.exists():
        try:
            policy = load_yaml(policy_path, raise_on_error=False)
            if policy and "version" in policy:
                logger.info(f"Loaded PolicyBundle v{policy['version']} from {config_path}")
                return policy
        except Exception as e:
            logger.warning(f"Could not load PolicyBundle from {config_path}: {e}")
    
    # Fallback to legacy configs
    if fallback_to_legacy:
        logger.info("Falling back to legacy configs (campaigns.yaml + claims_policy.yaml)")
        return _load_legacy_policy_bundle()
    
    # Return minimal default policy
    return _default_policy_bundle()


def _load_legacy_policy_bundle() -> Dict[str, Any]:
    """
    Load policy from legacy configs (campaigns.yaml + claims_policy.yaml).
    
    Returns:
        PolicyBundle dictionary compatible with v1 format
    """
    policy = {
        "version": "1.0",
        "source": "legacy",
        "text_level_policies": {},
        "persuasion_distribution": {},
        "claims_policy": {}
    }
    
    # Load claims policy
    claims_path = Path("configs/claims_policy.yaml")
    if claims_path.exists():
        try:
            claims = load_yaml(claims_path, raise_on_error=False)
            if claims and "claims_policy" in claims:
                policy["claims_policy"] = claims["claims_policy"]
                if "labels" in claims:
                    policy["labels"] = claims["labels"]
        except Exception as e:
            logger.warning(f"Could not load claims_policy.yaml: {e}")
    
    # Set defaults from claims policy if available
    claims_policy = policy.get("claims_policy", {})
    
    # Default text-level policies
    policy["text_level_policies"] = {
        "keyword_dominance_threshold": 0.02,  # 2%
        "phrase_reuse_distance": 3,  # sentences
        "rhythm_thresholds": {
            "sentence_length_variance": 0.3,
            "punctuation_diversity": 0.5
        }
    }
    
    # Default persuasion policies
    policy["persuasion_distribution"] = {
        "urgency_max_ratio": 0.3,  # 30% of words
        "proof_required": False  # Optional for now
    }
    
    return policy


def load_rhythm_thresholds(
    policy_bundle: Optional[Dict[str, Any]] = None
) -> Dict[str, float]:
    """
    Load rhythm thresholds from policy bundle.
    
    Args:
        policy_bundle: PolicyBundle dictionary (loads from config if None)
    
    Returns:
        Dictionary with 'sentence_length_variance' and 'punctuation_diversity' thresholds
        Defaults to 0.3 and 0.5 if not found in policy
    """
    if policy_bundle is None:
        policy_bundle = load_policy_bundle()
    
    # Extract rhythm thresholds from policy bundle
    rhythm_thresholds = policy_bundle.get("text_level_policies", {}).get("rhythm_thresholds", {})
    
    return {
        "sentence_length_variance": rhythm_thresholds.get("sentence_length_variance", 0.3),
        "punctuation_diversity": rhythm_thresholds.get("punctuation_diversity", 0.5)
    }


def _default_policy_bundle() -> Dict[str, Any]:
    """
    Return minimal default PolicyBundle.
    
    Returns:
        Default PolicyBundle dictionary
    """
    return {
        "version": "1.0",
        "source": "default",
        "text_level_policies": {
            "keyword_dominance_threshold": 0.02,
            "phrase_reuse_distance": 3,
            "rhythm_thresholds": {
                "sentence_length_variance": 0.3,
                "punctuation_diversity": 0.5
            }
        },
        "persuasion_distribution": {
            "urgency_max_ratio": 0.3,
            "proof_required": False
        },
        "claims_policy": {
            "assert_threshold": 0.60,
            "hint_threshold": 0.30
        }
    }


def load_lexicon_bundle(
    config_path: Optional[str] = None,
    fallback_to_legacy: bool = True
) -> Dict[str, Any]:
    """
    Load LexiconBundle from config file, with fallback to legacy configs.
    
    Args:
        config_path: Path to lexicon_bundle_v1.yaml (default: configs/lexicon_bundle_v1.yaml)
        fallback_to_legacy: If True, fallback to keyword_map.yaml + personas.yaml
    
    Returns:
        LexiconBundle dictionary
    """
    if config_path is None:
        config_path = "configs/lexicon_bundle_v1.yaml"
    
    lexicon_path = Path(config_path)
    
    # Try loading new LexiconBundle
    if lexicon_path.exists():
        try:
            lexicon = load_yaml(lexicon_path, raise_on_error=False)
            if lexicon and "version" in lexicon:
                logger.info(f"Loaded LexiconBundle v{lexicon['version']} from {config_path}")
                return lexicon
        except Exception as e:
            logger.warning(f"Could not load LexiconBundle from {config_path}: {e}")
    
    # Fallback to legacy configs
    if fallback_to_legacy:
        logger.info("Falling back to legacy configs (keyword_map.yaml + personas.yaml)")
        return _load_legacy_lexicon_bundle()
    
    # Return minimal default lexicon
    return _default_lexicon_bundle()


def _load_legacy_lexicon_bundle() -> Dict[str, Any]:
    """
    Load lexicon from legacy configs (keyword_map.yaml + personas.yaml).
    
    Returns:
        LexiconBundle dictionary compatible with v1 format
    """
    lexicon = {
        "version": "1.0",
        "source": "legacy",
        "concepts": {}
    }
    
    # Load keyword map
    keyword_path = Path("configs/keyword_map.yaml")
    if keyword_path.exists():
        try:
            keyword_map = load_yaml(keyword_path, raise_on_error=False)
            if keyword_map and "keywords" in keyword_map:
                # Map keywords to concepts (simple mapping for now)
                for persona_id, keywords in keyword_map.get("keywords", {}).items():
                    if isinstance(keywords, list):
                        for keyword in keywords:
                            if keyword not in lexicon["concepts"]:
                                lexicon["concepts"][keyword] = {
                                    "preferred_label": keyword,
                                    "alternates": [],
                                    "variants": {}
                                }
        except Exception as e:
            logger.warning(f"Could not load keyword_map.yaml: {e}")
    
    # Load personas for language_style
    personas_path = Path("configs/personas.yaml")
    if personas_path.exists():
        try:
            personas_cfg = load_yaml(personas_path, raise_on_error=False)
            if personas_cfg and "personas" in personas_cfg:
                for persona in personas_cfg["personas"]:
                    persona_id = persona.get("id", "")
                    if persona_id:
                        language_style = persona.get("language_style", {})
                        if language_style:
                            # Add persona-specific variants
                            preferred_adjectives = language_style.get("preferred_adjectives", [])
                            emphasis_phrases = language_style.get("emphasis_phrases", [])
                            
                            # Map to concepts (simple mapping for now)
                            for adj in preferred_adjectives:
                                if adj not in lexicon["concepts"]:
                                    lexicon["concepts"][adj] = {
                                        "preferred_label": adj,
                                        "alternates": [],
                                        "variants": {
                                            "persona": {
                                                persona_id: adj
                                            }
                                        }
                                    }
        except Exception as e:
            logger.warning(f"Could not load personas.yaml: {e}")
    
    return lexicon


def _default_lexicon_bundle() -> Dict[str, Any]:
    """
    Return minimal default LexiconBundle.
    
    Returns:
        Default LexiconBundle dictionary
    """
    return {
        "version": "1.0",
        "source": "default",
        "concepts": {}
    }
