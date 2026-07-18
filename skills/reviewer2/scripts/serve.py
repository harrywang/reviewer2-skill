#!/usr/bin/env python3
"""Local HTTP server for the review visualization. Stdlib only — no packages needed.

Usage:
    python3 $SKILL_DIR/scripts/serve.py [--results-dir ./review_results] [--port 8080]

Serves the bundled viz UI (../viz/index.html) and the review result JSONs
produced by save_viz_json.py. Open http://localhost:8080 in a browser.
"""

import argparse
import json
import sys
from functools import partial
from http.server import HTTPServer, SimpleHTTPRequestHandler
from pathlib import Path

VIZ_DIR = Path(__file__).resolve().parent.parent / "viz"


class ReviewHandler(SimpleHTTPRequestHandler):
    """Custom handler that serves the viz UI and result data."""

    def __init__(self, *args, results_dir: str = "./review_results", **kwargs):
        self.results_dir = Path(results_dir)
        super().__init__(*args, **kwargs)

    def do_GET(self):
        if self.path == "/" or self.path == "/index.html":
            self._serve_index()
        elif self.path == "/data/index.json":
            self._serve_data_index()
        elif self.path.startswith("/data/") and self.path.endswith(".json"):
            slug = self.path[len("/data/"):-len(".json")]
            self._serve_paper_data(slug)
        else:
            self.send_error(404, "Not Found")

    def _serve_index(self):
        html_path = VIZ_DIR / "index.html"
        if not html_path.exists():
            self.send_error(500, "index.html not found in skill viz directory")
            return
        html = html_path.read_text(encoding="utf-8")
        html = html.replace("<!-- __VERSION__ -->", "skill")
        content = html.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def _serve_data_index(self):
        """Dynamically build index.json from result files in results_dir."""
        papers = []
        if self.results_dir.is_dir():
            for f in sorted(self.results_dir.glob("*.json")):
                try:
                    data = json.loads(f.read_text())
                    # Only include files that look like paper results
                    if "paragraphs" not in data or "methods" not in data:
                        continue
                    papers.append({
                        "slug": data.get("slug", f.stem),
                        "title": data.get("title", f.stem),
                    })
                except (json.JSONDecodeError, KeyError):
                    continue
        index = {"papers": papers}
        self._send_json(index)

    def _serve_paper_data(self, slug: str):
        """Serve a paper's result JSON."""
        json_path = self.results_dir / f"{slug}.json"
        if not json_path.exists():
            self.send_error(404, f"No results for: {slug}")
            return
        try:
            data = json.loads(json_path.read_text())
            self._send_json(data)
        except json.JSONDecodeError:
            self.send_error(500, f"Invalid JSON: {slug}.json")

    def _send_json(self, data: dict):
        content = json.dumps(data).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def log_message(self, format, *args):
        # Quieter logging
        sys.stderr.write(f"[serve] {args[0]}\n")


def main():
    parser = argparse.ArgumentParser(description="Serve the review visualization UI")
    parser.add_argument("--results-dir", default="./review_results", help="Directory containing result JSON files")
    parser.add_argument("--port", type=int, default=8080, help="Server port")
    args = parser.parse_args()

    results_path = Path(args.results_dir)
    if not results_path.is_dir():
        print(f"Warning: results directory does not exist: {results_path}")
        print("  Run /reviewer2 <paper> first to generate results.")

    handler = partial(ReviewHandler, results_dir=args.results_dir)
    server = HTTPServer(("0.0.0.0", args.port), handler)
    print(f"Serving review visualization at http://localhost:{args.port}")
    print(f"Results directory: {results_path.resolve()}")
    print("Press Ctrl+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
        server.server_close()


if __name__ == "__main__":
    main()
