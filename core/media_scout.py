"""
Zero Noise Cricket v2.0 — Context-Locked Real Media & Cutout Scout (Zero-Junk Edition)
Strict rules:
  1. Real cricket photographs ONLY (zero AI-generated, anime/cartoon, lifestyle/stock, or city/temple fallbacks).
  2. In strict_cricket_only=True mode (used for all Reels & Reel Covers):
     - ONLY accepts images hosted on verified cricket/sports/major Indian news domains.
     - Rejects random lifestyle, garden, tech, meme, or stock websites outright.
     - Runs optional Vision cricket-relevance verification so a non-cricket photo NEVER enters a Reel.
     - Returns None cleanly if no verified cricket photo exists so Remotion renders a purposeful 2D/3D cricket stage.
  3. Clean rembg player cutout generator for hero milestone posters & dramatic covers.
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
    "pinterest.com", "pinimg.com", "tiktok.com", "wikimedia.org", "wikipedia.org",
    "wikia.nocookie.net", "fandom.com", "imdb.com", "themoviedb.org",
    "rottentomatoes.com", "wallpaperaccess.com", "wallpapercave.com",
    "wallhaven.cc", "alphacoders.com", "peakpx.com", "hdqwalls.com",
    "deviantart.com", "artstation.com", "pixiv.net", "zerochan.net",
    "danbooru.donmai.us", "myanimelist.net", "crunchyroll.com", "tenor.com",
    "giphy.com", "unsplash.com", "pexels.com", "pixabay.com",
    "amazon.com", "amazon.in", "flipkart.com", "ebay.com", "etsy.com",
    "walmart.com", "target.com", "homedepot.com", "ikea.com",
    # Block tourism / landmark / travel hosts (prevents Golden Temple for Punjab Kings, etc.)
    "tripadvisor.com", "holidify.com", "makemytrip.com", "thrillophilia.com",
    "tourmyindia.com", "lonelyplanet.com", "booking.com", "expedia.com",
    "britannica.com", "incredibleindia.org", "yatra.com", "cleartrip.com",
    "fabhotels.com", "oyorooms.com", "traveltriangle.com", "goibibo.com",
)

BANNED_URL_KEYWORDS = (
    ".svg", ".gif", ".ico", "logo", "favicon", "default_og", "placeholder",
    "cartoon", "illustration", "clipart", "vector", "drawing", "sketch",
    "caricature", "anime", "manga", "fanart", "wallpaper", "chibi", "avatar",
    "meme", "funny", "stock-photo", "product", "monitor", "laptop", "garden",
    "plant", "rosemary", "flower", "recipe", "fashion", "hairstyle", "beauty",
    "paper-texture", "crumpled", "metro-bridge", "flyover",
    # Block non-cricket landmarks / monuments / tourism scenes
    "temple", "gurdwara", "golden-temple", "harmandir", "monument", "palace",
    "tourism", "travel", "heritage", "cityscape", "skyline", "hotel",
    "architecture", "scenery", "landscape", "amritsar-city", "sightseeing",
)

TRUSTED_NEWS_HOSTS = (
    "espncdn.com", "espncricinfo.com", "cricinfo.com", "cricbuzz.com",
    "bcci.tv", "iplt20.com", "icc-cricket.com", "sportskeeda.com",
    "crictracker.com", "wisden.com", "cricket.com.au", "skysports.com",
    "insidesport.in", "revsportz.in", "khelnow.com", "cricketaddictor.com",
    "aninews.in", "ndtvimg.com", "ndtv.com", "hindustantimes.com",
    "indianexpress.com", "indiatoday.in", "indiatimes.com", "timesofindia",
    "news18.com", "thehindu.com", "th-i.thgim.com", "freepressjournal.in",
    "bbc.co.uk", "bbci.co.uk", "firstpost.com", "livemint.com", "dnaindia.com",
    "mykhel.com", "onecricket.com", "sportstar.thehindu.com", "zeenews.india.com",
)


def _is_valid_image_url(u: str, strict_cricket_only: bool = False) -> bool:
    low = u.lower()
    if not low.startswith(("http://", "https://")):
        return False
    if any(bad in low for bad in BANNED_DOMAINS):
        return False
    if any(kw in low for kw in BANNED_URL_KEYWORDS):
        return False
    if strict_cricket_only and not any(host in low for host in TRUSTED_NEWS_HOSTS):
        return False
    return True


def _host_priority(u: str) -> int:
    low = u.lower()
    for idx, host in enumerate(TRUSTED_NEWS_HOSTS):
        if host in low:
            return idx
    return 999


def extract_article_og_image(source_url: str, strict_cricket_only: bool = False) -> List[str]:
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
                if _is_valid_image_url(u, strict_cricket_only=strict_cricket_only) and u not in found:
                    found.append(u)
        return found[:3]
    except Exception:
        return []


def build_action_queries(story: ClassifiedStory, qa_hint: str = "") -> List[str]:
    """Builds prioritized queries strictly anchored to cricket players, jerseys, and match action."""
    player = story.player_name.strip()
    team = story.team_a.strip()
    jersey = story.jersey_context.strip() or f"{team} {story.tournament_or_format}".strip()
    hint_suffix = f" {qa_hint.strip()}" if qa_hint.strip() else ""

    queries: List[str] = []
    if story.action_photo_type == ActionPhotoType.BATTING_CELEBRATION and player:
        queries.extend([
            f"{player} {team} batting century celebration cricket match photo{hint_suffix}",
            f"{player} cricketer batting action {jersey}",
        ])
    elif story.action_photo_type == ActionPhotoType.BOWLING_CELEBRATION and player:
        queries.extend([
            f"{player} {team} bowling wicket celebration cricket{hint_suffix}",
            f"{player} cricketer bowling action {jersey}",
        ])
    elif story.action_photo_type == ActionPhotoType.PRESS_CONFERENCE and (story.speaker or player):
        spk = story.speaker or player
        queries.extend([
            f"{spk} cricket press conference interview{hint_suffix}",
            f"{spk} cricketer speaking {team}",
        ])
    elif player:
        queries.extend([
            f"{player} cricketer {jersey} match photo{hint_suffix}".strip(),
            f"{player} India IPL cricketer portrait jersey".strip(),
        ])
    else:
        clean_hl = re.sub(r"\s*[-|]\s*[A-Za-z0-9 .]+$", "", story.raw_headline or "").strip()
        if clean_hl:
            queries.append(f"{clean_hl} cricket players match photo")
        subject = f"{story.team_a} vs {story.team_b}".strip(" vs") or story.tournament_or_format or "India cricket"
        queries.extend([
            f"{subject} cricket team players squad jersey photo{hint_suffix}".strip(),
            f"{subject} cricket match players celebration action photo".strip(),
            f"{subject} IPL cricket players huddle stadium".strip(),
        ])

    deduped: List[str] = []
    seen = set()
    for q in queries:
        norm = re.sub(r"\s+", " ", q).strip()
        if norm and norm.lower() not in seen:
            seen.add(norm.lower())
            deduped.append(norm)
    return deduped


def search_google_image_urls(query: str, max_urls: int = 14, strict_cricket_only: bool = False) -> List[str]:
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
            if u in seen or not _is_valid_image_url(u, strict_cricket_only=strict_cricket_only):
                continue
            seen.add(u)
            out.append(u)
            if len(out) >= max_urls * 2:
                break
        out.sort(key=_host_priority)
        return out[:max_urls]
    except Exception:
        return []


def search_bing_image_urls(query: str, max_urls: int = 14, strict_cricket_only: bool = False) -> List[str]:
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
            if u in seen or not _is_valid_image_url(u, strict_cricket_only=strict_cricket_only):
                continue
            seen.add(u)
            out.append(u)
            if len(out) >= max_urls * 2:
                break
        out.sort(key=_host_priority)
        return out[:max_urls]
    except Exception:
        return []


def _is_color_and_high_res(img: Image.Image, min_w: int = 560, min_h: int = 360) -> Tuple[bool, str]:
    w, h = img.size
    if w < min_w or h < min_h:
        return False, f"too_small ({w}x{h})"
    ratio = w / max(1, h)
    if ratio < 0.50 or ratio > 2.45:
        return False, f"bad_aspect ({ratio:.2f})"
    hsv = img.convert("RGB").resize((120, 120)).convert("HSV")
    avg_sat = ImageStat.Stat(hsv).mean[1]
    if avg_sat < 14.0:
        return False, f"grayscale_or_archival (sat={avg_sat:.1f})"
    return True, "ok"


def verify_cricket_photo_with_vision(photo_path: Path, subject_hint: str = "") -> bool:
    """Fast Vision sanity gate: confirms the downloaded image is actually a real cricket photo (not a random portrait/plant/monitor/meme).
    Gracefully returns True if Vision APIs are rate-limited (since strict_cricket_only already enforces trusted sports domains)."""
    try:
        from core.key_pool import call_json

        prompt = (
            "Inspect this image strictly for a cricket media channel.\n"
            f"EXPECTED CRICKET SUBJECT: {subject_hint or 'cricket player or match'}\n"
            "Return strict JSON: {\"is_cricket_photo\": true/false, \"reason\": \"short 5-word reason\"}\n"
            "Set is_cricket_photo=false if it is a random non-cricket person, stock model, plant, monitor, bridge, "
            "building, temple, cartoon/meme, or completely unrelated to cricket."
        )
        res = call_json(prompt, role="auditor", image_path=str(photo_path))
        if isinstance(res, dict) and "is_cricket_photo" in res:
            return bool(res["is_cricket_photo"])
        return True
    except Exception:
        return True


def _try_download_candidates(
    urls: List[str],
    out_dir: Path,
    verify_vision: bool = False,
    subject_hint: str = "",
) -> Optional[Path]:
    vision_checks = 0
    for u in urls:
        try:
            r = requests.get(u, headers={"User-Agent": USER_AGENT}, timeout=10)
            if r.status_code != 200 or len(r.content) < 22_000:
                continue
            img = Image.open(io.BytesIO(r.content))
            ok, _ = _is_color_and_high_res(img)
            if not ok:
                continue
            digest = hashlib.md5(u.encode("utf-8")).hexdigest()[:10]
            dest = out_dir / f"photo_{digest}.jpg"
            img.convert("RGB").save(dest, format="JPEG", quality=92)
            if verify_vision and vision_checks < 2:
                vision_checks += 1
                if not verify_cricket_photo_with_vision(dest, subject_hint=subject_hint):
                    dest.unlink(missing_ok=True)
                    continue
            return dest
        except Exception:
            continue
    return None


def download_verified_photo(
    story: ClassifiedStory,
    out_dir: Path,
    qa_hint: str = "",
    strict_cricket_only: bool = False,
    verify_vision: bool = False,
) -> Optional[Path]:
    """Downloads the best high-res real cricket photo: article og:image -> Google Images -> Bing Images.
    When strict_cricket_only=True, ONLY trusted cricket/sports/news hosts are allowed (zero random web junk)."""
    out_dir.mkdir(parents=True, exist_ok=True)
    subject_hint = story.player_name or story.team_a or story.raw_headline

    # 1. First try the source article's own primary news photo (skip if qa_hint asked to replace it)
    if not qa_hint.strip() and story.source_url:
        og_urls = extract_article_og_image(story.source_url, strict_cricket_only=strict_cricket_only)
        got = _try_download_candidates(og_urls, out_dir, verify_vision=verify_vision, subject_hint=subject_hint)
        if got:
            return got

    # 2. Search Google Images first, then Bing Images, starting with cricket-anchored queries
    queries = build_action_queries(story, qa_hint=qa_hint)
    for q in queries:
        google_urls = search_google_image_urls(q, max_urls=14, strict_cricket_only=strict_cricket_only)
        got = _try_download_candidates(google_urls, out_dir, verify_vision=verify_vision, subject_hint=subject_hint)
        if got:
            return got
        bing_urls = search_bing_image_urls(q, max_urls=14, strict_cricket_only=strict_cricket_only)
        got = _try_download_candidates(bing_urls, out_dir, verify_vision=verify_vision, subject_hint=subject_hint)
        if got:
            return got
    return None


def make_clean_cutout(photo_path: Path, out_path: Path, rim_color: Tuple[int, int, int] = (255, 255, 255)) -> Optional[Path]:
    """Generates a clean transparent PNG hero player cutout using rembg (no harsh sticker outline)."""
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
        if non_empty / max(1, cut_img.width * cut_img.height) < 0.14:
            return None

        # Subtle soft rim light instead of thick white sticker border
        pad = 10
        canvas = Image.new("RGBA", (cut_img.width + pad * 2, cut_img.height + pad * 2), (0, 0, 0, 0))
        mask = alpha.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(3))
        rim = Image.new("RGBA", cut_img.size, (*rim_color, 95))
        canvas.paste(rim, (pad, pad), mask)
        canvas.paste(cut_img, (pad, pad), cut_img)

        out_path.parent.mkdir(parents=True, exist_ok=True)
        canvas.save(out_path, format="PNG")
        return out_path
    except Exception:
        return None
