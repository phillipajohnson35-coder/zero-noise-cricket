"""
Zero Noise Cricket v2.0 — Dept 4C: Beat-Sync Velocity, Mask-Off & Moody Grading Engine
Builds studio-grade 1080x1920 30fps Hype Edits (velocity speed-ramps, rembg mask-off freeze drops,
flash cuts, camera shake, moody LUT grading) and Podcast Interview Edits + Cinematic Cover.
"""

from __future__ import annotations

import base64
import html
import subprocess
from pathlib import Path
from typing import List, Optional, Tuple

import cv2
import numpy as np
from PIL import Image

from core.media_scout import download_verified_photo, make_clean_cutout
from core.schemas import ActionPhotoType, ClassifiedStory, HypeEditPackage, RawFeedItem, StoryCategory, TrendBrief
from departments.hype_studio.audio_scout import detect_beat_timestamps, fetch_real_mood_audio
from departments.hype_studio.clip_scout import download_verified_clip, plan_hype_or_podcast_edit


W, H, FPS = 1080, 1920, 30


def _moody_grade(frame_bgr: np.ndarray, flash: float = 0.0) -> np.ndarray:
    """Applies high-contrast dark teal/amber moody Instagram edit color grade + optional beat flash."""
    f = frame_bgr.astype(np.float32)
    f = np.clip((f - 128.0) * 1.18 + 120.0, 0, 255)
    # Subtle cool shadows / warm highlights split tone
    f[:, :, 0] = np.clip(f[:, :, 0] * 1.06, 0, 255)  # Blue channel lift in shadows
    f[:, :, 2] = np.clip(f[:, :, 2] * 1.04, 0, 255)  # Red warmth
    if flash > 0.01:
        f = np.clip(f + flash * 115.0, 0, 255)
    return f.astype(np.uint8)


def _fit_9x16(frame_bgr: np.ndarray, zoom: float = 1.0, shake_x: int = 0, shake_y: int = 0) -> np.ndarray:
    fh, fw = frame_bgr.shape[:2]
    scale = max(W / fw, H / fh) * zoom
    nw, nh = int(fw * scale), int(fh * scale)
    resized = cv2.resize(frame_bgr, (nw, nh), interpolation=cv2.INTER_LINEAR)
    cx = max(0, min(nw - W, (nw - W) // 2 + shake_x))
    cy = max(0, min(nh - H, (nh - H) // 2 + shake_y))
    return resized[cy : cy + H, cx : cx + W]


def _overlay_mask_off_cutout(bg_bgr: np.ndarray, cutout_rgba: Image.Image, slide_progress: float) -> np.ndarray:
    """Renders the signature Instagram 'Mask-Off' freeze-frame cutout sliding over darkened blurred bg."""
    dark_bg = cv2.GaussianBlur(bg_bgr, (31, 31), 0)
    dark_bg = (dark_bg.astype(np.float32) * 0.35).astype(np.uint8)
    pil_bg = Image.fromarray(cv2.cvtColor(dark_bg, cv2.COLOR_BGR2RGB)).convert("RGBA")

    target_h = int(H * 0.72)
    ratio = target_h / max(1, cutout_rgba.height)
    cut = cutout_rgba.resize((int(cutout_rgba.width * ratio), target_h), Image.Resampling.LANCZOS)
    x = (W - cut.width) // 2
    y_offset = int((1.0 - min(1.0, slide_progress)) * 220)
    y = H - cut.height - 140 + y_offset
    pil_bg.paste(cut, (x, y), cut)
    return cv2.cvtColor(np.array(pil_bg.convert("RGB")), cv2.COLOR_RGB2BGR)


def _render_hype_cover_png(pkg: HypeEditPackage, bg_photo: Optional[Path], cutout_photo: Optional[Path], out_png: Path) -> Path:
    def _u(p: Optional[Path]) -> str:
        if not p or not p.exists():
            return ""
        mime = "image/png" if p.suffix.lower() == ".png" else "image/jpeg"
        return f"data:{mime};base64,{base64.b64encode(p.read_bytes()).decode('ascii')}"

    html_str = f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"><style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{ width: 1080px; height: 1920px; overflow: hidden; font-family: 'Montserrat', 'Impact', sans-serif; background: #05070C; color: #fff; position: relative; }}
  .bg {{ position: absolute; inset: 0; background-image: url('{_u(bg_photo)}'); background-size: cover; background-position: center; filter: blur(10px) brightness(0.26) contrast(1.25); transform: scale(1.08); }}
  .vignette {{ position: absolute; inset: 0; background: radial-gradient(circle at 50% 42%, rgba(245,184,0,0.22), transparent 55%), linear-gradient(180deg, rgba(5,7,12,0.7) 0%, transparent 30%, rgba(5,7,12,0.98) 85%); }}
  .cut {{ position: absolute; left: 50%; transform: translateX(-50%); bottom: 380px; width: 920px; height: 1180px; display: flex; align-items: flex-end; justify-content: center; }}
  .cut img {{ max-width: 100%; max-height: 100%; object-fit: contain; filter: drop-shadow(0 28px 46px rgba(0,0,0,0.95)); }}
  .txt {{ position: absolute; left: 54px; right: 54px; bottom: 310px; text-align: center; z-index: 6; }}
  .hl {{ font-size: 96px; font-weight: 900; letter-spacing: 3px; text-transform: uppercase; color: #F5B800; text-shadow: 0 12px 34px rgba(0,0,0,0.95); line-height: 1.02; }}
  .sub {{ margin-top: 16px; font-size: 32px; font-weight: 800; letter-spacing: 3px; color: #E2E8F0; text-transform: uppercase; }}
  .wm {{ position: absolute; left: 0; right: 0; bottom: 110px; text-align: center; font-size: 24px; font-weight: 800; letter-spacing: 4px; color: #94A3B8; }}
</style></head><body>
  <div class="bg"></div><div class="vignette"></div>
  <div class="cut"><img src="{_u(cutout_photo or bg_photo)}" /></div>
  <div class="txt"><div class="hl">{html.escape(pkg.cover_headline)}</div><div class="sub">{html.escape(pkg.cover_subline or pkg.player_name)}</div></div>
  <div class="wm">@ZERONOISECRICKET</div>
</body></html>"""

    out_png.parent.mkdir(parents=True, exist_ok=True)
    out_png.with_suffix(".html").write_text(html_str, encoding="utf-8")
    from playwright.sync_api import sync_playwright  # type: ignore

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1080, "height": 1920}, device_scale_factor=1)
        page.set_content(html_str, wait_until="load")
        page.screenshot(path=str(out_png), type="png")
        browser.close()
    return out_png


def produce_hype_or_podcast_reel(
    live_items: List[RawFeedItem],
    trends: TrendBrief,
    work_dir: Path,
) -> Tuple[Path, Path, HypeEditPackage]:
    work_dir.mkdir(parents=True, exist_ok=True)
    pkg = plan_hype_or_podcast_edit(live_items, trends)

    audio_mp3, track_name = fetch_real_mood_audio(pkg.mood, work_dir)
    if not audio_mp3:
        raise RuntimeError("No real mood-matched audio could be downloaded (synthetic audio strictly forbidden).")

    raw_clip = download_verified_clip(pkg.clip_queries, pkg.player_name, pkg.mode, work_dir)
    if not raw_clip:
        raise RuntimeError(f"No Vision-verified highlight/interview clip found for {pkg.player_name}")

    # Fetch player photo + cutout for Mask-Off drop & Cinematic Cover
    pseudo = ClassifiedStory(
        category=StoryCategory.STAT_RECORD,
        badge_label="HYPE",
        context_eyebrow=pkg.player_name.upper(),
        raw_headline=f"{pkg.player_name} {pkg.cover_headline}",
        summary_fact=f"Cinematic cricket edit of {pkg.player_name}.",
        source_domain="Zero Noise Desk",
        player_name=pkg.player_name,
        action_photo_type=ActionPhotoType.MATCH_ACTION,
    )
    hero_photo = download_verified_photo(pseudo, work_dir / "hero")
    hero_cutout = make_clean_cutout(hero_photo, work_dir / "hero_cutout.png") if hero_photo else None

    final_mp4 = work_dir / "hype_final.mp4"

    if pkg.mode == "podcast_interview":
        # Clean 9:16 crop + original interview audio mixed with ducked real ambient track
        subprocess.run(
            [
                "ffmpeg", "-y",
                "-i", str(raw_clip),
                "-i", str(audio_mp3),
                "-t", "28",
                "-filter_complex",
                "[0:v]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,eq=contrast=1.08:saturation=1.12[v];"
                "[1:a]volume=0.14[bg];[0:a][bg]amix=inputs=2:duration=first[a]",
                "-map", "[v]", "-map", "[a]",
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", "30",
                "-c:a", "aac", "-b:a", "192k",
                str(final_mp4),
            ],
            check=True,
            capture_output=True,
        )
    else:
        # Beat-synced Velocity Speed-Ramp + Mask-Off Freeze-Frame Drop + Moody Grade
        beats = detect_beat_timestamps(audio_mp3, max_duration=16.0)
        cap = cv2.VideoCapture(str(raw_clip))
        src_frames: List[np.ndarray] = []
        while len(src_frames) < 420:
            ok, fr = cap.read()
            if not ok:
                break
            src_frames.append(fr)
        cap.release()
        if len(src_frames) < 30:
            raise RuntimeError("Downloaded highlight clip too short for velocity edit")

        cutout_img = Image.open(hero_cutout).convert("RGBA") if hero_cutout and hero_cutout.exists() else None
        total_out_frames = int(15.0 * FPS)
        drop_beat_idx = min(2, max(0, len(beats) - 1))
        drop_frame = int(beats[drop_beat_idx] * FPS) if beats else int(3.0 * FPS)

        silent_mp4 = work_dir / "hype_silent.mp4"
        writer = cv2.VideoWriter(str(silent_mp4), cv2.VideoWriter_fourcc(*"mp4v"), FPS, (W, H))

        src_cursor = 0.0
        beat_frames = {int(b * FPS) for b in beats}
        for f_idx in range(total_out_frames):
            # Distance to nearest beat for velocity snap & flash
            near_beat = min((abs(f_idx - bf) for bf in beat_frames), default=99)
            if near_beat <= 4:
                speed = 2.6   # fast velocity snap right on the beat
                zoom = 1.14 - (near_beat * 0.02)
                flash = max(0.0, (4 - near_beat) / 4.0)
                sx = int(np.sin(f_idx * 3.1) * 14)
                sy = int(np.cos(f_idx * 2.7) * 10)
            else:
                speed = 0.42  # buttery slow-mo between beats
                zoom = 1.03
                flash = 0.0
                sx, sy = 0, 0

            src_cursor = (src_cursor + speed) % len(src_frames)
            base = _fit_9x16(src_frames[int(src_cursor)], zoom=zoom, shake_x=sx, shake_y=sy)
            graded = _moody_grade(base, flash=flash)

            # Signature Mask-Off transition on the main bass drop (22 frames)
            if cutout_img is not None and drop_frame <= f_idx < drop_frame + 22:
                prog = (f_idx - drop_frame) / 14.0
                graded = _overlay_mask_off_cutout(graded, cutout_img, slide_progress=prog)

            # Clean fade-out to pure black logo outro on last 24 frames
            if f_idx >= total_out_frames - 24:
                alpha = max(0.0, (total_out_frames - f_idx) / 24.0)
                graded = (graded.astype(np.float32) * alpha).astype(np.uint8)

            writer.write(graded)
        writer.release()

        subprocess.run(
            [
                "ffmpeg", "-y",
                "-i", str(silent_mp4),
                "-i", str(audio_mp3),
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", "30",
                "-c:a", "aac", "-b:a", "192k", "-shortest",
                str(final_mp4),
            ],
            check=True,
            capture_output=True,
        )

    cover_png = _render_hype_cover_png(pkg, hero_photo, hero_cutout, work_dir / "hype_cover.png")
    print(f"[v2.0 HypeStudio] Rendered {pkg.mode} for {pkg.player_name} using real track: {track_name}")
    return final_mp4, cover_png, pkg
