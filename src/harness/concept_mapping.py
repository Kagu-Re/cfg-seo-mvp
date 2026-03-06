"""
Concept mapping utilities.

Maps existing personas, keywords, and traits to concept IDs.
"""
from __future__ import annotations
from typing import Dict, List, Optional, Any
from pathlib import Path
import logging

from src.config.loader import load_yaml
from src.harness.concept_registry import ConceptRegistry, get_registry

logger = logging.getLogger(__name__)


class ConceptMapper:
    """Maps existing configs to concept IDs."""
    
    def __init__(self, mapping_data: Dict[str, Any], registry: Optional[ConceptRegistry] = None):
        """
        Initialize mapper with mapping data.
        
        Args:
            mapping_data: Mapping dictionary from concept_mapping.yaml
            registry: ConceptRegistry instance (loads if None)
        """
        self.persona_mapping = mapping_data.get("persona_mapping", {})
        self.keyword_mapping = mapping_data.get("keyword_mapping", {})
        self.trait_mapping = mapping_data.get("trait_mapping", {})
        self.constraint_mapping = mapping_data.get("constraint_mapping", {})
        self.offer_mapping = mapping_data.get("offer_mapping", {})
        
        self.registry = registry or get_registry()
    
    def map_persona(self, persona_id: str) -> Optional[str]:
        """
        Map persona ID to concept ID.
        
        Args:
            persona_id: Persona ID (e.g., "nomad_focus")
        
        Returns:
            Concept ID (e.g., "persona.nomad_focus") or None if not found
        """
        return self.persona_mapping.get(persona_id)
    
    def map_keyword(self, keyword: str) -> Optional[str]:
        """
        Map keyword to concept ID.
        
        Args:
            keyword: Keyword string (e.g., "quiet lunch noodle shop")
        
        Returns:
            Concept ID (e.g., "intent.quiet_lunch") or None if not found
        """
        # Try exact match first
        if keyword in self.keyword_mapping:
            return self.keyword_mapping[keyword]
        
        # Try case-insensitive match
        keyword_lower = keyword.lower()
        for mapped_keyword, concept_id in self.keyword_mapping.items():
            if mapped_keyword.lower() == keyword_lower:
                return concept_id
        
        # Try partial match (keyword contains mapped keyword)
        for mapped_keyword, concept_id in self.keyword_mapping.items():
            if mapped_keyword.lower() in keyword_lower or keyword_lower in mapped_keyword.lower():
                return concept_id
        
        return None
    
    def map_trait(self, trait_label_or_id: str) -> Optional[str]:
        """
        Map trait label or ID to concept ID.
        
        Args:
            trait_label_or_id: Trait label (e.g., "Quiet") or ID (e.g., "noise_level")
        
        Returns:
            Concept ID (e.g., "trait.quiet") or None if not found
        """
        return self.trait_mapping.get(trait_label_or_id)
    
    def map_constraint(self, constraint_label: str) -> Optional[str]:
        """
        Map constraint label to concept ID.
        
        Args:
            constraint_label: Constraint label (e.g., "Low friction")
        
        Returns:
            Concept ID (e.g., "constraint.work_friendly") or None if not found
        """
        return self.constraint_mapping.get(constraint_label)
    
    def map_offer(self, offer_key: str) -> Optional[str]:
        """
        Map offer key to concept ID.
        
        Args:
            offer_key: Offer key (e.g., "quiet_workspace")
        
        Returns:
            Concept ID (e.g., "offer.quiet_workspace") or None if not found
        """
        return self.offer_mapping.get(offer_key)
    
    def map_keywords_to_concepts(self, keywords: List[str]) -> List[str]:
        """
        Map list of keywords to concept IDs.
        
        Args:
            keywords: List of keyword strings
        
        Returns:
            List of concept IDs (filtered to only include found mappings)
        """
        concepts = []
        for keyword in keywords:
            concept_id = self.map_keyword(keyword)
            if concept_id:
                concepts.append(concept_id)
        return concepts
    
    def map_traits_to_concepts(self, traits: List[str]) -> List[str]:
        """
        Map list of traits to concept IDs.
        
        Args:
            traits: List of trait labels or IDs
        
        Returns:
            List of concept IDs (filtered to only include found mappings)
        """
        concepts = []
        for trait in traits:
            concept_id = self.map_trait(trait)
            if concept_id:
                concepts.append(concept_id)
        return concepts


def load_concept_mapping(
    config_path: Optional[str] = None,
    registry: Optional[ConceptRegistry] = None
) -> ConceptMapper:
    """
    Load concept mapping from config file.
    
    Args:
        config_path: Path to concept_mapping.yaml (default: configs/concept_mapping.yaml)
        registry: ConceptRegistry instance (loads if None)
    
    Returns:
        ConceptMapper instance
    
    Raises:
        FileNotFoundError: If config file doesn't exist
    """
    if config_path is None:
        config_path = "configs/concept_mapping.yaml"
    
    mapping_path = Path(config_path)
    if not mapping_path.exists():
        logger.warning(f"Concept mapping not found: {config_path}, using empty mapping")
        return ConceptMapper({}, registry)
    
    try:
        data = load_yaml(mapping_path, raise_on_error=False)
        
        if not data:
            logger.warning(f"Empty concept mapping from {config_path}")
            return ConceptMapper({}, registry)
        
        mapper = ConceptMapper(data, registry)
        logger.info(f"Loaded concept mapping v{data.get('version', 'unknown')} "
                   f"from {config_path}")
        
        return mapper
    
    except Exception as e:
        logger.warning(f"Failed to load concept mapping from {config_path}: {e}, using empty mapping")
        return ConceptMapper({}, registry)


# Global mapper instance (lazy-loaded)
_mapper: Optional[ConceptMapper] = None


def get_mapper() -> ConceptMapper:
    """
    Get global concept mapper instance (lazy-loaded).
    
    Returns:
        ConceptMapper instance
    """
    global _mapper
    if _mapper is None:
        _mapper = load_concept_mapping()
    return _mapper
