"""
Core harness wrapper for content generation.

The harness wraps existing generators with validation, scoring, warnings, and ranking.
"""
from __future__ import annotations
from typing import Callable, List, Dict, Any, Optional, Tuple
import logging

from src.harness.types import PageSpec, DraftBlock, Warning, WarningReport
from src.harness.validators import validate_all_text_level, validate_all_concept_level
from src.harness.scoring import score_overall, score_rendering_quality, score_rhythm, score_persuasion_balance
from src.harness.config import load_policy_bundle, load_lexicon_bundle
from src.harness.warning_codes import get_warning_family
from src.harness.repair import create_patch_plan, apply_repairs

logger = logging.getLogger(__name__)


class Harness:
    """
    Harness wrapper for content generation.
    
    Wraps existing generators with:
    - Validation (text-level, concept-level in Phase 2+)
    - Scoring (0-1 quality scores)
    - Warnings (threshold-based feedback)
    - Ranking (select best from N candidates)
    - Repair loop (optional, Phase 4+)
    """
    
    def __init__(
        self,
        policy_bundle: Optional[Dict[str, Any]] = None,
        lexicon_bundle: Optional[Dict[str, Any]] = None
    ):
        """
        Initialize harness with policy and lexicon bundles.
        
        Args:
            policy_bundle: PolicyBundle dictionary (loads from config if None)
            lexicon_bundle: LexiconBundle dictionary (loads from config if None)
        """
        # Load bundles if not provided
        if policy_bundle is None:
            policy_bundle = load_policy_bundle()
        
        if lexicon_bundle is None:
            lexicon_bundle = load_lexicon_bundle()
        
        self.policy = policy_bundle
        self.lexicon = lexicon_bundle
        
        logger.info(f"Harness initialized (policy: {policy_bundle.get('version', 'unknown')}, "
                   f"lexicon: {lexicon_bundle.get('version', 'unknown')})")
    
    def validate(
        self,
        blocks: List[DraftBlock],
        persona_id: Optional[str] = None
    ) -> List[Warning]:
        """
        Validate draft blocks and return warnings.
        
        Args:
            blocks: List of DraftBlocks to validate
            persona_id: Optional persona ID for concept-level validation (Phase 2)
        
        Returns:
            List of warnings (empty if no issues)
        """
        warnings = []
        
        # Text-level validators (Phase 1)
        text_warnings = validate_all_text_level(blocks, self.policy)
        warnings.extend(text_warnings)
        
        # Concept-level validators (Phase 2)
        concept_warnings = validate_all_concept_level(blocks, self.policy, persona_id)
        warnings.extend(concept_warnings)
        
        return warnings
    
    def score(
        self,
        blocks: List[DraftBlock],
        warnings: List[Warning]
    ) -> float:
        """
        Score draft blocks based on warnings.
        
        Args:
            blocks: List of DraftBlocks to score
            warnings: List of warnings from validation
        
        Returns:
            Overall score 0-1 (higher = better)
        """
        return score_overall(blocks, warnings)
    
    def generate_and_rank(
        self,
        page_spec: PageSpec,
        generator_fn: Callable[[PageSpec], List[DraftBlock]],
        n_candidates: int = 3
    ) -> Tuple[List[DraftBlock], List[Warning], float]:
        """
        Generate N candidates, validate, rank, and return best.
        
        Rank-only mode (MVP): Generate multiple candidates, score each,
        return the best one.
        
        Args:
            page_spec: PageSpec describing generation request
            generator_fn: Function that takes PageSpec and returns List[DraftBlock]
            n_candidates: Number of candidates to generate (default: 3)
        
        Returns:
            Tuple of (best_draft, best_warnings, best_score)
        """
        candidates = []
        
        logger.info(f"Generating {n_candidates} candidates for {page_spec.intent}")
        
        # Generate N candidates
        for i in range(n_candidates):
            try:
                draft = generator_fn(page_spec)
                
                # Validate (pass persona_id for concept-level validation)
                warnings = self.validate(draft, persona_id=page_spec.persona_id)
                
                # Score
                score = self.score(draft, warnings)
                
                candidates.append((draft, warnings, score))
                
                logger.debug(f"Candidate {i+1}/{n_candidates}: score={score:.3f}, "
                           f"warnings={len(warnings)}")
            
            except Exception as e:
                logger.error(f"Error generating candidate {i+1}: {e}")
                # Continue with other candidates
                continue
        
        if not candidates:
            raise RuntimeError(f"Failed to generate any candidates for {page_spec.intent}")
        
        # Rank by score (higher = better)
        candidates.sort(key=lambda x: x[2], reverse=True)
        
        best_draft, best_warnings, best_score = candidates[0]
        
        logger.info(f"Best candidate selected: score={best_score:.3f}, "
                   f"warnings={len(best_warnings)}")
        
        return best_draft, best_warnings, best_score
    
    def generate_with_repair(
        self,
        page_spec: PageSpec,
        generator_fn: Callable[[PageSpec], List[DraftBlock]],
        max_repairs: int = 3,
        error_threshold: int = 0,
        warn_threshold: int = 5
    ) -> Tuple[List[DraftBlock], List[Warning], float, int]:
        """
        Generate content with repair loop (Phase 4).
        
        Process:
        1. Generate initial draft
        2. Validate
        3. If warnings acceptable, return
        4. Create patch plan from warnings
        5. Apply repairs
        6. Re-validate
        7. Repeat up to max_repairs times
        
        Args:
            page_spec: PageSpec describing generation request
            generator_fn: Function that takes PageSpec and returns List[DraftBlock]
            max_repairs: Maximum number of repair passes (default: 3)
            error_threshold: Maximum errors allowed (default: 0)
            warn_threshold: Maximum warnings allowed (default: 5)
        
        Returns:
            Tuple of (final_draft, final_warnings, final_score, repair_passes)
        """
        # Generate initial draft
        logger.info(f"Generating with repair loop for {page_spec.intent} (max {max_repairs} passes)")
        draft = generator_fn(page_spec)
        
        repair_passes = 0
        
        for repair_pass in range(max_repairs):
            # Validate
            warnings = self.validate(draft, persona_id=page_spec.persona_id)
            
            # Check if acceptable
            if self._warnings_acceptable(warnings, error_threshold, warn_threshold):
                logger.info(
                    f"Repair loop complete after {repair_passes} passes: "
                    f"score={self.score(draft, warnings):.3f}, warnings={len(warnings)}"
                )
                break
            
            # Create patch plan
            patch_plans = create_patch_plan(warnings)
            
            if not patch_plans:
                logger.warning("No patch plans generated, stopping repair loop")
                break
            
            logger.info(
                f"Repair pass {repair_passes + 1}/{max_repairs}: "
                f"{len(patch_plans)} blocks to repair, {len(warnings)} warnings"
            )
            
            # Apply repairs
            # Note: This requires a generator function that can accept repair context
            # For now, we'll use a simplified approach that regenerates blocks
            # In practice, this would call the actual generator with repair instructions
            try:
                # Create a repair-aware generator wrapper
                def repair_generator(
                    spec: PageSpec,
                    block_id: Optional[str] = None,
                    block_type: Optional[str] = None,
                    repair_instructions: Optional[List[str]] = None,
                    preserve_concepts: Optional[List[str]] = None,
                    keywords: Optional[List[str]] = None
                ) -> DraftBlock:
                    # For now, just call the original generator and take the first block
                    # In a real implementation, this would pass repair context to the generator
                    blocks = generator_fn(spec)
                    if blocks:
                        # If we have a specific block_id, find it
                        if block_id:
                            matching_block = next(
                                (b for b in blocks if b.block_id == block_id),
                                None
                            )
                            if matching_block:
                                return matching_block
                        # Otherwise return first block of matching type
                        if block_type:
                            matching_block = next(
                                (b for b in blocks if b.block_type == block_type),
                                None
                            )
                            if matching_block:
                                return matching_block
                        return blocks[0]
                    # Fallback: create minimal block
                    return DraftBlock(
                        block_id=block_id or "repaired",
                        block_type=block_type or "body",
                        text="[Repaired block]",
                        keyword_tags=keywords or [],
                        concept_trace=preserve_concepts or []
                    )
                
                draft = apply_repairs(draft, patch_plans, repair_generator, page_spec)
                repair_passes += 1
                
            except Exception as e:
                logger.error(f"Error applying repairs in pass {repair_passes + 1}: {e}")
                # Stop repair loop on error
                break
        
        # Final validation and scoring
        final_warnings = self.validate(draft, persona_id=page_spec.persona_id)
        final_score = self.score(draft, final_warnings)
        
        logger.info(
            f"Repair loop finished: {repair_passes} passes, "
            f"final score={final_score:.3f}, final warnings={len(final_warnings)}"
        )
        
        return draft, final_warnings, final_score, repair_passes
    
    def aggregate_warnings(
        self,
        blocks: List[DraftBlock],
        warnings: List[Warning]
    ) -> WarningReport:
        """
        Aggregate warnings into a report.
        
        Args:
            blocks: List of DraftBlocks that were validated
            warnings: List of warnings from validation
        
        Returns:
            WarningReport with aggregated statistics
        """
        # Count by family
        warnings_by_family: Dict[str, int] = {}
        for warning in warnings:
            family = get_warning_family(warning.code) or "unknown"
            warnings_by_family[family] = warnings_by_family.get(family, 0) + 1
        
        # Count by severity
        warnings_by_severity: Dict[str, int] = {}
        for warning in warnings:
            severity = warning.severity
            warnings_by_severity[severity] = warnings_by_severity.get(severity, 0) + 1
        
        # Get top warnings (sorted by severity: error > warn > info, then by score)
        top_warnings = sorted(
            warnings,
            key=lambda w: (
                0 if w.is_error() else (1 if w.is_warning() else 2),
                -w.score  # Higher score = worse, so negate for descending
            )
        )[:10]  # Top 10
        
        # Calculate per-family scores
        rendering_warnings = [w for w in warnings if get_warning_family(w.code) == "rendering"]
        rhythm_warnings = [w for w in warnings if get_warning_family(w.code) == "rhythm"]
        persuasion_warnings = [w for w in warnings if get_warning_family(w.code) == "persuasion"]
        semantic_warnings = [w for w in warnings if get_warning_family(w.code) == "semantic"]
        
        rendering_score = score_rendering_quality(blocks, rendering_warnings)
        rhythm_score = sum(score_rhythm(block, rhythm_warnings) for block in blocks) / len(blocks) if blocks else 1.0
        persuasion_score = score_persuasion_balance(blocks, persuasion_warnings)
        
        # Semantic score (average of semantic warning scores, inverted)
        if semantic_warnings:
            avg_semantic_warning_score = sum(w.score for w in semantic_warnings) / len(semantic_warnings)
            semantic_score = 1.0 - avg_semantic_warning_score
        else:
            semantic_score = 1.0
        
        # Overall score
        overall_score = score_overall(blocks, warnings)
        
        return WarningReport(
            total_warnings=len(warnings),
            warnings_by_family=warnings_by_family,
            warnings_by_severity=warnings_by_severity,
            top_warnings=top_warnings,
            overall_score=overall_score,
            rendering_score=rendering_score,
            rhythm_score=rhythm_score,
            persuasion_score=persuasion_score,
            semantic_score=semantic_score
        )
    
    def _warnings_acceptable(
        self,
        warnings: List[Warning],
        error_threshold: int = 0,
        warn_threshold: int = 5
    ) -> bool:
        """
        Check if warnings are acceptable (for repair loop in Phase 4+).
        
        Args:
            warnings: List of warnings
            error_threshold: Maximum errors allowed (default: 0)
            warn_threshold: Maximum warnings allowed (default: 5)
        
        Returns:
            True if acceptable, False if needs repair
        """
        error_count = sum(1 for w in warnings if w.is_error())
        warn_count = sum(1 for w in warnings if w.is_warning())
        
        return error_count <= error_threshold and warn_count <= warn_threshold
