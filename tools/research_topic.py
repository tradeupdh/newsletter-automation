"""
Research a topic using the Perplexity API (sonar model).
Outputs structured research data with citations to .tmp/research_data.json.

Usage:
    python tools/research_topic.py --topic "AI in Healthcare 2026"
    python tools/research_topic.py --topic "Quantum Computing" --num_results 10
"""

import argparse
import json
import os
import sys
from datetime import datetime

import requests
from dotenv import load_dotenv

load_dotenv()

PERPLEXITY_API_URL = "https://api.perplexity.ai/chat/completions"


def research_topic(topic: str, num_results: int = 10) -> dict:
    api_key = os.getenv("PERPLEXITY_API_KEY")
    if not api_key or api_key.startswith("pplx-your"):
        print("ERROR: PERPLEXITY_API_KEY not set in .env file.")
        sys.exit(1)

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }

    payload = {
        "model": "sonar",
        "messages": [
            {
                "role": "system",
                "content": (
                    "You are a research assistant preparing material for a newsletter. "
                    "Provide a comprehensive, well-structured overview of the topic. "
                    "Include key facts, recent developments, statistics, expert opinions, "
                    "and notable trends. Organize your response with clear sections. "
                    "Be thorough and cite specific data points where possible."
                ),
            },
            {
                "role": "user",
                "content": (
                    f"Research the following topic thoroughly for a newsletter article: {topic}\n\n"
                    f"Cover the most important and recent developments, key statistics, "
                    f"expert perspectives, and implications. Aim for comprehensive coverage "
                    f"with at least {num_results} distinct source-worthy points."
                ),
            },
        ],
        "max_tokens": 4000,
        "return_citations": True,
        "return_related_questions": True,
    }

    print(f"Researching: {topic}")
    response = requests.post(PERPLEXITY_API_URL, headers=headers, json=payload, timeout=60)
    response.raise_for_status()

    data = response.json()

    content = data["choices"][0]["message"]["content"]
    citations = data.get("citations", [])
    related_questions = data.get("related_questions", [])

    # Structure citations as list of objects with url (and title if available)
    structured_citations = []
    for i, citation in enumerate(citations):
        if isinstance(citation, str):
            structured_citations.append({"url": citation, "title": f"Source {i + 1}"})
        elif isinstance(citation, dict):
            structured_citations.append({
                "url": citation.get("url", ""),
                "title": citation.get("title", f"Source {i + 1}"),
            })

    result = {
        "topic": topic,
        "timestamp": datetime.now().isoformat(),
        "summary": content,
        "citations": structured_citations,
        "related_questions": related_questions,
        "num_citations": len(structured_citations),
    }

    return result


def main():
    parser = argparse.ArgumentParser(description="Research a topic using Perplexity API")
    parser.add_argument("--topic", required=True, help="Topic to research")
    parser.add_argument("--num_results", type=int, default=10, help="Target number of source points")
    parser.add_argument("--output", default=".tmp/research_data.json", help="Output file path")
    args = parser.parse_args()

    result = research_topic(args.topic, args.num_results)

    os.makedirs(os.path.dirname(args.output), exist_ok=True)
    with open(args.output, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2, ensure_ascii=False)

    print(f"Research complete. {result['num_citations']} citations found.")
    print(f"Output saved to: {args.output}")


if __name__ == "__main__":
    main()
