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
    "the", "and", "for", "with", "from", "that", "this", "into", "over", "after",
    "against", "cricket", "match", "series", "india", "team", "says", "will",
}


def story_tokens(text: str) -> Set[str]:
    words = re.findall(r"[a-z0-9]+", text.lower())
    return {w for w in words if len(w) > 2 and w not in _STOPWORDS}


def is_story_duplicate(headline: str, source_url: str = "", max_entries: int = 250) -> bool:
    ledger: List[Dict[str, Any]] = read_json("published_ledger.json", [])
    new_tokens = story_tokens(headline)
    for entry in ledger[-max_entries:]:
        if source_url and entry.get("source_url") == source_url:
            return True
        prev_tokens = set(entry.get("tokens", []))
        if not new_tokens or not prev_tokens:
            continue
        overlap = len(new_tokens & prev_tokens) / max(1, min(len(new_tokens), len(prev_tokens)))
        if overlap >= 0.65:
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
