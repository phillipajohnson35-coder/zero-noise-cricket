"""
Zero Noise Cricket v2.0 — Dept 4B: Hype & Podcast Clip Scout + Dedicated Caption Writer
Plans the trending player edit or podcast clip, fetches real video clips via yt-dlp,
and Vision-verifies frames before editing.
"""

from __future__ import annotations

import subprocess
from pathlib import Path
from typing import List, Optional

from core.key_pool import call_json
from core.schemas import HypeEditPackage, RawFeedItem, TrendBrief


def plan_hype_or_podcast_edit(live_items: List[RawFeedItem], trends: TrendBrief) -> HypeEditPackage:
    news_txt = "\n".join(f"- {i.title}" for i in live_items[:10]) or "- Virat Kohli, Rohit Sharma, Jasprit Bumrah, MS Dhoni, Shubman Gill"
    trend_txt = "\n".join(f"- {t.trend_name}: {t.cricket_angle}" for t in trends.trends[:4]) or "None"

    prompt = (
        "You are the Creative Director & Dedicated Caption Writer for @zeronoisecricket's Hype & Podcast Studio.\n"
        f"RECENT CRICKET BUZZ:\n{news_txt}\n\nACTIVE TRENDS:\n{trend_txt}\n\n"
        "Pick the single most viral cricketer right now for either:\n"
        "  - 'hype_velocity': Cold attitude / clutch / triumph velocity beat-sync edit\n"
        "  - 'podcast_interview': Viral cricket interview / press conference soundbite\n"
        "Provide 3 targeted YouTube search queries for clean HD highlight/interview clips, a punchy cover headline, "
        "and an engaging Instagram caption with 6-8 hashtags.\n\n"
        'Return strict JSON: {"mode": "hype_velocity|podcast_interview", "player_name": "...", '
        '"mood": "cold_attitude|triumph_roar|clutch_ice|emotional_legacy|podcast_real_talk", '
        '"cover_headline": "2-4 WORDS ALL CAPS", "cover_subline": "short punchy subline", '
        '"clip_queries": ["query 1", "query 2", "query 3"], "caption": "...", "hashtags": ["#Cricket", ...]}'
    )
    data = call_json(prompt, role="editorial")
    hashtags = [str(h).strip() for h in data.get("hashtags", []) if str(h).strip()][:10]
    raw_cap = str(data.get("caption", "")).strip()
    full_cap = f"{raw_cap}\n\n{' '.join(hashtags)}" if hashtags and not any(h in raw_cap for h in hashtags[:2]) else raw_cap
    data["caption"] = full_cap
    data["hashtags"] = hashtags
    return HypeEditPackage(**data)


def download_verified_clip(queries: List[str], player_name: str, mode: str, work_dir: Path) -> Optional[Path]:
    """Downloads a clean short HD clip via yt-dlp and verifies a middle frame via Vision."""
    work_dir.mkdir(parents=True, exist_ok=True)
    for idx, q in enumerate(queries[:4]):
        clip_path = work_dir / f"raw_clip_{idx}.mp4"
        try:
            subprocess.run(
                [
                    "yt-dlp",
                    "--no-playlist",
                    "-f", "bestvideo[height<=1080][ext=mp4]+bestaudio[ext=m4a]/best[height<=1080][ext=mp4]/best",
                    "--merge-output-format", "mp4",
                    "--match-filter", "duration >= 10 & duration <= 180",
                    "-o", str(clip_path),
                    f"ytsearch1:{q}",
                ],
                check=True,
                capture_output=True,
                timeout=60,
            )
            if not clip_path.exists() or clip_path.stat().st_size < 120_000:
                continue

            # Extract a verification frame at 4s and check via Vision
            frame_jpg = work_dir / f"verify_{idx}.jpg"
            subprocess.run(
                ["ffmpeg", "-y", "-ss", "4", "-i", str(clip_path), "-vframes", "1", str(frame_jpg)],
                check=True,
                capture_output=True,
            )
            if frame_jpg.exists():
                check = call_json(
                    f"Is this a real cricket {mode} frame featuring or closely related to {player_name} "
                    f"(not a video game, not a slideshow thumbnail)? Return JSON: {{\"valid\": true|false}}",
                    role="auditor",
                    image_path=str(frame_jpg),
                )
                if check.get("valid", True):
                    return clip_path
        except Exception:
            continue
    return None
