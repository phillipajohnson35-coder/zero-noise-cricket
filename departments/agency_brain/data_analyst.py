"""
Zero Noise Cricket v2.0 — Dept 7A: Corporate Data Analyst & Reel Insights Learner
Pulls live Instagram Business Insights (including per-Reel views/reach/likes/comments/shares/saves),
distills winning Reel patterns into state/reels_insights_playbook.json so the Reels Hunter learns
from every Reel's real performance, compares progress against active CEO targets, and reports
DIRECTLY to both the CEO Agent (JSON action brief) and the Founder (Telegram digest).
"""

from __future__ import annotations

import json
import os
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Literal
import requests

from core.key_pool import call_json
from core.schemas import AnalystReport
from core.state_store import read_json, write_json
from departments.publishing.publisher import notify_telegram


def _fetch_media_insights(media_id: str, token: str, is_reel: bool = False) -> Dict[str, int]:
    """Safely fetches Instagram Graph API insights for a post or Reel with metric fallbacks."""
    out = {"reach": 0, "saved": 0, "shares": 0, "views": 0}
    metric_sets = (
        ["reach,saved,shares,views", "reach,saved,shares,plays", "reach,saved,shares"]
        if is_reel
        else ["reach,saved,shares"]
    )
    for metric_str in metric_sets:
        try:
            ins = requests.get(
                f"https://graph.facebook.com/v21.0/{media_id}/insights",
                params={"metric": metric_str, "access_token": token},
                timeout=12,
            )
            if ins.status_code != 200:
                continue
            for row in ins.json().get("data", []):
                name = row.get("name", "")
                val = int((row.get("values") or [{}])[0].get("value", 0) or 0)
                if name in ("views", "plays"):
                    out["views"] = max(out["views"], val)
                elif name in out:
                    out[name] = val
            return out
        except Exception:
            continue
    return out


def _fetch_live_ig_metrics(limit: int = 25) -> Dict[str, Any]:
    token = os.environ.get("META_ACCESS_TOKEN", "")
    ig_id = os.environ.get("IG_BUSINESS_ID", "")
    snapshot: Dict[str, Any] = {"followers_count": 0, "media_count": 0, "recent_posts": [], "recent_reels": []}
    if not token or not ig_id:
        return snapshot

    try:
        prof = requests.get(
            f"https://graph.facebook.com/v21.0/{ig_id}",
            params={"fields": "followers_count,media_count", "access_token": token},
            timeout=15,
        )
        if prof.status_code == 200:
            d = prof.json()
            snapshot["followers_count"] = int(d.get("followers_count", 0))
            snapshot["media_count"] = int(d.get("media_count", 0))

        media = requests.get(
            f"https://graph.facebook.com/v21.0/{ig_id}/media",
            params={
                "fields": "id,media_type,media_product_type,caption,like_count,comments_count,timestamp",
                "limit": limit,
                "access_token": token,
            },
            timeout=20,
        )
        if media.status_code == 200:
            for m in media.json().get("data", []):
                mid = m["id"]
                mtype = str(m.get("media_type", "")).upper()
                mprod = str(m.get("media_product_type", "")).upper()
                is_reel = mprod == "REELS" or mtype == "VIDEO"
                ins = _fetch_media_insights(mid, token, is_reel=is_reel)
                likes = int(m.get("like_count", 0) or 0)
                comments = int(m.get("comments_count", 0) or 0)
                reach = ins["reach"]
                saved = ins["saved"]
                shares = ins["shares"]
                views = ins["views"]

                # Growth score heavily rewards shares, comments, saves (algorithmic distribution & follows)
                growth_score = round(
                    shares * 5.0 + saved * 4.0 + comments * 4.0 + likes * 1.0 + (reach / 50.0) + (views / 100.0),
                    2,
                )
                row = {
                    "id": mid,
                    "media_type": mprod or mtype,
                    "timestamp": m.get("timestamp", ""),
                    "caption_head": (m.get("caption") or "").replace("\n", " ")[:140],
                    "likes": likes,
                    "comments": comments,
                    "reach": reach,
                    "views": views,
                    "saved": saved,
                    "shares": shares,
                    "growth_score": growth_score,
                }
                snapshot["recent_posts"].append(row)
                if is_reel:
                    snapshot["recent_reels"].append(row)
    except Exception:
        pass
    return snapshot


def refresh_reel_insights_playbook(force: bool = False, notify: bool = False) -> Dict[str, Any]:
    """Learns from every published Reel's live Instagram Insights (views, reach, likes, comments, shares, saves)
    and saves a structured learning playbook to state/reels_insights_playbook.json for the Reels Hunter."""
    cached = read_json("reels_insights_playbook.json", {})
    if not force and cached.get("updated_at"):
        try:
            last_dt = datetime.fromisoformat(str(cached["updated_at"]).replace("Z", "+00:00"))
            if datetime.now(timezone.utc) - last_dt < timedelta(hours=12):
                return cached
        except Exception:
            pass

    metrics = _fetch_live_ig_metrics(limit=25)
    reels = metrics.get("recent_reels", [])
    if not reels:
        # Preserve any existing playbook, or seed sensible growth defaults until Reels data accumulates
        if cached:
            return cached
        seeded = {
            "updated_at": datetime.now(timezone.utc).isoformat(),
            "reels_analyzed": 0,
            "followers_count": metrics.get("followers_count", 0),
            "winning_topic_patterns": [
                "IPL 2027 squad power rankings & strongest XI breakdowns (WHY & HOW with stats)",
                "Upcoming match key-player matchups with venue & phase-wise numbers",
                "Iconic evergreen cricket turning points with hidden tactical proof",
            ],
            "winning_hooks": [
                "Open in frame 1 with a bold debate question or shocking stat (zero fade-in)",
                "Name the exact player, team, and tournament in the first 2 seconds and on-screen text",
            ],
            "winning_seo_keywords": ["Indian Cricket", "IPL 2027", "Virat Kohli", "Jasprit Bumrah", "Cricket Analysis"],
            "engagement_triggers": [
                "Ask a polarized 2-option fan question for comments",
                "Include a shareable stat shock ('Send this to a friend who thinks...')",
                "Close with a clean reason to follow for daily cricket breakdowns",
            ],
            "avoid_patterns": ["Vague news recaps without stats", "Slow intros or black fade-ins"],
            "next_high_potential_topics": [],
        }
        write_json("reels_insights_playbook.json", seeded)
        return seeded

    ranked = sorted(reels, key=lambda r: float(r.get("growth_score", 0)), reverse=True)
    top_reels = ranked[:6]
    weak_reels = ranked[-4:] if len(ranked) > 6 else []

    prompt = (
        "You are the Instagram Reels Growth Scientist for @zeronoisecricket.\n"
        f"CURRENT FOLLOWERS: {metrics.get('followers_count', 0)} | TOTAL REELS ANALYZED: {len(reels)}\n\n"
        f"TOP PERFORMING REELS (sorted by shares, saves, comments, likes, reach/views):\n"
        f"{json.dumps(top_reels, indent=2)}\n\n"
        f"LOWER PERFORMING REELS:\n"
        f"{json.dumps(weak_reels, indent=2)}\n\n"
        "Study every Reel's real performance and extract actionable rules so our next Reels maximize "
        "LIKES, COMMENTS, SHARES, SAVES, and FOLLOWS:\n"
        "1. Which cricket topics, players, teams, or angles drove the highest shares/comments/reach?\n"
        "2. Which hooks and caption styles triggered engagement vs. which ones flopped?\n"
        "3. Which exact Instagram SEO keywords (players, teams, tournaments) should we prioritize?\n"
        "4. Propose 5 fresh, specific high-potential cricket Reel topics (upcoming IPL 2027 / next matches / evergreen stories) "
        "tailored directly to what our audience responds to.\n\n"
        'Return strict JSON: {"winning_topic_patterns": ["..."], "winning_hooks": ["..."], '
        '"winning_seo_keywords": ["Virat Kohli", "IPL 2027", "..."], '
        '"engagement_triggers": ["..."], "avoid_patterns": ["..."], '
        '"next_high_potential_topics": ["topic 1", "topic 2", "topic 3", "topic 4", "topic 5"], '
        '"summary": "2-sentence plain English takeaway"}'
    )
    try:
        learned = call_json(prompt, role="auditor")
    except Exception:
        return cached

    playbook = {
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "reels_analyzed": len(reels),
        "followers_count": metrics.get("followers_count", 0),
        "top_reel_sample": top_reels[:3],
        "winning_topic_patterns": [str(x) for x in learned.get("winning_topic_patterns", [])][:6],
        "winning_hooks": [str(x) for x in learned.get("winning_hooks", [])][:5],
        "winning_seo_keywords": [str(x) for x in learned.get("winning_seo_keywords", [])][:8],
        "engagement_triggers": [str(x) for x in learned.get("engagement_triggers", [])][:5],
        "avoid_patterns": [str(x) for x in learned.get("avoid_patterns", [])][:5],
        "next_high_potential_topics": [str(x) for x in learned.get("next_high_potential_topics", [])][:5],
        "summary": str(learned.get("summary", "")),
    }
    write_json("reels_insights_playbook.json", playbook)

    if notify:
        top_topics = "\n- ".join(playbook["next_high_potential_topics"][:3]) or "N/A"
        notify_telegram(
            f"🧠 [v2.0 REEL INSIGHTS LEARNED] ({len(reels)} Reels analyzed)\n"
            f"{playbook['summary']}\n\n"
            f"Top SEO Keywords: {', '.join(playbook['winning_seo_keywords'][:5])}\n"
            f"Next High-Potential Topics:\n- {top_topics}"
        )
    return playbook


def run_data_analyst_report(report_type: Literal["midweek_pulse", "weekly_audit"] = "weekly_audit") -> AnalystReport:
    metrics = _fetch_live_ig_metrics()
    # Always refresh Reel Insights learning playbook during scheduled analyst runs
    refresh_reel_insights_playbook(force=True, notify=False)

    targets = read_json("ceo_targets.json", {"raw_target": "Grow followers & reach steadily every week"})
    posts = metrics.get("recent_posts", [])

    total_reach = sum(p.get("reach", 0) for p in posts)
    total_eng = sum(p.get("likes", 0) + p.get("comments", 0) + p.get("saved", 0) + p.get("shares", 0) for p in posts)
    avg_reach = round(total_reach / max(1, len(posts)), 1) if posts else 0.0
    eng_rate = round((total_eng / max(1, total_reach)) * 100.0, 2) if total_reach > 0 else 0.0

    prompt = (
        "You are the Lead Data Analyst for @zeronoisecricket reporting DIRECTLY to the CEO Agent and the Founder.\n"
        f"REPORT TYPE: {report_type}\n"
        f"ACTIVE TARGETS: {json.dumps(targets)}\n"
        f"LIVE IG METRICS: followers={metrics['followers_count']}, avg_reach={avg_reach}, eng_rate={eng_rate}%\n"
        f"RECENT POSTS:\n{json.dumps(posts[:12], indent=2)}\n\n"
        "Diagnose what is driving follows/saves/shares, pinpoint the #1 bottleneck, and give the CEO 3-5 concrete "
        "tactical instructions to achieve the Founder's targets faster.\n\n"
        'Return strict JSON: {"target_summary": "...", "pace_status": "ahead|on_track|behind", '
        '"top_format": "...", "bottleneck": "...", "ceo_action_items": ["action 1", "action 2", "action 3"], '
        '"founder_digest": "crisp 4-5 line executive summary for Telegram"}'
    )
    data = call_json(prompt, role="auditor")
    report = AnalystReport(
        generated_at=datetime.now(timezone.utc).isoformat(),
        report_type=report_type,
        followers_count=metrics["followers_count"],
        avg_reach_per_post=avg_reach,
        engagement_rate_pct=eng_rate,
        target_summary=str(data.get("target_summary", targets.get("raw_target", ""))),
        pace_status=data.get("pace_status", "on_track"),
        top_format=str(data.get("top_format", "")),
        bottleneck=str(data.get("bottleneck", "")),
        ceo_action_items=[str(a) for a in data.get("ceo_action_items", [])][:5],
        founder_digest=str(data.get("founder_digest", "")),
    )
    write_json("analyst_report.json", report.model_dump())

    icon = "📊 MID-WEEK PULSE" if report_type == "midweek_pulse" else "📈 WEEKLY DATA ANALYST REPORT"
    notify_telegram(
        f"{icon} (Direct to Founder & CEO)\n"
        f"Followers: {report.followers_count:,} | Avg Reach: {report.avg_reach_per_post:,.0f} | Eng: {report.engagement_rate_pct}%\n"
        f"Target Pace: {report.pace_status.upper()}\n"
        f"Top Format: {report.top_format}\n"
        f"Bottleneck: {report.bottleneck}\n\n"
        f"{report.founder_digest}"
    )
    return report
