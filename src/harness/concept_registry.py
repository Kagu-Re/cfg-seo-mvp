"""
Concept Registry loader and query functions.

Provides access to the stable concept vocabulary with lookup and search capabilities.
"""
from __future__ import annotations
from typing import Dict, List, Optional, Any
from pathlib import Path
import logging

from src.config.loader import load_yaml

logger = logging.getLogger(__name__)


class Concept:
    """Represents a concept from the registry."""
    
    def __init__(self, data: Dict[str, Any]):
        """Initialize concept from dictionary."""
        self.concept_id = data["concept_id"]
        self.type = data["type"]
        self.definition = data.get("definition", "")
        self.scope_note = data.get("scope_note", "")
        self.examples = data.get("examples", [])
        self.exclusions = data.get("exclusions", [])
        self._raw = data
    
    def __repr__(self) -> str:
        return f"Concept({self.concept_id}, type={self.type})"


class ConceptRegistry:
    """Registry of concepts with lookup and search capabilities."""
    
    def __init__(self, concepts: List[Dict[str, Any]]):
        """
        Initialize registry from concept list.
        
        Args:
            concepts: List of concept dictionaries from YAML
        """
        self._concepts: Dict[str, Concept] = {}
        self._by_type: Dict[str, List[Concept]] = {}
        
        for concept_data in concepts:
            concept = Concept(concept_data)
            self._concepts[concept.concept_id] = concept
            
            # Index by type
            if concept.type not in self._by_type:
                self._by_type[concept.type] = []
            self._by_type[concept.type].append(concept)
        
        logger.info(f"Loaded {len(self._concepts)} concepts "
                   f"({len(self._by_type)} types)")
    
    def get(self, concept_id: str) -> Optional[Concept]:
        """
        Get concept by ID.
        
        Args:
            concept_id: Concept ID (e.g., "persona.nomad_focus")
        
        Returns:
            Concept if found, None otherwise
        """
        return self._concepts.get(concept_id)
    
    def get_by_type(self, concept_type: str) -> List[Concept]:
        """
        Get all concepts of a specific type.
        
        Args:
            concept_type: Type (e.g., "persona", "intent", "trait")
        
        Returns:
            List of concepts of that type
        """
        return self._by_type.get(concept_type, [])
    
    def search(self, query: str) -> List[Concept]:
        """
        Search concepts by ID, definition, or examples.
        
        Args:
            query: Search query (searches in concept_id, definition, examples)
        
        Returns:
            List of matching concepts
        """
        query_lower = query.lower()
        matches = []
        
        for concept in self._concepts.values():
            # Search in concept_id
            if query_lower in concept.concept_id.lower():
                matches.append(concept)
                continue
            
            # Search in definition
            if query_lower in concept.definition.lower():
                matches.append(concept)
                continue
            
            # Search in examples
            for example in concept.examples:
                if query_lower in example.lower():
                    matches.append(concept)
                    break
        
        return matches
    
    def has_concept(self, concept_id: str) -> bool:
        """Check if concept exists in registry."""
        return concept_id in self._concepts
    
    def list_all(self) -> List[Concept]:
        """Get all concepts."""
        return list(self._concepts.values())
    
    def list_types(self) -> List[str]:
        """Get list of all concept types."""
        return sorted(self._by_type.keys())


def load_concept_registry(
    config_path: Optional[str] = None
) -> ConceptRegistry:
    """
    Load concept registry from config file.
    
    Args:
        config_path: Path to concept_registry.yaml (default: configs/concept_registry.yaml)
    
    Returns:
        ConceptRegistry instance
    
    Raises:
        FileNotFoundError: If config file doesn't exist
        ValueError: If config is invalid
    """
    if config_path is None:
        config_path = "configs/concept_registry.yaml"
    
    registry_path = Path(config_path)
    if not registry_path.exists():
        raise FileNotFoundError(f"Concept registry not found: {config_path}")
    
    try:
        data = load_yaml(registry_path, raise_on_error=True)
        
        if "concepts" not in data:
            raise ValueError(f"Invalid concept registry: missing 'concepts' key")
        
        concepts = data["concepts"]
        if not isinstance(concepts, list):
            raise ValueError(f"Invalid concept registry: 'concepts' must be a list")
        
        registry = ConceptRegistry(concepts)
        logger.info(f"Loaded concept registry v{data.get('version', 'unknown')} "
                   f"from {config_path}")
        
        return registry
    
    except Exception as e:
        logger.error(f"Failed to load concept registry from {config_path}: {e}")
        raise


# Global registry instance (lazy-loaded)
_registry: Optional[ConceptRegistry] = None


def get_registry() -> ConceptRegistry:
    """
    Get global concept registry instance (lazy-loaded).
    
    Returns:
        ConceptRegistry instance
    """
    global _registry
    if _registry is None:
        _registry = load_concept_registry()
    return _registry
