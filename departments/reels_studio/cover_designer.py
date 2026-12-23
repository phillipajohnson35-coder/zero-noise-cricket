"""
Zero Noise Cricket v2.0 — Dept 3C: Viral Poster-Style Reel Cover Designer (1080x1920)
Renders high-CTR Instagram Reel covers with player cutouts, radial rays, bold highlight typography,
and an automatic 2D/3D broadcast cricket motion-graphic poster fallback if no real photo is found.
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


def _fallback_3d_cricket_svg(accent: str) -> str:
    return f"""
    <div class="stage-3d">
      <div class="pitch-floor"><div class="pitch-strip"></div></div>
      <svg class="hero-svg" viewBox="0 0 1080 1920" xmlns="http://www.w3.org/2000/svg">
        <defs>
          <radialGradient id="cBall" cx="35%" cy="35%" r="65%">
            <stop offset="0%" stop-color="#FFFFFF"/>
            <stop offset="38%" stop-color="{accent}"/>
            <stop offset="100%" stop-color="#991B1B"/>
          </radialGradient>
        </defs>
        <g transform="translate(540, 740)" opacity="0.45">
          <circle cx="0" cy="0" r="320" fill="none" stroke="{accent}" stroke-width="4" stroke-dasharray="20 14"/>
          <circle cx="0" cy="0" r="220" fill="none" stroke="#94A3B8" stroke-width="2.5" stroke-dasharray="10 10"/>
          <circle cx="0" cy="0" r="130" fill="none" stroke="{accent}" stroke-width="3"/>
        </g>
        <g transform="translate(540, 820)">
          <rect x="-72" y="-210" width="22" height="310" rx="11" fill="#F8FAFC"/>
          <rect x="-11" y="-210" width="22" height="310" rx="11" fill="#F8FAFC"/>
          <rect x="50" y="-210" width="22" height="310" rx="11" fill="#F8FAFC"/>
          <rect x="-75" y="-228" width="68" height="15" rx="7" fill="{accent}"/>
          <rect x="7" y="-228" width="68" height="15" rx="7" fill="{accent}"/>
          <ellipse cx="0" cy="112" rx="140" ry="22" fill="{accent}" opacity="0.35"/>
        </g>
        <path d="M 110 920 Q 540 310 970 920" fill="none" stroke="{accent}" stroke-width="9" stroke-dasharray="18 12" opacity="0.8"/>
        <circle cx="770" cy="590" r="46" fill="{accent}" opacity="0.28"/>
        <circle cx="770" cy="590" r="28" fill="url(#cBall)" stroke="#FFFFFF" stroke-width="3"/>
      </svg>
    </div>"""


def build_reel_cover_html(
    pkg: ReelScriptPackage,
    bg_photo: Optional[Path],
    cutout_photo: Optional[Path] = None,
) -> str:
    accent = pkg.theme_accent or "#F5B800"
    bg_uri = _uri(bg_photo)
    cut_uri = _uri(cutout_photo or bg_photo)
    has_photo = bool(bg_uri or cut_uri)
    hl_html = _highlight(pkg.cover_headline, pkg.cover_highlight, accent)

    hero_layer = (
        f'<div class="bg"></div><div class="rays"></div><div class="vignette"></div>'
        f'<div class="cutout"><img src="{cut_uri}" alt="subject" /></div>'
        if has_photo
        else f'{_fallback_3d_cricket_svg(accent)}<div class="rays"></div><div class="vignette"></div>'
    )

    return f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"><style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{ width: 1080px; height: 1920px; overflow: hidden; font-family: 'Montserrat', 'Impact', sans-serif; background: radial-gradient(circle at 50% 30%, {accent}2A 0%, #0B1426 52%, #050811 100%); color: #fff; position: relative; }}
  .bg {{ position: absolute; inset: 0; background-image: url('{bg_uri}'); background-size: cover; background-position: center; filter: blur(12px) brightness(0.28) saturate(1.2); transform: scale(1.08); }}
  .stage-3d {{ position: absolute; inset: 0; overflow: hidden; }}
  .pitch-floor {{ position: absolute; left: -240px; right: -240px; bottom: -120px; height: 960px; perspective: 820px; }}
  .pitch-floor::before {{ content: ''; position: absolute; inset: 0; transform: rotateX(64deg); transform-origin: center bottom; background-image: linear-gradient(to right, {accent}2A 2px, transparent 2px), linear-gradient(to bottom, {accent}2A 2px, transparent 2px); background-size: 120px 120px; }}
  .pitch-strip {{ position: absolute; left: 50%; top: 0; bottom: 0; width: 220px; transform: translateX(-50%) rotateX(64deg); transform-origin: center bottom; background: linear-gradient(180deg, transparent 0%, {accent}38 45%, {accent}60 100%); border-left: 3px solid {accent}88; border-right: 3px solid {accent}88; }}
  .hero-svg {{ position: absolute; inset: 0; width: 1080px; height: 1920px; }}
  .rays {{ position: absolute; inset: 0; background: repeating-conic-gradient(from 0deg at 50% 45%, {accent}1E 0deg 10deg, transparent 10deg 20deg), radial-gradient(circle at 50% 45%, {accent}38 0%, transparent 58%); }}
  .vignette {{ position: absolute; inset: 0; background: linear-gradient(180deg, rgba(7,11,20,0.68) 0%, transparent 25%, transparent 58%, rgba(7,11,20,0.98) 88%); }}
  .cutout {{ position: absolute; left: 50%; transform: translateX(-50%); bottom: 420px; width: 920px; height: 1120px; z-index: 4; display: flex; align-items: flex-end; justify-content: center; }}
  .cutout img {{ max-width: 100%; max-height: 100%; object-fit: contain; filter: drop-shadow(0 24px 48px rgba(0,0,0,0.9)); }}
  /* Center-safe zone for 1:1 / 4:5 Instagram profile grid crop */
  .grid-safe {{ position: absolute; left: 54px; right: 54px; bottom: 340px; z-index: 7; text-align: center; }}
  .eyebrow {{ display: inline-block; background: {accent}; color: #090D16; font-size: 26px; font-weight: 900; letter-spacing: 2.5px; padding: 12px 30px; border-radius: 999px; margin-bottom: 24px; box-shadow: 0 10px 28px rgba(0,0,0,0.6); }}
  .headline {{ font-size: 86px; font-weight: 900; line-height: 1.04; text-transform: uppercase; text-shadow: 0 10px 32px rgba(0,0,0,0.95), 0 0 2px #000; }}
  .brand {{ position: absolute; left: 0; right: 0; bottom: 120px; z-index: 7; text-align: center; font-size: 24px; font-weight: 800; letter-spacing: 3px; color: #94A3B8; }}
</style></head><body>
  {hero_layer}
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
