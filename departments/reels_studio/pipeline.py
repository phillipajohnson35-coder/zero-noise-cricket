"""
Zero Noise Cricket v2.0 — Dept 3D: Reels Studio Pipeline Orchestrator
Coordinates:
  Script Studio (Insights-driven Topic Hunter + 3 scripts + /10 Auditor + SEO Caption Writer) ->
  Voiceover Artist (phonetics + Edge-TTS + -14 LUFS mastering) ->
  Media & Cutout Scout ->
  Remotion Studio Render (React spring motion graphics -> 1080x1920 MP4, instant frame-0 hook + SEO keywords) ->
  Cover Designer ->
  Visual QA Gatekeeper (cover + caption)
"""

from __future__ import annotations

import base64
import json
import subprocess
from pathlib import Path
from typing import List, Literal, Optional, Tuple

from core.media_scout import download_verified_photo, make_clean_cutout
from core.schemas import ActionPhotoType, ClassifiedStory, RawFeedItem, ReelScriptPackage, StoryCategory, TrendBrief
from departments.reels_studio.cover_designer import render_reel_cover_png
from departments.reels_studio.script_studio import produce_reel_script_package
from departments.reels_studio.voiceover_artist import produce_mastered_voiceover


REMOTION_DIR = Path(__file__).resolve().parent / "remotion_project"


def _to_data_uri(path: Optional[Path]) -> str:
    if not path or not path.exists():
        return ""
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

    # Dedicated Voiceover Artist generates exact per-scene audio & mastered track
    vo_mp3, scene_durations = produce_mastered_voiceover(pkg.scenes, work_dir)
    for scene, dur in zip(pkg.scenes, scene_durations):
        scene.duration_sec = max(2.2, dur)

    # Fetch real scene photos & cutouts
    remotion_scenes = []
    hero_bg: Optional[Path] = None
    hero_cutout: Optional[Path] = None

    for idx, scene in enumerate(pkg.scenes):
        pseudo = ClassifiedStory(
            category=StoryCategory.STAT_RECORD,
            badge_label="REEL",
            context_eyebrow=pkg.cover_eyebrow,
            raw_headline=pkg.topic,
            summary_fact=scene.narration[:160],
            source_domain="Zero Noise Desk",
            player_name=scene.player_query,
            jersey_context=scene.jersey_context,
            action_photo_type=ActionPhotoType.MATCH_ACTION,
        )
        bg = download_verified_photo(pseudo, work_dir / f"s{scene.scene_number}")
        cut = None
        if bg and (idx == 0 or scene.animation_style == "cutout_reveal"):
            cut = make_clean_cutout(bg, work_dir / f"s{scene.scene_number}_cut.png")
        if idx == 0:
            hero_bg = bg
            hero_cutout = cut
        elif hero_bg is None and bg is not None:
            hero_bg = bg
            hero_cutout = cut or make_clean_cutout(bg, work_dir / "hero_fallback_cut.png")

        remotion_scenes.append({
            "sceneNumber": scene.scene_number,
            "onScreenText": scene.on_screen_text,
            "narration": scene.narration,
            "animationStyle": scene.animation_style,
            "statBadge": scene.stat_badge,
            "durationSec": scene.duration_sec,
            "bgDataUri": _to_data_uri(bg),
            "cutoutDataUri": _to_data_uri(cut),
        })

    # Write Remotion input props JSON (including Instagram SEO keywords for on-screen indexing)
    fps = 30
    total_frames = max(90, int(round(sum(s["durationSec"] for s in remotion_scenes) * fps)))
    props = {
        "eyebrow": pkg.cover_eyebrow,
        "themeAccent": pkg.theme_accent,
        "seoKeywords": pkg.seo_keywords[:4],
        "pollCta": pkg.poll_cta,
        "totalFrames": total_frames,
        "fps": fps,
        "scenes": remotion_scenes,
    }
    props_path = work_dir / "remotion_props.json"
    props_path.write_text(json.dumps(props), encoding="utf-8")

    silent_mp4 = work_dir / "reel_video_silent.mp4"
    final_mp4 = work_dir / "reel_final.mp4"

    subprocess.run(
        [
            "npx", "remotion", "render", "src/index.ts", "ZeroNoiseReel",
            str(silent_mp4.resolve()),
            f"--props={props_path.resolve()}",
            "--codec=h264",
            "--pixel-format=yuv420p",
        ],
        cwd=str(REMOTION_DIR),
        check=True,
    )

    # Mux broadcast-mastered voiceover cleanly onto Remotion video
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

    if hero_bg is None:
        fallback_query = (pkg.seo_keywords[0] if pkg.seo_keywords else "India cricket team") + " cricket match action"
        fb_story = ClassifiedStory(
            category=StoryCategory.STAT_RECORD,
            badge_label="REEL",
            context_eyebrow=pkg.cover_eyebrow,
            raw_headline=pkg.topic,
            summary_fact=pkg.topic,
            source_domain="Zero Noise Desk",
            player_name=fallback_query,
            jersey_context="cricket jersey match action",
            action_photo_type=ActionPhotoType.MATCH_ACTION,
        )
        hero_bg = download_verified_photo(fb_story, work_dir / "hero_fb")
        if hero_bg:
            hero_cutout = make_clean_cutout(hero_bg, work_dir / "hero_fb_cut.png")
    cover_png = render_reel_cover_png(pkg, work_dir / "reel_cover.png", bg_photo=hero_bg, cutout_photo=hero_cutout)
    return final_mp4, cover_png, pkg
