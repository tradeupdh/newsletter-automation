"""
Shared brand styling constants used by both the infographic generator and HTML template renderer.
Loads brand config from brand.json and provides consistent colors, fonts, and spacing.
"""

import json
import os

DEFAULT_BRAND_CONFIG = os.path.join(os.path.dirname(__file__), "brand.json")


def load_brand(config_path: str = None) -> dict:
    path = config_path or DEFAULT_BRAND_CONFIG
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


# Chart color palette (for matplotlib/Pillow infographics)
def get_chart_colors(brand: dict) -> list:
    """Returns a list of colors for charts, derived from brand colors."""
    primary = brand["primary_color"]
    secondary = brand["secondary_color"]
    accent = brand["accent_color"]
    return [
        accent,
        primary,
        secondary,
        "#0f3460",
        "#533483",
        "#e94560",
        "#16213e",
        "#1a1a2e",
    ]


# Infographic dimensions
INFOGRAPHIC_WIDTH = 1200
INFOGRAPHIC_HEIGHT = 630
INFOGRAPHIC_PADDING = 40
TITLE_FONT_SIZE = 36
LABEL_FONT_SIZE = 20
VALUE_FONT_SIZE = 48
STAT_CARD_HEIGHT = 160
