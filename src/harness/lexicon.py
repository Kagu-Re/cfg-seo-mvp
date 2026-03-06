"""
Lexicon Bundle loader and label retrieval.

Provides access to multi-label variants per concept (channel, tone, locale).
"""
from __future__ import annotations
from typing import Dict, List, Optional, Any
from pathlib import Path
import logging

from src.config.loader import load_yaml

logger = logging.getLogger(__name__)


class Lexicon:
    """Lexicon with multi-label support per concept."""
    
    def __init__(self, concepts: Dict[str, Any]):
        """
        Initialize lexicon from concepts dictionary.
        
        Args:
            concepts: Dictionary mapping concept_id to label data
        """
        self._concepts = concepts
        logger.info(f"Loaded lexicon with {len(concepts)} concepts")
    
    def get_label(
        self,
        concept_id: str,
        channel: Optional[str] = None,
        tone: Optional[str] = None,
        locale: str = "en"
    ) -> Optional[str]:
        """
        Get label for concept ID with context.
        
        Args:
            concept_id: Concept ID (e.g., "persona.nomad_focus")
            channel: Channel context ("landing", "ad", "email")
            tone: Tone context ("calm", "punchy")
            locale: Locale code (default: "en")
        
        Returns:
            Label string or None if not found
        """
        if concept_id not in self._concepts:
            return None
        
        concept_data = self._concepts[concept_id]
        
        # Try to get variant by channel/tone/locale
        if channel or tone:
            variants = concept_data.get("variants", {})
            
            # Try channel variant first
            if channel and channel in variants:
                channel_variants = variants[channel]
                if isinstance(channel_variants, dict):
                    # Has locale variants
                    if locale in channel_variants:
                        return channel_variants[locale]
                    elif "en" in channel_variants:
                        return channel_variants["en"]
                elif isinstance(channel_variants, str):
                    # Direct string
                    return channel_variants
            
            # Try tone variant
            if tone and tone in variants:
                tone_variants = variants[tone]
                if isinstance(tone_variants, dict):
                    if locale in tone_variants:
                        return tone_variants[locale]
                    elif "en" in tone_variants:
                        return tone_variants["en"]
                elif isinstance(tone_variants, str):
                    return tone_variants
        
        # Fallback to preferred_label
        return concept_data.get("preferred_label")
    
    def get_alternates(self, concept_id: str) -> List[str]:
        """
        Get alternate labels for concept ID.
        
        Args:
            concept_id: Concept ID
        
        Returns:
            List of alternate labels
        """
        if concept_id not in self._concepts:
            return []
        
        return self._concepts[concept_id].get("alternates", [])
    
    def has_concept(self, concept_id: str) -> bool:
        """Check if concept exists in lexicon."""
        return concept_id in self._concepts
    
    def list_concepts(self) -> List[str]:
        """Get list of all concept IDs in lexicon."""
        return list(self._concepts.keys())


def load_lexicon(
    config_path: Optional[str] = None,
    fallback_to_legacy: bool = True
) -> Lexicon:
    """
    Load lexicon from config file, with fallback to legacy configs.
    
    Args:
        config_path: Path to lexicon_bundle_v1.yaml (default: configs/lexicon_bundle_v1.yaml)
        fallback_to_legacy: If True, fallback to keyword_map.yaml + personas.yaml
    
    Returns:
        Lexicon instance
    """
    if config_path is None:
        config_path = "configs/lexicon_bundle_v1.yaml"
    
    lexicon_path = Path(config_path)
    
    # Try loading new LexiconBundle
    if lexicon_path.exists():
        try:
            data = load_yaml(lexicon_path, raise_on_error=False)
            if data and "concepts" in data:
                concepts = data["concepts"]
                if isinstance(concepts, dict):
                    lexicon = Lexicon(concepts)
                    logger.info(f"Loaded LexiconBundle v{data.get('version', 'unknown')} "
                               f"from {config_path}")
                    return lexicon
        except Exception as e:
            logger.warning(f"Could not load LexiconBundle from {config_path}: {e}")
    
    # Fallback to legacy configs
    if fallback_to_legacy:
        logger.info("Falling back to legacy configs for lexicon")
        return _load_legacy_lexicon()
    
    # Return empty lexicon
    return Lexicon({})


def _load_legacy_lexicon() -> Lexicon:
    """
    Load lexicon from legacy configs (keyword_map.yaml + personas.yaml).
    
    Returns:
        Lexicon instance
    """
    concepts = {}
    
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
                            # Create simple concept entry
                            concept_key = f"keyword.{keyword.lower().replace(' ', '_')}"
                            if concept_key not in concepts:
                                concepts[concept_key] = {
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
                            preferred_adjectives = language_style.get("preferred_adjectives", [])
                            emphasis_phrases = language_style.get("emphasis_phrases", [])
                            
                            # Map to concepts (simple mapping for now)
                            for adj in preferred_adjectives:
                                concept_key = f"adjective.{adj.lower().replace(' ', '_')}"
                                if concept_key not in concepts:
                                    concepts[concept_key] = {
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
    
    return Lexicon(concepts)


# Global lexicon instance (lazy-loaded)
_lexicon: Optional[Lexicon] = None


def get_lexicon() -> Lexicon:
    """
    Get global lexicon instance (lazy-loaded).
    
    Returns:
        Lexicon instance
    """
    global _lexicon
    if _lexicon is None:
        _lexicon = load_lexicon()
    return _lexicon
