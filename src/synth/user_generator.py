"""
Generate synthetic user accounts with activity history.
"""
from __future__ import annotations
from typing import List, Dict
from random import Random
from datetime import datetime, timedelta
from src.schema.models import User


# Common username patterns for synthetic users
USERNAME_PATTERNS = [
    "{first}_{last}",
    "{first}{year}",
    "{first}_{city}",
    "{adjective}_{noun}",
    "{first}{number}",
]

FIRST_NAMES = [
    "Alex", "Sam", "Jordan", "Casey", "Morgan", "Taylor", "Riley", "Avery",
    "Jamie", "Quinn", "Dakota", "Sage", "River", "Phoenix", "Skyler",
    "Cameron", "Blake", "Drew", "Emery", "Finley", "Hayden", "Kai", "Logan",
    "Noah", "Parker", "Reese", "Rowan", "Sawyer", "Tyler", "Zion"
]

LAST_NAMES = [
    "Chen", "Kim", "Patel", "Singh", "Tanaka", "Wong", "Zhang", "Garcia",
    "Martinez", "Rodriguez", "Lopez", "Gonzalez", "Wilson", "Anderson",
    "Thomas", "Jackson", "White", "Harris", "Martin", "Thompson", "Moore"
]

ADJECTIVES = [
    "hungry", "noodle", "soup", "spicy", "quick", "quiet", "local", "explorer",
    "budget", "athlete", "nomad", "foodie", "traveler", "adventurer"
]

NOUNS = [
    "eater", "lover", "hunter", "seeker", "fan", "enthusiast", "devotee",
    "connoisseur", "critic", "reviewer", "explorer", "wanderer"
]

CITIES = ["Bangkok", "ChiangMai", "Tokyo", "Seoul", "Singapore", "Manila"]


def generate_username(rng: Random, user_id: str) -> str:
    """Generate a unique username based on user_id seed."""
    pattern = rng.choice(USERNAME_PATTERNS)
    
    if "{first}" in pattern:
        first = rng.choice(FIRST_NAMES)
    else:
        first = ""
    
    if "{last}" in pattern:
        last = rng.choice(LAST_NAMES)
    else:
        last = ""
    
    if "{year}" in pattern:
        year = str(rng.randint(80, 99))  # 1980-1999
    else:
        year = ""
    
    if "{city}" in pattern:
        city = rng.choice(CITIES)
    else:
        city = ""
    
    if "{adjective}" in pattern:
        adjective = rng.choice(ADJECTIVES)
    else:
        adjective = ""
    
    if "{noun}" in pattern:
        noun = rng.choice(NOUNS)
    else:
        noun = ""
    
    if "{number}" in pattern:
        number = str(rng.randint(1, 999))
    else:
        number = ""
    
    username = pattern.format(
        first=first.lower(),
        last=last.lower(),
        year=year,
        city=city.lower(),
        adjective=adjective,
        noun=noun,
        number=number
    )
    
    # Clean up any remaining placeholders
    username = username.replace("{", "").replace("}", "")
    
    return username


def generate_member_since(rng: Random, base_date: str = "2026-01-12") -> str:
    """Generate a member_since date (between 6 months and 3 years ago)."""
    base = datetime.strptime(base_date, "%Y-%m-%d")
    days_ago = rng.randint(180, 1095)  # 6 months to 3 years
    member_date = base - timedelta(days=days_ago)
    return member_date.strftime("%Y-%m-%d")


def generate_users(
    n: int,
    seed: int,
    shops: List,
    menu_items: List,
    base_date: str = "2026-01-12"
) -> List[User]:
    """
    Generate synthetic users with activity history.
    
    Args:
        n: Number of users to generate
        seed: Random seed for reproducibility
        shops: List of Shop objects (for visited_shop_ids)
        menu_items: List of MenuItem objects (for tried_menu_item_ids)
        base_date: Base date for member_since calculation
    
    Returns:
        List of User objects with activity history
    """
    rng = Random(seed)
    users = []
    
    shop_ids = [s.place_id for s in shops]
    menu_item_ids = [item.id for item in menu_items]
    
    for i in range(n):
        user_id = f"user_{i:04d}"
        
        # Generate username
        username = generate_username(rng, user_id)
        
        # Generate member_since
        member_since = generate_member_since(rng, base_date)
        
        # Generate activity metrics (proof of existence)
        # Active users have more activity
        activity_level = rng.choice(["low", "medium", "high", "very_high"])
        
        if activity_level == "low":
            total_reviews = rng.randint(1, 5)
            shops_visited = rng.randint(1, 3)
            noodles_tried = rng.randint(2, 8)
            claims_submitted = rng.randint(0, 2)
        elif activity_level == "medium":
            total_reviews = rng.randint(5, 15)
            shops_visited = rng.randint(3, 8)
            noodles_tried = rng.randint(8, 20)
            claims_submitted = rng.randint(2, 5)
        elif activity_level == "high":
            total_reviews = rng.randint(15, 30)
            shops_visited = rng.randint(8, 15)
            noodles_tried = rng.randint(20, 40)
            claims_submitted = rng.randint(5, 10)
        else:  # very_high
            total_reviews = rng.randint(30, 50)
            shops_visited = rng.randint(15, 25)
            noodles_tried = rng.randint(40, 60)
            claims_submitted = rng.randint(10, 20)
        
        # Generate visited shop IDs (unique, deterministic)
        visited_shop_ids = []
        if shop_ids:
            num_shops = min(shops_visited, len(shop_ids))
            visited_shop_ids = rng.sample(shop_ids, num_shops)
        
        # Generate tried menu item IDs (unique, deterministic)
        tried_menu_item_ids = []
        if menu_item_ids:
            num_items = min(noodles_tried, len(menu_item_ids))
            tried_menu_item_ids = rng.sample(menu_item_ids, num_items)
        
        user = User(
            user_id=user_id,
            username=username,
            member_since=member_since,
            total_reviews=total_reviews,
            shops_visited=shops_visited,
            noodles_tried=noodles_tried,
            claims_submitted=claims_submitted,
            visited_shop_ids=visited_shop_ids,
            tried_menu_item_ids=tried_menu_item_ids,
        )
        
        users.append(user)
    
    return users
