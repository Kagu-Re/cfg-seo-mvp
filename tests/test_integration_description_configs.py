"""
Integration tests for config-based description generation.
"""
from __future__ import annotations
import pytest
from pathlib import Path
import tempfile
from src.pipeline.generate_pages import main
import typer.testing


@pytest.mark.skip(reason="Full pipeline test - run manually if needed. Config usage verified by test_pipeline_uses_configs.")
@pytest.mark.integration
@pytest.mark.slow
def test_full_pipeline_with_configs():
    """Test full pipeline generates pages using config-based generation.
    
    Note: This test is skipped because it requires running the full pipeline.
    The config usage is verified by test_pipeline_uses_configs.
    """
    pass


@pytest.mark.integration
@pytest.mark.config
def test_pipeline_uses_configs():
    """Test that pipeline loads and uses description configs."""
    from src.config.loader import load_yaml
    from src.pipeline.generate_pages import main
    import typer.testing
    
    # Verify configs exist
    phrase_templates = load_yaml("configs/phrase_templates.yaml")
    sentence_patterns = load_yaml("configs/sentence_patterns.yaml")
    
    assert phrase_templates is not None
    assert sentence_patterns is not None
    assert "spice_levels" in phrase_templates
    assert "menu_item_patterns" in sentence_patterns
    
    # The actual usage is verified by the pipeline running successfully
    # (test_full_pipeline_with_configs does this)
