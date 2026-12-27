"""
Zero Noise Cricket v2.0 — Dept 1B: Instagram & Viral Trend Radar Worker
Continuously tracks trending Instagram formats, Indian meme formats, and pop-culture hooks,
reporting directly to Strategists, Scriptwriters, Caption Writers, and Comment Writers.
"""

from __future__ import annotations

import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from typing import List
import requests

from core.key_pool import call_json
from core.schemas import TrendBrief, TrendItem
from core.state_store import read_json, write_json


TREND_FEEDS = [
    "https://news.google.com/rss/search?q=(Instagram+trend+OR+viral+meme+India+OR+trending+reel)+when:2d&hl=en-IN&gl=IN&ceid=IN:en",
    "https://news.google.com/rss/search?q=(cricket+meme+OR+IPL+viral+OR+cricket+trending)+when:2d&hl=en-IN&gl=IN&ceid=IN:en",
]


def refresh_trend_radar() -> TrendBrief:
    """Scans viral India/IG/cricket trends and updates state/trend_brief.json."""
    headlines: List[str] = []
    for url in TREND_FEEDS:
        try:
            r = requests.get(url, timeout=10)
            if r.status_code != 200:
                continue
            root = ET.fromstring(r.content)
            for item in root.findall(".//item")[:10]:
                t = (item.findtext("title") or "").strip()
                if t:
                    headlines.append(t)
        except Exception:
            continue

    prompt = (
        "You are the Trend Radar Worker for @zeronoisecricket (Indian cricket Instagram media brand).\n"
        "From these live trending headlines and current Indian Instagram/meme culture, produce 5 actionable trends "
        "for our Strategists, Scriptwriters, Caption Writers, and Comment Writers.\n"
        f"LIVE SIGNALS:\n- " + "\n- ".join(headlines[:16]) + "\n\n"
        "Return strict JSON:\n"
        '{"trends": [{"trend_name": "...", "category": "cricket|meme|pop_culture|audio_hook", '
        '"format_hint": "how to use it in reels/carousels/posts", '
        '"cricket_angle": "how to tie it to cricket naturally", '
        '"comment_joke_hook": "short witty relatable Hinglish/English comment template"}]}'
    )
    data = call_json(prompt, role="editorial")
    raw_trends = data if isinstance(data, list) else (data.get("trends", []) if isinstance(data, dict) else [])
    items: List[TrendItem] = []
    for t in raw_trends[:6]:
        if isinstance(t, dict):
            try:
                items.append(TrendItem(**t))
            except Exception:
                continue
    brief = TrendBrief(updated_at=datetime.now(timezone.utc).isoformat(), trends=items)
    write_json("trend_brief.json", brief.model_dump())
    return brief


def load_active_trends() -> TrendBrief:
    raw = read_json("trend_brief.json", None)
    if not raw:
        return TrendBrief(updated_at="", trends=[])
    try:
        return TrendBrief(**raw)
    except Exception:
        return TrendBrief(updated_at="", trends=[])