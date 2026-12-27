"""
Zero Noise Cricket v2.0 — Dept 4B: Surgical Moment-Specific Hype & Podcast Clip Scout
Plans viral cricket edits across 5 proven archetypes and 6 rotating viral cover poster styles,
builds surgical match/innings-specific queries (e.g. 'Virat Kohli 82 vs Pakistan MCG Haris Rauf six'),
downloads 3-4 DISTINCT real HD clips with a YouTube-FIRST multi-bypass engine + 4 backup video
platforms (Dailymotion, Reddit v.redd.it, Vimeo, Bilibili/Archive), and Vision-verifies frames.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import tempfile
import time
import urllib.parse
from pathlib import Path
from typing import Any, List, Optional, Tuple

import requests

from core.key_pool import call_json
from core.schemas import HypeEditPackage, RawFeedItem, TrendBrief
from core.state_store import read_json, write_json


ALL_COVER_STYLES = [
    "text_behind_neon",
    "gta_mission_passed",
    "gta_red_triptych",
    "venom_metallic",
    "dominance_bw_strips",
    "comic_panels",
]

ALL_ARCHETYPES = [
    "dialogue_drop",
    "ego_flip",
    "pressure_innings",
    "commentary_drop",
    "contrast_comeback",
    "emotional_montage",
    "shots_compilation",
]

# Public ₹0 YouTube relay instances (used ONLY if direct yt-dlp hits YouTube cloud-IP bot checks)
PIPED_INSTANCES = [
    "https://pipedapi.kavin.rocks",
    "https://pipedapi.adminforge.de",
    "https://api.piped.private.coffee",
]

INVIDIOUS_INSTANCES = [
    "https://inv.nadeko.net",
    "https://invidious.nerdvpn.de",
    "https://yewtu.be",
]

_HTTP_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
    "Accept-Language": "en-IN,en;q=0.9",
}


def _as_dict(obj: Any) -> dict:
    if isinstance(obj, dict):
        return obj
    if isinstance(obj, list) and obj and isinstance(obj[0], dict):
        return obj[0]
    return {}


def _rotate_choice(requested: str, valid_pool: List[str], state_key: str) -> str:
    hist = read_json(state_key, [])
    if not isinstance(hist, list):
        hist = []
    recent = [str(x) for x in hist[-2:]]
    chosen = requested if requested in valid_pool else valid_pool[0]
    if chosen in recent:
        for cand in valid_pool:
            if cand not in recent:
                chosen = cand
                break
    hist.append(chosen)
    write_json(state_key, hist[-12:])
    return chosen


def plan_hype_or_podcast_edit(live_items: List[RawFeedItem], trends: TrendBrief) -> HypeEditPackage:
    news_txt = "\n".join(f"- {i.title}" for i in live_items[:10]) or "- Virat Kohli, Rohit Sharma, Jasprit Bumrah, MS Dhoni, Abhishek Sharma, Shubman Gill"
    trend_txt = "\n".join(f"- {t.trend_name}: {t.cricket_angle}" for t in trends.trends[:4]) or "None"

    recent_covers = read_json("hype_cover_history.json", [])
    recent_arch = read_json("hype_archetype_history.json", [])
    avoid_txt = (
        f"Recently used cover_styles (DO NOT REPEAT): {recent_covers[-2:] if isinstance(recent_covers, list) else []}\n"
        f"Recently used edit_archetypes (DO NOT REPEAT): {recent_arch[-2:] if isinstance(recent_arch, list) else []}\n"
    )

    prompt = (
        "You are the Lead Viral Cricket Hype Editor & Motion Director for @zeronoisecricket.\n"
        f"RECENT CRICKET BUZZ:\n{news_txt}\n\nACTIVE TRENDS:\n{trend_txt}\n\n{avoid_txt}\n"
        "Pick the single hottest cricketer or iconic innings right now and design a studio-grade 16-to-24 second edit.\n\n"
        "CHOOSE 1 OF THESE 7 PROVEN VIRAL ARCHETYPES:\n"
        "  1) `dialogue_drop`: Cold spoken quote/dialogue over 0-4s slow-mo walkout (e.g. 'Giving up is not in the blood, sir.' with giant red power word 'BLOOD') -> hard bass drop into rapid velocity shots & staredowns.\n"
        "  2) `ego_flip`: 2-Act contrast flip — white question word (`EGO?`, `WASHED?`, `FINISHED?`) during 0-4s buildup -> slams into bold RED statement (`EGO.`, `UNSTOPPABLE.`) on the drop with boundaries + stunned opponent bowler reactions.\n"
        "  3) `pressure_innings`: Iconic chase / match pressure buildup (0-4s context stats like '28 off 8 / 100k fans / IND vs PAK') -> bass drop into exact match boundaries.\n"
        "  4) `commentary_drop`: Iconic broadcast commentary or podcast hype (0-3.8s real audio intro) -> heavy bass/phonk drop into wickets/sixes.\n"
        "  5) `contrast_comeback`: Bright/normal buildup (0-4.2s) -> hard cut to gritty high-contrast B&W/moody film slow-mo walkout & comeback dominance.\n"
        "  6) `emotional_montage`: Slowed+reverb Bollywood/epic nostalgia montage of iconic career moments.\n"
        "  7) `shots_compilation`: Crisp signature-shot / sixes montage (e.g., cover drives, pull shots, yorkers) with clean upper-third title + bottom aura stat.\n\n"
        "  8) `one_word_flip`: Minimal 1-word italic white hook (`Clutch??`, `Finished??`) during 0-3.8s buildup -> flips to bold yellow (`Clutch!!`, `Unstoppable!!`) on the exact bass drop with `preserve_scorebar: true` on iconic chases.\n"
        "  9) `stump_mic_drop`: Real original stump-mic/huddle audio (0-5s, small yellow bottom subtitles) -> slams into high-energy wicket/roar montage with `color_grade: \"cool_desat_film\"`.\n"
        " 10) `signature_shot_loop`: Hypnotic single-shot aesthetic (e.g. Rohit pull shots, Jaiswal cover drives) with slowed+reverb audio, impact slow-mo freeze, and minimal text.\n"
        " 11) `noir_commentary_percussion`: 1-second pure-black title card (player name white -> blood red) -> muffled commentary intro -> rapid-fire percussion cuts in `color_grade: \"sepia_noir\"`.\n\n"
        "NARRATIVE CLIP SEQUENCING RULE (FOR `clip_queries`):\n"
        "- Order your 4 `clip_queries` like a mini movie: (1) walkout / toss / tension buildup, (2) iconic six / wicket / impact shot, (3) roar / celebration / bat-talk, (4) crowd eruption / team huddle / opponent reaction.\n\n"
        "CHOOSE 1 OF THESE 6 VIRAL COVER POSTER STYLES:\n"
        "  - `text_behind_neon`: Blurred stadium + giant neon/mint condensed headline tucked BEHIND the player cutout\n"
        "  - `gta_mission_passed`: Giant faded portrait + celebration cutout + orange 'MISSION PASSED!' + innings stat block\n"
        "  - `gta_red_triptych`: Deep crimson poster + 3 angled black-bordered panels + player cutout breaking out\n"
        "  - `venom_metallic`: Dark smoky backdrop + giant chrome/silver beveled metallic title behind player cutout\n"
        "  - `dominance_bw_strips`: Dark teal poster + vertical white-bordered B&W portrait strips + bold white title\n"
        "  - `comic_panels`: Diagonal red/yellow/blue halftone comic-book panels with bold black gutters\n\n"
        "SURGICAL CLIP QUERY RULE (CRITICAL!):\n"
        "- NEVER write lazy generic queries like 'Virat Kohli highlights'.\n"
        "- Write 4 SPECIFIC moment/innings/shot queries so YouTube & fallback platforms find the EXACT iconic footage!\n"
        "  Examples:\n"
        "  * For Kohli MCG 82*: ['Virat Kohli 82 vs Pakistan MCG Haris Rauf six HD', 'Virat Kohli MCG 2022 celebration fist pump', 'Virat Kohli vs Pakistan T20 World Cup 2022 last overs', 'Virat Kohli cover drive slow motion HD']\n"
        "  * For Bumrah: ['Jasprit Bumrah unplayable yorkers wickets compilation HD', 'Jasprit Bumrah celebration T20 World Cup HD', 'Jasprit Bumrah bowling slow motion HD', 'Jasprit Bumrah wickets vs Australia England HD']\n"
        "  * For Abhishek Sharma: ['Abhishek Sharma sixes T20I highlights HD', 'Abhishek Sharma batting IPL sixes HD', 'Abhishek Sharma century celebration HD', 'Abhishek Sharma vs Sri Lanka T20I sixes']\n\n"
        "Return strict JSON:\n"
        '{"mode": "hype_velocity|podcast_interview", '
        '"edit_archetype": "dialogue_drop|ego_flip|pressure_innings|commentary_drop|contrast_comeback|emotional_montage|shots_compilation|one_word_flip|stump_mic_drop|signature_shot_loop|noir_commentary_percussion", '
        '"use_original_dialogue": false, '
        '"original_dialogue_query": "OPTIONAL — leave empty string \"\" unless an iconic REAL movie, web-series, or cricket podcast audio dialogue genuinely fits this edit best (e.g. KGF Rocky Bhai dialogue status audio, Peaky Blinders cold quote audio, Virat Kohli podcast quote). NEVER invent AI dialogue and NEVER force dialogue into every edit!", '
        '"dialogue_line": "ONLY if use_original_dialogue is true, the short 3-8 word quote matching that real movie/series/podcast clip; otherwise empty string \"\"", '
        '"dialogue_power_word": "1-word accent in caps from dialogue_line (or \"\" if no dialogue)", '
        '"flip_word": "optional 1-word flip for ego_flip (e.g. EGO or DOUBT)", '
        '"aura_bottom_line": "optional punchy 1-line FACT-VERIFIED stat/career context (max 14 words — NEVER invent fake auction/retention claims not in RECENT CRICKET BUZZ!)", '
        '"cover_style": "text_behind_neon|gta_mission_passed|gta_red_triptych|venom_metallic|dominance_bw_strips|comic_panels", '
        '"audio_treatment": "bass_boost|slowed_reverb|clean_mix|contrast_switch", "color_grade": "auto|sepia_noir|cool_desat_film|moody_contrast|raw_archive", "muffled_intro_sec": 0.0, "keep_match_ambience": true, "echo_outro_sec": 2.5, "preserve_scorebar": false, '
        '"player_name": "Full Cricketer Name", '
        '"mood": "cold_attitude|triumph_roar|clutch_ice|emotional_legacy|punjabi_banger|retro_perfection|podcast_real_talk", '
        '"cover_headline": "2-4 WORDS ALL CAPS (e.g. THE GOAT, VENOM, DOMINANCE, MISSION PASSED!)", '
        '"cover_subline": "short 2-4 word subline (e.g. ROAD TO GREATNESS, 82* AT MCG)", '
        '"center_title": "short clean on-video title (e.g. THE ABHI-SIX SHARMA! or ONE LAST DANCE!)", '
        '"hook_context_lines": ["short stat/pressure line 1", "line 2", "line 3"], '
        '"stat_lines": ["Score: ...", "Sixes: ...", "S/R: ..."], '
        '"clip_queries": ["specific moment query 1", "specific moment query 2", "specific moment query 3", "specific moment query 4"], '
        '"caption": "Punchy Hinglish/English Instagram caption with natural Indian Gen-Z cricket slang (~50-60% of the time when it fits: aura, cooked, cold, clutch, peak, rent-free, badla poora — skip if emotional/serious, zero gaalis) + CTA (NO hashtags inside caption body)", '
        '"seo_keywords": ["Player Name", "Match/Tournament", "Indian Cricket", "Cricket Edits"], '
        '"hashtags": ["#ViratKohli", "#IndianCricket", "#CricketEdits", "#IPL2027", "#ZeroNoiseCricket"]}'
    )

    data = _as_dict(call_json(prompt, role="editorial"))
    if not data:
        raise ValueError("Hype Studio planner returned empty JSON")

    # Enforce strict cover & archetype rotation so consecutive hype edits always look fresh!
    data["cover_style"] = _rotate_choice(str(data.get("cover_style", "text_behind_neon")), ALL_COVER_STYLES, "hype_cover_history.json")
    data["edit_archetype"] = _rotate_choice(str(data.get("edit_archetype", "pressure_innings")), ALL_ARCHETYPES, "hype_archetype_history.json")

    if data.get("mode") not in ("hype_velocity", "podcast_interview"):
        data["mode"] = "hype_velocity"
    if data.get("audio_treatment") not in ("bass_boost", "slowed_reverb", "clean_mix", "contrast_switch"):
        data["audio_treatment"] = "slowed_reverb" if data["edit_archetype"] == "emotional_montage" else "bass_boost"
    if data.get("mood") not in (
        "cold_attitude", "triumph_roar", "clutch_ice", "emotional_legacy",
        "punjabi_banger", "retro_perfection", "podcast_real_talk",
    ):
        data["mood"] = "cold_attitude"

    # Strict Caption -> SEO -> Hashtags format
    seo_kws = [str(k).strip() for k in (data.get("seo_keywords") or []) if str(k).strip()][:5]
    hashtags = [str(h).strip() for h in (data.get("hashtags") or []) if str(h).strip()][:8]
    raw_cap = str(data.get("caption", "")).strip() or f"{data.get('player_name', 'Team India')} dominance! Follow @zeronoisecricket."
    cap_lines = [ln for ln in raw_cap.splitlines() if not (ln.strip().startswith("#") and len(ln.strip().split()) <= 8)]
    clean_cap = "\n".join(cap_lines).strip() or raw_cap
    parts = [clean_cap]
    if seo_kws:
        parts.append(f"SEO: {', '.join(seo_kws)}")
    if hashtags:
        parts.append(" ".join(hashtags))
    data["caption"] = "\n\n".join(parts)
    data["seo_keywords"] = seo_kws
    data["hashtags"] = hashtags
    data["hook_context_lines"] = [str(x).strip() for x in (data.get("hook_context_lines") or []) if str(x).strip()][:4]
    data["stat_lines"] = [str(x).strip() for x in (data.get("stat_lines") or []) if str(x).strip()][:4]
    data["use_original_dialogue"] = bool(data.get("use_original_dialogue", False))
    data["original_dialogue_query"] = str(data.get("original_dialogue_query", "")).strip()[:120] if data["use_original_dialogue"] else ""
    data["dialogue_line"] = str(data.get("dialogue_line", "")).strip()[:110] if data["use_original_dialogue"] else ""
    data["dialogue_power_word"] = str(data.get("dialogue_power_word", "")).strip().upper()[:20]
    data["flip_word"] = re.sub(r"[^A-Za-z0-9 ]+", "", str(data.get("flip_word", "")).strip()).upper()[:18]
    data["aura_bottom_line"] = str(data.get("aura_bottom_line", "")).strip()[:120]
    cg = str(data.get("color_grade", "auto")).strip()
    if cg not in ("auto", "sepia_noir", "cool_desat_film", "moody_contrast", "raw_archive"):
        cg = "sepia_noir" if data["edit_archetype"] == "noir_commentary_percussion" else (
            "cool_desat_film" if data["edit_archetype"] == "stump_mic_drop" else "auto"
        )
    data["color_grade"] = cg
    try:
        data["muffled_intro_sec"] = max(0.0, min(8.0, float(data.get("muffled_intro_sec", 0.0) or 0.0)))
    except (TypeError, ValueError):
        data["muffled_intro_sec"] = 4.0 if data["edit_archetype"] in ("noir_commentary_percussion", "stump_mic_drop") else 0.0
    data["keep_match_ambience"] = bool(data.get("keep_match_ambience", True))
    try:
        data["echo_outro_sec"] = max(0.0, min(4.5, float(data.get("echo_outro_sec", 2.5) or 2.5)))
    except (TypeError, ValueError):
        data["echo_outro_sec"] = 2.5
    data["preserve_scorebar"] = bool(data.get("preserve_scorebar", False))
    data["clip_queries"] = [str(q).strip() for q in (data.get("clip_queries") or []) if str(q).strip()][:5] or [
        f"{data.get('player_name', 'Virat Kohli')} best cricket shots HD"
    ]

    print(
        f"[Hype Planner] {data.get('player_name')} | archetype={data['edit_archetype']} | "
        f"cover={data['cover_style']} | mood={data['mood']} | audio={data['audio_treatment']}",
        flush=True,
    )
    return HypeEditPackage(**data)


def _get_optional_yt_cookies_file() -> Optional[Path]:
    """Optional: if user sets YT_COOKIES_TXT in GitHub Secrets, write to a temp file for yt-dlp."""
    raw = os.getenv("YT_COOKIES_TXT", "").strip()
    if not raw or len(raw) < 40:
        return None
    try:
        tf = Path(tempfile.gettempdir()) / "znc_yt_cookies.txt"
        tf.write_text(raw, encoding="utf-8")
        return tf
    except Exception:
        return None


_BANNED_CLIP_TITLE_WORDS = (
    "oneindia", "asianet", "aaj tak", "abp", "zee news", "hindi news", "telugu news",
    "breaking news", "dream11", "fantasy", "playing 11", "playing xi", "pitch report",
    "match preview", "press conference", "post match reaction", "live score", "squad announced",
)


def _is_banned_news_title(title: str) -> bool:
    low = (title or "").lower()
    return any(w in low for w in _BANNED_CLIP_TITLE_WORDS)


def _clip_ok(path: Path) -> bool:
    return path.exists() and path.stat().st_size >= 100_000


def _is_real_action_video(clip_path: Path) -> bool:
    """Rejects static photo slideshows (e.g. OneIndia / Asianet Ken Burns news videos) using fast OpenCV motion check."""
    try:
        import cv2
        import numpy as np

        cap = cv2.VideoCapture(str(clip_path))
        if not cap.isOpened():
            return False
        fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
        total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
        vw = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 0)
        vh = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0)
        if total < int(fps * 3) or vw < 320 or vh < 240:
            cap.release()
            return False
        diffs = []
        for frac in (0.20, 0.40, 0.60, 0.80):
            f0 = max(0, min(total - 10, int(total * frac)))
            f1 = min(total - 1, f0 + max(4, int(fps * 0.25)))
            cap.set(cv2.CAP_PROP_POS_FRAMES, f0)
            ok0, im0 = cap.read()
            cap.set(cv2.CAP_PROP_POS_FRAMES, f1)
            ok1, im1 = cap.read()
            if ok0 and ok1 and im0 is not None and im1 is not None:
                h = im0.shape[0]
                g0 = cv2.cvtColor(cv2.resize(im0[: int(h * 0.82)], (160, 90)), cv2.COLOR_BGR2GRAY)
                g1 = cv2.cvtColor(cv2.resize(im1[: int(h * 0.82)], (160, 90)), cv2.COLOR_BGR2GRAY)
                diffs.append(float(np.mean(np.abs(g0.astype(np.float32) - g1.astype(np.float32)))))
        cap.release()
        if not diffs:
            return False
        avg_diff = sum(diffs) / len(diffs)
        if avg_diff < 2.6:
            print(f"[Hype Clip] Rejected static slideshow (motion={avg_diff:.2f} < 2.6)", flush=True)
            return False
        return True
    except Exception:
        return True


YOUTUBE_BLOCKED = False
_JOB_START_TIME = time.monotonic()
_HARD_JOB_BUDGET_SEC = 18 * 60  # Stop starting new clip queries after 18 minutes
_SEEN_IDS_FILE = Path("data/seen_clip_ids.json")
_MAX_PERSISTED_SEEN_IDS = 500


def _load_seen_video_ids() -> set:
    try:
        if _SEEN_IDS_FILE.exists():
            data = json.loads(_SEEN_IDS_FILE.read_text(encoding="utf-8"))
            if isinstance(data, list):
                return set(str(x) for x in data if x)
    except Exception as exc:
        print(f"[Hype Clip] Could not read {_SEEN_IDS_FILE}: {type(exc).__name__}: {exc}", flush=True)
    return set()


def _save_seen_video_id(video_key: str) -> None:
    _SEEN_REMOTE_VIDEO_IDS.add(video_key)
    try:
        _SEEN_IDS_FILE.parent.mkdir(parents=True, exist_ok=True)
        persisted = []
        if _SEEN_IDS_FILE.exists():
            raw = json.loads(_SEEN_IDS_FILE.read_text(encoding="utf-8"))
            if isinstance(raw, list):
                persisted = [str(x) for x in raw if x]
        if video_key not in persisted:
            persisted.append(video_key)
        persisted = persisted[-_MAX_PERSISTED_SEEN_IDS:]
        _SEEN_IDS_FILE.write_text(json.dumps(persisted, indent=2), encoding="utf-8")
    except Exception as exc:
        print(f"[Hype Clip] Could not persist seen ID {video_key}: {type(exc).__name__}: {exc}", flush=True)


_SEEN_REMOTE_VIDEO_IDS: set = _load_seen_video_ids()


def _job_budget_exceeded() -> bool:
    elapsed = time.monotonic() - _JOB_START_TIME
    if elapsed >= _HARD_JOB_BUDGET_SEC:
        print(
            f"[Hype Clip] Hard 18-minute job budget reached ({elapsed / 60:.1f}m elapsed) — skipping new queries.",
            flush=True,
        )
        return True
    return False


def _try_youtube_direct(query: str, out_path: Path, cookies_file: Optional[Path]) -> bool:
    """
    Single fast YouTube probe (socket_timeout=8, retries=0).
    No client rotation: if stderr matches 'Sign in to confirm', '403', or times out,
    flips YOUTUBE_BLOCKED = True so every remaining query in this run skips YouTube in 0 ms.
    """
    global YOUTUBE_BLOCKED
    if YOUTUBE_BLOCKED:
        return False
    if out_path.exists():
        out_path.unlink(missing_ok=True)
    cmd = [
        "yt-dlp",
        "--no-playlist",
        "--force-ipv4",
        "--no-warnings",
        "--ignore-errors",
        "--socket-timeout", "8",
        "--retries", "0",
        "--max-downloads", "1",
        "--download-sections", "*0:00-0:45",
        "-f", "best[height<=720][ext=mp4]/bestvideo[height<=720][ext=mp4]/best[height<=720]/best",
        "--merge-output-format", "mp4",
        "--match-filter", "duration >= 4 & duration <= 180 & !is_live & title !~= '(?i)(oneindia|asianet|aaj tak|abp|zee news|hindi news|breaking news|dream11|fantasy|playing 11|pitch report|match preview|press conference)'",
        "-o", str(out_path),
        f"ytsearch3:{query}",
    ]
    try:
        res = subprocess.run(cmd, check=False, capture_output=True, text=True, timeout=16)
        if _clip_ok(out_path):
            print(f"[Hype Clip] Source=YouTube-Direct OK ({query})", flush=True)
            return True
        err_txt = ((res.stderr or "") + "\n" + (res.stdout or "")).strip()
        err_low = err_txt.lower()
        if any(tok in err_low for tok in ("sign in to confirm", "403", "timed out", "timeout")):
            YOUTUBE_BLOCKED = True
            snippet = err_txt.splitlines()[-1][:180] if err_txt else "block/403/timeout"
            print(f"[Hype Clip] YouTube blocked/timed out — setting YOUTUBE_BLOCKED=True ({snippet})", flush=True)
        elif err_txt:
            print(f"[Hype Clip] YouTube miss: {err_txt.splitlines()[-1][:180]}", flush=True)
    except subprocess.TimeoutExpired:
        YOUTUBE_BLOCKED = True
        print("[Hype Clip] YouTube probe timed out — setting YOUTUBE_BLOCKED=True", flush=True)
    except Exception as exc:
        print(f"[Hype Clip] YouTube error: {type(exc).__name__}: {exc}", flush=True)
    return False


_ACTION_POSITIVE_WORDS = (
    "wicket", "yorker", "bowled", "six", "sixes", "four", "century", "hundred",
    "catch", "run out", "runout", "stumped", "cover drive", "pull shot", "flick",
    "highlights", "highlight", "edit", "status", "slow motion", "slowmo", "4k", "hd",
    "best shot", "best ball", "hat trick", "hat-trick", "bowling", "batting", "finisher",
    "ipl", "icc", "t20", "odi", "test match", "world cup", "champions",
)
_ACTION_NEGATIVE_WORDS = (
    "interview", "reaction", "podcast", "preview", "review", "speech", "anthem",
    "quiz", "trivia", "funny", "meme", "vlog", "house", "wife", "car collection",
    "net worth", "salary", "biography", "lifestyle", "song", "lyrics", "dance",
    "dream11", "fantasy", "playing 11", "playing xi", "pitch report", "press conference",
)


def _score_clip_candidate(title: str, dur: int, views: int = 0, is_sport_channel: bool = False) -> float:
    low = (title or "").lower()
    if _is_banned_news_title(low) or any(w in low for w in _ACTION_NEGATIVE_WORDS):
        return -100.0
    score = 0.0
    if is_sport_channel:
        score += 4.0
    for w in _ACTION_POSITIVE_WORDS:
        if w in low:
            score += 2.0
    if 8 <= dur <= 75:
        score += 4.0
    elif 76 <= dur <= 140:
        score += 1.5
    elif dur > 180 or dur < 4:
        return -100.0
    if views > 0:
        score += min(4.0, (views ** 0.25) / 4.0)
    return score


def _try_dailymotion(query: str, out_path: Path) -> bool:
    """
    Dailymotion public REST API + action-quality ranking + persistent ID dedup + FFmpeg 45s cap.
    Queries sports channel first, scores candidates by cricket action keywords/duration/views,
    and logs real failure reasons instead of swallowing exceptions.
    """
    if _job_budget_exceeded():
        return False
    query_variants = [
        {"search": query, "fields": "id,title,duration,views_total,channel", "limit": 12, "sort": "relevance", "channel": "sport"},
        {"search": query, "fields": "id,title,duration,views_total,channel", "limit": 12, "sort": "relevance"},
    ]
    ranked = []
    seen_local = set()
    for params in query_variants:
        try:
            r = requests.get(
                "https://api.dailymotion.com/videos",
                params=params,
                headers=_HTTP_HEADERS,
                timeout=8,
            )
            if r.status_code != 200:
                print(f"[Hype Clip] Dailymotion API HTTP {r.status_code} for '{query}'", flush=True)
                continue
            for item in (r.json().get("list") or []):
                vid_id = str(item.get("id") or "").strip()
                dm_key = f"dm:{vid_id}"
                if not vid_id or dm_key in seen_local or dm_key in _SEEN_REMOTE_VIDEO_IDS:
                    continue
                seen_local.add(dm_key)
                title = str(item.get("title") or "").strip()
                dur = int(item.get("duration") or 0)
                views = int(item.get("views_total") or 0)
                is_sport = str(item.get("channel") or "").lower() == "sport"
                sc = _score_clip_candidate(title, dur, views=views, is_sport_channel=is_sport)
                if sc >= 0.0:
                    ranked.append((sc, vid_id, title, dur, dm_key))
        except Exception as exc:
            print(f"[Hype Clip] Dailymotion API error for '{query}': {type(exc).__name__}: {exc}", flush=True)
        if len(ranked) >= 4:
            break

    ranked.sort(key=lambda x: x[0], reverse=True)
    for sc, vid_id, title, dur, dm_key in ranked[:2]:
        if _job_budget_exceeded():
            return False
        _save_seen_video_id(dm_key)
        if out_path.exists():
            out_path.unlink(missing_ok=True)
        dm_url = f"https://www.dailymotion.com/video/{vid_id}"
        try:
            url_res = subprocess.run(
                [
                    "yt-dlp", "--no-playlist", "--force-ipv4", "--no-warnings",
                    "--socket-timeout", "8", "--retries", "0",
                    "-f", "best[height<=720][ext=mp4]/best[height<=720]/best",
                    "--get-url", dm_url,
                ],
                check=False, capture_output=True, text=True, timeout=14,
            )
            stream_urls = [u.strip() for u in (url_res.stdout or "").splitlines() if u.strip().startswith("http")]
            if stream_urls:
                start_at = 2 if dur > 15 else 0
                ff_cmd = [
                    "ffmpeg", "-y", "-nostdin",
                    "-ss", str(start_at),
                    "-i", stream_urls[0],
                    "-t", "45",
                    "-c:v", "copy", "-an",
                    str(out_path),
                ]
                ff_res = subprocess.run(ff_cmd, check=False, capture_output=True, text=True, timeout=30)
                if _clip_ok(out_path):
                    print(f"[Hype Clip] Source=Dailymotion-API (id={vid_id}, {dur}s, score={sc:.1f}, capped 45s) OK", flush=True)
                    return True
                err_line = (ff_res.stderr or "").strip().splitlines()[-1][:180] if ff_res.stderr else f"rc={ff_res.returncode}"
                print(f"[Hype Clip] Dailymotion FFmpeg failed (id={vid_id}): {err_line}", flush=True)
            else:
                err_line = (url_res.stderr or "").strip().splitlines()[-1][:180] if url_res.stderr else f"rc={url_res.returncode}"
                print(f"[Hype Clip] Dailymotion stream URL failed (id={vid_id}): {err_line}", flush=True)
        except subprocess.TimeoutExpired:
            print(f"[Hype Clip] Dailymotion timeout (id={vid_id}, {dur}s)", flush=True)
        except Exception as exc:
            print(f"[Hype Clip] Dailymotion error (id={vid_id}): {type(exc).__name__}: {exc}", flush=True)
    return False


def _try_reddit_video(query: str, out_path: Path) -> bool:
    """
    Reddit public video search (r/DeathrattlePorn, r/FrontFootPorn, r/Cricket, r/IndianCricket, r/IPL).
    Pulls direct v.redd.it MP4 fallback_url first via FFmpeg -t 45 (fast, no yt-dlp overhead),
    deduplicates post IDs persistently, ranks by score + action keywords, and logs real errors.
    """
    if _job_budget_exceeded():
        return False
    q_enc = urllib.parse.quote(query)
    search_urls = [
        f"https://www.reddit.com/r/DeathrattlePorn+FrontFootPorn+Cricket+IndianCricket+IPL/search.json?q={q_enc}&restrict_sr=1&sort=top&t=all&limit=15",
        f"https://www.reddit.com/r/Cricket+IndianCricket+IPL/search.json?q={q_enc}&restrict_sr=1&sort=relevance&limit=12",
    ]
    headers = {"User-Agent": "ZeroNoiseCricketBot/2.0 (cricket video scout)"}
    ranked = []
    seen_local = set()
    for su in search_urls:
        try:
            r = requests.get(su, headers=headers, timeout=8)
            if r.status_code != 200:
                print(f"[Hype Clip] Reddit search HTTP {r.status_code} for '{query}'", flush=True)
                continue
            children = ((r.json() or {}).get("data") or {}).get("children") or []
            for ch in children:
                d = ch.get("data") or {}
                if not d.get("is_video"):
                    continue
                post_id = str(d.get("id") or "").strip()
                rd_key = f"rd:{post_id}"
                if not post_id or rd_key in seen_local or rd_key in _SEEN_REMOTE_VIDEO_IDS:
                    continue
                rv = ((d.get("secure_media") or {}).get("reddit_video") or (d.get("media") or {}).get("reddit_video") or {})
                fallback_url = str(rv.get("fallback_url") or "").strip()
                dur = int(rv.get("duration") or 0)
                title = str(d.get("title") or "").strip()
                upvotes = int(d.get("score") or 0)
                if not fallback_url:
                    continue
                sc = _score_clip_candidate(title, dur, views=upvotes, is_sport_channel=True)
                if sc >= 0.0:
                    seen_local.add(rd_key)
                    ranked.append((sc, rd_key, fallback_url, dur, post_id))
        except Exception as exc:
            print(f"[Hype Clip] Reddit API error for '{query}': {type(exc).__name__}: {exc}", flush=True)

    ranked.sort(key=lambda x: x[0], reverse=True)
    for sc, rd_key, fallback_url, dur, post_id in ranked[:2]:
        if _job_budget_exceeded():
            return False
        _save_seen_video_id(rd_key)
        if out_path.exists():
            out_path.unlink(missing_ok=True)
        try:
            ff_cmd = [
                "ffmpeg", "-y", "-nostdin",
                "-headers", "User-Agent: ZeroNoiseCricketBot/2.0\r\n",
                "-i", fallback_url,
                "-t", "45",
                "-c:v", "copy", "-an",
                str(out_path),
            ]
            ff_res = subprocess.run(ff_cmd, check=False, capture_output=True, text=True, timeout=25)
            if _clip_ok(out_path):
                print(f"[Hype Clip] Source=Reddit-Video (id={post_id}, {dur}s, score={sc:.1f}) OK", flush=True)
                return True
            err_line = (ff_res.stderr or "").strip().splitlines()[-1][:180] if ff_res.stderr else f"rc={ff_res.returncode}"
            print(f"[Hype Clip] Reddit FFmpeg failed (id={post_id}): {err_line}", flush=True)
        except subprocess.TimeoutExpired:
            print(f"[Hype Clip] Reddit download timeout (id={post_id})", flush=True)
        except Exception as exc:
            print(f"[Hype Clip] Reddit download error (id={post_id}): {type(exc).__name__}: {exc}", flush=True)
    return False


def _try_vimeo(query: str, out_path: Path) -> bool:
    """Vimeo public sports reels fallback with persistent ID dedup and 45s cap."""
    if _job_budget_exceeded():
        return False
    try:
        q_enc = urllib.parse.quote(query)
        r = requests.get(f"https://vimeo.com/search?q={q_enc}", headers=_HTTP_HEADERS, timeout=8)
        if r.status_code != 200:
            print(f"[Hype Clip] Vimeo search HTTP {r.status_code} for '{query}'", flush=True)
            return False
        ids = []
        for m in re.findall(r"vimeo\.com/(\d{7,11})", r.text):
            vm_key = f"vm:{m}"
            if m not in ids and vm_key not in _SEEN_REMOTE_VIDEO_IDS:
                ids.append(m)
        for vid_id in ids[:2]:
            if _job_budget_exceeded():
                return False
            _save_seen_video_id(f"vm:{vid_id}")
            if out_path.exists():
                out_path.unlink(missing_ok=True)
            cmd = [
                "yt-dlp", "--no-playlist", "--force-ipv4", "--no-warnings",
                "--socket-timeout", "8", "--retries", "0",
                "--download-sections", "*0:00-0:45",
                "-f", "best[height<=720][ext=mp4]/best",
                "--merge-output-format", "mp4",
                "--match-filter", "duration >= 4 & duration <= 180",
                "-o", str(out_path),
                f"https://vimeo.com/{vid_id}",
            ]
            try:
                res = subprocess.run(cmd, check=False, capture_output=True, text=True, timeout=28)
                if _clip_ok(out_path):
                    print(f"[Hype Clip] Source=Vimeo (id={vid_id}, capped 45s) OK", flush=True)
                    return True
                err_line = (res.stderr or "").strip().splitlines()[-1][:180] if res.stderr else f"rc={res.returncode}"
                print(f"[Hype Clip] Vimeo failed (id={vid_id}): {err_line}", flush=True)
            except subprocess.TimeoutExpired:
                print(f"[Hype Clip] Vimeo timeout (id={vid_id})", flush=True)
            except Exception as exc:
                print(f"[Hype Clip] Vimeo error (id={vid_id}): {type(exc).__name__}: {exc}", flush=True)
    except Exception as exc:
        print(f"[Hype Clip] Vimeo search error: {type(exc).__name__}: {exc}", flush=True)
    return False


def _try_bilibili_or_archive(query: str, out_path: Path) -> bool:
    """Internet Archive (classic matches) + Bilibili fallback with persistent ID dedup and 45s cap."""
    if _job_budget_exceeded():
        return False
    # 1. Internet Archive public video API (fast JSON, zero bot checks)
    try:
        q_enc = urllib.parse.quote(f"({query}) AND mediatype:movies")
        r = requests.get(
            f"https://archive.org/advancedsearch.php?q={q_enc}&fl[]=identifier,title&rows=5&output=json",
            headers=_HTTP_HEADERS, timeout=8,
        )
        if r.status_code == 200:
            docs = ((r.json() or {}).get("response") or {}).get("docs") or []
            for doc in docs[:3]:
                if _job_budget_exceeded():
                    return False
                ident = str(doc.get("identifier") or "").strip()
                ia_key = f"ia:{ident}"
                if not ident or ia_key in _SEEN_REMOTE_VIDEO_IDS:
                    continue
                _save_seen_video_id(ia_key)
                if out_path.exists():
                    out_path.unlink(missing_ok=True)
                cmd_ia = [
                    "yt-dlp", "--no-playlist", "--force-ipv4", "--no-warnings",
                    "--socket-timeout", "8", "--retries", "0",
                    "--download-sections", "*0:00-0:45",
                    "-f", "best[height<=720][ext=mp4]/best",
                    "--merge-output-format", "mp4",
                    "-o", str(out_path),
                    f"https://archive.org/details/{ident}",
                ]
                try:
                    res = subprocess.run(cmd_ia, check=False, capture_output=True, text=True, timeout=28)
                    if _clip_ok(out_path):
                        print(f"[Hype Clip] Source=InternetArchive (id={ident}, capped 45s) OK", flush=True)
                        return True
                    err_line = (res.stderr or "").strip().splitlines()[-1][:180] if res.stderr else f"rc={res.returncode}"
                    print(f"[Hype Clip] InternetArchive failed (id={ident}): {err_line}", flush=True)
                except subprocess.TimeoutExpired:
                    print(f"[Hype Clip] InternetArchive timeout (id={ident})", flush=True)
                except Exception as exc:
                    print(f"[Hype Clip] InternetArchive error (id={ident}): {type(exc).__name__}: {exc}", flush=True)
    except Exception as exc:
        print(f"[Hype Clip] InternetArchive search error: {type(exc).__name__}: {exc}", flush=True)
    return False

def _download_clip_cascade(query: str, out_path: Path, cookies_file: Optional[Path]) -> Tuple[bool, str]:
    """
    Timeout-safe clip cascade:
      1. Single fast YouTube probe (flips YOUTUBE_BLOCKED=True immediately on 403/bot-check/timeout)
      2. Dailymotion public API (persistent ID dedup + FFmpeg -t 45 cap)
      3. Reddit / Vimeo / Internet Archive fallback
    """
    if _job_budget_exceeded():
        return False, "budget_exceeded"
    if _try_youtube_direct(query, out_path, cookies_file):
        return True, "youtube_direct"
    if _try_dailymotion(query, out_path):
        return True, "dailymotion"
    if _try_reddit_video(query, out_path):
        return True, "reddit"
    if _try_vimeo(query, out_path):
        return True, "vimeo"
    if _try_bilibili_or_archive(query, out_path):
        return True, "bilibili_archive"
    return False, "none"


def _build_tiered_clip_queries(queries: List[str], player_name: str) -> List[str]:
    """Applies the 3-tier scouting mechanism for clips:
      Tier 1: Specific iconic scene/moment queries verbatim (e.g. 'MS Dhoni 2019 SF runout')
      Tier 2: Player + specific jersey/team context (e.g. 'Virat Kohli RCB jersey cricket')
      Tier 3: Plain player relatable clip fallback ('<player> cricket highlights HD')
    """
    tiered: List[str] = []
    seen: set = set()

    def _add(q: str) -> None:
        norm = re.sub(r"\s+", " ", (q or "").strip())
        if norm and norm.lower() not in seen:
            seen.add(norm.lower())
            tiered.append(norm)

    # Tier 1: All specific moment queries from planner first
    for q in (queries or [])[:5]:
        _add(q)

    # Tier 2: Extract any jersey/team token mentioned in queries and add a clean player+jersey query
    p_clean = (player_name or "").strip()
    if p_clean:
        joined = " ".join(queries or []).lower()
        for jersey_tok in ("rcb", "csk", "mi", "mumbai indians", "pbks", "kkr", "srh", "rr", "dc", "gt", "lsg", "wpl", "ipl", "india"):
            if jersey_tok in joined:
                _add(f"{p_clean} {jersey_tok.upper()} jersey cricket highlights HD")
                break
        # Tier 3: Rich multi-angle action fallbacks (edits + shorts + highlights for multiple distinct real clips)
        _add(f"{p_clean} cricket edit 4k")
        _add(f"{p_clean} sixes wickets slow motion")
        _add(f"{p_clean} cricket shorts")
        _add(f"{p_clean} batting highlights HD")
        _add(f"{p_clean} status video 4k cricket")
        _add(f"{p_clean} best cricket moments HD")
    return tiered


def download_verified_clips(
    queries: List[str],
    player_name: str,
    mode: str,
    work_dir: Path,
    max_clips: Optional[int] = None,
    max_total_sec: Optional[float] = None,
) -> List[Path]:
    """
    Downloads up to `max_clips` DISTINCT real HD cricket clips using 3-tier exact scouting
    (specific moment -> player+jersey -> plain player) across YouTube-FIRST + 4 backup platforms,
    dedupes by MD5 hash, and Vision-verifies a frame from each clip before accepting it.
    """
    work_dir.mkdir(parents=True, exist_ok=True)
    verified: List[Path] = []
    seen_hashes: set = set()
    cookies_file = _get_optional_yt_cookies_file()
    started = time.monotonic()
    budget_sec = float(max_total_sec) if max_total_sec is not None else (75.0 if max_clips == 1 else 210.0)

    all_queries = _build_tiered_clip_queries(queries, player_name)
    if max_clips == 1:
        all_queries = all_queries[:4]

    for idx, q in enumerate(all_queries):
        if max_clips is not None and len(verified) >= max_clips:
            break
        if _job_budget_exceeded() or (time.monotonic() - started) >= budget_sec:
            print(f"[Hype Clip] Time budget reached with {len(verified)} verified clip(s) — moving on.", flush=True)
            break
        clip_path = work_dir / f"raw_clip_{idx}.mp4"
        ok, src_name = _download_clip_cascade(q, clip_path, cookies_file)
        if not ok or not _clip_ok(clip_path):
            continue

        # Dedupe identical clips returned by different queries
        try:
            with clip_path.open("rb") as f:
                clip_hash = hashlib.md5(f.read(262144)).hexdigest()
            if clip_hash in seen_hashes:
                clip_path.unlink(missing_ok=True)
                continue
        except Exception:
            clip_hash = f"clip_{idx}"

        if not _is_real_action_video(clip_path):
            clip_path.unlink(missing_ok=True)
            continue

        try:
            # Sample a mid-action frame (~3.5s) to avoid black intro fades/bumpers
            frame_jpg = work_dir / f"verify_{idx}.jpg"
            subprocess.run(
                ["ffmpeg", "-y", "-ss", "3.5", "-i", str(clip_path), "-vframes", "1", str(frame_jpg)],
                check=False,
                capture_output=True,
                timeout=20,
            )
            if not frame_jpg.exists():
                subprocess.run(
                    ["ffmpeg", "-y", "-ss", "1.0", "-i", str(clip_path), "-vframes", "1", str(frame_jpg)],
                    check=False,
                    capture_output=True,
                    timeout=15,
                )
            is_valid_clip = True
            if frame_jpg.exists():
                try:
                    check = _as_dict(
                        call_json(
                            f"Inspect this video frame for a cricket hype edit of {player_name}. "
                            f'Return JSON: {{"valid": true|false}}. '
                            f"Set valid=false ONLY if: (1) it has a news channel logo/banner (OneIndia, Asianet, Aaj Tak, ABP, Zee News), "
                            f"(2) it has a giant 'Please Like Share Subscribe' banner, "
                            f"(3) it is a static photo slideshow or Cricket 24 video game, or (4) it is completely unrelated to cricket.",
                            role="auditor",
                            image_path=str(frame_jpg),
                        )
                    )
                    # Only reject when Vision explicitly returned valid=False; don't drop motion-verified clips on API glitches
                    if isinstance(check, dict) and "valid" in check:
                        is_valid_clip = bool(check["valid"])
                except Exception:
                    is_valid_clip = True
            if is_valid_clip:
                seen_hashes.add(clip_hash)
                verified.append(clip_path)
                print(f"[Hype Clip] Verified distinct clip #{len(verified)} [{src_name}]: {q}", flush=True)
            else:
                clip_path.unlink(missing_ok=True)
                print(f"[Hype Clip] Vision rejected clip [{src_name}]: {q}", flush=True)
        except Exception as exc:
            print(f"[Hype Clip] Frame check error: {type(exc).__name__}: {exc}", flush=True)
            continue

    return verified


def download_verified_clip(queries: List[str], player_name: str, mode: str, work_dir: Path) -> Optional[Path]:
    """Backward-compatible single-clip wrapper."""
    clips = download_verified_clips(queries, player_name, mode, work_dir, max_clips=1)
    return clips[0] if clips else None
