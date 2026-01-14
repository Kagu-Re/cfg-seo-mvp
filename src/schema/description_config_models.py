from __future__ import annotations
from typing import Dict, List, Optional
from pydantic import BaseModel, Field


class PhraseLevel(BaseModel):
    """Phrase level for spice/oiliness descriptors."""
    adjectives: List[str] = Field(default_factory=list)
    adverbs: List[str] = Field(default_factory=list)
    nouns: List[str] = Field(default_factory=list)
    phrases: List[str] = Field(default_factory=list)


class PhraseTemplate(BaseModel):
    """Template for phrase collections (spice_levels, oiliness_levels)."""
    high: PhraseLevel = Field(default_factory=lambda: PhraseLevel())
    medium_high: PhraseLevel = Field(default_factory=lambda: PhraseLevel())
    medium: PhraseLevel = Field(default_factory=lambda: PhraseLevel())
    low_medium: PhraseLevel = Field(default_factory=lambda: PhraseLevel())
    low: PhraseLevel = Field(default_factory=lambda: PhraseLevel())


class PreparationStyle(BaseModel):
    """Preparation style prefixes and suffixes."""
    prefixes: List[str] = Field(default_factory=list)
    suffixes: List[str] = Field(default_factory=list)


class MenuItemPattern(BaseModel):
    """Menu item pattern with variants."""
    pattern: str
    variants: List[str] = Field(default_factory=list)


class MenuItemTemplates(BaseModel):
    """Menu item sentence templates."""
    base_patterns: List[MenuItemPattern] = Field(default_factory=list)
    enhancement_patterns: List[MenuItemPattern] = Field(default_factory=list)


class PersonaTone(BaseModel):
    """Persona-specific language tone."""
    adjectives: List[str] = Field(default_factory=list)
    phrases: List[str] = Field(default_factory=list)


class SentencePattern(BaseModel):
    """Sentence structure pattern with placeholder substitution."""
    pattern: str  # e.g., "{{base}}. {{spice_adjective|capitalize}} with {{oil_adjective}} broth"
    variants: List[str] = Field(default_factory=list)


class ShopDescriptionPatterns(BaseModel):
    """Shop description sentence patterns."""
    front: Dict[str, List[str]] = Field(default_factory=dict)  # patterns: List[str]
    interior: Dict[str, List[str]] = Field(default_factory=dict)
    kitchen: Dict[str, List[str]] = Field(default_factory=dict)
    ingredients: Dict[str, List[str]] = Field(default_factory=dict)


class MenuItemPatterns(BaseModel):
    """Menu item sentence patterns."""
    base_description: Dict[str, List[str]] = Field(default_factory=dict)
    enhanced_description: Dict[str, List[str]] = Field(default_factory=dict)
    signature_variations: Dict[str, List[str]] = Field(default_factory=dict)


class Transitions(BaseModel):
    """Transition phrases for combining components."""
    connecting: List[str] = Field(default_factory=list)
    starting: List[str] = Field(default_factory=list)


class LanguageStyle(BaseModel):
    """Persona-specific language preferences."""
    preferred_adjectives: List[str] = Field(default_factory=list)
    emphasis_phrases: List[str] = Field(default_factory=list)
    tone: str = ""


class PhraseTemplatesConfig(BaseModel):
    """Complete phrase templates configuration."""
    spice_levels: PhraseTemplate = Field(default_factory=lambda: PhraseTemplate())
    oiliness_levels: PhraseTemplate = Field(default_factory=lambda: PhraseTemplate())
    preparation_styles: Dict[str, PreparationStyle] = Field(default_factory=dict)
    menu_item_templates: MenuItemTemplates = Field(default_factory=lambda: MenuItemTemplates())
    persona_tones: Dict[str, PersonaTone] = Field(default_factory=dict)


class SentencePatternsConfig(BaseModel):
    """Complete sentence patterns configuration."""
    shop_description_patterns: ShopDescriptionPatterns = Field(default_factory=lambda: ShopDescriptionPatterns())
    menu_item_patterns: MenuItemPatterns = Field(default_factory=lambda: MenuItemPatterns())
    transitions: Transitions = Field(default_factory=lambda: Transitions())
