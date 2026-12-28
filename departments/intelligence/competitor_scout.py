"""
Zero Noise Cricket v2.0 — Dept 1C: Competitor Outlier Scout (₹0/month, Official Graph API)
Uses Meta's official Instagram Graph API `business_discovery` endpoint (zero scraping, zero bans)
to track competitor cricket Reel accounts managed via Telegram (/competitors add @handle):
  1. Checks total saved competitors and scans HALF of the list per run (max cap: 15 accounts/run)
     in continuous round-robin rotation every 12 hours so every run scans distinct accounts.
  2. Fetches ONLY the latest 2-4 Reels per account for the freshest topics and sharpest blueprints.
  3. Calculates Engagement Score = likes + (5 * comments) and each account's median.
  4. Flags true Outliers (>= 2.0x median, or >= 1.4x breakout fallback).
  5. Reverse-engineers ALL 11 viral dimensions (topic selection, hooks, pacing, scene flow,
     motion graphics, animations, cover image, BGM mood, storytelling/explanation, script writing,
     and balanced comment-magnet ending) and rewrites them as ORIGINAL faceless Hinglish blueprints
     for @zeronoisecricket in state/competitor_outliers.json.
"""

from __future__ import annotations

import json
import math
import os
import re
import statistics
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Tuple

import requests

from core.key_pool import call_json
from core.state_store import read_json, write_json
from departments.publishing.publisher import notify_telegram


COMPETITORS_FILE = "competitors.json"
OUTLIERS_FILE = "competitor_outliers.json"
HANDLE_RE = re.compile(r"@?([A-Za-z0-9._]{2,30})")
MAX_ACCOUNTS_PER_RUN = 15
LATEST_REELS_MIN = 2
LATEST_REELS_MAX = 4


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


def _select_round_robin_batch(handles: List[str], cached: Dict[str, Any]) -> Tuple[List[str], int, int, int]:
    """
    Checks total saved competitors, picks HALF of them capped at MAX_ACCOUNTS_PER_RUN (15):
      - 20 total -> scans 10 per run (Run 1: 1-10, Run 2: 11-20, Run 3: 1-10...)
      - 24 total -> scans 12 per run
      - 34 total -> scans 15 per run (max cap)
    Returns (batch_handles, start_cursor, next_cursor, batch_size).
    """
    total = len(handles)
    if total == 0:
        return [], 0, 0, 0
    batch_size = total if total <= 1 else min(MAX_ACCOUNTS_PER_RUN, math.ceil(total / 2))
    raw_cursor = cached.get("scan_cursor", 0) if isinstance(cached, dict) else 0
    try:
        cursor = int(raw_cursor) % total
    except (TypeError, ValueError):
        cursor = 0

    batch = [handles[(cursor + i) % total] for i in range(batch_size)]
    next_cursor = (cursor + batch_size) % total
    return batch, cursor, next_cursor, batch_size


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
            batch_sz = len(handles) if len(handles) <= 1 else min(MAX_ACCOUNTS_PER_RUN, math.ceil(len(handles) / 2))
            formatted = "\n".join(f"• @{h}" for h in handles)
            notify_telegram(
                f"🕵️ [TRACKED COMPETITORS ({len(handles)}) — {batch_sz}/run every 12h]\n{formatted}\n\n"
                "Commands:\n"
                "• /competitors add @handle\n"
                "• /competitors remove @handle\n"
                "• /outliers (scan next batch now)"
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
        batch_sz = len(handles) if len(handles) <= 1 else min(MAX_ACCOUNTS_PER_RUN, math.ceil(len(handles) / 2))
        notify_telegram(
            f"✅ Added {len(added)} competitor(s): {', '.join('@' + h for h in added) or 'already tracked'}\n"
            f"Total tracked: {len(handles)} (scanning {batch_sz} distinct accounts per 12h run)\n"
            "Run /outliers anytime to scan the next batch!"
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
        batch_sz = len(handles) if len(handles) <= 1 else min(MAX_ACCOUNTS_PER_RUN, math.ceil(len(handles) / 2))
        notify_telegram(
            f"✅ Saved competitors ({len(handles)} total | {batch_sz}/run every 12h): {', '.join('@' + h for h in handles)}\n"
            "Run /outliers to scan their viral outlier Reels!"
        )
        return handles

    notify_telegram(
        "ℹ️ Usage:\n"
        "• /competitors (list)\n"
        "• /competitors add @handle1 @handle2\n"
        "• /competitors remove @handle1\n"
        "• /outliers (scan next batch now)"
    )
    return handles


def _fetch_competitor_reels(handle: str, ig_id: str, token: str, max_reels: int = LATEST_REELS_MAX) -> Dict[str, Any]:
    """Fetches a public Business/Creator account's latest 2-4 Reels via Meta's official business_discovery API."""
    # Request only the latest 4 media items so we stay strictly within the freshest 2-4 Reels
    media_fetch_limit = max(LATEST_REELS_MIN, min(LATEST_REELS_MAX, max_reels))
    fields = (
        f"business_discovery.username({handle})"
        f"{{username,followers_count,media_count,"
        f"media.limit({media_fetch_limit}){{id,caption,media_type,media_product_type,like_count,comments_count,timestamp,permalink,thumbnail_url}}}}"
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
                if len(reels) >= LATEST_REELS_MAX:
                    break

        if not reels:
            return {"handle": handle, "followers": followers, "median_score": 0, "reels": []}

        scores = [x["eng_score"] for x in reels]
        median_score = max(1.0, float(statistics.median(scores)))
        for x in reels:
            x["outlier_multiplier"] = round(x["eng_score"] / median_score, 2)
            x["er_pct"] = round((x["eng_score"] / max(500, followers)) * 100.0, 2)

        reels.sort(key=lambda x: (x["outlier_multiplier"], x["eng_score"]), reverse=True)
        return {
            "handle": handle,
            "followers": followers,
            "reels_checked": len(reels),
            "median_score": round(median_score, 1),
            "reels": reels,
        }
    except Exception as exc:
        return {"handle": handle, "error": str(exc)[:120], "reels": []}


def scout_competitor_outliers(force: bool = False, notify: bool = False) -> Dict[str, Any]:
    """
    Scans the next round-robin half-batch (max 15 accounts) of saved competitors every 12h,
    checks only their latest 2-4 Reels, finds 2.0x+ Outlier Reels, and distills 4 original
    11-dimension faceless Hinglish blueprints for @zeronoisecricket.
    """
    cached = read_json(OUTLIERS_FILE, {})
    if not force and cached.get("updated_at"):
        try:
            last_dt = datetime.fromisoformat(str(cached["updated_at"]).replace("Z", "+00:00"))
            # 11-hour cache ensures every 12-hour cron run always triggers a fresh batch rotation
            if datetime.now(timezone.utc) - last_dt < timedelta(hours=11):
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

    batch_handles, start_cursor, next_cursor, batch_size = _select_round_robin_batch(handles, cached)

    all_outliers: List[Dict[str, Any]] = []
    errors: List[str] = []
    scanned_count = 0

    for h in batch_handles:
        res = _fetch_competitor_reels(h, ig_id, token, max_reels=LATEST_REELS_MAX)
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
        _today_str = datetime.now(timezone.utc).strftime("%B %d, %Y")
        prompt = (
            f"TODAY'S REAL DATE: {_today_str}.\n"
            "CRITICAL TEMPORAL REALITY RULE (ZERO FAKE FUTURE MATCHES!):\n"
            "  * ANY tournament or match scheduled AFTER today (e.g. IPL 2027, World Cup 2027) HAS NOT HAPPENED YET!\n"
            "  * NEVER write past-tense match recaps or fake last-over analyses for upcoming tournaments "
            "(FORBIDDEN: 'World Cup 2027 final last-over nail-biter analysis', 'Kya rookie ne veteran ko dhool chata di?' for IPL 2027).\n"
            "  * For upcoming tournaments, frame ideas strictly as previews, squad/retention debates, auctions, predictions, or comparisons to REAL past editions (e.g. '2011/2023 World Cup' or 'IPL 2024-2026')!\n\n"
            "You are the Viral Cricket Reels Creative Director & Motion-Design Strategist for @zeronoisecricket (a FACELESS Hinglish cricket channel).\n"
            "Below are REAL COMPETITOR OUTLIER REELS from their latest 2-4 Reels that just outperformed their channel medians by 2x-10x+:\n"
            f"{json.dumps(top_raw, indent=2)}\n\n"
            "Deeply reverse-engineer ALL 11 creative dimensions of WHY each outlier went viral:\n"
            "  1. Topic selection (what fresh angle / curiosity gap / rivalry triggered clicks)\n"
            "  2. Hooks (Visual + Text + Verbal 0-2s open-loop hook)\n"
            "  3. Pacing (duration, beat speed, suspense pauses)\n"
            "  4. Scene flow (ordered sequence of faceless visual widgets)\n"
            "  5. Motion graphics (cutouts, leaderboards, dot counters, 3D card flips, round battles, balance scales, bidding bars)\n"
            "  6. Animations (zoom punches, stamp slams, SVG circles, confetti reveals, slide-ups)\n"
            "  7. Cover image (player-only white-bordered cutout concept, 3-5 word cover headline, stamp)\n"
            "  8. BGM mood (hype, suspense, debate, or triumph)\n"
            "  9. Storytelling or explanation structure (4-vs-1 mystery, stat ladder, deadpan sarcasm, over-by-over story, or strawman flip)\n"
            " 10. Script writing style (natural Indian Gen-Z Hinglish tone, exact stat reveals, zero filler)\n"
            " 11. Ending (balanced synthesis + irresistible scenario question that makes viewers want to comment — no lazy flat CTAs)\n\n"
            "Then rewrite and recreate 4 ORIGINAL, FRESH Hinglish Reel blueprints in @zeronoisecricket's faceless style "
            "(NEVER copy word-for-word — elevate them with sharper live stats and our modular Remotion widgets: "
            "locked_reveal_card, round_battle_card, dot_matrix_counter, bidding_bar_break, stamp_polaroid, motion_graphic_studio, "
            "leaderboard_circle, balance_scale, combined_grid_2x2, pixel_mystery_reveal, podium_cutout_bars, comment_bubble_poll, "
            "scoreboard, timeline, trophy_grid, vs_split, stat_bar, photo_cutout).\n\n"
            'Return strict JSON: {"blueprints": [{"source_handle": "@...", "outlier_multiplier": 3.4, '
            '"original_topic": "fresh Hinglish/English viral cricket topic", '
            '"topic_selection_logic": "why this topic angle wins right now", '
            '"why_it_popped": "1 crisp sentence", '
            '"two_sec_hinglish_hook": "punchy 0-2s Hinglish open-loop hook", '
            '"script_archetype": "four_vs_one_mystery|stat_ladder_reveal|deadpan_sarcasm|over_by_over_story|strawman_flip|standard_explainer", '
            '"storytelling_style": "how the explanation unfolds beat-by-beat", '
            '"script_writing_angle": "Gen-Z Hinglish phrasing & stat-reveal rhythm", '
            '"script_pacing": "e.g. 28-36s 5-beat cadence with 0.3s suspense pause before reveal", '
            '"scene_blueprint": ["combined_grid_2x2", "pixel_mystery_reveal", "leaderboard_circle", "comment_bubble_poll"], '
            '"motion_graphics_style": "specific faceless graphics to build", '
            '"animation_styles": ["zoom_punch", "stat_counter_pop", "cutout_reveal", "kinetic_quote"], '
            '"visual_template": "scrapbook_board|broadcast_dataviz|cinematic_doc|stadium_cutout_2d", '
            '"cover_template": "scrapbook_polaroid|dramatic_cutout|broadcast_gold", '
            '"cover_design_angle": "player cutout(s) + white border + headline + stamp concept", '
            '"bgm_mood": "hype|suspense|debate|triumph", '
            '"ending_style": "balanced synthesis + specific scenario dilemma driving comments", '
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

    # Code-level Temporal Reality Filter: drop impossible future-match "final/last-over recap" blueprints
    _cur_yr = datetime.now(timezone.utc).year
    _clean_bps = []
    for _bp in reangled_ideas:
        _blob = f"{_bp.get('original_topic', '')} {_bp.get('two_sec_hinglish_hook', '')}".lower()
        _future_yr_match = any(f"20{y}" in _blob for y in range((_cur_yr % 100) + 1, (_cur_yr % 100) + 5))
        _past_recap_claim = any(
            bad in _blob for bad in (
                "last-over nail-biter analysis", "last over nail-biter analysis", "final last-over",
                "final last over", "dhool chata di", "ne hara diya", "match analysis", "post-match",
            )
        )
        if _future_yr_match and _past_recap_claim:
            continue
        _clean_bps.append(_bp)
    if _clean_bps:
        reangled_ideas = _clean_bps

    result = {
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "competitors_tracked": len(handles),
        "batch_size": batch_size,
        "batch_handles": batch_handles,
        "scan_cursor": next_cursor,
        "competitors_scanned": scanned_count,
        "latest_reels_window": f"{LATEST_REELS_MIN}-{LATEST_REELS_MAX}",
        "errors": errors[:5],
        "top_outliers": top_raw,
        "reangled_blueprints": reangled_ideas,
    }
    write_json(OUTLIERS_FILE, result)

    if notify:
        lines = [
            f"🕵️ [COMPETITOR OUTLIER SCOUT] Batch {scanned_count}/{batch_size} scanned "
            f"(Total tracked: {len(handles)} | Next 12h batch starts at #{next_cursor + 1} | Latest 2-4 Reels/page)\n"
        ]
        if top_raw:
            lines.append("🔥 TOP OUTLIER REELS DETECTED:")
            for o in top_raw[:3]:
                lines.append(
                    f"• @{o['handle']} ({o['outlier_multiplier']}x median | ❤️{o['likes']:,} 💬{o['comments']:,})\n"
                    f"  \"{o['caption'][:95]}\"\n"
                    f"  {o.get('permalink', '')}"
                )
        else:
            lines.append("No 2x+ outlier spikes detected in this batch's latest 2-4 Reels yet.")
        if reangled_ideas:
            lines.append("\n💡 ORIGINAL HINGLISH RECREATIONS FOR @ZERONOISECRICKET:")
            for idx, bp in enumerate(reangled_ideas[:3], 1):
                scenes_txt = " -> ".join(bp.get("scene_blueprint") or [])
                lines.append(
                    f"{idx}. {bp.get('original_topic', '')}\n"
                    f"   Hook: \"{bp.get('two_sec_hinglish_hook', '')}\"\n"
                    f"   Story & Pacing: {bp.get('script_archetype', 'explainer')} | {bp.get('script_pacing', '25-35s punchy')}\n"
                    f"   Scene Flow & Motion: {scenes_txt or bp.get('visual_template', 'broadcast_dataviz')} | {bp.get('motion_graphics_style', '')[:80]}\n"
                    f"   Cover & BGM: {bp.get('cover_design_angle', bp.get('cover_template', 'dramatic_cutout'))[:70]} | BGM: {bp.get('bgm_mood', 'debate')}\n"
                    f"   Ending: {bp.get('ending_style', bp.get('poll_cta', ''))[:90]}"
                )
        if errors:
            lines.append(f"\n⚠️ Skipped (private/personal or rate limit): {', '.join(errors[:3])}")
        notify_telegram("\n".join(lines)[:3800])

    return result


def get_competitor_outlier_context() -> str:
    """Formats cached 11-dimension competitor outlier blueprints for Script Studio recreation."""
    data = read_json(OUTLIERS_FILE, {})
    bps = data.get("reangled_blueprints", [])
    if not bps:
        return "No competitor outliers scanned yet (add handles via Telegram /competitors add @handle)."
    lines = [
        "PROVEN COMPETITOR OUTLIER 11-DIMENSION BLUEPRINTS "
        "(REVERSE-ENGINEER & RECREATE IN @ZERONOISECRICKET'S FACELESS STYLE — NEVER COPY):"
    ]
    for bp in bps[:4]:
        scenes_seq = " -> ".join(bp.get("scene_blueprint") or []) or "vs_split -> scoreboard -> photo_cutout -> comment_bubble_poll"
        anims_seq = ", ".join(bp.get("animation_styles") or []) or "zoom_punch, stat_counter_pop, cutout_reveal"
        lines.append(
            f"- [{bp.get('source_handle', '')} {bp.get('outlier_multiplier', '')}x outlier] "
            f"Topic: {bp.get('original_topic', '')} ({bp.get('topic_selection_logic', '')}) "
            f"| Hook: {bp.get('two_sec_hinglish_hook', '')} "
            f"| Archetype & Story: {bp.get('script_archetype', 'standard_explainer')} — {bp.get('storytelling_style', '')} "
            f"| Script Style: {bp.get('script_writing_angle', '')} "
            f"| Pacing: {bp.get('script_pacing', '25-36s tight proof')} "
            f"| Scene Flow: {scenes_seq} "
            f"| Motion Graphics: {bp.get('motion_graphics_style', '')} "
            f"| Animations: {anims_seq} "
            f"| Cover: {bp.get('cover_template', 'dramatic_cutout')} ({bp.get('cover_design_angle', '')}) "
            f"| Theme & BGM: {bp.get('visual_template', 'broadcast_dataviz')} / {bp.get('bgm_mood', 'debate')} "
            f"| Ending: {bp.get('ending_style', '')} (CTA: {bp.get('poll_cta', '')})"
        )
    return "\n".join(lines)
