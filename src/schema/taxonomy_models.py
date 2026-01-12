"""
Pydantic models for taxonomy structure validation.
These models represent the structure of taxonomy.yaml configuration.
"""
from __future__ import annotations
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field


class ProteinCategory(BaseModel):
    """Protein category definition."""
    id: str
    label: str
    common: bool = True
    variants: List[str] = Field(default_factory=list)


class NoodleCategory(BaseModel):
    """Noodle category definition."""
    id: str
    label: str
    common: bool = True
    variants: List[str] = Field(default_factory=list)


class BrothType(BaseModel):
    """Broth type definition."""
    id: str
    label: str
    common: bool = True
    modifiers: List[str] = Field(default_factory=list)


class ToppingCategory(BaseModel):
    """Topping category definition."""
    id: str
    label: str
    common: bool = True
    variants: List[str] = Field(default_factory=list)


class CondimentCategory(BaseModel):
    """Condiment category definition."""
    id: str
    label: str
    common: bool = True
    variants: List[str] = Field(default_factory=list)


class MenuItemBlueprint(BaseModel):
    """Blueprint for a menu item in an archetype."""
    item_id: str
    base_name: str
    default_protein: str
    default_noodle: str
    default_broth: str
    allowed_variations: List[str] = Field(default_factory=list)


class MenuArchetype(BaseModel):
    """Menu archetype definition."""
    id: str
    label: str
    common_items: List[MenuItemBlueprint] = Field(default_factory=list)


class ShopModifierPattern(BaseModel):
    """Shop modifier pattern (name pattern)."""
    themes: List[str] = Field(default_factory=list)
    specialties: List[str] = Field(default_factory=list)
    signature_modifiers: List[str] = Field(default_factory=list)


class UniquenessPolicy(BaseModel):
    """Uniqueness policy configuration."""
    min_page_similarity_threshold: float = 0.85
    min_shop_specific_facts: int = 3
    max_repeated_phrases: Optional[int] = None
    description_variations: int = 50
    ingredient_combinations: int = 100  # For backward compatibility
    ingredient_combination_budget: int = 100


class MenuStructure(BaseModel):
    """Menu structure configuration."""
    common_items: int
    unique_items: int
    total_items: int


class TaxonomyConfig(BaseModel):
    """Complete taxonomy configuration structure."""
    proteins: Dict[str, ProteinCategory] = Field(default_factory=dict)
    noodles: Dict[str, NoodleCategory] = Field(default_factory=dict)
    broths: Dict[str, BrothType] = Field(default_factory=dict)
    toppings: Optional[Dict[str, ToppingCategory]] = None
    condiments: Optional[Dict[str, CondimentCategory]] = None
    shop_modifiers: Dict[str, ShopModifierPattern] = Field(default_factory=dict)
    menu_structure: Optional[MenuStructure] = None
    menu_archetypes: Optional[List[MenuArchetype]] = None
    uniqueness: Optional[UniquenessPolicy] = None
