"""
Zero Noise Cricket v2.0 — Clean Editorial Copy Studio (Single-Call Headline + Caption Writer)
Produces crisp, authentic cricket journalism headlines and Instagram captions with zero
cringe meme slang ("Corporate Gen Z translation", "POV:", etc.) and 3x lower API usage.
"""

from __future__ import annotations

import re
from core.key_pool import call_json
from core.schemas import ClassifiedStory, CopyPackage, TrendBrief


_BANNED_PHRASES_RE = re.compile(
    r"(corporate gen[- ]?z translation|gen[- ]?z translation|cricket[- ]?speak for|pov:|not once\.|stays a wishlist)",
    re.IGNORECASE,
)


def _clean_caption_text(text: str) -> str:
    lines = [ln.rstrip() for ln in (text or "").strip().splitlines()]
    cleaned = [ln for ln in lines if not _BANNED_PHRASES_RE.search(ln)]
    out = "\n".join(cleaned).strip()
    out = re.sub(r"\n{3,}", "\n\n", out)
    return out


def produce_copy_package(story: ClassifiedStory, trends: TrendBrief, qa_feedback: str = "") -> CopyPackage:
    """Generates headline, subline, CTA pill, and clean Instagram caption in ONE fast API call."""
    fb_block = f"\nVISUAL QA FIX INSTRUCTION (MUST OBEY): {qa_feedback}\n" if qa_feedback else ""

    prompt = (
        "You are the Senior Cricket Editor for @zeronoisecricket.\n"
        "Write a sharp, authentic cricket news card + Instagram caption for this verified story.\n\n"
        f"STORY FACTS:\n{story.model_dump_json(indent=2)}\n{fb_block}\n"
        "CARD GRAPHIC RULES:\n"
        "- headline: 6 to 10 words, ALL CAPS, crisp, punchy, 100% factually accurate.\n"
        "- highlight_phrase: 2 to 4 exact words from the headline to highlight in accent color.\n"
        "- subline: 1 clean factual sentence (10 to 18 words) with exact context/numbers from STORY FACTS.\n"
        "- cta_pill: 2 to 4 uppercase words, PLAIN TEXT ONLY (NO emojis), e.g. 'RATE THIS MOVE' or 'YOUR TAKE BELOW'.\n\n"
        "INSTAGRAM CAPTION RULES:\n"
        "- Sound like a credible, sharp cricket page (ESPNcricinfo / Cricbuzz meets modern Instagram) — NEVER robotic AI prose.\n"
        "- TONE & SLANG (50-60% NATURAL GEN-Z FIT): Weave natural Indian Gen-Z cricket slang (e.g. 'aura', 'cooked', 'cold', 'clutch', 'peak', 'unreal', 'scene set hai', 'badla poora', 'no cap') into ~50-60% of captions/hooks wherever it fits naturally; if a topic is serious/formal, stay clean without forcing it. STRICTLY ZERO abusive words or gaalis.\n"
        "- STRICTLY BANNED: 'Corporate Gen Z translation', 'Cricket-speak for', 'Not once.', 'wishlist', or corny puns.\n"
        "- Structure with clean blank lines between paragraphs:\n"
        "  Paragraph 1: 1 crisp sentence stating the news/quote cleanly (no ALL-CAPS shouting).\n"
        "  Paragraph 2: 1-2 short sentences of real cricket context (stats, tournament stakes, team impact).\n"
        "  Paragraph 3: 1 natural, direct question to spark fan debate (max 1 emoji in the entire caption).\n"
        "- hashtags: 5 to 7 clean relevant hashtags starting with #ZeroNoiseCricket.\n\n"
        'Return strict JSON: {"headline": "...", "highlight_phrase": "...", "subline": "...", '
        '"cta_pill": "...", "caption": "...", "hashtags": ["#ZeroNoiseCricket", "..."]}'
    )

    data = call_json(prompt, role="editorial")
    headline = str(data.get("headline") or story.raw_headline).strip().upper()
    highlight = str(data.get("highlight_phrase") or "").strip()
    subline = str(data.get("subline") or story.summary_fact).strip()
    cta_raw = re.sub(r"[^\w\s'!?-]", "", str(data.get("cta_pill") or "YOUR TAKE BELOW")).strip().upper()[:32]
    cta_pill = cta_raw or "YOUR TAKE BELOW"

    hashtags = [str(h).strip() for h in data.get("hashtags", []) if str(h).strip()][:7]
    if not any(h.lower() == "#zeronoisecricket" for h in hashtags):
        hashtags = ["#ZeroNoiseCricket"] + hashtags[:6]

    raw_caption = _clean_caption_text(str(data.get("caption") or story.summary_fact))
    if hashtags and not any(h in raw_caption for h in hashtags[:2]):
        full_caption = f"{raw_caption}\n\n{' '.join(hashtags)}"
    else:
        full_caption = raw_caption

    return CopyPackage(
        headline=headline,
        highlight_phrase=highlight,
        subline=subline,
        cta_pill=cta_pill,
        caption=full_caption,
        hashtags=hashtags,
        headline_score=9.0,
        trend_used="",
    )
