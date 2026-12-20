"""
Zero Noise Cricket v2.0 — Dept 6B: Ban-Safe External Engagement Sniper (In-Niche + Out-of-Niche)
Scans BOTH cricket (athletes, creators, IPL, ICC/BCCI) AND out-of-niche viral memes/brands,
drafts 3 witty comment angles per item, audits them /10 for humor & memorability,
and delivers a copy-ready 1-tap Sniper Pack to Telegram (zero bot-ban risk).
"""

from __future__ import annotations

import json
import xml.etree.ElementTree as ET
from typing import List, Tuple
import requests

from core.key_pool import call_json
from core.schemas import SniperCommentDraft, TrendBrief
from departments.publishing.publisher import notify_telegram


SNIPER_FEEDS: List[Tuple[str, str]] = [
    ("cricket", "https://news.google.com/rss/search?q=(Virat+Kohli+OR+Rohit+Sharma+OR+MS+Dhoni+OR+IPL+OR+BCCI)+Instagram+when:1d&hl=en-IN&gl=IN&ceid=IN:en"),
    ("out_of_niche_meme", "https://news.google.com/rss/search?q=(viral+meme+India+OR+Instagram+trend+India+OR+trending+reel)+when:1d&hl=en-IN&gl=IN&ceid=IN:en"),
    ("brand_or_athlete", "https://news.google.com/rss/search?q=(Zomato+OR+Swiggy+OR+Netflix+India+OR+Indian+athlete)+viral+post+when:1d&hl=en-IN&gl=IN&ceid=IN:en"),
]


def _collect_targets(limit_per_niche: int = 2) -> List[dict]:
    targets: List[dict] = []
    for niche, url in SNIPER_FEEDS:
        try:
            r = requests.get(url, timeout=10)
            if r.status_code != 200:
                continue
            root = ET.fromstring(r.content)
            count = 0
            for item in root.findall(".//item"):
                title = (item.findtext("title") or "").strip()
                link = (item.findtext("link") or "").strip()
                if not title:
                    continue
                targets.append({"niche": niche, "title": title, "url": link})
                count += 1
                if count >= limit_per_niche:
                    break
        except Exception:
            continue
    return targets


def build_external_sniper_pack(trends: TrendBrief) -> List[SniperCommentDraft]:
    targets = _collect_targets(limit_per_niche=2)
    if not targets:
        return []

    trend_ctx = "\n".join(f"- {t.trend_name}: {t.comment_joke_hook}" for t in trends.trends[:5]) or "None active."
    drafts: List[SniperCommentDraft] = []

    for t in targets[:4]:
        prompt = (
            "You are the Viral Comment Writer + Humor Auditor for @zeronoisecricket.\n"
            f"TARGET ({t['niche']}): {t['title']}\n"
            f"ACTIVE TREND JOKES:\n{trend_ctx}\n\n"
            "Step 1: Brainstorm 3 short, ultra-witty, memorable, humorous comments (max 16 words each) that @zeronoisecricket "
            "can leave on this creator/athlete/brand/meme post to earn pinned comments & profile clicks. "
            "Even for out-of-niche viral memes, keep it naturally hilarious (subtle cricket twist ONLY if funny, never forced!).\n"
            "Step 2: Score all 3 out of 10 for Humor, Relatability, and Memorability, and output ONLY the winning comment.\n\n"
            'Return strict JSON: {"best_comment": "...", "humor_score": 8.9, "trend_reference": "..."}'
        )
        try:
            res = call_json(prompt, role="editorial")
            drafts.append(
                SniperCommentDraft(
                    target_title=t["title"][:120],
                    niche=t["niche"],  # type: ignore[arg-type]
                    target_url=t["url"],
                    best_comment=str(res.get("best_comment", "")).strip(),
                    humor_score=float(res.get("humor_score", 8.0)),
                    trend_reference=str(res.get("trend_reference", "")),
                )
            )
        except Exception:
            continue

    return drafts


def dispatch_sniper_pack_to_telegram(trends: TrendBrief) -> int:
    drafts = build_external_sniper_pack(trends)
    if not drafts:
        return 0

    lines = ["🎯 ZERO NOISE SNIPER PACK (1-Tap Safe Engagement — In-Niche + Viral Memes)\n"]
    for idx, d in enumerate(drafts, start=1):
        tag = "🏏 CRICKET" if d.niche == "cricket" else ("🔥 VIRAL MEME" if d.niche == "out_of_niche_meme" else "🏢 BRAND/ATHLETE")
        lines.append(
            f"{idx}. [{tag}] ({d.humor_score:.1f}/10)\n"
            f"Post: {d.target_title}\n"
            f"Comment: {d.best_comment}\n"
            f"Link: {d.target_url}\n"
        )
    notify_telegram("\n".join(lines))
    return len(drafts)
