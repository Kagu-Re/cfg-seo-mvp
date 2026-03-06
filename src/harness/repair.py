"""
Repair system for content generation harness.

Generates patch plans from warnings and applies repairs to improve content quality.
"""
from __future__ import annotations
from typing import List, Dict, Optional, Callable, Any
from dataclasses import dataclass
import logging

from src.harness.types import DraftBlock, Warning, PageSpec
from src.harness.warning_codes import get_warning_family

logger = logging.getLogger(__name__)


@dataclass
class PatchPlan:
    """Plan for repairing a content block."""
    
    block_id: str
    repair_type: str  # "regenerate", "rewrite", "remove"
    instructions: List[str]
    priority: int  # 0 = error, 1 = warn, 2 = info
    warning_codes: List[str]  # Warning codes that triggered this repair
    
    def __lt__(self, other: PatchPlan) -> bool:
        """Sort by priority (lower priority number = higher priority)."""
        if self.priority != other.priority:
            return self.priority < other.priority
        return self.block_id < other.block_id


def create_patch_plan(warnings: List[Warning]) -> List[PatchPlan]:
    """
    Create patch plans from warnings.
    
    Prioritizes repairs:
    1. Errors first (priority 0)
    2. Warnings second (priority 1)
    3. Info last (priority 2)
    
    Groups warnings by block_id to create one patch plan per block.
    
    Args:
        warnings: List of warnings from validation
    
    Returns:
        List of PatchPlan objects, sorted by priority
    """
    # Group warnings by block_id
    warnings_by_block: Dict[str, List[Warning]] = {}
    for warning in warnings:
        block_id = warning.block_id
        if block_id not in warnings_by_block:
            warnings_by_block[block_id] = []
        warnings_by_block[block_id].append(warning)
    
    patch_plans: List[PatchPlan] = []
    
    for block_id, block_warnings in warnings_by_block.items():
        # Determine priority (lowest priority number = highest priority)
        # Error = 0, Warn = 1, Info = 2
        has_error = any(w.is_error() for w in block_warnings)
        has_warn = any(w.is_warning() for w in block_warnings)
        
        if has_error:
            priority = 0
        elif has_warn:
            priority = 1
        else:
            priority = 2
        
        # Determine repair type based on warning codes
        warning_codes = [w.code for w in block_warnings]
        repair_type = _determine_repair_type(warning_codes, block_warnings)
        
        # Generate repair instructions
        instructions = _generate_repair_instructions(block_warnings)
        
        patch_plan = PatchPlan(
            block_id=block_id,
            repair_type=repair_type,
            instructions=instructions,
            priority=priority,
            warning_codes=warning_codes
        )
        patch_plans.append(patch_plan)
    
    # Sort by priority (errors first)
    patch_plans.sort()
    
    return patch_plans


def _determine_repair_type(warning_codes: List[str], warnings: List[Warning]) -> str:
    """
    Determine repair type based on warning codes.
    
    Args:
        warning_codes: List of warning codes
        warnings: List of warnings
    
    Returns:
        Repair type: "regenerate", "rewrite", or "remove"
    """
    # If any error-level warnings, regenerate
    if any(w.is_error() for w in warnings):
        return "regenerate"
    
    # Check for specific warning codes that require regeneration
    critical_codes = [
        "semantic.conflicting_concepts",
        "semantic.forbidden_concept",
        "rendering.duplicate_density",  # High duplicate density needs regeneration
    ]
    
    if any(code in critical_codes for code in warning_codes):
        return "regenerate"
    
    # For most other warnings, rewrite is sufficient
    return "rewrite"


def _generate_repair_instructions(warnings: List[Warning]) -> List[str]:
    """
    Generate human-readable repair instructions from warnings.
    
    Args:
        warnings: List of warnings for a block
    
    Returns:
        List of repair instruction strings
    """
    instructions: List[str] = []
    
    for warning in warnings:
        family = get_warning_family(warning.code) or "unknown"
        code = warning.code
        
        # Generate instruction based on warning code
        if code == "rendering.keyword_dominance":
            instructions.append(
                f"Reduce keyword density (currently {warning.score:.1%}). "
                f"Use more varied vocabulary while maintaining relevance."
            )
        elif code == "rendering.repeat_distance":
            instructions.append(
                f"Increase distance between repeated phrases. "
                f"Current repeat distance is too short."
            )
        elif code == "rendering.duplicate_density":
            instructions.append(
                f"Reduce duplicate content. Current duplicate density is {warning.score:.1%}."
            )
        elif code == "rhythm.sentence_monotony":
            instructions.append(
                f"Vary sentence lengths. Current text has monotonous rhythm."
            )
        elif code == "rhythm.punctuation_flat":
            instructions.append(
                f"Vary punctuation usage. Add more punctuation diversity."
            )
        elif code == "persuasion.urgency_overuse":
            instructions.append(
                f"Reduce urgency language. Current urgency score is {warning.score:.1%}."
            )
        elif code == "persuasion.no_proof":
            instructions.append(
                f"Add proof elements (testimonials, statistics, guarantees)."
            )
        elif code == "semantic.concept_dominance":
            instructions.append(
                f"Balance concept usage. One concept is dominating ({warning.score:.1%})."
            )
        elif code == "semantic.missing_required":
            instructions.append(
                f"Include required concepts: {', '.join(warning.suggested_actions)}"
            )
        elif code == "semantic.forbidden_concept":
            instructions.append(
                f"Remove forbidden concepts: {', '.join(warning.suggested_actions)}"
            )
        elif code == "semantic.conflicting_concepts":
            instructions.append(
                f"Resolve conflicting concepts: {', '.join(warning.suggested_actions)}"
            )
        elif code == "semantic.concept_drift":
            instructions.append(
                f"Maintain concept consistency. Concept drift detected."
            )
        else:
            # Generic instruction
            instructions.append(
                f"Address {family} issue: {warning.message or warning.code}"
            )
    
    return instructions


def apply_repair(
    blocks: List[DraftBlock],
    patch_plan: PatchPlan,
    generator_fn: Callable[[PageSpec, Optional[str], Optional[List[str]]], DraftBlock],
    page_spec: PageSpec,
    original_block: Optional[DraftBlock] = None
) -> DraftBlock:
    """
    Apply a repair to a block based on patch plan.
    
    Args:
        blocks: Current list of blocks
        patch_plan: Patch plan to apply
        generator_fn: Function to generate new block content
        page_spec: Page specification for generation
        original_block: Original block being repaired (if available)
    
    Returns:
        Repaired DraftBlock
    """
    if patch_plan.repair_type == "remove":
        # For remove, return a minimal placeholder block
        # In practice, this might be handled differently
        return DraftBlock(
            block_id=patch_plan.block_id,
            block_type=original_block.block_type if original_block else "body",
            text="[Removed due to quality issues]",
            keyword_tags=original_block.keyword_tags.copy() if original_block else [],
            concept_trace=original_block.concept_trace.copy() if original_block else []
        )
    
    # For regenerate or rewrite, call generator
    # Preserve concept_trace if available
    concept_trace = original_block.concept_trace.copy() if original_block else []
    keyword_tags = original_block.keyword_tags.copy() if original_block else []
    
    # Generate new block
    # Note: generator_fn signature may vary, this is a placeholder
    # In practice, this would call the actual generator with repair context
    new_block = generator_fn(
        page_spec,
        block_id=patch_plan.block_id,
        block_type=original_block.block_type if original_block else "body",
        repair_instructions=patch_plan.instructions,
        preserve_concepts=concept_trace,
        keywords=keyword_tags
    )
    
    # Preserve block_id and block_type
    new_block.block_id = patch_plan.block_id
    if original_block:
        new_block.block_type = original_block.block_type
    
    return new_block


def apply_repairs(
    blocks: List[DraftBlock],
    patch_plans: List[PatchPlan],
    generator_fn: Callable[[PageSpec, Optional[str], Optional[List[str]]], DraftBlock],
    page_spec: PageSpec
) -> List[DraftBlock]:
    """
    Apply multiple patch plans to a list of blocks.
    
    Args:
        blocks: Current list of blocks
        patch_plans: List of patch plans to apply
        generator_fn: Function to generate new block content
        page_spec: Page specification for generation
    
    Returns:
        List of repaired blocks (blocks not in patch_plans are unchanged)
    """
    # Create lookup for blocks
    block_dict = {block.block_id: block for block in blocks}
    
    # Apply repairs
    repaired_blocks = []
    for block in blocks:
        # Find patch plan for this block
        patch_plan = next(
            (p for p in patch_plans if p.block_id == block.block_id),
            None
        )
        
        if patch_plan:
            # Apply repair
            repaired_block = apply_repair(
                blocks,
                patch_plan,
                generator_fn,
                page_spec,
                original_block=block
            )
            repaired_blocks.append(repaired_block)
            logger.info(
                f"Applied {patch_plan.repair_type} repair to block {block.block_id} "
                f"(priority {patch_plan.priority}, {len(patch_plan.instructions)} instructions)"
            )
        else:
            # Keep original block
            repaired_blocks.append(block)
    
    return repaired_blocks
