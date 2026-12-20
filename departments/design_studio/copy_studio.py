"""
Zero Noise Cricket v2.0 — Copy Studio (3-Draft Headline Writer + /10 Auditor + Dedicated Caption Writer)
Uses live Trend Radar briefs to weave relatable hooks without ever sacrificing factual accuracy.
"""

from __future__ import annotations

import json
from typing import List

from core.key_pool import call_json
from core.schemas import ClassifiedStory, CopyPackage, HeadlineAuditResult, HeadlineCandidate, TrendBrief


def _draft_three_headlines(story: ClassifiedStory, trends: TrendBrief, qa_feedback: str = "") -> List[HeadlineCandidate]:
    trend_lines = [f"- {t.trend_name}: {t.cricket_angle}" for t in trends.trends[:4]]
    trend_ctx = "\n".join(trend_lines) if trend_lines else "None active."
    fb_block = f"\nVISUAL QA FIX INSTRUCTION (MUST OBEY): {qa_feedback}\n" if qa_feedback else ""

    prompt = (
        "You are the Senior Headline Copywriter for @zeronoisecricket.\n"
        "Write 3 DISTINCT headline + subline candidates for this verified cricket story:\n"
        "  1) Dramatic Impact Angle\n"
        "  2) Sharp Stat/Fact Angle\n"
        "  3) Fan Debate / Relatable Angle (weave an active trend ONLY if it fits naturally)\n\n"
        f"STORY FACTS:\n{story.model_dump_json(indent=2)}\n\n"
        f"ACTIVE TRENDS:\n{trend_ctx}\n{fb_block}\n"
        "RULES:\n"
        "- Headline: 6 to 11 words, ALL CAPS, punchy, 100% factually accurate.\n"
        "- highlight_phrase: 2 to 4 exact words from the headline to highlight in gold.\n"
        "- Subline: 1 crisp factual sentence (10 to 20 words) with exact score/margin/context.\n"
        "- NEVER use generic fillers like 'CRICKET UPDATE' or invent numbers not in STORY FACTS.\n\n"
        'Return strict JSON: {"candidates": [{"headline": "...", "highlight_phrase": "...", "subline": "...", "angle": "..."}]}'
    )
    data = call_json(prompt, role="editorial")
    cands = [HeadlineCandidate(**c) for c in data.get("candidates", [])[:3]]
    if not cands:
        raise ValueError("Headline writer returned zero valid candidates")
    return cands


def _audit_headlines(story: ClassifiedStory, candidates: List[HeadlineCandidate]) -> HeadlineAuditResult:
    cands_json = json.dumps([c.model_dump() for c in candidates], indent=2)
    prompt = (
        "You are the Editorial Auditor for @zeronoisecricket.\n"
        "Score each headline candidate out of 10 based on: Factual Accuracy (must match story stats), "
        "Scroll-Stop Hook Strength, Clarity, and Engagement Potential. Pick the winner_index (0, 1, or 2).\n\n"
        f"STORY FACTS:\n{story.model_dump_json(indent=2)}\n\n"
        f"CANDIDATES:\n{cands_json}\n\n"
        'Return strict JSON: {"winner_index": 0, "scores": [8.5, 9.2, 7.8], "rationale": "short reason"}'
    )
    data = call_json(prompt, role="auditor")
    idx = int(data.get("winner_index", 0))
    idx = max(0, min(idx, len(candidates) - 1))
    scores = [float(s) for s in data.get("scores", [8.0] * len(candidates))][: len(candidates)]
    return HeadlineAuditResult(winner_index=idx, scores=scores, rationale=str(data.get("rationale", "")))


def _write_engaging_caption(story: ClassifiedStory, chosen: HeadlineCandidate, trends: TrendBrief) -> dict:
    """Dedicated Engaging Caption Writer (separate worker from headline writer)."""
    trend_lines = [f"- {t.trend_name} ({t.comment_joke_hook})" for t in trends.trends[:4]]
    trend_ctx = "\n".join(trend_lines) if trend_lines else "None active."

    prompt = (
        "You are the Dedicated Instagram Caption Writer for @zeronoisecricket.\n"
        "Write an engaging, scroll-stopping Instagram caption for this post.\n\n"
        f"STORY FACTS:\n{story.model_dump_json(indent=2)}\n\n"
        f"POST HEADLINE: {chosen.headline}\nPOST SUBLINE: {chosen.subline}\n\n"
        f"ACTIVE TRENDS (optional inspiration):\n{trend_ctx}\n\n"
        "RULES:\n"
        "- Line 1: Instant hook matching the exact fact/stat on the graphic (never contradict the poster!).\n"
        "- Line 2-3: Crisp context or sharp cricket insight (2-3 short lines max).\n"
        "- Final Line: Specific debate question that forces fans to comment (e.g., 'Rate this knock out of 10 👇').\n"
        "- cta_pill: 3-5 word uppercase badge for the card footer (e.g. 'RATE THIS SPELL BELOW!').\n"
        "- hashtags: 6-8 clean, relevant cricket hashtags (without # spam).\n\n"
        'Return strict JSON: {"caption": "...", "cta_pill": "...", "hashtags": ["#Cricket", ...], "trend_used": ""}'
    )
    return call_json(prompt, role="editorial")


def produce_copy_package(story: ClassifiedStory, trends: TrendBrief, qa_feedback: str = "") -> CopyPackage:
    candidates = _draft_three_headlines(story, trends, qa_feedback=qa_feedback)
    audit = _audit_headlines(story, candidates)
    winner = candidates[audit.winner_index]
    win_score = audit.scores[audit.winner_index] if audit.winner_index < len(audit.scores) else 8.0

    cap_data = _write_engaging_caption(story, winner, trends)
    hashtags = [str(h).strip() for h in cap_data.get("hashtags", []) if str(h).strip()][:10]
    raw_caption = str(cap_data.get("caption", "")).strip()
    if hashtags and not any(h in raw_caption for h in hashtags[:2]):
        full_caption = f"{raw_caption}\n\n{' '.join(hashtags)}"
    else:
        full_caption = raw_caption

    return CopyPackage(
        headline=winner.headline,
        highlight_phrase=winner.highlight_phrase,
        subline=winner.subline,
        cta_pill=str(cap_data.get("cta_pill") or "DROP YOUR TAKE BELOW!").upper()[:36],
        caption=full_caption,
        hashtags=hashtags,
        headline_score=win_score,
        trend_used=str(cap_data.get("trend_used", "")),
    )
