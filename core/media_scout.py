"""
Zero Noise Cricket v2.0 — Context-Locked Real Media & Cutout Scout
Strict rules:
  1. Real cricket photographs only (zero AI-generated image fallbacks).
  2. Action-locked search queries (batting milestone -> bat-raised celebration;
     bowling milestone -> wicket celebration; never Test whites for BBL/IPL).
  3. Hard B&W / archival saturation blocker & minimum resolution check.
  4. Clean rembg player cutout generator for milestone posters.
"""

from __future__ import annotations

import hashlib
import io
import os
import re
import urllib.parse
from pathlib import Path
from typing import List, Optional, Tuple
import requests
from PIL import Image, ImageFilter, ImageStat

from core.schemas import ActionPhotoType, ClassifiedStory


USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
)

BANNED_DOMAINS = (
    "shutterstock.com", "gettyimages.com", "alamy.com", "istockphoto.com",
    "dreamstime.com", "123rf.com", "vecteezy.com", "freepik.com",
    "pinterest.com", "tiktok.com", "wikimedia.org", "wikipedia.org", "wikia.nocookie.net", "fandom.com", "imdb.com", "themoviedb.org", "rottentomatoes.com", "wallpaperaccess.com", "wallpapercave.com", "tenor.com",
)


def build_action_queries(story: ClassifiedStory, qa_hint: str = "") -> List[str]:
    """Builds prioritized, action-locked image queries for a ClassifiedStory."""
    player = story.player_name.strip()
    team = story.team_a.strip()
    jersey = story.jersey_context.strip() or f"{team} {story.tournament_or_format}".strip()
    hint_suffix = f" {qa_hint.strip()}" if qa_hint.strip() else ""

    queries: List[str] = []
    if story.action_photo_type == ActionPhotoType.BATTING_CELEBRATION and player:
        queries.extend([
            f"{player} century celebration raising bat {jersey} cricket{hint_suffix}",
            f"{player} batting celebration helmet off bat raised {team} cricket",
            f"{player} batting celebration fifty hundred {team} cricket",
        ])
    elif story.action_photo_type == ActionPhotoType.BOWLING_CELEBRATION and player:
        queries.extend([
            f"{player} wicket celebration bowling {jersey} cricket{hint_suffix}",
            f"{player} bowling celebration five wicket {team} cricket",
            f"{player} fast bowler celebrating wicket {team} cricket",
        ])
    elif story.action_photo_type == ActionPhotoType.PRESS_CONFERENCE and (story.speaker or player):
        spk = story.speaker or player
        queries.extend([
            f"{spk} press conference cricket{hint_suffix}",
            f"{spk} interview cricket {team}",
        ])
    else:
        # For transfers/captaincies/first-time signings (e.g. Ben Stokes named KKR captain before playing for KKR),
        # ALWAYS fall back to a genuine real cricket/portrait photo of the player in any recent kit.
        subject = player or f"{story.team_a} vs {story.team_b}".strip(" vs")
        queries.extend([
            f"{subject} {jersey} cricket photo{hint_suffix}".strip(),
            f"{subject} cricketer real photo portrait".strip(),
            f"{subject} cricket match press conference photo".strip(),
        ])
    return [re.sub(r"\s+", " ", q).strip() for q in queries if q.strip()]


def search_bing_image_urls(query: str, max_urls: int = 12) -> List[str]:
    url = f"https://www.bing.com/images/search?q={urllib.parse.quote_plus(query)}&form=HDRSC2&first=1"
    try:
        resp = requests.get(url, headers={"User-Agent": USER_AGENT}, timeout=12)
        if resp.status_code != 200:
            return []
        matches = re.findall(r"murl&quot;:&quot;(https?://[^&]+?)&quot;", resp.text)
        out: List[str] = []
        seen = set()
        for raw_u in matches:
            u = urllib.parse.unquote(raw_u)
            low = u.lower()
            if u in seen or any(bad in low for bad in BANNED_DOMAINS):
                continue
            if any(ext in low for ext in (".svg", ".gif", ".ico", "logo", "cartoon", "illustration", "clipart", "vector", "drawing", "sketch", "caricature")):
                continue
            seen.add(u)
            out.append(u)
            if len(out) >= max_urls:
                break
        return out
    except Exception:
        return []


def _is_color_and_high_res(img: Image.Image, min_w: int = 640, min_h: int = 420) -> Tuple[bool, str]:
    w, h = img.size
    if w < min_w or h < min_h:
        return False, f"too_small ({w}x{h})"
    ratio = w / max(1, h)
    if ratio < 0.55 or ratio > 2.4:
        return False, f"bad_aspect ({ratio:.2f})"
    hsv = img.convert("RGB").resize((120, 120)).convert("HSV")
    avg_sat = ImageStat.Stat(hsv).mean[1]
    if avg_sat < 14.0:
        return False, f"grayscale_or_archival (sat={avg_sat:.1f})"
    return True, "ok"


def download_verified_photo(story: ClassifiedStory, out_dir: Path, qa_hint: str = "") -> Optional[Path]:
    """Downloads the first high-res, full-color real cricket photo matching the story."""
    out_dir.mkdir(parents=True, exist_ok=True)
    queries = build_action_queries(story, qa_hint=qa_hint)

    for q in queries:
        urls = search_bing_image_urls(q, max_urls=10)
        for u in urls:
            try:
                r = requests.get(u, headers={"User-Agent": USER_AGENT}, timeout=10)
                if r.status_code != 200 or len(r.content) < 25_000:
                    continue
                img = Image.open(io.BytesIO(r.content))
                ok, _ = _is_color_and_high_res(img)
                if not ok:
                    continue
                digest = hashlib.md5(u.encode("utf-8")).hexdigest()[:10]
                dest = out_dir / f"photo_{digest}.jpg"
                img.convert("RGB").save(dest, format="JPEG", quality=92)
                return dest
            except Exception:
                continue
    return None


def make_clean_cutout(photo_path: Path, out_path: Path, rim_color: Tuple[int, int, int] = (255, 255, 255)) -> Optional[Path]:
    """Generates a transparent PNG player cutout with a crisp rim glow using rembg."""
    try:
        from rembg import remove  # type: ignore

        raw = photo_path.read_bytes()
        cut_bytes = remove(raw)
        cut_img = Image.open(io.BytesIO(cut_bytes)).convert("RGBA")

        # Trim empty transparent padding
        bbox = cut_img.getbbox()
        if not bbox:
            return None
        cut_img = cut_img.crop(bbox)

        # Verify cutout has meaningful foreground area (not empty/tiny)
        alpha = cut_img.split()[3]
        non_empty = sum(1 for px in alpha.getdata() if px > 40)
        if non_empty / max(1, cut_img.width * cut_img.height) < 0.12:
            return None

        # Subtle studio rim outline around foreground silhouette
        pad = 14
        canvas = Image.new("RGBA", (cut_img.width + pad * 2, cut_img.height + pad * 2), (0, 0, 0, 0))
        mask = alpha.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(2))
        rim = Image.new("RGBA", cut_img.size, (*rim_color, 210))
        canvas.paste(rim, (pad, pad), mask)
        canvas.paste(cut_img, (pad, pad), cut_img)

        out_path.parent.mkdir(parents=True, exist_ok=True)
        canvas.save(out_path, format="PNG")
        return out_path
    except Exception:
        return None