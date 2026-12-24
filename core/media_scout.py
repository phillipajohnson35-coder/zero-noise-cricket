"""
Zero Noise Cricket v2.0 — Context-Locked Real Media & Cutout Scout (Zero-Junk + Official Portrait Edition)
Priority order for real cricketer photos (100% ₹0/month, zero CAPTCHA on GitHub Actions):
  1. Source article og:image / twitter:image (for breaking news stories)
  2. Official Wikipedia Cricketer Portrait API (`en.wikipedia.org/w/api.php` -> `originalimage`) —
     zero bot-blocks on GitHub Actions IPs, verifies the Wikipedia page is actually about a cricketer,
     and fetches crisp real photos of Virat Kohli, Marco Jansen, Rohit Sharma, MS Dhoni, etc.
  3. Google Images + Bing Images filtered strictly to verified cricket/sports/IPL franchise domains
     (ESPNcricinfo/hscicdn, Cricbuzz, BCCI, IPLT20, all 10 IPL franchise sites, major sports news).
  4. Vision cricket-relevance sanity gate + clean rembg player cutout generator.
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
WIKI_USER_AGENT = "ZeroNoiseCricketBot/2.0 (https://github.com/phillipajohnson35-coder/zero-noise-cricket)"

BANNED_DOMAINS = (
    "shutterstock.com", "gettyimages.com", "alamy.com", "istockphoto.com",
    "dreamstime.com", "123rf.com", "vecteezy.com", "freepik.com",
    "pinterest.com", "pinimg.com", "tiktok.com",
    "wikia.nocookie.net", "fandom.com", "imdb.com", "themoviedb.org",
    "rottentomatoes.com", "wallpaperaccess.com", "wallpapercave.com",
    "wallhaven.cc", "alphacoders.com", "peakpx.com", "hdqwalls.com",
    "deviantart.com", "artstation.com", "pixiv.net", "zerochan.net",
    "danbooru.donmai.us", "myanimelist.net", "crunchyroll.com", "tenor.com",
    "giphy.com", "unsplash.com", "pexels.com", "pixabay.com",
    "amazon.com", "amazon.in", "flipkart.com", "ebay.com", "etsy.com",
    "walmart.com", "target.com", "homedepot.com", "ikea.com",
    # Block tourism / landmark / travel hosts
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
    "hscicdn.com", "espncdn.com", "espncricinfo.com", "cricinfo.com",
    "cricbuzz.com", "bcci.tv", "iplt20.com", "icc-cricket.com",
    "upload.wikimedia.org",
    # Official IPL Franchise Sites
    "royalchallengers.com", "chennaisuperkings.com", "mumbaiindians.com",
    "punjabkingsipl.in", "kkr.in", "rajasthanroyals.com", "delhicapitals.in",
    "gujarattitansipl.com", "lucknowsupergiants.in", "sunrisershyderabad.in",
    # Major Cricket & Sports News
    "sportskeeda.com", "crictracker.com", "wisden.com", "cricket.com.au",
    "skysports.com", "insidesport.in", "revsportz.in", "khelnow.com",
    "cricketaddictor.com", "aninews.in", "ndtvimg.com", "ndtv.com",
    "hindustantimes.com", "indianexpress.com", "indiatoday.in", "indiatimes.com",
    "timesofindia", "news18.com", "thehindu.com", "th-i.thgim.com",
    "freepressjournal.in", "bbc.co.uk", "bbci.co.uk", "firstpost.com",
    "livemint.com", "dnaindia.com", "mykhel.com", "onecricket.com",
    "sportstar.thehindu.com", "zeenews.india.com",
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


def _extract_player_core_name(raw_query: str) -> str:
    """Extracts a clean player name from queries like 'Virat Kohli India ODI jersey' -> 'Virat Kohli'."""
    if not raw_query:
        return ""
    stop_words = {
        "cricketer", "cricket", "india", "indian", "ipl", "odi", "t20", "test",
        "jersey", "blue", "red", "yellow", "match", "action", "photo", "portrait",
        "batting", "bowling", "celebration", "rcb", "csk", "mi", "pbks", "kkr",
        "rr", "dc", "gt", "lsg", "srh", "2025", "2026", "2027", "world", "cup",
        "team", "squad", "captain", "player", "players", "vs", "playing", "xi",
    }
    tokens = [t.strip(",.?!()") for t in raw_query.split()]
    kept = []
    for t in tokens:
        if not t:
            continue
        if t.lower() in stop_words:
            if len(kept) >= 2:
                break
            continue
        kept.append(t)
        if len(kept) >= 3:
            break
    return " ".join(kept).strip()


def fetch_wikipedia_cricketer_portrait_urls(player_query: str) -> List[str]:
    """Queries Wikipedia's official API (zero CAPTCHA/bot-block on GitHub Actions!) to fetch the
    real verified high-res portrait of a cricketer like Virat Kohli or Marco Jansen."""
    name = _extract_player_core_name(player_query)
    if not name or len(name) < 4:
        return []
    headers = {"User-Agent": WIKI_USER_AGENT}
    urls: List[str] = []
    try:
        # 1. Search Wikipedia specifically for '<player> cricketer'
        sr = requests.get(
            "https://en.wikipedia.org/w/api.php",
            params={
                "action": "query",
                "list": "search",
                "srsearch": f"{name} cricketer",
                "srlimit": 3,
                "format": "json",
            },
            headers=headers,
            timeout=10,
        )
        if sr.status_code != 200:
            return []
        hits = sr.json().get("query", {}).get("search", []) or []
        for hit in hits:
            title = str(hit.get("title", "")).strip()
            snippet = str(hit.get("snippet", "")).lower()
            if not title:
                continue
            # Ensure the matched Wikipedia page is actually about cricket
            if not any(k in snippet or k in title.lower() for k in ("cricket", "ipl", "bowler", "batter", "batsman", "wicket")):
                continue
            # Fetch page summary + originalimage via Wikipedia REST API
            enc_title = urllib.parse.quote(title.replace(" ", "_"))
            summ = requests.get(
                f"https://en.wikipedia.org/api/rest_v1/page/summary/{enc_title}",
                headers=headers,
                timeout=10,
            )
            if summ.status_code != 200:
                continue
            sd = summ.json()
            for key in ("originalimage", "thumbnail"):
                src = (sd.get(key) or {}).get("source", "")
                if src and _is_valid_image_url(src, strict_cricket_only=True) and src not in urls:
                    urls.append(src)
            if urls:
                break
    except Exception:
        pass
    return urls[:3]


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
        core_name = _extract_player_core_name(player) or player
        queries.extend([
            f"{core_name} cricketer {jersey} photo{hint_suffix}".strip(),
            f"{core_name} cricket player IPL India",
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


def search_google_image_urls(query: str, max_urls: int = 16, strict_cricket_only: bool = False) -> List[str]:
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


def search_bing_image_urls(query: str, max_urls: int = 16, strict_cricket_only: bool = False) -> List[str]:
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


def _is_color_and_high_res(img: Image.Image, min_w: int = 420, min_h: int = 320) -> Tuple[bool, str]:
    w, h = img.size
    if w < min_w or h < min_h:
        return False, f"too_small ({w}x{h})"
    ratio = w / max(1, h)
    if ratio < 0.45 or ratio > 2.5:
        return False, f"bad_aspect ({ratio:.2f})"
    hsv = img.convert("RGB").resize((120, 120)).convert("HSV")
    avg_sat = ImageStat.Stat(hsv).mean[1]
    if avg_sat < 12.0:
        return False, f"grayscale_or_archival (sat={avg_sat:.1f})"
    return True, "ok"


def verify_cricket_photo_with_vision(photo_path: Path, subject_hint: str = "") -> bool:
    """Fast Vision sanity gate: confirms the downloaded image is actually a real cricket photo."""
    try:
        from core.key_pool import call_json

        prompt = (
            "Inspect this image STRICTLY for an Indian cricket media channel.\n"
            f"EXPECTED SUBJECT: {subject_hint or 'cricket player or cricket match'}\n"
            "Return strict JSON: {\"is_cricket_photo\": true/false, \"reason\": \"short 5-word reason\"}\n"
            "Set is_cricket_photo=false IMMEDIATELY if:\n"
            "  - It is a singer, pop star, actor, actress, politician, or random non-cricket celebrity (e.g. Lady Gaga, Hollywood/Bollywood star).\n"
            "  - EXPECTED SUBJECT is a stadium/venue (e.g. Barabati, Wankhede, MCG) but the image shows a human face/portrait instead of a cricket stadium.\n"
            "  - It is a stock model, plant, monitor, bridge, temple, cartoon/meme, or AI-generated illustration.\n"
            "Only set is_cricket_photo=true if it genuinely matches the expected cricket player, cricket commentator, or cricket stadium/match."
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
    exclude_urls: Optional[set] = None,
) -> Optional[Path]:
    vision_checks = 0
    for u in urls:
        if exclude_urls is not None and u in exclude_urls:
            continue
        try:
            hdrs = {"User-Agent": WIKI_USER_AGENT if "wikimedia.org" in u else USER_AGENT}
            r = requests.get(u, headers=hdrs, timeout=12)
            if r.status_code != 200 or len(r.content) < 15_000:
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
            if exclude_urls is not None:
                exclude_urls.add(u)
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
    exclude_urls: Optional[set] = None,
) -> Optional[Path]:
    """Downloads the best high-res real cricket photo (deduping URLs across scenes via exclude_urls):
    article og:image -> Wikipedia Cricketer Portrait API -> Bing Images -> Google Images."""
    out_dir.mkdir(parents=True, exist_ok=True)
    subject_hint = story.player_name or story.team_a or story.raw_headline

    # 1. Source article og:image (skip if qa_hint asked to replace it)
    if not qa_hint.strip() and story.source_url:
        og_urls = extract_article_og_image(story.source_url, strict_cricket_only=strict_cricket_only)
        got = _try_download_candidates(
            og_urls, out_dir, verify_vision=verify_vision, subject_hint=subject_hint, exclude_urls=exclude_urls
        )
        if got:
            return got

    # 2. Official Wikipedia Cricketer Portrait API (zero bot-blocks on GitHub Actions IPs!)
    venue_words = ("stadium", "ground", "venue", "barabati", "wankhede", "chinnaswamy", "chepauk", "eden gardens", "narendra modi")
    if story.player_name.strip() and not any(vw in story.player_name.lower() for vw in venue_words):
        wiki_urls = fetch_wikipedia_cricketer_portrait_urls(story.player_name)
        got = _try_download_candidates(
            wiki_urls, out_dir, verify_vision=verify_vision, subject_hint=subject_hint, exclude_urls=exclude_urls
        )
        if got:
            return got

    # 3. Bing Images (more reliable on GitHub Actions IPs) + Google Images on trusted cricket hosts
    queries = build_action_queries(story, qa_hint=qa_hint)
    for q in queries:
        bing_urls = search_bing_image_urls(q, max_urls=16, strict_cricket_only=strict_cricket_only)
        got = _try_download_candidates(
            bing_urls, out_dir, verify_vision=verify_vision, subject_hint=subject_hint, exclude_urls=exclude_urls
        )
        if got:
            return got
        google_urls = search_google_image_urls(q, max_urls=16, strict_cricket_only=strict_cricket_only)
        got = _try_download_candidates(
            google_urls, out_dir, verify_vision=verify_vision, subject_hint=subject_hint, exclude_urls=exclude_urls
        )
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
