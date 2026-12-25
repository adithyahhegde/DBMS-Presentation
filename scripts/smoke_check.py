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
assert 'id="run"' in html, "Run control is missing"
assert 'id="execution-mode"' in html and 'value="live"' in html, "Live execution mode is missing"
assert 'id="api-token"' in html and 'id="api-url"' in html, "Live API configuration is missing"
assert "benchmark/live-client.js" in html, "Live client is not loaded"
assert 'id="result-body"' in html, "Results table body is missing"
assert "educational simulation" in html.lower(), "Simulation disclaimer is missing"
assert "not a live benchmark" in html.lower(), "Live-benchmark distinction is missing"
assert "focused scope" in html.lower(), "Focused workload scope disclosure is missing"
assert 'value="1000000"' in html and 'value="3000000"' in html and 'value="5000000"' in html, "Expected dataset scales are missing"
assert 'value="2000000"' not in html, "Unapproved 2M scale remains in the primary selector"
assert 'value="truncate"' not in html.lower(), "TRUNCATE must remain outside the main workload selector"
for workload in ['value="select"', 'value="join"', 'value="aggregate"', 'value="write"']:
    assert workload in html, f"Required focused workload is missing: {workload}"


assert 'id="write-operation"' in html and 'value="insert"' in html and 'value="update"' in html, "Separate INSERT/UPDATE write choices are missing"
assert 'id="recorded-raw-export"' in html, "Recorded raw-observation export control is missing"
assert 'id="export-csv"' in html, "Simulation CSV export control is missing"
assert "result_type:\"illustrative_simulation\"" in parser.parts[0], "Export must identify simulation records"
assert "createObjectURL" in parser.parts[0] and "text/csv" in parser.parts[0], "CSV export implementation is missing"
assert 'lines.join("\\r\\n")' in parser.parts[0], "CSV rows must use actual CRLF separators"
assert "Illustrative memory estimate" in html, "Memory values must be labelled as illustrative estimates"

for index, js in enumerate(parser.parts):
    with tempfile.NamedTemporaryFile("w", suffix=".js", encoding="utf-8", delete=False) as f:
        f.write(js)
        path = f.name
    subprocess.run(["node", "--check", path], check=True)

subprocess.run(["node", "--check", "benchmark/live-client.js"], check=True)
assert "Not measured" in Path("benchmark/live-client.js").read_text(encoding="utf-8"), "Live memory limitation must be explicit"
print("Static smoke checks passed: focused controls, provenance, live API wiring, export contract and JavaScript syntax.")
