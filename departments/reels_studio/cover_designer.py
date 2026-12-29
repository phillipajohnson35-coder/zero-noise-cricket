"""
Zero Noise Cricket v2.0 — Dept 3C: High-CTR Viral Reel Cover Designer (1080x1920)
Built directly from 10 decoded viral cricket covers (127K to 5.8M views):
  1. `scrapbook_polaroid`: Cream grid-paper board, bold black condensed headline + yellow highlighter bar,
     2-3 taped tilted Polaroid player cards (or clean 2D illustrated jersey Polaroids if photo unavailable),
     hand-drawn red SVG circle + curved red arrow pointing at the twist badge (CAPTAIN / OUT / ₹6 CR).
  2. `dramatic_cutout`: Dark blurred stadium spotlight, stacked white + fiery red/yellow power headline,
     optional distressed red rubber stamp (BANNED / SHOCKING), crisp red stat pill, dramatic hero cutout
     (or 3D cricket stadium stage), and red player name bar above IG safe zone.
  3. `broadcast_gold`: Deep navy floodlight + 3D perspective floor grid, gold eyebrow + massive gold title,
     glowing gold-bordered match/news frame, white summary stat pill, and clean brand mark.
All 3 templates keep key typography & faces centered inside Instagram's 4:5 profile-grid safe zone
and NEVER include stray subtitle fragments.
"""

from __future__ import annotations

import base64
import hashlib
import html
import re
from pathlib import Path
from typing import List, Optional

from core.schemas import ReelScriptPackage


def _uri(path: Optional[Path]) -> str:
    if not path or not path.exists():
        return ""
    mime = "image/png" if path.suffix.lower() == ".png" else "image/jpeg"
    return f"data:{mime};base64,{base64.b64encode(path.read_bytes()).decode('ascii')}"


def _split_headline(headline: str, highlight: str) -> tuple[str, str]:
    hl = headline.strip()
    hi = highlight.strip()
    if hi and hi.lower() in hl.lower():
        m = re.search(re.escape(hi), hl, flags=re.IGNORECASE)
        if m:
            before = hl[:m.start()].strip()
            matched = hl[m.start():m.end()].strip()
            after = hl[m.end():].strip()
            if before and not after:
                return before, matched
            if not before and after:
                return matched, after
    words = hl.split()
    if len(words) >= 4:
        mid = len(words) // 2
        return " ".join(words[:mid]), " ".join(words[mid:])
    if len(words) >= 2:
        return " ".join(words[:-1]), words[-1]
    return hl, ""


def _jersey_polaroid_svg(name: str, num: str, jersey_bg: str = "#1D4ED8", accent: str = "#F5B800") -> str:
    safe_name = html.escape((name or "CRICKETER").upper()[:16])
    safe_num = html.escape(num)
    return f"""
    <svg viewBox="0 0 360 360" xmlns="http://www.w3.org/2000/svg" style="width:100%;height:100%;display:block;background:linear-gradient(180deg,#DBEAFE 0%,#BFDBFE 100%);">
      <defs>
        <linearGradient id="jGrad_{safe_num}" x1="0%" y1="0%" x2="100%" y2="100%">
          <stop offset="0%" stop-color="{jersey_bg}"/>
          <stop offset="100%" stop-color="#0F172A"/>
        </linearGradient>
      </defs>
      <circle cx="180" cy="118" r="54" fill="#1E293B"/>
      <path d="M 65 360 L 90 218 Q 180 185 270 218 L 295 360 Z" fill="url(#jGrad_{safe_num})"/>
      <path d="M 142 204 L 180 236 L 218 204" fill="none" stroke="{accent}" stroke-width="8" stroke-linecap="round"/>
      <text x="180" y="298" text-anchor="middle" fill="#FFFFFF" font-family="Impact,Arial Black,sans-serif" font-size="68" font-weight="900">{safe_num}</text>
      <text x="180" y="336" text-anchor="middle" fill="{accent}" font-family="Montserrat,Arial,sans-serif" font-size="22" font-weight="800" letter-spacing="2">{safe_name}</text>
    </svg>"""


def _build_scrapbook_polaroid_cover(
    pkg: ReelScriptPackage,
    photos: List[Path],
    player_labels: List[str],
) -> str:
    line1, line2 = _split_headline(pkg.cover_headline, pkg.cover_highlight)
    stamp = (pkg.cover_stamp or "TWIST").upper()[:16]
    stat_pill = (pkg.cover_stat_pill or "").upper()[:36]

    # Deduplicate labels preserving order
    labels: List[str] = []
    seen_lbl: set = set()
    for lbl in player_labels:
        clean = lbl.strip().upper()[:18]
        if clean and clean not in seen_lbl:
            seen_lbl.add(clean)
            labels.append(clean)
    for kw in (pkg.seo_keywords or []):
        clean = kw.strip().upper()[:18]
        if clean and clean not in seen_lbl and len(labels) < 3:
            seen_lbl.add(clean)
            labels.append(clean)
    while len(labels) < 3:
        labels.append(f"PLAYER {len(labels) + 1}")

    uris = [_uri(p) for p in photos[:3] if p and p.exists()]
    uris = [u for u in uris if u]
    unique_count = len(uris)

    colors = ["#1D4ED8", "#DC2626", "#0284C7"]
    nums = ["18", "45", "07"]

    def _card_img(idx: int) -> str:
        if idx < len(uris) and uris[idx]:
            return f'<img src="{uris[idx]}" alt="player" />'
        return _jersey_polaroid_svg(labels[idx], nums[idx], colors[idx])

    if unique_count >= 3:
        cards_html = f"""
  <div class="polaroid p-left">
    <div class="tape"></div>
    <div class="photo-box">{_card_img(1)}</div>
    <div class="p-label">{html.escape(labels[1])}</div>
  </div>

  <div class="polaroid p-right">
    <div class="tape"></div>
    <div class="photo-box">{_card_img(2)}</div>
    <div class="p-label">{html.escape(labels[2])}</div>
  </div>

  <div class="polaroid p-center">
    <div class="tape"></div>
    <div class="twist-pill">{html.escape(stamp)}</div>
    <div class="photo-box">{_card_img(0)}</div>
    <div class="p-label">{html.escape(labels[0])}</div>
  </div>

  <svg class="doodle-svg" viewBox="0 0 1080 1920" xmlns="http://www.w3.org/2000/svg">
    <path d="M 240 1070 Q 250 1185 320 1245" fill="none" stroke="#DC2626" stroke-width="11" stroke-linecap="round"/>
    <path d="M 294 1248 L 326 1248 L 315 1218" fill="none" stroke="#DC2626" stroke-width="11" stroke-linecap="round" stroke-linejoin="round"/>
    <path d="M 850 1075 Q 845 1175 768 1235" fill="none" stroke="#DC2626" stroke-width="11" stroke-linecap="round"/>
    <path d="M 792 1240 L 762 1238 L 774 1208" fill="none" stroke="#DC2626" stroke-width="11" stroke-linecap="round" stroke-linejoin="round"/>
    <ellipse cx="678" cy="990" rx="115" ry="44" fill="none" stroke="#DC2626" stroke-width="9" transform="rotate(-3 678 990)"/>
    <path d="M 945 1135 Q 920 1020 804 992" fill="none" stroke="#DC2626" stroke-width="10" stroke-linecap="round"/>
    <path d="M 824 975 L 798 991 L 820 1012" fill="none" stroke="#DC2626" stroke-width="10" stroke-linecap="round" stroke-linejoin="round"/>
  </svg>"""
    elif unique_count == 2:
        cards_html = f"""
  <div class="polaroid" style="width:470px; top:680px; left:52px; transform:rotate(-4.5deg); z-index:4; padding:18px 18px 60px 18px;">
    <div class="tape"></div>
    <div class="photo-box" style="height:490px;">{_card_img(0)}</div>
    <div class="p-label" style="background:#FACC15; padding:5px 10px; border-radius:4px;">{html.escape(labels[0])}</div>
  </div>
  <div class="polaroid" style="width:470px; top:735px; right:52px; transform:rotate(4.5deg); z-index:5; padding:18px 18px 60px 18px;">
    <div class="tape"></div>
    <div class="twist-pill">{html.escape(stamp)}</div>
    <div class="photo-box" style="height:490px;">{_card_img(1)}</div>
    <div class="p-label" style="background:#FACC15; padding:5px 10px; border-radius:4px;">{html.escape(labels[1])}</div>
  </div>
  <div style="position:absolute; top:940px; left:50%; transform:translateX(-50%); z-index:9; width:108px; height:108px; border-radius:50%; background:#DC2626; color:#FFFFFF; display:flex; align-items:center; justify-content:center; font-size:48px; font-weight:900; border:6px solid #FFFFFF; box-shadow:0 12px 26px rgba(0,0,0,0.35);">VS</div>"""
    else:
        pill_html = (
            f'<div style="position:absolute; top:1440px; left:50%; transform:translateX(-50%); z-index:9; '
            f'background:#111111; color:#FACC15; font-family:Montserrat,sans-serif; font-size:32px; font-weight:900; '
            f'padding:14px 36px; border-radius:14px; letter-spacing:2px; box-shadow:0 12px 26px rgba(0,0,0,0.28);">'
            f'{html.escape(stat_pill)}</div>'
        ) if stat_pill else ""
        cards_html = f"""
  <div class="polaroid" style="width:680px; top:660px; left:50%; transform:translateX(-50%) rotate(-2deg); z-index:5; padding:24px 24px 76px 24px;">
    <div class="tape" style="width:200px; height:48px; top:-26px;"></div>
    <div class="twist-pill" style="top:32px; right:32px; font-size:32px; padding:10px 24px;">{html.escape(stamp)}</div>
    <div class="photo-box" style="height:640px;">{_card_img(0)}</div>
    <div class="p-label" style="background:#FACC15; padding:8px 16px; border-radius:6px; font-size:36px; bottom:14px;">{html.escape(labels[0])}</div>
  </div>
  {pill_html}
  <svg class="doodle-svg" viewBox="0 0 1080 1920" xmlns="http://www.w3.org/2000/svg">
    <ellipse cx="755" cy="726" rx="132" ry="48" fill="none" stroke="#DC2626" stroke-width="10" transform="rotate(-3 755 726)"/>
    <path d="M 970 910 Q 950 770 890 735" fill="none" stroke="#DC2626" stroke-width="10" stroke-linecap="round"/>
    <path d="M 910 718 L 884 734 L 906 756" fill="none" stroke="#DC2626" stroke-width="10" stroke-linecap="round" stroke-linejoin="round"/>
  </svg>"""

    return f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"><style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    width: 1080px; height: 1920px; overflow: hidden; position: relative;
    font-family: 'Impact', 'Arial Black', 'Montserrat', sans-serif;
    background-color: #EFE8DC;
    background-image:
      linear-gradient(to right, rgba(120,108,88,0.14) 2px, transparent 2px),
      linear-gradient(to bottom, rgba(120,108,88,0.14) 2px, transparent 2px),
      radial-gradient(circle at 50% 45%, rgba(255,252,244,0.65) 0%, rgba(214,202,182,0.55) 100%);
    background-size: 90px 90px, 90px 90px, 100% 100%;
    color: #111111;
  }}
  .headline-wrap {{
    position: absolute; top: 240px; left: 56px; right: 56px; text-align: center; z-index: 6;
  }}
  .hl-top {{
    font-size: 98px; font-weight: 900; line-height: 1.02; letter-spacing: 1px;
    text-transform: uppercase; color: #111111; margin-bottom: 14px;
  }}
  .hl-hi {{
    display: inline-block; font-size: 112px; font-weight: 900; line-height: 1.02;
    text-transform: uppercase; color: #111111;
    background: #FACC15; padding: 8px 28px; border-radius: 14px;
    transform: rotate(-1.2deg);
    box-shadow: 0 8px 20px rgba(0,0,0,0.12);
  }}
  .polaroid {{
    position: absolute; background: #FFFFFF; padding: 18px 18px 56px 18px;
    box-shadow: 0 22px 46px rgba(35,28,18,0.28); border: 1px solid rgba(0,0,0,0.08);
  }}
  .polaroid .photo-box {{
    width: 100%; height: 360px; overflow: hidden; background: #DBEAFE;
  }}
  .polaroid img {{ width: 100%; height: 100%; object-fit: cover; object-position: top center; }}
  .polaroid .p-label {{
    position: absolute; left: 16px; right: 16px; bottom: 12px; text-align: center;
    font-size: 28px; font-weight: 900; letter-spacing: 1.5px; color: #111111;
  }}
  .tape {{
    position: absolute; top: -22px; left: 50%; transform: translateX(-50%) rotate(-2deg);
    width: 150px; height: 42px; background: rgba(235, 224, 196, 0.88);
    box-shadow: 0 2px 6px rgba(0,0,0,0.12);
  }}
  .p-left {{ width: 410px; top: 610px; left: 66px; transform: rotate(-5.5deg); z-index: 3; }}
  .p-right {{ width: 410px; top: 615px; right: 66px; transform: rotate(5.2deg); z-index: 3; }}
  .p-center {{ width: 455px; top: 940px; left: 50%; transform: translateX(-50%) rotate(-1.5deg); z-index: 5; }}
  .p-center .photo-box {{ height: 400px; }}
  .p-center .p-label {{ background: #FACC15; padding: 4px 10px; border-radius: 4px; }}
  .twist-pill {{
    position: absolute; top: 24px; right: 24px; z-index: 9;
    background: #FACC15; color: #111111; font-size: 26px; font-weight: 900;
    padding: 8px 18px; border-radius: 8px; letter-spacing: 1.5px;
    box-shadow: 0 6px 14px rgba(0,0,0,0.22);
  }}
  .doodle-svg {{ position: absolute; inset: 0; width: 1080px; height: 1920px; z-index: 8; pointer-events: none; }}
  .brand {{
    position: absolute; left: 0; right: 0; bottom: 145px; text-align: center; z-index: 9;
    font-family: 'Montserrat', sans-serif; font-size: 26px; font-weight: 900;
    letter-spacing: 3px; color: #334155;
  }}
</style></head><body>
  <div class="headline-wrap">
    <div class="hl-top">{html.escape(line1)}</div>
    {f'<div class="hl-hi">{html.escape(line2)}</div>' if line2 else ''}
  </div>
  {cards_html}
  <div class="brand">@ZERONOISECRICKET</div>
</body></html>"""


def _build_dramatic_cutout_cover(
    pkg: ReelScriptPackage,
    bg_photo: Optional[Path],
    cutout_photo: Optional[Path],
    player_label: str,
    extra_cutouts: Optional[List[Path]] = None,
    player_labels: Optional[List[str]] = None,
) -> str:
    line1, line2 = _split_headline(pkg.cover_headline, pkg.cover_highlight)
    accent = pkg.theme_accent or "#EF4444"
    bg_uri = _uri(bg_photo)
    cut_uri = _uri(cutout_photo or bg_photo)
    stamp = (pkg.cover_stamp or "").upper()[:14]
    stat_pill = (pkg.cover_stat_pill or pkg.cover_eyebrow or "").upper()[:36]
    name_bar = (player_label or (pkg.seo_keywords[0] if pkg.seo_keywords else "CRICKET")).upper()[:26]

    cut_list = [p for p in ([cutout_photo] if cutout_photo else []) + (extra_cutouts or []) if p and p.exists()]
    # Deduplicate cutouts by hash
    uniq_cuts = []
    seen_ch = set()
    for cp in cut_list:
        h = hashlib.md5(cp.read_bytes()).hexdigest()
        if h not in seen_ch:
            seen_ch.add(h)
            uniq_cuts.append(_uri(cp))

    _BAD_COVER_LABELS = {
        "YES", "NO", "VOTE", "POLL", "VERDICT", "BREAKDOWN", "RECORD", "ARCHIVE",
        "CRICKET", "HISTORIC", "SHOCK", "TWIST", "LEGEND", "STAR", "RIVAL", "UNKNOWN",
        "MYSTERY", "MYSTERY LEGEND", "MYSTERY PLAYER", "FACT", "NEWS", "COMEBACK",
    }
    lbls = [
        l.strip().upper()[:20]
        for l in (player_labels or [])
        if l and l.strip() and l.strip().upper() not in _BAD_COVER_LABELS
    ]
    if len(lbls) < 2:
        for kw in (pkg.seo_keywords or []):
            clean_k = kw.strip().upper()[:20]
            if (
                clean_k
                and clean_k not in lbls
                and clean_k not in _BAD_COVER_LABELS
                and " VS " not in f" {clean_k} "
                and not any(x in clean_k for x in ("IPL", "CRICKET", "ODI", "T20", "TEST", "TEAM", "WORLD CUP", "CUP"))
            ):
                lbls.append(clean_k)
            if len(lbls) >= 2:
                break
    left_lbl = lbls[0] if len(lbls) >= 1 else name_bar
    right_lbl = lbls[1] if len(lbls) >= 2 else ""

    reel_mode = getattr(pkg, "mode", "live_explainer")
    # Only render a 2-player VS cover when the cover headline itself is a head-to-head VS/YA debate AND we have 2 valid distinct player names!
    is_vs_cover = bool(re.search(r"\b(?:VS|YA)\b", pkg.cover_headline or "", re.IGNORECASE)) and bool(right_lbl) and right_lbl != left_lbl
    if is_vs_cover and len(uniq_cuts) >= 2:
        hero_html = (
            '<div class="dual-cutouts">'
            f'  <img class="cut-left" src="{uniq_cuts[0]}" alt="p1" />'
            '  <div class="vs-orb">VS</div>'
            f'  <img class="cut-right" src="{uniq_cuts[1]}" alt="p2" />'
            '</div>'
            '<div class="cutout-fade"></div>'
            '<div class="dual-ribbons">'
            f'  <div class="name-pill">{html.escape(left_lbl)}</div>'
            f'  <div class="name-pill">{html.escape(right_lbl)}</div>'
            '</div>'
        )
        single_ribbon_html = ""
    elif len(uniq_cuts) == 1:
        hero_html = f'<div class="cutout"><img src="{uniq_cuts[0]}" alt="hero" /></div><div class="cutout-fade"></div>'
        single_ribbon_html = f'<div class="name-ribbon">{html.escape(name_bar)}</div>'
    elif cut_uri:
        hero_html = f'<div class="cutout"><img src="{cut_uri}" alt="hero" /></div><div class="cutout-fade"></div>'
        single_ribbon_html = f'<div class="name-ribbon">{html.escape(name_bar)}</div>'
    else:
        hero_html = f'<div class="cutout">{_jersey_polaroid_svg(name_bar, "18", "#B91C1C", "#FACC15")}</div>'
        single_ribbon_html = f'<div class="name-ribbon">{html.escape(name_bar)}</div>' 

    return f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"><style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    width: 1080px; height: 1920px; overflow: hidden; position: relative;
    font-family: 'Impact', 'Arial Black', 'Montserrat', sans-serif;
    background: radial-gradient(circle at 50% 42%, #3B1219 0%, #14080D 55%, #07070A 100%);
    color: #FFFFFF;
  }}
  .bg {{
    position: absolute; inset: 0;
    background-image: url('{bg_uri}'); background-size: cover; background-position: center;
    filter: blur(14px) brightness(0.28) saturate(1.25); transform: scale(1.1);
  }}
  .glow {{
    position: absolute; inset: 0;
    background: radial-gradient(circle at 50% 54%, {accent}44 0%, transparent 56%),
                linear-gradient(180deg, rgba(8,8,12,0.82) 0%, rgba(8,8,12,0.18) 38%, rgba(8,8,12,0.92) 92%);
  }}
  .stamp {{
    position: absolute; top: 108px; right: 54px; padding: 10px 26px; z-index: 8;
    border: 5px solid rgba(239,68,68,0.88); border-radius: 12px;
    background: rgba(15,8,12,0.72);
    color: #EF4444; font-size: 30px; font-weight: 900; letter-spacing: 3px;
    transform: rotate(7deg);
    box-shadow: 0 10px 24px rgba(0,0,0,0.65);
  }}
  .header {{
    position: absolute; top: 255px; left: 54px; right: 54px; text-align: center; z-index: 7;
  }}
  .hl-1 {{
    font-size: 98px; font-weight: 900; line-height: 1.0; text-transform: uppercase;
    color: #FFFFFF; text-shadow: 0 10px 30px rgba(0,0,0,0.95);
  }}
  .hl-2 {{
    font-size: 118px; font-weight: 900; line-height: 1.02; text-transform: uppercase;
    color: #FACC15; text-shadow: 0 12px 34px rgba(0,0,0,0.95); margin-top: 6px;
  }}
  .stat-pill {{
    display: inline-block; margin-top: 22px; background: #DC2626; color: #FFFFFF;
    font-family: 'Montserrat', sans-serif; font-size: 28px; font-weight: 900;
    letter-spacing: 2px; padding: 12px 30px; border-radius: 10px;
    box-shadow: 0 12px 28px rgba(0,0,0,0.75);
  }}
  .cutout {{
    position: absolute; left: 50%; transform: translateX(-50%);
    bottom: 220px; width: 920px; height: 980px; z-index: 5;
    display: flex; align-items: flex-end; justify-content: center;
  }}
  .cutout img {{
    max-width: 100%; max-height: 100%; object-fit: contain;
    filter: drop-shadow(6px 0 0 #FFFFFF) drop-shadow(-6px 0 0 #FFFFFF) drop-shadow(0 6px 0 #FFFFFF) drop-shadow(0 -6px 0 #FFFFFF) drop-shadow(4px 4px 0 #FFFFFF) drop-shadow(-4px -4px 0 #FFFFFF) drop-shadow(4px -4px 0 #FFFFFF) drop-shadow(-4px 4px 0 #FFFFFF) drop-shadow(0 26px 46px rgba(0,0,0,0.94));
  }}
  .dual-cutouts {{
    position: absolute; left: 24px; right: 24px; bottom: 210px; height: 960px; z-index: 5;
    display: flex; align-items: flex-end; justify-content: space-between;
  }}
  .dual-cutouts img {{
    width: 52%; max-height: 940px; object-fit: contain; object-position: bottom center;
    filter: drop-shadow(6px 0 0 #FFFFFF) drop-shadow(-6px 0 0 #FFFFFF) drop-shadow(0 6px 0 #FFFFFF) drop-shadow(0 -6px 0 #FFFFFF) drop-shadow(4px 4px 0 #FFFFFF) drop-shadow(-4px -4px 0 #FFFFFF) drop-shadow(4px -4px 0 #FFFFFF) drop-shadow(-4px 4px 0 #FFFFFF) drop-shadow(0 26px 46px rgba(0,0,0,0.94));
  }}
  .dual-cutouts .cut-left {{ transform: translateX(18px); }}
  .dual-cutouts .cut-right {{ transform: translateX(-18px); }}
  .vs-orb {{
    position: absolute; left: 50%; top: 46%; transform: translate(-50%, -50%); z-index: 9;
    width: 124px; height: 124px; border-radius: 50%; background: #DC2626;
    border: 8px solid #FFFFFF; color: #FFFFFF; font-size: 46px; font-weight: 900;
    display: flex; align-items: center; justify-content: center;
    box-shadow: 0 18px 40px rgba(0,0,0,0.85);
  }}
  .cutout-fade {{
    position: absolute; left: 0; right: 0; bottom: 180px; height: 150px; z-index: 6;
    background: linear-gradient(180deg, rgba(7,7,10,0) 0%, rgba(7,7,10,0.92) 72%, rgba(7,7,10,1) 100%);
    pointer-events: none;
  }}
  .dual-ribbons {{
    position: absolute; left: 44px; right: 44px; bottom: 230px; z-index: 8;
    display: flex; justify-content: space-between; gap: 24px;
  }}
  .name-pill {{
    flex: 1; text-align: center;
    background: #DC2626; color: #FFFFFF; font-size: 32px; font-weight: 900;
    letter-spacing: 2px; padding: 12px 18px; border-radius: 8px;
    border: 3px solid rgba(255,255,255,0.85);
    box-shadow: 0 14px 32px rgba(0,0,0,0.85); white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
  }}
  .name-ribbon {{
    position: absolute; left: 50%; transform: translateX(-50%); bottom: 245px; z-index: 8;
    background: #DC2626; color: #FFFFFF; font-size: 38px; font-weight: 900;
    letter-spacing: 3px; padding: 12px 42px; border-radius: 8px;
    border: 3px solid rgba(255,255,255,0.85);
    box-shadow: 0 14px 32px rgba(0,0,0,0.85); white-space: nowrap;
  }}
  .brand {{
    position: absolute; left: 0; right: 0; bottom: 130px; z-index: 8; text-align: center;
    font-family: 'Montserrat', sans-serif; font-size: 24px; font-weight: 800;
    letter-spacing: 3px; color: #CBD5E1;
  }}
</style></head><body>
  {f'<div class="bg"></div>' if bg_uri else ''}
  <div class="glow"></div>
  {f'<div class="stamp">{html.escape(stamp)}</div>' if stamp else ''}
  <div class="header">
    <div class="hl-1">{html.escape(line1)}</div>
    {f'<div class="hl-2">{html.escape(line2)}</div>' if line2 else ''}
    {f'<div class="stat-pill">{html.escape(stat_pill)}</div>' if stat_pill else ''}
  </div>
  {hero_html}
  {single_ribbon_html}
  <div class="brand">@ZERONOISECRICKET</div>
</body></html>"""


def _build_broadcast_gold_cover(
    pkg: ReelScriptPackage,
    bg_photo: Optional[Path],
    player_label: str,
    reel_mode: str = "",
) -> str:
    reel_mode = reel_mode or getattr(pkg, "mode", "live_explainer")
    accent = pkg.theme_accent or "#FACC15"
    bg_uri = _uri(bg_photo)
    stat_pill = (pkg.cover_stat_pill or " • ".join(pkg.seo_keywords[:3])).upper()[:42]
    stamp = (pkg.cover_stamp or pkg.cover_eyebrow or "OFFICIAL BREAKDOWN").upper()[:26]

    frame_inner = (
        f'<img src="{bg_uri}" alt="match" />'
        if bg_uri
        else _jersey_polaroid_svg(player_label or "TEAM INDIA", "07", "#1D4ED8", accent)
    )

    return f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"><style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    width: 1080px; height: 1920px; overflow: hidden; position: relative;
    font-family: 'Impact', 'Arial Black', 'Montserrat', sans-serif;
    background: radial-gradient(circle at 50% 25%, #1E2B58 0%, #0A1128 52%, #050814 100%);
    color: #FFFFFF;
  }}
  .beams {{
    position: absolute; inset: 0;
    background: conic-gradient(from 180deg at 50% -10%, transparent 0deg, rgba(250,204,21,0.12) 22deg, transparent 48deg, rgba(56,189,248,0.12) 72deg, transparent 100deg);
  }}
  .floor {{
    position: absolute; left: -240px; right: -240px; bottom: -100px; height: 760px; perspective: 720px;
  }}
  .floor::before {{
    content: ''; position: absolute; inset: 0; transform: rotateX(65deg); transform-origin: center bottom;
    background-image: linear-gradient(to right, rgba(250,204,21,0.16) 2px, transparent 2px),
                      linear-gradient(to bottom, rgba(250,204,21,0.16) 2px, transparent 2px);
    background-size: 110px 110px;
  }}
  .center-card {{
    position: absolute; top: 190px; left: 64px; right: 64px; text-align: center; z-index: 6;
  }}
  .mode-pill {{
    display: inline-block; margin-bottom: 18px; padding: 10px 26px; border-radius: 999px;
    font-family: 'Montserrat', sans-serif; font-size: 24px; font-weight: 900; letter-spacing: 3px;
    background: {"#DC2626" if reel_mode == "live_explainer" else "rgba(250,204,21,0.16)"};
    color: {"#FFFFFF" if reel_mode == "live_explainer" else "#FACC15"};
    border: {"2px solid #FCA5A5" if reel_mode == "live_explainer" else "2px solid #FACC15"};
    box-shadow: 0 8px 24px rgba(0,0,0,0.6);
  }}
  .eyebrow {{
    font-family: 'Montserrat', sans-serif; font-size: 28px; font-weight: 900;
    letter-spacing: 4px; color: {accent}; margin-bottom: 14px;
  }}
  .title {{
    font-size: 102px; font-weight: 900; line-height: 1.02; color: {"#FFFFFF" if reel_mode == "live_explainer" else "#FACC15"};
    text-transform: uppercase; text-shadow: 0 12px 32px rgba(0,0,0,0.9);
    margin-bottom: 34px;
  }}
  .gold-frame {{
    width: 100%; height: 800px; border-radius: 28px; overflow: hidden;
    border: 6px solid {"#EF4444" if reel_mode == "live_explainer" else "#FACC15"};
    box-shadow: 0 0 44px {"rgba(239,68,68,0.34)" if reel_mode == "live_explainer" else "rgba(250,204,21,0.34)"}, 0 26px 50px rgba(0,0,0,0.85);
    position: relative; background: #0F172A;
  }}
  .gold-frame img {{ width: 100%; height: 100%; object-fit: cover; object-position: top center; }}
  .stamp-badge {{
    display: inline-block; margin-top: -28px; position: relative; z-index: 8;
    background: #0F172A; border: 3px solid #22C55E; color: #4ADE80;
    font-family: 'Montserrat', sans-serif; font-size: 28px; font-weight: 900;
    letter-spacing: 2px; padding: 10px 28px; border-radius: 10px;
    transform: rotate(-2deg); box-shadow: 0 10px 24px rgba(0,0,0,0.8);
  }}
  .white-pill {{
    display: inline-block; margin-top: 26px; background: #F8FAFC; color: #0F172A;
    font-family: 'Montserrat', sans-serif; font-size: 28px; font-weight: 900;
    letter-spacing: 1px; padding: 16px 34px; border-radius: 14px;
    box-shadow: 0 14px 32px rgba(0,0,0,0.7);
  }}
  .brand {{
    margin-top: 28px; font-family: 'Montserrat', sans-serif; font-size: 26px;
    font-weight: 900; letter-spacing: 4px; color: #94A3B8;
  }}
</style></head><body>
  <div class="beams"></div>
  <div class="floor"></div>
  <div class="center-card">
    <div class="mode-pill">{"● LIVE CRICKET NEWS" if reel_mode == "live_explainer" else "★ CRICKET ARCHIVE"}</div>
    <div class="eyebrow">{html.escape(pkg.cover_eyebrow)}</div>
    <div class="title">{html.escape(pkg.cover_headline)}</div>
    <div class="gold-frame">{frame_inner}</div>
    <div class="stamp-badge">{html.escape(stamp)}</div><br/>
    {f'<div class="white-pill">{html.escape(stat_pill)}</div>' if stat_pill else ''}
    <div class="brand">@ZERONOISECRICKET</div>
  </div>
</body></html>"""


def build_reel_cover_html(
    pkg: ReelScriptPackage,
    bg_photo: Optional[Path],
    cutout_photo: Optional[Path] = None,
    extra_photos: Optional[List[Path]] = None,
    photo_labels: Optional[List[str]] = None,
    extra_cutouts: Optional[List[Path]] = None,
) -> str:
    photos: List[Path] = []
    aligned_labels: List[str] = []
    seen_hashes: set = set()

    raw_pairs: List[tuple] = []
    if extra_photos and photo_labels and len(extra_photos) == len(photo_labels):
        raw_pairs.extend(zip(extra_photos, photo_labels))
        if bg_photo:
            raw_pairs.insert(0, (bg_photo, photo_labels[0] if photo_labels else ""))
    else:
        for p in ([bg_photo] if bg_photo else []) + (extra_photos or []):
            raw_pairs.append((p, ""))

    fallback_labels = [
        s.player_name_tag or " ".join(s.player_query.split()[:2])
        for s in pkg.scenes
        if (s.player_name_tag or s.player_query) and " VS " not in f" {(s.player_name_tag or '').upper()} "
    ]

    for p, lbl in raw_pairs:
        if p and p.exists():
            h = hashlib.md5(p.read_bytes()).hexdigest()
            if h not in seen_hashes:
                seen_hashes.add(h)
                photos.append(p)
                clean_lbl = (lbl or "").strip()
                if not clean_lbl or " VS " in f" {clean_lbl.upper()} ":
                    clean_lbl = fallback_labels[len(aligned_labels)] if len(aligned_labels) < len(fallback_labels) else (pkg.seo_keywords[0] if pkg.seo_keywords else "CRICKET")
                aligned_labels.append(clean_lbl.upper()[:22])

    player_labels = aligned_labels or fallback_labels
    primary_label = player_labels[0] if player_labels else (pkg.seo_keywords[0] if pkg.seo_keywords else "CRICKET")

    if pkg.cover_template == "scrapbook_polaroid":
        return _build_scrapbook_polaroid_cover(pkg, photos=photos, player_labels=player_labels)
    if pkg.cover_template == "broadcast_gold":
        return _build_broadcast_gold_cover(pkg, bg_photo=bg_photo, player_label=primary_label)
    return _build_dramatic_cutout_cover(pkg, bg_photo=bg_photo, cutout_photo=cutout_photo, player_label=primary_label, extra_cutouts=extra_cutouts, player_labels=player_labels)


def render_reel_cover_png(
    pkg: ReelScriptPackage,
    out_png: Path,
    bg_photo: Optional[Path],
    cutout_photo: Optional[Path] = None,
    extra_photos: Optional[List[Path]] = None,
    photo_labels: Optional[List[str]] = None,
    extra_cutouts: Optional[List[Path]] = None,
) -> Path:
    html_str = build_reel_cover_html(
        pkg,
        bg_photo=bg_photo,
        cutout_photo=cutout_photo,
        extra_photos=extra_photos,
        photo_labels=photo_labels,
        extra_cutouts=extra_cutouts,
    )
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
