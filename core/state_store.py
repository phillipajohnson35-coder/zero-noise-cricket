"""
Zero Noise Cricket v2.0 — Bulletproof State Store & Live IG Duplicate Guard
Prevents duplicate posts using THREE layers:
  1. Local published_ledger.json (URL, token overlap, 36h 2-entity match, 18h same-player lock)
  2. Live Instagram Graph API check of @zeronoisecricket's last 25 published posts
  3. IPL team alias normalization (lsg <-> lucknow, kkr <-> kolkata, rcb <-> bengaluru, etc.)
"""

from __future__ import annotations

import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Set
import requests


REPO_ROOT = Path(__file__).resolve().parent.parent
STATE_DIR = REPO_ROOT / "state"
STATE_DIR.mkdir(parents=True, exist_ok=True)

_LIVE_IG_CACHE: Optional[List[Dict[str, Any]]] = None


def read_json(filename: str, default: Any) -> Any:
    path = STATE_DIR / filename
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return default


def write_json(filename: str, data: Any) -> Path:
    path = STATE_DIR / filename
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    tmp.replace(path)
    return path


_STOPWORDS = {
    "the", "and", "for", "with", "from", "that", "this", "these", "those",
    "into", "onto", "over", "under", "after", "before", "amid", "during",
    "against", "about", "have", "has", "had", "been", "being", "were", "was",
    "are", "not", "but", "who", "what", "when", "where", "why", "how",
    "can", "could", "should", "would", "may", "might", "must", "will", "shall",
    "out", "off", "back", "down", "more", "most", "very", "just", "also",
    "only", "even", "still", "now", "new", "first", "last", "next", "ahead",
    "set", "get", "gets", "got", "make", "makes", "made", "take", "takes",
    "took", "give", "gives", "gave", "keep", "keeps", "alive", "pressure",
    "wants", "want", "urges", "urge", "asks", "asked", "says", "said", "told",
    "tells", "claims", "reveals", "slams", "reacts", "breaks", "hints", "eyes",
    "named", "becomes", "appointed", "joins", "leaves", "quits", "signs",
    "leads", "lead", "wins", "win", "beats", "beat", "loses", "loss", "defeats",
    "cricket", "match", "matches", "series", "game", "games", "season", "tour",
    "team", "squad", "player", "players", "captain", "coach", "board", "media",
    "report", "news", "breaking", "update", "latest", "official", "big", "huge",
    "india", "indian", "australia", "australian", "england", "english",
    "pakistan", "south", "africa", "zealand", "lanka", "west", "indies",
    "ipl", "wpl", "bbl", "sa20", "icc", "bcci", "bgt", "test", "tests",
    "odi", "odis", "t20", "t20i", "t20is", "trophy", "cup", "world",
    "2025", "2026", "2027", "2028", "title", "fourth", "dream", "goal",
}

_TEAM_ALIASES = {
    "lucknow": "lsg", "giants": "lsg",
    "kolkata": "kkr", "knight": "kkr", "riders": "kkr",
    "bengaluru": "rcb", "bangalore": "rcb", "challengers": "rcb",
    "chennai": "csk", "kings": "csk",
    "mumbai": "mi", "indians": "mi",
    "hyderabad": "srh", "sunrisers": "srh",
    "punjab": "pbks",
    "rajasthan": "rr", "royals": "rr",
    "delhi": "dc", "capitals": "dc",
    "gujarat": "gt", "titans": "gt",
}


def story_tokens(text: str) -> Set[str]:
    words = re.findall(r"[a-z0-9]+", (text or "").lower())
    out: Set[str] = set()
    for w in words:
        if len(w) <= 2 or w in _STOPWORDS:
            continue
        out.add(_TEAM_ALIASES.get(w, w))
    return out


def _entry_age_hours(ts: str) -> float:
    if not ts:
        return 999.0
    try:
        dt = datetime.fromisoformat(ts.replace("Z", "+00:00").replace("+0000", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return max(0.0, (datetime.now(timezone.utc) - dt).total_seconds() / 3600.0)
    except Exception:
        return 999.0


def _get_live_ig_recent_posts() -> List[Dict[str, Any]]:
    """Fetches last 25 live Instagram posts once per run as a failsafe against ledger push races."""
    global _LIVE_IG_CACHE
    if _LIVE_IG_CACHE is not None:
        return _LIVE_IG_CACHE
    token = os.environ.get("META_ACCESS_TOKEN", "")
    ig_id = os.environ.get("IG_BUSINESS_ID", "")
    if not token or not ig_id:
        _LIVE_IG_CACHE = []
        return _LIVE_IG_CACHE
    try:
        resp = requests.get(
            f"https://graph.facebook.com/v21.0/{ig_id}/media",
            params={"fields": "caption,timestamp", "limit": "25", "access_token": token},
            timeout=12,
        )
        if resp.status_code == 200:
            data = resp.json().get("data", [])
            _LIVE_IG_CACHE = [
                {
                    "ts": item.get("timestamp", ""),
                    "caption": item.get("caption", ""),
                    "tokens": story_tokens(item.get("caption", "")),
                }
                for item in data
                if item.get("caption")
            ]
            return _LIVE_IG_CACHE
    except Exception:
        pass
    _LIVE_IG_CACHE = []
    return _LIVE_IG_CACHE


def _normalize_player(name: str) -> str:
    return re.sub(r"[^a-z ]+", "", (name or "").lower()).strip()


def is_story_duplicate(
    headline: str,
    source_url: str = "",
    max_entries: int = 250,
    recent_hours: float = 36.0,
    player_name: str = "",
) -> bool:
    ledger: List[Dict[str, Any]] = read_json("published_ledger.json", [])
    new_tokens = story_tokens(f"{headline} {player_name}")
    norm_player = _normalize_player(player_name)
    player_surname = norm_player.split()[-1] if norm_player and len(norm_player.split()[-1]) >= 4 else ""

    # Layer 1: Local published_ledger.json
    for entry in ledger[-max_entries:]:
        if source_url and entry.get("source_url") == source_url:
            return True
        age_h = _entry_age_hours(entry.get("ts", ""))
        prev_player = _normalize_player(entry.get("player_name", ""))
        if age_h <= 18.0 and norm_player and prev_player and norm_player == prev_player:
            return True
        prev_raw = set(entry.get("tokens", [])) | story_tokens(entry.get("headline", ""))
        prev_tokens = {_TEAM_ALIASES.get(t, t) for t in prev_raw if len(t) > 2 and t not in _STOPWORDS}
        if not new_tokens or not prev_tokens:
            continue
        shared = new_tokens & prev_tokens
        overlap = len(shared) / max(1, min(len(new_tokens), len(prev_tokens)))
        if overlap >= 0.45:
            return True
        if len(shared) >= 2 and age_h <= recent_hours:
            return True
        if age_h <= 18.0 and player_surname and player_surname in prev_tokens:
            return True
        prev_surname = prev_player.split()[-1] if prev_player and len(prev_player.split()[-1]) >= 4 else ""
        if age_h <= 18.0 and prev_surname and prev_surname in new_tokens:
            return True

    # Layer 2: Live Instagram profile last 25 posts (bulletproof against git push conflicts)
    for post in _get_live_ig_recent_posts():
        age_h = _entry_age_hours(post.get("ts", ""))
        if age_h > 36.0:
            continue
        ig_tokens: Set[str] = post.get("tokens", set())
        if not ig_tokens or not new_tokens:
            continue
        shared = new_tokens & ig_tokens
        if len(shared) >= 2:
            return True
        if age_h <= 18.0 and player_surname and player_surname in ig_tokens:
            return True

    return False


def record_published_story(
    headline: str,
    category: str,
    source_url: str = "",
    ig_id: str = "",
    player_name: str = "",
) -> None:
    ledger: List[Dict[str, Any]] = read_json("published_ledger.json", [])
    ledger.append({
        "ts": datetime.now(timezone.utc).isoformat(),
        "headline": headline,
        "player_name": player_name,
        "category": category,
        "source_url": source_url,
        "ig_id": ig_id,
        "tokens": sorted(story_tokens(f"{headline} {player_name}")),
    })
    write_json("published_ledger.json", ledger[-300:])