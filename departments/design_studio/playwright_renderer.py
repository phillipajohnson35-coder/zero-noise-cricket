"""
Zero Noise Cricket v2.0 — Playwright Headless Chromium Renderer
Renders 1080x1350 HTML/CSS templates into crisp PNG graphics in <1 second.
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from core.schemas import ClassifiedStory, CopyPackage
from departments.design_studio.templates import build_card_html


def render_story_graphic(
    story: ClassifiedStory,
    copy: CopyPackage,
    out_png: Path,
    bg_photo: Optional[Path],
    cutout_photo: Optional[Path] = None,
) -> Path:
    """Renders the HTML/CSS design to a pixel-perfect 1080x1350 PNG via Playwright."""
    html_str = build_card_html(story, copy, bg_photo=bg_photo, cutout_photo=cutout_photo)
    out_png.parent.mkdir(parents=True, exist_ok=True)
    html_debug = out_png.with_suffix(".html")
    html_debug.write_text(html_str, encoding="utf-8")

    from playwright.sync_api import sync_playwright  # type: ignore

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1080, "height": 1350}, device_scale_factor=1)
        page.set_content(html_str, wait_until="load")
        page.screenshot(path=str(out_png), type="png")
        browser.close()
    return out_png
