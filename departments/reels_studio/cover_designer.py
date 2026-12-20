"""
Zero Noise Cricket v2.0 — Dept 3C: Viral Poster-Style Reel Cover Designer (1080x1920)
Renders high-CTR Instagram Reel covers with player cutouts, radial rays, bold highlight typography,
and zero plain-text or giant-watermark clutter.
"""

from __future__ import annotations

import base64
import html
import re
from pathlib import Path
from typing import Optional

from core.schemas import ReelScriptPackage


def _uri(path: Optional[Path]) -> str:
    if not path or not path.exists():
        return ""
    mime = "image/png" if path.suffix.lower() == ".png" else "image/jpeg"
    return f"data:{mime};base64,{base64.b64encode(path.read_bytes()).decode('ascii')}"


def _highlight(headline: str, phrase: str, accent: str) -> str:
    esc = html.escape(headline)
    if not phrase or len(phrase.strip()) < 2:
        return esc
    ep = html.escape(phrase.strip())
    return re.compile(re.escape(ep), re.IGNORECASE).sub(
        f'<span style="color:{accent};">{ep}</span>', esc, count=1
    )


def build_reel_cover_html(
    pkg: ReelScriptPackage,
    bg_photo: Optional[Path],
    cutout_photo: Optional[Path] = None,
) -> str:
    accent = pkg.theme_accent or "#F5B800"
    bg_uri = _uri(bg_photo)
    cut_uri = _uri(cutout_photo or bg_photo)
    hl_html = _highlight(pkg.cover_headline, pkg.cover_highlight, accent)

    return f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"><style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{ width: 1080px; height: 1920px; overflow: hidden; font-family: 'Montserrat', 'Impact', sans-serif; background: #070B14; color: #fff; position: relative; }}
  .bg {{ position: absolute; inset: 0; background-image: url('{bg_uri}'); background-size: cover; background-position: center; filter: blur(12px) brightness(0.28) saturate(1.2); transform: scale(1.08); }}
  .rays {{ position: absolute; inset: 0; background: repeating-conic-gradient(from 0deg at 50% 45%, {accent}22 0deg 10deg, transparent 10deg 20deg), radial-gradient(circle at 50% 45%, {accent}44 0%, transparent 58%); }}
  .vignette {{ position: absolute; inset: 0; background: linear-gradient(180deg, rgba(7,11,20,0.72) 0%, transparent 25%, transparent 58%, rgba(7,11,20,0.98) 88%); }}
  .cutout {{ position: absolute; left: 50%; transform: translateX(-50%); bottom: 420px; width: 920px; height: 1120px; z-index: 4; display: flex; align-items: flex-end; justify-content: center; }}
  .cutout img {{ max-width: 100%; max-height: 100%; object-fit: contain; filter: drop-shadow(0 24px 48px rgba(0,0,0,0.9)); }}
  /* Center-safe zone for 1:1 / 4:5 Instagram profile grid crop */
  .grid-safe {{ position: absolute; left: 54px; right: 54px; bottom: 340px; z-index: 7; text-align: center; }}
  .eyebrow {{ display: inline-block; background: {accent}; color: #090D16; font-size: 26px; font-weight: 900; letter-spacing: 2.5px; padding: 12px 30px; border-radius: 999px; margin-bottom: 24px; box-shadow: 0 10px 28px rgba(0,0,0,0.6); }}
  .headline {{ font-size: 86px; font-weight: 900; line-height: 1.04; text-transform: uppercase; text-shadow: 0 10px 32px rgba(0,0,0,0.95), 0 0 2px #000; }}
  .brand {{ position: absolute; left: 0; right: 0; bottom: 120px; z-index: 7; text-align: center; font-size: 24px; font-weight: 800; letter-spacing: 3px; color: #94A3B8; }}
</style></head><body>
  <div class="bg"></div><div class="rays"></div><div class="vignette"></div>
  <div class="cutout"><img src="{cut_uri}" alt="subject" /></div>
  <div class="grid-safe">
    <div class="eyebrow">{html.escape(pkg.cover_eyebrow)}</div>
    <div class="headline">{hl_html}</div>
  </div>
  <div class="brand">@ZERONOISECRICKET</div>
</body></html>"""


def render_reel_cover_png(
    pkg: ReelScriptPackage,
    out_png: Path,
    bg_photo: Optional[Path],
    cutout_photo: Optional[Path] = None,
) -> Path:
    html_str = build_reel_cover_html(pkg, bg_photo=bg_photo, cutout_photo=cutout_photo)
    out_png.parent.mkdir(parents=True, exist_ok=True)
    out_png.with_suffix(".html").write_text(html_str, encoding="utf-8")

    from playwright.sync_api import sync_playwright  # type: ignore

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1080, "height": 1920}, device_scale_factor=1)
        page.set_content(html_str, wait_until="load")
        page.screenshot(path=str(out_png), type="png")
        browser.close()
    return out_png
