"""
Zero Noise Cricket v2.0 — Dept 2B: Carousel Strategist, 3-Concept Auditor, Slide Writer & Caption Writer
Produces 5-6 slide save-worthy tactical/stat/debate carousels every 1-2 days,
weaving active Trend Radar hooks where they fit naturally.
"""

from __future__ import annotations

import json
from typing import List

from core.key_pool import call_json
from core.schemas import CarouselDeck, CarouselSlide, RawFeedItem, TrendBrief


def _propose_and_audit_carousel_topic(items: List[RawFeedItem], trends: TrendBrief) -> dict:
    stories_txt = "\n".join(f"- {i.title} ({i.source_domain})" for i in items[:12]) or "- Current international & IPL cricket headlines"
    trends_txt = "\n".join(f"- {t.trend_name}: {t.cricket_angle}" for t in trends.trends[:4]) or "None active."

    # Step 1: Strategist drafts 3 distinct carousel angles
    draft_prompt = (
        "You are the Carousel Strategist for @zeronoisecricket.\n"
        "Propose 3 DISTINCT high-save Instagram carousel concepts (5-6 slides each) based on today's cricket stories:\n"
        "  1) Tactical / Stat Deep-Dive\n"
        "  2) Player/Team Head-to-Head Debate\n"
        "  3) Trending Storyline / Myth-Buster (tie in an active trend if natural)\n\n"
        f"RECENT CRICKET STORIES:\n{stories_txt}\n\n"
        f"ACTIVE TRENDS:\n{trends_txt}\n\n"
        'Return strict JSON: {"concepts": [{"topic": "...", "cover_hook": "...", "angle": "...", "theme_accent": "#F5B800|#00E5FF|#22C55E", "trend_used": ""}]}'
    )
    concepts = call_json(draft_prompt, role="editorial").get("concepts", [])[:3]
    if not concepts:
        raise ValueError("Carousel Strategist returned zero concepts")

    # Step 2: Auditor rates all 3 concepts out of 10 and selects the winner
    audit_prompt = (
        "You are the Carousel Editorial Auditor for @zeronoisecricket.\n"
        "Score each carousel concept out of 10 on: Cover Swipe Hook, Saveability, Factual Richness, and Fan Debate Trigger.\n"
        f"CONCEPTS:\n{json.dumps(concepts, indent=2)}\n\n"
        'Return strict JSON: {"winner_index": 0, "scores": [8.4, 9.1, 7.9], "rationale": "..."}'
    )
    audit = call_json(audit_prompt, role="auditor")
    idx = max(0, min(int(audit.get("winner_index", 0)), len(concepts) - 1))
    scores = audit.get("scores", [8.5] * len(concepts))
    winner = concepts[idx]
    winner["deck_score"] = float(scores[idx]) if idx < len(scores) else 8.5
    return winner


def _write_carousel_slides(concept: dict, items: List[RawFeedItem], qa_feedback: str = "") -> List[CarouselSlide]:
    stories_txt = "\n".join(f"- {i.title}: {i.summary[:160]}" for i in items[:10])
    fb = f"\nVISUAL QA FIX INSTRUCTION (MUST OBEY): {qa_feedback}\n" if qa_feedback else ""

    prompt = (
        "You are the Senior Carousel Slide Writer for @zeronoisecricket.\n"
        f"Expand this winning concept into a tight, studio-grade 6-slide Instagram carousel:\n{json.dumps(concept, indent=2)}\n\n"
        f"VERIFIED CONTEXT:\n{stories_txt}\n{fb}\n"
        "SLIDE STRUCTURE RULES:\n"
        "- Slide 1 (role='cover'): Scroll-stopping cover headline (5-9 words ALL CAPS), highlight_phrase (2-3 words), player_query (main cricketer + jersey).\n"
        "- Slides 2-5 (role='stat_card'|'breakdown'|'comparison'): Each slide has a sharp headline, optional big stat_callout (e.g. '64.2 AVG' or '5/24'), "
        "and 2-3 punchy body_points (max 14 words each — NEVER long paragraphs!).\n"
        "- Slide 6 (role='cta'): Direct fan debate question + save-prompt.\n"
        "- Every number MUST be factually grounded.\n\n"
        'Return strict JSON: {"slides": [{"slide_number": 1, "role": "cover|stat_card|breakdown|comparison|cta", '
        '"eyebrow": "...", "headline": "...", "highlight_phrase": "...", "stat_callout": "", "stat_caption": "", '
        '"body_points": ["..."], "player_query": "...", "jersey_context": "..."}]}'
    )
    raw_slides = call_json(prompt, role="editorial").get("slides", [])
    slides = [CarouselSlide(**s) for s in raw_slides[:7]]
    if len(slides) < 5:
        raise ValueError(f"Expected 5-7 carousel slides, got {len(slides)}")
    return slides


def _write_carousel_caption(concept: dict, slides: List[CarouselSlide], trends: TrendBrief) -> dict:
    """Dedicated Engaging Caption Writer for Carousels."""
    slide_summary = "\n".join(f"Slide {s.slide_number}: {s.headline}" for s in slides)
    trend_hooks = ", ".join(t.trend_name for t in trends.trends[:3]) or "None"

    prompt = (
        "You are the Dedicated Carousel Caption Writer for @zeronoisecricket.\n"
        f"TOPIC: {concept['topic']}\nSLIDES:\n{slide_summary}\nACTIVE TRENDS: {trend_hooks}\n\n"
        "Write a high-save Instagram carousel caption:\n"
        "- Line 1: Curiosity hook that makes readers swipe through all slides.\n"
        "- Line 2-3: Crisp takeaway + 'Save this breakdown for later 🔖'.\n"
        "- Final line: Polarizing cricket debate question for comments.\n"
        "- 6-8 clean cricket hashtags.\n\n"
        'Return strict JSON: {"caption": "...", "hashtags": ["#Cricket", ...]}'
    )
    return call_json(prompt, role="editorial")


def build_carousel_deck(items: List[RawFeedItem], trends: TrendBrief, qa_feedback: str = "") -> CarouselDeck:
    concept = _propose_and_audit_carousel_topic(items, trends)
    slides = _write_carousel_slides(concept, items, qa_feedback=qa_feedback)
    cap = _write_carousel_caption(concept, slides, trends)
    hashtags = [str(h).strip() for h in cap.get("hashtags", []) if str(h).strip()][:10]
    raw_cap = str(cap.get("caption", "")).strip()
    full_cap = f"{raw_cap}\n\n{' '.join(hashtags)}" if hashtags and not any(h in raw_cap for h in hashtags[:2]) else raw_cap

    accent = str(concept.get("theme_accent", "#F5B800"))
    if not accent.startswith("#"):
        accent = "#F5B800"

    return CarouselDeck(
        topic=str(concept["topic"]),
        theme_accent=accent,
        slides=slides,
        caption=full_cap,
        hashtags=hashtags,
        deck_score=float(concept.get("deck_score", 8.5)),
        trend_used=str(concept.get("trend_used", "")),
    )
