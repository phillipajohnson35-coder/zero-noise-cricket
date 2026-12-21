"""
Zero Noise Cricket v2.0 — Clean JSON State Store
Manages published story fingerprints, trend briefs, CEO directives, and targets.
"""

from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Set


REPO_ROOT = Path(__file__).resolve().parent.parent
STATE_DIR = REPO_ROOT / "state"
STATE_DIR.mkdir(parents=True, exist_ok=True)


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
    "2025", "2026", "2027", "2028",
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
    words = re.findall(r"[a-z0-9]+", text.lower())
    out: Set[str] = set()
    for w in words:
        if len(w) <= 2 or w in _STOPWORDS:
            continue
        out.add(_TEAM_ALIASES.get(w, w))
    return out


def _entry_age_hours(entry: Dict[str, Any]) -> float:
    ts = entry.get("ts", "")
    if not ts:
        return 999.0
    try:
        dt = datetime.fromisoformat(ts.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return max(0.0, (datetime.now(timezone.utc) - dt).total_seconds() / 3600.0)
    except Exception:
        return 999.0


def is_story_duplicate(
    headline: str,
    source_url: str = "",
    max_entries: int = 250,
    recent_hours: float = 36.0,
) -> bool:
    ledger: List[Dict[str, Any]] = read_json("published_ledger.json", [])
    new_tokens = story_tokens(headline)
    for entry in ledger[-max_entries:]:
        if source_url and entry.get("source_url") == source_url:
            return True
        prev_raw = set(entry.get("tokens", [])) | story_tokens(entry.get("headline", ""))
        prev_tokens = {t for t in prev_raw if len(t) > 2 and t not in _STOPWORDS}
        if not new_tokens or not prev_tokens:
            continue
        shared = new_tokens & prev_tokens
        overlap = len(shared) / max(1, min(len(new_tokens), len(prev_tokens)))
        if overlap >= 0.45:
            return True
        # Within 36h, sharing 2+ specific entity/topic tokens (e.g. gavaskar+sandpapergate, stokes+kkr)
        # means it is the same story reworded by another outlet or follow-up article.
        if len(shared) >= 2 and _entry_age_hours(entry) <= recent_hours:
            return True
    return False


def record_published_story(headline: str, category: str, source_url: str = "", ig_id: str = "") -> None:
    ledger: List[Dict[str, Any]] = read_json("published_ledger.json", [])
    ledger.append({
        "ts": datetime.now(timezone.utc).isoformat(),
        "headline": headline,
        "category": category,
        "source_url": source_url,
        "ig_id": ig_id,
        "tokens": sorted(story_tokens(headline)),
    })
    write_json("published_ledger.json", ledger[-300:])