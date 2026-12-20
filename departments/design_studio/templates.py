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


def _brand_mark_svg() -> str:
    return (
        '<div class="brand-mark">'
        '<div class="bars"><span></span><span class="mid"></span><span></span></div>'
        '<div class="brand-txt">ZERO NOISE<br>CRICKET</div>'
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
  .brand-mark {{ text-align: right; }}
  .bars {{ display: inline-flex; gap: 6px; align-items: flex-end; height: 34px; margin-bottom: 4px; }}
  .bars span {{ width: 7px; height: 28px; background: #fff; border-radius: 2px; }}
  .bars span.mid {{ height: 34px; background: {accent}; }}
  .brand-txt {{ font-size: 13px; font-weight: 800; letter-spacing: 1.5px; line-height: 1.15; opacity: 0.9; }}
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
      <span>@zeronoisecricket &bull; {html.escape(story.source_domain)}</span>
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
  .brand-mark {{ text-align: right; }}
  .bars {{ display: inline-flex; gap: 6px; align-items: flex-end; height: 34px; margin-bottom: 4px; }}
  .bars span {{ width: 7px; height: 28px; background: #fff; border-radius: 2px; }}
  .bars span.mid {{ height: 34px; background: {accent}; }}
  .brand-txt {{ font-size: 13px; font-weight: 800; letter-spacing: 1.5px; line-height: 1.15; }}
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
      <div class="credit">@zeronoisecricket &bull; {html.escape(story.source_domain)}</div>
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
  .brand-mark {{ text-align: right; }}
  .bars {{ display: inline-flex; gap: 6px; align-items: flex-end; height: 34px; margin-bottom: 4px; }}
  .bars span {{ width: 7px; height: 28px; background: #fff; border-radius: 2px; }}
  .bars span.mid {{ height: 34px; background: {accent}; }}
  .brand-txt {{ font-size: 13px; font-weight: 800; letter-spacing: 1.5px; line-height: 1.15; }}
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
      <div class="credit">@zeronoisecricket &bull; {html.escape(story.source_domain)}</div>
    </div>
  </div>
</body></html>"""
