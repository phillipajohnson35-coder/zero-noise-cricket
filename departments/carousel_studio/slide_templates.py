"""
Zero Noise Cricket v2.0 — Dept 2B: Studio-Grade HTML/CSS Carousel Slide Templates (1080x1350)
"""

from __future__ import annotations

import base64
import html
import re
from pathlib import Path
from typing import Optional

from core.schemas import CarouselDeck, CarouselSlide


def _data_uri(path: Optional[Path]) -> str:
    if not path or not path.exists():
        return ""
    mime = "image/png" if path.suffix.lower() == ".png" else "image/jpeg"
    return f"data:{mime};base64,{base64.b64encode(path.read_bytes()).decode('ascii')}"


def _hl(text: str, phrase: str, accent: str) -> str:
    esc = html.escape(text)
    if not phrase or len(phrase.strip()) < 2:
        return esc
    ep = html.escape(phrase.strip())
    return re.compile(re.escape(ep), re.IGNORECASE).sub(f'<span style="color:{accent};">{ep}</span>', esc, count=1)


def build_slide_html(
    deck: CarouselDeck,
    slide: CarouselSlide,
    total_slides: int,
    bg_photo: Optional[Path] = None,
    cutout_photo: Optional[Path] = None,
) -> str:
    accent = deck.theme_accent
    bg_uri = _data_uri(bg_photo)
    cut_uri = _data_uri(cutout_photo)
    pct = int(round((slide.slide_number / max(1, total_slides)) * 100))
    hl_html = _hl(slide.headline, slide.highlight_phrase, accent)

    if slide.role == "cover":
        cut_html = f'<div class="cutout"><img src="{cut_uri}" /></div>' if cut_uri else ""
        return f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"><style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{ width: 1080px; height: 1350px; overflow: hidden; font-family: 'Montserrat', 'Arial Black', sans-serif; background: #070B14; color: #fff; position: relative; }}
  .bg {{ position: absolute; inset: 0; background-image: url('{bg_uri}'); background-size: cover; background-position: center 20%; filter: brightness(0.45) saturate(1.1); }}
  .scrim {{ position: absolute; inset: 0; background: linear-gradient(180deg, rgba(7,11,20,0.45) 0%, rgba(7,11,20,0.18) 38%, rgba(7,11,20,0.96) 74%, #070B14 100%); }}
  .top {{ position: relative; z-index: 5; display: flex; justify-content: space-between; align-items: center; padding: 48px 54px; }}
  .pill {{ background: {accent}; color: #090D16; font-weight: 900; font-size: 22px; letter-spacing: 2px; padding: 11px 24px; border-radius: 10px; }}
  .counter {{ font-size: 22px; font-weight: 800; color: #CBD5E1; letter-spacing: 2px; }}
  .cutout {{ position: absolute; right: 20px; bottom: 260px; width: 640px; height: 780px; z-index: 4; display: flex; align-items: flex-end; justify-content: flex-end; }}
  .cutout img {{ max-width: 100%; max-height: 100%; object-fit: contain; filter: drop-shadow(0 20px 36px rgba(0,0,0,0.85)); }}
  .hero {{ position: absolute; left: 54px; right: 54px; bottom: 72px; z-index: 6; }}
  .headline {{ font-size: 74px; font-weight: 900; line-height: 1.06; margin-bottom: 24px; text-shadow: 0 8px 30px rgba(0,0,0,0.8); }}
  .footer {{ display: flex; justify-content: space-between; align-items: center; border-top: 1px solid rgba(255,255,255,0.18); padding-top: 20px; }}
  .swipe {{ background: {accent}; color: #090D16; font-weight: 900; font-size: 22px; padding: 12px 28px; border-radius: 999px; letter-spacing: 1.5px; }}
  .handle {{ font-size: 22px; font-weight: 700; color: #94A3B8; }}
  .prog {{ position: absolute; left: 0; bottom: 0; height: 10px; width: {pct}%; background: {accent}; z-index: 10; }}
</style></head><body>
  <div class="bg"></div><div class="scrim"></div>
  <div class="top"><div class="pill">{html.escape(slide.eyebrow.upper())}</div><div class="counter">01 / {total_slides:02d}</div></div>
  {cut_html}
  <div class="hero">
    <div class="headline">{hl_html}</div>
    <div class="footer"><div class="swipe">SWIPE TO BREAKDOWN &rarr;</div><div class="handle">@zeronoisecricket</div></div>
  </div>
  <div class="prog"></div>
</body></html>"""

    if slide.role == "cta":
        bullets = "".join(f'<div class="pt">{html.escape(b)}</div>' for b in slide.body_points[:2])
        return f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"><style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{ width: 1080px; height: 1350px; overflow: hidden; font-family: 'Montserrat', sans-serif; background: radial-gradient(circle at 50% 30%, {accent}2A 0%, #070B14 68%); color: #fff; display: flex; flex-direction: column; justify-content: space-between; padding: 56px; position: relative; }}
  .top {{ display: flex; justify-content: space-between; align-items: center; }}
  .pill {{ background: {accent}; color: #090D16; font-weight: 900; font-size: 22px; letter-spacing: 2px; padding: 11px 24px; border-radius: 10px; }}
  .counter {{ font-size: 22px; font-weight: 800; color: #94A3B8; letter-spacing: 2px; }}
  .mid {{ text-align: center; padding: 0 24px; }}
  .headline {{ font-size: 66px; font-weight: 900; line-height: 1.12; margin-bottom: 32px; }}
  .pt {{ font-size: 30px; font-weight: 600; color: #CBD5E1; margin-bottom: 16px; line-height: 1.4; }}
  .cta-box {{ margin: 36px auto 0; display: inline-block; background: {accent}; color: #090D16; font-size: 26px; font-weight: 900; padding: 20px 42px; border-radius: 999px; letter-spacing: 1.5px; }}
  .foot {{ display: flex; justify-content: space-between; border-top: 1px solid rgba(255,255,255,0.16); padding-top: 22px; font-size: 22px; font-weight: 700; color: #94A3B8; }}
  .prog {{ position: absolute; left: 0; bottom: 0; height: 10px; width: 100%; background: {accent}; }}
</style></head><body>
  <div class="top"><div class="pill">{html.escape(slide.eyebrow.upper())}</div><div class="counter">{slide.slide_number:02d} / {total_slides:02d}</div></div>
  <div class="mid">
    <div class="headline">{hl_html}</div>
    {bullets}
    <div class="cta-box">SAVE THIS POST &bull; DROP YOUR TAKE BELOW</div>
  </div>
  <div class="foot"><span>FOLLOW @ZERONOISECRICKET</span><span>ZERO NOISE ANALYSIS</span></div>
  <div class="prog"></div>
</body></html>"""

    # Content slides (stat_card / breakdown / comparison)
    stat_html = (
        f'<div class="stat-box"><div class="sval">{html.escape(slide.stat_callout)}</div>'
        f'<div class="scap">{html.escape(slide.stat_caption or slide.eyebrow)}</div></div>'
        if slide.stat_callout
        else ""
    )
    pts_html = "".join(
        f'<div class="bullet"><span class="dot"></span><span>{html.escape(b)}</span></div>'
        for b in slide.body_points[:3]
    )
    return f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"><style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{ width: 1080px; height: 1350px; overflow: hidden; font-family: 'Montserrat', sans-serif; background: #070B14; color: #fff; position: relative; }}
  .bg {{ position: absolute; inset: 0; background-image: url('{bg_uri}'); background-size: cover; background-position: center; filter: blur(14px) brightness(0.18); transform: scale(1.06); }}
  .wrap {{ position: relative; z-index: 4; height: 100%; display: flex; flex-direction: column; justify-content: space-between; padding: 54px; }}
  .top {{ display: flex; justify-content: space-between; align-items: center; }}
  .pill {{ border: 2px solid {accent}; color: {accent}; font-weight: 900; font-size: 21px; letter-spacing: 2px; padding: 10px 22px; border-radius: 10px; }}
  .counter {{ font-size: 22px; font-weight: 800; color: #94A3B8; letter-spacing: 2px; }}
  .main {{ display: flex; flex-direction: column; gap: 30px; }}
  .headline {{ font-size: 58px; font-weight: 900; line-height: 1.12; }}
  .stat-box {{ background: rgba(255,255,255,0.06); border-left: 8px solid {accent}; border-radius: 20px; padding: 28px 34px; display: flex; align-items: baseline; gap: 24px; }}
  .sval {{ font-size: 86px; font-weight: 900; color: {accent}; line-height: 1; }}
  .scap {{ font-size: 28px; font-weight: 700; color: #E2E8F0; text-transform: uppercase; letter-spacing: 1px; }}
  .bullets {{ display: flex; flex-direction: column; gap: 20px; }}
  .bullet {{ display: flex; align-items: flex-start; gap: 20px; background: rgba(15,23,42,0.82); border: 1px solid rgba(255,255,255,0.12); border-radius: 18px; padding: 26px 30px; font-size: 31px; font-weight: 600; line-height: 1.38; color: #F1F5F9; }}
  .dot {{ flex-shrink: 0; width: 14px; height: 14px; border-radius: 50%; background: {accent}; margin-top: 14px; }}
  .foot {{ display: flex; justify-content: space-between; align-items: center; border-top: 1px solid rgba(255,255,255,0.14); padding-top: 20px; font-size: 21px; font-weight: 700; color: #94A3B8; }}
  .prog {{ position: absolute; left: 0; bottom: 0; height: 10px; width: {pct}%; background: {accent}; z-index: 10; }}
</style></head><body>
  <div class="bg"></div>
  <div class="wrap">
    <div class="top"><div class="pill">{html.escape(slide.eyebrow.upper())}</div><div class="counter">{slide.slide_number:02d} / {total_slides:02d}</div></div>
    <div class="main">
      <div class="headline">{hl_html}</div>
      {stat_html}
      <div class="bullets">{pts_html}</div>
    </div>
    <div class="foot"><span>@zeronoisecricket</span><span>SWIPE &rarr;</span></div>
  </div>
  <div class="prog"></div>
</body></html>"""
