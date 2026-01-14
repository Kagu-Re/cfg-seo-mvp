import pytest
from src.render.env import make_env

pytestmark = pytest.mark.unit


def test_templates_load():
    env = make_env("templates")
    env.get_template("feeds/noodle_feed.html")
    env.get_template("pages/home.html")
