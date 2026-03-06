"""
Relations Graph loader and query functions.

Provides access to concept relationships (requires, cannot_coexist, etc.).
"""
from __future__ import annotations
from typing import Dict, List, Optional, Any, Set
from pathlib import Path
import logging

from src.config.loader import load_yaml

logger = logging.getLogger(__name__)


class Relation:
    """Represents a relation between concepts."""
    
    def __init__(self, data: Dict[str, Any]):
        """Initialize relation from dictionary."""
        self.source = data["source"]
        self.relation_type = data["relation_type"]
        self.target = data["target"]
        self.weight = data.get("weight", 1.0)
        self.description = data.get("description", "")
        self._raw = data
    
    def __repr__(self) -> str:
        return f"Relation({self.source} --{self.relation_type}--> {self.target})"


class RelationsGraph:
    """Graph of concept relations with query capabilities."""
    
    def __init__(self, relations: List[Dict[str, Any]]):
        """
        Initialize relations graph from relation list.
        
        Args:
            relations: List of relation dictionaries from YAML
        """
        self._relations: List[Relation] = []
        self._by_source: Dict[str, List[Relation]] = {}
        self._by_target: Dict[str, List[Relation]] = {}
        self._by_type: Dict[str, List[Relation]] = {}
        
        for relation_data in relations:
            relation = Relation(relation_data)
            self._relations.append(relation)
            
            # Index by source
            if relation.source not in self._by_source:
                self._by_source[relation.source] = []
            self._by_source[relation.source].append(relation)
            
            # Index by target
            if relation.target not in self._by_target:
                self._by_target[relation.target] = []
            self._by_target[relation.target].append(relation)
            
            # Index by type
            if relation.relation_type not in self._by_type:
                self._by_type[relation.relation_type] = []
            self._by_type[relation.relation_type].append(relation)
        
        logger.info(f"Loaded {len(self._relations)} relations "
                   f"({len(self._by_type)} relation types)")
    
    def get_relations_from(self, concept_id: str) -> List[Relation]:
        """
        Get all relations where concept is the source.
        
        Args:
            concept_id: Source concept ID
        
        Returns:
            List of relations
        """
        return self._by_source.get(concept_id, [])
    
    def get_relations_to(self, concept_id: str) -> List[Relation]:
        """
        Get all relations where concept is the target.
        
        Args:
            concept_id: Target concept ID
        
        Returns:
            List of relations
        """
        return self._by_target.get(concept_id, [])
    
    def get_related_concepts(
        self,
        concept_id: str,
        relation_type: Optional[str] = None
    ) -> List[str]:
        """
        Get concepts related to the given concept.
        
        Args:
            concept_id: Concept ID
            relation_type: Optional filter by relation type
        
        Returns:
            List of related concept IDs
        """
        relations = self.get_relations_from(concept_id)
        if relation_type:
            relations = [r for r in relations if r.relation_type == relation_type]
        
        return [r.target for r in relations]
    
    def get_required_concepts(self, concept_id: str) -> List[str]:
        """
        Get concepts required by the given concept.
        
        Args:
            concept_id: Concept ID
        
        Returns:
            List of required concept IDs
        """
        return self.get_related_concepts(concept_id, relation_type="requires")
    
    def get_conflicting_concepts(self, concept_id: str) -> List[str]:
        """
        Get concepts that cannot coexist with the given concept.
        
        Args:
            concept_id: Concept ID
        
        Returns:
            List of conflicting concept IDs
        """
        # Check both directions (source and target)
        conflicts = []
        
        # Concepts this concept conflicts with
        for relation in self.get_relations_from(concept_id):
            if relation.relation_type == "cannot_coexist":
                conflicts.append(relation.target)
        
        # Concepts that conflict with this concept
        for relation in self.get_relations_to(concept_id):
            if relation.relation_type == "cannot_coexist":
                conflicts.append(relation.source)
        
        return conflicts
    
    def check_conflict(self, concept_id_1: str, concept_id_2: str) -> bool:
        """
        Check if two concepts conflict (cannot coexist).
        
        Args:
            concept_id_1: First concept ID
            concept_id_2: Second concept ID
        
        Returns:
            True if concepts conflict, False otherwise
        """
        conflicts_1 = set(self.get_conflicting_concepts(concept_id_1))
        conflicts_2 = set(self.get_conflicting_concepts(concept_id_2))
        
        return concept_id_1 in conflicts_2 or concept_id_2 in conflicts_1
    
    def get_relations_by_type(self, relation_type: str) -> List[Relation]:
        """
        Get all relations of a specific type.
        
        Args:
            relation_type: Relation type (e.g., "requires", "cannot_coexist")
        
        Returns:
            List of relations
        """
        return self._by_type.get(relation_type, [])
    
    def validate_concept_set(self, concept_ids: List[str]) -> List[str]:
        """
        Validate a set of concepts for conflicts.
        
        Args:
            concept_ids: List of concept IDs to validate
        
        Returns:
            List of conflict warnings (empty if no conflicts)
        """
        warnings = []
        
        for i, concept_1 in enumerate(concept_ids):
            for concept_2 in concept_ids[i+1:]:
                if self.check_conflict(concept_1, concept_2):
                    warnings.append(
                        f"Concepts '{concept_1}' and '{concept_2}' cannot coexist"
                    )
        
        return warnings


def load_relations_graph(
    config_path: Optional[str] = None
) -> RelationsGraph:
    """
    Load relations graph from config file.
    
    Args:
        config_path: Path to relations.yaml (default: configs/relations.yaml)
    
    Returns:
        RelationsGraph instance
    
    Raises:
        FileNotFoundError: If config file doesn't exist
        ValueError: If config is invalid
    """
    if config_path is None:
        config_path = "configs/relations.yaml"
    
    relations_path = Path(config_path)
    if not relations_path.exists():
        logger.warning(f"Relations graph not found: {config_path}, using empty graph")
        return RelationsGraph([])
    
    try:
        data = load_yaml(relations_path, raise_on_error=False)
        
        if not data or "relations" not in data:
            logger.warning(f"Invalid or empty relations graph from {config_path}")
            return RelationsGraph([])
        
        relations = data["relations"]
        if not isinstance(relations, list):
            raise ValueError(f"Invalid relations graph: 'relations' must be a list")
        
        graph = RelationsGraph(relations)
        logger.info(f"Loaded relations graph v{data.get('version', 'unknown')} "
                   f"from {config_path}")
        
        return graph
    
    except Exception as e:
        logger.warning(f"Failed to load relations graph from {config_path}: {e}, using empty graph")
        return RelationsGraph([])


# Global graph instance (lazy-loaded)
_graph: Optional[RelationsGraph] = None


def get_graph() -> RelationsGraph:
    """
    Get global relations graph instance (lazy-loaded).
    
    Returns:
        RelationsGraph instance
    """
    global _graph
    if _graph is None:
        _graph = load_relations_graph()
    return _graph
