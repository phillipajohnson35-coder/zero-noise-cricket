"""
Zero Noise Cricket v2.0 — Dept 7A: Corporate Data Analyst
Pulls live Instagram Business Insights, compares progress against active CEO targets,
and reports DIRECTLY to both the CEO Agent (JSON action brief) and the Founder (Telegram digest).
"""

from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from typing import Any, Dict, List, Literal
import requests

from core.key_pool import call_json
from core.schemas import AnalystReport
from core.state_store import read_json, write_json
from departments.publishing.publisher import notify_telegram


def _fetch_live_ig_metrics() -> Dict[str, Any]:
    token = os.environ.get("META_ACCESS_TOKEN", "")
    ig_id = os.environ.get("IG_BUSINESS_ID", "")
    snapshot: Dict[str, Any] = {"followers_count": 0, "media_count": 0, "recent_posts": []}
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
            params={"fields": "id,media_type,caption,like_count,comments_count,timestamp", "limit": 20, "access_token": token},
            timeout=20,
        )
        if media.status_code == 200:
            for m in media.json().get("data", []):
                mid = m["id"]
                reach, saved, shares = 0, 0, 0
                ins = requests.get(
                    f"https://graph.facebook.com/v21.0/{mid}/insights",
                    params={"metric": "reach,saved,shares", "access_token": token},
                    timeout=12,
                )
                if ins.status_code == 200:
                    for row in ins.json().get("data", []):
                        val = (row.get("values") or [{}])[0].get("value", 0)
                        if row.get("name") == "reach":
                            reach = int(val)
                        elif row.get("name") == "saved":
                            saved = int(val)
                        elif row.get("name") == "shares":
                            shares = int(val)
                snapshot["recent_posts"].append({
                    "media_type": m.get("media_type", ""),
                    "caption_head": (m.get("caption") or "")[:90],
                    "likes": int(m.get("like_count", 0)),
                    "comments": int(m.get("comments_count", 0)),
                    "reach": reach,
                    "saved": saved,
                    "shares": shares,
                })
    except Exception:
        pass
    return snapshot


def run_data_analyst_report(report_type: Literal["midweek_pulse", "weekly_audit"] = "weekly_audit") -> AnalystReport:
    metrics = _fetch_live_ig_metrics()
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
