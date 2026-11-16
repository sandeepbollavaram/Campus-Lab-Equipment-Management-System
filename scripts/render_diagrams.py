"""
Render every Mermaid file in docs/diagrams/*.mmd to SVG and PNG.

Uses the installed Google Chrome through Playwright and mermaid.js from the
jsDelivr CDN (internet connection required while rendering).

    python scripts/render_diagrams.py
"""

import json
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
DIAGRAMS = ROOT / "docs" / "diagrams"
MERMAID_JS = "https://cdn.jsdelivr.net/npm/mermaid@11.4.1/dist/mermaid.min.js"

PAGE = """<!doctype html><html><head><meta charset="utf-8">
<script src="{js}"></script>
<style>body{{margin:0;padding:24px;background:#fff;font-family:Arial,sans-serif}}</style>
</head><body><div id="out"></div>
<script>
mermaid.initialize({{startOnLoad:false, theme:'neutral',
  themeVariables:{{fontFamily:'Arial', fontSize:'15px'}},
  er:{{layoutDirection:'TB', useMaxWidth:false}}, flowchart:{{useMaxWidth:false}}}});
mermaid.render('diagram', {src}).then(r => {{
  document.getElementById('out').innerHTML = r.svg; window.done = true; }});
</script></body></html>"""


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome")
        page = browser.new_page(device_scale_factor=2, viewport={"width": 1600, "height": 1200})
        for source in sorted(DIAGRAMS.glob("*.mmd")):
            page.set_content(PAGE.format(js=MERMAID_JS, src=json.dumps(source.read_text(encoding="utf-8"))))
            page.wait_for_function("window.done === true", timeout=30000)
            svg = page.locator("#out svg")
            (DIAGRAMS / f"{source.stem}.svg").write_text(page.inner_html("#out"), encoding="utf-8")
            svg.screenshot(path=str(DIAGRAMS / f"{source.stem}.png"))
            print(f"Rendered {source.stem}.svg and {source.stem}.png")
        browser.close()


if __name__ == "__main__":
    main()
