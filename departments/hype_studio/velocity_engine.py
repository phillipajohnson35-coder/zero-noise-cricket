"""
Zero Noise Cricket v2.5 — Dept 4C: Multi-Clip Beat-Sync Velocity Engine & 6 Viral Cover Poster Studio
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
)
from departments.hype_studio.clip_scout import download_verified_clips, plan_hype_or_podcast_edit


W, H, FPS = 1080, 1920, 30


def _moody_grade(frame_bgr: np.ndarray, flash: float = 0.0, bw_mode: bool = False, warm_mode: bool = False) -> np.ndarray:
    """Applies high-contrast moody Instagram edit color grade, B&W contrast flip, or warm nostalgia grade + beat flash."""
    f = frame_bgr.astype(np.float32)
    if bw_mode:
        gray = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2GRAY).astype(np.float32)
        gray = np.clip((gray - 128.0) * 1.38 + 115.0, 0, 255)
        f = np.stack([gray, gray, gray], axis=-1)
    elif warm_mode:
        f = np.clip((f - 128.0) * 1.12 + 124.0, 0, 255)
        f[:, :, 2] = np.clip(f[:, :, 2] * 1.09, 0, 255)
        f[:, :, 1] = np.clip(f[:, :, 1] * 1.03, 0, 255)
        f[:, :, 0] = np.clip(f[:, :, 0] * 0.94, 0, 255)
    else:
        f = np.clip((f - 128.0) * 1.18 + 118.0, 0, 255)
        f[:, :, 0] = np.clip(f[:, :, 0] * 1.07, 0, 255)  # Cool shadows
        f[:, :, 2] = np.clip(f[:, :, 2] * 1.04, 0, 255)  # Warm highlights
    if flash > 0.01:
        f = np.clip(f + flash * 135.0, 0, 255)
    return f.astype(np.uint8)


def _fit_9x16(frame_bgr: np.ndarray, zoom: float = 1.0, shake_x: int = 0, shake_y: int = 0, whip_blur: bool = False) -> np.ndarray:
    fh, fw = frame_bgr.shape[:2]
    scale = max(W / fw, H / fh) * zoom
    nw, nh = int(fw * scale), int(fh * scale)
    resized = cv2.resize(frame_bgr, (nw, nh), interpolation=cv2.INTER_LINEAR)
    cx = max(0, min(nw - W, (nw - W) // 2 + shake_x))
    cy = max(0, min(nh - H, (nh - H) // 2 + shake_y))
    crop = resized[cy : cy + H, cx : cx + W]
    if whip_blur:
        crop = cv2.GaussianBlur(crop, (21, 5), 0)
    return crop


def _overlay_mask_off_cutout(bg_bgr: np.ndarray, cutout_rgba: Image.Image, slide_progress: float) -> np.ndarray:
    """Renders the signature Instagram 'Mask-Off' freeze-frame cutout sliding over darkened blurred bg."""
    dark_bg = cv2.GaussianBlur(bg_bgr, (31, 31), 0)
    dark_bg = (dark_bg.astype(np.float32) * 0.32).astype(np.uint8)
    pil_bg = Image.fromarray(cv2.cvtColor(dark_bg, cv2.COLOR_BGR2RGB)).convert("RGBA")

    cw, ch = cutout_rgba.size
    target_h = int(H * 0.72)
    target_w = int(cw * (target_h / max(1, ch)))
    cut_resized = cutout_rgba.resize((target_w, target_h), Image.Resampling.LANCZOS)

    x_pos = int((W - target_w) // 2 + (1.0 - min(1.0, slide_progress)) * 180)
    y_pos = H - target_h - 40
    pil_bg.alpha_composite(cut_resized, dest=(max(-target_w // 2, min(W - 40, x_pos)), max(0, y_pos)))
    return cv2.cvtColor(np.array(pil_bg.convert("RGB")), cv2.COLOR_RGB2BGR)


def _draw_video_overlays(
    frame_bgr: np.ndarray,
    f_idx: int,
    drop_frame: int,
    pkg: HypeEditPackage,
) -> np.ndarray:
    """Adds crisp, minimal viral edit typography: 0-4s pressure context box or clean centered title + subtle watermark."""
    pil_img = Image.fromarray(cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)).convert("RGBA")
    draw = ImageDraw.Draw(pil_img)

    try:
        font_lg = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 48)
        font_md = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 34)
        font_sm = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 24)
    except Exception:
        font_lg = ImageFont.load_default()
        font_md = font_lg
        font_sm = font_lg

    # 1. Pressure / Context hook box during buildup (0..drop_frame)
    if pkg.edit_archetype == "pressure_innings" and pkg.hook_context_lines and f_idx < drop_frame:
        bx, by = 64, H - 560
        draw.text((bx + 2, by + 2), "PRESSURE:", font=font_lg, fill=(0, 0, 0, 210))
        draw.text((bx, by), "PRESSURE:", font=font_lg, fill=(239, 68, 68, 255))
        for i, line in enumerate(pkg.hook_context_lines[:3]):
            yy = by + 64 + i * 48
            txt = f"- {line}"
            draw.text((bx + 2, yy + 2), txt, font=font_md, fill=(0, 0, 0, 220))
            draw.text((bx, yy), txt, font=font_md, fill=(255, 255, 255, 245))
    elif pkg.center_title:
        # Clean centered viral edit caption (like 'THE ABHI-SIX SHARMA!' or 'ONE LAST DANCE IN INDIA!')
        title = pkg.center_title.upper()[:34]
        bbox = draw.textbbox((0, 0), title, font=font_md)
        tw = bbox[2] - bbox[0]
        tx = (W - tw) // 2
        ty = int(H * 0.50)
        draw.text((tx + 3, ty + 3), title, font=font_md, fill=(0, 0, 0, 215))
        draw.text((tx, ty), title, font=font_md, fill=(255, 255, 255, 235))

    # Subtle clean brand watermark near bottom center
    wm = "@ZERONOISECRICKET"
    wb = draw.textbbox((0, 0), wm, font=font_sm)
    draw.text(((W - (wb[2] - wb[0])) // 2, H - 110), wm, font=font_sm, fill=(255, 255, 255, 130))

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

    verified_clips = download_verified_clips(pkg.clip_queries, pkg.player_name, pkg.mode, work_dir, max_clips=3)
    if not verified_clips:
        print(f"[Hype Studio v2.5] Video hosts blocked/empty for {pkg.player_name} — activating Kinetic Multi-Photo Action Engine!", flush=True)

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
        ph = download_verified_photo(pseudo, work_dir / f"hero_{p_idx}", strict_cricket_only=True, verify_vision=True, exclude_urls=used_urls)
        if ph and ph.exists():
            extra_photos.append(ph)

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
        mastered_audio = prepare_edited_audio(
            raw_audio_mp3,
            work_dir,
            treatment=pkg.audio_treatment,
            duration_sec=target_dur,
            buildup_sec=buildup_sec,
            clip_audio_src=verified_clips[0] if verified_clips else None,
            commentary_intro=(pkg.edit_archetype == "commentary_drop" and bool(verified_clips)),
        )
        beats = detect_beat_timestamps(mastered_audio, max_duration=target_dur)
        banks = _load_clip_frame_banks(verified_clips) if verified_clips else []

        # Zero-Failure Kinetic Multi-Photo Fallback: synthesize smooth 30fps pan/zoom motion banks from verified action photos!
        if not banks and extra_photos:
            for p_idx, ph in enumerate(extra_photos):
                img_bgr = cv2.imread(str(ph))
                if img_bgr is None:
                    continue
                ih, iw = img_bgr.shape[:2]
                photo_bank: List[np.ndarray] = []
                for k in range(75):
                    t = k / 74.0
                    z = 1.0 + 0.18 * t
                    sx = int((t - 0.5) * 44 * (1 if p_idx % 2 == 0 else -1))
                    photo_bank.append(_fit_9x16(img_bgr, zoom=z, shake_x=sx, shake_y=0))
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
        beat_set = set(beat_frames)
        bank_idx = 0
        cursors = [0.0 for _ in banks]

        for f_idx in range(total_out_frames):
            # Switch to a DIFFERENT clip/angle right on major post-drop beats!
            if f_idx in beat_set and len(banks) > 1:
                bank_idx = (bank_idx + 1) % len(banks)

            near_beat = min((abs(f_idx - bf) for bf in beat_frames), default=99)
            is_pre_drop = f_idx < drop_frame

            if is_pre_drop:
                # Smooth cinematic slow-mo buildup before the bass drop
                speed = 0.55
                zoom = 1.02 + (f_idx / max(1, drop_frame)) * 0.08
                flash = 0.9 if (drop_frame - f_idx) <= 2 else 0.0
                whip = (drop_frame - f_idx) <= 2
                sx, sy = 0, 0
            elif near_beat <= 3:
                # Velocity snap + white flash + subtle directional blur-zoom whip on beat!
                speed = 2.4
                zoom = 1.15 - (near_beat * 0.025)
                flash = max(0.0, (3 - near_beat) / 3.2)
                whip = near_beat <= 1
                sx = int(np.sin(f_idx * 3.1) * 12)
                sy = int(np.cos(f_idx * 2.7) * 9)
            else:
                speed = 0.48 if pkg.edit_archetype != "shots_compilation" else 0.85
                zoom = 1.04
                flash = 0.0
                whip = False
                sx, sy = 0, 0

            active_bank = banks[bank_idx]
            cursors[bank_idx] = (cursors[bank_idx] + speed) % len(active_bank)
            base = _fit_9x16(active_bank[int(cursors[bank_idx])], zoom=zoom, shake_x=sx, shake_y=sy, whip_blur=whip)

            # Contrast-comeback archetype flips from normal/bright -> gritty high-contrast B&W right on the drop!
            bw_now = (pkg.edit_archetype == "contrast_comeback") and (not is_pre_drop)
            warm_now = pkg.edit_archetype in ("emotional_montage", "shots_compilation")
            graded = _moody_grade(base, flash=flash, bw_mode=bw_now, warm_mode=warm_now)

            # Signature Mask-Off cutout drop right after the main drop (20 frames)
            if cutout_img is not None and drop_frame <= f_idx < drop_frame + 20:
                prog = (f_idx - drop_frame) / 13.0
                graded = _overlay_mask_off_cutout(graded, cutout_img, slide_progress=prog)

            graded = _draw_video_overlays(graded, f_idx, drop_frame, pkg)

            # Clean fade-out on final 20 frames
            if f_idx >= total_out_frames - 20:
                alpha = max(0.0, (total_out_frames - f_idx) / 20.0)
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
    print(f"[Hype Studio v2.5] Rendered {pkg.edit_archetype} ({pkg.cover_style}) for {pkg.player_name} | track: {track_name}", flush=True)
    return final_mp4, cover_png, pkg
