"""
Integration helpers for wrapping existing generators with harness.

Provides utilities to wrap existing generation functions with harness
validation, scoring, and ranking.
"""
from __future__ import annotations
from typing import Callable, List, Dict, Any, Optional, Tuple
import logging

from src.harness.types import PageSpec, DraftBlock, Warning
from src.harness.core import Harness
from src.harness.config import load_policy_bundle, load_lexicon_bundle
from src.harness.concept_mapping import get_mapper

logger = logging.getLogger(__name__)


def wrap_text_generation_with_harness(
    text: str,
    block_type: str,
    block_id: str,
    page_spec: PageSpec,
    harness: Optional[Harness] = None,
    keywords: Optional[List[str]] = None,
    enable_concept_trace: bool = True
) -> Tuple[str, List[Warning], float]:
    """
    Wrap a text generation result with harness validation and scoring.
    
    This is a simple wrapper for Phase 1 MVP that validates and scores
    a single text block. Phase 2: Adds optional concept trace.
    
    Args:
        text: Generated text
        block_type: Block type ("headline", "body", "cta")
        block_id: Unique block identifier
        page_spec: PageSpec describing generation request
        harness: Harness instance (creates one if None)
        keywords: Optional keywords used in generation
        enable_concept_trace: If True, map keywords to concepts (Phase 2)
    
    Returns:
        Tuple of (best_text, warnings, score)
    """
    if harness is None:
        policy_bundle = load_policy_bundle()
        lexicon_bundle = load_lexicon_bundle()
        harness = Harness(policy_bundle, lexicon_bundle)
    
    # Map keywords to concepts (Phase 2)
    concept_trace = []
    if enable_concept_trace and keywords:
        try:
            mapper = get_mapper()
            concept_trace = mapper.map_keywords_to_concepts(keywords)
            
            # Also map persona to concept
            persona_concept = mapper.map_persona(page_spec.persona_id)
            if persona_concept and persona_concept not in concept_trace:
                concept_trace.append(persona_concept)
        except Exception as e:
            logger.warning(f"Could not map keywords to concepts: {e}")
    
    # Create DraftBlock from text
    block = DraftBlock(
        block_id=block_id,
        block_type=block_type,
        text=text,
        keyword_tags=keywords or [],
        concept_trace=concept_trace
    )
    
    # Validate (pass persona_id for concept-level validation)
    warnings = harness.validate([block], persona_id=page_spec.persona_id)
    
    # Score
    score = harness.score([block], warnings)
    
    # For single block, return as-is (no ranking needed)
    return text, warnings, score


def wrap_multi_candidate_generation(
    generator_fn: Callable[[], str],
    block_type: str,
    block_id_prefix: str,
    page_spec: PageSpec,
    n_candidates: int = 3,
    harness: Optional[Harness] = None,
    keywords: Optional[List[str]] = None,
    enable_concept_trace: bool = True
) -> Tuple[str, List[Warning], float]:
    """
    Wrap a generator function with harness ranking.
    
    Generates N candidates, validates each, ranks them, and returns the best.
    Phase 2: Adds optional concept trace.
    
    Args:
        generator_fn: Function that generates text (no args)
        block_type: Block type ("headline", "body", "cta")
        block_id_prefix: Prefix for block IDs
        page_spec: PageSpec describing generation request
        n_candidates: Number of candidates to generate (default: 3)
        harness: Harness instance (creates one if None)
        keywords: Optional keywords used in generation
        enable_concept_trace: If True, map keywords to concepts (Phase 2)
    
    Returns:
        Tuple of (best_text, warnings, score)
    """
    if harness is None:
        policy_bundle = load_policy_bundle()
        lexicon_bundle = load_lexicon_bundle()
        harness = Harness(policy_bundle, lexicon_bundle)
    
    # Map keywords to concepts once (Phase 2)
    concept_trace = []
    if enable_concept_trace and keywords:
        try:
            mapper = get_mapper()
            concept_trace = mapper.map_keywords_to_concepts(keywords)
            
            # Also map persona to concept
            persona_concept = mapper.map_persona(page_spec.persona_id)
            if persona_concept and persona_concept not in concept_trace:
                concept_trace.append(persona_concept)
        except Exception as e:
            logger.warning(f"Could not map keywords to concepts: {e}")
    
    # Generate N candidates
    candidates = []
    for i in range(n_candidates):
        try:
            text = generator_fn()
            
            # Create DraftBlock with concept trace
            block = DraftBlock(
                block_id=f"{block_id_prefix}_{i}",
                block_type=block_type,
                text=text,
                keyword_tags=keywords or [],
                concept_trace=concept_trace.copy()  # Copy for each candidate
            )
            
            # Validate (pass persona_id for concept-level validation)
            warnings = harness.validate([block], persona_id=page_spec.persona_id)
            
            # Score
            score = harness.score([block], warnings)
            
            candidates.append((text, warnings, score))
            
        except Exception as e:
            logger.warning(f"Error generating candidate {i+1}: {e}")
            continue
    
    if not candidates:
        raise RuntimeError(f"Failed to generate any candidates for {block_id_prefix}")
    
    # Rank by score (higher = better)
    candidates.sort(key=lambda x: x[2], reverse=True)
    
    best_text, best_warnings, best_score = candidates[0]
    
    logger.debug(f"Selected best candidate for {block_id_prefix}: "
                f"score={best_score:.3f}, warnings={len(best_warnings)}")
    
    return best_text, best_warnings, best_score
