"""
Text-level validators for content generation harness.

These validators check rendering quality, rhythm, and persuasion balance
without requiring semantic concept traces.
"""
from __future__ import annotations
import re
import logging
from typing import List, Dict, Optional
from collections import Counter

from src.harness.types import DraftBlock, Warning

logger = logging.getLogger(__name__)
from src.harness.relations import get_graph
from src.harness.concept_registry import get_registry


# Warning codes (text-level)
RENDERING_KEYWORD_DOMINANCE = "rendering.keyword_dominance"
RENDERING_REPEAT_DISTANCE = "rendering.repeat_distance"
RENDERING_DUPLICATE_DENSITY = "rendering.duplicate_density"
RHYTHM_SENTENCE_MONOTONY = "rhythm.sentence_monotony"
RHYTHM_PUNCTUATION_FLAT = "rhythm.punctuation_flat"
PERSUASION_URGENCY_OVERUSE = "persuasion.urgency_overuse"
PERSUASION_NO_PROOF = "persuasion.no_proof"
PERSUASION_MODE_IMBALANCE = "persuasion.mode_imbalance"

# Warning codes (concept-level - Phase 2)
SEMANTIC_CONCEPT_DOMINANCE = "semantic.concept_dominance"
SEMANTIC_MISSING_REQUIRED = "semantic.missing_required"
SEMANTIC_FORBIDDEN_CONCEPT = "semantic.forbidden_concept"
SEMANTIC_CONFLICTING_CONCEPTS = "semantic.conflicting_concepts"
SEMANTIC_CONCEPT_DRIFT = "semantic.concept_drift"


def validate_keyword_dominance(
    block: DraftBlock,
    threshold: float = 0.02,
    keywords: Optional[List[str]] = None
) -> List[Warning]:
    """
    Check if any keyword appears too frequently (keyword stuffing).
    
    Args:
        block: DraftBlock to validate
        threshold: Maximum ratio of any keyword (default 2%)
        keywords: List of keywords to check (uses keyword_tags if None)
    
    Returns:
        List of warnings (empty if no issues)
    """
    warnings = []
    
    # Use keyword_tags if provided, otherwise extract from text
    if keywords is None:
        keywords = block.keyword_tags
    
    if not keywords:
        return warnings
    
    # Tokenize text (simple word split)
    words = re.findall(r'\b\w+\b', block.text.lower())
    if not words:
        return warnings
    
    word_counts = Counter(words)
    total_words = len(words)
    
    # Check each keyword
    for keyword in keywords:
        keyword_lower = keyword.lower()
        keyword_words = keyword_lower.split()
        
        # Count occurrences of keyword phrase
        keyword_count = 0
        for i in range(len(words) - len(keyword_words) + 1):
            if words[i:i+len(keyword_words)] == keyword_words:
                keyword_count += 1
        
        if total_words > 0:
            ratio = keyword_count / total_words
            if ratio > threshold:
                score = min(1.0, ratio / threshold)  # Scale to 0-1
                severity = "error" if ratio > threshold * 2 else "warn"
                
                warnings.append(Warning(
                    code=RENDERING_KEYWORD_DOMINANCE,
                    severity=severity,
                    score=score,
                    block_id=block.block_id,
                    message=f"Keyword '{keyword}' appears {ratio:.1%} of words (threshold: {threshold:.1%})",
                    suggested_actions=[
                        f"Reduce frequency of '{keyword}'",
                        "Use synonyms or related terms",
                        "Spread keyword more naturally"
                    ]
                ))
    
    return warnings


def validate_repeat_distance(
    blocks: List[DraftBlock],
    min_distance: int = 3
) -> List[Warning]:
    """
    Check if phrases are repeated too close together.
    
    Args:
        blocks: List of DraftBlocks to validate
        min_distance: Minimum sentences between repeats (default 3)
    
    Returns:
        List of warnings (empty if no issues)
    """
    warnings = []
    
    # Extract phrases from all blocks (sentences)
    all_sentences = []
    for block in blocks:
        sentences = re.split(r'[.!?]+', block.text)
        for i, sentence in enumerate(sentences):
            if sentence.strip():
                all_sentences.append((block.block_id, i, sentence.strip().lower()))
    
    # Check for repeated phrases (simple 3-word phrases)
    for i, (block_id, sent_idx, sent) in enumerate(all_sentences):
        words = sent.split()
        if len(words) < 3:
            continue
        
        # Check 3-word phrases
        for j in range(len(words) - 2):
            phrase = ' '.join(words[j:j+3])
            
            # Check if this phrase appears again within min_distance
            for k in range(i + 1, min(i + min_distance + 1, len(all_sentences))):
                _, _, other_sent = all_sentences[k]
                if phrase in other_sent:
                    score = 0.7  # Moderate issue
                    warnings.append(Warning(
                        code=RENDERING_REPEAT_DISTANCE,
                        severity="warn",
                        score=score,
                        block_id=block_id,
                        start_sentence=sent_idx,
                        end_sentence=sent_idx,
                        message=f"Phrase '{phrase}' repeated within {k-i} sentences (minimum: {min_distance})",
                        suggested_actions=[
                            "Use synonym or variation",
                            f"Increase distance between uses (minimum {min_distance} sentences)"
                        ]
                    ))
                    break  # Only report first occurrence
    
    return warnings


def validate_sentence_monotony(
    block: DraftBlock,
    variance_threshold: float = 0.3
) -> List[Warning]:
    """
    Check if sentence lengths are too uniform (rhythm issue).
    
    Args:
        block: DraftBlock to validate
        variance_threshold: Minimum coefficient of variation (default 0.3)
    
    Returns:
        List of warnings (empty if no issues)
    """
    warnings = []
    
    # Extract sentence lengths
    sentences = re.split(r'[.!?]+', block.text)
    sentence_lengths = [len(s.split()) for s in sentences if s.strip()]
    
    if len(sentence_lengths) < 2:
        return warnings  # Need at least 2 sentences
    
    # Calculate coefficient of variation
    mean_length = sum(sentence_lengths) / len(sentence_lengths)
    if mean_length == 0:
        return warnings
    
    variance = sum((l - mean_length) ** 2 for l in sentence_lengths) / len(sentence_lengths)
    std_dev = variance ** 0.5
    cv = std_dev / mean_length if mean_length > 0 else 0
    
    if cv < variance_threshold:
        score = 1.0 - (cv / variance_threshold)  # Higher score = worse
        warnings.append(Warning(
            code=RHYTHM_SENTENCE_MONOTONY,
            severity="warn",
            score=score,
            block_id=block.block_id,
            message=f"Sentence lengths too uniform (variance: {cv:.2f}, threshold: {variance_threshold:.2f})",
            suggested_actions=[
                "Vary sentence lengths (short → long → short)",
                "Mix simple and complex sentences",
                "Add cadence variety"
            ]
        ))
    
    return warnings


def validate_punctuation_diversity(
    block: DraftBlock,
    min_diversity: float = 0.5
) -> List[Warning]:
    """
    Check if punctuation is too flat (only periods).
    
    Args:
        block: DraftBlock to validate
        min_diversity: Minimum diversity ratio (default 0.5)
    
    Returns:
        List of warnings (empty if no issues)
    """
    warnings = []
    
    # Count punctuation types
    punct_counts = Counter(re.findall(r'[.!?;,:—–-]', block.text))
    total_punct = sum(punct_counts.values())
    
    if total_punct == 0:
        return warnings  # No punctuation to check
    
    # Calculate diversity (how many types relative to total)
    unique_types = len(punct_counts)
    diversity = unique_types / max(total_punct, 1)
    
    # Check if too many periods (monotonous)
    periods = punct_counts.get('.', 0)
    period_ratio = periods / total_punct if total_punct > 0 else 0
    
    if period_ratio > (1 - min_diversity) or diversity < min_diversity:
        score = 1.0 - diversity  # Higher score = worse
        warnings.append(Warning(
            code=RHYTHM_PUNCTUATION_FLAT,
            severity="info",
            score=score,
            block_id=block.block_id,
            message=f"Punctuation lacks diversity ({unique_types} types, {period_ratio:.1%} periods)",
            suggested_actions=[
                "Use varied punctuation (!, ?, —, ;)",
                "Avoid overusing periods",
                "Add rhythmic punctuation"
            ]
        ))
    
    return warnings


def validate_urgency_overuse(
    blocks: List[DraftBlock],
    max_ratio: float = 0.3
) -> List[Warning]:
    """
    Check if urgency markers are overused.
    
    Args:
        blocks: List of DraftBlocks to validate
        max_ratio: Maximum ratio of urgency markers (default 30%)
    
    Returns:
        List of warnings (empty if no issues)
    """
    warnings = []
    
    # Urgency markers (common urgency words/phrases)
    urgency_patterns = [
        r'\b(urgent|urgently|immediate|immediately|now|today|limited|hurry|act now)\b',
        r'\b(don\'t miss|last chance|only|exclusive|expires|deadline)\b',
        r'\b(buy now|order now|call now|sign up now)\b',
    ]
    
    total_words = 0
    urgency_count = 0
    
    for block in blocks:
        words = re.findall(r'\b\w+\b', block.text.lower())
        total_words += len(words)
        
        for pattern in urgency_patterns:
            matches = re.findall(pattern, block.text.lower())
            urgency_count += len(matches)
    
    if total_words == 0:
        return warnings
    
    ratio = urgency_count / total_words
    
    if ratio > max_ratio:
        score = min(1.0, ratio / max_ratio)  # Scale to 0-1
        severity = "error" if ratio > max_ratio * 1.5 else "warn"
        
        warnings.append(Warning(
            code=PERSUASION_URGENCY_OVERUSE,
            severity=severity,
            score=score,
            block_id=blocks[0].block_id if blocks else "",
            message=f"Urgency markers overused ({ratio:.1%} of words, threshold: {max_ratio:.1%})",
            suggested_actions=[
                "Reduce urgency language",
                "Focus on value rather than urgency",
                "Use urgency sparingly (max 1-2 times)"
            ]
        ))
    
    return warnings


def validate_proof_presence(
    blocks: List[DraftBlock]
) -> List[Warning]:
    """
    Check if proof elements are present (social proof, evidence, etc.).
    
    Args:
        blocks: List of DraftBlocks to validate
    
    Returns:
        List of warnings (empty if proof found)
    """
    warnings = []
    
    # Proof indicators
    proof_patterns = [
        r'\b(case study|testimonial|review|rating|verified|proven|results?|evidence|data)\b',
        r'\b(trusted|recommended|award|certified|guarantee)\b',
        r'\b(customers?|clients?|users?|satisfied|success)\b',
    ]
    
    combined_text = ' '.join(b.text.lower() for b in blocks)
    proof_found = False
    
    for pattern in proof_patterns:
        if re.search(pattern, combined_text):
            proof_found = True
            break
    
    if not proof_found:
        warnings.append(Warning(
            code=PERSUASION_NO_PROOF,
            severity="info",
            score=0.5,
            block_id=blocks[0].block_id if blocks else "",
            message="No proof elements found (case studies, testimonials, evidence)",
            suggested_actions=[
                "Add social proof (testimonials, reviews)",
                "Include evidence (case studies, data)",
                "Mention credibility markers (awards, certifications)"
            ]
        ))
    
    return warnings


def validate_all_text_level(
    blocks: List[DraftBlock],
    policy: Optional[Dict] = None
) -> List[Warning]:
    """
    Run all text-level validators.
    
    Args:
        blocks: List of DraftBlocks to validate
        policy: Policy configuration (optional)
    
    Returns:
        Combined list of all warnings
    """
    warnings = []
    
    # Get policy thresholds
    if policy is None:
        policy = {}
    
    text_policy = policy.get("text_level_policies", {})
    keyword_threshold = text_policy.get("keyword_dominance_threshold", 0.02)
    repeat_distance = text_policy.get("phrase_reuse_distance", 3)
    rhythm_variance = text_policy.get("rhythm_thresholds", {}).get("sentence_length_variance", 0.3)
    punct_diversity = text_policy.get("rhythm_thresholds", {}).get("punctuation_diversity", 0.5)
    
    persuasion_policy = policy.get("persuasion_distribution", {})
    urgency_max = persuasion_policy.get("urgency_max_ratio", 0.3)
    
    # Run validators
    for block in blocks:
        # Keyword dominance
        warnings.extend(validate_keyword_dominance(block, keyword_threshold))
        
        # Rhythm validators
        warnings.extend(validate_sentence_monotony(block, rhythm_variance))
        warnings.extend(validate_punctuation_diversity(block, punct_diversity))
    
    # Cross-block validators
    warnings.extend(validate_repeat_distance(blocks, repeat_distance))
    warnings.extend(validate_urgency_overuse(blocks, urgency_max))
    warnings.extend(validate_proof_presence(blocks))
    
    return warnings


# Concept-level validators (Phase 2)
def validate_concept_dominance(
    blocks: List[DraftBlock],
    threshold: float = 0.4
) -> List[Warning]:
    """
    Check if one concept dominates the concept set (overused).
    
    Args:
        blocks: List of DraftBlocks to validate
        threshold: Maximum ratio for any single concept (default 40%)
    
    Returns:
        List of warnings (empty if no issues)
    """
    warnings = []
    
    # Collect all concept IDs from blocks
    all_concepts = []
    for block in blocks:
        if block.concept_trace:
            all_concepts.extend(block.concept_trace)
    
    if not all_concepts:
        return warnings  # No concept trace available
    
    # Count concept occurrences
    from collections import Counter
    concept_counts = Counter(all_concepts)
    total_concepts = len(all_concepts)
    
    if total_concepts == 0:
        return warnings
    
    # Check each concept
    for concept_id, count in concept_counts.items():
        ratio = count / total_concepts
        if ratio > threshold:
            score = min(1.0, ratio / threshold)  # Scale to 0-1
            severity = "error" if ratio > threshold * 1.5 else "warn"
            
            warnings.append(Warning(
                code=SEMANTIC_CONCEPT_DOMINANCE,
                severity=severity,
                score=score,
                block_id=blocks[0].block_id if blocks else "",
                message=f"Concept '{concept_id}' dominates concept set ({ratio:.1%} of concepts, threshold: {threshold:.1%})",
                suggested_actions=[
                    f"Reduce frequency of '{concept_id}'",
                    "Use more diverse concepts",
                    "Balance concept distribution"
                ]
            ))
    
    return warnings


def validate_required_concepts(
    blocks: List[DraftBlock],
    required_concepts: List[str],
    persona_id: Optional[str] = None
) -> List[Warning]:
    """
    Check if required concepts are present.
    
    Args:
        blocks: List of DraftBlocks to validate
        required_concepts: List of required concept IDs
        persona_id: Optional persona ID (used to get required concepts from relations)
    
    Returns:
        List of warnings (empty if all required concepts present)
    """
    warnings = []
    
    if not required_concepts:
        return warnings
    
    # Collect all concept IDs from blocks
    all_concepts = set()
    for block in blocks:
        if block.concept_trace:
            all_concepts.update(block.concept_trace)
    
    # If persona provided, get required concepts from relations
    if persona_id:
        try:
            graph = get_graph()
            persona_concept = f"persona.{persona_id}"
            required_from_persona = graph.get_required_concepts(persona_concept)
            required_concepts = list(set(required_concepts + required_from_persona))
        except Exception:
            pass  # Fallback to provided required_concepts
    
    # Check for missing required concepts
    missing = set(required_concepts) - all_concepts
    
    if missing:
        score = len(missing) / len(required_concepts)  # Ratio of missing
        warnings.append(Warning(
            code=SEMANTIC_MISSING_REQUIRED,
            severity="error" if score > 0.5 else "warn",
            score=score,
            block_id=blocks[0].block_id if blocks else "",
            message=f"Missing required concepts: {', '.join(missing)}",
            suggested_actions=[
                f"Add missing concepts: {', '.join(missing)}",
                "Ensure all required concepts are present in concept_trace"
            ]
        ))
    
    return warnings


def validate_forbidden_concepts(
    blocks: List[DraftBlock],
    forbidden_concepts: List[str]
) -> List[Warning]:
    """
    Check if forbidden concepts are absent.
    
    Args:
        blocks: List of DraftBlocks to validate
        forbidden_concepts: List of forbidden concept IDs
    
    Returns:
        List of warnings (empty if no forbidden concepts present)
    """
    warnings = []
    
    if not forbidden_concepts:
        return warnings
    
    # Collect all concept IDs from blocks
    all_concepts = set()
    for block in blocks:
        if block.concept_trace:
            all_concepts.update(block.concept_trace)
    
    # Check for forbidden concepts
    found_forbidden = set(forbidden_concepts) & all_concepts
    
    if found_forbidden:
        score = len(found_forbidden) / len(forbidden_concepts)  # Ratio of found
        warnings.append(Warning(
            code=SEMANTIC_FORBIDDEN_CONCEPT,
            severity="error",
            score=score,
            block_id=blocks[0].block_id if blocks else "",
            message=f"Forbidden concepts found: {', '.join(found_forbidden)}",
            suggested_actions=[
                f"Remove forbidden concepts: {', '.join(found_forbidden)}",
                "Replace with allowed alternatives"
            ]
        ))
    
    return warnings


def validate_conflicting_concepts(
    blocks: List[DraftBlock]
) -> List[Warning]:
    """
    Check for conflicting concepts (cannot_coexist violations).
    
    Args:
        blocks: List of DraftBlocks to validate
    
    Returns:
        List of warnings (empty if no conflicts)
    """
    warnings = []
    
    # Collect all concept IDs from blocks
    all_concepts = list(set())
    for block in blocks:
        if block.concept_trace:
            all_concepts.extend(block.concept_trace)
    
    if not all_concepts:
        return warnings  # No concept trace available
    
    # Check for conflicts using relations graph
    try:
        graph = get_graph()
        conflicts = graph.validate_concept_set(all_concepts)
        
        if conflicts:
            for conflict_msg in conflicts:
                warnings.append(Warning(
                    code=SEMANTIC_CONFLICTING_CONCEPTS,
                    severity="error",
                    score=0.8,
                    block_id=blocks[0].block_id if blocks else "",
                    message=conflict_msg,
                    suggested_actions=[
                        "Remove one of the conflicting concepts",
                        "Use alternative non-conflicting concepts"
                    ]
                ))
    except Exception as e:
        logger.warning(f"Could not check concept conflicts: {e}")
    
    return warnings


def validate_concept_drift(
    blocks: List[DraftBlock],
    persona_id: Optional[str] = None
) -> List[Warning]:
    """
    Check if concepts stay within expected cluster (no drift).
    
    Args:
        blocks: List of DraftBlocks to validate
        persona_id: Optional persona ID (used to determine expected concept cluster)
    
    Returns:
        List of warnings (empty if concepts stay in cluster)
    """
    warnings = []
    
    # Collect all concept IDs from blocks
    all_concepts = set()
    for block in blocks:
        if block.concept_trace:
            all_concepts.update(block.concept_trace)
    
    if not all_concepts:
        return warnings  # No concept trace available
    
    # If persona provided, check concepts are related to persona
    if persona_id:
        try:
            graph = get_graph()
            persona_concept = f"persona.{persona_id}"
            related_concepts = set(graph.get_related_concepts(persona_concept))
            
            # Check for concepts not related to persona
            unrelated = all_concepts - related_concepts - {persona_concept}
            
            if unrelated:
                # Only warn if significant drift (>30% unrelated)
                drift_ratio = len(unrelated) / len(all_concepts)
                if drift_ratio > 0.3:
                    score = drift_ratio
                    warnings.append(Warning(
                        code=SEMANTIC_CONCEPT_DRIFT,
                        severity="warn",
                        score=score,
                        block_id=blocks[0].block_id if blocks else "",
                        message=f"Concept drift detected: {len(unrelated)} concepts not related to persona ({drift_ratio:.1%})",
                        suggested_actions=[
                            f"Remove or replace unrelated concepts: {', '.join(list(unrelated)[:3])}",
                            "Ensure concepts align with persona requirements"
                        ]
                    ))
        except Exception as e:
            logger.warning(f"Could not check concept drift: {e}")
    
    return warnings


def validate_all_concept_level(
    blocks: List[DraftBlock],
    policy: Optional[Dict] = None,
    persona_id: Optional[str] = None
) -> List[Warning]:
    """
    Run all concept-level validators.
    
    Only runs if concept_trace is present in blocks (graceful degradation).
    
    Args:
        blocks: List of DraftBlocks to validate
        policy: Policy configuration (optional)
        persona_id: Optional persona ID for persona-specific validation
    
    Returns:
        Combined list of all concept-level warnings
    """
    warnings = []
    
    # Check if any block has concept_trace
    has_concept_trace = any(block.concept_trace for block in blocks)
    if not has_concept_trace:
        return warnings  # Graceful degradation - no concept trace available
    
    # Get policy settings
    if policy is None:
        policy = {}
    
    concept_policy = policy.get("concept_level_policies", {})
    dominance_threshold = concept_policy.get("concept_dominance_threshold", 0.4)
    required_concepts = concept_policy.get("required_concepts", [])
    forbidden_concepts = concept_policy.get("forbidden_concepts", [])
    
    # Run concept validators
    warnings.extend(validate_concept_dominance(blocks, dominance_threshold))
    warnings.extend(validate_required_concepts(blocks, required_concepts, persona_id))
    warnings.extend(validate_forbidden_concepts(blocks, forbidden_concepts))
    warnings.extend(validate_conflicting_concepts(blocks))
    warnings.extend(validate_concept_drift(blocks, persona_id))
    
    return warnings
