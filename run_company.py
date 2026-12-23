"""
Zero Noise Cricket v2.0 — Complete Company Orchestrator CLI (All 7 Departments)
Jobs:
  - breaking_news     : Dept 1 + 2 + 5 + Publishing
  - daily_carousel    : Dept 2B (5-7 slides) + 5 + Publishing
  - daily_reel        : Dept 3 (Live Explainer + Voiceover + Remotion + Cover) + 5 + Publishing
  - evergreen_reel    : Dept 3 (Evergreen Cricket History Vault) + 5 + Publishing
  - hype_edit         : Dept 4 (Velocity/Beat-Sync/Mask-Off/Podcast, real audio only) + 5 + Publishing
  - community_replies : Dept 6A (Official Graph API witty replies + Comment-to-DM)
  - external_sniper   : Dept 6B (In-niche + Out-of-niche viral meme sniper -> Telegram)
  - trend_radar       : Dept 1B (Instagram & Indian meme Trend Radar)
  - midweek_pulse     : Dept 7A + 7B (Thursday pace check -> Data Analyst -> CEO + Founder)
  - weekly_board      : Dept 7A + 7B + 7D (Sunday Insights -> CEO Directives -> Live Media Kit + Brand Desk)
  - manual_learn      : Dept 7C (/learn photo/video/cover upload -> versioned design_playbook.json)
  - brand_desk        : Dept 7D (Manual trigger to draft tailored brand sponsorship pitches)
  - set_target        : Updates CEO Agent weekly/monthly targets
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import uuid
from pathlib import Path
from typing import Literal

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from core.media_scout import download_verified_photo, make_clean_cutout
from core.schemas import AnalystReport, CEODirectives, ClassifiedStory, CopyPackage, StoryCategory
from core.state_store import is_story_duplicate, read_json, record_published_story, story_tokens, write_json
from departments.agency_brain.ceo_agent import run_ceo_strategy_update
from departments.agency_brain.daily_learner import learn_from_manual_upload
from departments.agency_brain.data_analyst import refresh_reel_insights_playbook, run_data_analyst_report
from departments.agency_brain.monetization_desk import draft_brand_outreach_pitches, update_live_media_kit_page
from departments.carousel_studio.planner import build_carousel_deck
from departments.carousel_studio.renderer import render_carousel_deck
from departments.community.external_sniper import dispatch_sniper_pack_to_telegram
from departments.community.own_comments import run_own_comment_responder
from departments.design_studio.copy_studio import produce_copy_package
from departments.design_studio.playwright_renderer import render_story_graphic
from departments.hype_studio.velocity_engine import produce_hype_or_podcast_reel
from departments.intelligence.classifier import classify_raw_item
from departments.intelligence.news_scout import fetch_fresh_cricket_items
from departments.intelligence.trend_radar import load_active_trends, refresh_trend_radar
from departments.publishing.publisher import (
    notify_telegram,
    publish_carousel_to_instagram_and_facebook,
    publish_reel_to_instagram_and_facebook,
    publish_to_instagram_and_facebook,
    upload_to_cloudinary,
    upload_video_to_cloudinary,
)
from departments.reels_studio.pipeline import produce_remotion_reel
from departments.reels_studio.script_studio import generate_creator_assistant_ideas
from departments.visual_qa.gatekeeper import inspect_before_publish, inspect_carousel_before_publish


OUT_DIR = ROOT / "rendered_output"
MAX_QA_RETRIES = 2



def _is_pending_photo_request(headline: str, source_url: str = "") -> bool:
    """Returns True if this story (or same-context headline) already has an active Telegram photo request."""
    pending_file = ROOT / "state" / "pending_photo_requests.json"
    if not pending_file.exists():
        return False
    try:
        pending = json.loads(pending_file.read_text(encoding="utf-8"))
    except Exception:
        return False
    new_toks = story_tokens(headline)
    for entry in pending.values():
        st = entry.get("story", {})
        if source_url and st.get("source_url") == source_url:
            return True
        prev_text = f"{st.get('raw_headline', '')} {st.get('player_name', '')} {st.get('team_a', '')}"
        prev_toks = story_tokens(prev_text)
        if new_toks and prev_toks and len(new_toks & prev_toks) >= 2:
            return True
    return False


def _format_live_telegram_post(res: dict, caption: str) -> str:
    """Formats the post-publish Telegram notification cleanly with IG/FB IDs and full caption."""
    ig_id = res.get("ig_id", "")
    fb_id = res.get("fb_id", "")
    lines = []
    if ig_id:
        lines.append(f"AUTO-PUBLISHED LIVE ON @zeronoisecricket (IG ID: {ig_id})")
    else:
        lines.append("AUTO-PUBLISHED LIVE ON @zeronoisecricket")
    if fb_id:
        lines.append(f"Cross-posted to Facebook Page: ZeroNoise Cricket (FB ID: {fb_id})")
    header = "\n".join(lines)
    full_msg = f"{header}\n\n{caption.strip()}"
    return full_msg[:1000]


def _prune_expired_photo_requests(ttl_seconds: int = 3600) -> None:
    """Aborts any pending photo request where Founder did not reply within 1 hour."""
    import json as _json, time as _time
    pending_file = ROOT / "state" / "pending_photo_requests.json"
    if not pending_file.exists():
        return
    try:
        pending = _json.loads(pending_file.read_text(encoding="utf-8"))
    except Exception:
        return
    now = _time.time()
    kept = {}
    changed = False
    for req_id, entry in pending.items():
        expires_at = float(entry.get("expires_at", 0))
        if expires_at and now > expires_at:
            st = entry.get("story", {})
            headline = st.get("raw_headline", req_id)
            record_published_story(headline, "aborted_no_photo", st.get("source_url", ""))
            notify_telegram(f"⏭️ [ABORTED — 1h Photo Timeout] {headline}\nNo photo received within 1 hour; skipped permanently.")
            changed = True
        else:
            kept[req_id] = entry
    if changed:
        pending_file.write_text(_json.dumps(kept, indent=2), encoding="utf-8")


def run_breaking_news_cycle(dry_run: bool = False) -> int:
    _prune_expired_photo_requests(3600)
    fresh_items = fetch_fresh_cricket_items(max_age_hours=3.0, limit=10)
    if not fresh_items:
        print("[v2.0 Scout] No fresh non-duplicate stories in the last 4 hours.")
        return 0

    trends = load_active_trends()
    photo_requests_sent = 0
    for raw in fresh_items:
        story = classify_raw_item(raw)
        if story is None:
            continue
        dedup_key = f"{story.raw_headline} {story.player_name} {story.team_a}".strip()
        if is_story_duplicate(dedup_key, source_url=story.source_url, player_name=story.player_name):
            print(f"[v2.0 Dedup] Skipping duplicate story context: {story.raw_headline}")
            continue
        if _is_pending_photo_request(dedup_key, source_url=story.source_url):
            print(f"[v2.0 PhotoWait] Already awaiting Founder photo on Telegram (skipping spam): {story.raw_headline}")
            continue

        work_dir = OUT_DIR / f"post_{uuid.uuid4().hex[:8]}"
        qa_feedback = ""
        final_png: Path | None = None
        final_copy = None
        verdict = None

        for attempt in range(1, MAX_QA_RETRIES + 2):
            copy = produce_copy_package(story, trends, qa_feedback=qa_feedback)
            bg_photo = download_verified_photo(story, work_dir, qa_hint=qa_feedback[:80])
            if not bg_photo:
                break

            cutout_photo = None
            if story.category in (StoryCategory.BATTING_MILESTONE, StoryCategory.BOWLING_MILESTONE):
                cutout_photo = make_clean_cutout(bg_photo, work_dir / f"cutout_{attempt}.png")
                if not cutout_photo:
                    qa_feedback = "solo player full-body celebration"
                    continue

            out_png = work_dir / f"card_attempt_{attempt}.png"
            render_story_graphic(story, copy, out_png, bg_photo=bg_photo, cutout_photo=cutout_photo)
            verdict = inspect_before_publish(out_png, story, copy)
            if verdict.passed:
                final_png, final_copy = out_png, copy
                break
            qa_feedback = verdict.regeneration_feedback

        if not final_png or not final_copy:
            reason = verdict.regeneration_feedback if verdict else "No matching real cricket photo found"
            print(f"[v2.0 Skipped — No Valid Photo / QA Hold] {story.raw_headline}: {reason}")
            continue
            # Only ask Founder once per story (and max 1 photo request per run)
            if photo_requests_sent >= 1 or _is_pending_photo_request(dedup_key, source_url=story.source_url):
                print(f"[v2.0 PhotoReq Throttled] {story.raw_headline}")
                continue
            req_id = f"img_{uuid.uuid4().hex[:6]}"
            pending_file = ROOT / "state" / "pending_photo_requests.json"
            pending_file.parent.mkdir(parents=True, exist_ok=True)
            import time as _time
            pending = json.loads(pending_file.read_text(encoding="utf-8")) if pending_file.exists() else {}
            pending[req_id] = {
                "story": story.model_dump(mode="json"),
                "copy": copy.model_dump(mode="json") if "copy" in locals() and copy else {},
                "reason": reason,
                "created_at": _time.time(),
                "expires_at": _time.time() + 3600,
            }
            pending_file.write_text(json.dumps(pending, indent=2), encoding="utf-8")
            photo_requests_sent += 1
            notify_telegram(
                f"📸 [PHOTO NEEDED — {req_id}]\n"
                f"Story: {story.raw_headline}\n"
                f"Reason: {reason}\n\n"
                f"Reply with a real photo of {story.player_name or story.team_a or 'this story'} "
                f"captioned: /photo {req_id}\n(If no photo is sent within 1 hour, this story is aborted automatically.)"
            )
            continue

        if dry_run or os.environ.get("DRY_RUN", "").lower() == "true":
            return 1

        img_url = upload_to_cloudinary(final_png)
        res = publish_to_instagram_and_facebook(img_url, final_copy.caption)
        record_published_story(f"{story.raw_headline} | {final_copy.headline} {story.player_name} {story.team_a}".strip(), story.category.value, story.source_url, ig_id=res.get("ig_id", ""), player_name=story.player_name)
        notify_telegram(
            _format_live_telegram_post(res, final_copy.caption),
            photo_path=final_png,
        )
        return 1
    return 0


def run_daily_carousel_cycle(dry_run: bool = False) -> int:
    items = fetch_fresh_cricket_items(max_age_hours=36.0, limit=14)
    trends = load_active_trends()
    work_dir = OUT_DIR / f"carousel_{uuid.uuid4().hex[:8]}"
    qa_feedback = ""
    final_slides, final_deck, verdict = [], None, None

    for attempt in range(1, MAX_QA_RETRIES + 2):
        deck = build_carousel_deck(items, trends, qa_feedback=qa_feedback)
        slide_pngs = render_carousel_deck(deck, work_dir / f"attempt_{attempt}")
        verdict = inspect_carousel_before_publish(slide_pngs[0], deck.topic, deck.caption)
        if verdict.passed:
            final_slides, final_deck = slide_pngs, deck
            break
        qa_feedback = verdict.regeneration_feedback

    if not final_slides or not final_deck:
        notify_telegram(f"⚠️ [v2.0 CAROUSEL QA HELD]\nReason: {verdict.regeneration_feedback if verdict else 'Failed'}")
        return 0

    if dry_run or os.environ.get("DRY_RUN", "").lower() == "true":
        return 1

    urls = [upload_to_cloudinary(p) for p in final_slides]
    res = publish_carousel_to_instagram_and_facebook(urls, final_deck.caption)
    record_published_story(final_deck.topic, "carousel", ig_id=res.get("ig_id", ""))
    notify_telegram(_format_live_telegram_post(res, final_deck.caption), photo_path=final_slides[0])
    return 1


def run_reel_studio_cycle(mode: Literal["live_explainer", "evergreen_history"], dry_run: bool = False) -> int:
    items = fetch_fresh_cricket_items(max_age_hours=24.0, limit=10) if mode == "live_explainer" else []
    trends = load_active_trends()
    work_dir = OUT_DIR / f"reel_{uuid.uuid4().hex[:8]}"
    qa_feedback = ""
    final_mp4, final_cover, final_pkg, verdict = None, None, None, None
    best_fallback = None  # (score, mp4, cover, pkg, verdict)

    for attempt in range(1, MAX_QA_RETRIES + 1):
        mp4, cover, pkg = produce_remotion_reel(mode, items, trends, work_dir / f"attempt_{attempt}", qa_feedback=qa_feedback)
        verdict = inspect_carousel_before_publish(cover, pkg.topic, pkg.caption)
        if best_fallback is None or verdict.overall_score >= best_fallback[0]:
            best_fallback = (verdict.overall_score, mp4, cover, pkg, verdict)
        if verdict.passed:
            final_mp4, final_cover, final_pkg = mp4, cover, pkg
            break
        qa_feedback = verdict.regeneration_feedback

    qa_warning_note = ""
    if not final_mp4 or not final_cover or not final_pkg:
        if best_fallback is None:
            notify_telegram(f"⚠️ [v2.0 REEL FAILED] ({mode})\nReason: {verdict.regeneration_feedback if verdict else 'No video rendered'}")
            return 0
        _, final_mp4, final_cover, final_pkg, verdict = best_fallback
        qa_warning_note = f"⚠️ QA Note (Draft delivered for your review): {verdict.regeneration_feedback[:220]}\n"

    if dry_run or os.environ.get("DRY_RUN", "").lower() == "true":
        return 1

    # Reels auto-publishing DISABLED per Founder rule — ALWAYS send rendered MP4 URL + cover to Telegram for manual review
    vid_url = upload_video_to_cloudinary(final_mp4)
    header = (
        f"🎬 [v2.0 REEL DRAFT — NOT PUBLISHED] {final_pkg.cover_headline} ({mode}) | QA: {verdict.overall_score}/10"
        if not qa_warning_note
        else f"🎬 [v2.0 REEL DRAFT — QA WARNING] {final_pkg.cover_headline} ({mode}) | QA: {verdict.overall_score}/10"
    )
    notify_telegram(
        f"{header}\n"
        f"{qa_warning_note}"
        f"SEO Keywords: {', '.join(final_pkg.seo_keywords[:5])}\n"
        f"Video: {vid_url}\n\nCaption:\n{final_pkg.caption[:650]}",
        photo_path=final_cover,
    )
    return 1


def run_hype_studio_cycle(dry_run: bool = False) -> int:
    items = fetch_fresh_cricket_items(max_age_hours=24.0, limit=10)
    trends = load_active_trends()
    work_dir = OUT_DIR / f"hype_{uuid.uuid4().hex[:8]}"

    mp4, cover, pkg = produce_hype_or_podcast_reel(items, trends, work_dir)
    verdict = inspect_carousel_before_publish(cover, f"{pkg.player_name} {pkg.cover_headline}", pkg.caption)
    if not verdict.passed:
        notify_telegram(f"⚠️ [v2.0 HYPE QA HELD] {pkg.player_name}\nReason: {verdict.regeneration_feedback}")
        return 0

    if dry_run or os.environ.get("DRY_RUN", "").lower() == "true":
        return 1

    # Hype Reels auto-publishing DISABLED per Founder rule — send preview + video URL to Telegram for manual review
    vid_url = upload_video_to_cloudinary(mp4)
    notify_telegram(
        f"🔥 [v2.0 HYPE REEL DRAFT — NOT PUBLISHED] {pkg.player_name} ({pkg.mode}) | QA: {verdict.overall_score}/10\n"
        f"Video: {vid_url}\n\nCaption:\n{pkg.caption[:600]}",
        photo_path=cover,
    )
    return 1


def run_manual_photo_cycle(payload_str: str, dry_run: bool = False) -> int:
    """Publishes a held breaking news story using the Founder's Telegram /photo upload & optional source credit."""
    import re as _re
    import requests as _requests

    try:
        obj = json.loads(payload_str) if payload_str.strip().startswith("{") else {"caption": payload_str}
    except Exception:
        obj = {"caption": payload_str}

    file_id = str(obj.get("file_id", "")).strip()
    caption = str(obj.get("caption", "")).strip()
    if not file_id:
        notify_telegram("⚠️ Please attach a photo with your /photo message.")
        return 0

    pending_file = ROOT / "state" / "pending_photo_requests.json"
    if not pending_file.exists():
        notify_telegram("⚠️ No pending photo requests found (they expire after 1 hour).")
        return 0

    pending = json.loads(pending_file.read_text(encoding="utf-8"))
    if not pending:
        notify_telegram("⚠️ No pending photo requests found.")
        return 0

    # Match explicit img_XXXXXX if given; otherwise pick the most recent pending request
    m_id = _re.search(r"(img_[a-f0-9]{6})", caption, flags=_re.IGNORECASE)
    req_id = m_id.group(1).lower() if (m_id and m_id.group(1).lower() in pending) else max(
        pending.keys(), key=lambda k: float(pending[k].get("created_at", 0))
    )
    entry = pending[req_id]
    story = ClassifiedStory(**entry["story"])

    # Extract optional custom credit (e.g., "image-source: ANI", "source: BCCI", "credit: Getty")
    m_src = _re.search(r"(?:image[-_ ]?source|source|credit)\s*[:=-]?\s*([A-Za-z0-9 ._&-]{2,40})", caption, flags=_re.IGNORECASE)
    if m_src:
        story.source_domain = m_src.group(1).strip()

    copy_data = entry.get("copy") or {}
    if copy_data:
        copy = CopyPackage(**copy_data)
    else:
        copy = produce_copy_package(story, load_active_trends())

    # Download exact photo from Telegram Bot API
    bot = os.environ.get("TELEGRAM_BOT_TOKEN", "")
    gf = _requests.get(f"https://api.telegram.org/bot{bot}/getFile", params={"file_id": file_id}, timeout=15)
    gf.raise_for_status()
    file_path = gf.json()["result"]["file_path"]
    dl = _requests.get(f"https://api.telegram.org/file/bot{bot}/{file_path}", timeout=25)
    dl.raise_for_status()

    work_dir = OUT_DIR / f"manual_photo_{uuid.uuid4().hex[:6]}"
    work_dir.mkdir(parents=True, exist_ok=True)
    bg_photo = work_dir / "founder_photo.jpg"
    bg_photo.write_bytes(dl.content)

    cutout_photo = None
    if story.category in (StoryCategory.BATTING_MILESTONE, StoryCategory.BOWLING_MILESTONE):
        cutout_photo = make_clean_cutout(bg_photo, work_dir / "cutout.png")

    out_png = work_dir / "card_final.png"
    render_story_graphic(story, copy, out_png, bg_photo=bg_photo, cutout_photo=cutout_photo)

    if dry_run or os.environ.get("DRY_RUN", "").lower() == "true":
        return 1

    img_url = upload_to_cloudinary(out_png)
    res = publish_to_instagram_and_facebook(img_url, copy.caption)
    record_published_story(
        f"{story.raw_headline} | {copy.headline} {story.player_name} {story.team_a}".strip(),
        story.category.value,
        story.source_url,
        ig_id=res.get("ig_id", ""),
    )
    pending.pop(req_id, None)
    pending_file.write_text(json.dumps(pending, indent=2), encoding="utf-8")
    notify_telegram(_format_live_telegram_post(res, copy.caption), photo_path=out_png)
    return 1


def main() -> None:
    parser = argparse.ArgumentParser(description="Zero Noise Cricket v2.0 Complete Company Runner")
    parser.add_argument(
        "--job",
        required=True,
        choices=[
            "breaking_news", "daily_carousel", "daily_reel", "evergreen_reel",
            "hype_edit", "community_replies", "external_sniper", "trend_radar",
            "midweek_pulse", "weekly_board", "manual_learn", "manual_photo", "brand_desk", "set_target", "reel_insights_learn", "creator_ideas",
        ],
    )
    parser.add_argument("--payload", default="")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    if args.job == "breaking_news":
        run_breaking_news_cycle(dry_run=args.dry_run)
    elif args.job == "daily_carousel":
        run_daily_carousel_cycle(dry_run=args.dry_run)
    elif args.job == "daily_reel":
        try:
            run_reel_studio_cycle("live_explainer", dry_run=args.dry_run)
        except Exception as exc:
            notify_telegram(f"⚠️ [v2.0 REEL FAILED] daily_reel error: {type(exc).__name__}: {str(exc)[:300]}")
            raise
    elif args.job == "evergreen_reel":
        try:
            run_reel_studio_cycle("evergreen_history", dry_run=args.dry_run)
        except Exception as exc:
            notify_telegram(f"⚠️ [v2.0 REEL FAILED] evergreen_reel error: {type(exc).__name__}: {str(exc)[:300]}")
            raise
    elif args.job == "hype_edit":
        run_hype_studio_cycle(dry_run=args.dry_run)
    elif args.job == "community_replies":
        n = run_own_comment_responder(load_active_trends())
        print(f"[v2.0 Community] Sent {n} official comment replies.")
    elif args.job == "external_sniper":
        n = dispatch_sniper_pack_to_telegram(load_active_trends())
        print(f"[v2.0 Sniper] Dispatched {n} copy-ready comments to Telegram.")
    elif args.job == "trend_radar":
        brief = refresh_trend_radar()
        print(f"[v2.0 TrendRadar] Updated {len(brief.trends)} active trends.")
    elif args.job == "midweek_pulse":
        report = run_data_analyst_report("midweek_pulse")
        if report.pace_status == "behind":
            run_ceo_strategy_update(report)
    elif args.job == "weekly_board":
        report = run_data_analyst_report("weekly_audit")
        directives = run_ceo_strategy_update(report)
        update_live_media_kit_page(report, directives)
        draft_brand_outreach_pitches(report, directives, force=False)
    elif args.job == "manual_photo":
        run_manual_photo_cycle(args.payload, dry_run=args.dry_run)
    elif args.job == "manual_learn":
        try:
            obj = json.loads(args.payload) if args.payload.strip().startswith("{") else {"caption": args.payload}
        except Exception:
            obj = {"caption": args.payload}
        learn_from_manual_upload(str(obj.get("file_id", "")), str(obj.get("caption", "")), OUT_DIR / f"learn_{uuid.uuid4().hex[:6]}")
    elif args.job == "brand_desk":
        raw_rep = read_json("analyst_report.json", None)
        raw_dir = read_json("weekly_directives.json", None)
        rep = AnalystReport(**raw_rep) if raw_rep else run_data_analyst_report("weekly_audit")
        dirs = CEODirectives(**raw_dir) if raw_dir else run_ceo_strategy_update(rep)
        update_live_media_kit_page(rep, dirs)
        draft_brand_outreach_pitches(rep, dirs, force=True)
    elif args.job == "set_target":
        write_json("ceo_targets.json", {"raw_target": args.payload})
        notify_telegram(f"🎯 [v2.0 CEO] Target updated: {args.payload}")
    elif args.job == "reel_insights_learn":
        refresh_reel_insights_playbook(force=True, notify=True)
    elif args.job == "creator_ideas":
        generate_creator_assistant_ideas(fetch_fresh_cricket_items(max_age_hours=24.0, limit=10), load_active_trends())


if __name__ == "__main__":
    main()
