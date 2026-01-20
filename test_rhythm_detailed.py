"""
Detailed test for rhythm validators with longer text and multiple sentences.
"""
import json
import time
from pathlib import Path
from typing import Dict, Any, List

from src.harness.core import Harness
from src.harness.types import DraftBlock, Warning
from src.harness.config import load_policy_bundle
from src.harness.validators import (
    validate_all_text_level,
    validate_sentence_monotony,
    validate_punctuation_diversity,
)

LOG_PATH = Path(__file__).parent / ".cursor" / "debug.log"


def log_debug(session_id: str, run_id: str, hypothesis_id: str, location: str, 
              message: str, data: Dict[str, Any] = None):
    """Log debug information to file."""
    # #region agent log
    with open(LOG_PATH, "a", encoding="utf-8") as f:
        f.write(json.dumps({
            "sessionId": session_id,
            "runId": run_id,
            "hypothesisId": hypothesis_id,
            "location": location,
            "message": message,
            "data": data or {},
            "timestamp": int(time.time() * 1000)
        }) + "\n")
    # #endregion


def test_rhythm_with_varied_text():
    """Test rhythm validators with text that should trigger warnings."""
    log_debug("debug-session", "run1", "RHYTHM", "test_rhythm_detailed.py:test_rhythm_with_varied_text",
              "Testing rhythm with varied text")
    
    policy = load_policy_bundle()
    
    # Test case 1: Monotonous sentences (all same length)
    monotony_text = "This is a test. This is a test. This is a test. This is a test."
    block1 = DraftBlock(
        block_id="monotony_test",
        block_type="body",
        text=monotony_text,
        keyword_tags=[]
    )
    
    # Test case 2: No punctuation diversity (all periods)
    no_punct_text = "First sentence. Second sentence. Third sentence. Fourth sentence."
    block2 = DraftBlock(
        block_id="punct_test",
        block_type="body",
        text=no_punct_text,
        keyword_tags=[]
    )
    
    # Test case 3: Good rhythm (varied lengths and punctuation)
    good_rhythm_text = "Short. This is a longer sentence with more detail! And here's another? Finally, a varied mix."
    block3 = DraftBlock(
        block_id="good_rhythm",
        block_type="body",
        text=good_rhythm_text,
        keyword_tags=[]
    )
    
    # Test case 4: Single sentence (should not trigger monotony)
    single_sentence = "This is a single sentence that should not trigger monotony warnings."
    block4 = DraftBlock(
        block_id="single",
        block_type="headline",
        text=single_sentence,
        keyword_tags=[]
    )
    
    results = {}
    
    # Test monotony
    variance_threshold = policy.get("text_level_policies", {}).get("rhythm_thresholds", {}).get("sentence_length_variance", 0.3)
    log_debug("debug-session", "run1", "RHYTHM", "test_rhythm_detailed.py:test_rhythm_with_varied_text",
              "Monotony threshold", {"threshold": variance_threshold})
    
    monotony1 = validate_sentence_monotony(block1, variance_threshold)
    monotony2 = validate_sentence_monotony(block2, variance_threshold)
    monotony3 = validate_sentence_monotony(block3, variance_threshold)
    monotony4 = validate_sentence_monotony(block4, variance_threshold)
    
    results["monotony"] = {
        "monotonous_text": len(monotony1) > 0,
        "no_punct_text": len(monotony2) > 0,
        "good_rhythm": len(monotony3) > 0,
        "single_sentence": len(monotony4) > 0,
        "warnings": {
            "monotonous": [w.code for w in monotony1],
            "no_punct": [w.code for w in monotony2],
            "good": [w.code for w in monotony3],
            "single": [w.code for w in monotony4]
        }
    }
    
    log_debug("debug-session", "run1", "RHYTHM", "test_rhythm_detailed.py:test_rhythm_with_varied_text",
              "Monotony results", results["monotony"])
    
    # Test punctuation diversity
    punct_diversity = policy.get("text_level_policies", {}).get("rhythm_thresholds", {}).get("punctuation_diversity", 0.5)
    log_debug("debug-session", "run1", "RHYTHM", "test_rhythm_detailed.py:test_rhythm_with_varied_text",
              "Punctuation threshold", {"threshold": punct_diversity})
    
    punct1 = validate_punctuation_diversity(block1, punct_diversity)
    punct2 = validate_punctuation_diversity(block2, punct_diversity)
    punct3 = validate_punctuation_diversity(block3, punct_diversity)
    punct4 = validate_punctuation_diversity(block4, punct_diversity)
    
    results["punctuation"] = {
        "monotonous_text": len(punct1) > 0,
        "no_punct_text": len(punct2) > 0,
        "good_rhythm": len(punct3) > 0,
        "single_sentence": len(punct4) > 0,
        "warnings": {
            "monotonous": [w.code for w in punct1],
            "no_punct": [w.code for w in punct2],
            "good": [w.code for w in punct3],
            "single": [w.code for w in punct4]
        }
    }
    
    log_debug("debug-session", "run1", "RHYTHM", "test_rhythm_detailed.py:test_rhythm_with_varied_text",
              "Punctuation results", results["punctuation"])
    
    # Test via validate_all_text_level
    all_warnings1 = validate_all_text_level([block1], policy)
    all_warnings2 = validate_all_text_level([block2], policy)
    all_warnings3 = validate_all_text_level([block3], policy)
    
    rhythm_warnings1 = [w for w in all_warnings1 if w.code.startswith("rhythm")]
    rhythm_warnings2 = [w for w in all_warnings2 if w.code.startswith("rhythm")]
    rhythm_warnings3 = [w for w in all_warnings3 if w.code.startswith("rhythm")]
    
    results["all_text_level"] = {
        "monotonous_text": len(rhythm_warnings1),
        "no_punct_text": len(rhythm_warnings2),
        "good_rhythm": len(rhythm_warnings3),
        "warnings": {
            "monotonous": [{"code": w.code, "severity": w.severity, "score": w.score} for w in rhythm_warnings1],
            "no_punct": [{"code": w.code, "severity": w.severity, "score": w.score} for w in rhythm_warnings2],
            "good": [{"code": w.code, "severity": w.severity, "score": w.score} for w in rhythm_warnings3]
        }
    }
    
    log_debug("debug-session", "run1", "RHYTHM", "test_rhythm_detailed.py:test_rhythm_with_varied_text",
              "All text level results", results["all_text_level"])
    
    return results


def main():
    """Main test function."""
    print("=" * 70)
    print("DETAILED RHYTHM VALIDATOR TEST")
    print("=" * 70)
    print()
    
    # Clear log file
    if LOG_PATH.exists():
        LOG_PATH.unlink()
    
    log_debug("debug-session", "run1", "MAIN", "test_rhythm_detailed.py:main",
              "Test started")
    
    results = test_rhythm_with_varied_text()
    
    print("[TEST RESULTS]")
    print("-" * 70)
    
    print("\n[1] Sentence Monotony Test")
    print(f"  Monotonous text (same length): {'DETECTED' if results['monotony']['monotonous_text'] else 'NOT DETECTED'}")
    if results['monotony']['warnings']['monotonous']:
        print(f"    Warnings: {', '.join(results['monotony']['warnings']['monotonous'])}")
    
    print(f"  No punctuation text: {'DETECTED' if results['monotony']['no_punct_text'] else 'NOT DETECTED'}")
    if results['monotony']['warnings']['no_punct']:
        print(f"    Warnings: {', '.join(results['monotony']['warnings']['no_punct'])}")
    
    print(f"  Good rhythm text: {'DETECTED (unexpected)' if results['monotony']['good_rhythm'] else 'NOT DETECTED (expected)'}")
    if results['monotony']['warnings']['good']:
        print(f"    Warnings: {', '.join(results['monotony']['warnings']['good'])}")
    
    print(f"  Single sentence: {'DETECTED (unexpected)' if results['monotony']['single_sentence'] else 'NOT DETECTED (expected)'}")
    if results['monotony']['warnings']['single']:
        print(f"    Warnings: {', '.join(results['monotony']['warnings']['single'])}")
    
    print("\n[2] Punctuation Diversity Test")
    print(f"  Monotonous text: {'DETECTED' if results['punctuation']['monotonous_text'] else 'NOT DETECTED'}")
    if results['punctuation']['warnings']['monotonous']:
        print(f"    Warnings: {', '.join(results['punctuation']['warnings']['monotonous'])}")
    
    print(f"  No punctuation diversity: {'DETECTED' if results['punctuation']['no_punct_text'] else 'NOT DETECTED'}")
    if results['punctuation']['warnings']['no_punct']:
        print(f"    Warnings: {', '.join(results['punctuation']['warnings']['no_punct'])}")
    
    print(f"  Good rhythm text: {'DETECTED (unexpected)' if results['punctuation']['good_rhythm'] else 'NOT DETECTED (expected)'}")
    if results['punctuation']['warnings']['good']:
        print(f"    Warnings: {', '.join(results['punctuation']['warnings']['good'])}")
    
    print("\n[3] Via validate_all_text_level")
    print(f"  Monotonous text: {results['all_text_level']['monotonous_text']} rhythm warnings")
    if results['all_text_level']['warnings']['monotonous']:
        for w in results['all_text_level']['warnings']['monotonous']:
            print(f"    - {w['code']} ({w['severity']}): score {w['score']:.3f}")
    
    print(f"  No punctuation diversity: {results['all_text_level']['no_punct_text']} rhythm warnings")
    if results['all_text_level']['warnings']['no_punct']:
        for w in results['all_text_level']['warnings']['no_punct']:
            print(f"    - {w['code']} ({w['severity']}): score {w['score']:.3f}")
    
    print(f"  Good rhythm text: {results['all_text_level']['good_rhythm']} rhythm warnings (expected: 0)")
    if results['all_text_level']['warnings']['good']:
        for w in results['all_text_level']['warnings']['good']:
            print(f"    - {w['code']} ({w['severity']}): score {w['score']:.3f}")
    
    # Summary
    print(f"\n{'='*70}")
    print("VERIFICATION SUMMARY")
    print(f"{'='*70}")
    
    monotony_working = (results['monotony']['monotonous_text'] or 
                       results['all_text_level']['monotonous_text'] > 0)
    punct_working = (results['punctuation']['no_punct_text'] or
                    results['all_text_level']['no_punct_text'] > 0)
    
    print(f"\n[STATUS]")
    print(f"  Sentence monotony validator: {'WORKING' if monotony_working else 'NOT WORKING'}")
    print(f"  Punctuation diversity validator: {'WORKING' if punct_working else 'NOT WORKING'}")
    
    if not monotony_working and not punct_working:
        print(f"\n  [ISSUE] Rhythm validators are NOT detecting issues even with problematic text.")
        print(f"    This suggests the validators may not be functioning correctly.")
    elif monotony_working or punct_working:
        print(f"\n  [OK] At least one rhythm validator is working.")
        print(f"    Note: Headlines are single sentences, so they won't trigger monotony warnings.")
        print(f"    This is expected behavior - rhythm validators need multiple sentences.")
    
    print(f"\n{'='*70}")
    print("[OK] Test complete!")
    print(f"[LOG] Log file: {LOG_PATH}")
    print(f"{'='*70}")


if __name__ == "__main__":
    main()
