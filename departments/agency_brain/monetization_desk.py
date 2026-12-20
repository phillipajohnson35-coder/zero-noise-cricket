"""
Zero Noise Cricket v2.0 — Dept 7D: Growth & Monetization Desk
1. Auto-generates & updates a sleek Live Media Kit webpage (docs/index.html -> GitHub Pages, ₹0/month)
   with real follower count, 30-day average reach, engagement rate, and Dynamic INR Rate Card.
2. Scouts relevant cricket/sports/fantasy/D2C brands and sends tailored pitch drafts to Telegram
   for 1-tap Founder approval (never spams brands without your explicit send).
"""

from __future__ import annotations

import html
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict

from core.key_pool import call_json
from core.schemas import AnalystReport, CEODirectives
from core.state_store import REPO_ROOT
from departments.publishing.publisher import notify_telegram


def calculate_dynamic_inr_rates(avg_reach: float, followers: int) -> Dict[str, int]:
    """Calculates realistic Indian creator market INR rates from live reach."""
    effective_reach = max(avg_reach, followers * 0.45, 2500.0)
    reel_rate = int(round((effective_reach / 1000.0) * 450, -2))
    carousel_rate = int(round((effective_reach / 1000.0) * 300, -2))
    story_rate = int(round((effective_reach / 1000.0) * 140, -2))
    return {
        "sponsored_reel_inr": max(2500, reel_rate),
        "carousel_integration_inr": max(1500, carousel_rate),
        "story_mention_inr": max(800, story_rate),
    }


def update_live_media_kit_page(report: AnalystReport, directives: CEODirectives) -> Path:
    """Writes docs/index.html for zero-cost GitHub Pages hosting."""
    rates = calculate_dynamic_inr_rates(report.avg_reach_per_post, report.followers_count)
    updated_str = datetime.now(timezone.utc).strftime("%d %b %Y")

    page_html = f"""<!DOCTYPE html>
<html lang="en"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Zero Noise Cricket — Official Media Kit</title>
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{ font-family: 'Inter', -apple-system, sans-serif; background: #070B14; color: #F8FAFC; line-height: 1.6; padding: 48px 20px; }}
  .wrap {{ max-width: 920px; margin: 0 auto; }}
  .badge {{ display: inline-block; background: #F5B800; color: #090D16; font-weight: 800; font-size: 13px; letter-spacing: 1.8px; padding: 6px 14px; border-radius: 999px; margin-bottom: 16px; }}
  h1 {{ font-size: 44px; font-weight: 900; letter-spacing: -0.5px; margin-bottom: 10px; }}
  .sub {{ color: #94A3B8; font-size: 18px; margin-bottom: 36px; }}
  .grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 18px; margin-bottom: 36px; }}
  .card {{ background: #0F172A; border: 1px solid rgba(255,255,255,0.12); border-radius: 16px; padding: 24px; }}
  .lbl {{ font-size: 13px; text-transform: uppercase; letter-spacing: 1.5px; color: #94A3B8; margin-bottom: 8px; }}
  .val {{ font-size: 36px; font-weight: 900; color: #F5B800; }}
  h2 {{ font-size: 24px; font-weight: 800; margin: 28px 0 14px; }}
  .rate-row {{ display: flex; justify-content: space-between; padding: 14px 18px; background: #0F172A; border: 1px solid rgba(255,255,255,0.08); border-radius: 12px; margin-bottom: 10px; font-weight: 600; }}
  .rate-val {{ color: #22C55E; font-weight: 800; }}
  .foot {{ margin-top: 40px; padding-top: 20px; border-top: 1px solid rgba(255,255,255,0.1); color: #64748B; font-size: 14px; display: flex; justify-content: space-between; }}
</style></head><body>
<div class="wrap">
  <div class="badge">OFFICIAL MEDIA KIT &bull; UPDATED {html.escape(updated_str)}</div>
  <h1>Zero Noise Cricket</h1>
  <p class="sub">High-signal Indian cricket journalism, studio-grade Reels, tactical carousels &amp; live match coverage across Instagram, Facebook &amp; YouTube Shorts.</p>
  <div class="grid">
    <div class="card"><div class="lbl">Instagram Followers</div><div class="val">{report.followers_count:,}</div></div>
    <div class="card"><div class="lbl">Avg Reach / Post</div><div class="val">{report.avg_reach_per_post:,.0f}</div></div>
    <div class="card"><div class="lbl">Engagement Rate</div><div class="val">{report.engagement_rate_pct}%</div></div>
  </div>
  <h2>Brand Partnership Packages (Estimated INR)</h2>
  <div class="rate-row"><span>Dedicated Sponsored Reel (IG + FB + YT Shorts)</span><span class="rate-val">₹{rates['sponsored_reel_inr']:,}</span></div>
  <div class="rate-row"><span>Tactical / Stat Carousel Brand Integration</span><span class="rate-val">₹{rates['carousel_integration_inr']:,}</span></div>
  <div class="rate-row"><span>Interactive Story Poll + Swipe Link</span><span class="rate-val">₹{rates['story_mention_inr']:,}</span></div>
  <div class="foot"><span>@zeronoisecricket &bull; Partnerships Desk</span><span>Stage: {html.escape(directives.monetization_stage)}</span></div>
</div></body></html>"""

    out_path = REPO_ROOT / "docs" / "index.html"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(page_html, encoding="utf-8")
    return out_path


def draft_brand_outreach_pitches(report: AnalystReport, directives: CEODirectives, force: bool = False) -> int:
    """Drafts tailored brand sponsorship pitches for Founder 1-tap approval on Telegram."""
    if not force and directives.monetization_stage != "brand_outreach_active":
        return 0

    rates = calculate_dynamic_inr_rates(report.avg_reach_per_post, report.followers_count)
    prompt = (
        "You are the Brand Partnerships Manager for @zeronoisecricket (Indian cricket media brand).\n"
        f"LIVE METRICS: {report.followers_count:,} followers, {report.avg_reach_per_post:,.0f} avg reach/post, {report.engagement_rate_pct}% engagement.\n"
        f"RATE CARD: Reel ₹{rates['sponsored_reel_inr']:,}, Carousel ₹{rates['carousel_integration_inr']:,}.\n\n"
        "Suggest 3 realistic Indian cricket/sports/D2C/grooming/fantasy/apparel brands to pitch this week, "
        "with a crisp 4-line personalized outreach email draft for each.\n"
        'Return strict JSON: {"pitches": [{"brand": "...", "category": "...", "subject": "...", "email_body": "..."}]}'
    )
    pitches = call_json(prompt, role="editorial").get("pitches", [])[:3]
    if not pitches:
        return 0

    lines = ["💼 [v2.0 BRAND DEAL DESK — Ready for Your Approval]\n"]
    for idx, p in enumerate(pitches, start=1):
        lines.append(
            f"{idx}. {p.get('brand')} ({p.get('category')})\n"
            f"Subject: {p.get('subject')}\n"
            f"{p.get('email_body')}\n"
        )
    notify_telegram("\n".join(lines))
    return len(pitches)
