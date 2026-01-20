"""
Test to verify rhythm and persuasion validators are working.

This script validates the actual headlines from our comparison to see
what warnings are generated, specifically checking for rhythm and persuasion issues.
"""
import json
import time
from pathlib import Path
from typing import Dict, Any, List

from src.harness.core import Harness
from src.harness.types import DraftBlock, Warning
from src.harness.config import load_policy_bundle, load_lexicon_bundle
from src.harness.validators import (
    validate_all_text_level,
    validate_sentence_monotony,
    validate_punctuation_diversity,
    validate_urgency_overuse,
    validate_proof_presence
)
from src.harness.warning_codes import (
    RHYTHM_SENTENCE_MONOTONY,
    RHYTHM_PUNCTUATION_FLAT,
    PERSUASION_URGENCY_OVERUSE,
    PERSUASION_NO_PROOF,
    PERSUASION_MODE_IMBALANCE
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


def test_rhythm_validators():
    """Test rhythm validators on actual headlines."""
    log_debug("debug-session", "run1", "RHYTHM", "test_rhythm_persuasion.py:test_rhythm_validators",
              "Testing rhythm validators")
    
    # Headlines from our comparison
    test_headlines = [
        "Discover Post-Gym High Protein Noodles at River Cart #9",  # Without harness
        "Protein-Rich Post-Gym High Protein Noodles at River Cart #9",  # With harness
        "River Broth #2: Post-Gym High Protein Noodles - easy digestion",  # Without
        "Protein-Rich Post-Gym High Protein Noodles at River Broth #2",  # With
        "Discover Quiet Lunch Noodle Shop at Misty Corner #2",  # Without
        "Misty Corner #2: Quiet Lunch Noodle Shop in Riverside",  # With
    ]
    
    policy = load_policy_bundle()
    
    rhythm_warnings = []
    monotony_warnings = []
    punctuation_warnings = []
    
    for headline in test_headlines:
        block = DraftBlock(
            block_id="test_headline",
            block_type="headline",
            text=headline,
            keyword_tags=[]
        )
        
        # Test sentence monotony (extract threshold from policy)
        variance_threshold = policy.get("text_level_policies", {}).get("rhythm_thresholds", {}).get("sentence_length_variance", 0.3)
        monotony = validate_sentence_monotony(block, variance_threshold)
        if monotony:
            monotony_warnings.extend(monotony)
            log_debug("debug-session", "run1", "RHYTHM", "test_rhythm_persuasion.py:test_rhythm_validators",
                      "Monotony warning detected", {
                          "headline": headline,
                          "warnings": [w.code for w in monotony]
                      })
        
        # Test punctuation diversity (extract threshold from policy)
        punct_diversity = policy.get("text_level_policies", {}).get("rhythm_thresholds", {}).get("punctuation_diversity", 0.5)
        punctuation = validate_punctuation_diversity(block, punct_diversity)
        if punctuation:
            punctuation_warnings.extend(punctuation)
            log_debug("debug-session", "run1", "RHYTHM", "test_rhythm_persuasion.py:test_rhythm_validators",
                      "Punctuation warning detected", {
                          "headline": headline,
                          "warnings": [w.code for w in punctuation]
                      })
        
        # Test general rhythm (via validate_all_text_level)
        all_warnings = validate_all_text_level([block], policy)
        rhythm_all = [w for w in all_warnings if w.code.startswith("rhythm")]
        if rhythm_all:
            rhythm_warnings.extend(rhythm_all)
            log_debug("debug-session", "run1", "RHYTHM", "test_rhythm_persuasion.py:test_rhythm_validators",
                      "Rhythm warning detected", {
                          "headline": headline,
                          "warnings": [w.code for w in rhythm_all]
                      })
    
    return {
        "monotony_warnings": monotony_warnings,
        "punctuation_warnings": punctuation_warnings,
        "rhythm_warnings": rhythm_warnings
    }


def test_persuasion_validators():
    """Test persuasion validators on actual headlines and CTAs."""
    log_debug("debug-session", "run1", "PERSUASION", "test_rhythm_persuasion.py:test_persuasion_validators",
              "Testing persuasion validators")
    
    # Test cases with different persuasion issues
    test_blocks = [
        # Normal CTA
        DraftBlock(
            block_id="cta_1",
            block_type="cta",
            text="Explore River Cart #9",
            keyword_tags=[]
        ),
        # Urgency-heavy CTA
        DraftBlock(
            block_id="cta_2",
            block_type="cta",
            text="Buy now! Limited time! Act fast! Don't wait!",
            keyword_tags=[]
        ),
        # CTA with proof
        DraftBlock(
            block_id="cta_3",
            block_type="cta",
            text="Join 1000+ satisfied customers - Order now",
            keyword_tags=[]
        ),
        # CTA without proof
        DraftBlock(
            block_id="cta_4",
            block_type="cta",
            text="Order now for best results",
            keyword_tags=[]
        ),
    ]
    
    policy = load_policy_bundle()
    
    urgency_warnings = []
    proof_warnings = []
    mode_warnings = []
    
    # Test urgency overuse (takes list of blocks)
    urgency = validate_urgency_overuse(test_blocks, policy.get("persuasion_distribution", {}).get("urgency_max_ratio", 0.3))
    if urgency:
        urgency_warnings.extend(urgency)
        log_debug("debug-session", "run1", "PERSUASION", "test_rhythm_persuasion.py:test_persuasion_validators",
                  "Urgency warning detected", {
                      "warnings": [w.code for w in urgency]
                  })
    
    # Test proof presence (takes list of blocks)
    proof = validate_proof_presence(test_blocks)
    if proof:
        proof_warnings.extend(proof)
        log_debug("debug-session", "run1", "PERSUASION", "test_rhythm_persuasion.py:test_persuasion_validators",
                  "Proof warning detected", {
                      "warnings": [w.code for w in proof]
                  })
    
    # Test persuasion balance via validate_all_text_level
    all_warnings = validate_all_text_level(test_blocks, policy)
    persuasion_all = [w for w in all_warnings if w.code.startswith("persuasion")]
    if persuasion_all:
        mode_warnings.extend(persuasion_all)
        log_debug("debug-session", "run1", "PERSUASION", "test_rhythm_persuasion.py:test_persuasion_validators",
                  "Persuasion warning detected", {
                      "warnings": [w.code for w in persuasion_all]
                  })
    
    return {
        "urgency_warnings": urgency_warnings,
        "proof_warnings": proof_warnings,
        "mode_warnings": mode_warnings
    }


def test_actual_generated_ads():
    """Test validators on actual generated ad content."""
    log_debug("debug-session", "run1", "ACTUAL", "test_rhythm_persuasion.py:test_actual_generated_ads",
              "Testing on actual generated ads")
    
    harness = Harness()
    
    # Read actual ad files
    ad_files = [
        "output_test_with/campaigns/athlete_recovery_post_gym/ads/ad_000_headline_focus_shop_NS-0024.html",
        "output_test_with/campaigns/nomad_focus_quiet_lunch/ads/ad_000_headline_focus_shop_NS-0111.html"
    ]
    
    import re
    results = []
    
    for ad_file in ad_files:
        ad_path = Path(ad_file)
        if not ad_path.exists():
            continue
        
        with open(ad_path, "r", encoding="utf-8") as f:
            content = f.read()
        
        # Extract headline
        headline_match = re.search(r'class="ad-headline"[^>]*>(.*?)</h2>', content, re.DOTALL)
        headline = None
        if headline_match:
            headline = re.sub(r'<[^>]+>', '', headline_match.group(1)).strip()
        
        # Extract CTA
        cta_match = re.search(r'class="cta-button"[^>]*>(.*?)</a>', content, re.DOTALL)
        cta = None
        if cta_match:
            cta = re.sub(r'<[^>]+>', '', cta_match.group(1)).strip()
        
        if headline or cta:
            blocks = []
            if headline:
                blocks.append(DraftBlock(
                    block_id="headline",
                    block_type="headline",
                    text=headline,
                    keyword_tags=[]
                ))
            if cta:
                blocks.append(DraftBlock(
                    block_id="cta",
                    block_type="cta",
                    text=cta,
                    keyword_tags=[]
                ))
            
            if blocks:
                warnings = harness.validate(blocks)
                
                # Categorize warnings
                rhythm_warnings = [w for w in warnings if w.code.startswith("rhythm")]
                persuasion_warnings = [w for w in warnings if w.code.startswith("persuasion")]
                rendering_warnings = [w for w in warnings if w.code.startswith("rendering")]
                
                result = {
                    "file": ad_path.name,
                    "headline": headline,
                    "cta": cta,
                    "total_warnings": len(warnings),
                    "rhythm_warnings": len(rhythm_warnings),
                    "persuasion_warnings": len(persuasion_warnings),
                    "rendering_warnings": len(rendering_warnings),
                    "rhythm_details": [{"code": w.code, "severity": w.severity, "score": w.score} for w in rhythm_warnings],
                    "persuasion_details": [{"code": w.code, "severity": w.severity, "score": w.score} for w in persuasion_warnings]
                }
                
                results.append(result)
                
                log_debug("debug-session", "run1", "ACTUAL", "test_rhythm_persuasion.py:test_actual_generated_ads",
                          "Ad validated", result)
    
    return results


def main():
    """Main test function."""
    print("=" * 70)
    print("RHYTHM & PERSUASION VALIDATOR VERIFICATION")
    print("=" * 70)
    print()
    
    # Clear log file
    if LOG_PATH.exists():
        LOG_PATH.unlink()
    
    log_debug("debug-session", "run1", "MAIN", "test_rhythm_persuasion.py:main",
              "Test started")
    
    # Test 1: Rhythm validators
    print("[TEST 1] Testing Rhythm Validators")
    print("-" * 70)
    rhythm_results = test_rhythm_validators()
    
    print(f"  Monotony warnings: {len(rhythm_results['monotony_warnings'])}")
    print(f"  Punctuation warnings: {len(rhythm_results['punctuation_warnings'])}")
    print(f"  Total rhythm warnings: {len(rhythm_results['rhythm_warnings'])}")
    
    if rhythm_results['monotony_warnings']:
        print(f"\n  [OK] Sentence monotony validator is WORKING")
        for w in rhythm_results['monotony_warnings'][:3]:
            print(f"    - {w.code}: {w.message[:60]}...")
    else:
        print(f"\n  [INFO] No monotony warnings (headlines may be varied enough)")
    
    if rhythm_results['punctuation_warnings']:
        print(f"\n  [OK] Punctuation diversity validator is WORKING")
        for w in rhythm_results['punctuation_warnings'][:3]:
            print(f"    - {w.code}: {w.message[:60]}...")
    else:
        print(f"\n  [INFO] No punctuation warnings (headlines may have good punctuation diversity)")
    
    print()
    
    # Test 2: Persuasion validators
    print("[TEST 2] Testing Persuasion Validators")
    print("-" * 70)
    persuasion_results = test_persuasion_validators()
    
    print(f"  Urgency warnings: {len(persuasion_results['urgency_warnings'])}")
    print(f"  Proof warnings: {len(persuasion_results['proof_warnings'])}")
    print(f"  Mode balance warnings: {len(persuasion_results['mode_warnings'])}")
    
    if persuasion_results['urgency_warnings']:
        print(f"\n  [OK] Urgency overuse validator is WORKING")
        for w in persuasion_results['urgency_warnings'][:3]:
            print(f"    - {w.code}: {w.message[:60]}...")
    else:
        print(f"\n  [INFO] No urgency warnings (test CTAs may not exceed threshold)")
    
    if persuasion_results['proof_warnings']:
        print(f"\n  [OK] Proof presence validator is WORKING")
        for w in persuasion_results['proof_warnings'][:3]:
            print(f"    - {w.code}: {w.message[:60]}...")
    else:
        print(f"\n  [INFO] No proof warnings (proof may not be required or present)")
    
    if persuasion_results['mode_warnings']:
        print(f"\n  [OK] Persuasion mode balance validator is WORKING")
        for w in persuasion_results['mode_warnings'][:3]:
            print(f"    - {w.code}: {w.message[:60]}...")
    
    print()
    
    # Test 3: Actual generated ads
    print("[TEST 3] Testing on Actual Generated Ads")
    print("-" * 70)
    actual_results = test_actual_generated_ads()
    
    for result in actual_results:
        print(f"\n  Ad: {result['file']}")
        print(f"    Headline: {result['headline']}")
        print(f"    CTA: {result['cta']}")
        print(f"    Total warnings: {result['total_warnings']}")
        print(f"    - Rhythm warnings: {result['rhythm_warnings']}")
        print(f"    - Persuasion warnings: {result['persuasion_warnings']}")
        print(f"    - Rendering warnings: {result['rendering_warnings']}")
        
        if result['rhythm_details']:
            print(f"    Rhythm details:")
            for detail in result['rhythm_details']:
                print(f"      - {detail['code']} ({detail['severity']}): score {detail['score']:.3f}")
        
        if result['persuasion_details']:
            print(f"    Persuasion details:")
            for detail in result['persuasion_details']:
                print(f"      - {detail['code']} ({detail['severity']}): score {detail['score']:.3f}")
    
    # Summary
    print(f"\n{'='*70}")
    print("VERIFICATION SUMMARY")
    print(f"{'='*70}")
    
    rhythm_working = (len(rhythm_results['monotony_warnings']) > 0 or 
                     len(rhythm_results['punctuation_warnings']) > 0 or
                     any(r['rhythm_warnings'] > 0 for r in actual_results))
    
    persuasion_working = (len(persuasion_results['urgency_warnings']) > 0 or
                         len(persuasion_results['proof_warnings']) > 0 or
                         any(r['persuasion_warnings'] > 0 for r in actual_results))
    
    print(f"\n[STATUS]")
    print(f"  Rhythm validators: {'WORKING' if rhythm_working else 'NEEDS VERIFICATION'}")
    print(f"  Persuasion validators: {'WORKING' if persuasion_working else 'NEEDS VERIFICATION'}")
    
    if not rhythm_working:
        print(f"\n  [NOTE] Rhythm validators may not be detecting issues because:")
        print(f"    - Headlines are short (single sentence)")
        print(f"    - Headlines may already have good rhythm")
        print(f"    - Validators may need longer text to detect patterns")
    
    if not persuasion_working:
        print(f"\n  [NOTE] Persuasion validators may not be detecting issues because:")
        print(f"    - CTAs may not exceed urgency thresholds")
        print(f"    - Proof may not be required in policy")
        print(f"    - Validators may need more context")
    
    print(f"\n{'='*70}")
    print("[OK] Verification complete!")
    print(f"[LOG] Log file: {LOG_PATH}")
    print(f"{'='*70}")


if __name__ == "__main__":
    main()
