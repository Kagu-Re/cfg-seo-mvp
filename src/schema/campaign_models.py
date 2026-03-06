"""
Campaign models for ad and landing page generation.
"""
from __future__ import annotations
from typing import Dict, List, Optional, Any
from datetime import datetime
from pydantic import BaseModel, Field, field_validator, model_validator


class CampaignSelection(BaseModel):
    """Configuration for selecting shops/items for a campaign."""
    method: str  # "score_based", "top_k", "random_sample"
    top_n: int = Field(ge=1, description="Number of items to select")
    min_score: float = Field(default=0.0, ge=0.0, le=100.0, description="Minimum score threshold")
    filters: Dict[str, Any] = Field(default_factory=dict, description="Hard filters (area, price_band, etc.)")
    
    @field_validator("method")
    @classmethod
    def _validate_method(cls, v: str) -> str:
        valid_methods = {"score_based", "top_k", "random_sample"}
        if v not in valid_methods:
            raise ValueError(f"method must be one of {valid_methods}, got '{v}'")
        return v


class ItemSelection(BaseModel):
    """Configuration for selecting items in mixed campaigns."""
    items_per_shop: int = Field(default=1, ge=1, description="Number of items per selected shop")
    prefer_signature: bool = Field(default=False, description="Prefer signature dishes")
    min_item_score: float = Field(default=0.0, ge=0.0, le=100.0, description="Minimum item score threshold")


class ABTestConfig(BaseModel):
    """A/B testing configuration for campaign variations."""
    enabled: bool = Field(default=False, description="Enable A/B testing")
    variations_per_campaign: int = Field(default=1, ge=1, description="Number of variations to generate")
    variation_types: List[str] = Field(default_factory=list, description="Types of variations (headline_focus, cta_style, etc.)")
    
    @field_validator("variation_types")
    @classmethod
    def _validate_variation_types(cls, v: List[str]) -> List[str]:
        valid_types = {"headline_focus", "cta_style", "social_proof", "layout_style"}
        for vt in v:
            if vt not in valid_types:
                raise ValueError(f"variation_type '{vt}' not in valid types: {valid_types}")
        return v


class CampaignConfig(BaseModel):
    """Complete campaign configuration."""
    id: str
    name: str
    persona_id: str
    target_keyword: str
    campaign_type: str  # "shop_promotion", "item_promotion", "mixed"
    
    selection: CampaignSelection
    
    # Optional item selection (for mixed campaigns)
    item_selection: Optional[ItemSelection] = None
    
    ab_test: ABTestConfig = Field(default_factory=lambda: ABTestConfig(enabled=False))
    
    ad_templates: List[str] = Field(default_factory=list, description="Ad template paths")
    landing_templates: List[str] = Field(default_factory=list, description="Landing page template paths")
    
    start_date: str
    end_date: str
    tracking_id: str
    description: Optional[str] = None
    
    @field_validator("campaign_type")
    @classmethod
    def _validate_campaign_type(cls, v: str) -> str:
        valid_types = {"shop_promotion", "item_promotion", "mixed"}
        if v not in valid_types:
            raise ValueError(f"campaign_type must be one of {valid_types}, got '{v}'")
        return v
    
    @model_validator(mode='after')
    def _validate_mixed_campaign(self):
        """Validate that mixed campaigns have item_selection."""
        if self.campaign_type == "mixed" and self.item_selection is None:
            raise ValueError("campaign_type 'mixed' requires item_selection configuration")
        return self


class CampaignVariation(BaseModel):
    """A single campaign variation (ad or landing page)."""
    campaign_id: str
    variation_id: str
    variation_type: str  # "headline_focus", "cta_style", etc.
    template: str  # Template path used
    output_path: str  # Relative output path
    shops: Optional[List[Dict[str, Any]]] = None  # Shop data (for shop_promotion)
    items: Optional[List[Dict[str, Any]]] = None  # Item data (for item_promotion)
    metrics: Optional[Dict[str, float]] = None  # For A/B test results (future)
    is_winner: bool = Field(default=False, description="Whether this is the winning variation")
    headline: Optional[str] = None  # Generated headline for the variation
    cta_text: Optional[str] = None  # Generated CTA text for the variation


class KeywordHistory(BaseModel):
    """Tracks keyword evolution for a campaign."""
    original_keyword: str = Field(description="Original keyword from base campaign")
    winning_keyword: Optional[str] = Field(default=None, description="Winning keyword from traffic simulation")
    added_keywords: List[str] = Field(default_factory=list, description="Fuzzy variations added during optimization")
    optimization_round: int = Field(default=0, description="Optimization iteration (0 = base, 1+ = optimized)")
    
    def get_all_keywords(self) -> List[str]:
        """Get all keywords (original + winning + added)."""
        keywords = [self.original_keyword]
        if self.winning_keyword and self.winning_keyword != self.original_keyword:
            keywords.append(self.winning_keyword)
        keywords.extend(self.added_keywords)
        return list(dict.fromkeys(keywords))  # Preserve order, remove duplicates


class CampaignLineage(BaseModel):
    """Tracks campaign lineage and optimization history."""
    parent_campaign_id: Optional[str] = Field(default=None, description="Parent campaign ID if this is an optimization")
    optimization_round: int = Field(default=0, description="Optimization iteration (0 = base, 1+ = optimized)")
    optimization_date: Optional[str] = Field(default=None, description="Date when optimization was created")
    optimization_reason: Optional[str] = Field(default=None, description="Reason for optimization (e.g., 'traffic_simulation_winners')")
    lineage_path: List[str] = Field(default_factory=list, description="Full lineage path from root campaign")
    
    def get_lineage_depth(self) -> int:
        """Get the depth of the optimization lineage."""
        return len(self.lineage_path)


class CampaignManifestEntry(BaseModel):
    """Entry in campaign manifest tracking all campaigns."""
    campaign_id: str
    campaign_name: str
    persona_id: str
    campaign_type: str
    generation_date: str
    selected_shops: List[Dict[str, Any]] = Field(default_factory=list)
    selected_items: List[Dict[str, Any]] = Field(default_factory=list)
    variations: List[CampaignVariation] = Field(default_factory=list)
    selection_method: str
    selection_scores: Dict[str, float] = Field(default_factory=dict, description="Shop/item ID -> score mapping")
    winner_variation_id: Optional[str] = None  # Deprecated: use winner_ad_variation_id and winner_landing_variation_id
    winner_ad_variation_id: Optional[str] = Field(default=None, description="Winning ad variation ID (part of best ad-landing pair)")
    winner_landing_variation_id: Optional[str] = Field(default=None, description="Winning landing page variation ID (part of best ad-landing pair)")
    
    # Lineage and keyword tracking
    keyword_history: Optional[KeywordHistory] = Field(default=None, description="Keyword evolution tracking")
    lineage: Optional[CampaignLineage] = Field(default=None, description="Campaign lineage and optimization history")
    
    # Archive status
    is_archived: bool = Field(default=False, description="Whether this campaign is archived")
    archived_at: Optional[str] = Field(default=None, description="ISO timestamp when campaign was archived")
    archive_reason: Optional[str] = Field(default=None, description="Reason for archiving")
    
    # Harness warnings (Phase 3)
    warning_count: int = Field(default=0, description="Total number of harness warnings")
    warning_score: float = Field(default=1.0, ge=0.0, le=1.0, description="Overall warning score (1.0 = perfect, 0.0 = worst)")
    warnings_by_family: Dict[str, int] = Field(default_factory=dict, description="Warning counts by family (rendering, rhythm, persuasion, semantic)")
    warnings_by_severity: Dict[str, int] = Field(default_factory=dict, description="Warning counts by severity (error, warn, info)")


class CampaignManifest(BaseModel):
    """Complete campaign manifest tracking all generated campaigns."""
    version: str = "1.0"
    generated_at: str = Field(default_factory=lambda: datetime.now().isoformat())
    campaigns: List[CampaignManifestEntry] = Field(default_factory=list)
    
    def get_active_campaigns(self) -> List[CampaignManifestEntry]:
        """Get all non-archived campaigns."""
        return [c for c in self.campaigns if not c.is_archived]
    
    def get_archived_campaigns(self) -> List[CampaignManifestEntry]:
        """Get all archived campaigns."""
        return [c for c in self.campaigns if c.is_archived]
    
    def get_campaign_lineage(self, campaign_id: str) -> List[CampaignManifestEntry]:
        """Get full lineage path for a campaign (from root to this campaign)."""
        campaign = next((c for c in self.campaigns if c.campaign_id == campaign_id), None)
        if not campaign:
            return []
        
        # If campaign has lineage_path, use it (more reliable for multiple rounds)
        if campaign.lineage and campaign.lineage.lineage_path:
            lineage_path = []
            # Build a lookup for quick access
            campaign_dict = {c.campaign_id: c for c in self.campaigns}
            
            # Get all campaigns in the lineage path (including the current one)
            path_ids = campaign.lineage.lineage_path + [campaign_id]
            
            for path_id in path_ids:
                if path_id in campaign_dict:
                    lineage_path.append(campaign_dict[path_id])
            
            return lineage_path if lineage_path else [campaign]
        
        # Fallback: walk backwards through parent_campaign_id (for backward compatibility)
        lineage_path = []
        current_id = campaign_id
        seen_ids = set()  # Prevent infinite loops
        
        while current_id and current_id not in seen_ids:
            seen_ids.add(current_id)
            current = next((c for c in self.campaigns if c.campaign_id == current_id), None)
            if not current:
                break
            lineage_path.insert(0, current)
            
            if current.lineage and current.lineage.parent_campaign_id:
                current_id = current.lineage.parent_campaign_id
            else:
                break
        
        return lineage_path if lineage_path else [campaign]
