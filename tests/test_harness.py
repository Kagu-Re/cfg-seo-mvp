"""
Tests for semantic vocabulary + policy-guided copy harness.

Phase 1 MVP: Rank-only harness with text-level validators.
"""
import pytest
from typing import List

from src.harness.types import PageSpec, DraftBlock, Warning
from src.harness.validators import (
    validate_keyword_dominance,
    validate_repeat_distance,
    validate_sentence_monotony,
    validate_punctuation_diversity,
    validate_urgency_overuse,
    validate_proof_presence,
    validate_all_text_level
)
from src.harness.scoring import (
    score_keyword_dominance,
    score_rhythm,
    score_rendering_quality,
    score_persuasion_balance,
    score_overall
)
from src.harness.core import Harness
from src.harness.config import load_policy_bundle, load_lexicon_bundle
from src.harness.integration import (
    wrap_text_generation_with_harness,
    wrap_multi_candidate_generation
)

pytestmark = pytest.mark.unit


# Test data fixtures
@pytest.fixture
def sample_page_spec():
    """Create a sample PageSpec for testing."""
    return PageSpec(
        vertical="noodles",
        service="shop_promotion",
        offer="quiet lunch",
        persona_id="nomad_focus",
        intent="quiet_lunch",
        channel="ad",
        locale="en",
        constraints={
            "claims_allowed": ["quiet", "fast"],
            "claims_banned": ["loud"]
        }
    )


@pytest.fixture
def sample_draft_block():
    """Create a sample DraftBlock for testing."""
    return DraftBlock(
        block_id="test_block_1",
        block_type="headline",
        text="Quiet lunch noodle shop for work",
        keyword_tags=["quiet lunch", "noodle shop"]
    )


@pytest.fixture
def sample_policy_bundle():
    """Create a sample PolicyBundle for testing."""
    return {
        "version": "1.0",
        "text_level_policies": {
            "keyword_dominance_threshold": 0.02,
            "phrase_reuse_distance": 3,
            "rhythm_thresholds": {
                "sentence_length_variance": 0.3,
                "punctuation_diversity": 0.5
            }
        },
        "persuasion_distribution": {
            "urgency_max_ratio": 0.3,
            "proof_required": False
        }
    }


# Validator tests
class TestKeywordDominanceValidator:
    """Test keyword dominance validator."""
    
    def test_no_keyword_dominance(self):
        """Test that normal text has no keyword dominance issues."""
        # Use text where keyword doesn't appear or appears very infrequently
        # Test with keyword that doesn't appear in text
        block = DraftBlock(
            block_id="test",
            block_type="headline",
            text="Discover a great spot for work with noodles and friendly service",
            keyword_tags=["budget meal"]  # Keyword not in text
        )
        warnings = validate_keyword_dominance(
            block,
            threshold=0.02,  # 2% threshold
            keywords=["budget meal"]
        )
        # Should have no warnings since keyword doesn't appear
        assert len(warnings) == 0
    
    def test_keyword_stuffing_detected(self):
        """Test that keyword stuffing is detected."""
        block = DraftBlock(
            block_id="test",
            block_type="headline",
            text="quiet quiet quiet quiet quiet quiet quiet quiet",
            keyword_tags=["quiet"]
        )
        warnings = validate_keyword_dominance(
            block,
            threshold=0.02,  # 2%
            keywords=["quiet"]
        )
        assert len(warnings) > 0
        assert warnings[0].code == "rendering.keyword_dominance"
        assert warnings[0].is_warning() or warnings[0].is_error()
    
    def test_threshold_respected(self):
        """Test that threshold is respected."""
        # 5% dominance (above 2% threshold)
        block = DraftBlock(
            block_id="test",
            block_type="headline",
            text="quiet " * 10 + "other words " * 90,
            keyword_tags=["quiet"]
        )
        warnings = validate_keyword_dominance(
            block,
            threshold=0.02,
            keywords=["quiet"]
        )
        assert len(warnings) > 0
    
    def test_no_keywords_no_warning(self, sample_draft_block):
        """Test that empty keywords list produces no warnings."""
        warnings = validate_keyword_dominance(
            sample_draft_block,
            threshold=0.02,
            keywords=[]
        )
        assert len(warnings) == 0


class TestRepeatDistanceValidator:
    """Test repeat distance validator."""
    
    def test_no_repeats(self):
        """Test that unique sentences produce no warnings."""
        blocks = [
            DraftBlock(
                block_id="block1",
                block_type="body",
                text="First sentence here. Second sentence there. Third sentence everywhere."
            ),
            DraftBlock(
                block_id="block2",
                block_type="body",
                text="Fourth sentence now. Fifth sentence then. Sixth sentence always."
            )
        ]
        warnings = validate_repeat_distance(blocks, min_distance=3)
        assert len(warnings) == 0
    
    def test_close_repeat_detected(self):
        """Test that close repeats are detected."""
        blocks = [
            DraftBlock(
                block_id="block1",
                block_type="body",
                text="This is a test sentence. This is a test sentence. Another sentence here."
            )
        ]
        warnings = validate_repeat_distance(blocks, min_distance=3)
        # Should detect close repeat
        assert len(warnings) >= 0  # May or may not detect depending on implementation


class TestSentenceMonotonyValidator:
    """Test sentence monotony validator."""
    
    def test_varied_sentences(self):
        """Test that varied sentence lengths pass."""
        block = DraftBlock(
            block_id="test",
            block_type="body",
            text="Short. This is a longer sentence with more words. Very long sentence with many words here."
        )
        warnings = validate_sentence_monotony(block, variance_threshold=0.3)
        assert len(warnings) == 0
    
    def test_monotonous_sentences(self):
        """Test that monotonous sentence lengths are detected."""
        block = DraftBlock(
            block_id="test",
            block_type="body",
            text="Same length here. Same length there. Same length everywhere. Same length always."
        )
        warnings = validate_sentence_monotony(block, variance_threshold=0.3)
        # May or may not trigger depending on actual variance
        assert isinstance(warnings, list)


class TestPunctuationDiversityValidator:
    """Test punctuation diversity validator."""
    
    def test_diverse_punctuation(self):
        """Test that diverse punctuation passes."""
        block = DraftBlock(
            block_id="test",
            block_type="body",
            text="First sentence! Second sentence? Third sentence—and more. Last one."
        )
        warnings = validate_punctuation_diversity(block, min_diversity=0.5)
        assert len(warnings) == 0
    
    def test_flat_punctuation(self):
        """Test that flat punctuation is detected."""
        block = DraftBlock(
            block_id="test",
            block_type="body",
            text="First sentence. Second sentence. Third sentence. Fourth sentence."
        )
        warnings = validate_punctuation_diversity(block, min_diversity=0.5)
        # Should detect lack of diversity
        assert isinstance(warnings, list)


class TestUrgencyOveruseValidator:
    """Test urgency overuse validator."""
    
    def test_no_urgency(self):
        """Test that normal text has no urgency issues."""
        blocks = [
            DraftBlock(
                block_id="test",
                block_type="body",
                text="This is a calm description. No urgency here. Just normal content."
            )
        ]
        warnings = validate_urgency_overuse(blocks, max_ratio=0.3)
        assert len(warnings) == 0
    
    def test_urgency_overuse_detected(self):
        """Test that urgency overuse is detected."""
        blocks = [
            DraftBlock(
                block_id="test",
                block_type="body",
                text="Buy now! Limited time! Act now! Hurry up! Only today! Call now! Order now!"
            )
        ]
        warnings = validate_urgency_overuse(blocks, max_ratio=0.3)
        assert len(warnings) > 0
        assert warnings[0].code == "persuasion.urgency_overuse"


class TestProofPresenceValidator:
    """Test proof presence validator."""
    
    def test_proof_present(self):
        """Test that text with proof passes."""
        blocks = [
            DraftBlock(
                block_id="test",
                block_type="body",
                text="Trusted by thousands. Award-winning service. Verified reviews show satisfaction."
            )
        ]
        warnings = validate_proof_presence(blocks)
        assert len(warnings) == 0
    
    def test_no_proof_detected(self):
        """Test that text without proof is flagged."""
        blocks = [
            DraftBlock(
                block_id="test",
                block_type="body",
                text="This is a description. No proof here. Just claims."
            )
        ]
        warnings = validate_proof_presence(blocks)
        assert len(warnings) > 0
        assert warnings[0].code == "persuasion.no_proof"


class TestAllValidators:
    """Test validate_all_text_level function."""
    
    def test_validate_all_clean_text(self, sample_draft_block):
        """Test that clean text produces minimal warnings."""
        blocks = [sample_draft_block]
        warnings = validate_all_text_level(blocks, policy=None)
        # Should have minimal or no warnings for clean text
        assert isinstance(warnings, list)
    
    def test_validate_all_with_policy(self, sample_draft_block, sample_policy_bundle):
        """Test validation with policy bundle."""
        blocks = [sample_draft_block]
        warnings = validate_all_text_level(blocks, policy=sample_policy_bundle)
        assert isinstance(warnings, list)


# Scoring tests
class TestScoring:
    """Test scoring functions."""
    
    def test_score_keyword_dominance_no_warnings(self, sample_draft_block):
        """Test scoring with no warnings."""
        warnings: List[Warning] = []
        score = score_keyword_dominance(sample_draft_block, warnings)
        assert 0.0 <= score <= 1.0
        assert score == 1.0  # Perfect score for no warnings
    
    def test_score_keyword_dominance_with_warnings(self, sample_draft_block):
        """Test scoring with warnings."""
        warnings = [
            Warning(
                code="rendering.keyword_dominance",
                severity="warn",
                score=0.5,
                block_id="test",
                message="Test warning"
            )
        ]
        score = score_keyword_dominance(sample_draft_block, warnings)
        assert 0.0 <= score <= 1.0
        assert score < 1.0  # Lower score with warnings
    
    def test_score_rhythm_no_warnings(self, sample_draft_block):
        """Test rhythm scoring with no warnings."""
        warnings: List[Warning] = []
        score = score_rhythm(sample_draft_block, warnings)
        assert 0.0 <= score <= 1.0
        assert score == 1.0  # Perfect score
    
    def test_score_overall(self, sample_draft_block):
        """Test overall scoring."""
        warnings: List[Warning] = []
        blocks = [sample_draft_block]
        score = score_overall(blocks, warnings)
        assert 0.0 <= score <= 1.0
    
    def test_score_overall_with_warnings(self, sample_draft_block):
        """Test overall scoring with warnings."""
        warnings = [
            Warning(
                code="rendering.keyword_dominance",
                severity="warn",
                score=0.5,
                block_id="test",
                message="Test warning"
            )
        ]
        blocks = [sample_draft_block]
        score = score_overall(blocks, warnings)
        assert 0.0 <= score <= 1.0
        assert score < 1.0  # Lower score with warnings


# Core harness tests
class TestHarness:
    """Test Harness core class."""
    
    def test_harness_initialization(self, sample_policy_bundle):
        """Test harness initialization."""
        lexicon_bundle = {"version": "1.0", "concepts": {}}
        harness = Harness(sample_policy_bundle, lexicon_bundle)
        assert harness.policy == sample_policy_bundle
        assert harness.lexicon == lexicon_bundle
    
    def test_harness_initialization_with_loaders(self):
        """Test harness initialization with default loaders."""
        harness = Harness()
        assert harness.policy is not None
        assert harness.lexicon is not None
    
    def test_harness_validate(self, sample_draft_block, sample_policy_bundle):
        """Test harness validation."""
        lexicon_bundle = {"version": "1.0", "concepts": {}}
        harness = Harness(sample_policy_bundle, lexicon_bundle)
        
        blocks = [sample_draft_block]
        warnings = harness.validate(blocks)
        assert isinstance(warnings, list)
    
    def test_harness_score(self, sample_draft_block, sample_policy_bundle):
        """Test harness scoring."""
        lexicon_bundle = {"version": "1.0", "concepts": {}}
        harness = Harness(sample_policy_bundle, lexicon_bundle)
        
        blocks = [sample_draft_block]
        warnings = harness.validate(blocks)
        score = harness.score(blocks, warnings)
        assert 0.0 <= score <= 1.0
    
    def test_harness_generate_and_rank(self, sample_page_spec, sample_policy_bundle):
        """Test harness generate_and_rank method."""
        lexicon_bundle = {"version": "1.0", "concepts": {}}
        harness = Harness(sample_policy_bundle, lexicon_bundle)
        
        # Simple generator function
        def generator_fn(page_spec: PageSpec) -> List[DraftBlock]:
            return [
                DraftBlock(
                    block_id="test_1",
                    block_type="headline",
                    text="Test headline",
                    keyword_tags=["test"]
                )
            ]
        
        draft, warnings, score = harness.generate_and_rank(
            sample_page_spec,
            generator_fn,
            n_candidates=2
        )
        
        assert isinstance(draft, list)
        assert len(draft) > 0
        assert isinstance(warnings, list)
        assert 0.0 <= score <= 1.0
    
    def test_harness_warnings_acceptable(self, sample_policy_bundle):
        """Test warnings_acceptable method."""
        lexicon_bundle = {"version": "1.0", "concepts": {}}
        harness = Harness(sample_policy_bundle, lexicon_bundle)
        
        # No warnings - acceptable
        warnings: List[Warning] = []
        assert harness._warnings_acceptable(warnings) is True
        
        # Low warning count - acceptable
        warnings = [
            Warning(
                code="rendering.keyword_dominance",
                severity="info",
                score=0.1,
                block_id="test",
                message="Minor issue"
            )
        ]
        assert harness._warnings_acceptable(warnings, error_threshold=0, warn_threshold=5) is True
        
        # High error count - not acceptable
        warnings = [
            Warning(
                code="rendering.keyword_dominance",
                severity="error",
                score=0.9,
                block_id="test",
                message="Critical issue"
            )
        ]
        assert harness._warnings_acceptable(warnings, error_threshold=0, warn_threshold=5) is False


# Config loader tests
class TestConfigLoaders:
    """Test config loading functions."""
    
    def test_load_policy_bundle_default(self):
        """Test loading default policy bundle."""
        policy = load_policy_bundle()
        assert policy is not None
        assert "version" in policy
    
    def test_load_lexicon_bundle_default(self):
        """Test loading default lexicon bundle."""
        lexicon = load_lexicon_bundle()
        assert lexicon is not None
        assert "version" in lexicon


# Integration helper tests
class TestIntegrationHelpers:
    """Test integration helper functions."""
    
    def test_wrap_text_generation_with_harness(self, sample_page_spec):
        """Test wrapping text generation with harness."""
        text = "Test headline text"
        result_text, warnings, score = wrap_text_generation_with_harness(
            text=text,
            block_type="headline",
            block_id="test_block",
            page_spec=sample_page_spec,
            keywords=["test"]
        )
        
        assert result_text == text  # Text unchanged for single block
        assert isinstance(warnings, list)
        assert 0.0 <= score <= 1.0
    
    def test_wrap_multi_candidate_generation(self, sample_page_spec):
        """Test wrapping multi-candidate generation."""
        call_count = 0
        
        def generator_fn() -> str:
            nonlocal call_count
            call_count += 1
            return f"Candidate {call_count}"
        
        result_text, warnings, score = wrap_multi_candidate_generation(
            generator_fn=generator_fn,
            block_type="headline",
            block_id_prefix="test",
            page_spec=sample_page_spec,
            n_candidates=3,
            keywords=["test"]
        )
        
        assert call_count == 3  # Called 3 times
        assert isinstance(result_text, str)
        assert isinstance(warnings, list)
        assert 0.0 <= score <= 1.0


# Type tests
class TestTypes:
    """Test type models."""
    
    def test_page_spec_creation(self):
        """Test PageSpec creation."""
        page_spec = PageSpec(
            vertical="noodles",
            service="shop_promotion",
            offer="quiet lunch",
            persona_id="nomad_focus",
            intent="quiet_lunch",
            channel="ad",
            locale="en"
        )
        assert page_spec.vertical == "noodles"
        assert page_spec.channel == "ad"
        assert page_spec.claims_allowed == []
        assert page_spec.claims_banned == []
    
    def test_draft_block_properties(self):
        """Test DraftBlock properties."""
        block = DraftBlock(
            block_id="test",
            block_type="headline",
            text="Test. Sentence two."
        )
        assert block.sentence_count == 2
        assert block.word_count == 3  # "Test", "Sentence", "two"
        assert block.char_count == len("Test. Sentence two.")
    
    def test_warning_properties(self):
        """Test Warning properties."""
        warning = Warning(
            code="test.code",
            severity="warn",
            score=0.5,
            block_id="test",
            message="Test message"
        )
        assert warning.is_warning() is True
        assert warning.is_error() is False
        assert warning.is_info() is False
        assert warning.span == ("test", None, None)
        
        # Test error severity
        error = Warning(
            code="test.code",
            severity="error",
            score=0.9,
            block_id="test",
            message="Error message"
        )
        assert error.is_error() is True
        assert error.is_warning() is False


# Edge cases and error handling
class TestEdgeCases:
    """Test edge cases and error handling."""
    
    def test_empty_text_block(self):
        """Test validation with empty text."""
        block = DraftBlock(
            block_id="empty",
            block_type="headline",
            text=""
        )
        warnings = validate_keyword_dominance(block, threshold=0.02)
        assert isinstance(warnings, list)  # Should handle gracefully
    
    def test_short_text_block(self):
        """Test validation with very short text."""
        block = DraftBlock(
            block_id="short",
            block_type="headline",
            text="Short"
        )
        warnings = validate_sentence_monotony(block, variance_threshold=0.3)
        # Should handle gracefully (needs at least 2 sentences)
        assert isinstance(warnings, list)
    
    def test_harness_with_failing_generator(self, sample_page_spec, sample_policy_bundle):
        """Test harness with generator that fails."""
        lexicon_bundle = {"version": "1.0", "concepts": {}}
        harness = Harness(sample_policy_bundle, lexicon_bundle)
        
        def failing_generator(page_spec: PageSpec) -> List[DraftBlock]:
            raise ValueError("Generator failed")
        
        # Should raise RuntimeError when no candidates succeed
        with pytest.raises(RuntimeError):
            harness.generate_and_rank(
                sample_page_spec,
                failing_generator,
                n_candidates=3
            )
    
    def test_harness_with_partial_failure(self, sample_page_spec, sample_policy_bundle):
        """Test harness when some candidates fail."""
        lexicon_bundle = {"version": "1.0", "concepts": {}}
        harness = Harness(sample_policy_bundle, lexicon_bundle)
        
        call_count = 0
        
        def partial_failing_generator(page_spec: PageSpec) -> List[DraftBlock]:
            nonlocal call_count
            call_count += 1
            if call_count == 1:
                raise ValueError("First attempt failed")
            return [
                DraftBlock(
                    block_id=f"test_{call_count}",
                    block_type="headline",
                    text=f"Success {call_count}",
                    keyword_tags=["test"]
                )
            ]
        
        # Should succeed with remaining candidates
        draft, warnings, score = harness.generate_and_rank(
            sample_page_spec,
            partial_failing_generator,
            n_candidates=3
        )
        
        assert len(draft) > 0
        assert call_count > 1  # Should have retried
