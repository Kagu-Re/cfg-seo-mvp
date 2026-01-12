from src.schema.models import TraitEstimate

def test_trait_estimate_bounds():
    ok = TraitEstimate(value=50, confidence=0.5)
    assert ok.value == 50
