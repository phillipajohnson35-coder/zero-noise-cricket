"""
Zero Noise Cricket v2.0 — Studio-Grade HTML/CSS Templates (1080x1350)
Replaces brittle PIL coordinate drawing with crisp Flexbox/Grid typography,
zero text overlap, real player cutouts on milestone posters, and category-locked styling.
"""

from __future__ import annotations

import base64
import html
import re
from pathlib import Path
from typing import Optional

from core.schemas import ClassifiedStory, CopyPackage, StoryCategory


BADGE_COLORS = {
    StoryCategory.BREAKING_NEWS: ("#F5B800", "#090D16"),
    StoryCategory.BATTING_MILESTONE: ("#F5B800", "#090D16"),
    StoryCategory.BOWLING_MILESTONE: ("#00E5FF", "#090D16"),
    StoryCategory.MATCH_RESULT: ("#22C55E", "#06120A"),
    StoryCategory.INNINGS_BREAK: ("#FB923C", "#140A02"),
    StoryCategory.REPORT_RUMOUR: ("#A855F7", "#FFFFFF"),
    StoryCategory.QUOTE_PRESSER: ("#38BDF8", "#06111A"),
    StoryCategory.STAT_RECORD: ("#FACC15", "#090D16"),
    StoryCategory.BIRTHDAY_TRIBUTE: ("#F43F5E", "#FFFFFF"),
}


def _file_to_data_uri(path: Optional[Path]) -> str:
    if not path or not path.exists():
        return ""
    ext = path.suffix.lower().lstrip(".")
    mime = "image/png" if ext == "png" else "image/jpeg"
    b64 = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{b64}"


def _highlight_headline_html(headline: str, highlight_phrase: str, accent: str) -> str:
    esc_hl = html.escape(headline)
    if not highlight_phrase or len(highlight_phrase.strip()) < 3:
        return esc_hl
    esc_phrase = html.escape(highlight_phrase.strip())
    pattern = re.compile(re.escape(esc_phrase), re.IGNORECASE)
    return pattern.sub(f'<span style="color:{accent};">{esc_phrase}</span>', esc_hl, count=1)


_OFFICIAL_LOGO_URI = "data:image/png;base64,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v93vvYfmQiAxpASana4XtmbNGiAiPHi49oGuaIKfM+fsj2zftef7ZWUrRyEiffvb355Y/c475U+uXbtn9+79izO5sgAAGhoagNs2mKZtXbHw4leuuOTCtx5f++SXm9s6mhdeMv9zr73+xu2IaJ0oOd22bXJq8TJv+StWrBBEhIeP1v62vbO7d8b0qVfu23941U8ffvhMRBQ33XTTmDe3bPv6yu99/8BbW7d+AaDfxkMUCekkhBBVWzf9jYjY+9639MFdu/ZWjBxeMnbp1Uv+pOBY7E8ZAIBAIUYsWnTjhM997nOTb7zxxgk33njjhKVLPzj+sssuKzyZ5885d+n38qHurA3p233tjbfviKecKvSWzp7u7niiur2zy3RZKmnHjl3LVDYg1buwcuXKwq6eaLSrJ2Y999xzI+Ux69a98gmnUjlqrXn66Xky+T2T96KzJ/ojIqLG5o739EO//PL6m9vaO4TrM7d7e+PV7R2dvUREnAt6beOb306/VtUPfexYfScR0d///vSVcq7b7757RH1D02Eiok3btv8BMlSHyGt64qmnVxIRdfdGqe5og117tNE+Utdo1xxtTLW1tdv7D9bc2989yCALAEDVO3tuJyLq6ur95YmOz2voUxjLly/nFRUV2tKrL/vViy++dn3d0YanGUDKtuyLdE1rq609+pf//ctjl1144bw1qvdCHb29vXT8eOOBhobj++vq6ixE5Bs2bNCvv/66v23Ztv13RipVP3HshLv7seDJwdr1rU1NzUcajtd39WecydrG97//2ieffOK5a2pqav/KGLba3L4oFArFm5ubn9y0aevlS6+56oeZrlUIgQBgt7V37Gw83nikra0xBgBQXV2Nqx98sHvPgb2faGhs3jl6xPAlFU89NT8DbwYBANimWdPU3HwkFo0dRqY1AGKDpmEDMtYACA2gYRTA6dCQabS1tTl1hE3NPS0tbUcaGo83v6dBmh+n7PHwXtytt95aet9998259NJLSzP9vZ8Rcr/6+KkBIHTTTTcVnQSgDJ2MAlDzTi6++H3D77zzzjlXXPGhYadwrejOhRmuFQEgVFFRET7J+9UzfLFTUHYhGCI5HHL8f6m6TJayzMKDAAAAAElFTkSuQmCC"

_SOURCE_TITLE_MAP = {
    "timesofindia.indiatimes.com": "Times of India",
    "indiatimes.com": "Times of India",
    "espncricinfo.com": "ESPNcricinfo",
    "cricinfo.com": "ESPNcricinfo",
    "cricbuzz.com": "Cricbuzz",
    "bbc.co.uk": "BBC Sport",
    "bbc.com": "BBC Sport",
    "crictracker.com": "CricTracker",
    "sportskeeda.com": "Sportskeeda",
    "hindustantimes.com": "Hindustan Times",
    "sports.ndtv.com": "NDTV Sports",
    "ndtv.com": "NDTV Sports",
    "indianexpress.com": "Indian Express",
    "indiatoday.in": "India Today",
    "news18.com": "News18",
    "sportstar.thehindu.com": "Sportstar",
    "thehindu.com": "The Hindu",
    "deccanherald.com": "Deccan Herald",
    "firstpost.com": "Firstpost",
    "wisden.com": "Wisden",
    "cricket.com.au": "Cricket Australia",
    "skysports.com": "Sky Sports",
    "icc-cricket.com": "ICC",
    "bcci.tv": "BCCI",
    "iplt20.com": "IPL",
    "khelnow.com": "Khel Now",
    "insidesport.in": "InsideSport",
    "revsportz.in": "RevSportz",
    "livemint.com": "Mint",
    "zeenews.india.com": "Zee News",
    "abplive.com": "ABP Live",
}


def _format_source_name(domain: str) -> str:
    raw = (domain or "").strip()
    if not raw or raw.lower() == "zero noise desk":
        return "Zero Noise Desk"
    clean = re.sub(r"^https?://", "", raw, flags=re.IGNORECASE).split("/")[0].lower()
    clean = re.sub(r"^(www\.|m\.|amp\.)", "", clean)
    if clean in _SOURCE_TITLE_MAP:
        return _SOURCE_TITLE_MAP[clean]
    for key, title in _SOURCE_TITLE_MAP.items():
        if clean.endswith("." + key):
            return title
    if "." not in clean:
        return raw
    parts = [p for p in clean.split(".") if p not in ("com", "in", "co", "uk", "org", "net", "tv", "au", "nz", "sports", "news")]
    base = parts[-1] if parts else clean.split(".")[0]
    return base.replace("-", " ").replace("_", " ").title()


def _brand_mark_svg() -> str:
    return (
        '<div class="brand-mark">'
        f'<img class="brand-logo" src="{_OFFICIAL_LOGO_URI}" alt="Zero Noise Cricket" />'
        '</div>'
    )


def build_card_html(
    story: ClassifiedStory,
    copy: CopyPackage,
    bg_photo: Optional[Path],
    cutout_photo: Optional[Path] = None,
) -> str:
    """Routes strictly by StoryCategory: milestones ALWAYS render as poster format."""
    if story.category in (StoryCategory.BATTING_MILESTONE, StoryCategory.BOWLING_MILESTONE):
        return _build_milestone_poster_html(story, copy, bg_photo, cutout_photo)
    if story.category in (StoryCategory.INNINGS_BREAK, StoryCategory.MATCH_RESULT):
        return _build_scoreboard_card_html(story, copy, bg_photo)
    return _build_editorial_card_html(story, copy, bg_photo)


def _build_milestone_poster_html(
    story: ClassifiedStory,
    copy: CopyPackage,
    bg_photo: Optional[Path],
    cutout_photo: Optional[Path],
) -> str:
    bg_uri = _file_to_data_uri(bg_photo)
    cut_uri = _file_to_data_uri(cutout_photo or bg_photo)
    accent, badge_fg = BADGE_COLORS[story.category]
    stat_val = html.escape(story.stat_value.upper())
    stat_lbl = html.escape((story.stat_label or ("BATTING MILESTONE" if story.category == StoryCategory.BATTING_MILESTONE else "BOWLING MILESTONE")).upper())
    player_parts = story.player_name.strip().upper().split(" ", 1)
    first_name = html.escape(player_parts[0])
    last_name = html.escape(player_parts[1]) if len(player_parts) > 1 else ""
    sub_ctx = html.escape(story.context_eyebrow.upper())
    summary = html.escape(copy.subline)
    stat_size = "210px" if len(stat_val) <= 4 else ("155px" if len(stat_val) <= 6 else "120px")

    return f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"><style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{ width: 1080px; height: 1350px; overflow: hidden; font-family: 'Montserrat', 'Impact', 'Arial Black', sans-serif; background: #070B14; color: #fff; position: relative; }}
  .bg {{ position: absolute; inset: 0; background-image: url('{bg_uri}'); background-size: cover; background-position: center top; filter: blur(10px) brightness(0.28) saturate(1.15); transform: scale(1.08); }}
  .glow {{ position: absolute; inset: 0; background: radial-gradient(circle at 72% 38%, {accent}44 0%, transparent 55%), linear-gradient(180deg, rgba(7,11,20,0.45) 0%, rgba(7,11,20,0.25) 45%, rgba(7,11,20,0.96) 100%); }}
  .top-bar {{ position: relative; z-index: 5; display: flex; justify-content: space-between; align-items: flex-start; padding: 48px 54px 0; }}
  .badge {{ background: {accent}; color: {badge_fg}; font-weight: 900; font-size: 24px; letter-spacing: 2px; padding: 12px 26px; border-radius: 10px; text-transform: uppercase; }}
  .brand-mark {{ display: flex; align-items: flex-start; justify-content: flex-end; }}
  .brand-logo {{ height: 84px; width: auto; object-fit: contain; filter: drop-shadow(0 2px 10px rgba(0,0,0,0.65)); }}
  .stat-hero {{ position: relative; z-index: 4; padding: 36px 54px 0; max-width: 650px; }}
  .stat-num {{ font-size: {stat_size}; font-weight: 900; line-height: 0.92; color: {accent}; text-shadow: 0 14px 40px rgba(0,0,0,0.75); letter-spacing: -4px; }}
  .stat-lbl {{ margin-top: 14px; font-size: 36px; font-weight: 900; font-style: italic; letter-spacing: 1.5px; color: #FFFFFF; text-shadow: 0 4px 18px rgba(0,0,0,0.85); }}
  .cutout-wrap {{ position: absolute; right: 10px; bottom: 130px; width: 690px; height: 930px; z-index: 6; display: flex; align-items: flex-end; justify-content: flex-end; pointer-events: none; }}
  .cutout-wrap img {{ max-width: 100%; max-height: 100%; object-fit: contain; filter: drop-shadow(0 18px 34px rgba(0,0,0,0.85)); }}
  .bottom-plate {{ position: absolute; left: 0; right: 0; bottom: 0; z-index: 8; padding: 34px 54px 44px; background: linear-gradient(180deg, transparent 0%, rgba(7,11,20,0.92) 32%, #070B14 100%); }}
  .player-block {{ display: flex; flex-direction: column; gap: 6px; margin-bottom: 18px; max-width: 720px; }}
  .fname {{ font-size: 46px; font-weight: 800; letter-spacing: 3px; color: #E2E8F0; line-height: 1; }}
  .lname {{ display: inline-block; width: fit-content; background: {accent}; color: {badge_fg}; font-size: 64px; font-weight: 900; letter-spacing: 2px; line-height: 1.05; padding: 6px 22px; border-radius: 10px; }}
  .summary {{ font-size: 27px; font-weight: 600; color: #CBD5E1; line-height: 1.35; max-width: 920px; margin-bottom: 20px; }}
  .footer {{ display: flex; justify-content: space-between; align-items: center; border-top: 1px solid rgba(255,255,255,0.16); padding-top: 16px; font-size: 22px; font-weight: 700; color: #94A3B8; letter-spacing: 1px; }}
  .footer .ctx {{ color: {accent}; font-weight: 800; }}
</style></head><body>
  <div class="bg"></div><div class="glow"></div>
  <div class="top-bar"><div class="badge">{html.escape(story.badge_label)}</div>{_brand_mark_svg()}</div>
  <div class="stat-hero">
    <div class="stat-num">{stat_val}</div>
    <div class="stat-lbl">{stat_lbl}</div>
  </div>
  <div class="cutout-wrap"><img src="{cut_uri}" alt="player" /></div>
  <div class="bottom-plate">
    <div class="player-block">
      <div class="fname">{first_name}</div>
      {f'<div class="lname">{last_name}</div>' if last_name else ''}
    </div>
    <div class="summary">{summary}</div>
    <div class="footer">
      <span class="ctx">{sub_ctx}</span>
      <span>@zeronoisecricket &bull; {html.escape(_format_source_name(story.source_domain))}</span>
    </div>
  </div>
</body></html>"""


def _build_scoreboard_card_html(story: ClassifiedStory, copy: CopyPackage, bg_photo: Optional[Path]) -> str:
    bg_uri = _file_to_data_uri(bg_photo)
    accent, badge_fg = BADGE_COLORS[story.category]
    hl_html = _highlight_headline_html(copy.headline, copy.highlight_phrase, accent)
    hero_box = html.escape(story.innings_score or story.match_margin).upper()
    teams_line = html.escape(f"{story.team_a} vs {story.team_b}".strip(" vs")).upper()
    perf = html.escape(story.top_performer_line or copy.subline)

    return f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"><style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{ width: 1080px; height: 1350px; overflow: hidden; font-family: 'Montserrat', 'Segoe UI', sans-serif; background: #070B14; color: #fff; position: relative; }}
  .photo {{ position: absolute; top: 0; left: 0; width: 1080px; height: 820px; background-image: url('{bg_uri}'); background-size: cover; background-position: center 20%; }}
  .scrim {{ position: absolute; inset: 0; background: linear-gradient(180deg, rgba(7,11,20,0.4) 0%, rgba(7,11,20,0.12) 38%, rgba(7,11,20,0.94) 64%, #070B14 100%); }}
  .top-bar {{ position: relative; z-index: 5; display: flex; justify-content: space-between; align-items: flex-start; padding: 46px 52px; }}
  .badge {{ background: {accent}; color: {badge_fg}; font-weight: 900; font-size: 24px; letter-spacing: 2px; padding: 12px 26px; border-radius: 10px; }}
  .brand-mark {{ display: flex; align-items: flex-start; justify-content: flex-end; }}
  .brand-logo {{ height: 84px; width: auto; object-fit: contain; filter: drop-shadow(0 2px 10px rgba(0,0,0,0.65)); }}
  .card {{ position: absolute; left: 48px; right: 48px; bottom: 48px; z-index: 6; background: rgba(13, 21, 38, 0.92); border: 1.5px solid rgba(255,255,255,0.16); border-radius: 26px; padding: 38px 42px; backdrop-filter: blur(16px); box-shadow: 0 24px 60px rgba(0,0,0,0.7); }}
  .score-strip {{ display: flex; justify-content: space-between; align-items: center; background: rgba(255,255,255,0.06); border-left: 6px solid {accent}; border-radius: 14px; padding: 18px 24px; margin-bottom: 24px; }}
  .teams {{ font-size: 24px; font-weight: 800; letter-spacing: 1.5px; color: #CBD5E1; }}
  .score-val {{ font-size: 42px; font-weight: 900; color: {accent}; letter-spacing: 0.5px; }}
  .eyebrow {{ font-size: 21px; font-weight: 800; letter-spacing: 2px; color: {accent}; margin-bottom: 12px; }}
  .headline {{ font-size: 50px; font-weight: 900; line-height: 1.12; margin-bottom: 18px; }}
  .subline {{ font-size: 27px; font-weight: 500; color: #CBD5E1; line-height: 1.4; margin-bottom: 26px; }}
  .footer {{ display: flex; justify-content: space-between; align-items: center; }}
  .cta {{ background: {accent}; color: {badge_fg}; font-size: 20px; font-weight: 900; padding: 12px 24px; border-radius: 999px; letter-spacing: 1px; }}
  .credit {{ font-size: 21px; font-weight: 600; color: #94A3B8; }}
</style></head><body>
  <div class="photo"></div><div class="scrim"></div>
  <div class="top-bar"><div class="badge">{html.escape(story.badge_label)}</div>{_brand_mark_svg()}</div>
  <div class="card">
    <div class="score-strip">
      <div class="teams">{teams_line or html.escape(story.context_eyebrow.upper())}</div>
      <div class="score-val">{hero_box}</div>
    </div>
    <div class="eyebrow">{html.escape(story.context_eyebrow.upper())}</div>
    <div class="headline">{hl_html}</div>
    <div class="subline">{perf}</div>
    <div class="footer">
      <div class="cta">{html.escape(copy.cta_pill)}</div>
      <div class="credit">@zeronoisecricket &bull; {html.escape(_format_source_name(story.source_domain))}</div>
    </div>
  </div>
</body></html>"""


def _build_editorial_card_html(story: ClassifiedStory, copy: CopyPackage, bg_photo: Optional[Path]) -> str:
    bg_uri = _file_to_data_uri(bg_photo)
    accent, badge_fg = BADGE_COLORS[story.category]
    hl_html = _highlight_headline_html(copy.headline, copy.highlight_phrase, accent)
    quote_block = (
        f'<div class="quote-box">“{html.escape(story.exact_quote)}”<div class="spk">— {html.escape(story.speaker)}</div></div>'
        if story.category == StoryCategory.QUOTE_PRESSER and story.exact_quote
        else f'<div class="subline">{html.escape(copy.subline)}</div>'
    )

    return f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"><style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{ width: 1080px; height: 1350px; overflow: hidden; font-family: 'Montserrat', 'Segoe UI', sans-serif; background: #070B14; color: #fff; position: relative; }}
  .photo {{ position: absolute; top: 0; left: 0; width: 1080px; height: 860px; background-image: url('{bg_uri}'); background-size: cover; background-position: center 20%; }}
  .scrim {{ position: absolute; inset: 0; background: linear-gradient(180deg, rgba(7,11,20,0.42) 0%, rgba(7,11,20,0.08) 40%, rgba(7,11,20,0.95) 68%, #070B14 100%); }}
  .top-bar {{ position: relative; z-index: 5; display: flex; justify-content: space-between; align-items: flex-start; padding: 46px 52px; }}
  .badge {{ background: {accent}; color: {badge_fg}; font-weight: 900; font-size: 24px; letter-spacing: 2px; padding: 12px 26px; border-radius: 10px; }}
  .brand-mark {{ display: flex; align-items: flex-start; justify-content: flex-end; }}
  .brand-logo {{ height: 84px; width: auto; object-fit: contain; filter: drop-shadow(0 2px 10px rgba(0,0,0,0.65)); }}
  .card {{ position: absolute; left: 48px; right: 48px; bottom: 48px; z-index: 6; background: rgba(12, 19, 34, 0.92); border: 1.5px solid rgba(255,255,255,0.16); border-radius: 26px; padding: 38px 42px; backdrop-filter: blur(18px); box-shadow: 0 24px 60px rgba(0,0,0,0.72); }}
  .eyebrow {{ font-size: 22px; font-weight: 800; letter-spacing: 2px; color: {accent}; margin-bottom: 14px; text-transform: uppercase; }}
  .headline {{ font-size: 52px; font-weight: 900; line-height: 1.12; margin-bottom: 20px; }}
  .subline {{ font-size: 28px; font-weight: 500; color: #CBD5E1; line-height: 1.42; margin-bottom: 28px; }}
  .quote-box {{ font-size: 30px; font-style: italic; color: #E2E8F0; border-left: 5px solid {accent}; padding-left: 20px; margin-bottom: 26px; line-height: 1.38; }}
  .spk {{ font-size: 22px; font-style: normal; font-weight: 800; color: {accent}; margin-top: 10px; }}
  .footer {{ display: flex; justify-content: space-between; align-items: center; }}
  .cta {{ background: {accent}; color: {badge_fg}; font-size: 20px; font-weight: 900; padding: 12px 24px; border-radius: 999px; letter-spacing: 1px; }}
  .credit {{ font-size: 21px; font-weight: 600; color: #94A3B8; }}
</style></head><body>
  <div class="photo"></div><div class="scrim"></div>
  <div class="top-bar"><div class="badge">{html.escape(story.badge_label)}</div>{_brand_mark_svg()}</div>
  <div class="card">
    <div class="eyebrow">{html.escape(story.context_eyebrow)}</div>
    <div class="headline">{hl_html}</div>
    {quote_block}
    <div class="footer">
      <div class="cta">{html.escape(copy.cta_pill)}</div>
      <div class="credit">@zeronoisecricket &bull; {html.escape(_format_source_name(story.source_domain))}</div>
    </div>
  </div>
</body></html>"""
