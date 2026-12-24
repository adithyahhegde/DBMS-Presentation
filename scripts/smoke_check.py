from html.parser import HTMLParser
from pathlib import Path
import re
import subprocess
import tempfile

class InlineScripts(HTMLParser):
    def __init__(self):
        super().__init__()
        self.in_script = False
        self.parts = []
        self.current = []

    def handle_starttag(self, tag, attrs):
        if tag == "script":
            attrs = dict(attrs)
            self.in_script = not attrs.get("src")
            self.current = []

    def handle_data(self, data):
        if self.in_script:
            self.current.append(data)

    def handle_endtag(self, tag):
        if tag == "script" and self.in_script:
            self.parts.append("".join(self.current))
            self.in_script = False

html = Path("index.html").read_text(encoding="utf-8")
parser = InlineScripts()
parser.feed(html)
assert parser.parts, "No inline application script found"
assert 'id="run"' in html, "Run simulation control is missing"
assert 'id="result-body"' in html, "Results table body is missing"
assert "educational simulation" in html.lower(), "Simulation disclaimer is missing"
assert "not a reproduction" in html.lower(), "Research/evidence distinction is missing"

for index, js in enumerate(parser.parts):
    with tempfile.NamedTemporaryFile("w", suffix=".js", encoding="utf-8", delete=False) as f:
        f.write(js)
        path = f.name
    subprocess.run(["node", "--check", path], check=True)

print("Static smoke checks passed: controls, disclaimer, results table and inline JavaScript syntax.")
