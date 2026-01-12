from __future__ import annotations
from typing import Dict, Tuple
from src.schema.models import NutritionInfo

def calculate_ingredient_portions(
    protein_id: str,
    noodle_id: str,
    broth_id: str,
    protein_density_trait: int,  # 0-100
    config: Dict
) -> Tuple[float, float, float]:
    """
    Calculate netto portions (grams) for protein, noodle, broth.
    Returns: (protein_g, noodle_g, broth_g)
    Formula is idempotent based on inputs.
    """
    standard = config["standard_portions"]
    base_protein = standard["protein"]
    base_noodle = standard["noodle"]
    base_broth = standard["broth"]
    
    # Apply protein density modifier (0.7x to 1.3x)
    modifier_config = config["protein_density_modifier"]
    min_mult = modifier_config["min_multiplier"]
    max_mult = modifier_config["max_multiplier"]
    
    density_multiplier = min_mult + (protein_density_trait / 100.0) * (max_mult - min_mult)
    protein_g = base_protein * density_multiplier
    noodle_g = base_noodle  # Noodle portion stays standard
    broth_g = base_broth    # Broth portion stays standard
    
    return (protein_g, noodle_g, broth_g)

def calculate_ingredients_netto(
    protein_g: float,
    noodle_g: float,
    broth_g: float
) -> float:
    """
    Calculate total netto weight of ingredients.
    Formula: sum of all ingredient weights.
    """
    return protein_g + noodle_g + broth_g

def calculate_dish_brutto(
    ingredients_netto_g: float,
    broth_g: float
) -> float:
    """
    Calculate total dish weight (brutto).
    Formula: netto + broth liquid weight (broth is already in netto)
    For noodle soup: netto ingredients + ~50g waste/prep factor
    """
    # Add small waste/preparation factor (5% of netto, min 30g)
    waste_factor = max(30.0, ingredients_netto_g * 0.05)
    return ingredients_netto_g + waste_factor

def calculate_nutrition(
    protein_id: str,
    noodle_id: str,
    broth_id: str,
    protein_g: float,
    noodle_g: float,
    broth_g: float,
    config: Dict
) -> NutritionInfo:
    """
    Calculate nutritional values based on portions.
    Formula: (portion_g / 100) * nutrition_per_100g
    """
    nutrition_data = config["nutrition_per_100g"]
    
    # Get nutrition per 100g for each ingredient
    prot_nut = nutrition_data["proteins"][protein_id]
    noodle_nut = nutrition_data["noodles"][noodle_id]
    broth_nut = nutrition_data["broths"][broth_id]
    
    # Calculate total nutrition
    protein_total = (
        (protein_g / 100.0) * prot_nut["protein"] +
        (noodle_g / 100.0) * noodle_nut["protein"] +
        (broth_g / 100.0) * broth_nut["protein"]
    )
    
    carbs_total = (
        (protein_g / 100.0) * prot_nut["carbs"] +
        (noodle_g / 100.0) * noodle_nut["carbs"] +
        (broth_g / 100.0) * broth_nut["carbs"]
    )
    
    fat_total = (
        (protein_g / 100.0) * prot_nut["fat"] +
        (noodle_g / 100.0) * noodle_nut["fat"] +
        (broth_g / 100.0) * broth_nut["fat"]
    )
    
    return NutritionInfo(
        protein_g=round(protein_total, 1),
        carbs_g=round(carbs_total, 1),
        fat_g=round(fat_total, 1)
    )

def calculate_ingredient_cost(
    protein_id: str,
    noodle_id: str,
    broth_id: str,
    protein_g: float,
    noodle_g: float,
    broth_g: float,
    config: Dict
) -> float:
    """
    Calculate base ingredient cost (before markup).
    Formula: sum of (portion_g / 100) * cost_per_100g
    """
    costs = config["ingredient_costs"]
    
    protein_cost = (protein_g / 100.0) * costs["proteins"][protein_id]
    noodle_cost = (noodle_g / 100.0) * costs["noodles"][noodle_id]
    broth_cost = (broth_g / 100.0) * costs["broths"][broth_id]
    
    base_cost = protein_cost + noodle_cost + broth_cost
    return round(base_cost, 2)

def calculate_dish_price(
    ingredient_cost: float,
    price_band: str,
    config: Dict
) -> float:
    """
    Calculate final dish price with shop markup.
    Formula: ingredient_cost * markup_multiplier
    """
    markup = config["shop_markups"][price_band]
    final_price = ingredient_cost * markup
    # Round to nearest 5 THB (common pricing practice)
    return round(final_price / 5.0) * 5.0
