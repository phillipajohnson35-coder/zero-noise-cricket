"""
Zero Noise Cricket v2.0 — Dept 1C: Strict Fact Extractor & Classifier
Transforms a RawFeedItem into a schema-validated ClassifiedStory.
Returns None cleanly if the item is low-value, vague, or fails Pydantic validation.
"""

from __future__ import annotations

from typing import Optional
from pydantic import ValidationError

from core.key_pool import call_json
from core.schemas import ClassifiedStory, RawFeedItem


CLASSIFIER_PROMPT = """You are the Chief Cricket Fact Extractor for @zeronoisecricket.
Analyze the raw feed item below and decide if it is a high-signal, publishable cricket story.

STRICT RULES:
1. If it is vague, clickbait, betting/fantasy promo, old recap, or lacks concrete facts -> return {{"publishable": false, "reason": "..."}}.
2. Pick the EXACT category:
   - "batting_milestone": ONLY for a real batting landmark (50, 100, 150, 200, fastest fifty/ton). NEVER for a dismissal/duck! stat_value MUST be the exact runs (e.g. "172*", "100"), action_photo_type MUST be "batting_celebration".
   - "bowling_milestone": ONLY for a real bowling landmark (5-wicket haul, 10-wicket match haul, hat-trick). stat_value MUST be exact wickets/figures (e.g. "5/24", "5W", "HAT-TRICK"), stat_label e.g. "5-WICKET HAUL" (NEVER "100" or "RECORD KNOCK"!). action_photo_type MUST be "bowling_celebration".
   - "match_result": ONLY when BOTH team_a, team_b, AND exact match_margin (e.g. "by 6 wickets", "by 42 runs") are explicitly stated.
   - "innings_break": Live match innings break with exact innings_score (e.g. "IND 284/5 (50 ov)") and top_performer_line.
   - "report_rumour": Transfer/selection/injury/insider reports (badge_label MUST be "REPORT" for Tier 1 or "RUMOUR" for Tier 2).
   - "quote_presser": Verified direct quote from a named speaker (speaker + exact_quote required).
   - "stat_record": Concrete verified cricket record/stat milestone.
   - "breaking_news": Major official cricket news (squad announcement, captaincy, injury ruled out, ICC decision).
3. jersey_context MUST match the exact tournament/format (e.g. "India ODI blue jersey", "Perth Scorchers BBL jersey", "Australia Test whites").

4. STRICT AUDIENCE RELEVANCE GATE (HARD REJECT MINOR MATCHES):
   - ONLY publish stories about: (a) India (Men/Women/U-19/India A), (b) ICC tournaments & WTC / Asia Cup, (c) IPL & WPL, (d) BBL, (e) SA20, or (f) major top-tier Test/ODI/T20I bilaterals (AUS, ENG, SA, NZ, PAK, WI, SL).
   - HARD REJECT (return {{"publishable": false, "reason": "minor/associate match"}}) ANY associate or minor match/league (e.g. Nepal, Kuwait, Oman, UAE, Bahrain, Qatar, Singapore, Hong Kong, Malaysia, Uganda, Namibia, PNG, Jersey, club/minor domestic games, etc.) UNLESS it directly involves India or is an ICC World Cup upset.

RAW ITEM:
Title: {title}
Summary: {summary}
Source Domain: {domain} (Tier {tier})
Is Live Scorecard: {is_live}

Return strict JSON:
{{
  "publishable": true,
  "category": "breaking_news|batting_milestone|bowling_milestone|match_result|innings_break|report_rumour|quote_presser|stat_record|birthday_tribute",
  "badge_label": "BREAKING|MILESTONE|RESULT|INNINGS BREAK|REPORT|RUMOUR|QUOTE|STAT",
  "context_eyebrow": "e.g. IND VS SL • ODI or BBL 2026-27",
  "raw_headline": "factual concise headline",
  "summary_fact": "1 crisp factual sentence with exact score/figures",
  "player_name": "",
  "team_a": "",
  "team_b": "",
  "tournament_or_format": "",
  "venue": "",
  "stat_value": "",
  "stat_label": "",
  "match_margin": "",
  "innings_score": "",
  "top_performer_line": "",
  "speaker": "",
  "exact_quote": "",
  "action_photo_type": "batting_celebration|bowling_celebration|match_action|press_conference|portrait",
  "jersey_context": ""
}}
"""


def classify_raw_item(item: RawFeedItem) -> Optional[ClassifiedStory]:
    """Extracts structured facts and validates against ClassifiedStory Pydantic contract."""
    prompt = CLASSIFIER_PROMPT.format(
        title=item.title,
        summary=item.summary,
        domain=item.source_domain,
        tier=item.source_tier,
        is_live=item.is_live_scorecard,
    )
    data = call_json(prompt, role="editorial")
    if not data.get("publishable"):
        return None

    data["source_domain"] = item.source_domain
    data["source_url"] = item.source_url
    data["source_tier"] = item.source_tier
    data.pop("publishable", None)
    data.pop("reason", None)

    try:
        return ClassifiedStory(**data)
    except ValidationError as exc:
        print(f"[Classifier] Rejected invalid story schema: {exc.errors()[0]['msg']}")
        return None
