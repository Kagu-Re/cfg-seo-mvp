from __future__ import annotations
from typing import Dict, List, Optional, Tuple, Any
from pydantic import BaseModel, Field, field_validator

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

class Shop(BaseModel):
    place_id: str
    name: str
    city: str
    area: str
    price_band: str
    service_style: str
    payment: List[str]
    open_hours: Optional[Dict[str, str]] = None

    truth_traits: Dict[str, int] = Field(default_factory=dict)   # hidden truth (synthetic)
    traits: Dict[str, TraitEstimate] = Field(default_factory=dict)  # fuzzy estimates
    truth_notes: str = ""

    @field_validator("price_band")
    @classmethod
    def _pb(cls, v: str) -> str:
        if v not in {"$", "$$", "$$$"}:
            raise ValueError("price_band must be $, $$, or $$$")
        return v
