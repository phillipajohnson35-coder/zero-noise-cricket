"""
Zero Noise Cricket v2.0 — Dept 4C: Multi-Clip Beat-Sync Velocity Engine & 6 Viral Cover Poster Studio
Upgraded from 10 viral cricket hype edits & 10 viral cover posters:
  - Multi-clip beat-synced cuts across 3-4 distinct Vision-verified clips (no single-clip loop!)
  - Peak-drop-aligned real audio with FFmpeg slowed+reverb / bass_boost / contrast_switch + subtle crowd/commentary mix
  - 5 edit archetypes: pressure_innings, commentary_drop, contrast_comeback (bright->B&W flip), emotional_montage, shots_compilation
  - 6 rotating viral 1080x1920 cover poster templates:
      1) text_behind_neon     (blurred stadium + giant mint/neon title BEHIND player cutout)
      2) gta_mission_passed   (faded portrait + foreground cutout + orange MISSION PASSED! + innings stat block)
      3) gta_red_triptych     (crimson textured poster + 3 angled black-bordered panels + full cutout breaking out)
      4) venom_metallic       (dark smoke + giant chrome/silver beveled title behind player cutout)
      5) dominance_bw_strips  (dark teal poster + vertical white-bordered B&W portrait strips + bold white headline)
      6) comic_panels         (diagonal red/yellow/blue halftone comic-book panels with bold black gutters)
"""

from __future__ import annotations

import base64
import html
import subprocess
from pathlib import Path
from typing import List, Optional, Tuple

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from core.media_scout import download_verified_photo, make_clean_cutout
from core.schemas import ActionPhotoType, ClassifiedStory, HypeEditPackage, RawFeedItem, StoryCategory, TrendBrief
from departments.hype_studio.audio_scout import (
    detect_beat_timestamps,
    fetch_real_mood_audio,
    prepare_edited_audio,
    fetch_original_dialogue_clip,
)
from departments.hype_studio.clip_scout import download_verified_clips, plan_hype_or_podcast_edit


W, H, FPS = 1080, 1920, 30


def _moody_grade(frame_bgr: np.ndarray, flash: float = 0.0, bw_mode: bool = False, warm_mode: bool = False, film_moody: bool = False, sepia_noir: bool = False, cool_desat_film: bool = False, light_leak: float = 0.0) -> np.ndarray:
    """Applies high-contrast moody Instagram edit color grade, B&W contrast flip, or warm nostalgia grade + beat flash."""
    f = frame_bgr.astype(np.float32)
    if sepia_noir:
        # Batch 3 Cinema Sepia/Noir Archive grade (unifies clips across eras into one 35mm film)
        gray = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2GRAY).astype(np.float32)
        gray = np.clip((gray - 128.0) * 1.34 + 116.0, 0, 255)
        f = np.stack([
            np.clip(gray * 0.84, 0, 255),
            np.clip(gray * 0.96, 0, 255),
            np.clip(gray * 1.07, 0, 255),
        ], axis=-1)
    elif cool_desat_film:
        # Batch 3 Bleached Cool-Vintage Test Film grade (Lord's 2021 cinema look)
        hsv = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2HSV).astype(np.float32)
        hsv[:, :, 1] = np.clip(hsv[:, :, 1] * 0.42, 0, 255)
        desat = cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2BGR).astype(np.float32)
        f = np.clip((desat - 128.0) * 1.18 + 122.0, 0, 255)
        f[:, :, 0] = np.clip(f[:, :, 0] * 1.03, 0, 255)
        f[:, :, 2] = np.clip(f[:, :, 2] * 1.01, 0, 255)
    elif bw_mode:
        gray = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2GRAY).astype(np.float32)
        gray = np.clip((gray - 128.0) * 1.38 + 115.0, 0, 255)
        f = np.stack([gray, gray, gray], axis=-1)
    elif warm_mode:
        f = np.clip((f - 128.0) * 1.12 + 124.0, 0, 255)
        f[:, :, 2] = np.clip(f[:, :, 2] * 1.09, 0, 255)
        f[:, :, 1] = np.clip(f[:, :, 1] * 1.03, 0, 255)
        f[:, :, 0] = np.clip(f[:, :, 0] * 0.94, 0, 255)
    elif film_moody:
        # Cohesive desaturated olive/charcoal film grade so mixed broadcast clips look like one movie
        hsv = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2HSV).astype(np.float32)
        hsv[:, :, 1] = np.clip(hsv[:, :, 1] * 0.52, 0, 255)
        desat = cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2BGR).astype(np.float32)
        f = np.clip((desat - 128.0) * 1.24 + 114.0, 0, 255)
        f[:, :, 1] = np.clip(f[:, :, 1] * 1.03, 0, 255)
        f[:, :, 0] = np.clip(f[:, :, 0] * 0.95, 0, 255)
    else:
        f = np.clip((f - 128.0) * 1.18 + 118.0, 0, 255)
        f[:, :, 0] = np.clip(f[:, :, 0] * 1.07, 0, 255)  # Cool shadows
        f[:, :, 2] = np.clip(f[:, :, 2] * 1.04, 0, 255)  # Warm highlights
    if light_leak > 0.01:
        # Soft warm top-right sun-flare overlay on celebration beats
        fh_g, fw_g = f.shape[:2]
        grad_x = np.linspace(0.0, 1.0, fw_g, dtype=np.float32)[None, :]
        grad_y = np.linspace(1.0, 0.0, fh_g, dtype=np.float32)[:, None]
        leak = (grad_x * grad_y) ** 2 * (light_leak * 95.0)
        f[:, :, 2] = np.clip(f[:, :, 2] + leak * 1.25, 0, 255)
        f[:, :, 1] = np.clip(f[:, :, 1] + leak * 0.85, 0, 255)
        f[:, :, 0] = np.clip(f[:, :, 0] + leak * 0.35, 0, 255)
    if flash > 0.01:
        f = np.clip(f + flash * 135.0, 0, 255)
    return f.astype(np.uint8)


def _auto_trim_black_bars(frame_bgr: np.ndarray) -> np.ndarray:
    """Strips baked-in letterbox/pillarbox black bars so every clip fills 9:16 cleanly without bar jumping."""
    if frame_bgr is None or frame_bgr.size == 0:
        return frame_bgr
    fh, fw = frame_bgr.shape[:2]
    gray = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2GRAY)
    row_means = gray.mean(axis=1)
    col_means = gray.mean(axis=0)
    non_dark_rows = np.where(row_means > 16)[0]
    non_dark_cols = np.where(col_means > 16)[0]
    if len(non_dark_rows) < int(fh * 0.35) or len(non_dark_cols) < int(fw * 0.35):
        return frame_bgr
    y0, y1 = int(non_dark_rows[0]), int(non_dark_rows[-1]) + 1
    x0, x1 = int(non_dark_cols[0]), int(non_dark_cols[-1]) + 1
    # Trim a tiny 4% top/bottom margin if heavy cropping was detected to clear stray third-party headers
    if (y0 > 12 or y1 < fh - 12) and (y1 - y0) > int(fh * 0.45):
        pad_y = int((y1 - y0) * 0.04)
        y0 = min(y0 + pad_y, y1 - 10)
        y1 = max(y1 - pad_y, y0 + 10)
    return frame_bgr[y0:y1, x0:x1]


def _apply_rgb_glitch_split(frame_bgr: np.ndarray, shift_px: int = 14) -> np.ndarray:
    """Chromatic RGB channel split transition on hard bass hits."""
    if shift_px <= 0:
        return frame_bgr
    out = frame_bgr.copy()
    out[:, :, 2] = np.roll(frame_bgr[:, :, 2], shift_px, axis=1)   # Red right
    out[:, :, 0] = np.roll(frame_bgr[:, :, 0], -shift_px, axis=1)  # Blue left
    return out


def _apply_half_screen_light_wipe(frame_bgr: np.ndarray, progress: float, from_left: bool = True) -> np.ndarray:
    """Half-screen white light-flash wipe transition (inspired by After Effects viral cricket edits)."""
    p = max(0.0, min(1.0, progress))
    if p <= 0.01:
        return frame_bgr
    out = frame_bgr.astype(np.float32)
    half_w = W // 2
    alpha = (1.0 - p) * 0.92
    if from_left:
        out[:, :half_w] = np.clip(out[:, :half_w] * (1.0 - alpha) + 255.0 * alpha, 0, 255)
    else:
        out[:, half_w:] = np.clip(out[:, half_w:] * (1.0 - alpha) + 255.0 * alpha, 0, 255)
    return out.astype(np.uint8)


def _apply_negative_strip_flash(frame_bgr: np.ndarray, band_top_ratio: float = 0.0) -> np.ndarray:
    """Brief 2-frame inverted/X-ray horizontal strip flash on heavy snare/bass hits."""
    out = frame_bgr.copy()
    y0 = int(H * band_top_ratio)
    y1 = min(H, y0 + int(H * 0.24))
    out[y0:y1, :] = 255 - out[y0:y1, :]
    return out


def _fit_9x16(
    frame_bgr: np.ndarray,
    zoom: float = 1.0,
    shake_x: int = 0,
    shake_y: int = 0,
    whip_blur: bool = False,
    whip_vertical: bool = False,
    preserve_scorebar: bool = False,
) -> np.ndarray:
    trimmed = _auto_trim_black_bars(frame_bgr)
    if preserve_scorebar:
        # Batch 3 Chase Edit Mode: preserve full broadcast width + bottom score ticker in crisp 9:16 letterbox
        fh_p, fw_p = trimmed.shape[:2]
        if fw_p > fh_p:
            canvas = np.zeros((H, W, 3), dtype=np.uint8)
            target_w = W
            target_h = min(H - 120, max(480, int(fh_p * (W / max(1, fw_p)) * min(1.12, max(1.0, zoom)))))
            rsz = cv2.resize(trimmed, (target_w, target_h), interpolation=cv2.INTER_LINEAR)
            y_off = max(0, (H - target_h) // 2 + shake_y // 2)
            y_end = min(H, y_off + target_h)
            canvas[y_off:y_end, :target_w] = rsz[: (y_end - y_off), :target_w]
            return canvas
    fh, fw = trimmed.shape[:2]
    scale = max(W / max(1, fw), H / max(1, fh)) * max(1.0, zoom)
    nw, nh = max(W, int(fw * scale)), max(H, int(fh * scale))
    resized = cv2.resize(trimmed, (nw, nh), interpolation=cv2.INTER_LINEAR)
    cx = max(0, min(nw - W, (nw - W) // 2 + shake_x))
    cy = max(0, min(nh - H, (nh - H) // 2 + shake_y))
    crop = resized[cy : cy + H, cx : cx + W]
    if whip_blur:
        k = (7, 29) if whip_vertical else (29, 7)
        crop = cv2.GaussianBlur(crop, k, 0)
    return crop


def _overlay_mask_off_cutout(
    bg_bgr: np.ndarray,
    cutout_rgba: Image.Image,
    slide_progress: float,
    pulse: float = 1.0,
) -> np.ndarray:
    """Renders the signature Instagram 'Mask-Off' freeze-frame cutout sliding over a darkened blurred backdrop with glow."""
    dark_bg = cv2.GaussianBlur(bg_bgr, (35, 35), 0)
    dark_bg = (dark_bg.astype(np.float32) * 0.28).astype(np.uint8)
    pil_bg = Image.fromarray(cv2.cvtColor(dark_bg, cv2.COLOR_BGR2RGB)).convert("RGBA")

    cw, ch = cutout_rgba.size
    target_h = int(H * 0.74 * pulse)
    target_w = int(cw * (target_h / max(1, ch)))
    cut_resized = cutout_rgba.resize((max(1, target_w), max(1, target_h)), Image.Resampling.LANCZOS)

    # Ease-out slide from right + subtle bounce settle
    eased = 1.0 - (1.0 - min(1.0, max(0.0, slide_progress))) ** 3
    x_pos = int((W - target_w) // 2 + (1.0 - eased) * 260)
    y_pos = H - target_h - 30
    pil_bg.alpha_composite(cut_resized, dest=(max(-target_w // 2, min(W - 40, x_pos)), max(0, y_pos)))
    return cv2.cvtColor(np.array(pil_bg.convert("RGB")), cv2.COLOR_RGB2BGR)


def _draw_video_overlays(
    frame_bgr: np.ndarray,
    f_idx: int,
    drop_frame: int,
    pkg: HypeEditPackage,
    on_beat_pulse: bool = False,
) -> np.ndarray:
    """Renders kinetic dialogue typography (white + giant red power word), 2-Act WORD?->WORD. flip,
    pressure buildup box, upper-third title, bottom Siraj-style aura stat line, and brand watermark."""
    pil_img = Image.fromarray(cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)).convert("RGBA")
    draw = ImageDraw.Draw(pil_img)

    try:
        font_giant = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 92 if on_beat_pulse else 84)
        font_xl = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 58 if on_beat_pulse else 54)
        font_lg = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 48)
        font_md = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 34)
        font_sm = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 24)
        font_aura = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 27)
    except Exception:
        font_giant = ImageFont.load_default()
        font_xl = font_lg = font_md = font_sm = font_aura = font_giant

    is_pre_drop = f_idx < drop_frame
    dialogue_txt = (getattr(pkg, "dialogue_line", "") or "").strip()
    power_word = (getattr(pkg, "dialogue_power_word", "") or "").strip().upper()
    flip_word = (getattr(pkg, "flip_word", "") or "").strip().upper()
    aura_line = (getattr(pkg, "aura_bottom_line", "") or "").strip().upper()

    # 1. Kinetic Word-by-Word Dialogue Buildup (Virat Kohli edit style: white words + giant RED power word!)
    if dialogue_txt and is_pre_drop and (pkg.edit_archetype == "dialogue_drop" or not pkg.hook_context_lines):
        words = [w.strip() for w in dialogue_txt.split() if w.strip()]
        if words:
            prog = f_idx / max(1, drop_frame)
            w_idx = min(len(words) - 1, int(prog * len(words)))
            curr_w = words[w_idx].upper()
            clean_w = curr_w.strip(".,!?;:'\"")
            is_power = bool(power_word and (power_word in clean_w or clean_w in power_word))
            # Show 2-word context line above + giant power word when hit
            prev_pair = " ".join(words[max(0, w_idx - 2) : w_idx]).upper() if w_idx > 0 else ""
            cy = int(H * 0.44)
            if prev_pair:
                pb = draw.textbbox((0, 0), prev_pair, font=font_md, stroke_width=3)
                px = max(36, (W - (pb[2] - pb[0])) // 2)
                draw.text((px, cy - 68), prev_pair, font=font_md, fill=(241, 245, 249, 235), stroke_width=3, stroke_fill=(0, 0, 0, 255))
            fnt = font_giant if is_power else font_xl
            col = (239, 68, 68, 255) if is_power else (255, 255, 255, 255)
            wb = draw.textbbox((0, 0), curr_w, font=fnt, stroke_width=5)
            wx = max(36, (W - (wb[2] - wb[0])) // 2)
            if is_power:
                # Subtle red ghost-blur halo behind power word
                draw.text((wx - 6, cy - 4), curr_w, font=fnt, fill=(220, 38, 38, 95))
                draw.text((wx + 6, cy + 4), curr_w, font=fnt, fill=(220, 38, 38, 95))
            draw.text((wx + 4, cy + 6), curr_w, font=fnt, fill=(0, 0, 0, 230))
            draw.text((wx, cy), curr_w, font=fnt, fill=col, stroke_width=5, stroke_fill=(0, 0, 0, 255))

    # 1b. Batch 3 Noir 1-Second Cinema Title Card (white -> blood red on pure black)
    if pkg.edit_archetype == "noir_commentary_percussion" and f_idx < 28:
        pil_black = Image.new("RGBA", (W, H), (0, 0, 0, 255))
        d_blk = ImageDraw.Draw(pil_black)
        t_str = pkg.player_name.upper()[:24]
        tb = d_blk.textbbox((0, 0), t_str, font=font_giant, stroke_width=4)
        tx = max(36, (W - (tb[2] - tb[0])) // 2)
        ty = (H - (tb[3] - tb[1])) // 2
        t_col = (220, 38, 38, 255) if f_idx >= 14 else (245, 245, 245, 255)
        d_blk.text((tx, ty), t_str, font=font_giant, fill=t_col, stroke_width=4, stroke_fill=(0, 0, 0, 255))
        return cv2.cvtColor(np.array(pil_black.convert("RGB")), cv2.COLOR_RGB2BGR)

    # 1c. Batch 3 One-Word Flip ('Clutch??' white pre-drop -> 'Clutch!!' bold yellow post-drop)
    if pkg.edit_archetype == "one_word_flip":
        base_w = (flip_word or "CLUTCH").capitalize()
        label = f"{base_w}??" if is_pre_drop else f"{base_w}!!"
        col = (255, 255, 255, 245) if is_pre_drop else (250, 204, 21, 255)
        fnt = font_xl if is_pre_drop else font_giant
        lb = draw.textbbox((0, 0), label, font=fnt, stroke_width=4)
        lx = max(36, (W - (lb[2] - lb[0])) // 2)
        ly = int(H * 0.44) if not getattr(pkg, "preserve_scorebar", False) else int(H * 0.24)
        draw.text((lx + 4, ly + 6), label, font=fnt, fill=(0, 0, 0, 225))
        draw.text((lx, ly), label, font=fnt, fill=col, stroke_width=4, stroke_fill=(0, 0, 0, 255))

    # 2. 2-Act Contrast Flip (Hardik edit style: white 'EGO?' before drop -> crimson red 'EGO.' after drop!)
    elif pkg.edit_archetype == "ego_flip" and flip_word:
        label = f"{flip_word}?" if is_pre_drop else f"{flip_word}."
        col = (255, 255, 255, 245) if is_pre_drop else (239, 68, 68, 255)
        fnt = font_xl if is_pre_drop else font_giant
        lb = draw.textbbox((0, 0), label, font=fnt, stroke_width=4)
        lx = max(36, (W - (lb[2] - lb[0])) // 2)
        ly = int(H * 0.10)
        draw.text((lx + 4, ly + 6), label, font=fnt, fill=(0, 0, 0, 225))
        draw.text((lx, ly), label, font=fnt, fill=col, stroke_width=4, stroke_fill=(0, 0, 0, 255))

    # 3. Pressure / Context hook box during buildup (0..drop_frame)
    elif pkg.edit_archetype == "pressure_innings" and pkg.hook_context_lines and is_pre_drop:
        bx, by = 64, H - 560
        draw.text((bx + 3, by + 3), "PRESSURE:", font=font_lg, fill=(0, 0, 0, 230))
        draw.text((bx, by), "PRESSURE:", font=font_lg, fill=(239, 68, 68, 255))
        for i, line in enumerate(pkg.hook_context_lines[:3]):
            yy = by + 64 + i * 48
            txt = f"- {line}"
            draw.text((bx + 2, yy + 2), txt, font=font_md, fill=(0, 0, 0, 225))
            draw.text((bx, yy), txt, font=font_md, fill=(255, 255, 255, 245))

    # 4. Bold upper-third viral edit headline (clean safe zone at 15% height so face/helmet stays 100% clear)
    elif pkg.center_title:
        title = pkg.center_title.upper()[:28]
        bbox = draw.textbbox((0, 0), title, font=font_xl, stroke_width=4)
        tw = bbox[2] - bbox[0]
        tx = max(36, (W - tw) // 2)
        ty = int(H * 0.10)
        draw.text((tx + 4, ty + 6), title, font=font_xl, fill=(0, 0, 0, 220))
        draw.text(
            (tx, ty),
            title,
            font=font_xl,
            fill=(250, 204, 21, 255) if on_beat_pulse else (255, 255, 255, 250),
            stroke_width=4,
            stroke_fill=(0, 0, 0, 255),
        )

    # 5. Siraj-style 1-line Bottom Aura/Stat Context (pinned cleanly above watermark)
    if aura_line and (not is_pre_drop or pkg.edit_archetype != "pressure_innings"):
        # Wrap into max 2 crisp lines
        a_words = aura_line.split()
        mid = max(1, len(a_words) // 2)
        lines = [" ".join(a_words[:mid]), " ".join(a_words[mid:])] if len(aura_line) > 42 else [aura_line]
        base_y = H - 235
        # Subtle dark pill backdrop so bottom aura stat stays 100% crisp even over white Test jerseys
        max_w = max((draw.textbbox((0, 0), ln, font=font_aura, stroke_width=3)[2] - draw.textbbox((0, 0), ln, font=font_aura, stroke_width=3)[0]) for ln in lines[:2])
        pill_x1 = max(28, (W - max_w) // 2 - 22)
        pill_x2 = min(W - 28, (W + max_w) // 2 + 22)
        pill_y1 = base_y - 10
        pill_y2 = base_y + len(lines[:2]) * 38 + 8
        draw.rounded_rectangle([(pill_x1, pill_y1), (pill_x2, pill_y2)], radius=16, fill=(8, 10, 16, 175))
        for li, ln in enumerate(lines[:2]):
            ab = draw.textbbox((0, 0), ln, font=font_aura, stroke_width=3)
            ax = max(44, (W - (ab[2] - ab[0])) // 2)
            ay = base_y + li * 38
            draw.text((ax, ay), ln, font=font_aura, fill=(250, 204, 21, 250) if li == 0 else (255, 255, 255, 250), stroke_width=3, stroke_fill=(0, 0, 0, 255))

    # Subtle clean brand watermark near bottom center
    wm = "@ZERONOISECRICKET"
    wb = draw.textbbox((0, 0), wm, font=font_sm)
    draw.text(((W - (wb[2] - wb[0])) // 2, H - 110), wm, font=font_sm, fill=(255, 255, 255, 210), stroke_width=2, stroke_fill=(0, 0, 0, 200))

    return cv2.cvtColor(np.array(pil_img.convert("RGB")), cv2.COLOR_RGB2BGR)


def _img_to_uri(p: Optional[Path]) -> str:
    if not p or not p.exists():
        return ""
    ext = p.suffix.lower().lstrip(".") or "png"
    mime = "image/jpeg" if ext in ("jpg", "jpeg") else "image/png"
    return f"data:{mime};base64,{base64.b64encode(p.read_bytes()).decode('ascii')}"


def _build_hype_cover_html(
    pkg: HypeEditPackage,
    bg_photo: Optional[Path],
    cutout_photo: Optional[Path],
    extra_photos: Optional[List[Path]] = None,
) -> str:
    """Renders 1 of 6 viral 1080x1920 cover posters modeled on real multi-million-view cricket hype covers."""
    bg_u = _img_to_uri(bg_photo)
    cut_u = _img_to_uri(cutout_photo or bg_photo)
    extras = [_img_to_uri(p) for p in (extra_photos or []) if p and p.exists()]
    if not extras and bg_u:
        extras = [bg_u]
    while len(extras) < 3 and bg_u:
        extras.append(extras[-1])

    hl = html.escape(pkg.cover_headline.upper())
    sub = html.escape((pkg.cover_subline or pkg.player_name).upper())
    player = html.escape(pkg.player_name.upper())
    style = pkg.cover_style

    # 1. GTA MISSION PASSED! Stat Poster (inspired by 1000293418.jpg)
    if style == "gta_mission_passed":
        stats_html = "".join(
            f'<div class="stat-line">{html.escape(s)}</div>'
            for s in (pkg.stat_lines[:4] or [f"PLAYER: {pkg.player_name.upper()}", "MODE: UNSTOPPABLE", "IMPACT: MATCH WINNER"])
        )
        return f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
*{{box-sizing:border-box;margin:0;padding:0}}
body{{width:1080px;height:1920px;background:#120E0A;font-family:Impact,'Arial Black',sans-serif;position:relative;overflow:hidden;color:#fff}}
.bg-face{{position:absolute;top:40px;right:-40px;width:920px;height:1280px;background:url('{bg_u}') center top/cover no-repeat;opacity:0.55;filter:contrast(1.15) saturate(1.1);mask-image:linear-gradient(to bottom,rgba(0,0,0,1) 55%,rgba(0,0,0,0) 98%);-webkit-mask-image:linear-gradient(to bottom,rgba(0,0,0,1) 55%,rgba(0,0,0,0) 98%)}}
.vignette{{position:absolute;inset:0;background:radial-gradient(circle at 60% 30%,transparent 18%,#0B0907 85%)}}
.mission{{position:absolute;top:880px;left:0;right:0;text-align:center;font-size:108px;letter-spacing:2px;color:#F59E0B;text-shadow:0 8px 0 #000,0 16px 36px rgba(0,0,0,0.95);z-index:4}}
.cut{{position:absolute;bottom:0;left:-30px;width:680px;height:1120px;z-index:5;display:flex;align-items:flex-end}}
.cut img{{max-height:1120px;max-width:680px;object-fit:contain;filter:drop-shadow(0 18px 36px rgba(0,0,0,0.95))}}
.card{{position:absolute;bottom:250px;right:56px;width:480px;z-index:6;text-align:right}}
.pname{{font-size:74px;line-height:0.95;color:#FBBF24;text-shadow:0 6px 18px #000;margin-bottom:24px}}
.stat-line{{font-family:'DejaVu Sans',Arial,sans-serif;font-weight:800;font-style:italic;font-size:34px;line-height:1.45;color:#F8FAFC;text-shadow:0 4px 12px #000}}
.play-btn{{display:inline-block;margin-top:34px;border:3px solid rgba(255,255,255,0.45);padding:12px 34px;border-radius:10px;font-size:28px;letter-spacing:3px;color:rgba(255,255,255,0.75)}}
.wm{{position:absolute;bottom:48px;width:100%;text-align:center;font-size:26px;letter-spacing:5px;color:rgba(255,255,255,0.65);z-index:8}}
</style></head><body>
  <div class="bg-face"></div><div class="vignette"></div>
  <div class="mission">MISSION PASSED!</div>
  <div class="cut"><img src="{cut_u}"/></div>
  <div class="card"><div class="pname">{player}</div>{stats_html}<div class="play-btn">PLAY AGAIN</div></div>
  <div class="wm">@ZERONOISECRICKET</div>
</body></html>"""

    # 2. GTA RED TRIPTYCH POSTER (inspired by 1000293429.jpg - 3M views)
    if style == "gta_red_triptych":
        p1, p2, p3 = extras[0], extras[1], extras[2]
        return f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
*{{box-sizing:border-box;margin:0;padding:0}}
body{{width:1080px;height:1920px;background:radial-gradient(circle at 50% 40%,#DC2626 0%,#991B1B 65%,#5C0A0A 100%);font-family:Impact,'Arial Black',sans-serif;position:relative;overflow:hidden}}
.panels{{position:absolute;top:170px;left:70px;right:70px;height:940px;display:flex;gap:28px;align-items:center;justify-content:center;z-index:2}}
.panel{{background:#000;border:12px solid #000;box-shadow:14px 14px 0 #FFFFFF,0 24px 48px rgba(0,0,0,0.65);overflow:hidden;transform:skewY(-3deg)}}
.p1{{width:260px;height:640px;margin-top:40px}}.p2{{width:340px;height:860px}}.p3{{width:250px;height:620px;margin-top:-40px}}
.panel img{{width:100%;height:100%;object-fit:cover;object-position:top center;filter:contrast(1.15)}}
.cut{{position:absolute;bottom:140px;left:0;right:0;height:1180px;display:flex;justify-content:center;align-items:flex-end;z-index:5}}
.cut img{{max-height:1180px;max-width:980px;object-fit:contain;filter:drop-shadow(0 28px 46px rgba(0,0,0,0.88))}}
.title-bar{{position:absolute;top:52px;width:100%;text-align:center;font-size:66px;letter-spacing:4px;color:#FFF;text-shadow:0 6px 18px rgba(0,0,0,0.8);z-index:6}}
.wm{{position:absolute;bottom:54px;width:100%;text-align:center;font-size:34px;letter-spacing:8px;color:#FFF;z-index:6}}
</style></head><body>
  <div class="title-bar">{hl}</div>
  <div class="panels">
    <div class="panel p1"><img src="{p1}"/></div>
    <div class="panel p2"><img src="{p2}"/></div>
    <div class="panel p3"><img src="{p3}"/></div>
  </div>
  <div class="cut"><img src="{cut_u}"/></div>
  <div class="wm">─── @ZERONOISECRICKET ───</div>
</body></html>"""

    # 3. VENOM METALLIC BEHIND-PLAYER POSTER (inspired by 1000293428.jpg - 2.2M views)
    if style == "venom_metallic":
        return f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
*{{box-sizing:border-box;margin:0;padding:0}}
body{{width:1080px;height:1920px;background:radial-gradient(circle at 50% 35%,#262626 0%,#0A0A0A 72%);font-family:Impact,'Arial Black',sans-serif;position:relative;overflow:hidden}}
.metal{{position:absolute;top:240px;left:24px;right:24px;text-align:center;font-size:210px;line-height:0.9;letter-spacing:4px;background:linear-gradient(180deg,#FFFFFF 0%,#94A3B8 45%,#1E293B 52%,#E2E8F0 100%);-webkit-background-clip:text;color:transparent;filter:drop-shadow(0 12px 24px rgba(0,0,0,0.95)) drop-shadow(0 0 18px rgba(220,38,38,0.45));z-index:2}}
.cut{{position:absolute;bottom:80px;left:0;right:0;height:1380px;display:flex;justify-content:center;align-items:flex-end;z-index:4}}
.cut img{{max-height:1380px;max-width:1020px;object-fit:contain;filter:drop-shadow(0 28px 50px rgba(0,0,0,0.95))}}
.sub{{position:absolute;bottom:140px;width:100%;text-align:center;font-size:44px;letter-spacing:6px;color:#EF4444;text-shadow:0 4px 16px #000;z-index:6}}
.wm{{position:absolute;bottom:56px;width:100%;text-align:center;font-size:26px;letter-spacing:5px;color:rgba(255,255,255,0.6);z-index:6}}
</style></head><body>
  <div class="metal">{hl}</div>
  <div class="cut"><img src="{cut_u}"/></div>
  <div class="sub">{sub}</div>
  <div class="wm">@ZERONOISECRICKET</div>
</body></html>"""

    # 4. DOMINANCE B&W VERTICAL STRIPS (inspired by 1000293424.jpg - 1.5M views)
    if style == "dominance_bw_strips":
        p1, p2, p3 = extras[0], extras[1], extras[2]
        return f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
*{{box-sizing:border-box;margin:0;padding:0}}
body{{width:1080px;height:1920px;background:linear-gradient(160deg,#081A22 0%,#05090E 65%,#1A0E0C 100%);font-family:Impact,'Arial Black',sans-serif;position:relative;overflow:hidden;color:#FFF}}
.top-hl{{position:absolute;top:170px;width:100%;text-align:center;font-size:120px;letter-spacing:8px;color:#FFF;text-shadow:0 10px 30px rgba(0,0,0,0.9)}}
.top-sub{{position:absolute;top:310px;width:100%;text-align:center;font-size:30px;letter-spacing:14px;color:#94A3B8}}
.strips{{position:absolute;top:430px;left:90px;right:90px;height:1120px;display:flex;gap:14px}}
.strip{{flex:1;border-left:5px solid #FFF;border-right:5px solid #FFF;overflow:hidden;background:#0F172A}}
.strip img{{width:100%;height:100%;object-fit:cover;object-position:top center;filter:grayscale(100%) contrast(1.28)}}
.wm{{position:absolute;bottom:70px;width:100%;text-align:center;font-size:28px;letter-spacing:8px;color:rgba(255,255,255,0.7)}}
</style></head><body>
  <div class="top-hl">{hl}</div>
  <div class="top-sub">{sub}</div>
  <div class="strips">
    <div class="strip"><img src="{p1}"/></div>
    <div class="strip"><img src="{p2}"/></div>
    <div class="strip"><img src="{p3}"/></div>
  </div>
  <div class="wm">★ @ZERONOISECRICKET ★</div>
</body></html>"""

    # 5. COMIC POP-ART PANELS (inspired by 1000293419.jpg - 2.2M views)
    if style == "comic_panels":
        p1, p2, p3 = extras[0], extras[1], extras[2]
        return f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
*{{box-sizing:border-box;margin:0;padding:0}}
body{{width:1080px;height:1920px;background:#111;font-family:Impact,'Arial Black',sans-serif;position:relative;overflow:hidden}}
.stack{{position:absolute;inset:-40px;display:flex;flex-direction:column;gap:20px;transform:rotate(-3deg)}}
.band{{flex:1;border-top:14px solid #000;border-bottom:14px solid #000;position:relative;overflow:hidden}}
.b1{{background:radial-gradient(circle,#38BDF8,#1D4ED8)}}
.b2{{background:radial-gradient(circle,#FDE047,#EA580C)}}
.b3{{background:radial-gradient(circle,#F87171,#B91C1C)}}
.band img{{width:100%;height:100%;object-fit:cover;object-position:top center;mix-blend-mode:multiply;filter:contrast(1.35) saturate(1.3)}}
.banner{{position:absolute;top:840px;left:60px;right:60px;background:#FACC15;border:10px solid #000;box-shadow:14px 14px 0 #000;padding:24px 32px;text-align:center;z-index:6;transform:rotate(-2deg)}}
.bhl{{font-size:88px;color:#111;letter-spacing:2px;line-height:1.0}}
.bsub{{font-size:34px;color:#DC2626;letter-spacing:4px;margin-top:8px}}
.wm{{position:absolute;bottom:48px;width:100%;text-align:center;font-size:28px;letter-spacing:6px;color:#FFF;text-shadow:0 4px 10px #000;z-index:8}}
</style></head><body>
  <div class="stack">
    <div class="band b1"><img src="{p1}"/></div>
    <div class="band b2"><img src="{p2}"/></div>
    <div class="band b3"><img src="{p3}"/></div>
  </div>
  <div class="banner"><div class="bhl">{hl}</div><div class="bsub">{sub}</div></div>
  <div class="wm">@ZERONOISECRICKET</div>
</body></html>"""

    # 6. DEFAULT: TEXT-BEHIND-PLAYER NEON POSTER (inspired by 1000293425.jpg 2.4M & 1000293420.jpg 1.5M)
    return f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
*{{box-sizing:border-box;margin:0;padding:0}}
body{{width:1080px;height:1920px;background:#070B14;font-family:Impact,'Arial Black',sans-serif;position:relative;overflow:hidden}}
.bg{{position:absolute;inset:0;background:url('{bg_u}') center/cover no-repeat;filter:blur(10px) brightness(0.45) contrast(1.25);transform:scale(1.1)}}
.vignette{{position:absolute;inset:0;background:linear-gradient(180deg,rgba(7,11,20,0.45) 0%,rgba(7,11,20,0.12) 45%,rgba(7,11,20,0.92) 95%)}}
.behind-hl{{position:absolute;top:430px;left:28px;right:28px;text-align:center;font-size:196px;line-height:0.88;letter-spacing:3px;color:#CCFBF1;text-shadow:0 0 36px rgba(94,234,212,0.55),0 14px 32px rgba(0,0,0,0.85);z-index:2}}
.cut{{position:absolute;bottom:90px;left:0;right:0;height:1360px;display:flex;justify-content:center;align-items:flex-end;z-index:4}}
.cut img{{max-height:1360px;max-width:1020px;object-fit:contain;filter:drop-shadow(0 0 28px rgba(0,0,0,0.9)) drop-shadow(0 28px 44px rgba(0,0,0,0.95))}}
.sub{{position:absolute;bottom:148px;width:100%;text-align:center;font-size:44px;letter-spacing:6px;color:#F87171;text-shadow:0 0 24px rgba(239,68,68,0.8),0 4px 12px #000;z-index:6}}
.wm{{position:absolute;bottom:56px;width:100%;text-align:center;font-size:26px;letter-spacing:5px;color:rgba(255,255,255,0.68);z-index:6}}
</style></head><body>
  <div class="bg"></div><div class="vignette"></div>
  <div class="behind-hl">{hl}</div>
  <div class="cut"><img src="{cut_u}"/></div>
  <div class="sub">{sub}</div>
  <div class="wm">@ZERONOISECRICKET</div>
</body></html>"""


def _render_hype_cover_png(
    pkg: HypeEditPackage,
    bg_photo: Optional[Path],
    cutout_photo: Optional[Path],
    out_png: Path,
    extra_photos: Optional[List[Path]] = None,
) -> Path:
    html_str = _build_hype_cover_html(pkg, bg_photo, cutout_photo, extra_photos=extra_photos)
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


def _load_clip_frame_banks(clip_paths: List[Path], max_frames_per_clip: int = 260) -> List[List[np.ndarray]]:
    """Loads clean frame banks from multiple verified clips so beat cuts jump to genuinely different shots/angles."""
    banks: List[List[np.ndarray]] = []
    for cp in clip_paths:
        cap = cv2.VideoCapture(str(cp))
        frames: List[np.ndarray] = []
        # Skip first 1.5s of clip to avoid intros/watermarks when clip is long enough
        total_f = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
        if total_f > 180:
            cap.set(cv2.CAP_PROP_POS_FRAMES, 45)
        while len(frames) < max_frames_per_clip:
            ok, fr = cap.read()
            if not ok:
                break
            frames.append(fr)
        cap.release()
        if len(frames) >= 24:
            banks.append(frames)
    return banks


def produce_hype_or_podcast_reel(
    live_items: List[RawFeedItem],
    trends: TrendBrief,
    work_dir: Path,
) -> Tuple[Path, Path, HypeEditPackage]:
    work_dir.mkdir(parents=True, exist_ok=True)
    pkg = plan_hype_or_podcast_edit(live_items, trends)

    raw_audio_mp3, track_name = fetch_real_mood_audio(pkg.mood, work_dir)
    if not raw_audio_mp3:
        raise RuntimeError("No real mood-matched audio could be downloaded (synthetic audio strictly forbidden).")

    verified_clips = download_verified_clips(pkg.clip_queries, pkg.player_name, pkg.mode, work_dir, max_clips=None)
    if not verified_clips:
        print(f"[Hype Studio v2.0] Video hosts blocked/empty for {pkg.player_name} — activating Kinetic Multi-Photo Action Engine!", flush=True)

    # Fetch 2-3 verified player photos + rembg cutout for Mask-Off drop & 6 Viral Cover Posters
    extra_photos: List[Path] = []
    used_urls: set = set()
    for p_idx, ctx in enumerate(["match action celebration", "batting bowling close up", "india jersey portrait"]):
        pseudo = ClassifiedStory(
            category=StoryCategory.STAT_RECORD,
            badge_label="HYPE",
            context_eyebrow=pkg.player_name.upper(),
            raw_headline=f"{pkg.player_name} {pkg.cover_headline}",
            summary_fact=f"Cinematic cricket edit of {pkg.player_name}.",
            source_domain="Zero Noise Desk",
            player_name=pkg.player_name,
            jersey_context=ctx,
            action_photo_type=ActionPhotoType.MATCH_ACTION,
        )
        ph = download_verified_photo(
            pseudo, work_dir / f"hero_{p_idx}", strict_cricket_only=True, verify_vision=True, exclude_urls=used_urls
        ) or download_verified_photo(
            pseudo, work_dir / f"hero_{p_idx}_broad", strict_cricket_only=False, verify_vision=True, exclude_urls=used_urls
        )
        if ph and ph.exists():
            extra_photos.append(ph)
    if not extra_photos and not verified_clips:
        # Final safety net for lesser-known players so Hype Studio never crashes with zero media
        fb_story = ClassifiedStory(
            category=StoryCategory.STAT_RECORD,
            badge_label="HYPE",
            context_eyebrow=pkg.player_name.upper(),
            raw_headline=f"{pkg.player_name} cricket",
            summary_fact=f"Cricket action photo for {pkg.player_name}.",
            source_domain="Zero Noise Desk",
            player_name=pkg.player_name,
            jersey_context="cricket match IPL India",
            action_photo_type=ActionPhotoType.MATCH_ACTION,
        )
        fb_ph = download_verified_photo(
            fb_story, work_dir / "hero_fallback_any", strict_cricket_only=False, verify_vision=False, exclude_urls=used_urls
        )
        if fb_ph and fb_ph.exists():
            extra_photos.append(fb_ph)

    hero_photo = extra_photos[0] if extra_photos else None
    hero_cutout = make_clean_cutout(hero_photo, work_dir / "hero_cutout.png") if hero_photo else None

    final_mp4 = work_dir / "hype_final.mp4"

    if pkg.mode == "podcast_interview" and verified_clips:
        subprocess.run(
            [
                "ffmpeg", "-y",
                "-i", str(verified_clips[0]),
                "-i", str(raw_audio_mp3),
                "-t", "26",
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
        target_dur = 18.0
        buildup_sec = 4.2
        # Optional REAL original movie / web-series / podcast dialogue ONLY when it genuinely fits (ZERO AI TTS!)
        use_orig_dlg = bool(getattr(pkg, "use_original_dialogue", False))
        orig_dlg_query = str(getattr(pkg, "original_dialogue_query", "") or "").strip()
        dialogue_mp3 = (
            fetch_original_dialogue_clip(orig_dlg_query, pkg.mood, work_dir)
            if (use_orig_dlg and orig_dlg_query)
            else None
        )
        if not dialogue_mp3:
            pkg.dialogue_line = ""
            pkg.dialogue_power_word = ""
        mastered_audio = prepare_edited_audio(
            raw_audio_mp3,
            work_dir,
            treatment=pkg.audio_treatment,
            duration_sec=target_dur,
            buildup_sec=buildup_sec,
            clip_audio_src=verified_clips[0] if verified_clips else None,
            commentary_intro=(pkg.edit_archetype in ("commentary_drop", "stump_mic_drop", "noir_commentary_percussion") and bool(verified_clips)),
            dialogue_audio=dialogue_mp3,
            muffled_intro_sec=float(getattr(pkg, "muffled_intro_sec", 0.0) or 0.0),
            keep_match_ambience=bool(getattr(pkg, "keep_match_ambience", True)),
            echo_outro_sec=float(getattr(pkg, "echo_outro_sec", 2.5) or 2.5),
        )
        beats = detect_beat_timestamps(mastered_audio, max_duration=target_dur)
        banks = _load_clip_frame_banks(verified_clips) if verified_clips else []

        # Strict Hype Edit Media Rule (v2.0):
        # 1) Prefer real video clips FIRST (up to 4 distinct clips).
        # 2) ONLY if zero clips were found, fall back to AT MOST 1 distinct image per Hype Edit (NEVER reuse the same image twice!).
        if not banks and extra_photos:
            single_ph = extra_photos[0]
            img_bgr = cv2.imread(str(single_ph))
            if img_bgr is not None:
                photo_bank: List[np.ndarray] = []
                total_fb = int(target_dur * FPS)
                for k in range(total_fb):
                    t = k / max(1.0, float(total_fb - 1))
                    z = 1.02 + 0.16 * np.sin(t * np.pi)
                    sx = int((t - 0.5) * 48)
                    photo_bank.append(_fit_9x16(img_bgr, zoom=float(z), shake_x=sx, shake_y=0))
                if photo_bank:
                    banks.append(photo_bank)
        if not banks:
            raise RuntimeError(f"No verified video clips or action photos found for {pkg.player_name}")

        cutout_img = Image.open(hero_cutout).convert("RGBA") if hero_cutout and hero_cutout.exists() else None
        total_out_frames = int(target_dur * FPS)
        drop_frame = int(buildup_sec * FPS)

        silent_mp4 = work_dir / "hype_silent.mp4"
        writer = cv2.VideoWriter(str(silent_mp4), cv2.VideoWriter_fourcc(*"mp4v"), FPS, (W, H))

        beat_frames = sorted({int(b * FPS) for b in beats if int(b * FPS) >= drop_frame})
        if not beat_frames:
            beat_frames = list(range(drop_frame, total_out_frames, 24))
        beat_set = set(beat_frames)
        # Pick a climax beat ~60% through the edit for a second kinetic Mask-Off flash accent
        climax_beat = beat_frames[len(beat_frames) // 2] if len(beat_frames) >= 4 else -999
        bank_idx = 0
        cut_count = 0
        cursors = [0.0 for _ in banks]

        # Strict No-Reuse Clip Schedule: every distinct clip plays AT MOST ONCE (monotonic 0 -> 1 -> ... -> N-1), NEVER looping back!
        clip_switch_frames: set = set()
        if len(banks) > 1:
            post_drop_len = max(1, total_out_frames - drop_frame)
            for k in range(1, len(banks)):
                ideal_f = drop_frame + int((k - 1) * post_drop_len / max(1, len(banks) - 1)) if k > 1 else drop_frame
                snapped = min(beat_frames, key=lambda bf: abs(bf - ideal_f)) if beat_frames else ideal_f
                clip_switch_frames.add(snapped)

        for f_idx in range(total_out_frames):
            if f_idx in beat_set:
                cut_count += 1
            if f_idx in clip_switch_frames and bank_idx + 1 < len(banks):
                bank_idx += 1

            prev_beat = max((bf for bf in beat_frames if bf <= f_idx), default=drop_frame)
            next_beat = min((bf for bf in beat_frames if bf > f_idx), default=total_out_frames + 99)
            frames_since_beat = f_idx - prev_beat
            frames_to_next = next_beat - f_idx
            is_pre_drop = f_idx < drop_frame
            trans_style = cut_count % 6  # 0: flash_impact, 1: whip_pan_blur, 2: zoom_burst, 3: rgb_glitch_split, 4: half_screen_light_wipe, 5: negative_strip_flash

            rgb_shift = 0
            whip_v = False
            half_wipe_prog = 0.0
            neg_strip = False
            if is_pre_drop:
                # Smooth cinematic slow-mo buildup accelerating right into the bass drop
                buildup_prog = f_idx / max(1, drop_frame)
                speed = 0.45 if frames_to_next > 8 else 2.2
                zoom = 1.02 + buildup_prog * 0.10 + (0.08 if (drop_frame - f_idx) <= 4 else 0.0)
                flash = 0.95 if (drop_frame - f_idx) <= 2 else 0.0
                whip = (drop_frame - f_idx) <= 3
                sx, sy = 0, 0
            elif 0 <= frames_since_beat <= 4:
                # Beat-cut transition + impact velocity snap!
                speed = 2.8
                if trans_style == 0:  # flash_impact
                    zoom = 1.18 - frames_since_beat * 0.03
                    flash = max(0.0, (4 - frames_since_beat) / 4.2)
                    whip = frames_since_beat <= 1
                    sx, sy = int(np.sin(f_idx * 3.1) * 16), int(np.cos(f_idx * 2.7) * 12)
                elif trans_style == 1:  # whip_pan_blur
                    zoom = 1.12
                    flash = 0.25 if frames_since_beat == 0 else 0.0
                    whip = frames_since_beat <= 2
                    whip_v = (cut_count % 2 == 1)
                    sx = int((4 - frames_since_beat) * 26 * (1 if cut_count % 2 == 0 else -1))
                    sy = 0
                elif trans_style == 2:  # zoom_burst
                    zoom = 1.24 - frames_since_beat * 0.045
                    flash = 0.35 if frames_since_beat == 0 else 0.0
                    whip = False
                    sx, sy = 0, 0
                elif trans_style == 3:  # rgb_glitch_split
                    zoom = 1.15 - frames_since_beat * 0.025
                    flash = 0.4 if frames_since_beat == 0 else 0.0
                    whip = False
                    rgb_shift = max(0, (3 - frames_since_beat) * 6)
                    sx, sy = int(np.sin(f_idx * 4.5) * 14), 0
                elif trans_style == 4:  # half_screen_light_wipe
                    zoom = 1.12
                    flash = 0.2 if frames_since_beat == 0 else 0.0
                    whip = False
                    half_wipe_prog = (frames_since_beat + 1) / 5.0
                    sx, sy = 0, 0
                else:  # negative_strip_flash (brief 2-frame inverted X-ray strip on snare hit!)
                    zoom = 1.16 - frames_since_beat * 0.025
                    flash = 0.3 if frames_since_beat == 0 else 0.0
                    whip = False
                    neg_strip = frames_since_beat <= 1
                    sx, sy = int(np.sin(f_idx * 3.8) * 10), 0
            elif frames_to_next <= 5:
                # Velocity speed-ramp UP slamming straight into the next beat!
                ramp = (6 - frames_to_next) / 5.0
                speed = 1.8 + ramp * 1.6
                zoom = 1.04 + ramp * 0.12
                flash = 0.0
                whip = frames_to_next <= 1
                sx, sy = 0, 0
            else:
                # Dramatic velocity slow-mo glide between beats so iconic shots breathe!
                speed = 0.28 if pkg.edit_archetype == "signature_shot_loop" else (0.36 if pkg.edit_archetype != "shots_compilation" else 0.55)
                zoom = 1.04
                flash = 0.0
                whip = False
                sx, sy = 0, 0

            active_bank = banks[bank_idx]
            cursors[bank_idx] = (cursors[bank_idx] + speed) % len(active_bank)
            base = _fit_9x16(
                active_bank[int(cursors[bank_idx])],
                zoom=zoom,
                shake_x=sx,
                shake_y=sy,
                whip_blur=whip,
                whip_vertical=whip_v,
                preserve_scorebar=bool(getattr(pkg, "preserve_scorebar", False)),
            )
            if rgb_shift > 0:
                base = _apply_rgb_glitch_split(base, shift_px=rgb_shift)
            if half_wipe_prog > 0.01:
                base = _apply_half_screen_light_wipe(base, progress=half_wipe_prog, from_left=(cut_count % 2 == 0))
            if neg_strip:
                base = _apply_negative_strip_flash(base, band_top_ratio=0.0 if cut_count % 2 == 0 else 0.36)

            # Contrast-comeback flips to B&W; dialogue_drop/ego_flip use unified moody olive/charcoal film grade
            cg_mode = str(getattr(pkg, "color_grade", "auto") or "auto")
            sepia_now = (cg_mode == "sepia_noir") or (pkg.edit_archetype == "noir_commentary_percussion")
            cool_film_now = (cg_mode == "cool_desat_film") or (pkg.edit_archetype == "stump_mic_drop")
            bw_now = (pkg.edit_archetype == "contrast_comeback") and (not is_pre_drop) and not sepia_now
            warm_now = pkg.edit_archetype in ("emotional_montage", "shots_compilation", "signature_shot_loop")
            film_now = pkg.edit_archetype in ("dialogue_drop", "ego_flip")
            leak_now = 0.65 if (cool_film_now and not is_pre_drop and 0 <= frames_since_beat <= 6) else 0.0
            graded = _moody_grade(
                base,
                flash=flash,
                bw_mode=bw_now,
                warm_mode=warm_now,
                film_moody=film_now,
                sepia_noir=sepia_now,
                cool_desat_film=cool_film_now,
                light_leak=leak_now,
            )

            # Signature Mask-Off cutout drop right on the main drop (24 frames) + brief climax beat flash (12 frames)
            if cutout_img is not None and pkg.edit_archetype not in ("one_word_flip", "stump_mic_drop", "signature_shot_loop", "noir_commentary_percussion"):
                if drop_frame <= f_idx < drop_frame + 24:
                    prog = (f_idx - drop_frame) / 14.0
                    pulse = 1.0 + (0.04 if (f_idx - drop_frame) < 5 else 0.0)
                    graded = _overlay_mask_off_cutout(graded, cutout_img, slide_progress=prog, pulse=pulse)
                elif climax_beat <= f_idx < climax_beat + 12:
                    prog = (f_idx - climax_beat) / 8.0
                    graded = _overlay_mask_off_cutout(graded, cutout_img, slide_progress=prog, pulse=1.03)

            graded = _draw_video_overlays(graded, f_idx, drop_frame, pkg, on_beat_pulse=(not is_pre_drop and 0 <= frames_since_beat <= 3))

            # Batch 3 Fade-to-Black Echo Outro (video fades smoothly to black while audio echoes out)
            echo_frames = max(20, min(90, int(float(getattr(pkg, "echo_outro_sec", 2.5) or 2.5) * FPS)))
            fade_start = total_out_frames - echo_frames
            if f_idx >= fade_start:
                alpha = max(0.0, 1.0 - (f_idx - fade_start) / max(1.0, float(min(30, echo_frames))))
                graded = (graded.astype(np.float32) * alpha).astype(np.uint8)

            writer.write(graded)
        writer.release()

        subprocess.run(
            [
                "ffmpeg", "-y",
                "-i", str(silent_mp4),
                "-i", str(mastered_audio),
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", "30",
                "-c:a", "aac", "-b:a", "192k", "-shortest",
                str(final_mp4),
            ],
            check=True,
            capture_output=True,
        )

    cover_png = _render_hype_cover_png(pkg, hero_photo, hero_cutout, work_dir / "hype_cover.png", extra_photos=extra_photos)
    print(f"[Hype Studio v2.0] Rendered {pkg.edit_archetype} ({pkg.cover_style}) for {pkg.player_name} | track: {track_name}", flush=True)
    return final_mp4, cover_png, pkg
