"""
Zero Noise Cricket v2.0 — Dept 1C: Competitor Outlier Scout (₹0/month, Official Graph API)
Uses Meta's official Instagram Graph API `business_discovery` endpoint (zero scraping, zero bans)
to track competitor cricket Reel accounts managed via Telegram (/competitors add @handle):
  1. Fetches each competitor's last 12 Reels/media.
  2. Calculates Engagement Score = likes + (5 * comments) and each account's median.
  3. Flags true Outliers (>= 2.2x median) — proving topic + hook broke out to non-followers.
  4. Uses AI to extract the winning hook formula, visual archetype, and an ORIGINAL Hinglish re-angle
     for @zeronoisecricket (never copying word-for-word).
  5. Saves to state/competitor_outliers.json so script_studio.py and daily Telegram reports use them.
"""

from __future__ import annotations

import json
import os
import re
import statistics
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List

import requests

from core.key_pool import call_json
from core.state_store import read_json, write_json
from departments.publishing.publisher import notify_telegram


COMPETITORS_FILE = "competitors.json"
OUTLIERS_FILE = "competitor_outliers.json"
HANDLE_RE = re.compile(r"@?([A-Za-z0-9._]{2,30})")


def _clean_handle(raw: str) -> str:
    h = raw.strip().lstrip("@").lower()
    h = re.sub(r"[^a-z0-9._]", "", h)
    return h[:30]


def load_competitors() -> List[str]:
    data = read_json(COMPETITORS_FILE, {"handles": []})
    raw_list = data.get("handles", []) if isinstance(data, dict) else (data if isinstance(data, list) else [])
    cleaned = []
    seen = set()
    for item in raw_list:
        h = _clean_handle(str(item))
        if h and h not in seen:
            seen.add(h)
            cleaned.append(h)
    return cleaned


def save_competitors(handles: List[str]) -> List[str]:
    cleaned = []
    seen = set()
    for item in handles:
        h = _clean_handle(str(item))
        if h and h not in seen:
            seen.add(h)
            cleaned.append(h)
    write_json(
        COMPETITORS_FILE,
        {"updated_at": datetime.now(timezone.utc).isoformat(), "handles": cleaned},
    )
    return cleaned


def manage_competitors_command(payload: str) -> List[str]:
    """Handles Telegram /competitors commands:
      - /competitors                  -> list saved competitors
      - /competitors add @a @b        -> add one or more handles
      - /competitors remove @a        -> remove one or more handles
      - /competitors clear            -> clear all handles
    """
    text = (payload or "").strip()
    handles = load_competitors()

    if not text or text.lower() == "list":
        if not handles:
            notify_telegram(
                "🕵️ [COMPETITOR OUTLIER SCOUT]\n"
                "No competitor handles saved yet.\n\n"
                "Add them anytime with:\n"
                "/competitors add @cricketofyy @cricketcore10 @onlyinfonofan\n"
                "Then run /outliers to scan their viral outlier Reels!"
            )
        else:
            formatted = "\n".join(f"• @{h}" for h in handles)
            notify_telegram(
                f"🕵️ [TRACKED COMPETITORS ({len(handles)})]\n{formatted}\n\n"
                "Commands:\n"
                "• /competitors add @handle\n"
                "• /competitors remove @handle\n"
                "• /outliers (scan now)"
            )
        return handles

    parts = text.split()
    action = parts[0].lower()
    raw_targets = parts[1:]

    if action == "clear":
        save_competitors([])
        notify_telegram("🗑️ Cleared all tracked competitor handles.")
        return []

    extracted = [_clean_handle(t) for t in raw_targets if _clean_handle(t)]
    if action in ("add", "+") and extracted:
        before = set(handles)
        added = [h for h in extracted if h not in before]
        handles = save_competitors(handles + extracted)
        notify_telegram(
            f"✅ Added {len(added)} competitor(s): {', '.join('@' + h for h in added) or 'already tracked'}\n"
            f"Total tracked: {len(handles)}\n"
            "Run /outliers anytime to scan their top viral Reels!"
        )
        return handles

    if action in ("remove", "rm", "del", "delete", "-") and extracted:
        rem_set = set(extracted)
        removed = [h for h in handles if h in rem_set]
        handles = save_competitors([h for h in handles if h not in rem_set])
        notify_telegram(
            f"🗑️ Removed {len(removed)} competitor(s): {', '.join('@' + h for h in removed) or 'not found'}\n"
            f"Remaining tracked: {len(handles)}"
        )
        return handles

    # If user just typed "/competitors @handle1 @handle2" without "add", treat as add
    fallback_handles = [_clean_handle(t) for t in parts if t.startswith("@") and _clean_handle(t)]
    if fallback_handles:
        handles = save_competitors(handles + fallback_handles)
        notify_telegram(
            f"✅ Saved competitors ({len(handles)} total): {', '.join('@' + h for h in handles)}\n"
            "Run /outliers to scan their viral outlier Reels!"
        )
        return handles

    notify_telegram(
        "ℹ️ Usage:\n"
        "• /competitors (list)\n"
        "• /competitors add @handle1 @handle2\n"
        "• /competitors remove @handle1\n"
        "• /outliers (scan now)"
    )
    return handles


def _fetch_competitor_reels(handle: str, ig_id: str, token: str, limit: int = 12) -> Dict[str, Any]:
    """Fetches a public Business/Creator account's recent Reels via Meta's official business_discovery API."""
    fields = (
        f"business_discovery.username({handle})"
        f"{{username,followers_count,media_count,"
        f"media.limit({limit}){{id,caption,media_type,media_product_type,like_count,comments_count,timestamp,permalink,thumbnail_url}}}}"
    )
    try:
        r = requests.get(
            f"https://graph.facebook.com/v21.0/{ig_id}",
            params={"fields": fields, "access_token": token},
            timeout=18,
        )
        if r.status_code != 200:
            return {"handle": handle, "error": f"HTTP {r.status_code}", "reels": []}
        bd = r.json().get("business_discovery") or {}
        followers = int(bd.get("followers_count", 0) or 0)
        raw_media = (bd.get("media") or {}).get("data", []) or []

        reels = []
        for m in raw_media:
            mtype = str(m.get("media_type", "")).upper()
            mprod = str(m.get("media_product_type", "")).upper()
            if mprod == "REELS" or mtype == "VIDEO":
                likes = int(m.get("like_count", 0) or 0)
                comments = int(m.get("comments_count", 0) or 0)
                # Weighted engagement score: comments carry 5x weight because cricket debates explode via comments
                eng_score = likes + (comments * 5)
                reels.append({
                    "id": m.get("id", ""),
                    "handle": handle,
                    "followers": followers,
                    "caption": (m.get("caption") or "").replace("\n", " ").strip()[:240],
                    "likes": likes,
                    "comments": comments,
                    "eng_score": eng_score,
                    "timestamp": m.get("timestamp", ""),
                    "permalink": m.get("permalink", ""),
                    "thumbnail_url": m.get("thumbnail_url", ""),
                })

        if not reels:
            return {"handle": handle, "followers": followers, "median_score": 0, "reels": []}

        scores = [x["eng_score"] for x in reels]
        median_score = max(1.0, float(statistics.median(scores)))
        for x in reels:
            x["outlier_multiplier"] = round(x["eng_score"] / median_score, 2)
            # Engagement relative to follower count helps spot small-page breakout hits
            x["er_pct"] = round((x["eng_score"] / max(500, followers)) * 100.0, 2)

        reels.sort(key=lambda x: (x["outlier_multiplier"], x["eng_score"]), reverse=True)
        return {"handle": handle, "followers": followers, "median_score": round(median_score, 1), "reels": reels}
    except Exception as exc:
        return {"handle": handle, "error": str(exc)[:120], "reels": []}


def scout_competitor_outliers(force: bool = False, notify: bool = False) -> Dict[str, Any]:
    """Scans all saved competitor handles, finds 2.0x+ Outlier Reels, and distills original Hinglish re-angles."""
    cached = read_json(OUTLIERS_FILE, {})
    if not force and cached.get("updated_at"):
        try:
            last_dt = datetime.fromisoformat(str(cached["updated_at"]).replace("Z", "+00:00"))
            if datetime.now(timezone.utc) - last_dt < timedelta(hours=12):
                return cached
        except Exception:
            pass

    handles = load_competitors()
    if not handles:
        if notify:
            notify_telegram(
                "🕵️ [COMPETITOR OUTLIER SCOUT]\n"
                "No competitors configured yet.\n"
                "Add handles via Telegram: /competitors add @cricketofyy @cricketcore10"
            )
        return cached

    token = os.environ.get("META_ACCESS_TOKEN", "")
    ig_id = os.environ.get("IG_BUSINESS_ID", "")
    if not token or not ig_id:
        if notify:
            notify_telegram("⚠️ [COMPETITOR SCOUT] META_ACCESS_TOKEN or IG_BUSINESS_ID missing.")
        return cached

    all_outliers: List[Dict[str, Any]] = []
    errors: List[str] = []
    scanned_count = 0

    for h in handles[:20]:
        res = _fetch_competitor_reels(h, ig_id, token, limit=12)
        if res.get("error"):
            errors.append(f"@{h}: {res['error']}")
            continue
        scanned_count += 1
        reels = res.get("reels", [])
        # Keep true outliers (>= 2.0x median) or the single top breakout reel if >= 1.4x
        hits = [r for r in reels if r.get("outlier_multiplier", 0) >= 2.0][:2]
        if not hits and reels and reels[0].get("outlier_multiplier", 0) >= 1.4:
            hits = [reels[0]]
        all_outliers.extend(hits)

    all_outliers.sort(key=lambda x: (x.get("outlier_multiplier", 0), x.get("eng_score", 0)), reverse=True)
    top_raw = all_outliers[:6]

    reangled_ideas: List[Dict[str, Any]] = []
    if top_raw:
        prompt = (
            "You are the Viral Cricket Reels Creative Director & Motion-Design Strategist for @zeronoisecricket.\n"
            "Below are REAL COMPETITOR OUTLIER REELS that just outperformed their own channel medians by 2x-10x+:\n"
            f"{json.dumps(top_raw, indent=2)}\n\n"
            "Deeply reverse-engineer WHY each outlier went viral — not just its hook, but its FULL creative execution: "
            "topic framing, script pacing, scene-by-scene visual structure, motion graphics treatment, and animation rhythm. "
            "Then invent 4 ORIGINAL, FRESH Hinglish Reel blueprints for @zeronoisecricket (NEVER copy word-for-word — "
            "take inspiration from their winning topic, script structure, scenes, motion graphics, and animations with sharper live stats).\n\n"
            'Return strict JSON: {"blueprints": [{"source_handle": "@...", "outlier_multiplier": 3.4, '
            '"original_topic": "fresh Hinglish/English viral cricket topic", '
            '"why_it_popped": "1 short sentence", '
            '"two_sec_hinglish_hook": "punchy 2-second Hinglish hook", '
            '"script_pacing": "e.g. 22s punchy 4-beat rapid-fire: Shock Hook -> Numeric Stat Proof -> Twist -> Debate Poll", '
            '"scene_blueprint": ["vs_split", "stat_bar", "photo_cutout", "poll_end"], '
            '"motion_graphics_style": "e.g. Kinetic numeric stat bars + floating player cutouts + red-stamp pop-ins + Ken Burns zoom", '
            '"animation_styles": ["zoom_punch", "slam_in", "slide_reveal", "zoom_punch"], '
            '"visual_template": "scrapbook_board|broadcast_dataviz|cinematic_doc|stadium_cutout_2d", '
            '"cover_template": "scrapbook_polaroid|dramatic_cutout|broadcast_gold", '
            '"bgm_mood": "hype|suspense|debate|triumph", '
            '"poll_cta": "short 3-5 word Hinglish poll like COMMENT A YA B", '
            '"seo_keywords": ["Player", "Team", "IPL 2027"]}]}'
        )
        try:
            ai = call_json(prompt, role="editorial")
            if isinstance(ai, list):
                reangled_ideas = [x for x in ai if isinstance(x, dict)][:4]
            elif isinstance(ai, dict):
                raw_bp = ai.get("blueprints", [])
                reangled_ideas = [x for x in raw_bp if isinstance(x, dict)][:4] if isinstance(raw_bp, list) else []
        except Exception:
            pass

    result = {
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "competitors_tracked": len(handles),
        "competitors_scanned": scanned_count,
        "errors": errors[:5],
        "top_outliers": top_raw,
        "reangled_blueprints": reangled_ideas,
    }
    write_json(OUTLIERS_FILE, result)

    if notify:
        lines = [f"🕵️ [COMPETITOR OUTLIER SCOUT] Scanned {scanned_count}/{len(handles)} accounts\n"]
        if top_raw:
            lines.append("🔥 TOP OUTLIER REELS DETECTED:")
            for o in top_raw[:3]:
                lines.append(
                    f"• @{o['handle']} ({o['outlier_multiplier']}x median | ❤️{o['likes']:,} 💬{o['comments']:,})\n"
                    f"  \"{o['caption'][:95]}\"\n"
                    f"  {o.get('permalink', '')}"
                )
        else:
            lines.append("No 2x+ outlier spikes detected in the latest batch yet.")
        if reangled_ideas:
            lines.append("\n💡 ORIGINAL HINGLISH ANGLES FOR @ZERONOISECRICKET:")
            for idx, bp in enumerate(reangled_ideas[:3], 1):
                scenes_txt = " -> ".join(bp.get("scene_blueprint") or [])
                lines.append(
                    f"{idx}. {bp.get('original_topic', '')}\n"
                    f"   Hook: \"{bp.get('two_sec_hinglish_hook', '')}\"\n"
                    f"   Pacing: {bp.get('script_pacing', '15-30s tight punchy')}\n"
                    f"   Scenes & Motion: {scenes_txt or bp.get('visual_template', 'broadcast_dataviz')} | {bp.get('motion_graphics_style', '')[:90]}\n"
                    f"   Template: {bp.get('visual_template', 'broadcast_dataviz')} | Cover: {bp.get('cover_template', 'broadcast_gold')}"
                )
        if errors:
            lines.append(f"\n⚠️ Skipped (private/personal or rate limit): {', '.join(errors[:3])}")
        notify_telegram("\n".join(lines)[:3800])

    return result


def get_competitor_outlier_context() -> str:
    """Formats cached competitor outlier blueprints (topic, script pacing, scenes, motion graphics, animations) for Script Studio."""
    data = read_json(OUTLIERS_FILE, {})
    bps = data.get("reangled_blueprints", [])
    if not bps:
        return "No competitor outliers scanned yet (add handles via Telegram /competitors add @handle)."
    lines = ["PROVEN COMPETITOR OUTLIER CREATIVE BLUEPRINTS (TAKE INSPIRATION FOR TOPIC, SCRIPT PACING, SCENES, MOTION GRAPHICS & ANIMATIONS):"]
    for bp in bps[:4]:
        scenes_seq = " -> ".join(bp.get("scene_blueprint") or []) or "vs_split -> stat_bar -> photo_polaroid -> poll_end"
        anims_seq = ", ".join(bp.get("animation_styles") or []) or "zoom_punch, slam_in, slide_reveal"
        lines.append(
            f"- [{bp.get('source_handle', '')} {bp.get('outlier_multiplier', '')}x outlier] "
            f"Topic: {bp.get('original_topic', '')} | Hook: {bp.get('two_sec_hinglish_hook', '')} "
            f"| Script Pacing: {bp.get('script_pacing', '20-28s tight 4-5 beat proof')} "
            f"| Scene Sequence: {scenes_seq} "
            f"| Motion Graphics: {bp.get('motion_graphics_style', 'Kinetic stat bars + Ken Burns photo cards')} "
            f"| Animations: {anims_seq} "
            f"| Theme: {bp.get('visual_template', 'broadcast_dataviz')} + {bp.get('cover_template', 'broadcast_gold')} (BGM: {bp.get('bgm_mood', 'debate')}) "
            f"| Why: {bp.get('why_it_popped', '')}"
        )
    return "\n".join(lines)
