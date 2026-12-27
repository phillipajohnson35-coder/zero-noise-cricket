"""
Zero Noise Cricket v2.0 — Dept 4B: Surgical Moment-Specific Hype & Podcast Clip Scout
Plans viral cricket edits across 5 proven archetypes and 6 rotating viral cover poster styles,
builds surgical match/innings-specific queries (e.g. 'Virat Kohli 82 vs Pakistan MCG Haris Rauf six'),
downloads 3-4 DISTINCT real HD clips with a YouTube-FIRST multi-bypass engine + 4 backup video
platforms (Dailymotion, Reddit v.redd.it, Vimeo, Bilibili/Archive), and Vision-verifies frames.
"""

from __future__ import annotations

import hashlib
import os
import re
import subprocess
import tempfile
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
        '"edit_archetype": "dialogue_drop|ego_flip|pressure_innings|commentary_drop|contrast_comeback|emotional_montage|shots_compilation", '
        '"use_original_dialogue": false, '
        '"original_dialogue_query": "OPTIONAL — leave empty string \"\" unless an iconic REAL movie, web-series, or cricket podcast audio dialogue genuinely fits this edit best (e.g. KGF Rocky Bhai dialogue status audio, Peaky Blinders cold quote audio, Virat Kohli podcast quote). NEVER invent AI dialogue and NEVER force dialogue into every edit!", '
        '"dialogue_line": "ONLY if use_original_dialogue is true, the short 3-8 word quote matching that real movie/series/podcast clip; otherwise empty string \"\"", '
        '"dialogue_power_word": "1-word accent in caps from dialogue_line (or \"\" if no dialogue)", '
        '"flip_word": "optional 1-word flip for ego_flip (e.g. EGO or DOUBT)", '
        '"aura_bottom_line": "optional punchy 1-line FACT-VERIFIED stat/career context (max 14 words — NEVER invent fake auction/retention claims not in RECENT CRICKET BUZZ!)", '
        '"cover_style": "text_behind_neon|gta_mission_passed|gta_red_triptych|venom_metallic|dominance_bw_strips|comic_panels", '
        '"audio_treatment": "bass_boost|slowed_reverb|clean_mix|contrast_switch", '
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
        if total < int(fps * 3):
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


def _try_youtube_direct(query: str, out_path: Path, cookies_file: Optional[Path]) -> bool:
    """
    TIER 1A — YOUTUBE DIRECT (yt-dlp with IPv4 + rotating PO-token-free clients + --max-downloads 1).
    """
    client_sets = [
        "youtube:player_client=tv_embedded,android_vr",
        "youtube:player_client=ios,mweb",
        "youtube:player_client=android_vr",
    ]
    for client_arg in client_sets:
        if out_path.exists():
            out_path.unlink(missing_ok=True)
        cmd = [
            "yt-dlp",
            "--no-playlist",
            "--force-ipv4",
            "--geo-bypass",
            "--no-warnings",
            "--ignore-errors",
            "--max-downloads", "1",
            "--extractor-args", client_arg,
            "-f", "best[height<=720][ext=mp4]/bestvideo[height<=720][ext=mp4]/best[height<=720]/best",
            "--merge-output-format", "mp4",
            "--match-filter", "duration >= 4 & duration <= 240 & !is_live & title !~= '(?i)(oneindia|asianet|aaj tak|abp|zee news|hindi news|breaking news|dream11|fantasy|playing 11|pitch report|match preview|press conference)'",
            "-o", str(out_path),
        ]
        if cookies_file and cookies_file.exists():
            cmd.extend(["--cookies", str(cookies_file)])
        cmd.append(f"ytsearch8:{query}")
        try:
            subprocess.run(cmd, check=False, capture_output=True, timeout=45)
            if _clip_ok(out_path):
                print(f"[Hype Clip] Source=YouTube-Direct ({client_arg}) OK", flush=True)
                return True
        except Exception:
            continue
    return False


def _try_youtube_via_piped_or_invidious(query: str, out_path: Path) -> bool:
    """
    TIER 1B — YOUTUBE VIA PUBLIC PIPED / INVIDIOUS RELAY APIs (₹0, zero auth).
    Finds the real YouTube video ID and pulls its MP4 stream when GitHub Actions IP is soft-blocked by YouTube.
    """
    q_enc = urllib.parse.quote(query)

    # 1. Try Piped instances
    for base in PIPED_INSTANCES:
        try:
            r = requests.get(f"{base}/search?q={q_enc}&filter=videos", headers=_HTTP_HEADERS, timeout=8)
            if r.status_code != 200:
                continue
            items = (r.json() or {}).get("items") or []
            for it in items[:4]:
                dur = int(it.get("duration") or 0)
                if dur < 4 or dur > 300:
                    continue
                url_part = str(it.get("url") or "")
                m = re.search(r"v=([A-Za-z0-9_-]{11})", url_part)
                if not m:
                    continue
                vid_id = m.group(1)
                sr = requests.get(f"{base}/streams/{vid_id}", headers=_HTTP_HEADERS, timeout=8)
                if sr.status_code != 200:
                    continue
                sdata = sr.json() or {}
                vstreams = sdata.get("videoStreams") or []
                # Prefer muxed MP4 <= 1080p, or video-only MP4 (we replace audio with hype track anyway!)
                mp4s = [v for v in vstreams if "mp4" in str(v.get("mimeType", "")).lower() and v.get("url")]
                mp4s.sort(key=lambda v: (not bool(v.get("videoOnly")), int(v.get("height") or 0)), reverse=True)
                for vs in mp4s[:2]:
                    stream_url = str(vs["url"])
                    if out_path.exists():
                        out_path.unlink(missing_ok=True)
                    subprocess.run(
                        ["ffmpeg", "-y", "-i", stream_url, "-t", "35", "-c:v", "copy", "-an", str(out_path)],
                        check=True, capture_output=True, timeout=45,
                    )
                    if _clip_ok(out_path):
                        print(f"[Hype Clip] Source=YouTube-Piped ({base}, id={vid_id}) OK", flush=True)
                        return True
        except Exception:
            continue

    # 2. Try Invidious instances
    for base in INVIDIOUS_INSTANCES:
        try:
            r = requests.get(
                f"{base}/api/v1/search?q={q_enc}&type=video",
                headers=_HTTP_HEADERS, timeout=8,
            )
            if r.status_code != 200:
                continue
            items = r.json() or []
            if not isinstance(items, list):
                continue
            for it in items[:4]:
                dur = int(it.get("lengthSeconds") or 0)
                vid_id = str(it.get("videoId") or "")
                if not vid_id or dur < 4 or dur > 300:
                    continue
                vr = requests.get(f"{base}/api/v1/videos/{vid_id}", headers=_HTTP_HEADERS, timeout=8)
                if vr.status_code != 200:
                    continue
                vdata = vr.json() or {}
                fmts = (vdata.get("formatStreams") or []) + (vdata.get("adaptiveFormats") or [])
                mp4s = [f for f in fmts if "video/mp4" in str(f.get("type", "")).lower() and f.get("url")]
                for f_item in mp4s[:2]:
                    if out_path.exists():
                        out_path.unlink(missing_ok=True)
                    subprocess.run(
                        ["ffmpeg", "-y", "-i", str(f_item["url"]), "-t", "35", "-c:v", "copy", "-an", str(out_path)],
                        check=True, capture_output=True, timeout=45,
                    )
                    if _clip_ok(out_path):
                        print(f"[Hype Clip] Source=YouTube-Invidious ({base}, id={vid_id}) OK", flush=True)
                        return True
        except Exception:
            continue
    return False


def _try_dailymotion(query: str, out_path: Path) -> bool:
    """FALLBACK PLATFORM #1 — Dailymotion via public REST API + yt-dlp (massive IPL/ICC library, zero bot-checks)."""
    try:
        r = requests.get(
            "https://api.dailymotion.com/videos",
            params={"search": query, "fields": "id,title,duration", "limit": 8, "sort": "relevance"},
            headers=_HTTP_HEADERS,
            timeout=10,
        )
        if r.status_code != 200:
            return False
        items = r.json().get("list") or []
        for item in items:
            vid_id = str(item.get("id") or "").strip()
            title = str(item.get("title") or "").strip()
            dur = int(item.get("duration") or 0)
            if not vid_id or dur < 4 or dur > 360 or _is_banned_news_title(title):
                continue
            if out_path.exists():
                out_path.unlink(missing_ok=True)
            cmd = [
                "yt-dlp", "--no-playlist", "--force-ipv4", "--geo-bypass", "--no-warnings", "--ignore-errors", "--max-downloads", "1", "--no-warnings",
                "-f", "best[height<=720][ext=mp4]/best[height<=720]/best",
                "--merge-output-format", "mp4",
                "-o", str(out_path),
                f"https://www.dailymotion.com/video/{vid_id}",
            ]
            try:
                subprocess.run(cmd, check=False, capture_output=True, timeout=45)
                if _clip_ok(out_path):
                    print(f"[Hype Clip] Source=Dailymotion-API (id={vid_id}, {dur}s) OK", flush=True)
                    return True
            except Exception:
                continue
    except Exception:
        pass
    return False


def _try_reddit_video(query: str, out_path: Path) -> bool:
    """FALLBACK PLATFORM #2 — Reddit (r/Cricket, r/IndianCricket, r/IPL) — catches live match clips within minutes."""
    q_enc = urllib.parse.quote(query)
    search_urls = [
        f"https://www.reddit.com/r/Cricket+DeathrattlePorn+FrontFootPorn+IndianCricket+IPL+CricketShitpost/search.json?q={q_enc}&restrict_sr=1&sort=relevance&limit=10",
        f"https://www.reddit.com/search.json?q={q_enc}+cricket&sort=relevance&limit=8",
    ]
    headers = {"User-Agent": "ZeroNoiseCricketBot/2.0 (cricket video scout)"}
    for su in search_urls:
        try:
            r = requests.get(su, headers=headers, timeout=8)
            if r.status_code != 200:
                continue
            children = ((r.json() or {}).get("data") or {}).get("children") or []
            for ch in children:
                d = ch.get("data") or {}
                if not d.get("is_video"):
                    continue
                perma = str(d.get("permalink") or "")
                post_url = f"https://www.reddit.com{perma}" if perma else str(d.get("url") or "")
                if not post_url:
                    continue
                if out_path.exists():
                    out_path.unlink(missing_ok=True)
                cmd = [
                    "yt-dlp", "--no-playlist", "--force-ipv4",
                    "-f", "best[height<=1080][ext=mp4]/best",
                    "--merge-output-format", "mp4",
                    "-o", str(out_path),
                    post_url,
                ]
                try:
                    subprocess.run(cmd, check=True, capture_output=True, timeout=45)
                    if _clip_ok(out_path):
                        print(f"[Hype Clip] Source=Reddit-Video ({post_url[:60]}) OK", flush=True)
                        return True
                except Exception:
                    continue
        except Exception:
            continue
    return False


def _try_vimeo(query: str, out_path: Path) -> bool:
    """FALLBACK PLATFORM #3 — Vimeo (clean HD sports reels, zero bot wall)."""
    try:
        q_enc = urllib.parse.quote(query)
        r = requests.get(f"https://vimeo.com/search?q={q_enc}", headers=_HTTP_HEADERS, timeout=10)
        if r.status_code != 200:
            return False
        # Extract candidate Vimeo numeric video IDs from search HTML
        ids = []
        for m in re.findall(r'vimeo\.com/(\d{7,11})', r.text):
            if m not in ids:
                ids.append(m)
        for vid_id in ids[:4]:
            if out_path.exists():
                out_path.unlink(missing_ok=True)
            cmd = [
                "yt-dlp", "--no-playlist", "--force-ipv4",
                "-f", "best[height<=1080][ext=mp4]/best",
                "--merge-output-format", "mp4",
                "--match-filter", "duration >= 4 & duration <= 300",
                "-o", str(out_path),
                f"https://vimeo.com/{vid_id}",
            ]
            try:
                subprocess.run(cmd, check=True, capture_output=True, timeout=45)
                if _clip_ok(out_path):
                    print(f"[Hype Clip] Source=Vimeo ({vid_id}) OK", flush=True)
                    return True
            except Exception:
                continue
    except Exception:
        pass
    return False


def _try_bilibili_or_archive(query: str, out_path: Path) -> bool:
    """FALLBACK PLATFORM #4 — Bilibili (cricket edits & ICC clips) + Internet Archive (classic matches)."""
    # 4A. Bilibili via yt-dlp native search
    if out_path.exists():
        out_path.unlink(missing_ok=True)
    cmd = [
        "yt-dlp", "--no-playlist", "--force-ipv4",
        "-f", "best[height<=1080][ext=mp4]/best",
        "--merge-output-format", "mp4",
        "--match-filter", "duration >= 4 & duration <= 300",
        "-o", str(out_path),
        f"bilisearch2:{query}",
    ]
    try:
        subprocess.run(cmd, check=True, capture_output=True, timeout=50)
        if _clip_ok(out_path):
            print("[Hype Clip] Source=Bilibili OK", flush=True)
            return True
    except Exception:
        pass

    # 4B. Internet Archive public video API
    try:
        q_enc = urllib.parse.quote(f"({query}) AND mediatype:movies")
        r = requests.get(
            f"https://archive.org/advancedsearch.php?q={q_enc}&fl[]=identifier&rows=3&output=json",
            headers=_HTTP_HEADERS, timeout=8,
        )
        if r.status_code == 200:
            docs = ((r.json() or {}).get("response") or {}).get("docs") or []
            for doc in docs:
                ident = str(doc.get("identifier") or "").strip()
                if not ident:
                    continue
                if out_path.exists():
                    out_path.unlink(missing_ok=True)
                cmd_ia = [
                    "yt-dlp", "--no-playlist", "--force-ipv4",
                    "-f", "best[height<=1080][ext=mp4]/best",
                    "--merge-output-format", "mp4",
                    "-o", str(out_path),
                    f"https://archive.org/details/{ident}",
                ]
                try:
                    subprocess.run(cmd_ia, check=True, capture_output=True, timeout=45)
                    if _clip_ok(out_path):
                        print(f"[Hype Clip] Source=InternetArchive ({ident}) OK", flush=True)
                        return True
                except Exception:
                    continue
    except Exception:
        pass
    return False


def _download_clip_cascade(query: str, out_path: Path, cookies_file: Optional[Path]) -> Tuple[bool, str]:
    """
    Strict priority cascade:
      1. YouTube Direct (yt-dlp IPv4 + tv_embedded/android_vr/ios/mweb + optional cookies)
      2. YouTube Relay (Piped / Invidious public APIs -> direct YouTube MP4 stream)
      3. Fallback #1: Dailymotion
      4. Fallback #2: Reddit Video (r/Cricket, r/IndianCricket, r/IPL)
      5. Fallback #3: Vimeo
      6. Fallback #4: Bilibili / Internet Archive
    """
    if _try_youtube_direct(query, out_path, cookies_file):
        return True, "youtube_direct"
    if _try_youtube_via_piped_or_invidious(query, out_path):
        return True, "youtube_relay"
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

    all_queries = _build_tiered_clip_queries(queries, player_name)

    for idx, q in enumerate(all_queries):
        if max_clips is not None and len(verified) >= max_clips:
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
            # Verify a frame safely at ~2.0s via Vision (strictly rejects news slideshows, OneIndia/Asianet banners, video games!)
            frame_jpg = work_dir / f"verify_{idx}.jpg"
            subprocess.run(
                ["ffmpeg", "-y", "-ss", "2.0", "-i", str(clip_path), "-vframes", "1", str(frame_jpg)],
                check=True,
                capture_output=True,
                timeout=20,
            )
            if frame_jpg.exists():
                check = _as_dict(
                    call_json(
                        f"Inspect this video frame strictly for a cricket hype edit of {player_name}. "
                        f'Return JSON: {{"valid": true|false}}. '
                        f"Set valid=false IMMEDIATELY if: (1) it has ANY news channel logo/watermark (OneIndia, Asianet, Aaj Tak, ABP, Zee News), "
                        f"(2) it has a bottom 'Please Like Share Subscribe' ticker or news graphic banner, "
                        f"(3) it is a static photo slideshow or Cricket 24 video game, or (4) it is completely unrelated to cricket.",
                        role="auditor",
                        image_path=str(frame_jpg),
                    )
                )
                if check.get("valid", False):
                    seen_hashes.add(clip_hash)
                    verified.append(clip_path)
                    print(f"[Hype Clip] Verified distinct clip #{len(verified)} [{src_name}]: {q}", flush=True)
        except Exception:
            continue

    return verified


def download_verified_clip(queries: List[str], player_name: str, mode: str, work_dir: Path) -> Optional[Path]:
    """Backward-compatible single-clip wrapper."""
    clips = download_verified_clips(queries, player_name, mode, work_dir, max_clips=1)
    return clips[0] if clips else None
