"""
Harness data models for semantic vocabulary and policy-guided generation.

These models define the contract between content generators and the harness
validation/scoring system.
"""
from __future__ import annotations
from typing import Dict, List, Optional, Tuple, Any
from pydantic import BaseModel, Field


class PageSpec(BaseModel):
    """Canonical description of a page/ad/email generation request."""
    
    vertical: str  # e.g., "noodles", "restaurants"
    service: str  # e.g., "shop_promotion", "item_promotion"
    offer: str  # e.g., "quiet lunch", "post-gym meal"
    persona_id: str  # ID of persona (references existing Persona)
    intent: str  # e.g., "quiet_lunch", "recovery_meal"
    channel: str  # "landing", "ad", "email"
    locale: str = "en"  # Language/locale code
    
    # Constraints: claims allowed/banned
    constraints: Dict[str, List[str]] = Field(
        default_factory=dict,
        description="Constraints like claims_allowed, claims_banned"
    )
    
    # Optional time window for time-sensitive content
    time_window: Optional[str] = Field(
        default=None,
        description="Optional time window (e.g., 'lunch', 'dinner')"
    )
    
    @property
    def claims_allowed(self) -> List[str]:
        """Get list of allowed claims."""
        return self.constraints.get("claims_allowed", [])
    
    @property
    def claims_banned(self) -> List[str]:
        """Get list of banned claims."""
        return self.constraints.get("claims_banned", [])


class DraftBlock(BaseModel):
    """A structured content block (headline, body, CTA, etc.)."""
    
    block_id: str  # Unique identifier for this block
    block_type: str  # "headline", "body", "cta", "subhead"
    text: str  # The actual text content
    
    # Pattern tags (rhythm primitives - for Phase 2+)
    pattern_tags: List[str] = Field(
        default_factory=list,
        description="Pattern tags like 'cadence_ladder', 'parallelism', etc."
    )
    
    # Concept trace (optional initially - for Phase 2+)
    concept_trace: List[str] = Field(
        default_factory=list,
        description="List of concept_ids used in this block"
    )
    
    # Keyword tags (fallback if concept_trace not available)
    keyword_tags: List[str] = Field(
        default_factory=list,
        description="Keywords used in this block"
    )
    
    # Facts/claims used (for compliance)
    facts_used: List[str] = Field(
        default_factory=list,
        description="Facts or claims used in this block"
    )
    
    @property
    def sentence_count(self) -> int:
        """Get number of sentences in text."""
        # Simple heuristic: count sentence-ending punctuation
        return len([c for c in self.text if c in '.!?'])
    
    @property
    def word_count(self) -> int:
        """Get word count."""
        return len(self.text.split())
    
    @property
    def char_count(self) -> int:
        """Get character count."""
        return len(self.text)


class Warning(BaseModel):
    """A warning signal from validation."""
    
    code: str  # Warning code (e.g., "rendering.keyword_dominance")
    severity: str  # "info", "warn", "error"
    score: float = Field(
        ge=0.0,
        le=1.0,
        description="Severity score (0.0 = perfect, 1.0 = failure)"
    )
    
    # Span information (which block/sentences affected)
    block_id: str  # ID of affected block
    start_sentence: Optional[int] = Field(
        default=None,
        description="Start sentence index (0-based, None = entire block)"
    )
    end_sentence: Optional[int] = Field(
        default=None,
        description="End sentence index (0-based, None = entire block)"
    )
    
    # Human-readable message
    message: str = Field(
        default="",
        description="Human-readable warning message"
    )
    
    # Suggested actions for repair
    suggested_actions: List[str] = Field(
        default_factory=list,
        description="Suggested repair actions"
    )
    
    @property
    def span(self) -> Tuple[str, Optional[int], Optional[int]]:
        """Get span as tuple (block_id, start_sentence, end_sentence)."""
        return (self.block_id, self.start_sentence, self.end_sentence)
    
    def is_error(self) -> bool:
        """Check if this is an error-level warning."""
        return self.severity == "error"
    
    def is_warning(self) -> bool:
        """Check if this is a warning-level warning."""
        return self.severity == "warn"
    
    def is_info(self) -> bool:
        """Check if this is an info-level warning."""
        return self.severity == "info"


class WarningReport(BaseModel):
    """Aggregated warning report for a draft or campaign."""
    
    total_warnings: int = Field(
        default=0,
        description="Total number of warnings"
    )
    
    warnings_by_family: Dict[str, int] = Field(
        default_factory=dict,
        description="Warning counts by family (rendering, rhythm, persuasion, semantic)"
    )
    
    warnings_by_severity: Dict[str, int] = Field(
        default_factory=dict,
        description="Warning counts by severity (error, warn, info)"
    )
    
    top_warnings: List[Warning] = Field(
        default_factory=list,
        description="Top warnings (sorted by severity and score)"
    )
    
    overall_score: float = Field(
        default=1.0,
        ge=0.0,
        le=1.0,
        description="Overall quality score (1.0 = perfect, 0.0 = worst)"
    )
    
    # Per-family scores
    rendering_score: float = Field(
        default=1.0,
        ge=0.0,
        le=1.0,
        description="Rendering quality score"
    )
    
    rhythm_score: float = Field(
        default=1.0,
        ge=0.0,
        le=1.0,
        description="Rhythm quality score"
    )
    
    persuasion_score: float = Field(
        default=1.0,
        ge=0.0,
        le=1.0,
        description="Persuasion balance score"
    )
    
    semantic_score: float = Field(
        default=1.0,
        ge=0.0,
        le=1.0,
        description="Semantic quality score (if concept trace available)"
    )
    
    @property
    def error_count(self) -> int:
        """Get number of error-level warnings."""
        return self.warnings_by_severity.get("error", 0)
    
    @property
    def warn_count(self) -> int:
        """Get number of warning-level warnings."""
        return self.warnings_by_severity.get("warn", 0)
    
    @property
    def info_count(self) -> int:
        """Get number of info-level warnings."""
        return self.warnings_by_severity.get("info", 0)
    
    @property
    def has_errors(self) -> bool:
        """Check if report has any errors."""
        return self.error_count > 0
    
    @property
    def is_acceptable(self) -> bool:
        """Check if warnings are acceptable (no errors, low warning count)."""
        return self.error_count == 0 and self.warn_count <= 5
