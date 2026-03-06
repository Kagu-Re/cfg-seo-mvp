"""
Semantic Vocabulary + Policy-Guided Copy Harness

A wrapper system that adds validation, scoring, warnings, and optional repair
to content generation, enabling consistent, policy-guided content at scale.
"""

from src.harness.core import Harness
from src.harness.types import PageSpec, DraftBlock, Warning, WarningReport
from src.harness.config import load_policy_bundle, load_lexicon_bundle
from src.harness.validators import validate_all_text_level, validate_all_concept_level
from src.harness.scoring import score_overall
from src.harness.concept_registry import ConceptRegistry, load_concept_registry, get_registry
from src.harness.concept_mapping import ConceptMapper, load_concept_mapping, get_mapper
from src.harness.relations import RelationsGraph, load_relations_graph, get_graph
from src.harness.lexicon import Lexicon, load_lexicon, get_lexicon
from src.harness.repair import PatchPlan, create_patch_plan, apply_repair, apply_repairs

__all__ = [
    "Harness",
    "PageSpec",
    "DraftBlock",
    "Warning",
    "WarningReport",
    "load_policy_bundle",
    "load_lexicon_bundle",
    "validate_all_text_level",
    "validate_all_concept_level",
    "score_overall",
    # Phase 2: Semantic Layer
    "ConceptRegistry",
    "load_concept_registry",
    "get_registry",
    "ConceptMapper",
    "load_concept_mapping",
    "get_mapper",
    "RelationsGraph",
    "load_relations_graph",
    "get_graph",
    "Lexicon",
    "load_lexicon",
    "get_lexicon",
    # Phase 4: Repair Loop
    "PatchPlan",
    "create_patch_plan",
    "apply_repair",
    "apply_repairs",
]
