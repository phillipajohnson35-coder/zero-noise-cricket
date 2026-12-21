"""
Zero Noise Cricket v2.0 — Dept 6B: Ban-Safe External Engagement Sniper (Instagram & Facebook Only)
Finds REAL Instagram / Facebook posts & reels (NEVER news articles),
drafts 3 witty comment angles per post, and delivers a copy-ready 1-tap Sniper Pack to Telegram.
"""

from __future__ import annotations

import html
import re
import urllib.parse
from typing import List, Tuple
import requests

from core.key_pool import call_json
from core.schemas import SniperCommentDraft, TrendBrief
from departments.publishing.publisher import notify_telegram

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
)

SOCIAL_QUERIES: List[Tuple[str, str]] = [
    ("cricket", 'site:instagram.com/reel OR site:instagram.com/p ("Virat Kohli" OR "Rohit Sharma" OR "IPL" OR "KKR" OR "LSG" OR "CSK" OR "RCB" OR "BCCI")'),
    ("cricket", 'site:facebook.com ("Indian Cricket" OR "IPL" OR "Virat Kohli" OR "Rohit Sharma")'),
    ("out_of_niche_meme", 'site:instagram.com/reel ("India" "meme" OR "relatable" OR "viral")'),
    ("brand_or_athlete", 'site:instagram.com/p ("Zomato" OR "Swiggy" OR "Netflix India")'),
]

_VALID_SOCIAL_URL_RE = re.compile(
    r"^https?://(?:www\.)?(?:instagram\.com/(?:p|reel|tv)/|facebook\.com/(?:[^/]+/posts/|reel/|watch/|photo))",
    re.IGNORECASE,
)


def _search_duckduckgo_social(query: str, max_results: int = 3) -> List[Tuple[str, str]]:
    """Finds real Instagram/Facebook post URLs via DuckDuckGo HTML (free, zero API key)."""
    url = f"https://html.duckduckgo.com/html/?q={urllib.parse.quote_plus(query)}"
    try:
        r = requests.get(url, headers={"User-Agent": USER_AGENT}, timeout=12)
        if r.status_code != 200:
            return []
        matches = re.findall(
            r'<a[^>]+class="result__a"[^>]+href="([^"]+)"[^>]*>(.*?)</a>',
            r.text,
            flags=re.IGNORECASE | re.DOTALL,
        )
        out: List[Tuple[str, str]] = []
        seen = set()
        for raw_href, raw_title in matches:
            href = raw_href
            if "uddg=" in href:
                qs = urllib.parse.parse_qs(urllib.parse.urlparse(href).query)
                href = qs.get("uddg", [href])[0]
            href = urllib.parse.unquote(href).strip()
            if not _VALID_SOCIAL_URL_RE.match(href) or href in seen:
                continue
            title = re.sub(r"<[^>]+>", "", html.unescape(raw_title)).strip()
            if not title:
                continue
            seen.add(href)
            out.append((title, href))
            if len(out) >= max_results:
                break
        return out
    except Exception:
        return []


def _collect_targets(limit_per_niche: int = 2) -> List[dict]:
    targets: List[dict] = []
    seen = set()
    for niche, query in SOCIAL_QUERIES:
        for title, link in _search_duckduckgo_social(query, max_results=limit_per_niche):
            if link in seen:
                continue
            seen.add(link)
            targets.append({"niche": niche, "title": title, "url": link})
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
            f"SOCIAL POST ({t['niche']}): {t['title']}\n"
            f"PLATFORM URL: {t['url']}\n"
            f"ACTIVE TREND JOKES:\n{trend_ctx}\n\n"
            "Step 1: Brainstorm 3 short, ultra-witty, memorable, humorous comments (max 15 words each) to leave "
            "on this Instagram/Facebook post to earn pinned comments & profile clicks.\n"
            "Step 2: Score all 3 out of 10 and output ONLY the winning comment.\n\n"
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
        print("[Sniper] No fresh Instagram/Facebook post links found this cycle.")
        return 0

    lines = ["🎯 ZERO NOISE SNIPER PACK (Real Instagram & Facebook Posts Only)\n"]
    for idx, d in enumerate(drafts, start=1):
        plat = "IG" if "instagram.com" in d.target_url.lower() else "FB"
        tag = f"🏏 CRICKET ({plat})" if d.niche == "cricket" else (f"🔥 VIRAL MEME ({plat})" if d.niche == "out_of_niche_meme" else f"🏢 BRAND ({plat})")
        lines.append(
            f"{idx}. [{tag}] ({d.humor_score:.1f}/10)\n"
            f"Post: {d.target_title}\n"
            f"Comment: {d.best_comment}\n"
            f"Link: {d.target_url}\n"
        )
    notify_telegram("\n".join(lines))
    return len(drafts)