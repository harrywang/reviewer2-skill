#!/usr/bin/env python3
"""Build viz-compatible JSON from review findings and save to review_results/.

Usage:
    python3 $SKILL_DIR/scripts/save_viz_json.py /tmp/<slug>_review [--output-dir ./review_results]

Expects these files in the review workspace:
    metadata.json          -- {"title": "...", "slug": "..."}
    full_text.md           -- complete paper text
    final_issues.json      -- array of {title, quote, explanation, comment_type, severity}
    overall_assessment.txt -- overall assessment paragraph (optional)

Merges with existing review_results/<slug>.json if present, preserving other methods.
"""

import argparse
import json
import re
import sys
from difflib import SequenceMatcher
from pathlib import Path


def split_into_paragraphs(text: str, min_chars: int = 100) -> list:
    """Split document into paragraphs, merging short ones with the next."""
    raw = [p.strip() for p in text.split("\n\n") if p.strip()]
    paragraphs = []
    carry = ""
    for p in raw:
        if carry:
            p = carry + "\n\n" + p
            carry = ""
        if len(p) < min_chars:
            carry = p
        else:
            paragraphs.append(p)
    if carry:
        if paragraphs:
            paragraphs[-1] = paragraphs[-1] + "\n\n" + carry
        else:
            paragraphs.append(carry)
    return paragraphs


def _normalize_for_match(text: str) -> str:
    """Normalize extracted text for quote-to-paragraph matching."""
    text = text.lower()
    text = text.replace("<br>", " ")
    text = text.replace("|", " ")
    text = text.replace("*", "")
    text = text.replace("_", "")
    text = text.replace("’", "'")
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def _quote_coverage(quote: str, window: str) -> float:
    """Fraction of the quote covered by matching blocks in the window."""
    if not quote:
        return 0.0
    sm = SequenceMatcher(None, quote, window, autojunk=False)
    matched = sum(block.size for block in sm.get_matching_blocks())
    return matched / len(quote)


def locate_comment_in_document(quote: str, paragraphs: list, threshold: float = 0.3):
    """Find the paragraph index that best matches a quote.

    Uses fuzzy substring matching. Returns the index of the best-matching
    paragraph, or None if no paragraph scores above *threshold*.
    """
    if not quote or not paragraphs:
        return None

    quote_norm = _normalize_for_match(quote)[:1000]
    best_idx = None
    best_score = 0.0

    for i, para in enumerate(paragraphs):
        para_norm = _normalize_for_match(para)
        # Fast exact-substring check first
        if quote_norm and quote_norm in para_norm:
            return i

        # Compare against sliding windows so long table-like paragraphs still match.
        if len(para_norm) <= len(quote_norm) + 200:
            windows = [para_norm]
        else:
            window_size = min(len(para_norm), max(len(quote_norm) + 200, 400))
            step = max(window_size // 2, 100)
            windows = [
                para_norm[start : start + window_size]
                for start in range(0, len(para_norm) - window_size + 1, step)
            ]
            if (len(para_norm) - window_size) % step:
                windows.append(para_norm[-window_size:])

        score = max(_quote_coverage(quote_norm, window) for window in windows)
        if score > best_score:
            best_score = score
            best_idx = i

    return best_idx if best_score >= threshold else None


def main():
    parser = argparse.ArgumentParser(description="Save viz-compatible review JSON")
    parser.add_argument("review_dir", help="Path to the review workspace")
    parser.add_argument("--output-dir", default="./review_results", help="Output directory")
    parser.add_argument("--method-key", default="reviewer2__claude")
    parser.add_argument("--method-label", default="reviewer2 (claude)")
    parser.add_argument("--slug-suffix", default="", help="Suffix appended to the slug for the output filename and JSON slug field")
    args = parser.parse_args()

    review_dir = Path(args.review_dir)

    # Load workspace files
    metadata = json.loads((review_dir / "metadata.json").read_text(encoding='utf-8'))
    slug = metadata["slug"] + args.slug_suffix
    title = metadata["title"]
    text = (review_dir / "full_text.md").read_text(encoding='utf-8')

    issues_path = review_dir / "final_issues.json"
    if not issues_path.exists():
        print("ERROR: final_issues.json not found in workspace", file=sys.stderr)
        sys.exit(1)
    issues = json.loads(issues_path.read_text(encoding='utf-8'))

    overall_path = review_dir / "overall_assessment.txt"
    overall = overall_path.read_text().strip() if overall_path.exists() else ""

    # Split into paragraphs and locate quotes
    paragraphs = split_into_paragraphs(text)
    indexed = [{"index": i, "text": p} for i, p in enumerate(paragraphs)]

    comments = []
    for i, issue in enumerate(issues):
        quote = issue.get("quote", "")
        para_idx = locate_comment_in_document(quote, paragraphs)
        if para_idx is None:
            para_idx = 0
        comments.append({
            "id": f"{args.method_key}_{i}",
            "title": issue.get("title", "Untitled"),
            "quote": quote,
            "explanation": issue.get("explanation", ""),
            "comment_type": issue.get("comment_type", "technical"),
            "severity": issue.get("severity", "moderate"),
            "paragraph_index": para_idx,
        })

    method_data = {
        "label": args.method_label,
        "model": "claude",
        "overall_feedback": overall,
        "comments": comments,
        "cost_usd": 0,
        "prompt_tokens": 0,
        "completion_tokens": 0,
    }

    # Merge with existing file or create new
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / f"{slug}.json"

    if output_path.exists():
        data = json.loads(output_path.read_text(encoding='utf-8'))
        data["methods"][args.method_key] = method_data
    else:
        data = {
            "slug": slug,
            "title": title,
            "paragraphs": indexed,
            "methods": {args.method_key: method_data},
        }

    output_path.write_text(json.dumps(data, indent=2))
    print(f"Results saved to {output_path} \u2014 run `python3 <skill-dir>/scripts/serve.py` to visualize.")


if __name__ == "__main__":
    main()
