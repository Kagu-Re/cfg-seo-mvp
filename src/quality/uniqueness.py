from __future__ import annotations
from typing import List, Dict, Any
from src.schema.models import MenuItem, Shop

def check_menu_uniqueness(shops: List[Shop], threshold: float = 0.85) -> Dict[str, Any]:
    """Check uniqueness across all shops."""
    from src.quality.dedupe import jaccard
    
    issues = []
    all_descriptions: Dict[str, List[str]] = {}  # shop_id -> descriptions
    
    for shop in shops:
        descriptions = [item.description for item in shop.menu]
        all_descriptions[shop.place_id] = descriptions
        
        # Check within shop
        for i, desc1 in enumerate(descriptions):
            for j, desc2 in enumerate(descriptions[i+1:], i+1):
                words1 = set(desc1.lower().split())
                words2 = set(desc2.lower().split())
                sim = jaccard(words1, words2)
                if sim > threshold:
                    issues.append({
                        "shop": shop.place_id,
                        "type": "within_shop",
                        "items": [i, j],
                        "similarity": sim
                    })
    
    # Check across shops
    shop_ids = list(all_descriptions.keys())
    for i, shop1_id in enumerate(shop_ids):
        for shop2_id in shop_ids[i+1:]:
            for desc1 in all_descriptions[shop1_id]:
                for desc2 in all_descriptions[shop2_id]:
                    words1 = set(desc1.lower().split())
                    words2 = set(desc2.lower().split())
                    sim = jaccard(words1, words2)
                    if sim > threshold:
                        issues.append({
                            "shop1": shop1_id,
                            "shop2": shop2_id,
                            "type": "across_shops",
                            "similarity": sim
                        })
    
    return {
        "total_issues": len(issues),
        "issues": issues[:20],  # Limit output
        "pass": len(issues) == 0
    }
