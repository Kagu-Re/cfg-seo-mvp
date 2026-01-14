from __future__ import annotations
from typing import Dict, List, Optional, Tuple, Any
from pydantic import BaseModel, Field, field_validator, model_validator

class TraitDef(BaseModel):
    id: str
    label: str
    good_direction: str  # 'high' or 'low'

    @field_validator("good_direction")
    @classmethod
    def _gd(cls, v: str) -> str:
        if v not in {"high", "low"}:
            raise ValueError("good_direction must be 'high' or 'low'")
        return v

class TraitEstimate(BaseModel):
    value: Optional[int] = None  # 0-100
    confidence: float = 0.0      # 0..1
    evidence_count: int = 0
    last_verified_at: str = "2026-01-12"

    @field_validator("value")
    @classmethod
    def _val(cls, v: Optional[int]) -> Optional[int]:
        if v is None:
            return v
        if not (0 <= v <= 100):
            raise ValueError("value must be 0..100")
        return v

    @field_validator("confidence")
    @classmethod
    def _conf(cls, v: float) -> float:
        if not (0.0 <= v <= 1.0):
            raise ValueError("confidence must be 0..1")
        return v

class Persona(BaseModel):
    id: str
    title: str
    tagline: str
    traits: List[str] = Field(default_factory=list)
    weights: Dict[str, float] = Field(default_factory=dict)
    targets: Dict[str, Tuple[int, int]] = Field(default_factory=dict)
    hard_filters: Dict[str, Any] = Field(default_factory=dict)
    keyword_theme: Dict[str, List[str]] = Field(default_factory=dict)

class NutritionInfo(BaseModel):
    protein_g: float  # grams of protein
    carbs_g: float    # grams of carbohydrates
    fat_g: float      # grams of fat

class DescriptionBlock(BaseModel):
    category: str
    text: str
    confidence: Optional[float] = None

class ShopDescriptions(BaseModel):
    front: List[DescriptionBlock] = Field(default_factory=list)
    interior: List[DescriptionBlock] = Field(default_factory=list)
    kitchen: List[DescriptionBlock] = Field(default_factory=list)
    ingredients: List[DescriptionBlock] = Field(default_factory=list)

class IngredientPortion(BaseModel):
    ingredient_id: str
    label: str
    role: str  # "protein", "noodle", "broth", "topping", "herb"
    weight_g: float = 0.0  # Optional weight in grams (can be 0 if not needed)

# Allowed variation kinds for menu items
ALLOWED_VARIATIONS = ["protein_swap", "noodle_swap", "broth_twist", "signature_topping", "custom_modifier"]

class MenuItem(BaseModel):
    id: str
    name: str
    description: str
    protein: str  # protein category id
    noodle: str   # noodle category id
    broth: str    # broth type id
    price_range: str  # "$", "$$", "$$$"
    is_unique: bool = False  # Is this shop's unique item?
    spice_level: int = Field(default=50, ge=0, le=100)
    custom_modifiers: List[str] = Field(default_factory=list)
    
    # Archetype traceability (C1.1)
    origin_id: str = ""  # ID of the archetype blueprint this item came from
    variation_kind: Optional[str] = None  # Type of variation applied (for unique items only)
    
    # Ingredient portions (simplified)
    ingredient_weights: List[IngredientPortion] = Field(default_factory=list)  # List of ingredient portions
    nutrition: Optional[NutritionInfo] = None         # Protein, carbs, fat in grams (optional, can be empty for MVP)
    
    @field_validator("variation_kind")
    @classmethod
    def _vk(cls, v: Optional[str]) -> Optional[str]:
        if v is not None and v not in ALLOWED_VARIATIONS:
            raise ValueError(f"variation_kind must be one of {ALLOWED_VARIATIONS}")
        return v

    @field_validator("price_range")
    @classmethod
    def _pr(cls, v: str) -> str:
        if v not in {"$", "$$", "$$$"}:
            raise ValueError("price_range must be $, $$, or $$$")
        return v

class ShopModifiers(BaseModel):
    themes: List[str] = Field(default_factory=list)
    specialties: List[str] = Field(default_factory=list)
    signature_modifiers: List[str] = Field(default_factory=list)  # Shop-specific flavor modifiers (e.g., "bamboo-smoked chili oil")
    unique_traits: Dict[str, Any] = Field(default_factory=dict)

class Shop(BaseModel):
    place_id: str
    name: str
    city: str
    area: str
    price_band: str
    service_style: str
    payment: List[str]
    open_hours: Optional[Dict[str, str]] = None

    truth_traits: Dict[str, int] = Field(default_factory=dict, exclude=True)   # hidden truth (synthetic) - excluded from serialization
    traits: Dict[str, TraitEstimate] = Field(default_factory=dict)  # fuzzy estimates
    truth_notes: str = ""
    
    # New: Menu and unique traits
    menu: List[MenuItem] = Field(default_factory=list)
    modifiers: ShopModifiers = Field(default_factory=dict)
    signature_dish: Optional[str] = None  # Name of signature unique dish
    
    # Detailed descriptions (always structured)
    descriptions: ShopDescriptions = Field(default_factory=ShopDescriptions)
    
    @model_validator(mode='after')
    def validate_signature_dish_in_menu(self):
        """Validate that signature_dish exists in menu if set."""
        if self.signature_dish:
            if not self.menu:
                # Empty menu with non-None signature_dish is invalid
                raise ValueError(
                    f"signature_dish '{self.signature_dish}' cannot be set when menu is empty"
                )
            menu_names = [item.name for item in self.menu]
            menu_ids = [item.id for item in self.menu]
            if self.signature_dish not in menu_names and self.signature_dish not in menu_ids:
                raise ValueError(
                    f"signature_dish '{self.signature_dish}' must be a name or id of an item in menu. "
                    f"Menu items: {menu_names[:3]}..."
                )
        return self

    @field_validator("price_band")
    @classmethod
    def _pb(cls, v: str) -> str:
        if v not in {"$", "$$", "$$$"}:
            raise ValueError("price_band must be $, $$, or $$$")
        return v


class User(BaseModel):
    """User account with activity history for proof of existence."""
    user_id: str
    username: str
    member_since: str  # Date in YYYY-MM-DD format
    
    # Proof of existence - activity metrics
    total_reviews: int = 0
    shops_visited: int = 0
    noodles_tried: int = 0
    claims_submitted: int = 0
    
    # Activity history (for credibility)
    visited_shop_ids: List[str] = Field(default_factory=list)
    tried_menu_item_ids: List[str] = Field(default_factory=list)
    
    @field_validator("total_reviews")
    @classmethod
    def _tr(cls, v: int) -> int:
        if v < 0:
            raise ValueError("total_reviews must be >= 0")
        return v
    
    @field_validator("shops_visited")
    @classmethod
    def _sv(cls, v: int) -> int:
        if v < 0:
            raise ValueError("shops_visited must be >= 0")
        return v


class Review(BaseModel):
    """Review for a shop or menu item."""
    review_id: str
    user_id: str
    username: str  # Denormalized for display
    
    # Review target
    target_type: str  # "shop" or "menu_item"
    target_id: str  # shop.place_id or menu_item.id
    
    # Review content
    rating: int = Field(ge=1, le=5)  # 1-5 stars
    title: Optional[str] = None
    text: str  # Review text content
    date: str  # Review date in YYYY-MM-DD format
    
    # Optional: specific aspects
    aspects: Dict[str, int] = Field(default_factory=dict)  # e.g., {"taste": 5, "value": 4, "service": 3}
    
    # Verification
    verified: bool = False  # Whether review is verified (e.g., confirmed visit)
    
    @field_validator("target_type")
    @classmethod
    def _tt(cls, v: str) -> str:
        if v not in {"shop", "menu_item"}:
            raise ValueError("target_type must be 'shop' or 'menu_item'")
        return v
