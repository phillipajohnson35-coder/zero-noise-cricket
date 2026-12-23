"""
Zero Noise Cricket v2.0 — Context-Locked Real Media & Cutout Scout
Strict rules:
  1. Real cricket photographs only (zero AI-generated or anime/cartoon fallbacks).
  2. Priority order:
     a) Article's own og:image / twitter:image from story.source_url (exact news photo)
     b) Google Images + Bing Images searched with the EXACT news headline (just like manual search)
     c) Action-locked player/team fallback queries
  3. Trusted cricket/news host boosting + hard anime/art/stock/watermark blocker.
  4. Hard B&W / archival saturation blocker & minimum resolution check.
  5. Clean rembg player cutout generator for milestone posters.
"""

from __future__ import annotations

import hashlib
import html
import io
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
    "pinterest.com", "tiktok.com", "wikimedia.org", "wikipedia.org",
    "wikia.nocookie.net", "fandom.com", "imdb.com", "themoviedb.org",
    "rottentomatoes.com", "wallpaperaccess.com", "wallpapercave.com",
    "wallhaven.cc", "alphacoders.com", "peakpx.com", "hdqwalls.com",
    "deviantart.com", "artstation.com", "pixiv.net", "zerochan.net",
    "danbooru.donmai.us", "myanimelist.net", "crunchyroll.com", "tenor.com",
    "giphy.com", "unsplash.com", "pexels.com", "pixabay.com",
)

BANNED_URL_KEYWORDS = (
    ".svg", ".gif", ".ico", "logo", "favicon", "default_og", "placeholder",
    "cartoon", "illustration", "clipart", "vector", "drawing", "sketch",
    "caricature", "anime", "manga", "fanart", "wallpaper", "chibi", "avatar",
)

TRUSTED_NEWS_HOSTS = (
    "aninews.in", "espncdn.com", "espncricinfo.com", "cricinfo.com",
    "cricbuzz.com", "indiatimes.com", "timesofindia", "freepressjournal.in",
    "hindustantimes.com", "ndtvimg.com", "ndtv.com", "indianexpress.com",
    "indiatoday.in", "sportskeeda.com", "crictracker.com", "bbc.co.uk",
    "bbci.co.uk", "bcci.tv", "iplt20.com", "icc-cricket.com", "wisden.com",
    "skysports.com", "news18.com", "thehindu.com", "th-i.thgim.com",
    "khelnow.com", "insidesport.in", "revsportz.in", "cricket.com.au",
)


def _is_valid_image_url(u: str) -> bool:
    low = u.lower()
    if not low.startswith(("http://", "https://")):
        return False
    if any(bad in low for bad in BANNED_DOMAINS):
        return False
    if any(kw in low for kw in BANNED_URL_KEYWORDS):
        return False
    return True


def _host_priority(u: str) -> int:
    low = u.lower()
    for idx, host in enumerate(TRUSTED_NEWS_HOSTS):
        if host in low:
            return idx
    return 999


def extract_article_og_image(source_url: str) -> List[str]:
    """Extracts the primary news photo (og:image / twitter:image) directly from the source article."""
    if not source_url or not source_url.startswith(("http://", "https://")):
        return []
    if "news.google.com" in source_url:
        return []
    try:
        resp = requests.get(source_url, headers={"User-Agent": USER_AGENT}, timeout=10, allow_redirects=True)
        if resp.status_code != 200:
            return []
        text = resp.text[:120_000]
        patterns = [
            r'<meta[^>]+property=["\']og:image["\'][^>]+content=["\']([^"\']+)["\']',
            r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:image["\']',
            r'<meta[^>]+name=["\']twitter:image["\'][^>]+content=["\']([^"\']+)["\']',
            r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+name=["\']twitter:image["\']',
        ]
        found: List[str] = []
        for pat in patterns:
            for m in re.findall(pat, text, flags=re.IGNORECASE):
                u = html.unescape(m.strip())
                if _is_valid_image_url(u) and u not in found:
                    found.append(u)
        return found[:3]
    except Exception:
        return []


def build_action_queries(story: ClassifiedStory, qa_hint: str = "") -> List[str]:
    """Builds prioritized queries: EXACT news headline first, then action-locked fallbacks."""
    player = story.player_name.strip()
    team = story.team_a.strip()
    jersey = story.jersey_context.strip() or f"{team} {story.tournament_or_format}".strip()
    hint_suffix = f" {qa_hint.strip()}" if qa_hint.strip() else ""

    queries: List[str] = []
    # 1. Exact news headline search first (matches real ANI / TOI / Cricinfo news photos directly!)
    clean_hl = re.sub(r"\s*[-|]\s*[A-Za-z0-9 .]+$", "", story.raw_headline or "").strip()
    if clean_hl:
        queries.append(f"{clean_hl} cricket")

    if story.action_photo_type == ActionPhotoType.BATTING_CELEBRATION and player:
        queries.extend([
            f"{player} {team} cricket match photo{hint_suffix}",
            f"{player} batting celebration {jersey} cricket",
        ])
    elif story.action_photo_type == ActionPhotoType.BOWLING_CELEBRATION and player:
        queries.extend([
            f"{player} {team} bowling wicket celebration cricket{hint_suffix}",
            f"{player} cricket match photo {jersey}",
        ])
    elif story.action_photo_type == ActionPhotoType.PRESS_CONFERENCE and (story.speaker or player):
        spk = story.speaker or player
        queries.extend([
            f"{spk} press conference cricket{hint_suffix}",
            f"{spk} interview cricket {team}",
        ])
    else:
        subject = player or f"{story.team_a} vs {story.team_b}".strip(" vs")
        queries.extend([
            f"{subject} {jersey} cricket photo{hint_suffix}".strip(),
            f"{subject} cricketer real photo portrait".strip(),
            f"{subject} cricket match press conference photo".strip(),
        ])
    deduped: List[str] = []
    seen = set()
    for q in queries:
        norm = re.sub(r"\s+", " ", q).strip()
        if norm and norm.lower() not in seen:
            seen.add(norm.lower())
            deduped.append(norm)
    return deduped


def search_google_image_urls(query: str, max_urls: int = 12) -> List[str]:
    """Scrapes high-res image URLs from Google Images search results."""
    url = f"https://www.google.com/search?tbm=isch&udm=2&q={urllib.parse.quote_plus(query)}&hl=en&gl=in"
    headers = {
        "User-Agent": USER_AGENT,
        "Accept-Language": "en-IN,en;q=0.9",
    }
    try:
        resp = requests.get(url, headers=headers, timeout=12)
        if resp.status_code != 200:
            return []
        # Google Images embeds full-size image URLs inside JSON arrays like ["https://...", width, height]
        raw_urls = re.findall(r'\["(https?://[^"\\]+\.(?:jpg|jpeg|png|webp)(?:\?[^"\\]*)?)",\s*\d+,\s*\d+\]', resp.text, flags=re.IGNORECASE)
        if not raw_urls:
            raw_urls = re.findall(r'"ou":"(https?://[^"]+)"', resp.text)
        out: List[str] = []
        seen = set()
        for raw_u in raw_urls:
            u = raw_u.encode("utf-8").decode("unicode_escape", errors="ignore")
            u = urllib.parse.unquote(u)
            if "gstatic.com" in u or "googleusercontent.com" in u or "google.com" in u:
                continue
            if u in seen or not _is_valid_image_url(u):
                continue
            seen.add(u)
            out.append(u)
            if len(out) >= max_urls * 2:
                break
        out.sort(key=_host_priority)
        return out[:max_urls]
    except Exception:
        return []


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
            if u in seen or not _is_valid_image_url(u):
                continue
            seen.add(u)
            out.append(u)
            if len(out) >= max_urls * 2:
                break
        out.sort(key=_host_priority)
        return out[:max_urls]
    except Exception:
        return []


def _is_color_and_high_res(img: Image.Image, min_w: int = 600, min_h: int = 400) -> Tuple[bool, str]:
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


def _try_download_candidates(urls: List[str], out_dir: Path) -> Optional[Path]:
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


def download_verified_photo(story: ClassifiedStory, out_dir: Path, qa_hint: str = "") -> Optional[Path]:
    """Downloads the best high-res real cricket photo: article og:image -> Google Images -> Bing Images."""
    out_dir.mkdir(parents=True, exist_ok=True)

    # 1. First try the source article's own primary news photo (skip if qa_hint asked to replace it)
    if not qa_hint.strip() and story.source_url:
        og_urls = extract_article_og_image(story.source_url)
        got = _try_download_candidates(og_urls, out_dir)
        if got:
            return got

    # 2. Search Google Images first, then Bing Images, starting with the exact news headline
    queries = build_action_queries(story, qa_hint=qa_hint)
    for q in queries:
        google_urls = search_google_image_urls(q, max_urls=10)
        got = _try_download_candidates(google_urls, out_dir)
        if got:
            return got
        bing_urls = search_bing_image_urls(q, max_urls=10)
        got = _try_download_candidates(bing_urls, out_dir)
        if got:
            return got
    return None


def make_clean_cutout(photo_path: Path, out_path: Path, rim_color: Tuple[int, int, int] = (255, 255, 255)) -> Optional[Path]:
    """Generates a transparent PNG player cutout with a crisp rim glow using rembg."""
    try:
        from rembg import remove  # type: ignore

        raw = photo_path.read_bytes()
        cut_bytes = remove(raw)
        cut_img = Image.open(io.BytesIO(cut_bytes)).convert("RGBA")

        bbox = cut_img.getbbox()
        if not bbox:
            return None
        cut_img = cut_img.crop(bbox)

        alpha = cut_img.split()[3]
        non_empty = sum(1 for px in alpha.getdata() if px > 40)
        if non_empty / max(1, cut_img.width * cut_img.height) < 0.12:
            return None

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
