"""
Zero Noise Cricket v2.0 — Dept 3D: Hinglish Reels Studio Pipeline Orchestrator
Coordinates:
  Script Studio (Competitor Outliers + Insights + Hinglish 3-Script Writer + /10 Auditor + SEO Caption) ->
  Voiceover Artist (hi-IN-MadhurNeural Hinglish + Procedural BGM + Scene-Cut SFX + -14 LUFS) ->
  Strict Cricket-Only Media & Cutout Scout (ZERO random stock/non-cricket fallbacks!) ->
  Remotion 4-Template Motion Studio (Scrapbook Polaroid / Broadcast Data-Viz / Cinematic Doc / 2D Stadium) ->
  3-Archetype High-CTR Cover Designer ->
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

    # Dedicated Hinglish Voiceover Artist + procedural BGM + transition SFX
    vo_mp3, scene_durations = produce_mastered_voiceover(
        pkg.scenes, work_dir, bgm_mood=pkg.bgm_mood
    )
    for scene, dur in zip(pkg.scenes, scene_durations):
        scene.duration_sec = max(2.2, dur)

    # Fetch STRICT cricket-only verified scene photos (zero non-cricket web junk!)
    remotion_scenes = []
    verified_photos: List[Path] = []
    hero_bg: Optional[Path] = None
    hero_cutout: Optional[Path] = None

    for idx, scene in enumerate(pkg.scenes):
        bg: Optional[Path] = None
        cut: Optional[Path] = None

        # Only fetch a photo when the scene actually uses a photo (skip for pure vs_split/jersey_2d)
        if scene.player_query.strip() and scene.visual_type not in ("jersey_2d",):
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
            bg = download_verified_photo(
                pseudo,
                work_dir / f"s{scene.scene_number}",
                strict_cricket_only=True,
                verify_vision=(idx < 3),  # Vision-verify top 3 hero scenes for zero junk
            )
            if bg:
                verified_photos.append(bg)
                if idx == 0 or scene.visual_type == "photo_cutout" or pkg.cover_template == "dramatic_cutout":
                    cut = make_clean_cutout(bg, work_dir / f"s{scene.scene_number}_cut.png")

        if idx == 0 and bg:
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
            "visualType": scene.visual_type,
            "statBadge": scene.stat_badge,
            "playerNameTag": scene.player_name_tag,
            "badgeTag": scene.badge_tag,
            "compareLeft": scene.compare_left,
            "compareRight": scene.compare_right,
            "compareLeftVal": scene.compare_left_val,
            "compareRightVal": scene.compare_right_val,
            "durationSec": scene.duration_sec,
            "bgDataUri": _to_data_uri(bg),
            "cutoutDataUri": _to_data_uri(cut),
        })

    # Write Remotion input props JSON
    fps = 30
    total_frames = max(90, int(round(sum(s["durationSec"] for s in remotion_scenes) * fps)))
    props = {
        "eyebrow": pkg.cover_eyebrow,
        "themeAccent": pkg.theme_accent,
        "visualTemplate": pkg.visual_template,
        "captionStyle": pkg.caption_style,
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

    # Mux Hinglish voiceover + BGM + SFX cleanly onto Remotion video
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

    # Strict cricket-only fallback for cover if Scene 1 had no photo; otherwise cover_designer uses 2D jersey Polaroid cleanly
    if hero_bg is None and pkg.seo_keywords:
        fb_story = ClassifiedStory(
            category=StoryCategory.STAT_RECORD,
            badge_label="REEL",
            context_eyebrow=pkg.cover_eyebrow,
            raw_headline=pkg.topic,
            summary_fact=pkg.topic,
            source_domain="Zero Noise Desk",
            player_name=f"{pkg.seo_keywords[0]} cricketer",
            jersey_context="cricket jersey match action",
            action_photo_type=ActionPhotoType.MATCH_ACTION,
        )
        hero_bg = download_verified_photo(fb_story, work_dir / "hero_fb", strict_cricket_only=True, verify_vision=True)
        if hero_bg:
            verified_photos.insert(0, hero_bg)
            hero_cutout = make_clean_cutout(hero_bg, work_dir / "hero_fb_cut.png")

    cover_png = render_reel_cover_png(
        pkg,
        work_dir / "reel_cover.png",
        bg_photo=hero_bg,
        cutout_photo=hero_cutout,
        extra_photos=verified_photos[:3],
    )
    return final_mp4, cover_png, pkg
