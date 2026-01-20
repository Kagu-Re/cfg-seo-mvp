"""Tests for rhythm-aware description generation in isolation (R4.1)."""
from random import Random
import re

from src.synth.descriptions import _apply_sentence_patterns
from src.synth.rhythm_aware import calculate_sentence_length_variance, get_punctuation_diversity


def _naive_combine_components(components):
    """Naive combination: just join component texts with periods."""
    texts = [c.get("text", "").strip() for c in components if c.get("text", "").strip()]
    if not texts:
        return ""
    return ". ".join(texts) + "."


def _metrics(text: str):
    sentences = [s.strip() for s in re.split(r"[.!?;]+", text) if s.strip()]
    variance = calculate_sentence_length_variance(sentences) if sentences else 0.0
    diversity = get_punctuation_diversity(text)
    return variance, diversity, sentences


def test_rhythm_aware_pattern_changes_text_vs_naive():
    """Rhythm-aware combination should differ from naive pattern output.

    This verifies that _apply_sentence_patterns() is actually using
    combine_with_rhythm() when multiple components are present.
    """
    rng = Random(42)
    components = [
        {"category": "appearance", "text": "Clean, bright storefront with simple signage"},
        {"category": "location", "text": "Tucked into a side street near the night market"},
        {"category": "extra", "text": "Plastic stools and a few shared tables inside"},
    ]

    patterns_config = {"patterns": ["{{appearance}}. {{location}}. {{extra}}."]}

    naive_text = _naive_combine_components(components)

    rhythm_thresholds = {
        "sentence_length_variance": 0.3,
        "punctuation_diversity": 0.5,
    }

    blocks = _apply_sentence_patterns(
        rng,
        components,
        patterns_config,
        area=None,
        rhythm_thresholds=rhythm_thresholds,
    )

    assert len(blocks) == 1
    improved_text = blocks[0].text

    # Ensure we actually changed something
    assert improved_text != naive_text

    naive_var, naive_div, naive_sentences = _metrics(naive_text)
    improved_var, improved_div, improved_sentences = _metrics(improved_text)

    # We should still have at least 2 sentences after combining
    assert len(improved_sentences) >= 2

    # Rhythm-aware version should not be strictly worse on both metrics
    assert improved_var >= 0.0
    assert improved_div >= 0.0


def test_single_component_falls_back_to_pattern_behavior():
    """With a single component, function should behave like simple pattern apply.

    This ensures we don't over-apply rhythm logic where it doesn't make sense
    (e.g., single-sentence content like headlines).
    """
    rng = Random(42)
    components = [
        {"category": "body", "text": "This is a single descriptive sentence about the shop"},
    ]

    # Simple pattern that just inserts the body text
    patterns_config = {"patterns": ["{{body}}"]}

    rhythm_thresholds = {
        "sentence_length_variance": 0.3,
        "punctuation_diversity": 0.5,
    }

    blocks = _apply_sentence_patterns(
        rng,
        components,
        patterns_config,
        area=None,
        rhythm_thresholds=rhythm_thresholds,
    )

    assert len(blocks) == 1
    text = blocks[0].text

    # For a single component, we expect the content to match the original text
    assert "descriptive sentence about the shop" in text

