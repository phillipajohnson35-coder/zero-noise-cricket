"""
Zero Noise Cricket v2.0 — Dept 1A: Live News & Scorecard Scout
Polls Tier-1 RSS feeds + live match scorecards and enforces a hard 4-hour freshness gate.
Day-late stories are dropped immediately before any AI tokens are spent.
"""

from __future__ import annotations

import email.utils
import re
import urllib.parse
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from typing import List, Optional, Tuple
import requests

from core.schemas import RawFeedItem
from core.state_store import is_story_duplicate


# (feed_url, tier) — Tier 1 = official/authoritative; Tier 2 = reports/rumours/aggregators
CRICKET_FEEDS: List[Tuple[str, int]] = [
    ("https://www.espncricinfo.com/rss/content/story/feeds/0.xml", 1),
    ("https://static.cricinfo.com/rss/livescores.xml", 1),
    ("https://feeds.bbci.co.uk/sport/cricket/rss.xml", 1),
    ("https://timesofindia.indiatimes.com/rssfeeds/54829575.cms", 1),
    ("https://news.google.com/rss/search?q=(cricket+OR+IPL+OR+BCCI+OR+ICC)+when:4h&hl=en-IN&gl=IN&ceid=IN:en", 1),
    ("https://news.google.com/rss/search?q=(Cricbuzz+OR+CricTracker+OR+Sportskeeda)+cricket+when:4h&hl=en-IN&gl=IN&ceid=IN:en", 2),
    ("https://news.google.com/rss/search?q=cricket+(report+OR+rumour+OR+auction+OR+injury+OR+press+conference)+when:4h&hl=en-IN&gl=IN&ceid=IN:en", 2),
]

USER_AGENT = "ZeroNoiseCricketV2/2.0 (+https://github.com)"


def _parse_rfc_or_iso_date(raw: str) -> Optional[datetime]:
    if not raw:
        return None
    raw = raw.strip()
    try:
        dt = email.utils.parsedate_to_datetime(raw)
        return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
    except Exception:
        pass
    try:
        dt = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
    except Exception:
        return None


def _extract_domain(url: str, fallback: str = "Zero Noise Desk") -> str:
    try:
        host = urllib.parse.urlparse(url).netloc.lower()
        host = re.sub(r"^www\.", "", host)
        if not host or "news.google.com" in host:
            return fallback
        return host
    except Exception:
        return fallback



_PRIORITY_ALLOW_RE = re.compile(
    r"\b(india|ind|bcci|virat|kohli|rohit|bumrah|gill|jaiswal|pant|hardik|rahul|suryakumar|"
    r"ipl|wpl|csk|mi|rcb|kkr|srh|rr|dc|pbks|lsg|gt|bbl|big bash|sa20|"
    r"icc|world cup|champions trophy|wtc|ashes|border[- ]gavaskar|bgt|asia cup)\b",
    re.IGNORECASE,
)
_MINOR_REJECT_RE = re.compile(
    r"\b(kuwait|nepal|oman|bahrain|qatar|singapore|hong kong|malaysia|thailand|"
    r"uganda|namibia|png|papua new guinea|jersey|bermuda|canada|usa cricket|kenya|tanzania|"
    r"italy|germany|denmark|norway|saudi|maldives|bhutan|iran|sweden|japan|philippines)\b",
    re.IGNORECASE,
)


_SEO_FLUFF_RE = re.compile(
    r"\b(when and where to watch|how to watch|live streaming|live telecast|"
    r"dream11|fantasy xi|fantasy tips|playing 11 prediction|probable xi|"
    r"pitch report|weather forecast|tickets booking|match preview|to face .+ in .+ odi|"
    r"auction tracker|squad tracker|full squad list|updated squad|retained players list|points table tracker)\b",
    re.IGNORECASE,
)


_MAJOR_TOURNAMENT_RE = re.compile(r"\b(icc|world cup|champions trophy|wtc|asia cup)\b", re.IGNORECASE)


def _is_relevant_tier(title: str, desc: str) -> bool:
    blob = f"{title} {desc}"
    if _SEO_FLUFF_RE.search(blob):
        return False
    # Always reject associate/minor teams (e.g. Japan, Nepal, Kuwait, Oman) unless it's an ICC World Cup / Asia Cup game
    if _MINOR_REJECT_RE.search(blob) and not _MAJOR_TOURNAMENT_RE.search(blob):
        return False
    return True


def _url_looks_stale(url: str, now: datetime) -> bool:
    """Rejects republished old articles whose URL path contains a date > 2 days old (stops 10-day-old re-stamped RSS items)."""
    m = re.search(r"/(202[0-9])/(\d{1,2})(?:/(\d{1,2}))?/", url or "")
    if not m:
        return False
    y, mo = int(m.group(1)), int(m.group(2))
    d = int(m.group(3)) if m.group(3) else None
    if d is not None:
        try:
            url_dt = datetime(y, mo, d, tzinfo=timezone.utc)
            if (now - url_dt).total_seconds() > 48 * 3600:
                return True
        except Exception:
            pass
    if y < now.year - 1:
        return True
    months_diff = (now.year - y) * 12 + (now.month - mo)
    return months_diff > 0


def _strip_html(text: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", text or "")).strip()


def fetch_fresh_cricket_items(max_age_hours: float = 3.0, limit: int = 12) -> List[RawFeedItem]:
    """
    Fetches fresh, non-duplicate cricket stories and live scorecards.
    Strictly drops items older than max_age_hours (stops day-late posts).
    """
    now = datetime.now(timezone.utc)
    items: List[RawFeedItem] = []
    seen_titles = set()

    for feed_url, tier in CRICKET_FEEDS:
        is_live = "livescores.xml" in feed_url
        try:
            resp = requests.get(feed_url, headers={"User-Agent": USER_AGENT}, timeout=10)
            if resp.status_code != 200:
                continue
            root = ET.fromstring(resp.content)
            for elem in root.findall(".//item")[:15]:
                title = _strip_html(elem.findtext("title") or "")
                link = (elem.findtext("link") or "").strip()
                desc = _strip_html(elem.findtext("description") or "")
                if not _is_relevant_tier(title, desc):
                    continue
                if is_live and not _PRIORITY_ALLOW_RE.search(f"{title} {desc}"):
                    continue
                pub_raw = elem.findtext("pubDate") or elem.findtext("{http://purl.org/dc/elements/1.1/}date") or ""
                pub_dt = _parse_rfc_or_iso_date(pub_raw)

                # Live scorecards often omit pubDate; treat as live now
                if pub_dt is None:
                    if not is_live:
                        continue
                    pub_dt = now

                item = RawFeedItem(
                    title=title,
                    summary=desc[:320],
                    source_url=link,
                    source_domain=_extract_domain(link, fallback=(elem.findtext("source") or ("espncricinfo.com" if is_live else "Zero Noise Desk")).strip()),
                    source_tier=tier,  # type: ignore[arg-type]
                    published_at=pub_dt,
                    is_live_scorecard=is_live,
                )

                # Hard freshness gate + stale URL date blocker
                if not is_live and (item.age_hours(now) > max_age_hours or _url_looks_stale(link, now)):
                    continue
                if len(title) < 14 or title.lower() in seen_titles:
                    continue
                if is_story_duplicate(title, source_url=link):
                    continue

                seen_titles.add(title.lower())
                items.append(item)
        except Exception:
            continue

    # Split news articles vs live scorecards so live score ticks NEVER crowd out breaking news
    news_items = [x for x in items if not x.is_live_scorecard]
    live_items = [x for x in items if x.is_live_scorecard]

    news_items.sort(
        key=lambda x: (
            0 if _PRIORITY_ALLOW_RE.search(f"{x.title} {x.summary}") else 1,
            0 if x.source_tier == 1 else 1,
            x.age_hours(now),
        )
    )
    # Reserve at most 2 slots for priority live scorecards; give the rest to breaking news
    selected = news_items[: max(limit - 2, 1)] + live_items[:2]
    print(f"[v2.0 Scout] Selected {len(selected)} fresh items ({len(news_items)} news, {len(live_items)} priority live):")
    for it in selected[:6]:
        print(f"  - [{it.source_domain} | {it.age_hours(now):.1f}h] {it.title[:95]}")
    return selected[:limit]
