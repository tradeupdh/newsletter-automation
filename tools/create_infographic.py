"""
Create infographic images from newsletter content data using matplotlib and Pillow.
Supports: stats cards, bar charts, pie charts, and timelines.

Usage:
    python tools/create_infographic.py --content_file .tmp/newsletter_content.json
    python tools/create_infographic.py --content_file .tmp/newsletter_content.json --brand_config tools/templates/brand.json
"""

import argparse
import json
import os
import sys
from datetime import datetime

import matplotlib
matplotlib.use("Agg")  # Non-interactive backend
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker
from PIL import Image, ImageDraw, ImageFont

# Add parent dir to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "templates"))
from styles import (
    INFOGRAPHIC_HEIGHT,
    INFOGRAPHIC_PADDING,
    INFOGRAPHIC_WIDTH,
    LABEL_FONT_SIZE,
    STAT_CARD_HEIGHT,
    TITLE_FONT_SIZE,
    VALUE_FONT_SIZE,
    get_chart_colors,
    load_brand,
)


def hex_to_rgb(hex_color: str) -> tuple:
    hex_color = hex_color.lstrip("#")
    return tuple(int(hex_color[i : i + 2], 16) for i in (0, 2, 4))


def get_font(size: int, bold: bool = False):
    """Try to load a clean font, fall back to default."""
    font_names = [
        "arial.ttf", "Arial.ttf",
        "arialbd.ttf" if bold else "arial.ttf",
        "segoeui.ttf", "SegoeUI.ttf",
        "calibri.ttf", "Calibri.ttf",
    ]
    for name in font_names:
        try:
            return ImageFont.truetype(name, size)
        except (OSError, IOError):
            continue
    # Try common Windows paths
    for name in font_names:
        try:
            return ImageFont.truetype(f"C:/Windows/Fonts/{name}", size)
        except (OSError, IOError):
            continue
    return ImageFont.load_default()


def create_stats_card(data: dict, brand: dict, output_path: str):
    """Create a KPI-style stats card with large numbers and labels."""
    colors = get_chart_colors(brand)
    data_points = data["data_points"]
    num_stats = min(len(data_points), 4)
    data_points = data_points[:num_stats]

    img = Image.new("RGB", (INFOGRAPHIC_WIDTH, INFOGRAPHIC_HEIGHT), hex_to_rgb(brand["primary_color"]))
    draw = ImageDraw.Draw(img)

    title_font = get_font(TITLE_FONT_SIZE, bold=True)
    value_font = get_font(VALUE_FONT_SIZE, bold=True)
    label_font = get_font(LABEL_FONT_SIZE)
    unit_font = get_font(LABEL_FONT_SIZE + 4, bold=True)

    # Title bar
    title = data.get("title", "Key Statistics")
    draw.text(
        (INFOGRAPHIC_PADDING, INFOGRAPHIC_PADDING),
        title,
        fill=(255, 255, 255),
        font=title_font,
    )

    # Draw stat cards
    card_y = INFOGRAPHIC_PADDING + 80
    card_width = (INFOGRAPHIC_WIDTH - INFOGRAPHIC_PADDING * 2 - (num_stats - 1) * 20) // num_stats

    for i, point in enumerate(data_points):
        card_x = INFOGRAPHIC_PADDING + i * (card_width + 20)
        accent_rgb = hex_to_rgb(colors[i % len(colors)])

        # Card background (rounded rect)
        draw.rounded_rectangle(
            [card_x, card_y, card_x + card_width, card_y + STAT_CARD_HEIGHT * 2.5],
            radius=16,
            fill=(255, 255, 255),
        )

        # Value
        value_text = str(point.get("value", ""))
        unit_text = str(point.get("unit", ""))
        display_value = f"{value_text}{unit_text}"

        bbox = draw.textbbox((0, 0), display_value, font=value_font)
        text_width = bbox[2] - bbox[0]
        value_x = card_x + (card_width - text_width) // 2
        draw.text(
            (value_x, card_y + 50),
            display_value,
            fill=accent_rgb,
            font=value_font,
        )

        # Label
        label = str(point.get("label", ""))
        # Wrap label if too long
        bbox = draw.textbbox((0, 0), label, font=label_font)
        text_width = bbox[2] - bbox[0]
        if text_width > card_width - 20:
            # Simple word wrap
            words = label.split()
            lines = []
            current = ""
            for word in words:
                test = f"{current} {word}".strip()
                bbox = draw.textbbox((0, 0), test, font=label_font)
                if bbox[2] - bbox[0] > card_width - 30:
                    lines.append(current)
                    current = word
                else:
                    current = test
            if current:
                lines.append(current)
        else:
            lines = [label]

        for j, line in enumerate(lines):
            bbox = draw.textbbox((0, 0), line, font=label_font)
            text_width = bbox[2] - bbox[0]
            label_x = card_x + (card_width - text_width) // 2
            draw.text(
                (label_x, card_y + 140 + j * 30),
                line,
                fill=hex_to_rgb(brand["text_color"]),
                font=label_font,
            )

        # Accent bar at top of card
        draw.rounded_rectangle(
            [card_x, card_y, card_x + card_width, card_y + 8],
            radius=4,
            fill=accent_rgb,
        )

    # Footer line
    draw.text(
        (INFOGRAPHIC_PADDING, INFOGRAPHIC_HEIGHT - 40),
        brand.get("name", ""),
        fill=(255, 255, 255, 128),
        font=get_font(14),
    )

    img.save(output_path, "PNG", quality=95)


def create_bar_chart(data: dict, brand: dict, output_path: str):
    """Create a horizontal bar chart."""
    colors = get_chart_colors(brand)
    data_points = data["data_points"]
    title = data.get("title", "Comparison")

    labels = [str(p["label"]) for p in data_points]
    values = [float(p["value"]) for p in data_points]
    unit = data_points[0].get("unit", "") if data_points else ""

    fig, ax = plt.subplots(figsize=(12, 6.3))
    fig.patch.set_facecolor(brand["primary_color"])
    ax.set_facecolor(brand["primary_color"])

    bar_colors = [colors[i % len(colors)] for i in range(len(labels))]
    bars = ax.barh(range(len(labels)), values, color=bar_colors, height=0.6, edgecolor="none")

    ax.set_yticks(range(len(labels)))
    ax.set_yticklabels(labels, fontsize=13, color="white", fontfamily="sans-serif")
    ax.invert_yaxis()

    # Value labels on bars
    for bar, val in zip(bars, values):
        ax.text(
            bar.get_width() + max(values) * 0.02,
            bar.get_y() + bar.get_height() / 2,
            f"{val}{unit}",
            va="center",
            fontsize=12,
            color="white",
            fontweight="bold",
        )

    ax.set_title(title, fontsize=20, color="white", fontweight="bold", pad=20, loc="left")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["bottom"].set_color("rgba(255,255,255,0.2)")
    ax.spines["left"].set_visible(False)
    ax.tick_params(axis="x", colors="rgba(255,255,255,0.5)", labelsize=10)
    ax.xaxis.set_major_formatter(ticker.FuncFormatter(lambda x, _: f"{x:g}{unit}"))

    plt.tight_layout(pad=2)
    fig.savefig(output_path, dpi=100, facecolor=fig.get_facecolor(), bbox_inches="tight")
    plt.close(fig)


def create_pie_chart(data: dict, brand: dict, output_path: str):
    """Create a donut/pie chart."""
    colors = get_chart_colors(brand)
    data_points = data["data_points"]
    title = data.get("title", "Distribution")

    labels = [str(p["label"]) for p in data_points]
    values = [float(p["value"]) for p in data_points]
    chart_colors = [colors[i % len(colors)] for i in range(len(labels))]

    fig, ax = plt.subplots(figsize=(12, 6.3))
    fig.patch.set_facecolor(brand["primary_color"])

    wedges, texts, autotexts = ax.pie(
        values,
        labels=None,
        colors=chart_colors,
        autopct="%1.0f%%",
        startangle=90,
        pctdistance=0.8,
        wedgeprops={"width": 0.45, "edgecolor": brand["primary_color"], "linewidth": 2},
    )

    for text in autotexts:
        text.set_color("white")
        text.set_fontsize(11)
        text.set_fontweight("bold")

    # Legend
    legend = ax.legend(
        wedges,
        labels,
        loc="center left",
        bbox_to_anchor=(1, 0.5),
        fontsize=12,
        frameon=False,
        labelcolor="white",
    )

    ax.set_title(title, fontsize=20, color="white", fontweight="bold", pad=20)

    plt.tight_layout(pad=2)
    fig.savefig(output_path, dpi=100, facecolor=fig.get_facecolor(), bbox_inches="tight")
    plt.close(fig)


def create_timeline(data: dict, brand: dict, output_path: str):
    """Create a timeline infographic using Pillow."""
    colors = get_chart_colors(brand)
    data_points = data["data_points"]
    title = data.get("title", "Timeline")

    # Calculate dimensions
    height = max(INFOGRAPHIC_HEIGHT, 150 + len(data_points) * 100)
    img = Image.new("RGB", (INFOGRAPHIC_WIDTH, height), hex_to_rgb(brand["primary_color"]))
    draw = ImageDraw.Draw(img)

    title_font = get_font(TITLE_FONT_SIZE, bold=True)
    label_font = get_font(LABEL_FONT_SIZE)
    value_font = get_font(LABEL_FONT_SIZE + 4, bold=True)

    # Title
    draw.text((INFOGRAPHIC_PADDING, INFOGRAPHIC_PADDING), title, fill=(255, 255, 255), font=title_font)

    # Timeline line
    line_x = 160
    start_y = INFOGRAPHIC_PADDING + 80
    draw.line(
        [(line_x, start_y), (line_x, start_y + len(data_points) * 100 - 20)],
        fill=hex_to_rgb(brand["accent_color"]),
        width=3,
    )

    for i, point in enumerate(data_points):
        y = start_y + i * 100
        accent_rgb = hex_to_rgb(colors[i % len(colors)])

        # Circle on timeline
        draw.ellipse(
            [line_x - 12, y - 12, line_x + 12, y + 12],
            fill=accent_rgb,
            outline=(255, 255, 255),
            width=2,
        )

        # Date/value on the left
        date_text = str(point.get("value", ""))
        bbox = draw.textbbox((0, 0), date_text, font=value_font)
        text_width = bbox[2] - bbox[0]
        draw.text(
            (line_x - 30 - text_width, y - 12),
            date_text,
            fill=(255, 255, 255),
            font=value_font,
        )

        # Label on the right
        draw.text(
            (line_x + 30, y - 12),
            str(point.get("label", "")),
            fill=(255, 255, 255),
            font=label_font,
        )

    # Footer
    draw.text(
        (INFOGRAPHIC_PADDING, height - 40),
        brand.get("name", ""),
        fill=(200, 200, 200),
        font=get_font(14),
    )

    img.save(output_path, "PNG", quality=95)


def create_infographic(content_file: str, brand_config: str = None) -> str:
    brand = load_brand(brand_config)

    with open(content_file, "r", encoding="utf-8") as f:
        content = json.load(f)

    infographic_data = content.get("infographic_data")
    if not infographic_data:
        print("WARNING: No infographic_data found in content. Skipping.")
        return None

    chart_type = infographic_data.get("type", "stats")
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_path = f".tmp/infographic_{timestamp}.png"
    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    creators = {
        "stats": create_stats_card,
        "bar": create_bar_chart,
        "pie": create_pie_chart,
        "timeline": create_timeline,
    }

    creator = creators.get(chart_type)
    if not creator:
        print(f"WARNING: Unknown infographic type '{chart_type}'. Falling back to stats card.")
        creator = create_stats_card

    print(f"Creating {chart_type} infographic...")
    creator(infographic_data, brand, output_path)
    print(f"Infographic saved to: {output_path}")

    return output_path


def main():
    parser = argparse.ArgumentParser(description="Create infographic from newsletter content")
    parser.add_argument("--content_file", required=True, help="Path to newsletter content JSON")
    parser.add_argument("--brand_config", default=None, help="Path to brand.json config")
    args = parser.parse_args()

    if not os.path.exists(args.content_file):
        print(f"ERROR: Content file not found: {args.content_file}")
        sys.exit(1)

    result = create_infographic(args.content_file, args.brand_config)
    if result:
        print(result)  # Print path to stdout for pipeline use


if __name__ == "__main__":
    main()
