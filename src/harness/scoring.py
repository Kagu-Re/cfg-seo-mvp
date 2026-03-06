"""
Scoring functions for content generation harness.

Scoring functions return values 0-1 where:
- 1.0 = perfect (no issues)
- 0.0 = worst (severe issues)

Scores are calculated from validators and aggregated into overall quality scores.
"""
from __future__ import annotations
from typing import List, Dict, Optional
import math

from src.harness.types import DraftBlock, Warning


def score_keyword_dominance(
    block: DraftBlock,
    warnings: List[Warning]
) -> float:
    """
    Score keyword dominance (1.0 = perfect, 0.0 = severe stuffing).
    
    Args:
        block: DraftBlock to score
        warnings: List of warnings (filters for keyword dominance warnings)
    
    Returns:
        Score 0-1 (higher = better)
    """
    keyword_warnings = [w for w in warnings if w.code == "rendering.keyword_dominance"]
    
    if not keyword_warnings:
        return 1.0  # No issues = perfect score
    
    # Use worst warning score
    worst_score = max(w.score for w in keyword_warnings)
    return 1.0 - worst_score  # Invert (1.0 - issue_score = quality_score)


def score_rhythm(
    block: DraftBlock,
    warnings: List[Warning]
) -> float:
    """
    Score rhythm quality (sentence variety, punctuation diversity).
    
    Args:
        block: DraftBlock to score
        warnings: List of warnings (filters for rhythm warnings)
    
    Returns:
        Score 0-1 (higher = better)
    """
    rhythm_warnings = [
        w for w in warnings
        if w.code in ["rhythm.sentence_monotony", "rhythm.punctuation_flat"]
    ]
    
    if not rhythm_warnings:
        return 1.0  # No issues = perfect score
    
    # Average rhythm warning scores
    avg_score = sum(w.score for w in rhythm_warnings) / len(rhythm_warnings)
    return 1.0 - avg_score  # Invert


def score_rendering_quality(
    blocks: List[DraftBlock],
    warnings: List[Warning]
) -> float:
    """
    Score overall rendering quality (keywords, repeats, duplicates).
    
    Args:
        blocks: List of DraftBlocks to score
        warnings: List of warnings (filters for rendering warnings)
    
    Returns:
        Score 0-1 (higher = better)
    """
    rendering_warnings = [
        w for w in warnings
        if w.code in [
            "rendering.keyword_dominance",
            "rendering.repeat_distance",
            "rendering.duplicate_density"
        ]
    ]
    
    if not rendering_warnings:
        return 1.0  # No issues = perfect score
    
    # Weight errors more heavily
    error_scores = [w.score for w in rendering_warnings if w.is_error()]
    warn_scores = [w.score for w in rendering_warnings if w.is_warning()]
    info_scores = [w.score for w in rendering_warnings if w.is_info()]
    
    # Weighted average (errors 3x, warns 2x, info 1x)
    total_weighted = (
        sum(error_scores) * 3.0 +
        sum(warn_scores) * 2.0 +
        sum(info_scores) * 1.0
    )
    total_weight = (
        len(error_scores) * 3.0 +
        len(warn_scores) * 2.0 +
        len(info_scores) * 1.0
    )
    
    if total_weight == 0:
        return 1.0
    
    avg_score = total_weighted / total_weight
    return 1.0 - avg_score  # Invert


def score_persuasion_balance(
    blocks: List[DraftBlock],
    warnings: List[Warning]
) -> float:
    """
    Score persuasion balance (urgency, proof, mode distribution).
    
    Args:
        blocks: List of DraftBlocks to score
        warnings: List of warnings (filters for persuasion warnings)
    
    Returns:
        Score 0-1 (higher = better)
    """
    persuasion_warnings = [
        w for w in warnings
        if w.code in [
            "persuasion.urgency_overuse",
            "persuasion.no_proof",
            "persuasion.mode_imbalance"
        ]
    ]
    
    if not persuasion_warnings:
        return 1.0  # No issues = perfect score
    
    # Weight errors more heavily
    error_scores = [w.score for w in persuasion_warnings if w.is_error()]
    warn_scores = [w.score for w in persuasion_warnings if w.is_warning()]
    info_scores = [w.score for w in persuasion_warnings if w.is_info()]
    
    # Weighted average
    total_weighted = (
        sum(error_scores) * 3.0 +
        sum(warn_scores) * 2.0 +
        sum(info_scores) * 1.0
    )
    total_weight = (
        len(error_scores) * 3.0 +
        len(warn_scores) * 2.0 +
        len(info_scores) * 1.0
    )
    
    if total_weight == 0:
        return 1.0
    
    avg_score = total_weighted / total_weight
    return 1.0 - avg_score  # Invert


def score_overall(
    blocks: List[DraftBlock],
    warnings: List[Warning],
    weights: Optional[Dict[str, float]] = None
) -> float:
    """
    Calculate overall quality score from all dimensions.
    
    Args:
        blocks: List of DraftBlocks to score
        warnings: List of all warnings
        weights: Optional weights for each dimension (default: equal weights)
    
    Returns:
        Overall score 0-1 (higher = better)
    """
    if weights is None:
        weights = {
            "rendering": 0.3,
            "rhythm": 0.2,
            "persuasion": 0.3,
            "warnings": 0.2  # Penalty for total warnings
        }
    
    # Calculate dimension scores
    rendering_score = score_rendering_quality(blocks, warnings)
    persuasion_score = score_persuasion_balance(blocks, warnings)
    
    # Average rhythm score across blocks
    rhythm_scores = []
    for block in blocks:
        rhythm_scores.append(score_rhythm(block, warnings))
    rhythm_score = sum(rhythm_scores) / len(rhythm_scores) if rhythm_scores else 1.0
    
    # Warning penalty (more warnings = lower score)
    total_warnings = len(warnings)
    error_count = sum(1 for w in warnings if w.is_error())
    warn_count = sum(1 for w in warnings if w.is_warning())
    
    # Penalty function (exponential decay)
    warning_penalty = 0.0
    if error_count > 0:
        warning_penalty += 0.3 * (1 - math.exp(-error_count * 0.5))
    if warn_count > 0:
        warning_penalty += 0.1 * (1 - math.exp(-warn_count * 0.3))
    if total_warnings > 10:
        warning_penalty += 0.1 * min(1.0, (total_warnings - 10) / 20)
    
    warnings_score = 1.0 - warning_penalty
    
    # Weighted average
    overall_score = (
        rendering_score * weights.get("rendering", 0.3) +
        rhythm_score * weights.get("rhythm", 0.2) +
        persuasion_score * weights.get("persuasion", 0.3) +
        warnings_score * weights.get("warnings", 0.2)
    )
    
    # Ensure score is in [0, 1]
    return max(0.0, min(1.0, overall_score))
