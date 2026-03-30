"""
Render the final newsletter HTML from content JSON + infographic + Jinja2 template.
Inlines all CSS for email client compatibility.

Usage:
    python tools/render_newsletter_html.py --content_file .tmp/newsletter_content.json --infographic .tmp/infographic.png
    python tools/render_newsletter_html.py --content_file .tmp/newsletter_content.json --infographic .tmp/infographic.png --open_browser
"""

import argparse
import base64
import json
import os
import re
import sys
import webbrowser
from datetime import datetime

import premailer
from jinja2 import Environment, FileSystemLoader

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "templates"))
from styles import load_brand


def render_newsletter(
    content_file: str,
    infographic_path: str = None,
    brand_config: str = None,
    template_name: str = "default.html",
    open_browser: bool = False,
) -> str:
    brand = load_brand(brand_config)

    with open(content_file, "r", encoding="utf-8") as f:
        content = json.load(f)

    # Prepare infographic source (base64 for local preview)
    infographic_src = None
    infographic_title = content.get("infographic_data", {}).get("title", "Infographic")
    if infographic_path and os.path.exists(infographic_path):
        with open(infographic_path, "rb") as img_file:
            encoded = base64.b64encode(img_file.read()).decode("utf-8")
            infographic_src = f"data:image/png;base64,{encoded}"

    # Template variables
    template_vars = {
        # Brand
        "brand_name": brand.get("name", "Newsletter"),
        "logo_path": brand.get("logo_path", ""),
        "primary_color": brand["primary_color"],
        "secondary_color": brand["secondary_color"],
        "accent_color": brand["accent_color"],
        "text_color": brand["text_color"],
        "background_color": brand["background_color"],
        "font_heading": brand["font_heading"],
        "font_body": brand["font_body"],
        # Content
        "headline": content.get("headline", ""),
        "intro": content.get("intro", ""),
        "sections": content.get("sections", []),
        "sources": content.get("sources", []),
        "date": datetime.now().strftime("%B %d, %Y"),
        # Infographic
        "infographic_src": infographic_src,
        "infographic_title": infographic_title,
    }

    # Render template
    template_dir = os.path.join(os.path.dirname(__file__), "templates")
    env = Environment(loader=FileSystemLoader(template_dir))
    template = env.get_template(template_name)
    html = template.render(**template_vars)

    # Inline CSS for email compatibility
    html = premailer.transform(
        html,
        remove_classes=False,
        keep_style_tags=False,
        strip_important=False,
    )

    # Generate output filename
    topic_slug = re.sub(r"[^a-z0-9]+", "-", content.get("headline", "newsletter").lower())[:50].strip("-")
    date_str = datetime.now().strftime("%Y-%m-%d")
    output_dir = ".tmp/newsletters"
    os.makedirs(output_dir, exist_ok=True)
    output_path = os.path.join(output_dir, f"newsletter_{date_str}_{topic_slug}.html")

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(html)

    print(f"Newsletter rendered: {output_path}")

    if open_browser:
        abs_path = os.path.abspath(output_path)
        webbrowser.open(f"file:///{abs_path}")
        print("Opened in browser for preview.")

    return output_path


def main():
    parser = argparse.ArgumentParser(description="Render newsletter HTML from content and infographic")
    parser.add_argument("--content_file", required=True, help="Path to newsletter content JSON")
    parser.add_argument("--infographic", default=None, help="Path to infographic PNG")
    parser.add_argument("--brand_config", default=None, help="Path to brand.json config")
    parser.add_argument("--template", default="default.html", help="Template filename")
    parser.add_argument("--open_browser", action="store_true", help="Open result in browser")
    args = parser.parse_args()

    if not os.path.exists(args.content_file):
        print(f"ERROR: Content file not found: {args.content_file}")
        sys.exit(1)

    result = render_newsletter(
        args.content_file,
        args.infographic,
        args.brand_config,
        args.template,
        args.open_browser,
    )
    print(result)


if __name__ == "__main__":
    main()
