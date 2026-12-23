"""
Zero Noise Cricket v2.0 — Dept 7A: Corporate Data Analyst & Guaranteed Daily Learning Digest
Pulls live Instagram Business Insights (including per-Reel views/reach/likes/comments/shares/saves),
distills winning Reel patterns into state/reels_insights_playbook.json, syncs Competitor Outliers,
and ALWAYS sends a crisp Daily Learning Report to Telegram at 7:30 AM IST (never silently exiting).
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


def _send_daily_learning_digest(playbook: Dict[str, Any], reels_count: int) -> None:
    """Guaranteed daily Telegram learning report — NEVER silently skips even when 0 new Reels exist."""
    outliers = read_json("competitor_outliers.json", {})
    bps = outliers.get("reangled_blueprints", [])
    comp_count = outliers.get("competitors_tracked", 0)

    lines = [
        f"🧠 [DAILY LEARNING REPORT — @ZERONOISECRICKET]",
        f"Followers: {playbook.get('followers_count', 0):,} | Own Reels Analyzed: {reels_count} | Competitors Tracked: {comp_count}",
    ]
    if playbook.get("summary"):
        lines.append(f"\n📌 What I Learned Today:\n{playbook['summary']}")
    else:
        lines.append(
            "\n📌 Status: 0 published Reels on your account yet — using our 10-Reel viral Hinglish playbook "
            "(Scrapbook Polaroids, Dramatic Cutouts, Broadcast Data-Viz)."
        )

    kws = playbook.get("winning_seo_keywords", [])[:5]
    if kws:
        lines.append(f"\n🔎 Active SEO Keywords: {', '.join(kws)}")

    next_topics = playbook.get("next_high_potential_topics", [])[:3]
    if next_topics:
        lines.append("\n🎯 Top Reel Angles Queued:\n- " + "\n- ".join(next_topics))

    if bps:
        comp_lines = [
            f"• {bp.get('original_topic', '')} (inspired by {bp.get('source_handle', '')} {bp.get('outlier_multiplier', '')}x outlier)"
            for bp in bps[:2]
        ]
        lines.append("\n🕵️ Competitor Outlier Picks:\n" + "\n".join(comp_lines))
    elif comp_count == 0:
        lines.append("\n💡 Tip: Add competitors via /competitors add @handle to unlock daily outlier tracking.")

    notify_telegram("\n".join(lines)[:3800])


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
        playbook = cached or {
            "updated_at": datetime.now(timezone.utc).isoformat(),
            "reels_analyzed": 0,
            "followers_count": metrics.get("followers_count", 0),
            "winning_topic_patterns": [
                "Squad Shock & Captaincy Twists ('NO GILL, RAHUL?!') in Scrapbook Polaroid style",
                "IPL 2027 Playing XI & VS Round-by-Round Stats in Broadcast Data-Viz style",
                "Comeback / Auction Journeys ('Ban se ₹6 Crore') & Untold Cricket Mysteries in Hinglish",
            ],
            "winning_hooks": [
                "Open in frame 0 with a punchy Hinglish shock question or number (zero fade-in)",
                "Pair clean Polaroid/Cutout covers with red arrows/yellow highlights (zero stray subtitles)",
            ],
            "winning_seo_keywords": ["Indian Cricket", "IPL 2027", "Virat Kohli", "Rohit Sharma", "MS Dhoni"],
            "engagement_triggers": [
                "Ask a polarized 2-option Hinglish debate ('GILL YA ROHIT? COMMENT MEIN BATAO!')",
                "Add shareable stats and Part-2 curiosity loops",
            ],
            "avoid_patterns": ["Stiff English TTS", "Random non-cricket stock photos", "Mid-video frame-grab covers"],
            "next_high_potential_topics": [
                "IPL 2027 Strongest Playing XI Breakdown (Part 1)",
                "2011 World Cup Final Double Toss Mystery",
                "Bumrah vs Arshdeep — Death Overs Mein Asli King Kaun?",
            ],
        }
        playbook["followers_count"] = metrics.get("followers_count", playbook.get("followers_count", 0))
        playbook["updated_at"] = datetime.now(timezone.utc).isoformat()
        write_json("reels_insights_playbook.json", playbook)
        if notify:
            _send_daily_learning_digest(playbook, reels_count=0)
        return playbook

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
        "Study every Reel's real performance and extract actionable Hinglish growth rules:\n"
        "1. Which cricket topics, players, teams, or angles drove the highest shares/comments/reach?\n"
        "2. Which hooks and cover styles triggered engagement vs. which ones flopped?\n"
        "3. Which exact Instagram SEO keywords should we prioritize?\n"
        "4. Propose 5 fresh, specific high-potential Hinglish cricket Reel topics.\n\n"
        'Return strict JSON: {"winning_topic_patterns": ["..."], "winning_hooks": ["..."], '
        '"winning_seo_keywords": ["Virat Kohli", "IPL 2027", "..."], '
        '"engagement_triggers": ["..."], "avoid_patterns": ["..."], '
        '"next_high_potential_topics": ["topic 1", "topic 2", "topic 3", "topic 4", "topic 5"], '
        '"summary": "2-sentence plain English/Hinglish takeaway"}'
    )
    try:
        learned = call_json(prompt, role="auditor")
    except Exception:
        if notify:
            _send_daily_learning_digest(cached, reels_count=len(reels))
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
        _send_daily_learning_digest(playbook, reels_count=len(reels))
    return playbook


def run_data_analyst_report(report_type: Literal["midweek_pulse", "weekly_audit"] = "weekly_audit") -> AnalystReport:
    metrics = _fetch_live_ig_metrics()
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
