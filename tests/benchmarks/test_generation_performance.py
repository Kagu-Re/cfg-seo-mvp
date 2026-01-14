"""
Performance benchmarks for content generation.

These benchmarks establish baseline metrics before v4 SEO enhancements
to ensure performance doesn't degrade significantly.
"""
import json
import time
from pathlib import Path
from typing import Dict, Any
import pytest

from src.synth.generate import generate_shops
from src.synth.descriptions import generate_shop_descriptions
from src.config.loader import load_yaml


pytestmark = pytest.mark.benchmark


@pytest.fixture
def test_configs():
    """Load test configurations."""
    return {
        "city": "Chiang Mai",
        "areas": ["Old City", "Nimman", "Santitham"],
        "seed": 42,
    }


@pytest.fixture
def phrase_templates():
    """Load phrase templates if available."""
    try:
        from src.config.description_loaders import load_phrase_templates
        return load_phrase_templates()
    except Exception:
        return None


@pytest.fixture
def sentence_patterns():
    """Load sentence patterns if available."""
    try:
        from src.config.description_loaders import load_sentence_patterns
        return load_sentence_patterns()
    except Exception:
        return None


def benchmark_shop_generation(test_configs, phrase_templates, sentence_patterns):
    """Benchmark full shop generation."""
    start = time.perf_counter()
    
    shops = generate_shops(
        city=test_configs["city"],
        areas=test_configs["areas"],
        n=50,  # Generate 50 shops
        seed=test_configs["seed"],
        phrase_templates=phrase_templates,
        sentence_patterns=sentence_patterns
    )
    
    elapsed = time.perf_counter() - start
    
    return {
        "shop_count": len(shops),
        "elapsed_seconds": elapsed,
        "shops_per_second": len(shops) / elapsed if elapsed > 0 else 0,
        "seconds_per_shop": elapsed / len(shops) if len(shops) > 0 else 0,
    }


def benchmark_description_generation(test_configs):
    """Benchmark description generation for a single shop."""
    from random import Random
    from src.synth.generate import _generate_shop_base
    from src.synth.descriptions import generate_shop_descriptions
    from src.schema.models import ShopModifiers
    
    rng = Random(test_configs["seed"])
    
    # Generate a single shop
    shop = _generate_shop_base(
        rng,
        test_configs["city"],
        test_configs["areas"],
        test_configs["seed"]
    )
    
    modifiers = ShopModifiers(
        spice_level=rng.choice(["low", "medium", "high"]),
        oiliness=rng.choice(["light", "moderate", "rich"]),
        preparation_style=rng.choice(["traditional", "modern", "fusion"])
    )
    
    start = time.perf_counter()
    
    descriptions = generate_shop_descriptions(
        rng,
        shop,
        modifiers,
        description_taxonomy=None,
        sentence_patterns=None,
        persona=None
    )
    
    elapsed = time.perf_counter() - start
    
    return {
        "elapsed_seconds": elapsed,
        "has_front": bool(descriptions.front),
        "has_interior": bool(descriptions.interior),
        "has_atmosphere": bool(descriptions.atmosphere),
    }


def test_benchmark_shop_generation(test_configs, phrase_templates, sentence_patterns):
    """Benchmark shop generation performance."""
    metrics = benchmark_shop_generation(test_configs, phrase_templates, sentence_patterns)
    
    # Assert reasonable performance (50 shops should generate in < 5 seconds)
    assert metrics["elapsed_seconds"] < 5.0, f"Shop generation too slow: {metrics['elapsed_seconds']:.2f}s"
    assert metrics["shops_per_second"] > 10, f"Generation rate too low: {metrics['shops_per_second']:.2f} shops/s"
    
    # Save metrics for comparison
    baseline_file = Path(__file__).parent / "baseline_performance.json"
    if not baseline_file.exists():
        baseline_file.write_text(json.dumps(metrics, indent=2))
        print(f"\n✅ Baseline metrics saved to {baseline_file}")


def test_benchmark_description_generation(test_configs):
    """Benchmark description generation performance."""
    metrics = benchmark_description_generation(test_configs)
    
    # Assert reasonable performance (description should generate in < 0.1 seconds)
    assert metrics["elapsed_seconds"] < 0.1, f"Description generation too slow: {metrics['elapsed_seconds']:.3f}s"
    
    # Assert descriptions were generated
    assert metrics["has_front"] or metrics["has_interior"] or metrics["has_atmosphere"], "No descriptions generated"


def test_benchmark_full_pipeline_simulation(test_configs, phrase_templates, sentence_patterns):
    """Simulate full pipeline performance (shops + descriptions)."""
    start = time.perf_counter()
    
    # Generate shops
    shops = generate_shops(
        city=test_configs["city"],
        areas=test_configs["areas"],
        n=20,  # Smaller sample for full pipeline test
        seed=test_configs["seed"],
        phrase_templates=phrase_templates,
        sentence_patterns=sentence_patterns
    )
    
    # Generate descriptions for all shops
    from random import Random
    from src.synth.descriptions import generate_shop_descriptions
    from src.schema.models import ShopModifiers
    
    rng = Random(test_configs["seed"])
    for shop in shops:
        modifiers = ShopModifiers(
            spice_level=rng.choice(["low", "medium", "high"]),
            oiliness=rng.choice(["light", "moderate", "rich"]),
            preparation_style=rng.choice(["traditional", "modern", "fusion"])
        )
        generate_shop_descriptions(
            rng,
            shop,
            modifiers,
            description_taxonomy=None,
            sentence_patterns=None,
            persona=None
        )
    
    elapsed = time.perf_counter() - start
    
    metrics = {
        "shop_count": len(shops),
        "elapsed_seconds": elapsed,
        "shops_per_second": len(shops) / elapsed if elapsed > 0 else 0,
    }
    
    # Assert reasonable performance (20 shops with descriptions in < 2 seconds)
    assert metrics["elapsed_seconds"] < 2.0, f"Full pipeline too slow: {metrics['elapsed_seconds']:.2f}s"
    
    return metrics


if __name__ == "__main__":
    """Run benchmarks and save baseline."""
    configs = {
        "city": "Chiang Mai",
        "areas": ["Old City", "Nimman", "Santitham"],
        "seed": 42,
    }
    
    try:
        from src.config.description_loaders import load_phrase_templates, load_sentence_patterns
        phrase_templates = load_phrase_templates()
        sentence_patterns = load_sentence_patterns()
    except Exception:
        phrase_templates = None
        sentence_patterns = None
    
    print("Running performance benchmarks...")
    print("=" * 60)
    
    # Shop generation benchmark
    shop_metrics = benchmark_shop_generation(configs, phrase_templates, sentence_patterns)
    print(f"\nShop Generation (50 shops):")
    print(f"  Elapsed: {shop_metrics['elapsed_seconds']:.3f}s")
    print(f"  Rate: {shop_metrics['shops_per_second']:.2f} shops/s")
    print(f"  Per shop: {shop_metrics['seconds_per_shop']:.3f}s")
    
    # Description generation benchmark
    desc_metrics = benchmark_description_generation(configs)
    print(f"\nDescription Generation (1 shop):")
    print(f"  Elapsed: {desc_metrics['elapsed_seconds']:.3f}s")
    print(f"  Front: {desc_metrics['has_front']}")
    print(f"  Interior: {desc_metrics['has_interior']}")
    print(f"  Atmosphere: {desc_metrics['has_atmosphere']}")
    
    # Full pipeline simulation
    pipeline_metrics = test_benchmark_full_pipeline_simulation(configs, phrase_templates, sentence_patterns)
    print(f"\nFull Pipeline (20 shops + descriptions):")
    print(f"  Elapsed: {pipeline_metrics['elapsed_seconds']:.3f}s")
    print(f"  Rate: {pipeline_metrics['shops_per_second']:.2f} shops/s")
    
    # Save baseline
    baseline = {
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
        "shop_generation": shop_metrics,
        "description_generation": desc_metrics,
        "full_pipeline": pipeline_metrics,
    }
    
    baseline_file = Path(__file__).parent / "baseline_performance.json"
    baseline_file.write_text(json.dumps(baseline, indent=2))
    print(f"\n✅ Baseline saved to {baseline_file}")
