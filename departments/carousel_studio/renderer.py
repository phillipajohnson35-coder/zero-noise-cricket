"""
Zero Noise Cricket v2.0 — Dept 2B: Playwright Carousel Deck Renderer
Renders all 5-7 slides in a single Chromium browser session for speed.
"""

from __future__ import annotations

from pathlib import Path
from typing import List, Optional

from core.media_scout import download_verified_photo, make_clean_cutout
from core.schemas import ActionPhotoType, CarouselDeck, ClassifiedStory, StoryCategory
from departments.carousel_studio.slide_templates import build_slide_html


def render_carousel_deck(deck: CarouselDeck, work_dir: Path) -> List[Path]:
    work_dir.mkdir(parents=True, exist_ok=True)
    total = len(deck.slides)

    # Fetch hero photo + optional cutout for Slide 1 cover
    cover = deck.slides[0]
    pseudo_story = ClassifiedStory(
        category=StoryCategory.STAT_RECORD,
        badge_label="ANALYSIS",
        context_eyebrow=cover.eyebrow,
        raw_headline=deck.topic,
        summary_fact=f"Deep dive carousel breakdown on {deck.topic}.",
        source_domain="Zero Noise Desk",
        player_name=cover.player_query,
        jersey_context=cover.jersey_context,
        action_photo_type=ActionPhotoType.MATCH_ACTION,
    )
    hero_photo: Optional[Path] = download_verified_photo(pseudo_story, work_dir)
    hero_cutout: Optional[Path] = make_clean_cutout(hero_photo, work_dir / "cover_cutout.png") if hero_photo else None

    html_pages: List[str] = []
    for slide in deck.slides:
        html_str = build_slide_html(
            deck,
            slide,
            total_slides=total,
            bg_photo=hero_photo,
            cutout_photo=hero_cutout if slide.role == "cover" else None,
        )
        (work_dir / f"slide_{slide.slide_number:02d}.html").write_text(html_str, encoding="utf-8")
        html_pages.append(html_str)

    from playwright.sync_api import sync_playwright  # type: ignore

    png_paths: List[Path] = []
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1080, "height": 1350}, device_scale_factor=1)
        for idx, html_str in enumerate(html_pages, start=1):
            out_png = work_dir / f"slide_{idx:02d}.png"
            page.set_content(html_str, wait_until="load")
            page.screenshot(path=str(out_png), type="png")
            png_paths.append(out_png)
        browser.close()
    return png_paths
