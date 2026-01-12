from src.synth.generate import generate_shops

def test_generate_shops_count():
    shops = generate_shops(city="X", areas=["A","B"], n=10, seed=1)
    assert len(shops) == 10
