"""
Zero Noise Cricket v2.0 — Dept 3A: Reels Script Studio (Live Explainers + Evergreen Cricket History)
Workers inside this studio:
  1. Researcher / Evergreen Historian (picks live story OR next unused iconic cricket history moment)
  2. 3-Script Writer (writes 3 distinct Hinglish scripts: Dramatic Hook, Data Punchy, Fan Debate)
  3. Script Auditor (/10 rubric across Hook, Pacing, Accuracy, Hinglish Naturalness -> picks winner)
  4. Dedicated Engaging Reel Caption Writer
"""

from __future__ import annotations

import json
from typing import List, Literal

from core.key_pool import call_json
from core.schemas import RawFeedItem, ReelScene, ReelScriptPackage, TrendBrief
from core.state_store import read_json, write_json


EVERGREEN_CRICKET_HISTORY_VAULT = [
    ("2001 Eden Gardens Miracle: How VVS Laxman 281 & Rahul Dravid 180 broke Australia's 16-Test streak", "VVS Laxman Rahul Dravid 2001 Test India"),
    ("1983 World Cup: Kapil Dev's 175* vs Zimbabwe — the greatest ODI knock nobody saw on TV", "Kapil Dev 1983 World Cup India"),
    ("2007 T20 World Cup Bowl-Out: MS Dhoni's genius trick that stunned Pakistan", "MS Dhoni 2007 T20 World Cup India"),
    ("1998 Desert Storm Sharjah: Sachin Tendulkar's back-to-back tons against Warne & Australia", "Sachin Tendulkar Sharjah 1998 India"),
    ("2022 MCG Classic: Virat Kohli's 82* & the two sixes off Haris Rauf that defied physics", "Virat Kohli 82 MCG India vs Pakistan"),
    ("2011 World Cup Final: Why MS Dhoni promoted himself ahead of Yuvraj Singh", "MS Dhoni 2011 World Cup final six India"),
    ("2010 Nagpur Masterclass: Dale Steyn's 7/51 — the deadliest reverse-swing spell in India", "Dale Steyn bowling celebration South Africa"),
    ("2019 Headingley Miracle: Ben Stokes' 135* and the 1-wicket Ashes heist", "Ben Stokes Headingley 2019 celebration England"),
    ("2021 Gabba Breach: How an injured India B-team ended Australia's 32-year fortress", "Rishabh Pant Gabba 2021 India"),
    ("1999 Chennai Test: Wasim Akram & Saqlain Mushtaq vs Sachin's agonizing 136", "Sachin Tendulkar 1999 Chennai Test India"),
    ("2007 Durban: Yuvraj Singh's 6 sixes in 6 balls right after Flintoff's sledge", "Yuvraj Singh 6 sixes 2007 India"),
    ("2013 Champions Trophy Final: Dhoni's bold gamble giving Ishant Sharma the 18th over", "MS Dhoni Ishant Sharma 2013 Champions Trophy"),
]


def _pick_evergreen_topic() -> tuple[str, str]:
    used: List[str] = read_json("evergreen_history_used.json", [])
    used_set = set(used)
    for topic, query in EVERGREEN_CRICKET_HISTORY_VAULT:
        if topic not in used_set:
            used.append(topic)
            write_json("evergreen_history_used.json", used)
            return topic, query
    # Reset vault cleanly once every iconic story has been told
    topic, query = EVERGREEN_CRICKET_HISTORY_VAULT[0]
    write_json("evergreen_history_used.json", [topic])
    return topic, query


def _draft_three_scripts(
    mode: Literal["live_explainer", "evergreen_history"],
    topic_brief: str,
    trends: TrendBrief,
    qa_feedback: str = "",
) -> List[dict]:
    trend_txt = "\n".join(f"- {t.trend_name}: {t.cricket_angle}" for t in trends.trends[:4]) or "None active."
    fb = f"\nVISUAL QA FIX INSTRUCTION (MUST OBEY): {qa_feedback}\n" if qa_feedback else ""

    prompt = (
        "You are the Lead Reel Scriptwriter for @zeronoisecricket.\n"
        f"MODE: {mode}\nTOPIC BRIEF:\n{topic_brief}\n\n"
        f"ACTIVE TRENDS (optional hook spice):\n{trend_txt}\n{fb}\n"
        "Write 3 DISTINCT 30-to-40 second Hinglish Instagram Reel scripts (5 to 6 scenes each):\n"
        "  1) Dramatic Storytelling Hook (goosebumps / tension)\n"
        "  2) Sharp Data & Tactical Breakdown (mind-blowing numbers)\n"
        "  3) Relatable Fan Debate / Controversy Hook (triggers comments)\n\n"
        "STRICT RULES:\n"
        "- Natural Indian cricket Hinglish (spoken English + Hindi mix, zero robotic phrasing, zero stage directions like '[pause]' inside narration).\n"
        "- Scene 1 MUST hook in under 2.5 seconds.\n"
        "- Every scene chooses one animation_style from: "
        "zoom_punch, ken_burns_pan, stat_counter_pop, scoreboard_slide, cutout_reveal, split_compare, kinetic_quote, timeline_flash.\n"
        "- on_screen_text: max 6 punchy words ALL CAPS.\n"
        "- player_query: exact cricketer + jersey/format for real photo search.\n\n"
        'Return strict JSON: {"scripts": [{"angle": "...", "topic": "...", "cover_headline": "3-6 WORDS ALL CAPS", '
        '"cover_highlight": "1-2 WORDS", "cover_eyebrow": "CRICKET HISTORY|BREAKING REEL|TACTICAL REEL", '
        '"theme_accent": "#F5B800|#00E5FF|#EF4444", "trend_used": "", '
        '"scenes": [{"scene_number": 1, "narration": "...", "on_screen_text": "...", '
        '"animation_style": "zoom_punch", "stat_badge": "", "player_query": "...", "jersey_context": "..."}]}]}'
    )
    data = call_json(prompt, role="editorial")
    scripts = data.get("scripts", [])[:3]
    if not scripts:
        raise ValueError("Reel Scriptwriter returned zero scripts")
    return scripts


def _audit_three_scripts(scripts: List[dict]) -> tuple[int, float]:
    prompt = (
        "You are the Senior Script Auditor for @zeronoisecricket.\n"
        "Rate each of the 3 Reel scripts out of 10 across:\n"
        "  - 3-Second Hook Strength\n  - Retention Pacing\n  - Factual Cricket Accuracy\n  - Natural Hinglish Flow\n  - Share & Comment Potential\n"
        f"SCRIPTS:\n{json.dumps(scripts, indent=2)[:7000]}\n\n"
        'Return strict JSON: {"winner_index": 0, "scores": [8.4, 9.2, 7.8], "rationale": "..."}'
    )
    audit = call_json(prompt, role="auditor")
    idx = max(0, min(int(audit.get("winner_index", 0)), len(scripts) - 1))
    scores = audit.get("scores", [8.5] * len(scripts))
    raw_s = scores[idx] if isinstance(scores, list) and idx < len(scores) else 8.5
      if isinstance(raw_s, dict):
          nums = [float(v) for v in raw_s.values() if isinstance(v, (int, float))]
          win_score = sum(nums) / len(nums) if nums else 8.5
      else:
          try:
              win_score = float(raw_s)
          except (TypeError, ValueError):
              win_score = 8.5  

    return idx, win_score


def _write_reel_caption(script_obj: dict, mode: str, trends: TrendBrief) -> dict:
    """Dedicated Engaging Reel Caption Writer."""
    trend_names = ", ".join(t.trend_name for t in trends.trends[:3]) or "None"
    prompt = (
        "You are the Dedicated Instagram Reel Caption Writer for @zeronoisecricket.\n"
        f"MODE: {mode}\nTOPIC: {script_obj.get('topic')}\nCOVER: {script_obj.get('cover_headline')}\n"
        f"ACTIVE TRENDS: {trend_names}\n\n"
        "Write an engaging Reel caption:\n"
        "- Line 1: Curiosity / nostalgia hook.\n"
        "- Line 2: Direct comment debate question.\n"
        "- 6-8 clean cricket hashtags.\n"
        'Return strict JSON: {"caption": "...", "hashtags": ["#Cricket", ...]}'
    )
    return call_json(prompt, role="editorial")


def produce_reel_script_package(
    mode: Literal["live_explainer", "evergreen_history"],
    live_items: List[RawFeedItem],
    trends: TrendBrief,
    qa_feedback: str = "",
) -> ReelScriptPackage:
    if mode == "evergreen_history" or not live_items:
        mode = "evergreen_history"
        topic, query = _pick_evergreen_topic()
        topic_brief = f"Evergreen Cricket History Topic: {topic}\nPrimary Visual Subject: {query}"
    else:
        topic_brief = "\n".join(f"- {i.title}: {i.summary[:180]}" for i in live_items[:6])

    scripts = _draft_three_scripts(mode, topic_brief, trends, qa_feedback=qa_feedback)
    win_idx, win_score = _audit_three_scripts(scripts)
    chosen = scripts[win_idx]

    cap_data = _write_reel_caption(chosen, mode, trends)
    hashtags = [str(h).strip() for h in cap_data.get("hashtags", []) if str(h).strip()][:10]
    raw_cap = str(cap_data.get("caption", "")).strip()
    full_cap = f"{raw_cap}\n\n{' '.join(hashtags)}" if hashtags and not any(h in raw_cap for h in hashtags[:2]) else raw_cap

    scenes = [ReelScene(**s) for s in chosen.get("scenes", [])[:8]]
    return ReelScriptPackage(
        mode=mode,
        topic=str(chosen.get("topic", "Cricket Deep Dive")),
        cover_headline=str(chosen.get("cover_headline", "CRICKET MASTERCLASS")).upper(),
        cover_highlight=str(chosen.get("cover_highlight", "")).upper(),
        cover_eyebrow=str(chosen.get("cover_eyebrow", "CRICKET HISTORY" if mode == "evergreen_history" else "ZERO NOISE REEL")).upper(),
        theme_accent=str(chosen.get("theme_accent", "#F5B800")),
        scenes=scenes,
        caption=full_cap,
        hashtags=hashtags,
        script_score=win_score,
        trend_used=str(chosen.get("trend_used", "")),
    )
