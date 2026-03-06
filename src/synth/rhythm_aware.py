"""
Rhythm-aware text generation utilities.

Provides functions to combine text components with rhythm variety:
- Vary sentence lengths
- Add punctuation diversity
- Create natural cadence
"""
from __future__ import annotations
from typing import List, Optional
from random import Random
from collections import Counter
import re


def calculate_sentence_length_variance(sentences: List[str]) -> float:
    """
    Calculate coefficient of variation for sentence lengths.
    
    Args:
        sentences: List of sentence strings (without trailing punctuation)
    
    Returns:
        Coefficient of variation (0.0 = no variance, higher = more variance)
    """
    if len(sentences) < 2:
        return 0.0
    
    lengths = [len(s.split()) for s in sentences if s.strip()]
    if not lengths:
        return 0.0
    
    mean_length = sum(lengths) / len(lengths)
    if mean_length == 0:
        return 0.0
    
    variance = sum((l - mean_length) ** 2 for l in lengths) / len(lengths)
    std_dev = variance ** 0.5
    cv = std_dev / mean_length if mean_length > 0 else 0.0
    
    return cv


def get_punctuation_diversity(text: str) -> float:
    """
    Calculate punctuation diversity ratio.
    
    Args:
        text: Text to analyze
    
    Returns:
        Diversity ratio (0.0 = all same, 1.0 = all different types)
        Calculated as: unique_types / max(total_punct, 1)
    """
    punct_counts = Counter(re.findall(r'[.!?;,:—–-]', text))
    total_punct = sum(punct_counts.values())
    
    if total_punct == 0:
        return 0.0
    
    unique_types = len(punct_counts)
    # Diversity = unique types / total (normalized)
    # Higher ratio = more diverse punctuation
    diversity = unique_types / max(total_punct, 1)
    
    return diversity


def combine_with_rhythm(
    rng: Random,
    components: List[str],
    min_variance: float = 0.3,
    min_punct_diversity: float = 0.5,
    max_attempts: int = 10
) -> str:
    """
    Combine text components with rhythm variety.
    
    Tries different combinations to achieve:
    - Varied sentence lengths (coefficient of variation >= min_variance)
    - Punctuation diversity (diversity >= min_punct_diversity)
    
    Args:
        rng: Random number generator
        components: List of text components to combine
        min_variance: Minimum sentence length variance (default 0.3)
        min_punct_diversity: Minimum punctuation diversity (default 0.5)
        max_attempts: Maximum attempts to find good combination
    
    Returns:
        Combined text with rhythm variety
    """
    if not components:
        return ""
    
    if len(components) == 1:
        return components[0]
    
    # Punctuation options for variety
    punct_options = [".", "!", "?", ";"]
    connectors = [". ", " — ", ", ", " and ", " with "]
    
    best_result = None
    best_score = -1.0
    
    for attempt in range(max_attempts):
        # Shuffle components for variety
        shuffled = components.copy()
        rng.shuffle(shuffled)
        
        # Try different punctuation and connector strategies
        sentences = []
        
        for i, comp in enumerate(shuffled):
            comp = comp.strip()
            if not comp:
                continue
            
            # Remove trailing punctuation
            comp = re.sub(r'[.!?;]+$', '', comp)
            
            # Choose punctuation based on position and randomness
            if i == len(shuffled) - 1:
                # Last sentence: use period
                punct = "."
            elif i == 0 and rng.random() < 0.2:
                # First sentence: occasionally use exclamation
                punct = "!" if rng.random() < 0.3 else "."
            elif rng.random() < 0.15:
                # Occasionally use question mark or semicolon
                punct = rng.choice(["?", ";"]) if rng.random() < 0.5 else "."
            else:
                punct = "."
            
            sentences.append(comp + punct)
        
        # Combine with varied connectors
        combined = ""
        for i, sent in enumerate(sentences):
            if i == 0:
                combined = sent
            else:
                # Vary connectors
                if i == 1 and rng.random() < 0.3:
                    # Second sentence: sometimes use dash or comma
                    connector = rng.choice([" — ", ", "])
                    # If using comma, remove trailing punctuation from previous sentence
                    if ", " in connector:
                        combined = re.sub(r'[.!?;]+$', '', combined)
                else:
                    connector = rng.choice([". ", " "])
                    # Ensure space after period if using period connector
                    if ". " in connector:
                        # Remove any trailing punctuation and add period with space
                        combined = re.sub(r'[.!?;]+$', '', combined) + ". "
                
                combined += connector + sent
        
        # Calculate rhythm metrics
        sentence_list = re.split(r'[.!?;]+', combined)
        sentence_list = [s.strip() for s in sentence_list if s.strip()]
        
        if len(sentence_list) < 2:
            # Single sentence, can't measure variance
            best_result = combined
            break
        
        variance = calculate_sentence_length_variance(sentence_list)
        punct_diversity = get_punctuation_diversity(combined)
        
        # Score: weighted combination of variance and diversity
        score = (variance * 0.6) + (punct_diversity * 0.4)
        
        # Check if meets minimum thresholds
        meets_variance = variance >= min_variance
        meets_diversity = punct_diversity >= min_punct_diversity
        
        if meets_variance and meets_diversity:
            # Found good combination
            return combined
        
        # Track best so far
        if score > best_score:
            best_score = score
            best_result = combined
    
    # Return best result found, or fallback
    if best_result:
        return best_result
    
    # Fallback: simple combination with periods
    return ". ".join(comp.strip() for comp in components if comp.strip()) + "."


def enhance_text_rhythm(
    rng: Random,
    text: str,
    target_variance: float = 0.3,
    target_diversity: float = 0.5
) -> str:
    """
    Enhance existing text to improve rhythm.
    
    Attempts to improve sentence length variance and punctuation diversity
    by adjusting punctuation and sentence structure.
    
    Args:
        rng: Random number generator
        text: Text to enhance
        target_variance: Target sentence length variance
        target_diversity: Target punctuation diversity
    
    Returns:
        Enhanced text with better rhythm (or original if can't improve)
    """
    # Split into sentences
    sentences = re.split(r'[.!?;]+', text)
    sentences = [s.strip() for s in sentences if s.strip()]
    
    if len(sentences) < 2:
        # Can't enhance single sentence
        return text
    
    # Check current metrics
    current_variance = calculate_sentence_length_variance(sentences)
    current_diversity = get_punctuation_diversity(text)
    
    # If already meets targets, return as-is
    if current_variance >= target_variance and current_diversity >= target_diversity:
        return text
    
    # Try to improve by varying punctuation
    punct_map = {
        ".": [".", "!", "?", ";"],
        "!": [".", "!", "?"],
        "?": [".", "?", "!"],
        ";": [".", ";", ","]
    }
    
    # Find sentence boundaries with original punctuation
    parts = re.split(r'([.!?;]+)', text)
    enhanced_parts = []
    
    for i, part in enumerate(parts):
        if re.match(r'^[.!?;]+$', part):
            # This is punctuation
            # Occasionally vary it
            if rng.random() < 0.3 and current_diversity < target_diversity:
                # Try different punctuation
                new_punct = rng.choice(punct_map.get(part[0], [part[0]]))
                enhanced_parts.append(new_punct)
            else:
                enhanced_parts.append(part)
        else:
            enhanced_parts.append(part)
    
    enhanced = "".join(enhanced_parts)
    
    # Check if improved
    enhanced_sentences = [s.strip() for s in re.split(r'[.!?;]+', enhanced) if s.strip()]
    enhanced_variance = calculate_sentence_length_variance(enhanced_sentences)
    enhanced_diversity = get_punctuation_diversity(enhanced)
    
    # Return enhanced if better, otherwise original
    if (enhanced_variance >= current_variance and 
        enhanced_diversity >= current_diversity):
        return enhanced
    
    return text
