"""
Tests for repair system (Phase 4).
"""
import pytest
from src.harness.types import DraftBlock, Warning, PageSpec
from src.harness.repair import (
    create_patch_plan,
    PatchPlan,
    apply_repair,
    apply_repairs
)
from src.harness.warning_codes import (
    RENDERING_KEYWORD_DOMINANCE,
    SEMANTIC_CONFLICTING_CONCEPTS,
    PERSUASION_NO_PROOF
)


class TestPatchPlan:
    """Tests for PatchPlan creation."""
    
    def test_create_patch_plan_single_warning(self):
        """Test creating patch plan from single warning."""
        warnings = [
            Warning(
                code=RENDERING_KEYWORD_DOMINANCE,
                severity="warn",
                score=0.8,
                block_id="headline_1",
                message="Keyword density too high"
            )
        ]
        
        plans = create_patch_plan(warnings)
        
        assert len(plans) == 1
        assert plans[0].block_id == "headline_1"
        assert plans[0].priority == 1  # warn priority
        assert plans[0].repair_type == "rewrite"
        assert len(plans[0].instructions) > 0
    
    def test_create_patch_plan_prioritizes_errors(self):
        """Test that errors are prioritized over warnings."""
        warnings = [
            Warning(
                code=RENDERING_KEYWORD_DOMINANCE,
                severity="warn",
                score=0.7,
                block_id="headline_1"
            ),
            Warning(
                code=SEMANTIC_CONFLICTING_CONCEPTS,
                severity="error",
                score=0.9,
                block_id="headline_2"
            )
        ]
        
        plans = create_patch_plan(warnings)
        
        assert len(plans) == 2
        # Error should come first (lower priority number = higher priority)
        assert plans[0].priority == 0  # error
        assert plans[0].block_id == "headline_2"
        assert plans[1].priority == 1  # warn
        assert plans[1].block_id == "headline_1"
    
    def test_create_patch_plan_groups_by_block(self):
        """Test that warnings for same block are grouped."""
        warnings = [
            Warning(
                code=RENDERING_KEYWORD_DOMINANCE,
                severity="warn",
                score=0.7,
                block_id="headline_1"
            ),
            Warning(
                code=PERSUASION_NO_PROOF,
                severity="warn",
                score=0.6,
                block_id="headline_1"
            )
        ]
        
        plans = create_patch_plan(warnings)
        
        # Should have only one plan (both warnings for same block)
        assert len(plans) == 1
        assert plans[0].block_id == "headline_1"
        assert len(plans[0].warning_codes) == 2
        assert len(plans[0].instructions) == 2
    
    def test_create_patch_plan_error_requires_regenerate(self):
        """Test that errors require regeneration."""
        warnings = [
            Warning(
                code=SEMANTIC_CONFLICTING_CONCEPTS,
                severity="error",
                score=0.9,
                block_id="headline_1"
            )
        ]
        
        plans = create_patch_plan(warnings)
        
        assert len(plans) == 1
        assert plans[0].repair_type == "regenerate"


class TestApplyRepair:
    """Tests for applying repairs."""
    
    def test_apply_repair_remove(self):
        """Test applying remove repair."""
        original_block = DraftBlock(
            block_id="headline_1",
            block_type="headline",
            text="Original text",
            keyword_tags=["test"]
        )
        
        patch_plan = PatchPlan(
            block_id="headline_1",
            repair_type="remove",
            instructions=["Remove this block"],
            priority=0,
            warning_codes=["test"]
        )
        
        def dummy_generator(spec, **kwargs):
            return DraftBlock(
                block_id="headline_1",
                block_type="headline",
                text="[Removed]"
            )
        
        page_spec = PageSpec(
            vertical="noodles",
            service="shop_promotion",
            offer="test",
            persona_id="test_persona",
            intent="test_intent",
            channel="ad"
        )
        
        repaired = apply_repair(
            [original_block],
            patch_plan,
            dummy_generator,
            page_spec,
            original_block=original_block
        )
        
        assert repaired.block_id == "headline_1"
        assert "[Removed" in repaired.text
    
    def test_apply_repair_preserves_block_id(self):
        """Test that repair preserves block_id."""
        original_block = DraftBlock(
            block_id="headline_1",
            block_type="headline",
            text="Original",
            keyword_tags=["test"]
        )
        
        patch_plan = PatchPlan(
            block_id="headline_1",
            repair_type="regenerate",
            instructions=["Regenerate"],
            priority=0,
            warning_codes=["test"]
        )
        
        def dummy_generator(spec, **kwargs):
            # Generator might return different block_id
            return DraftBlock(
                block_id="new_id",
                block_type="headline",
                text="New text"
            )
        
        page_spec = PageSpec(
            vertical="noodles",
            service="shop_promotion",
            offer="test",
            persona_id="test_persona",
            intent="test_intent",
            channel="ad"
        )
        
        repaired = apply_repair(
            [original_block],
            patch_plan,
            dummy_generator,
            page_spec,
            original_block=original_block
        )
        
        # Block ID should be preserved from patch_plan
        assert repaired.block_id == "headline_1"


class TestApplyRepairs:
    """Tests for applying multiple repairs."""
    
    def test_apply_repairs_multiple_blocks(self):
        """Test applying repairs to multiple blocks."""
        blocks = [
            DraftBlock(
                block_id="headline_1",
                block_type="headline",
                text="Original headline"
            ),
            DraftBlock(
                block_id="cta_1",
                block_type="cta",
                text="Original CTA"
            )
        ]
        
        patch_plans = [
            PatchPlan(
                block_id="headline_1",
                repair_type="rewrite",
                instructions=["Fix headline"],
                priority=1,
                warning_codes=["test"]
            )
        ]
        
        def dummy_generator(spec, **kwargs):
            block_id = kwargs.get("block_id", "unknown")
            return DraftBlock(
                block_id=block_id,
                block_type="headline" if "headline" in block_id else "cta",
                text=f"Repaired {block_id}"
            )
        
        page_spec = PageSpec(
            vertical="noodles",
            service="shop_promotion",
            offer="test",
            persona_id="test_persona",
            intent="test_intent",
            channel="ad"
        )
        
        repaired_blocks = apply_repairs(blocks, patch_plans, dummy_generator, page_spec)
        
        assert len(repaired_blocks) == 2
        # headline_1 should be repaired
        headline = next(b for b in repaired_blocks if b.block_id == "headline_1")
        assert "Repaired" in headline.text
        # cta_1 should be unchanged
        cta = next(b for b in repaired_blocks if b.block_id == "cta_1")
        assert cta.text == "Original CTA"
    
    def test_apply_repairs_no_plans(self):
        """Test applying repairs when no plans provided."""
        blocks = [
            DraftBlock(
                block_id="headline_1",
                block_type="headline",
                text="Original"
            )
        ]
        
        repaired_blocks = apply_repairs(blocks, [], lambda spec, **kwargs: None, None)
        
        # Should return original blocks unchanged
        assert len(repaired_blocks) == 1
        assert repaired_blocks[0].text == "Original"


class TestRepairLoop:
    """Tests for repair loop in Harness."""
    
    def test_repair_loop_stops_when_acceptable(self):
        """Test that repair loop stops when warnings are acceptable."""
        from src.harness.core import Harness
        from src.harness.types import PageSpec, DraftBlock
        
        harness = Harness()
        
        page_spec = PageSpec(
            vertical="noodles",
            service="shop_promotion",
            offer="test",
            persona_id="test_persona",
            intent="test_intent",
            channel="ad"
        )
        
        # Generator that returns good content (no warnings)
        def good_generator(spec):
            return [
                DraftBlock(
                    block_id="headline_1",
                    block_type="headline",
                    text="Good headline with varied vocabulary"
                )
            ]
        
        draft, warnings, score, passes = harness.generate_with_repair(
            page_spec,
            good_generator,
            max_repairs=3
        )
        
        # Should stop immediately (0 repair passes)
        assert passes == 0
        assert len(draft) > 0
    
    def test_repair_loop_respects_max_passes(self):
        """Test that repair loop respects max_repairs limit."""
        from src.harness.core import Harness
        from src.harness.types import PageSpec, DraftBlock
        
        harness = Harness()
        
        page_spec = PageSpec(
            vertical="noodles",
            service="shop_promotion",
            offer="test",
            persona_id="test_persona",
            intent="test_intent",
            channel="ad"
        )
        
        # Generator that always returns bad content (will trigger repairs)
        call_count = [0]
        def bad_generator(spec):
            call_count[0] += 1
            # Return content with keyword dominance
            return [
                DraftBlock(
                    block_id="headline_1",
                    block_type="headline",
                    text="test test test test test test test test test test",
                    keyword_tags=["test"]
                )
            ]
        
        draft, warnings, score, passes = harness.generate_with_repair(
            page_spec,
            bad_generator,
            max_repairs=2,
            warn_threshold=0  # Very strict, will always need repair
        )
        
        # Should have done at most 2 repair passes
        assert passes <= 2
        assert len(draft) > 0
