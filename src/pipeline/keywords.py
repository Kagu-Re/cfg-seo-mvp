from __future__ import annotations
from typing import Dict, List
from src.config.loader import load_yaml

def build_keyword_manifest(persona_primary: List[str], keyword_map: Dict) -> List[str]:
    mods = keyword_map.get("keywords", {}).get("modifiers", {})
    rules = keyword_map.get("keywords", {}).get("expansion_rules", [])
    areas = mods.get("areas", [])
    time_of_day = mods.get("time_of_day", [])
    budget = mods.get("budget", [])
    constraints = mods.get("constraints", [])

    out: List[str] = []
    for primary in persona_primary:
        for rule in rules:
            # very simple expansion; keep deterministic and bounded
            for area in areas[:3]:
                out.append(rule.format(primary=primary, area=area, time_of_day=(time_of_day[0] if time_of_day else ""), budget=(budget[0] if budget else ""), constraint=(constraints[0] if constraints else "")))
            for tod in time_of_day[:2]:
                out.append(rule.format(primary=primary, area=(areas[0] if areas else ""), time_of_day=tod, budget=(budget[0] if budget else ""), constraint=(constraints[0] if constraints else "")))
    # de-dupe, keep order
    seen = set()
    uniq = []
    for k in out:
        k = " ".join(k.split()).strip(" ()")
        if not k or k in seen:
            continue
        seen.add(k)
        uniq.append(k)
    return uniq
