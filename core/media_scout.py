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
    ".svg", ".gif", ".ico", "logo", "favicon", "default_og", "default-og", "og_image", "og-image", "placeholder", "fallback", "no-image", "timesinternet", "cb_default", "cricbuzz_default", "site-banner", "brand-banner",
    "cartoon", "illustration", "clipart", "vector", "diagram", "neuron", "myelin", "axon", "nucleus", "anatomy", "biology", "moon", "lunar", "crater", "planet", "galaxy", "microscope", "clipart", "infographic", "flowchart", "map_of", "drawing", "sketch",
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
        name_tokens = [tok.lower() for tok in re.findall(r"[A-Za-z]{3,}", name)]
        last_name = name_tokens[-1] if name_tokens else ""
        for hit in hits:
            title = str(hit.get("title", "")).strip()
            snippet = str(hit.get("snippet", "")).lower()
            if not title:
                continue
            # STRICT IDENTITY LOCK: player's last name MUST appear in the Wikipedia article title
            if last_name and last_name not in title.lower():
                continue
            # Ensure the matched Wikipedia page is actually about a cricketer (NOT 'batter' food or 'bowling' rock band!)
            if "cricketer" not in snippet and "cricket" not in snippet and "cricketer" not in title.lower():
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
            desc_ext = f"{sd.get('description', '')} {sd.get('extract', '')}".lower()
            # HARD BIO GATE: Must explicitly be a cricketer bio (never a burger, cactus flower, or rock band!)
            if "cricketer" not in desc_ext:
                continue
            if any(bad in desc_ext for bad in ("rock band", "musical", "species of", "flowering plant", "genus of", "sandwich", "hamburger", "fast food")):
                continue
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
    """Builds 3-tier prioritized queries strictly anchored to cricket scenes, jerseys, and players:
      Tier 1 (Specific Scene/Moment): e.g. 'MS Dhoni 2019 SF runout' -> search exact detailed query first.
      Tier 2 (Player + Specific Jersey): e.g. 'Virat Kohli RCB jersey' -> search with jersey first, then fallback to player.
      Tier 3 (Plain Player): e.g. 'Virat Kohli' -> search player directly.
    """
    player = story.player_name.strip()
    team = story.team_a.strip()
    raw_jersey = story.jersey_context.strip()
    jersey = raw_jersey or f"{team} {story.tournament_or_format}".strip()
    hint_suffix = f" {qa_hint.strip()}" if qa_hint.strip() else ""

    moment_markers = (
        "runout", "run out", "catch", "final", "semifinal", "semi final", "sf ",
        "world cup", "wc ", "sixes", "six", "hat-trick", "hattrick", "century",
        "wicket", "yorker", "trophy", "auction", "debut", "celebration", "clash",
        "vs ", "1983", "2007", "2011", "2019", "2022", "2023", "2024", "2025", "2026", "2027",
    )
    jersey_markers = (
        "jersey", "kit", "rcb", "csk", "mi", "pbks", "kkr", "srh", "rr", "dc", "gt", "lsg",
        "india", "blue", "red", "yellow", "odi", "t20", "test", "ipl", "wpl",
    )

    combined_ctx = f"{player} {raw_jersey}".strip()
    low_combined = combined_ctx.lower()
    is_specific_moment = any(m in low_combined for m in moment_markers)
    has_specific_jersey = any(j in low_combined for j in jersey_markers)
    core_name = _extract_player_core_name(player) or player

    queries: List[str] = []

    # TIER 1: Specific iconic scene/moment query searched in full detail FIRST
    if is_specific_moment and combined_ctx:
        queries.append(f"{combined_ctx} cricket{hint_suffix}".strip())
        if player and raw_jersey and raw_jersey.lower() not in player.lower():
            queries.append(f"{player} {raw_jersey} match photo".strip())

    # TIER 2: Player in specific jersey -> search jersey first, then fallback to best relatable player image
    if story.action_photo_type == ActionPhotoType.BATTING_CELEBRATION and player:
        queries.extend([
            f"{core_name} {jersey} batting celebration cricket photo{hint_suffix}".strip(),
            f"{core_name} cricketer batting action",
        ])
    elif story.action_photo_type == ActionPhotoType.BOWLING_CELEBRATION and player:
        queries.extend([
            f"{core_name} {jersey} bowling wicket celebration cricket{hint_suffix}".strip(),
            f"{core_name} cricketer bowling action",
        ])
    elif story.action_photo_type == ActionPhotoType.PRESS_CONFERENCE and (story.speaker or player):
        spk = story.speaker or core_name
        queries.extend([
            f"{spk} cricket press conference interview{hint_suffix}".strip(),
            f"{spk} cricketer speaking {team}".strip(),
        ])
    elif player:
        if has_specific_jersey and jersey:
            queries.append(f"{core_name} {jersey} cricket photo{hint_suffix}".strip())
        # TIER 3 / Relatable fallback: plain player name search
        queries.extend([
            f"{core_name} cricketer match action photo{hint_suffix}".strip(),
            f"{core_name} cricket player",
        ])
    else:
        clean_hl = re.sub(r"\s*[-|]\s*[A-Za-z0-9 .]+$", "", story.raw_headline or "").strip()
        if clean_hl:
            queries.append(f"{clean_hl} cricket match photo")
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
    # Reject phone/Shorts screenshots with thick black side pillarboxes (>18% pitch-black on left & right)
    gray = img.convert("L").resize((100, 100))
    px = list(gray.getdata())
    left_dark = sum(1 for y in range(100) for x in range(18) if px[y * 100 + x] < 14) / (100 * 18)
    right_dark = sum(1 for y in range(100) for x in range(82, 100) if px[y * 100 + x] < 14) / (100 * 18)
    if left_dark > 0.85 and right_dark > 0.85:
        return False, "black_pillarbox_screenshot"
    # Reject tweet/Instagram meme cards with bright white header/caption boxes (>68% near-white in top 22% strip)
    top_white = sum(1 for y in range(22) for x in range(100) if px[y * 100 + x] > 235) / (22 * 100)
    top_dark_text = sum(1 for y in range(22) for x in range(100) if px[y * 100 + x] < 80) / (22 * 100)
    if top_white > 0.68 and top_dark_text > 0.02:
        return False, "tweet_or_meme_white_header"
    # Reject corrupted TV-static / rainbow noise images using a native-res center crop (no resize averaging!)
    cx, cy = w // 2, h // 2
    cw = min(120, w)
    ch = min(120, h)
    rgb_crop = img.convert("RGB").crop((cx - cw // 2, cy - ch // 2, cx - cw // 2 + cw, cy - ch // 2 + ch))
    rgb_px = list(rgb_crop.getdata())
    diffs = [
        abs(rgb_px[y * cw + x][0] - rgb_px[y * cw + x + 1][0])
        + abs(rgb_px[y * cw + x][1] - rgb_px[y * cw + x + 1][1])
        + abs(rgb_px[y * cw + x][2] - rgb_px[y * cw + x + 1][2])
        for y in range(ch) for x in range(cw - 1)
    ]
    mean_adj_diff = sum(diffs) / max(1, len(diffs))
    if mean_adj_diff > 115.0:
        return False, f"corrupted_static_noise (diff={mean_adj_diff:.1f})"
    return True, "ok"


def verify_cricket_photo_with_vision(photo_path: Path, subject_hint: str = "", source_url: str = "") -> bool:
    """Strict Vision sanity gate: confirms the downloaded image is a real cricket photo matching the expected player/team."""
    _pure_cricket_hosts = (
        "espncricinfo.com", "img1.hscicdn.com", "cricbuzz.com", "static.cricbuzz.com",
        "icc-cricket.com", "bcci.tv", "iplt20.com", "cricket.com.au", "ecb.co.uk",
        "crictracker.com", "wisden.com", "sportstar.thehindu.com", "cricketaddictor.com",
        "blackcaps.co.nz", "cricket.co.za",
    )
    is_pure_cricket_host = any(h in (source_url or "").lower() for h in _pure_cricket_hosts)
    try:
        from core.key_pool import call_json

        prompt = (
            "Inspect this image STRICTLY for a cricket media channel.\n"
            f"EXPECTED SUBJECT: {subject_hint or 'cricket player or cricket match'}\n"
            "Return strict JSON: {\"is_cricket_photo\": true/false, \"reason\": \"short 5-word reason\"}\n"
            "Set is_cricket_photo=false IMMEDIATELY if:\n"
            "  - It is a red-carpet event, stage talk/fireside chat, brand promo event (e.g. RIGI, TED, sponsor backdrop), holding a handheld stage/podcast microphone, black polo/casual off-field shirt at an indoor event, wedding/sherwani/kurta/suit party photo, gown, tuxedo, subway/train station, bandana, tank-top/sleeveless vest, indoor studio/office/podcast/interview headshot, blazer/coat/Nehru jacket/formal wear, press conference mic, paparazzi photo, corrupted TV static/noise, movie still, actor, actress, singer, politician, or ANY non-cricket scene.\n"
            "  - It is a YouTube clickbait thumbnail, news channel logo/card, or a tweet/Instagram/Shorts screenshot with baked-in text captions, headlines, or giant red arrows/circles.\n"
            "  - It has thick black vertical or horizontal bars framing a tiny phone screenshot inside.\n"
            "  - It shows a DIFFERENT national team, an OPPOSITE-GENDER cricketer (e.g., a women's cricketer like Shreyanka Patil when EXPECTED SUBJECT is a male cricketer like MS Dhoni!), a casual off-field sunglasses/streetwear/EA7 jacket selfie, a DIFFERENT recognizable cricketer, or a lookalike relative/civilian (e.g., elderly Yograj Singh in a plain shirt when EXPECTED SUBJECT is cricketer Yuvraj Singh; Ravindra Jadeja in a 2024 Dream11 jersey when EXPECTED SUBJECT is MS Dhoni 2011; Lasith Malinga when EXPECTED SUBJECT is T. Natarajan; or a 2022-2024 BYJU'S/Dream11/Aramco jersey when EXPECTED SUBJECT is a 2011/2007/2008 historic match!). If EXPECTED SUBJECT names a specific cricketer or era, verify the face, gender, age, and jersey era match!\n"
            "  - It shows a completely unrelated object (food/burger/sandwich, plant/cactus/flower, rock band/musician/concert, stock model, monitor, bridge, temple, cartoon/meme, or AI-generated illustration).\n"
            "  - EXPECTED SUBJECT is a stadium/venue but the image shows a human face/portrait instead of a cricket stadium.\n"
            "  - EXPECTED SUBJECT names ONE specific individual cricketer, but the photo is a wide national-anthem lineup or 11-player team group huddle where the named player is tiny or indistinguishable (prefer solo bowling/batting/celebration action shots!).\n"
            "  - It is a website corporate logo/placeholder banner (such as TIMES INTERNET / cricbuzz / ESPNcricinfo logo over generic stumps/bat/pitch with NO player visible) when EXPECTED SUBJECT names a cricketer!\n"
            "IMPORTANT: Set is_cricket_photo=true if it is clearly a real cricket photograph matching the expected player/team (including match action, team jersey portrait, press conference, or training/dugout photo) — minor TV corner bugs or normal stadium sponsor boards are OK."
        )
        res = call_json(prompt, role="auditor", image_path=str(photo_path))
        if isinstance(res, dict) and "is_cricket_photo" in res:
            return bool(res["is_cricket_photo"])
        # v2.0 Smart 3-State Fallback: explicit Vision false ALWAYS rejects; only API/429/timeout errors
        # fail-open on pure cricket hosts or verified Wikipedia portraits (blocking obvious promo/mic URLs)
        # so rate-limited Gemini keys NEVER turn a Reel into blank black screens or cartoon silhouettes!
        _u_low = (source_url or "").lower()
        _is_wiki_safe = ("wikimedia.org" in _u_low) and not any(k in _u_low for k in ("rigi", "mic", "podcast", "award", "selfie", "event", "stage"))
        return is_pure_cricket_host or _is_wiki_safe
    except Exception:
        _u_low = (source_url or "").lower()
        _is_wiki_safe = ("wikimedia.org" in _u_low) and not any(k in _u_low for k in ("rigi", "mic", "podcast", "award", "selfie", "event", "stage"))
        return is_pure_cricket_host or _is_wiki_safe


def _try_download_candidates(
    urls: List[str],
    out_dir: Path,
    verify_vision: bool = False,
    subject_hint: str = "",
    exclude_urls: Optional[set] = None,
) -> Optional[Path]:
    vision_checks = 0
    trusted_fallback: Optional[Tuple[Path, str]] = None
    _trusted_photo_hosts = (
        "espncricinfo.com", "img1.hscicdn.com", "cricbuzz.com", "static.cricbuzz.com",
        "icc-cricket.com", "bcci.tv", "iplt20.com", "cricket.com.au", "ecb.co.uk",
        "crictracker.com", "wisden.com", "sportstar.thehindu.com", "cricketaddictor.com",
        "blackcaps.co.nz", "cricket.co.za",
    )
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
            if verify_vision:
                if vision_checks >= 5:
                    dest.unlink(missing_ok=True)
                    break
                vision_checks += 1
                if not verify_cricket_photo_with_vision(dest, subject_hint=subject_hint, source_url=u):
                    # v2.0 Strict Named-Player Gate: NEVER save a Vision-rejected photo into trusted_fallback when a player is named!
                    if not (subject_hint or "").strip() and trusted_fallback is None and any(h in u.lower() for h in _trusted_photo_hosts):
                        fb_dest = out_dir / f"fb_{digest}.jpg"
                        dest.replace(fb_dest)
                        trusted_fallback = (fb_dest, u)
                    else:
                        dest.unlink(missing_ok=True)
                    continue
            if exclude_urls is not None:
                exclude_urls.add(u)
            return dest
        except Exception:
            continue
    if trusted_fallback is not None and trusted_fallback[0].exists():
        if exclude_urls is not None:
            exclude_urls.add(trusted_fallback[1])
        return trusted_fallback[0]
    return None



def search_youtube_frame_urls(query: str, max_urls: int = 10) -> List[str]:
    """₹0 YouTube HD match-moment thumbnail/still search (no API key, no credit card).
    Pulls real player/match frames (`maxresdefault.jpg` / `hqdefault.jpg`) from YouTube search HTML
    with public Piped/Invidious fallback for cloud runner IPs."""
    q = (query or "").strip()
    if not q:
        return []
    video_ids: List[str] = []
    seen: set = set()

    def _add_vid(vid: str) -> None:
        if vid and len(vid) == 11 and vid not in seen:
            seen.add(vid)
            video_ids.append(vid)

    # A. Direct YouTube search HTML (fast, zero key)
    try:
        q_enc = urllib.parse.quote_plus(f"{q} cricket highlights")
        r = requests.get(
            f"https://www.youtube.com/results?search_query={q_enc}",
            headers={"User-Agent": USER_AGENT, "Accept-Language": "en-IN,en;q=0.9"},
            timeout=9,
        )
        if r.status_code == 200:
            for vid in re.findall(r'"videoId":"([A-Za-z0-9_-]{11})"', r.text):
                _add_vid(vid)
                if len(video_ids) >= max_urls:
                    break
    except Exception:
        pass

    # B. Public Piped / Invidious JSON fallback if direct HTML returned nothing
    if not video_ids:
        for base in ("https://pipedapi.kavin.rocks", "https://api.piped.private.coffee"):
            try:
                q_enc = urllib.parse.quote_plus(f"{q} cricket")
                r = requests.get(f"{base}/search?q={q_enc}&filter=videos", headers={"User-Agent": USER_AGENT}, timeout=7)
                if r.status_code == 200:
                    for item in (r.json().get("items") or []):
                        url_str = str(item.get("url", ""))
                        m = re.search(r"v=([A-Za-z0-9_-]{11})", url_str)
                        if m:
                            _add_vid(m.group(1))
                        if len(video_ids) >= max_urls:
                            break
                if video_ids:
                    break
            except Exception:
                continue

    urls: List[str] = []
    for vid in video_ids[:max_urls]:
        urls.append(f"https://i.ytimg.com/vi/{vid}/maxresdefault.jpg")
        urls.append(f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg")
    return urls


def download_verified_photo(
    story: ClassifiedStory,
    out_dir: Path,
    qa_hint: str = "",
    strict_cricket_only: bool = False,
    verify_vision: bool = False,
    exclude_urls: Optional[set] = None,
    prefer_action_sources: bool = False,
) -> Optional[Path]:
    """Downloads the best high-res real cricket photo (deduping URLs across scenes via exclude_urls).
    Default order: article og:image -> Wikipedia Portrait -> Bing Images -> Google Images -> YouTube HD Stills.
    When `prefer_action_sources=True` (match/story scenes): article og:image -> Google Images -> Bing Images -> YouTube HD Stills -> Wikipedia Portrait."""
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

    queries = build_action_queries(story, qa_hint=qa_hint)

    def _try_google_bing_yt() -> Optional[Path]:
        for q in queries:
            if prefer_action_sources:
                g_urls = search_google_image_urls(q, max_urls=16, strict_cricket_only=strict_cricket_only)
                got_g = _try_download_candidates(
                    g_urls, out_dir, verify_vision=verify_vision, subject_hint=subject_hint, exclude_urls=exclude_urls
                )
                if got_g:
                    return got_g
            bing_urls = search_bing_image_urls(q, max_urls=16, strict_cricket_only=strict_cricket_only)
            got_b = _try_download_candidates(
                bing_urls, out_dir, verify_vision=verify_vision, subject_hint=subject_hint, exclude_urls=exclude_urls
            )
            if got_b:
                return got_b
            if not prefer_action_sources:
                g_urls = search_google_image_urls(q, max_urls=16, strict_cricket_only=strict_cricket_only)
                got_g = _try_download_candidates(
                    g_urls, out_dir, verify_vision=verify_vision, subject_hint=subject_hint, exclude_urls=exclude_urls
                )
                if got_g:
                    return got_g
        # YouTube HD match-moment stills fallback (real game frames, ₹0, zero API key)
        yt_query = f"{story.player_name} {story.jersey_context}".strip() or (queries[0] if queries else subject_hint)
        yt_urls = search_youtube_frame_urls(yt_query, max_urls=8)
        return _try_download_candidates(
            yt_urls, out_dir, verify_vision=verify_vision, subject_hint=subject_hint, exclude_urls=exclude_urls
        )

    def _try_wikipedia() -> Optional[Path]:
        venue_words = ("stadium", "ground", "venue", "barabati", "wankhede", "chinnaswamy", "chepauk", "eden gardens", "narendra modi")
        if story.player_name.strip() and not any(vw in story.player_name.lower() for vw in venue_words):
            wiki_urls = fetch_wikipedia_cricketer_portrait_urls(story.player_name)
            # Wikipedia cricketer lookup already verifies the bio is a cricketer; skip Vision fail-closed kills so real portraits always load!
            # v2.0 Vision Gate on Wikipedia too (blocks stage-mic / RIGI promo lead portraits like Dhoni RIGI)
            return _try_download_candidates(
                wiki_urls, out_dir, verify_vision=True, subject_hint=subject_hint, exclude_urls=exclude_urls
            )
        return None

    def _try_google_bing_only() -> Optional[Path]:
        for q in queries:
            if prefer_action_sources:
                g_urls = search_google_image_urls(q, max_urls=16, strict_cricket_only=strict_cricket_only)
                got_g = _try_download_candidates(
                    g_urls, out_dir, verify_vision=verify_vision, subject_hint=subject_hint, exclude_urls=exclude_urls
                )
                if got_g:
                    return got_g
            bing_urls = search_bing_image_urls(q, max_urls=16, strict_cricket_only=strict_cricket_only)
            got_b = _try_download_candidates(
                bing_urls, out_dir, verify_vision=verify_vision, subject_hint=subject_hint, exclude_urls=exclude_urls
            )
            if got_b:
                return got_b
            if not prefer_action_sources:
                g_urls = search_google_image_urls(q, max_urls=16, strict_cricket_only=strict_cricket_only)
                got_g = _try_download_candidates(
                    g_urls, out_dir, verify_vision=verify_vision, subject_hint=subject_hint, exclude_urls=exclude_urls
                )
                if got_g:
                    return got_g
        return None

    def _try_yt_last_resort() -> Optional[Path]:
        yt_query = f"{story.player_name} {story.jersey_context}".strip() or (queries[0] if queries else subject_hint)
        yt_urls = search_youtube_frame_urls(yt_query, max_urls=6)
        return _try_download_candidates(
            yt_urls, out_dir, verify_vision=True, subject_hint=subject_hint, exclude_urls=exclude_urls
        )

    if prefer_action_sources:
        return _try_google_bing_only() or _try_wikipedia() or _try_yt_last_resort()
    return _try_wikipedia() or _try_google_bing_only() or _try_yt_last_resort()


_REMBG_FAST_SESSION = None
_CUTOUT_CACHE: dict = {}


def make_clean_cutout(photo_path: Path, out_path: Path, rim_color: Tuple[int, int, int] = (255, 255, 255)) -> Optional[Path]:
    """Generates a clean transparent PNG hero player cutout using fast lightweight rembg (u2netp 4.7MB, never 1.02GB bria-rmbg-2.0)."""
    global _REMBG_FAST_SESSION
    try:
        import hashlib as _hl
        if not photo_path or not photo_path.exists():
            return None
        raw = photo_path.read_bytes()
        src_hash = _hl.md5(raw).hexdigest()
        # Return cached cutout instantly if this exact photo was already cut out
        cached_cut = _CUTOUT_CACHE.get(src_hash)
        if cached_cut and Path(cached_cut).exists():
            if Path(cached_cut).resolve() != out_path.resolve():
                out_path.parent.mkdir(parents=True, exist_ok=True)
                out_path.write_bytes(Path(cached_cut).read_bytes())
            return out_path

        from rembg import new_session, remove  # type: ignore

        # Downscale oversized photos before CPU segmentation (5x faster, cleaner edges)
        with Image.open(io.BytesIO(raw)) as _im:
            if _im.mode not in ("RGB", "RGBA"):
                _im = _im.convert("RGB")
            if max(_im.size) > 900:
                _im.thumbnail((900, 900), Image.Resampling.LANCZOS)
            _buf = io.BytesIO()
            _im.save(_buf, format="PNG")
            raw_small = _buf.getvalue()

        if _REMBG_FAST_SESSION is None:
            # Force fast 4.7MB u2netp model (runs in ~0.6s on 2-vCPU GitHub Actions vs 2-5 min for 1.02GB bria-rmbg-2.0!)
            model_name = os.environ.get("ZNC_REMBG_MODEL", "u2netp").strip() or "u2netp"
            _REMBG_FAST_SESSION = new_session(model_name)
        cut_bytes = remove(raw_small, session=_REMBG_FAST_SESSION)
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
        _CUTOUT_CACHE[src_hash] = str(out_path)
        return out_path
    except Exception:
        return None
