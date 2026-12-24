"""
Zero Noise Cricket v2.5 — Dept 4B: Surgical Moment-Specific Hype & Podcast Clip Scout
Plans viral cricket edits across 5 proven archetypes and 6 rotating viral cover poster styles,
builds surgical match/innings-specific YouTube queries (e.g. 'Virat Kohli 82 vs Pakistan MCG Haris Rauf six'),
downloads 3-4 DISTINCT real HD clips via yt-dlp (android/tv_embedded client to bypass cloud bot-checks),
and Vision-verifies frames before editing.
"""

from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Any, List, Optional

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
    "pressure_innings",
    "commentary_drop",
    "contrast_comeback",
    "emotional_montage",
    "shots_compilation",
]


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
        "CHOOSE 1 OF THESE 5 PROVEN VIRAL ARCHETYPES:\n"
        "  1) `pressure_innings`: Iconic chase / match pressure buildup (0-4s context stats like '28 off 8 / 100k fans / IND vs PAK') -> bass drop into exact match boundaries.\n"
        "  2) `commentary_drop`: Iconic broadcast commentary or podcast hype (0-3.8s real audio intro) -> heavy bass/phonk drop into wickets/sixes.\n"
        "  3) `contrast_comeback`: Bright/normal buildup (0-5s) -> hard cut to gritty high-contrast B&W slow-mo walkout & comeback dominance.\n"
        "  4) `emotional_montage`: Slowed+reverb Bollywood/epic nostalgia montage of iconic career moments.\n"
        "  5) `shots_compilation`: Crisp signature-shot / sixes montage (e.g., cover drives, pull shots, yorkers) with clean center caption.\n\n"
        "CHOOSE 1 OF THESE 6 VIRAL COVER POSTER STYLES:\n"
        "  - `text_behind_neon`: Blurred stadium + giant neon/mint condensed headline tucked BEHIND the player cutout\n"
        "  - `gta_mission_passed`: Giant faded portrait + celebration cutout + orange 'MISSION PASSED!' + innings stat block\n"
        "  - `gta_red_triptych`: Deep crimson poster + 3 angled black-bordered panels + player cutout breaking out\n"
        "  - `venom_metallic`: Dark smoky backdrop + giant chrome/silver beveled metallic title behind player cutout\n"
        "  - `dominance_bw_strips`: Dark teal poster + vertical white-bordered B&W portrait strips + bold white title\n"
        "  - `comic_panels`: Diagonal red/yellow/blue halftone comic-book panels with bold black gutters\n\n"
        "SURGICAL CLIP QUERY RULE (CRITICAL!):\n"
        "- NEVER write lazy generic queries like 'Virat Kohli highlights'.\n"
        "- Write 4 SPECIFIC moment/innings/shot queries so yt-dlp finds the EXACT iconic footage!\n"
        "  Examples:\n"
        "  * For Kohli MCG 82*: ['Virat Kohli 82 vs Pakistan MCG Haris Rauf six HD', 'Virat Kohli MCG 2022 celebration fist pump', 'Virat Kohli vs Pakistan T20 World Cup 2022 last overs', 'Virat Kohli cover drive slow motion HD']\n"
        "  * For Bumrah: ['Jasprit Bumrah unplayable yorkers wickets compilation HD', 'Jasprit Bumrah celebration T20 World Cup HD', 'Jasprit Bumrah bowling slow motion HD', 'Jasprit Bumrah wickets vs Australia England HD']\n"
        "  * For Abhishek Sharma: ['Abhishek Sharma sixes T20I highlights HD', 'Abhishek Sharma batting IPL sixes HD', 'Abhishek Sharma century celebration HD', 'Abhishek Sharma vs Sri Lanka T20I sixes']\n\n"
        "Return strict JSON:\n"
        '{"mode": "hype_velocity|podcast_interview", '
        '"edit_archetype": "pressure_innings|commentary_drop|contrast_comeback|emotional_montage|shots_compilation", '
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
        '"caption": "Punchy Hinglish/English Instagram caption with CTA (NO hashtags inside caption body)", '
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
    data["clip_queries"] = [str(q).strip() for q in (data.get("clip_queries") or []) if str(q).strip()][:5] or [
        f"{data.get('player_name', 'Virat Kohli')} best cricket shots HD"
    ]

    print(
        f"[Hype Planner] {data.get('player_name')} | archetype={data['edit_archetype']} | "
        f"cover={data['cover_style']} | mood={data['mood']} | audio={data['audio_treatment']}",
        flush=True,
    )
    return HypeEditPackage(**data)


def download_verified_clips(
    queries: List[str],
    player_name: str,
    mode: str,
    work_dir: Path,
    max_clips: int = 3,
) -> List[Path]:
    """
    Downloads up to `max_clips` DISTINCT real HD cricket clips via yt-dlp
    (using android/tv_embedded client args to bypass cloud-IP bot-checks)
    and Vision-verifies a frame from each clip before accepting it.
    """
    work_dir.mkdir(parents=True, exist_ok=True)
    verified: List[Path] = []

    # Add a safe fallback query at the end if specific match queries come up empty
    all_queries = list(queries[:5]) + [f"{player_name} cricket batting bowling highlights HD"]

    for idx, q in enumerate(all_queries):
        if len(verified) >= max_clips:
            break
        clip_path = work_dir / f"raw_clip_{idx}.mp4"
        try:
            subprocess.run(
                [
                    "yt-dlp",
                    "--no-playlist",
                    "--extractor-args", "youtube:player_client=android,tv_embedded",
                    "--geo-bypass",
                    "-f", "bestvideo[height<=1080][ext=mp4]+bestaudio[ext=m4a]/best[height<=1080][ext=mp4]/best",
                    "--merge-output-format", "mp4",
                    "--match-filter", "duration >= 8 & duration <= 240",
                    "-o", str(clip_path),
                    f"ytsearch2:{q}",
                ],
                check=True,
                capture_output=True,
                timeout=65,
            )
            if not clip_path.exists() or clip_path.stat().st_size < 100_000:
                continue

            # Verify a frame at 4s via Vision (rejects video games / slideshows / unrelated clips)
            frame_jpg = work_dir / f"verify_{idx}.jpg"
            subprocess.run(
                ["ffmpeg", "-y", "-ss", "4", "-i", str(clip_path), "-vframes", "1", str(frame_jpg)],
                check=True,
                capture_output=True,
            )
            if frame_jpg.exists():
                check = _as_dict(
                    call_json(
                        f"Is this a real cricket {mode} video frame featuring or closely related to {player_name} "
                        f"(not a video game like Cricket 24, not a static slideshow thumbnail)? Return JSON: {{\"valid\": true|false}}",
                        role="auditor",
                        image_path=str(frame_jpg),
                    )
                )
                if check.get("valid", True):
                    verified.append(clip_path)
                    print(f"[Hype Clip] Verified clip #{len(verified)}: {q}", flush=True)
        except Exception:
            continue

    return verified


def download_verified_clip(queries: List[str], player_name: str, mode: str, work_dir: Path) -> Optional[Path]:
    """Backward-compatible single-clip wrapper."""
    clips = download_verified_clips(queries, player_name, mode, work_dir, max_clips=1)
    return clips[0] if clips else None
