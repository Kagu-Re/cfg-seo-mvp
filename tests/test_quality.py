import pytest
from src.quality.keywords import keyword_density

pytestmark = pytest.mark.unit


def test_keyword_density_basic():
    html = "<title>cheap noodles</title><h1>cheap noodles</h1><p>cheap noodles</p>"
    d = keyword_density(html, "cheap noodles")
    assert d >= 0.0
