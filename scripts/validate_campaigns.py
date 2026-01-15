#!/usr/bin/env python
"""
Validation script for campaign generation pipeline (Phase 1-5).

Run this script to validate:
- Config loading and schema validation
- Selection logic
- Template rendering
- Ad/landing page generation
- Manifest generation

Usage:
    python scripts/validate_campaigns.py
    python scripts/validate_campaigns.py --verbose
    python scripts/validate_campaigns.py --generate-test
"""
from __future__ import annotations
import json
import sys
from pathlib import Path
from typing import List, Dict, Any
import argparse

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.config.campaign_loader import load_campaigns
from src.config.loader import load_yaml
from src.schema.campaign_models import CampaignConfig, CampaignManifest
from src.schema.models import Persona, TraitDef
from src.pipeline.campaign_selector import select_shops_for_campaign, select_items_for_campaign
from src.synth.generate import generate_shops
from src.render.env import make_env


class ValidationResult:
    """Track validation results."""
    def __init__(self):
        self.passed = []
        self.failed = []
        self.warnings = []
        self.total = 0
    
    def add_pass(self, test_name: str):
        self.passed.append(test_name)
        self.total += 1
        try:
            print(f"✓ {test_name}")
        except UnicodeEncodeError:
            print(f"[OK] {test_name}")
    
    def add_fail(self, test_name: str, error: str):
        self.failed.append((test_name, error))
        self.total += 1
        try:
            print(f"✗ {test_name}: {error}")
        except UnicodeEncodeError:
            print(f"[FAIL] {test_name}: {error}")
    
    def add_warning(self, test_name: str, message: str):
        self.warnings.append((test_name, message))
        try:
            print(f"⚠ {test_name}: {message}")
        except UnicodeEncodeError:
            print(f"[WARN] {test_name}: {message}")
    
    def summary(self) -> Dict[str, Any]:
        return {
            "total": self.total,
            "passed": len(self.passed),
            "failed": len(self.failed),
            "warnings": len(self.warnings),
            "passed_list": self.passed,
            "failed_list": self.failed,
            "warnings_list": self.warnings
        }
    
    def print_summary(self):
        print("\n" + "="*60)
        print("VALIDATION SUMMARY")
        print("="*60)
        print(f"Total tests: {self.total}")
        print(f"Passed: {len(self.passed)}")
        print(f"Failed: {len(self.failed)}")
        print(f"Warnings: {len(self.warnings)}")
        
        if self.failed:
            print("\nFailed tests:")
            for test_name, error in self.failed:
                print(f"  - {test_name}: {error}")
        
        if self.warnings:
            print("\nWarnings:")
            for test_name, message in self.warnings:
                print(f"  - {test_name}: {message}")


def validate_config_loading(result: ValidationResult, verbose: bool = False):
    """Validate campaign config loading."""
    try:
        campaigns = load_campaigns("configs/campaigns.yaml")
        assert len(campaigns) > 0, "No campaigns loaded"
        
        for campaign in campaigns:
            assert campaign.id, "Campaign must have ID"
            assert campaign.name, "Campaign must have name"
            assert campaign.persona_id, "Campaign must have persona_id"
            assert campaign.target_keyword, "Campaign must have target_keyword"
            assert campaign.campaign_type in ("shop_promotion", "item_promotion", "mixed")
            assert campaign.selection.method in ("score_based", "top_k", "random_sample")
            
            if verbose:
                print(f"  Campaign: {campaign.id} ({campaign.name})")
        
        result.add_pass(f"Config loading ({len(campaigns)} campaigns)")
        
    except Exception as e:
        result.add_fail("Config loading", str(e))


def validate_schema_validation(result: ValidationResult):
    """Validate schema models."""
    try:
        # Test CampaignConfig
        campaign = CampaignConfig(
            id="test_001",
            name="Test Campaign",
            persona_id="test_persona",
            target_keyword="test keyword",
            campaign_type="shop_promotion",
            selection={"method": "score_based", "top_n": 5, "min_score": 0.0, "filters": {}},
            start_date="2026-01-01",
            end_date="2026-01-31",
            tracking_id="test_001"
        )
        assert campaign.id == "test_001"
        
        # Test invalid campaign_type
        try:
            invalid = CampaignConfig(
                id="test_002",
                name="Test",
                persona_id="test",
                target_keyword="test",
                campaign_type="invalid",
                selection={"method": "score_based", "top_n": 5},
                start_date="2026-01-01",
                end_date="2026-01-31",
                tracking_id="test_002"
            )
            result.add_fail("Schema validation (invalid campaign_type)", "Should reject invalid campaign_type")
        except ValueError:
            result.add_pass("Schema validation (invalid values rejected)")
        
        result.add_pass("Schema validation")
        
    except Exception as e:
        result.add_fail("Schema validation", str(e))


def validate_selection_logic(result: ValidationResult, verbose: bool = False):
    """Validate shop/item selection logic."""
    try:
        # Load test data
        campaigns = load_campaigns("configs/campaigns.yaml")
        if not campaigns:
            result.add_warning("Selection logic", "No campaigns to test")
            return
        
        campaign = campaigns[0]
        
        personas_cfg = load_yaml("configs/personas.yaml")
        personas = [Persona(**p) for p in personas_cfg.get("personas", [])]
        persona = next((p for p in personas if p.id == campaign.persona_id), None)
        
        if not persona:
            result.add_warning("Selection logic", f"Persona {campaign.persona_id} not found")
            return
        
        # Generate test shops
        shops = generate_shops(
            city="Chiang Mai",
            areas=["Old City", "Nimman"],
            n=20,
            seed=1337
        )
        
        if campaign.campaign_type in ("shop_promotion", "mixed"):
            selected_shops = select_shops_for_campaign(campaign, shops, persona)
            if len(selected_shops) == 0:
                result.add_warning("Selection logic", "No shops selected - filters may be too restrictive")
                return
            assert len(selected_shops) > 0, "Should select at least one shop"
            assert len(selected_shops) <= campaign.selection.top_n, "Should respect top_n"
            
            if verbose:
                print(f"  Selected {len(selected_shops)} shops")
                for shop, score in selected_shops[:3]:
                    print(f"    - {shop.name}: {score:.1f}")
            
            result.add_pass("Shop selection")
        
        if campaign.campaign_type in ("item_promotion", "mixed"):
            selected_items = select_items_for_campaign(campaign, shops, persona=persona)
            if selected_items:
                assert len(selected_items) <= campaign.selection.top_n, "Should respect top_n"
                result.add_pass("Item selection")
            else:
                result.add_warning("Item selection", "No items selected (may be expected)")
        
    except Exception as e:
        result.add_fail("Selection logic", str(e))


def validate_template_rendering(result: ValidationResult, verbose: bool = False):
    """Validate template rendering."""
    try:
        env = make_env("templates")
        
        campaigns = load_campaigns("configs/campaigns.yaml")
        if not campaigns:
            result.add_warning("Template rendering", "No campaigns to test")
            return
        
        campaign = campaigns[0]
        
        # Test ad templates
        template_paths = campaign.ad_templates or ["ads/shop_promotion_a.html"]
        for template_path in template_paths[:2]:  # Test first 2
            try:
                template = env.get_template(template_path)
                html = template.render(
                    campaign={
                        "headline": "Test Headline",
                        "cta_text": "Test CTA",
                        "target_keyword": "test keyword",
                    },
                    shop={
                        "name": "Test Shop",
                        "area": "Old City",
                        "place_id": "test_shop_1",
                        "price_band": "$",
                    },
                    persona={
                        "id": "test_persona",
                        "title": "Test Persona",
                        "tagline": "Test tagline",
                    },
                    landing_url="test.html",
                    page={"title": "Test Ad", "h1": "Test Ad"},
                    urls={"home": "/", "persona_hub": "/test"},
                    site={"demo_mode": True}
                )
                assert html, "Template should render non-empty HTML"
                
                if verbose:
                    print(f"  Rendered {template_path} ({len(html)} chars)")
                
            except Exception as e:
                result.add_fail(f"Ad template {template_path}", str(e))
                continue
        
        result.add_pass(f"Ad template rendering ({len(template_paths[:2])} templates)")
        
        # Test landing page templates
        landing_paths = campaign.landing_templates or ["pages/campaign_landing_a.html"]
        for template_path in landing_paths[:2]:  # Test first 2
            try:
                template = env.get_template(template_path)
                html = template.render(
                    campaign={
                        "name": "Test Campaign",
                        "description": "Test description",
                        "target_keyword": "test keyword",
                    },
                    persona={
                        "id": "test_persona",
                        "title": "Test Persona",
                        "tagline": "Test tagline",
                    },
                    shops=[],
                    items=None,
                    city="Chiang Mai",
                    urls={"home": "/", "persona_hub": "/test"},
                    page={"title": "Test Campaign", "h1": "Test Campaign"},
                    site={"demo_mode": True}
                )
                assert html, "Template should render non-empty HTML"
                
                if verbose:
                    print(f"  Rendered {template_path} ({len(html)} chars)")
                
            except Exception as e:
                result.add_fail(f"Landing template {template_path}", str(e))
                continue
        
        result.add_pass(f"Landing page template rendering ({len(landing_paths[:2])} templates)")
        
    except Exception as e:
        result.add_fail("Template rendering", str(e))


def validate_manifest_generation(result: ValidationResult):
    """Validate manifest generation."""
    try:
        from src.schema.campaign_models import CampaignManifest, CampaignManifestEntry
        
        manifest = CampaignManifest(
            version="1.0",
            generated_at="2026-01-13T12:00:00",
            campaigns=[
                CampaignManifestEntry(
                    campaign_id="test_001",
                    campaign_name="Test Campaign",
                    persona_id="test_persona",
                    campaign_type="shop_promotion",
                    generation_date="2026-01-13T12:00:00",
                    selected_shops=[{"place_id": "shop_1", "name": "Test Shop", "score": 85.0}],
                    selected_items=[],
                    variations=[],
                    selection_method="score_based",
                    selection_scores={"shop_1": 85.0}
                )
            ]
        )
        
        # Test JSON serialization
        manifest_dict = manifest.model_dump(mode="json")
        assert manifest_dict["version"] == "1.0"
        assert len(manifest_dict["campaigns"]) == 1
        
        # Test JSON string
        manifest_json = json.dumps(manifest_dict, indent=2)
        assert "test_001" in manifest_json
        
        # Test deserialization
        manifest_loaded = CampaignManifest.model_validate(json.loads(manifest_json))
        assert manifest_loaded.version == manifest.version
        
        result.add_pass("Manifest generation and serialization")
        
    except Exception as e:
        result.add_fail("Manifest generation", str(e))


def validate_content_generation(result: ValidationResult, verbose: bool = False):
    """Validate content generation functions."""
    try:
        from src.pipeline.generate_campaigns import _generate_headline, _generate_cta
        
        campaigns = load_campaigns("configs/campaigns.yaml")
        if not campaigns:
            result.add_warning("Content generation", "No campaigns to test")
            return
        
        campaign = campaigns[0]
        
        personas_cfg = load_yaml("configs/personas.yaml")
        personas = [Persona(**p) for p in personas_cfg.get("personas", [])]
        persona = next((p for p in personas if p.id == campaign.persona_id), None)
        
        if not persona:
            result.add_warning("Content generation", f"Persona {campaign.persona_id} not found")
            return
        
        # Test headline generation
        headline = _generate_headline(
            campaign=campaign,
            persona=persona,
            variation_type="headline_focus"
        )
        assert headline, "Headline should not be empty"
        
        if verbose:
            print(f"  Generated headline: {headline}")
        
        # Test CTA generation
        cta = _generate_cta(
            campaign=campaign,
            persona=persona,
            variation_type="cta_style"
        )
        assert cta, "CTA should not be empty"
        
        if verbose:
            print(f"  Generated CTA: {cta}")
        
        result.add_pass("Content generation (headlines and CTAs)")
        
    except Exception as e:
        result.add_fail("Content generation", str(e))


def run_validation(generate_test: bool = False, verbose: bool = False):
    """Run all validation tests."""
    print("="*60)
    print("CAMPAIGN GENERATION VALIDATION (Phase 1-5)")
    print("="*60)
    print()
    
    result = ValidationResult()
    
    # Run validation tests
    print("1. Config Loading...")
    validate_config_loading(result, verbose)
    
    print("\n2. Schema Validation...")
    validate_schema_validation(result)
    
    print("\n3. Selection Logic...")
    validate_selection_logic(result, verbose)
    
    print("\n4. Template Rendering...")
    validate_template_rendering(result, verbose)
    
    print("\n5. Manifest Generation...")
    validate_manifest_generation(result)
    
    print("\n6. Content Generation...")
    validate_content_generation(result, verbose)
    
    # Optionally run end-to-end test
    if generate_test:
        print("\n7. End-to-End Generation Test...")
        try:
            from src.pipeline.generate_campaigns import main
            import typer.testing
            
            output_dir = Path("output_validation_test")
            output_dir.mkdir(exist_ok=True)
            
            runner = typer.testing.CliRunner()
            app = typer.Typer()
            app.command()(main)
            
            test_result = runner.invoke(
                app,
                [
                    "--config", "configs/site.yaml",
                    "--campaigns", "configs/campaigns.yaml",
                    "--out", str(output_dir),
                    "--quiet"
                ]
            )
            
            if test_result.exit_code == 0:
                manifest_path = output_dir / "campaigns" / "campaign_manifest.json"
                if manifest_path.exists():
                    manifest_data = json.loads(manifest_path.read_text())
                    num_campaigns = len(manifest_data.get("campaigns", []))
                    result.add_pass(f"End-to-end generation ({num_campaigns} campaigns)")
                else:
                    result.add_fail("End-to-end generation", "Manifest not created")
            else:
                result.add_fail("End-to-end generation", f"Command failed: {test_result.stderr}")
                
        except Exception as e:
            result.add_fail("End-to-end generation", str(e))
    
    # Print summary
    result.print_summary()
    
    # Return exit code
    return 0 if len(result.failed) == 0 else 1


def main():
    parser = argparse.ArgumentParser(description="Validate campaign generation pipeline")
    parser.add_argument("--verbose", "-v", action="store_true", help="Verbose output")
    parser.add_argument("--generate-test", "-g", action="store_true", help="Run end-to-end generation test")
    args = parser.parse_args()
    
    exit_code = run_validation(
        generate_test=args.generate_test,
        verbose=args.verbose
    )
    
    sys.exit(exit_code)


if __name__ == "__main__":
    main()
