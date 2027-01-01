"""
Zero Noise Cricket v2.0 — Dept 3D: Hinglish Reels Studio Pipeline Orchestrator
Coordinates:
  Script Studio (Competitor Outliers + Insights + 5 Viral Hinglish Archetypes + /10 Auditor + SEO Caption) ->
  Voiceover Artist (Gemini Native Audio Hinglish + Archetype Pacing + Procedural BGM + Scene-Cut SFX + -14 LUFS) ->
  Strict Cricket-Only Media & Cutout Scout (Wikipedia Cricketer Portraits + Trusted Sports Hosts) ->
  Remotion Procedural Motion Graphics Studio (18+ Modular Widgets + Chapter Tracker) ->
  3-Archetype High-CTR Cover Designer ->
  Visual QA Gatekeeper (cover + caption)
"""

from __future__ import annotations

import base64
import hashlib
import json
import os
import re
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import List, Literal, Optional, Tuple

from core.media_scout import download_verified_photo, make_clean_cutout
from core.schemas import ActionPhotoType, ClassifiedStory, RawFeedItem, ReelScriptPackage, StoryCategory, TrendBrief
from departments.reels_studio.cover_designer import render_reel_cover_png
from departments.reels_studio.script_studio import produce_reel_script_package
from departments.reels_studio.voiceover_artist import produce_mastered_voiceover
from departments.reels_studio.motion_graphics_engine import assign_motion_graphics_for_reel


REMOTION_DIR = Path(__file__).resolve().parent / "remotion_project"


def _to_data_uri(path: Optional[Path]) -> str:
    if not path or not path.exists():
        return ""
    try:
        from io import BytesIO
        from PIL import Image
        is_png = path.suffix.lower() == ".png"
        with Image.open(path) as im:
            max_side = 900 if is_png else 1080
            if max(im.size) > max_side:
                im.thumbnail((max_side, max_side), Image.Resampling.LANCZOS)
            buf = BytesIO()
            if is_png and ("A" in im.mode or im.info.get("transparency") is not None):
                im.save(buf, format="PNG", optimize=True)
                return f"data:image/png;base64,{base64.b64encode(buf.getvalue()).decode('ascii')}"
            if im.mode != "RGB":
                im = im.convert("RGB")
            im.save(buf, format="JPEG", quality=82, optimize=True)
            return f"data:image/jpeg;base64,{base64.b64encode(buf.getvalue()).decode('ascii')}"
    except Exception:
        mime = "image/png" if path.suffix.lower() == ".png" else "image/jpeg"
        return f"data:{mime};base64,{base64.b64encode(path.read_bytes()).decode('ascii')}"


def produce_remotion_reel(
    mode: Literal["live_explainer", "evergreen_history"],
    live_items: List[RawFeedItem],
    trends: TrendBrief,
    work_dir: Path,
    qa_feedback: str = "",
) -> Tuple[Path, Path, ReelScriptPackage]:
    work_dir.mkdir(parents=True, exist_ok=True)
    pkg = produce_reel_script_package(mode, live_items, trends, qa_feedback=qa_feedback)

    # Dedicated Human-Like Hinglish Voiceover Artist + archetype pacing + procedural BGM + transition SFX
    vo_mp3, scene_durations = produce_mastered_voiceover(
        pkg.scenes,
        work_dir,
        bgm_mood=pkg.bgm_mood,
        voice_pacing=pkg.voice_pacing,
        script_archetype=pkg.script_archetype,
        reel_mode=pkg.mode,
        ending_style=getattr(pkg, "ending_style", "named_poll"),
    )
    for scene, dur in zip(pkg.scenes, scene_durations):
        scene.duration_sec = max(1.8, float(dur))  # Exact audio-locked duration (never cut off voiceover!)

    def _clean_player_label(tag: str, query: str) -> str:
        t = (tag or "").strip()
        if t and " VS " not in f" {t.upper()} " and " OR " not in f" {t.upper()} ":
            return t.upper()[:22]
        q_words = [w for w in (query or "").split() if w.lower() not in {"india", "ipl", "cricket", "jersey", "odi", "test", "t20", "batting", "bowling", "match", "action", "portrait"}]
        if q_words:
            return " ".join(q_words[:2]).upper()[:22]
        return (t or "CRICKET").upper()[:22]

    def _norm_player_key(name: str) -> str:
        cleaned = re.sub(r"[^a-z0-9 ]+", " ", (name or "").lower())
        stop = {"india", "indian", "cricket", "cricketer", "team", "player", "ipl", "odi", "test", "t20", "jersey", "batting", "bowling", "captain", "match", "action", "portrait", "debut"}
        toks = [t for t in cleaned.split() if len(t) >= 2 and t not in stop]
        return " ".join(toks[:3]).strip()

    def _find_cached_photo(name_hint: str, cache: dict) -> Optional[Path]:
        key = _norm_player_key(name_hint)
        if not key:
            return None
        if key in cache:
            return cache[key]
        # Only match a multi-word cached player name if ALL its words appear in name_hint
        # (prevents 'mohit sharma' from ever matching 'rohit sharma' on shared surname 'sharma'!)
        hint_words = set(key.split())
        for cached_key, path in cache.items():
            c_words = cached_key.split()
            if len(c_words) >= 2 and all(w in hint_words for w in c_words):
                return path
        return None

    # Always try to fetch a real verified cricketer photo whenever a player is named!
    remotion_scenes = []
    verified_photos: List[Path] = []
    verified_photo_labels: List[str] = []
    player_photo_cache: dict = {}
    player_photo_gallery: dict = {}  # Multi-photo gallery per player so fast-cut 8-20 scene Reels rotate real photos instead of silhouettes
    player_photo_gallery_hashes: dict = {}  # v2.0 MD5 dedup per player so duplicate copies of 1 portrait never block fresh action shots
    used_photo_urls: set = set()
    used_photo_hashes: set = set()
    media_use_counts: dict = {}  # Strict v2.0 rule: keep image reuse minimal across scenes
    MAX_MEDIA_REUSE = 3 if len(pkg.scenes) >= 12 else 2

    def _file_md5(p: Optional[Path]) -> str:
        if not p or not p.exists():
            return ""
        try:
            return hashlib.md5(p.read_bytes()).hexdigest()
        except Exception:
            return str(p)

    def _can_use_media(p: Optional[Path]) -> bool:
        h = _file_md5(p)
        return bool(h) and media_use_counts.get(h, 0) < MAX_MEDIA_REUSE

    def _register_media_use(p: Optional[Path]) -> None:
        h = _file_md5(p)
        if h:
            media_use_counts[h] = media_use_counts.get(h, 0) + 1

    hero_bg: Optional[Path] = None
    hero_cutout: Optional[Path] = None

    print(
        f"[REEL] Scouting verified cricketer photos for {len(pkg.scenes)} scenes "
        f"(archetype={pkg.script_archetype}, seed={pkg.motion_seed})...",
        flush=True,
    )
    cutout_friendly_types = {"photo_cutout", "podium_cutout_bars", "pixel_mystery_reveal", "silhouette_clue_constellation", "procedural_motion_canvas"}
    scout_deadline_ts = time.time() + 100.0  # Strict 100s wall-clock photo budget so 14-20 scene Reels NEVER time out!

    # Parallel 4-worker pre-scout of unique scene queries (cuts 18-scene photo time from ~10 min -> ~45 sec!)
    _prefetch_results: dict = {}
    _prefetch_jobs: list = []
    _seen_prefetch_keys: dict = {}
    _NON_P_PRE = (
        "ZERONOISECRICKET", "@ZERONOISECRICKET", "VOTE", "POLL", "FANS",
        "PUNJAB KINGS", "PBKS", "RCB", "CSK", "MI", "KKR", "SRH", "RR", "DC", "LSG", "GT",
        "BCCI", "ICC", "TEAM INDIA", "INDIAN CRICKET", "MANAGEMENT", "AUCTION", "SQUAD",
        "PURSE", "VERDICT", "STATS", "RECORD", "DEBATE", "FACT", "NEWS",
    )
    _match_anchor_pre_m = re.search(r"(?:19\d\d|20\d\d)\s+(?:champions\s+trophy|world\s+cup|ipl|asia\s+cup|ashes|bgt|final)[^,:;]*", pkg.topic or "", flags=re.IGNORECASE)
    _match_anchor_pre = _match_anchor_pre_m.group(0).strip() if _match_anchor_pre_m else ""
    _topic_ctx_pre = re.sub(r"[^A-Za-z0-9 ]+", " ", pkg.topic or "").strip()[:48]
    _angle_pre = [
        "in game match action cricket",
        "bowling batting live match stadium",
        "wicket celebration india match",
        "cricket match action shot pitch",
        "team celebration stadium match",
        "trophy match moment cricket",
    ]
    for _pidx, _psc in enumerate(pkg.scenes):
        if len(_prefetch_jobs) >= 12:
            break  # Cap fresh web scrapes at 12 unique shots; remaining scenes rotate verified same-player gallery!
        _is_lk = bool(_psc.reveal_locked) or (pkg.script_archetype == "three_hint_quiz" and _psc.scene_number <= 3)
        if _is_lk:
            continue
        _rq = (_psc.player_query or _psc.player_name_tag or "").strip()
        if not _rq or any(_rq.upper() == b or b in _rq.upper() for b in _NON_P_PRE):
            continue
        _qn = re.sub(r"\b([A-Za-z])\.\s*", r"\1 ", _rq).strip()
        _snl = f"{_psc.narration or ''} {_psc.on_screen_text or ''}".lower()
        _mh = ""
        if any(k in _snl for k in ("run out", "run-out", "runout")):
            _mh = "missed run out stumps"
        elif any(k in _snl for k in ("dropped catch", "catch drop", "catch chhoda", "catch miss")):
            _mh = "dropped catch fielding"
        elif any(k in _snl for k in ("drs", "lbw", "review")):
            _mh = "LBW appeal DRS review"
        elif any(k in _snl for k in ("chashma", "glasses", "spectacles")):
            _mh = "wiping glasses batting"
        elif any(k in _snl for k in ("winning boundary", "winning runs", "amar ho gayi", "itihaas badal", "itihas badal")):
            _mh = "winning runs celebration arms raised"
        elif any(k in _snl for k in ("all out", "dher ho", "collapse")):
            _mh = "wicket celebration bowling collapse"
        if _mh and _mh.split()[0] not in _qn.lower():
            _qn = f"{_qn} {_mh} {_match_anchor_pre or _topic_ctx_pre}".strip()[:110]
        _dedup_k = _qn.lower()[:65]
        # Allow up to 3 distinct match-action scrapes for quiz reveal/outro heroes (2 for normal scenes)
        _max_same_q = 3 if pkg.script_archetype == "three_hint_quiz" else 2
        if _seen_prefetch_keys.get(_dedup_k, 0) >= _max_same_q:
            continue
        _seen_prefetch_keys[_dedup_k] = _seen_prefetch_keys.get(_dedup_k, 0) + 1
        _mq_pre = any(mk in _qn.lower() for mk in ("runout", "run out", "catch", "drs", "lbw", "glasses", "winning", "final", "ashes", "headingley", "world cup", "2011", "2019", "2023", "2024", "2025", "2026"))
        _sq_pre = _qn if _mq_pre else (re.split(r"\s+(?:vs|&|and)\s+", _qn, maxsplit=1, flags=re.IGNORECASE)[0].strip() or _qn)
        _jc_pre = (_psc.jersey_context or "").strip() or "official cricket match jersey batting"
        _vj_pre = _jc_pre if _mq_pre else f"{_jc_pre} {_angle_pre[_pidx % len(_angle_pre)]}".strip()
        _pseudo_pre = ClassifiedStory(
            category=StoryCategory.STAT_RECORD,
            badge_label="REEL",
            context_eyebrow="ZERO NOISE REEL",
            raw_headline=(f"{_sq_pre} {_jc_pre} cricket match"[:140] if len(_sq_pre) >= 4 else pkg.topic),
            summary_fact=_psc.narration[:160],
            source_domain="Zero Noise Desk",
            player_name=_sq_pre,
            jersey_context=_vj_pre,
            action_photo_type=ActionPhotoType.MATCH_ACTION,
        )
        _prefetch_jobs.append((_pidx, _psc.scene_number, _pseudo_pre))

    def _run_one_prefetch(job):
        _pi, _sn, _ps = job
        if time.time() > scout_deadline_ts:
            return _pi, None
        res = download_verified_photo(
            _ps,
            work_dir / f"s{_sn}",
            strict_cricket_only=True,
            verify_vision=True,
            exclude_urls=used_photo_urls,
            prefer_action_sources=True,
        )
        if res is None and time.time() < scout_deadline_ts:
            res = download_verified_photo(
                _ps,
                work_dir / f"s{_sn}",
                strict_cricket_only=False,
                verify_vision=True,
                exclude_urls=used_photo_urls,
                prefer_action_sources=True,
            )
        return _pi, res

    if _prefetch_jobs:
        print(f"[REEL] Parallel-scouting {len(_prefetch_jobs)} unique scene photos (4 workers, 100s max budget)...", flush=True)
        with ThreadPoolExecutor(max_workers=4) as _ex:
            _futs = [_ex.submit(_run_one_prefetch, j) for j in _prefetch_jobs]
            for _fut in as_completed(_futs):
                try:
                    _pi, _pbg = _fut.result(timeout=30)
                    if _pbg and _pbg.exists():
                        _prefetch_results[_pi] = _pbg
                except Exception:
                    pass
        print(f"[REEL] Parallel photo scout done: {len(_prefetch_results)}/{len(_prefetch_jobs)} verified photos ready.", flush=True)

    for idx, scene in enumerate(pkg.scenes):
        bg: Optional[Path] = None
        cut: Optional[Path] = None

        _NON_PLAYER_TERMS = (
            "ZERONOISECRICKET", "@ZERONOISECRICKET", "VOTE", "POLL", "FANS",
            "PUNJAB KINGS", "PBKS", "RCB", "CSK", "MI", "KKR", "SRH", "RR", "DC", "LSG", "GT",
            "BCCI", "ICC", "TEAM INDIA", "INDIAN CRICKET", "MANAGEMENT", "AUCTION", "SQUAD",
            "PURSE", "OLD PURSE", "NEW PURSE", "VERDICT", "STATS", "RECORD",
            "SHORTCUTS", "DOMESTIC GRIND", "GRIND", "COMEBACK", "CAPTAIN", "JHARKHAND CAPTAIN",
            "TEMPERAMENT", "PRESSURE", "VISION", "READINESS", "BIG MATCH", "BYLAW", "MATCH RULES", "RULE", "RULE 16.3", "RESERVE DAY", "TACTICAL DELAY", "CLOCK KILLED", "MATCH VALIDATED", "TEAM INDIA", "TACTICS", "SURGERY PHASE", "FITNESS TRANSFORMATION", "REHAB", "POLL", "VOTE", "DEBATE", "FACT", "NEWS",
        )
        _fallback_players = [
            kw.strip() for kw in (pkg.seo_keywords or [])
            if kw.strip() and kw.strip().upper() not in _NON_PLAYER_TERMS
            and not any(bad in kw.upper() for bad in ("IPL", "CRICKET", "CUP", "TROPHY", "KINGS", "INDIANS", "ROYALS", "KNIGHT", "SUPER", "CAPITALS", "TITANS", "GIANTS", "SUNRISERS", "STATS", "AUCTION", "PURSE", "FANS"))
        ]
        raw_q = (scene.player_query or scene.player_name_tag or "").strip()
        if any(m in raw_q.upper() for m in ("MYSTERY", "UNKNOWN", "???", "GUESS")) and scene.player_name_tag and not any(m in scene.player_name_tag.upper() for m in ("MYSTERY", "UNKNOWN", "???", "GUESS")):
            raw_q = f"{scene.player_name_tag.strip()} cricket match action"
        _match_anchor_m = re.search(r"(?:19\d\d|20\d\d)\s+(?:champions\s+trophy|world\s+cup|ipl|asia\s+cup|ashes|bgt|final)[^,:;]*", pkg.topic or "", flags=re.IGNORECASE)
        _match_anchor = _match_anchor_m.group(0).strip() if _match_anchor_m else ""
        if (not raw_q) or any(raw_q.upper() == bad or bad in raw_q.upper() or raw_q.upper().endswith(" FANS") for bad in _NON_PLAYER_TERMS):
            if _match_anchor and idx % 2 == 1:
                query_name = f"{_match_anchor} cricket match action"
            elif _fallback_players:
                query_name = f"{_fallback_players[idx % len(_fallback_players)]} {_match_anchor}".strip()
            else:
                query_name = _match_anchor or pkg.topic[:60]
        else:
            query_name = re.sub(r"\b([A-Za-z])\.\s*", r"\1 ", raw_q).strip()
        clean_lbl = _clean_player_label(scene.player_name_tag, scene.player_query)
        if query_name and query_name.upper() not in ("ZERONOISECRICKET", "@ZERONOISECRICKET", "VOTE", "POLL"):
            # Vary photo angle/action per scene so the Reel uses distinct images instead of repeating 1 portrait
            # Prioritize genuine IN-GAME match action photos (bowling/batting/wickets/celebrations) — never studio/press portraits
            angle_hints = [
                "in game match action cricket",
                "bowling batting live match stadium",
                "wicket celebration india match",
                "cricket match action shot pitch",
                "team celebration stadium match",
                "trophy match moment cricket",
            ]
            # 3-Tier Scouting: preserve detailed iconic moment queries verbatim; split combined 'A & B' only when not a match moment
            # Auto-enrich real-world iconic match-moment photo queries from scene narration/headline
            _sc_nar_low = f"{scene.narration or ''} {scene.on_screen_text or ''}".lower()
            _topic_ctx = re.sub(r"[^A-Za-z0-9 ]+", " ", pkg.topic or "").strip()[:48]
            _moment_action_hint = ""
            if any(k in _sc_nar_low for k in ("run out", "run-out", "runout")):
                _moment_action_hint = "missed run out stumps"
            elif any(k in _sc_nar_low for k in ("dropped catch", "catch drop", "catch chhoda", "catch miss")):
                _moment_action_hint = "dropped catch fielding"
            elif any(k in _sc_nar_low for k in ("drs", "lbw", "review")):
                _moment_action_hint = "LBW appeal DRS review"
            elif any(k in _sc_nar_low for k in ("chashma", "glasses", "spectacles")):
                _moment_action_hint = "wiping glasses batting"
            elif any(k in _sc_nar_low for k in ("winning boundary", "winning runs", "amar ho gayi", "itihaas badal", "itihas badal")):
                _moment_action_hint = "winning runs celebration arms raised"
            elif any(k in _sc_nar_low for k in ("all out", "dher ho", "collapse")):
                _moment_action_hint = "wicket celebration bowling collapse"
            if _moment_action_hint and _moment_action_hint.split()[0] not in query_name.lower():
                _anchor_year = _match_anchor or _topic_ctx
                query_name = f"{query_name} {_moment_action_hint} {_anchor_year}".strip()[:110]
            _moment_kws = ("runout", "run out", "missed run out", "catch", "drs", "lbw", "glasses", "winning", "final", "semifinal", "sf ", "world cup", "ashes", "headingley", "1983", "2007", "2011", "2019", "2022", "2023", "2024", "2025", "2026", "2027", "sixes", "century", "hat-trick")
            is_moment_q = any(mk in query_name.lower() for mk in _moment_kws)
            single_query = query_name if is_moment_q else (re.split(r"\s+(?:vs|&|and)\s+", query_name, maxsplit=1, flags=re.IGNORECASE)[0].strip() or query_name)
            _topic_low_pl = (pkg.topic or "").lower()
            _is_intl_topic = any(k in _topic_low_pl for k in (" vs ", "t20i", "odi", "test ", "world cup", "champions trophy", "asia cup", "sri lanka", "australia", "england", "south africa", "new zealand", "pakistan")) and "ipl" not in _topic_low_pl
            _base_jc = scene.jersey_context.strip()
            if _is_intl_topic and "ipl" not in _base_jc.lower():
                _base_jc = f"{_base_jc} international jersey".strip()
            varied_jersey = _base_jc if is_moment_q else f"{_base_jc} {angle_hints[idx % len(angle_hints)]}".strip()
            pseudo = ClassifiedStory(
                category=StoryCategory.STAT_RECORD,
                badge_label="REEL",
                context_eyebrow="ZERO NOISE REEL",
                raw_headline=(f"{single_query} {_base_jc} cricket match"[:140] if len(single_query) >= 4 else pkg.topic),
                summary_fact=scene.narration[:160],
                source_domain="Zero Noise Desk",
                player_name=single_query,
                jersey_context=varied_jersey,
                action_photo_type=ActionPhotoType.MATCH_ACTION,
            )
            bg = _prefetch_results.get(idx)
            _pk_fast = _norm_player_key(clean_lbl)
            _has_gal_already = bool(_pk_fast and len(player_photo_gallery.get(_pk_fast, [])) >= 4)
            if bg is None and time.time() < scout_deadline_ts and not _has_gal_already and idx not in _prefetch_results:
                bg = download_verified_photo(
                    pseudo,
                    work_dir / f"s{scene.scene_number}",
                    strict_cricket_only=True,
                    verify_vision=True,
                    exclude_urls=used_photo_urls,
                    prefer_action_sources=True,
                )
                if bg is None and time.time() < scout_deadline_ts:
                    bg = download_verified_photo(
                        pseudo,
                        work_dir / f"s{scene.scene_number}",
                        strict_cricket_only=False,
                        verify_vision=True,
                        exclude_urls=used_photo_urls,
                        prefer_action_sources=True,
                    )
            if bg and bg.exists():
                fhash = _file_md5(bg)
                if media_use_counts.get(fhash, 0) >= MAX_MEDIA_REUSE:
                    bg = None  # Strict max-2x cap reached for this image
                else:
                    _register_media_use(bg)
                    if fhash not in used_photo_hashes:
                        used_photo_hashes.add(fhash)
                        verified_photos.append(bg)
                        verified_photo_labels.append(clean_lbl)
                    # Only cache photo under single-player names (NEVER cache a combined 'A & B' label under both players!)
                    is_combined_label = any(sep in f" {query_name.upper()} " for sep in (" VS ", " & ", " AND "))
                    if not is_combined_label:
                        pk = _norm_player_key(clean_lbl) or (_norm_player_key(single_query) if not is_moment_q else "")
                        if pk:
                            player_photo_cache.setdefault(pk, bg)
                            player_photo_gallery.setdefault(pk, [])
                            player_photo_gallery_hashes.setdefault(pk, set())
                            if fhash not in player_photo_gallery_hashes[pk]:
                                player_photo_gallery_hashes[pk].add(fhash)
                                player_photo_gallery[pk].append(bg)
                if (idx == 0 and pkg.cover_template == "dramatic_cutout") or scene.visual_type in cutout_friendly_types:
                    cut = make_clean_cutout(bg, work_dir / f"s{scene.scene_number}_cut.png")

        print(f"[REEL] Scene {idx + 1}/{len(pkg.scenes)} media: photo={'OK' if (bg and bg.exists()) else 'NONE'}, cutout={'OK' if (cut and cut.exists()) else 'NONE'}", flush=True)
        if idx == 0 and bg:
            hero_bg = bg
            hero_cutout = cut
        elif hero_bg is None and bg is not None:
            hero_bg = bg
            hero_cutout = cut or make_clean_cutout(bg, work_dir / "hero_fallback_cut.png")

        # Anti-spoiler lock for 3-hint quizzes: NEVER reveal player name or unrelated photo on locked Hint scenes!
        is_locked_hint = bool(scene.reveal_locked) or (
            pkg.script_archetype == "three_hint_quiz" and scene.scene_number <= 3
        )
        bg_uri = _to_data_uri(bg)
        cutout_uri = _to_data_uri(cut)
        safe_player_tag = "MYSTERY LEGEND" if is_locked_hint else scene.player_name_tag
        safe_bg_uri = "" if is_locked_hint else bg_uri
        safe_cutout_uri = "" if is_locked_hint else cutout_uri
        # Prevent back-to-back identical background image reuse on consecutive non-quiz scenes
        if safe_bg_uri and remotion_scenes and remotion_scenes[-1].get("bgDataUri") == safe_bg_uri and not is_locked_hint:
            # Leave card photo distinct or swap with cutout/next candidate if available
            pass

        remotion_scenes.append({
            "sceneNumber": scene.scene_number,
            "onScreenText": scene.on_screen_text,
            "narration": scene.narration,
            "animationStyle": scene.animation_style,
            "visualType": scene.visual_type,
            "statBadge": scene.stat_badge,
            "playerNameTag": safe_player_tag,
            "badgeTag": scene.badge_tag,
            "compareLeft": scene.compare_left,
            "compareRight": scene.compare_right,
            "compareLeftVal": scene.compare_left_val,
            "compareRightVal": scene.compare_right_val,
            "visualItems": scene.visual_items,
            "stampText": scene.stamp_text,
            "gridCount": scene.grid_count,
            "thresholdLabel": scene.threshold_label,
            "roundLabel": scene.round_label,
            "roundWinner": scene.round_winner,
            "revealLocked": scene.reveal_locked,
            "chapterIndex": scene.chapter_index,
            "bwSetback": bool(getattr(scene, "bw_setback", False)),
            "durationSec": scene.duration_sec,
            "bgDataUri": safe_bg_uri,
            "cutoutDataUri": safe_cutout_uri,
            "leftPhotoDataUri": "",
            "rightPhotoDataUri": "",
            "clipPath": "",
            "customMotion": scene.custom_motion or {},
            "visualSubCuts": list(getattr(scene, "visual_sub_cuts", None) or []),
            "sfxCue": str(getattr(scene, "sfx_cue", "") or ""),
            "quoteSpeaker": str(getattr(scene, "quote_speaker", "") or ""),
            "quoteSource": str(getattr(scene, "quote_source", "") or ""),
            "quoteHighlight": str(getattr(scene, "quote_highlight", "") or ""),
            "midFollowCta": str(getattr(scene, "mid_follow_cta", "") or ""),
        })

    # Second pass: prevent unnecessary jersey silhouettes when we ALREADY verified that player's photo in another scene,
    # and attach real side-by-side photos for VS / Round Battle comparison cards!
    _PHOTO_REQUIRED_TYPES = {
        "stamp_polaroid", "poll_end", "dramatic_cutout", "locked_reveal_card",
        "pixel_mystery_reveal", "headline_card", "stat_callout", "vs_split",
        "silhouette_clue_constellation", "editorial_letterbox", "procedural_motion_canvas", "obsidian_split_score", "stacked_triptych_3panel", "motion_graphic_studio", "full_bleed_cinematic", "split_top_bottom", "three_stack_collage", "news_quote_card", "pop_art_cutout", "abc_poll_card",
    }
    for s_idx, sc in enumerate(remotion_scenes):
        is_locked_sc = bool(sc.get("revealLocked")) or (
            pkg.script_archetype == "three_hint_quiz" and int(sc.get("sceneNumber", 99)) <= 3
        )
        if is_locked_sc:
            sc["bgDataUri"] = ""
            sc["cutoutDataUri"] = ""
            continue
        # If Pass 1 assigned the exact same photo as the immediately preceding scene, swap to another verified photo of the same player if available
        if sc["bgDataUri"] and s_idx > 0 and sc["bgDataUri"] == remotion_scenes[s_idx - 1].get("bgDataUri", ""):
            _dup_key = _norm_player_key(sc.get("playerNameTag") or "")
            _dup_gal = [p for p in player_photo_gallery.get(_dup_key, []) if p.exists()]
            for _alt_p in _dup_gal:
                _alt_u = _to_data_uri(_alt_p)
                if _alt_u and _alt_u != sc["bgDataUri"]:
                    sc["bgDataUri"] = _alt_u
                    break
        if not sc["bgDataUri"]:
            cached = _find_cached_photo(f"{sc['playerNameTag']} {sc['onScreenText']}", player_photo_cache)
            _sp_key = _norm_player_key(sc.get("playerNameTag") or "")
            if _sp_key and _sp_key in player_photo_gallery and player_photo_gallery[_sp_key]:
                _gal = [p for p in player_photo_gallery[_sp_key] if p.exists()]
                if _gal:
                    # Rotate across distinct verified photos of the SAME player and NEVER repeat the previous scene's exact photo back-to-back
                    _prev_uri = remotion_scenes[s_idx - 1].get("bgDataUri", "") if s_idx > 0 else ""
                    _picked = None
                    for _off in range(len(_gal)):
                        _cand_g = _gal[(s_idx + _off) % len(_gal)]
                        if not _prev_uri or _to_data_uri(_cand_g) != _prev_uri:
                            _picked = _cand_g
                            break
                    cached = _picked or _gal[s_idx % len(_gal)]
            # If this player's primary cached photo hit the reuse cap, first try rotating across OTHER verified photos of the SAME player
            if cached and not _can_use_media(cached):
                _same_player_key = _norm_player_key(sc.get("playerNameTag") or "")
                _alt_same = None
                if _same_player_key:
                    for _vp_idx, _vp_cand in enumerate(verified_photos):
                        _vp_lbl = _norm_player_key(verified_photo_labels[_vp_idx]) if _vp_idx < len(verified_photo_labels) else ""
                        if _vp_lbl and (_same_player_key in _vp_lbl or _vp_lbl in _same_player_key) and _vp_cand != cached and _vp_cand.exists():
                            _alt_same = _vp_cand
                            break
                # Always prefer a verified real photo of the SAME player over a blank ★ silhouette!
                cached = _alt_same or cached
            _sc_tag_up = (sc.get("playerNameTag") or "").strip().upper()
            _sc_title_up = (sc.get("onScreenText") or "").strip().upper()
            _has_specific_player = bool(_sc_tag_up) and not any(
                g in _sc_tag_up for g in ("CRICKET", "MYSTERY", "UNKNOWN", "POLL", "VOTE", "ZERONOISE", "DEBATE", "FANS", "ARCHIVE", "RECORD", "TEAM ", "INDIA", "AUSTRALIA", "ENGLAND", "PAKISTAN", "MATCH", "DRAW", "FINAL")
            ) and (" VS " not in f" {_sc_tag_up} ") and (" YA " not in f" {_sc_tag_up} ")
            _is_countdown_bio = bool(re.search(r"\b(?:NO\.?\s*[1-4]|#[1-4]|NUMBER\s+[1-4])\b", _sc_title_up))
            # NEVER swap a DIFFERENT cricketer's face onto a single-player bio/countdown scene (e.g. Bumrah on T. Natarajan)!
            if not cached and verified_photos and sc.get("visualType") in _PHOTO_REQUIRED_TYPES and not _has_specific_player and not _is_countdown_bio:
                # Pick first verified photo that has NOT exceeded the strict max-2x reuse limit
                for offset in range(len(verified_photos)):
                    fb_idx = (s_idx + offset) % len(verified_photos)
                    cand = verified_photos[fb_idx]
                    if _can_use_media(cand):
                        cached = cand
                        if fb_idx < len(verified_photo_labels) and verified_photo_labels[fb_idx] and not _sc_tag_up:
                            sc["playerNameTag"] = verified_photo_labels[fb_idx]
                        break
            if cached and cached.exists() and (_can_use_media(cached) or _has_specific_player):
                _register_media_use(cached)
                sc["bgDataUri"] = _to_data_uri(cached)
                if not sc["cutoutDataUri"] and sc.get("visualType") in ("dramatic_cutout",):
                    cut_fb = make_clean_cutout(cached, work_dir / f"s{sc['sceneNumber']}_fb_cut.png")
                    if cut_fb:
                        sc["cutoutDataUri"] = _to_data_uri(cut_fb)
        if sc["compareLeft"] or sc["compareRight"]:
            def _fetch_side_photo(side_name: str, tag: str) -> Optional[Path]:
                clean_s = (side_name or "").strip()
                _ABSTRACT_SIDE_WORDS = (
                    "PURSE", "SHORTCUT", "GRIND", "TEMPERAMENT", "STRATEGY", "CORE", "PACE",
                    "CAPTAIN", "MATCHES", "CONVERSION", "EXPERIENCE", "FITNESS", "FORM",
                    "PHASE", "TRANSITION", "YOUNG", "VETERAN", "LOYALTY", "FUTURE",
                    "LEGACY", "ERA", "IMPACT", "CONSISTENCY", "STRIKE", "AVERAGE",
                    "RUNS", "WICKET", "TROPH", "TITLE", "OPTION", "SIDE", "NEW ",
                    "ANCHOR", "FINISHER", "PICK", "FACT", "STAT", "RECORD", "FLOP", "LEGEND",
                    "TACTIC", "HANDLING", "BATTING", "BOWLING", "LEADERSHIP", "X-FACTOR",
                    "ORDER", "DEATH", "MIDDLE", "OVER", "STYLE", "ARMY", "SUPPORT", "BOTH", "POWER",
                )
                if not clean_s or len(clean_s) < 3 or any(w in clean_s.upper() for w in _ABSTRACT_SIDE_WORDS):
                    return None
                cached_p = _find_cached_photo(clean_s, player_photo_cache)
                if cached_p and cached_p.exists():
                    return cached_p
                if time.time() > scout_deadline_ts:
                    return None
                side_story = ClassifiedStory(
                    category=StoryCategory.STAT_RECORD,
                    badge_label="REEL",
                    context_eyebrow="ZERO NOISE REEL",
                    raw_headline=pkg.topic,
                    summary_fact=sc["narration"][:160],
                    source_domain="Zero Noise Desk",
                    player_name=clean_s,
                    jersey_context="cricket match action jersey",
                    action_photo_type=ActionPhotoType.MATCH_ACTION,
                )
                fetched = download_verified_photo(
                    side_story,
                    work_dir / f"s{sc['sceneNumber']}_{tag}",
                    strict_cricket_only=True,
                    verify_vision=True,
                    exclude_urls=used_photo_urls,
                    prefer_action_sources=True,
                ) or download_verified_photo(
                    side_story,
                    work_dir / f"s{sc['sceneNumber']}_{tag}",
                    strict_cricket_only=False,
                    verify_vision=True,
                    exclude_urls=used_photo_urls,
                    prefer_action_sources=True,
                )
                if fetched and fetched.exists():
                    fhash = hashlib.md5(fetched.read_bytes()).hexdigest()
                    if fhash not in used_photo_hashes:
                        used_photo_hashes.add(fhash)
                        verified_photos.append(fetched)
                        verified_photo_labels.append(clean_s.upper()[:22])
                    pk2 = _norm_player_key(clean_s)
                    if pk2:
                        player_photo_cache.setdefault(pk2, fetched)
                    return fetched
                return None

            lp = _fetch_side_photo(sc["compareLeft"], "left")
            rp = _fetch_side_photo(sc["compareRight"], "right")
            if lp:
                sc["leftPhotoDataUri"] = _to_data_uri(lp)
            if rp and (not lp or rp.resolve() != lp.resolve()):
                sc["rightPhotoDataUri"] = _to_data_uri(rp)

    # Clip fallback (ONLY when no real image was found for a scene):
    # Images always run first. If a scene still has no image, fetch 1 real main-moment clip via clip_scout.py,
    # hard-trim it to strictly <= 4.5s (inside the 3-5s cap, muted), and extract a crisp keyframe still.
    # Pass 2.4 (v2.0 Viral Full-Bleed + Pop-Art Guarantee): Eliminate flat boxed polaroids floating on navy!
    # Promote boxed photo scenes with real verified photos (except locked quiz/final CTA) to edge-to-edge
    # `full_bleed_cinematic` and high-impact `pop_art_cutout` beats (@crictalk.viru / @cricketwithvk45 style).
    _BOXED_PHOTO_TYPES = {"photo_polaroid", "photo_frame", "editorial_letterbox", "stamp_polaroid"}
    for _fb_idx, _fb_sc in enumerate(remotion_scenes):
        _is_final_cta = (_fb_idx == len(remotion_scenes) - 1)
        if (
            not _is_final_cta
            and _fb_sc.get("bgDataUri")
            and not _fb_sc.get("revealLocked")
            and pkg.script_archetype != "three_hint_quiz"
            and _fb_sc.get("visualType") in _BOXED_PHOTO_TYPES
        ):
            # Use pop_art_cutout on punchy stat/hook beats (every 3rd promoted scene), full_bleed_cinematic otherwise
            if (_fb_idx > 0 and _fb_idx % 3 == 0) or (pkg.script_archetype in ("upcoming_records_countdown", "countdown_4_to_1") and _fb_idx % 2 == 1):
                _fb_sc["visualType"] = "pop_art_cutout"
            else:
                _fb_sc["visualType"] = "full_bleed_cinematic"

    # Pass 2.5 (v2.0 Viral Upgrade): Hydrate decoupled visualSubCuts & auto-enrich photo scenes (1.5-2.4s visual cuts under smooth VO!)
    _SUBCUT_PHOTO_TYPES = {
        "full_bleed_cinematic", "pop_art_cutout", "photo_polaroid", "photo_frame",
        "editorial_letterbox", "bw_color_flip", "three_stack_collage",
    }
    _extra_subcut_scouts = 0
    for s_idx, sc in enumerate(remotion_scenes):
        is_locked_sc = bool(sc.get("revealLocked")) or (
            pkg.script_archetype == "three_hint_quiz" and int(sc.get("sceneNumber", 99)) <= 3
        )
        if is_locked_sc:
            sc["visualSubCuts"] = []
            continue

        raw_cuts = sc.get("visualSubCuts") or []
        hydrated_cuts = []
        used_cut_uris = set()

        # A) Hydrate script-provided visual_sub_cuts (e.g., modern_stars_rewind 0.7s flashes or 3-stack proof)
        for c_idx, cut in enumerate(raw_cuts[:4]):
            if not isinstance(cut, dict):
                continue
            q_str = str(cut.get("query") or cut.get("player_query") or cut.get("label") or "").strip()
            cap_str = str(cut.get("caption") or cut.get("label") or "").strip()
            badge_str = str(cut.get("badge") or "").strip()
            w_val = float(cut.get("duration_weight") or cut.get("weight") or 1.0)
            p_found = _find_cached_photo(q_str, player_photo_cache) if q_str else None
            # Quick bounded on-demand scout for modern_stars_rewind / explicit sub-cut stars (max 3 total, respecting deadline)
            if not p_found and q_str and _extra_subcut_scouts < 3 and time.time() < scout_deadline_ts + 25.0:
                _extra_subcut_scouts += 1
                sub_story = ClassifiedStory(
                    category=StoryCategory.STAT_RECORD,
                    badge_label="REEL",
                    context_eyebrow=pkg.cover_eyebrow,
                    raw_headline=f"{q_str} {pkg.topic}"[:140],
                    summary_fact=sc.get("narration", pkg.topic)[:220],
                    source_domain="Zero Noise Desk",
                    player_name=q_str[:48],
                    jersey_context="cricket jersey match action",
                    action_photo_type=ActionPhotoType.MATCH_ACTION,
                )
                p_found = download_verified_photo(
                    sub_story,
                    work_dir / f"s{sc['sceneNumber']}_sub{c_idx}",
                    strict_cricket_only=True,
                    verify_vision=True,
                    exclude_urls=used_photo_urls,
                    prefer_action_sources=True,
                )
                if p_found and p_found.exists():
                    pk_sub = _norm_player_key(q_str)
                    if pk_sub:
                        player_photo_cache.setdefault(pk_sub, p_found)
                        player_photo_gallery.setdefault(pk_sub, []).append(p_found)
                    verified_photos.append(p_found)
                    verified_photo_labels.append(q_str.upper()[:22])

            uri_sub = _to_data_uri(p_found) if (p_found and p_found.exists()) else ""
            if uri_sub and uri_sub not in used_cut_uris:
                used_cut_uris.add(uri_sub)
                hydrated_cuts.append({
                    "photoDataUri": uri_sub,
                    "caption": cap_str[:38],
                    "badge": badge_str[:22],
                    "weight": max(0.35, min(3.0, w_val)),
                })

        # B) Auto-enrich long photo scenes (>= 3.8s) or three_stack_collage with 2-3 distinct verified photos
        vtype_sc = str(sc.get("visualType") or "")
        _dur_sc = float(sc.get("durationSec", 0))
        need_count = (
            3 if (vtype_sc == "three_stack_collage" or (vtype_sc in _SUBCUT_PHOTO_TYPES and _dur_sc >= 5.5))
            else (2 if (vtype_sc in _SUBCUT_PHOTO_TYPES and _dur_sc >= 3.0) else 0)
        )
        if len(hydrated_cuts) < need_count:
            cand_paths = []
            if sc.get("bgDataUri"):
                used_cut_uris.add(sc["bgDataUri"])
                if not hydrated_cuts:
                    hydrated_cuts.append({
                        "photoDataUri": sc["bgDataUri"],
                        "caption": str(sc.get("playerNameTag") or "").strip()[:32],
                        "badge": "",
                        "weight": 1.0,
                    })
            _pk_sc = _norm_player_key(sc.get("playerNameTag") or "")
            if _pk_sc and _pk_sc in player_photo_gallery:
                cand_paths.extend([gp for gp in player_photo_gallery[_pk_sc] if gp.exists()])
            # For team/collage/multi-player scenes without a locked single-player bio, pull from reel's verified gallery
            _tag_u = (sc.get("playerNameTag") or "").strip().upper()
            _is_team_or_collage = vtype_sc == "three_stack_collage" or not _tag_u or any(
                t in _tag_u for t in ("TEAM", "INDIA", "AUSTRALIA", "ENGLAND", "MI", "CSK", "RCB", "FACTORY", "SQUAD", "LEGENDS", "ARCHIVE")
            )
            if _is_team_or_collage:
                cand_paths.extend([vp for vp in verified_photos if vp.exists()])

            for cp in cand_paths:
                if len(hydrated_cuts) >= need_count:
                    break
                cu = _to_data_uri(cp)
                if cu and cu not in used_cut_uris:
                    used_cut_uris.add(cu)
                    hydrated_cuts.append({
                        "photoDataUri": cu,
                        "caption": "",
                        "badge": "",
                        "weight": 1.0,
                    })

        # Only attach visualSubCuts if we actually have >= 2 distinct photos to cut between
        sc["visualSubCuts"] = hydrated_cuts if len(hydrated_cuts) >= 2 else []

        # C) Ensure split_top_bottom always has 2 distinct action photos when available
        if vtype_sc == "split_top_bottom":
            if not sc.get("leftPhotoDataUri") and sc.get("bgDataUri"):
                sc["leftPhotoDataUri"] = sc["bgDataUri"]
            if not sc.get("rightPhotoDataUri"):
                _pk_sp = _norm_player_key(sc.get("playerNameTag") or "")
                _pool_sp = list(player_photo_gallery.get(_pk_sp, [])) + list(verified_photos)
                for _sp_p in _pool_sp:
                    if not _sp_p.exists():
                        continue
                    _sp_u = _to_data_uri(_sp_p)
                    if _sp_u and _sp_u != sc.get("leftPhotoDataUri"):
                        sc["rightPhotoDataUri"] = _sp_u
                        break

    # Pass 2.6 (v2.0 Anti-Repeat Guard): prevent back-to-back identical bgDataUri or 3x repeats when another verified photo exists
    _uri_usage: Dict[str, int] = {}
    for _di, _dsc in enumerate(remotion_scenes):
        _u = _dsc.get("bgDataUri") or ""
        if not _u or _dsc.get("revealLocked"):
            continue
        _prev_u = remotion_scenes[_di - 1].get("bgDataUri", "") if _di > 0 else ""
        _count_u = _uri_usage.get(_u, 0)
        if (_prev_u and _u == _prev_u) or _count_u >= 2:
            _pk_d = _norm_player_key(_dsc.get("playerNameTag") or "")
            _tag_d_up = (_dsc.get("playerNameTag") or "").strip().upper()
            _is_named_player = bool(_tag_d_up) and not any(
                g in _tag_d_up for g in ("CRICKET", "MYSTERY", "UNKNOWN", "POLL", "VOTE", "ZERONOISE", "DEBATE", "FANS", "ARCHIVE", "RECORD", "TEAM ", "INDIA", "AUSTRALIA", "ENGLAND", "PAKISTAN", "MATCH", "DRAW", "FINAL")
            )
            # STRICT v2.0 IDENTITY LOCK: for any named cricketer, ONLY rotate within THAT player's own verified photos!
            _pool_d = [p for p in player_photo_gallery.get(_pk_d, []) if p.exists()]
            if not _is_named_player:
                _pool_d += [p for p in verified_photos if p.exists() and p not in _pool_d]
            for _cand_d in _pool_d:
                _cu = _to_data_uri(_cand_d)
                if _cu and _cu != _prev_u and _uri_usage.get(_cu, 0) < 2:
                    _dsc["bgDataUri"] = _cu
                    _u = _cu
                    break
        _uri_usage[_u] = _uri_usage.get(_u, 0) + 1

    print(f"[REEL] Second-pass photo gallery complete ({len(verified_photos)} unique verified photos).", flush=True)
    if os.environ.get("ZNC_ENABLE_REEL_YT_CLIPS", "1").strip() != "0" and time.time() < scout_deadline_ts + 40.0:
        try:
            clip_deadline_ts = time.time() + 45.0
            def _trim_clip_max_5s(src_clip: Path, out_clip: Path, out_still: Path, max_sec: float = 4.5) -> bool:
                dur = 0.0
                try:
                    pr = subprocess.run(
                        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(src_clip)],
                        capture_output=True, text=True, timeout=10,
                    )
                    if pr.returncode == 0:
                        dur = float((pr.stdout or "0").strip() or 0)
                except Exception:
                    dur = 0.0
                # Skip tiny intro slate if clip is longer than 7s so we capture the main moment
                start_sec = 1.5 if dur > 7.5 else (0.5 if dur > 5.5 else 0.0)
                clip_len = min(max_sec, max(3.0, dur - start_sec)) if dur > 0 else max_sec
                tr = subprocess.run(
                    [
                        "ffmpeg", "-y", "-ss", f"{start_sec:.2f}", "-i", str(src_clip),
                        "-t", f"{clip_len:.2f}", "-an",
                        "-c:v", "libx264", "-preset", "veryfast", "-crf", "24",
                        str(out_clip),
                    ],
                    capture_output=True, timeout=45,
                )
                if tr.returncode != 0 or not out_clip.exists():
                    return False
                still_at = max(0.2, clip_len * 0.45)
                subprocess.run(
                    ["ffmpeg", "-y", "-ss", f"{still_at:.2f}", "-i", str(out_clip), "-vframes", "1", "-q:v", "2", str(out_still)],
                    capture_output=True, timeout=15,
                )
                return out_clip.exists()

            MAX_REEL_CLIPS = 3
            clips_used = 0
            for sc_obj, sc_dict in zip(pkg.scenes, remotion_scenes):
                if clips_used >= MAX_REEL_CLIPS or time.time() > clip_deadline_ts:
                    break  # Strict v2.0 rule: max 3 distinct short (3-5s) clips per Reel
                if sc_dict.get("bgDataUri") or sc_obj.reveal_locked or (pkg.script_archetype == "three_hint_quiz" and sc_obj.scene_number <= 3):
                    continue  # Image already found or locked quiz hint (never spoil!)
                _motion_blob = f"{sc_obj.on_screen_text} {sc_obj.narration} {sc_obj.player_query}".lower()
                _needs_motion = any(
                    mk in _motion_blob
                    for mk in ("yorker", "runout", "run out", "catch", "stumped", "hat-trick", "bowling action", "cover drive", "helicopter shot", "last ball", "super over")
                )
                if not _needs_motion:
                    continue  # Explainer/comeback scenes stay 100% image + motion-graphic first
                q_base = (sc_obj.player_query or sc_obj.player_name_tag or "").strip()
                j_ctx = (sc_obj.jersey_context or "").strip()
                if not q_base or q_base.upper() in ("ZERONOISECRICKET", "@ZERONOISECRICKET", "VOTE", "POLL"):
                    continue
                from departments.hype_studio.clip_scout import download_verified_clip
                clip_dir = work_dir / f"s{sc_obj.scene_number}_clip"
                tier_qs = [f"{q_base} {j_ctx}".strip(), f"{q_base} main moment cricket highlight", f"{q_base} cricket"]
                raw_clip = download_verified_clip(
                    [q for q in tier_qs if q],
                    sc_obj.player_name_tag or q_base,
                    "evergreen",
                    clip_dir,
                )
                if raw_clip and raw_clip.exists() and _can_use_media(raw_clip):
                    trimmed = clip_dir / f"s{sc_obj.scene_number}_moment_max5s.mp4"
                    still = clip_dir / f"s{sc_obj.scene_number}_moment_frame.jpg"
                    if _trim_clip_max_5s(raw_clip, trimmed, still, max_sec=4.5):
                        _register_media_use(raw_clip)
                        sc_dict["clipPath"] = str(trimmed)
                        if still.exists():
                            sc_dict["bgDataUri"] = _to_data_uri(still)
                        clips_used += 1
        except Exception:
            pass

    # Write Remotion input props JSON
    fps = 30
    # v2.0 Context-Aware 120-Preset Motion Graphics Analyzer & Selector
    try:
        assign_motion_graphics_for_reel(remotion_scenes, script_archetype=pkg.script_archetype)
        summary_mg = ", ".join(
            f"S{sc.get('sceneNumber')}:{sc.get('motionGraphic', {}).get('presetId', '-')}"
            f"({sc.get('motionGraphic', {}).get('category', '-')})"
            for sc in remotion_scenes
        )
        print(f"[REEL] 120-Preset Motion Graphics selected: {summary_mg}", flush=True)
    except Exception as mg_exc:
        print(f"[REEL] Motion graphics analyzer fallback ({type(mg_exc).__name__}): {mg_exc}", flush=True)

    total_frames = max(90, int(round(sum(s["durationSec"] for s in remotion_scenes) * fps)))
    props = {
        "eyebrow": pkg.cover_eyebrow,
        "themeAccent": pkg.theme_accent,
        "reelMode": pkg.mode,
        "visualTemplate": pkg.visual_template,
        "captionStyle": pkg.caption_style,
        "scriptArchetype": pkg.script_archetype,
        "chapterTabs": pkg.chapter_tabs[:3],
        "motionSeed": pkg.motion_seed,
        "templateBlueprint": pkg.template_blueprint or {},
        "seoKeywords": pkg.seo_keywords[:4],
        "pollCta": pkg.poll_cta,
        "seriesBadge": getattr(pkg, "series_badge", ""),
        "endingStyle": getattr(pkg, "ending_style", "named_poll"),
        "totalFrames": total_frames,
        "fps": fps,
        "scenes": remotion_scenes,
    }
    props_path = work_dir / "remotion_props.json"
    props_path.write_text(json.dumps(props), encoding="utf-8")

    silent_mp4 = work_dir / "reel_video_silent.mp4"
    final_mp4 = work_dir / "reel_final.mp4"

    print(f"[REEL] Starting Remotion render ({len(remotion_scenes)} scenes, {total_frames} frames @ {fps}fps)...", flush=True)
    subprocess.run(
        [
            "npx", "remotion", "render", "src/index.ts", "ZeroNoiseReel",
            str(silent_mp4.resolve()),
            f"--props={props_path.resolve()}",
            "--codec=h264",
            "--pixel-format=yuv420p",
            "--concurrency=2",
        ],
        cwd=str(REMOTION_DIR),
        check=True,
        timeout=360,
    )

    print("[REEL] Remotion render complete — muxing mastered audio via FFmpeg...", flush=True)
    subprocess.run(
        [
            "ffmpeg", "-y",
            "-i", str(silent_mp4),
            "-i", str(vo_mp3),
            "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest",
            str(final_mp4),
        ],
        check=True,
        capture_output=True,
    )

    # Strict cricket-only fallback for cover if Scene 1 had no photo
    if hero_bg is None and pkg.seo_keywords:
        for kw in pkg.seo_keywords[:3]:
            fb_story = ClassifiedStory(
                category=StoryCategory.STAT_RECORD,
                badge_label="REEL",
                context_eyebrow="ZERO NOISE REEL",
                raw_headline=pkg.topic,
                summary_fact=pkg.topic,
                source_domain="Zero Noise Desk",
                player_name=kw,
                jersey_context="cricket jersey match action",
                action_photo_type=ActionPhotoType.MATCH_ACTION,
            )
            hero_bg = download_verified_photo(fb_story, work_dir / "hero_fb", strict_cricket_only=True, verify_vision=True)
            if hero_bg:
                verified_photos.insert(0, hero_bg)
                verified_photo_labels.insert(0, kw.upper()[:22])
                hero_cutout = make_clean_cutout(hero_bg, work_dir / "hero_fb_cut.png")
                break

    # Always generate clean player-only cutouts (up to 2 distinct players) for crisp white-bordered covers
    extra_cutouts: List[Path] = []
    for c_idx, vp in enumerate(verified_photos[:2]):
        cp = make_clean_cutout(vp, work_dir / f"cover_cut_{c_idx}.png")
        if cp and cp.exists():
            extra_cutouts.append(cp)
    if hero_cutout is None and extra_cutouts:
        hero_cutout = extra_cutouts[0]

    print(f"[REEL] Rendering cover PNG ({pkg.cover_template}) with {len(extra_cutouts)} player cutouts...", flush=True)
    cover_png = render_reel_cover_png(
        pkg,
        work_dir / "reel_cover.png",
        bg_photo=hero_bg,
        cutout_photo=hero_cutout,
        extra_photos=verified_photos[:3],
        photo_labels=verified_photo_labels[:3],
        extra_cutouts=extra_cutouts,
    )
    print(f"[REEL] Cover rendered -> {cover_png.name}", flush=True)
    return final_mp4, cover_png, pkg
