"""
Comprehensive test of campaign validation system.
Tests config validation, output validation, and uniqueness checks.
"""
from pathlib import Path
from src.config.campaign_loader import load_campaigns, validate_campaign_config
from src.config.loader import load_yaml
from src.schema.models import Persona
from src.quality.campaign_validation import (
    validate_campaign_output,
    check_campaign_uniqueness,
    validate_campaign_quality
)

print("=" * 70)
print("CAMPAIGN VALIDATION SYSTEM TEST")
print("=" * 70)

# Test 1: Config Validation (C9.1)
print("\n1. CONFIG VALIDATION (C9.1)")
print("-" * 70)

campaigns = load_campaigns("configs/campaigns.yaml")
personas_cfg = load_yaml("configs/personas.yaml")
personas_list = [Persona(**p) for p in personas_cfg.get("personas", [])]
templates_dir = Path("templates")

print(f"Loaded {len(campaigns)} campaigns")
print(f"Loaded {len(personas_list)} personas")

all_config_valid = True
for campaign in campaigns:
    errors = validate_campaign_config(campaign, personas_list, templates_dir)
    if errors:
        all_config_valid = False
        print(f"\n[ERROR] Campaign '{campaign.id}' has validation errors:")
        for err in errors:
            print(f"   - {err}")
    else:
        print(f"[OK] Campaign '{campaign.id}' - Config valid")

if all_config_valid:
    print("\n[OK] All campaign configs are valid!")

# Test 2: Output Validation (C9.2)
print("\n\n2. OUTPUT VALIDATION (C9.2)")
print("-" * 70)

manifest_path = Path("output_test/campaigns/campaign_manifest.json")
campaigns_dir = Path("output_test/campaigns")

if not manifest_path.exists():
    print("[WARN] Manifest not found. Run campaign generation first:")
    print("       python -m src.pipeline.generate_campaigns --out output_test")
else:
    result = validate_campaign_output(manifest_path, campaigns_dir)
    
    print(f"Manifest parseable: {'[OK]' if result['manifest_parseable'] else '[ERROR]'}")
    print(f"Manifest valid: {'[OK]' if result['manifest_valid'] else '[ERROR]'}")
    print(f"All files exist: {'[OK]' if result['all_files_exist'] else '[ERROR]'}")
    
    if result['errors']:
        print(f"\n[ERROR] Found {len(result['errors'])} errors:")
        for err in result['errors'][:5]:
            print(f"   - {err}")
        if len(result['errors']) > 5:
            print(f"   ... and {len(result['errors']) - 5} more")
    else:
        print("[OK] No errors found")
    
    if result['warnings']:
        print(f"\n[WARN] Found {len(result['warnings'])} warnings:")
        for warn in result['warnings'][:3]:
            print(f"   - {warn}")
        if len(result['warnings']) > 3:
            print(f"   ... and {len(result['warnings']) - 3} more")
    
    print(f"\nStatistics:")
    stats = result['stats']
    print(f"   - Total campaigns: {stats.get('total_campaigns', 0)}")
    print(f"   - Total variations: {stats.get('total_variations', 0)}")
    print(f"   - Total files: {stats.get('total_files', 0)}")

# Test 3: Uniqueness Check (C9.3)
print("\n\n3. UNIQUENESS CHECK (C9.3)")
print("-" * 70)

if manifest_path.exists():
    uniqueness = check_campaign_uniqueness(manifest_path, similarity_threshold=0.85)
    
    print(f"Uniqueness check: {'[OK] PASS' if uniqueness['pass'] else '[WARN] ISSUES FOUND'}")
    print(f"Total issues: {uniqueness['total_issues']}")
    
    if uniqueness['issues']:
        print(f"\n[WARN] Found {len(uniqueness['issues'])} similar variation pairs:")
        for issue in uniqueness['issues'][:5]:
            print(f"   - {issue['variation1']} vs {issue['variation2']}")
            print(f"     Similarity: {issue['similarity']:.3f} (threshold: 0.85)")
            print(f"     Campaign: {issue['campaign_id']}")
        if len(uniqueness['issues']) > 5:
            print(f"   ... and {len(uniqueness['issues']) - 5} more pairs")
        
        print("\n[NOTE] Some similarity is expected for template-based content.")
        print("       High similarity (>0.85) may indicate duplicate variations.")
    else:
        print("[OK] All variations are sufficiently unique")
    
    print(f"\nStatistics:")
    stats = uniqueness['stats']
    print(f"   - Variations checked: {stats.get('total_variations_checked', 0)}")
    print(f"   - Similarity threshold: {stats.get('similarity_threshold', 0.85)}")

# Test 4: Combined Quality Check
print("\n\n4. COMBINED QUALITY CHECK")
print("-" * 70)

if manifest_path.exists():
    quality = validate_campaign_quality(manifest_path, campaigns_dir, check_uniqueness=True)
    
    print("Overall Quality Assessment:")
    print(f"   Output validation: {'[OK] PASS' if quality['output_validation']['manifest_valid'] and quality['output_validation']['all_files_exist'] else '[ERROR] FAIL'}")
    print(f"   Uniqueness check: {'[OK] PASS' if quality['uniqueness_check'] and quality['uniqueness_check']['pass'] else '[WARN] ISSUES'}")
    print(f"   Overall: {'[OK] PASS' if quality['overall_pass'] else '[WARN] ISSUES FOUND'}")
    
    if quality['overall_pass']:
        print("\n[SUCCESS] All quality checks passed!")
    else:
        print("\n[WARN] Some quality issues detected. Review warnings above.")

print("\n" + "=" * 70)
print("VALIDATION TEST COMPLETE")
print("=" * 70)
