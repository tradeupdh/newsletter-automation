"""
Generate structured newsletter content from research data using Claude API.
Reads research JSON and produces newsletter sections, infographic data, and subject lines.

Usage:
    python tools/generate_newsletter_content.py --research_file .tmp/research_data.json
    python tools/generate_newsletter_content.py --research_file .tmp/research_data.json --tone casual --sections 4
"""

import argparse
import json
import os
import sys

import anthropic
from dotenv import load_dotenv

load_dotenv()

SYSTEM_PROMPT = """You are a professional newsletter content writer. Given research data about a topic,
you must produce structured newsletter content as a JSON object.

Your output must be valid JSON with this exact structure:
{
    "subject_line": "Primary subject line for the email",
    "subject_line_alt": "Alternative subject line for A/B testing",
    "headline": "Main newsletter headline",
    "intro": "Opening paragraph (2-3 sentences) that hooks the reader",
    "sections": [
        {
            "heading": "Section subheading",
            "body_html": "Section content as HTML paragraphs (use <p>, <strong>, <em>, <a> tags). 2-3 paragraphs each.",
            "key_stat": "One standout statistic or fact from this section (e.g., '73% of companies now use AI')"
        }
    ],
    "infographic_data": {
        "type": "bar|pie|stats|timeline",
        "title": "Infographic title",
        "data_points": [
            {"label": "Category name", "value": 42, "unit": "%"}
        ]
    },
    "sources": [
        {"title": "Source title", "url": "https://..."}
    ]
}

Guidelines:
- Write engaging, clear content suitable for a professional newsletter
- Each section should be substantive (2-3 paragraphs) but scannable
- Include specific data points and statistics from the research
- The infographic_data should highlight the most compelling quantitative findings
- For infographic type, choose based on the data:
  - "stats": for 2-4 standalone key metrics/KPIs
  - "bar": for comparing 3-8 items by a numeric value
  - "pie": for showing proportional breakdown of a whole
  - "timeline": for chronological developments (use value as year/date)
- Sources should be real URLs from the research citations
- Tone should match the requested style
- Output ONLY the JSON object, no markdown code fences or other text"""


def generate_content(research_file: str, tone: str = "professional", sections: int = 3) -> dict:
    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key or api_key.startswith("sk-ant-your"):
        print("ERROR: ANTHROPIC_API_KEY not set in .env file.")
        sys.exit(1)

    with open(research_file, "r", encoding="utf-8") as f:
        research = json.load(f)

    client = anthropic.Anthropic(api_key=api_key)

    user_message = (
        f"Topic: {research['topic']}\n\n"
        f"Research Summary:\n{research['summary']}\n\n"
        f"Available Citations:\n"
    )
    for citation in research.get("citations", []):
        user_message += f"- {citation.get('title', 'Source')}: {citation.get('url', '')}\n"

    user_message += (
        f"\nRequirements:\n"
        f"- Tone: {tone}\n"
        f"- Number of content sections: {sections}\n"
        f"- Include infographic data based on the most compelling quantitative findings\n"
        f"- Use the provided citations as sources\n"
    )

    print(f"Generating newsletter content ({tone} tone, {sections} sections)...")

    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=4000,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": user_message}],
    )

    response_text = response.content[0].text.strip()

    # Handle case where Claude wraps JSON in code fences
    if response_text.startswith("```"):
        lines = response_text.split("\n")
        # Remove first and last lines (code fences)
        lines = [l for l in lines if not l.strip().startswith("```")]
        response_text = "\n".join(lines)

    content = json.loads(response_text)

    # Validate required fields
    required = ["subject_line", "headline", "intro", "sections", "infographic_data", "sources"]
    for field in required:
        if field not in content:
            print(f"WARNING: Missing field '{field}' in generated content.")

    return content


def main():
    parser = argparse.ArgumentParser(description="Generate newsletter content from research data")
    parser.add_argument("--research_file", required=True, help="Path to research JSON file")
    parser.add_argument("--tone", default="professional", choices=["professional", "casual", "technical", "friendly"], help="Writing tone")
    parser.add_argument("--sections", type=int, default=3, help="Number of content sections")
    parser.add_argument("--output", default=".tmp/newsletter_content.json", help="Output file path")
    args = parser.parse_args()

    if not os.path.exists(args.research_file):
        print(f"ERROR: Research file not found: {args.research_file}")
        sys.exit(1)

    content = generate_content(args.research_file, args.tone, args.sections)

    os.makedirs(os.path.dirname(args.output), exist_ok=True)
    with open(args.output, "w", encoding="utf-8") as f:
        json.dump(content, f, indent=2, ensure_ascii=False)

    print(f"Content generated: {len(content.get('sections', []))} sections")
    print(f"Subject line: {content.get('subject_line', 'N/A')}")
    print(f"Infographic type: {content.get('infographic_data', {}).get('type', 'N/A')}")
    print(f"Output saved to: {args.output}")


if __name__ == "__main__":
    main()
