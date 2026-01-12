"""
Generate persona-toned signature dish descriptions.
"""
from __future__ import annotations
from src.schema.models import Persona


def generate_signature_dish_description(persona: Persona) -> str:
    """
    Generate a persona-toned description for the signature dish.
    
    Returns a short description string (e.g., "A budget-friendly standout").
    """
    if persona.id == "budget_survival":
        return "A budget-friendly standout that delivers solid value."
    elif persona.id == "athlete_recovery":
        return "A protein-forward option perfect for post-workout recovery."
    elif persona.id == "nomad_focus":
        return "A quick, reliable choice for efficient dining."
    elif persona.id == "local_explorer":
        return "A local favorite showcasing authentic flavors."
    else:
        return "This shop's unique specialty."
