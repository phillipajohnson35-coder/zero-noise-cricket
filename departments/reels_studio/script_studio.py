"""
Zero Noise Cricket v2.0 — Dept 3A: Reels Script Studio (Hydrogen Creator Assistant + Insights Learner + IG SEO)
Workers inside this studio:
  1. Reel Insights Learner Sync (auto-loads state/reels_insights_playbook.json from live IG Insights)
  2. Live Viral Creator & Fan Buzz Scout (free Reddit r/Cricket, r/IPL & Google News cricket debates —
     finds what cricket creators & fans are commenting/arguing about RIGHT NOW)
  3. Autonomous Hydrogen Topic Hunter (invents & discovers original viral topics beyond any hardcoded list:
     - Part-2 Sequels to our own top-performing Reels
     - Adaptations of viral cricket creator debates (money/auction/vs comparisons)
     - Original wildcard cricket debates & upcoming IPL 2027 / next-match deep dives
     - Evergreen iconic cricket stories with hidden WHY/HOW proof)
  4. 3-Script Writer (40-55s detailed scripts + 2-sec hook + SEO keywords + low-friction on-screen poll CTA)
  5. Script Auditor (/10 rubric across 1st-Second Hook, Depth, Stats, SEO Keywords, Like/Comment/Share/Follow)
  6. Instagram SEO Caption Writer (short keyword-rich caption + 3-5 specific cricket hashtags)
  7. Creator Assistant Daily Ideas Brief (/ideas -> Meta-AI-style topic suggestions directly to Telegram)
"""

from __future__ import annotations

import json
import urllib.parse
import xml.etree.ElementTree as ET
from typing import Any, Dict, List, Literal

import requests

from core.key_pool import call_json
from core.schemas import RawFeedItem, ReelScene, ReelScriptPackage, TrendBrief
from core.state_store import read_json, write_json
from departments.agency_brain.data_analyst import refresh_reel_insights_playbook
from departments.publishing.publisher import notify_telegram


EVERGREEN_CRICKET_HISTORY_VAULT = [
    ("2001 Eden Gardens Miracle: How VVS Laxman 281 & Rahul Dravid 180 broke Australia's 16-Test streak", "VVS Laxman Rahul Dravid 2001 Test India", ["VVS Laxman", "Rahul Dravid", "Indian Cricket", "Test Cricket"]),
    ("1983 World Cup: Kapil Dev's 175* vs Zimbabwe — how one knock changed Indian cricket forever", "Kapil Dev 1983 World Cup India", ["Kapil Dev", "1983 World Cup", "Indian Cricket", "ODI"]),
    ("2007 T20 World Cup Bowl-Out: MS Dhoni's tactical trick that stunned Pakistan", "MS Dhoni 2007 T20 World Cup India", ["MS Dhoni", "India vs Pakistan", "T20 World Cup", "Indian Cricket"]),
    ("1998 Desert Storm Sharjah: How Sachin Tendulkar dismantled Shane Warne & Australia", "Sachin Tendulkar Sharjah 1998 India", ["Sachin Tendulkar", "Shane Warne", "Indian Cricket", "ODI"]),
    ("2022 MCG Classic: Virat Kohli's 82* & the exact tactical shift behind the two Haris Rauf sixes", "Virat Kohli 82 MCG India vs Pakistan", ["Virat Kohli", "India vs Pakistan", "T20 World Cup", "Indian Cricket"]),
    ("2011 World Cup Final: Why MS Dhoni promoted himself ahead of Yuvraj Singh — the Muralitharan matchup", "MS Dhoni 2011 World Cup final six India", ["MS Dhoni", "Yuvraj Singh", "2011 World Cup", "Indian Cricket"]),
    ("2010 Nagpur Masterclass: Dale Steyn's 7/51 — how reverse swing tore through India's greatest batting line-up", "Dale Steyn bowling celebration South Africa", ["Dale Steyn", "South Africa Cricket", "Indian Cricket", "Test Cricket"]),
    ("2019 Headingley Miracle: Ben Stokes' 135* — the shot-selection shift that pulled off a 1-wicket heist", "Ben Stokes Headingley 2019 celebration England", ["Ben Stokes", "The Ashes", "England Cricket", "Test Cricket"]),
    ("2021 Gabba Breach: How an injured India B-team cracked Australia's 32-year fortress", "Rishabh Pant Gabba 2021 India", ["Rishabh Pant", "Border Gavaskar Trophy", "Indian Cricket", "Test Cricket"]),
    ("1999 Chennai Test: Wasim Akram & Saqlain Mushtaq vs Sachin Tendulkar's agonizing 136", "Sachin Tendulkar 1999 Chennai Test India", ["Sachin Tendulkar", "Wasim Akram", "India vs Pakistan", "Test Cricket"]),
    ("2007 Durban: Yuvraj Singh's 6 sixes — the swing mechanics and Andrew Flintoff sledge", "Yuvraj Singh 6 sixes 2007 India", ["Yuvraj Singh", "Stuart Broad", "T20 World Cup", "Indian Cricket"]),
    ("2013 Champions Trophy Final: Why MS Dhoni's gamble giving Ishant Sharma the 18th over worked", "MS Dhoni Ishant Sharma 2013 Champions Trophy", ["MS Dhoni", "Ishant Sharma", "Champions Trophy", "Indian Cricket"]),
    ("2024 T20 World Cup Final: How Jasprit Bumrah & Hardik Pandya defended 30 off 30 balls vs South Africa", "Jasprit Bumrah Hardik Pandya 2024 T20 World Cup India", ["Jasprit Bumrah", "Hardik Pandya", "T20 World Cup", "Indian Cricket"]),
    ("2016 IPL Virat Kohli 973 Runs: Why no batter has matched that single-season consistency", "Virat Kohli RCB IPL batting celebration", ["Virat Kohli", "RCB", "IPL", "Indian Cricket"]),
    ("Why Jasprit Bumrah's unique release point makes him statistically unplayable in death overs", "Jasprit Bumrah bowling action India", ["Jasprit Bumrah", "Indian Cricket", "Cricket Analysis", "T20 Cricket"]),
]

UPCOMING_DEEP_DIVE_ANGLES = [
    ("IPL 2027 Strongest Team Breakdown: Which franchise has the deadliest squad balance, death bowling & powerplay firepower — WHY and HOW", "IPL 2027 strongest team cricket players", ["IPL 2027", "IPL Teams", "Indian Cricket", "T20 Cricket"]),
    ("IPL 2027 Dark Horse Watch: Which underrated squad can shock the favourites with smart auction picks — stats, WHY and HOW", "IPL cricket team captain celebration", ["IPL 2027", "IPL Auction", "Indian Cricket", "T20 Cricket"]),
    ("Next Big India Match Preview: Who will be the biggest match-winner based on venue stats, pitch pace & head-to-head matchups — WHY and HOW", "India cricket team batting bowling action", ["Indian Cricket", "Team India", "Match Preview", "Cricket Analysis"]),
    ("IPL 2027 Opening Pairs Ranked: Which franchise's powerplay duo will destroy bowling attacks — strike rates & matchup stats", "IPL cricket openers batting partnership", ["IPL 2027", "IPL Openers", "Indian Cricket", "T20 Cricket"]),
    ("IPL 2027 Death-Over Specialists: Which team's overs 16-20 bowling attack can actually defend 180+ on flat Indian pitches — WHY and HOW", "Jasprit Bumrah Arshdeep Singh IPL bowling", ["Jasprit Bumrah", "Arshdeep Singh", "IPL 2027", "Indian Cricket"]),
    ("Rising Indian Superstars to Watch Next Season: Exact domestic/IPL stats showing WHY they are ready to dominate", "Yashasvi Jaiswal Shubman Gill India cricket", ["Yashasvi Jaiswal", "Shubman Gill", "Indian Cricket", "IPL 2027"]),
]


def _scout_viral_creator_buzz(max_items: int = 12) -> str:
    """Free live scout of hot cricket fan debates & creator viral angles (Reddit r/Cricket, r/IPL + Google News)."""
    items: List[str] = []
    headers = {"User-Agent": "ZeroNoiseCricketBot/2.0 (cricket editorial scout)"}

    # 1. Reddit hot fan discussions (high-comment debates = instant viral Reel topics)
    for sub in ("Cricket", "IPL"):
        try:
            r = requests.get(f"https://www.reddit.com/r/{sub}/hot.json?limit=8", headers=headers, timeout=8)
            if r.status_code == 200:
                for child in r.json().get("data", {}).get("children", []):
                    d = child.get("data", {})
                    title = str(d.get("title", "")).strip()
                    ups = int(d.get("ups", 0) or 0)
                    comms = int(d.get("num_comments", 0) or 0)
                    if title and not d.get("stickied") and (ups >= 40 or comms >= 15):
                        items.append(f"[r/{sub} | {ups} upvotes, {comms} comments] {title[:130]}")
        except Exception:
            pass

    # 2. Google News viral cricket debates (IPL money, player vs player, records, controversies)
    for query in ("IPL 2027 auction salary players debate", "Indian cricket viral stat record comparison"):
        try:
            q_enc = urllib.parse.quote(query)
            r = requests.get(
                f"https://news.google.com/rss/search?q={q_enc}&hl=en-IN&gl=IN&ceid=IN:en",
                headers=headers,
                timeout=8,
            )
            if r.status_code == 200:
                root = ET.fromstring(r.text)
                for it in root.findall(".//item")[:4]:
                    t = (it.findtext("title") or "").strip()
                    if t:
                        items.append(f"[Viral Cricket Buzz] {t[:130]}")
        except Exception:
            pass

    return "\n".join(f"- {x}" for x in items[:max_items]) or "No live viral buzz fetched — invent an original high-debate cricket topic."


def _format_insights_context(playbook: Dict[str, Any]) -> str:
    if not playbook:
        return "No prior Reel insights yet — optimize for debate comments, shareable stats, and clean cricket SEO."
    parts = [
        f"REELS ANALYZED SO FAR: {playbook.get('reels_analyzed', 0)} (Followers: {playbook.get('followers_count', 0)})",
        f"WINNING TOPIC PATTERNS: {'; '.join(playbook.get('winning_topic_patterns', [])[:4]) or 'N/A'}",
        f"WINNING HOOKS: {'; '.join(playbook.get('winning_hooks', [])[:3]) or 'N/A'}",
        f"TOP SEO KEYWORDS: {', '.join(playbook.get('winning_seo_keywords', [])[:6]) or 'N/A'}",
        f"ENGAGEMENT TRIGGERS (Likes/Comments/Shares/Follows): {'; '.join(playbook.get('engagement_triggers', [])[:3]) or 'N/A'}",
        f"AVOID THESE FLOP PATTERNS: {'; '.join(playbook.get('avoid_patterns', [])[:3]) or 'N/A'}",
    ]
    top_samples = playbook.get("top_reel_sample", [])
    if top_samples:
        sample_lines = [
            f"  * \"{s.get('caption_head', '')[:85]}\" (views={s.get('views', 0)}, reach={s.get('reach', 0)}, likes={s.get('likes', 0)}, comments={s.get('comments', 0)}, shares={s.get('shares', 0)})"
            for s in top_samples[:3]
        ]
        parts.append("OUR OWN TOP-PERFORMING REELS (eligible for Part-2 sequels!):\n" + "\n".join(sample_lines))
    if playbook.get("next_high_potential_topics"):
        parts.append(
            "ANALYST-SUGGESTED HIGH-POTENTIAL TOPICS: "
            + " | ".join(playbook["next_high_potential_topics"][:4])
        )
    return "\n".join(parts)


def _pick_evergreen_topic(insights_ctx: str, viral_buzz: str) -> tuple[str, List[str], str]:
    """Uses Gemini 4 Hydrogen + live Reel Insights + viral buzz to autonomously invent/pick a viral evergreen or Part-2 cricket Reel."""
    used: List[str] = read_json("evergreen_history_used.json", [])
    recent_block = "\n".join(f"- {u}" for u in used[-18:]) or "None yet."

    prompt = (
        "You are an elite Instagram Cricket Creator Assistant (like Meta AI Creator Assistant + Cricket Strategist) for @zeronoisecricket.\n"
        "DO NOT rely on boring recycled lists — INVENT or DISCOVER ONE original, ultra-engaging evergreen or comparison cricket Reel topic "
        "that makes people LIKE, COMMENT, SHARE with friends, and FOLLOW.\n\n"
        "Pick the strongest angle among these proven viral formats:\n"
        "  A) PART-2 SEQUEL to one of our own top-performing Reels (if listed in insights below) with a fresh rivalry/comparison.\n"
        "  B) HEAD-TO-HEAD PLAYER COMPARISON / DEBATE (e.g., 'Player A vs Player B — who's actually better under pressure / bigger six-hitter?') ending with a 1-letter on-screen poll ('COMMENT A OR B').\n"
        "  C) HIDDEN EVERGREEN CRICKET MASTERCLASS / UNTOLD TACTICAL STORY (iconic World Cup, IPL, India-Pak, Ashes, or legend moment) explaining exact WHY & HOW with stats.\n\n"
        f"LEARNED FROM OUR OWN INSTAGRAM REELS INSIGHTS:\n{insights_ctx}\n\n"
        f"WHAT CRICKET FANS & CREATORS ARE DEBATING RIGHT NOW:\n{viral_buzz}\n\n"
        f"RECENTLY COVERED (DO NOT REPEAT):\n{recent_block}\n\n"
        'Return strict JSON: {"topic": "clear high-curiosity title", '
        '"format_type": "part2_sequel|vs_comparison|evergreen_story|money_or_record_debate", '
        '"visual_subject": "exact cricket player(s) + jersey for real photo search", '
        '"seo_keywords": ["Exact Player", "Team", "Tournament/Format", "Indian Cricket"], '
        '"poll_cta": "short 3-5 word on-screen poll like COMMENT A OR V or COMMENT YES OR NO", '
        '"why_it_will_go_viral": "1 sentence on why fans will like/comment/share/follow", '
        '"key_questions_to_answer": ["Why...", "How...", "Which exact stats prove this..."]}'
    )
    try:
        picked = call_json(prompt, role="editorial")
        topic = str(picked.get("topic", "")).strip()
        vis = str(picked.get("visual_subject", "")).strip()
        kws = [str(k).strip() for k in picked.get("seo_keywords", []) if str(k).strip()][:5]
        poll_cta = str(picked.get("poll_cta", "")).strip().upper()[:38]
        qs = picked.get("key_questions_to_answer", [])
        if topic:
            used.append(topic)
            write_json("evergreen_history_used.json", used[-50:])
            q_lines = "\n".join(f"  - {q}" for q in qs[:4]) if isinstance(qs, list) else ""
            brief = (
                f"Autonomous Viral Cricket Topic ({picked.get('format_type', 'evergreen')}): {topic}\n"
                f"Primary Visual Subject: {vis}\n"
                f"Mandatory Instagram SEO Keywords: {', '.join(kws)}\n"
                f"On-Screen Poll CTA: {poll_cta}\n"
                f"Viral Growth Trigger: {picked.get('why_it_will_go_viral', '')}\n"
                f"Questions the script MUST clearly explain with stats:\n{q_lines}"
            )
            return brief, kws, poll_cta
    except Exception:
        pass

    # Deterministic fallback from curated vault
    used_set = set(used)
    for topic, query, kws in EVERGREEN_CRICKET_HISTORY_VAULT:
        if topic not in used_set:
            used.append(topic)
            write_json("evergreen_history_used.json", used[-50:])
            return (
                f"Evergreen Cricket History Topic: {topic}\n"
                f"Primary Visual Subject: {query}\n"
                f"Mandatory Instagram SEO Keywords: {', '.join(kws)}"
            ), kws, "COMMENT YOUR TAKE BELOW"
    topic, query, kws = EVERGREEN_CRICKET_HISTORY_VAULT[0]
    write_json("evergreen_history_used.json", [topic])
    return f"Evergreen Cricket History Topic: {topic}\nPrimary Visual Subject: {query}", kws, "COMMENT YOUR TAKE BELOW"


def _pick_upcoming_topic(
    live_items: List[RawFeedItem],
    trends: TrendBrief,
    insights_ctx: str,
    viral_buzz: str,
) -> tuple[str, List[str], str]:
    """Uses Gemini 4 Hydrogen (#1 priority) + live Reel Insights + live viral creator buzz to self-discover the hottest topic."""
    used_upcoming: List[str] = read_json("upcoming_reels_used.json", [])
    headlines = "\n".join(f"- {i.title}: {i.summary[:160]}" for i in live_items[:10]) or "No live RSS items."
    trend_txt = "\n".join(f"- {t.trend_name}: {t.cricket_angle}" for t in trends.trends[:4]) or "None."
    recent_block = "\n".join(f"- {u}" for u in used_upcoming[-18:]) or "None yet."

    prompt = (
        "You are an elite Instagram Cricket Creator Assistant (like Meta AI Creator Assistant) for @zeronoisecricket.\n"
        "INVENT or DISCOVER ONE original, high-retention cricket Reel topic engineered to maximize LIKES, COMMENTS, SHARES, and FOLLOWS — "
        "NOT a boring news summary, and NOT limited to generic templates.\n\n"
        "Choose the highest-virality angle right now across these 4 engines:\n"
        "  1) PART-2 SEQUEL / WINNING FORMAT REPEAT: Build on what already got high views/shares on our page (from Insights below).\n"
        "  2) VIRAL COMPETITOR / FAN BUZZ ADAPTATION: Spot a hot debate fans are arguing about right now (e.g., 'Will Vaibhav Suryavanshi get big IPL money?', 'Abhishek vs Jaiswal — who's deadlier?', auction steals, selection controversies) and turn it into a sharp stats-backed Reel.\n"
        "  3) UPCOMING IPL 2027 / NEXT MATCH DEEP DIVE: Which IPL 2027 team is strongest / dark horse, OR who will dominate the next big match with exact venue/matchup stats — WHY and HOW.\n"
        "  4) ORIGINAL PROVOCATIVE CRICKET QUESTION: A fresh money, contract, record, or tactical question with big numbers on screen + a 1-letter on-screen poll ('COMMENT A OR B' / 'COMMENT YES OR NO').\n\n"
        f"LEARNED FROM OUR OWN INSTAGRAM REELS INSIGHTS:\n{insights_ctx}\n\n"
        f"LIVE VIRAL CRICKET BUZZ (Reddit & Cricket Debates RIGHT NOW):\n{viral_buzz}\n\n"
        f"CURRENT CRICKET CONTEXT (upcoming fixtures & squad updates):\n{headlines}\n\n"
        f"ACTIVE TRENDS:\n{trend_txt}\n\n"
        f"RECENTLY COVERED TOPICS (DO NOT REPEAT):\n{recent_block}\n\n"
        'Return strict JSON: {"topic": "clear specific high-curiosity question/title", '
        '"format_type": "part2_sequel|viral_buzz_adaptation|upcoming_deep_dive|original_debate", '
        '"visual_subject": "exact cricket player(s) or team + jersey for real photo search", '
        '"seo_keywords": ["Exact Player", "Exact Team", "IPL 2027", "Indian Cricket"], '
        '"poll_cta": "short 3-5 word on-screen poll like COMMENT A OR B or COMMENT YES OR NO", '
        '"why_it_will_go_viral": "1 sentence on why fans will like/comment/share/follow", '
        '"key_questions_to_answer": ["Why...", "How...", "Which exact stats prove this..."]}'
    )
    try:
        picked = call_json(prompt, role="editorial")
        topic = str(picked.get("topic", "")).strip()
        vis = str(picked.get("visual_subject", "")).strip()
        kws = [str(k).strip() for k in picked.get("seo_keywords", []) if str(k).strip()][:5]
        poll_cta = str(picked.get("poll_cta", "")).strip().upper()[:38]
        qs = picked.get("key_questions_to_answer", [])
        if topic:
            used_upcoming.append(topic)
            write_json("upcoming_reels_used.json", used_upcoming[-50:])
            q_lines = "\n".join(f"  - {q}" for q in qs[:4]) if isinstance(qs, list) else ""
            brief = (
                f"Autonomous Viral Cricket Topic ({picked.get('format_type', 'upcoming')}): {topic}\n"
                f"Primary Visual Subject: {vis}\n"
                f"Mandatory Instagram SEO Keywords: {', '.join(kws)}\n"
                f"On-Screen Poll CTA: {poll_cta}\n"
                f"Viral Growth Trigger: {picked.get('why_it_will_go_viral', '')}\n"
                f"Questions the script MUST clearly explain with stats:\n{q_lines}\n"
                f"Live Context:\n{headlines[:800]}"
            )
            return brief, kws, poll_cta
    except Exception:
        pass

    # Deterministic fallback rotation from UPCOMING_DEEP_DIVE_ANGLES
    used_set = set(used_upcoming)
    for topic, query, kws in UPCOMING_DEEP_DIVE_ANGLES:
        if topic not in used_set:
            used_upcoming.append(topic)
            write_json("upcoming_reels_used.json", used_upcoming[-50:])
            return (
                f"Upcoming Cricket Deep-Dive Topic: {topic}\n"
                f"Primary Visual Subject: {query}\n"
                f"Mandatory Instagram SEO Keywords: {', '.join(kws)}\n"
                f"Live Context:\n{headlines[:600]}"
            ), kws, "COMMENT YOUR PICK BELOW"
    topic, query, kws = UPCOMING_DEEP_DIVE_ANGLES[0]
    return f"Upcoming Cricket Deep-Dive Topic: {topic}\nPrimary Visual Subject: {query}", kws, "COMMENT YOUR PICK BELOW"


def _draft_three_scripts(
    mode: Literal["live_explainer", "evergreen_history"],
    topic_brief: str,
    seo_keywords: List[str],
    poll_cta: str,
    insights_ctx: str,
    trends: TrendBrief,
    qa_feedback: str = "",
) -> List[dict]:
    trend_txt = "\n".join(f"- {t.trend_name}: {t.cricket_angle}" for t in trends.trends[:4]) or "None active."
    fb = f"\nVISUAL QA FIX INSTRUCTION (MUST OBEY): {qa_feedback}\n" if qa_feedback else ""
    kw_str = ", ".join(seo_keywords) if seo_keywords else "Exact player name, team name, tournament/format"

    prompt = (
        "You are the Lead Cricket Analyst & Viral Reel Scriptwriter for @zeronoisecricket.\n"
        f"MODE: {mode}\nTOPIC BRIEF:\n{topic_brief}\n\n"
        f"MANDATORY INSTAGRAM SEO KEYWORDS (must appear naturally in Scene 1 & key on_screen_text): {kw_str}\n"
        f"TARGET ON-SCREEN POLL CTA (for final scene): {poll_cta or 'COMMENT A OR B'}\n\n"
        f"LEARNED FROM OUR INSTAGRAM REELS INSIGHTS:\n{insights_ctx}\n\n"
        f"ACTIVE TRENDS (optional hook spice):\n{trend_txt}\n{fb}\n"
        "Write 3 DISTINCT, DEEPLY DETAILED 40-to-55 second English Instagram Reel scripts (6 to 7 scenes each) that leave ZERO confusion:\n"
        "  1) Tactical 'WHY & HOW' Breakdown (explains exact mechanism, matchup, contract value, or squad balance with numbers)\n"
        "  2) Stats-First Prediction / Head-to-Head Proof (backs every claim with concrete strike rates, economy, averages, or auction/venue data)\n"
        "  3) Bold Fan Debate Hook + Deep Proof (opens with a provocative question/comparison to ignite comments & shares, then proves it with stats)\n\n"
        "STRICT RULES:\n"
        "- Clear, punchy, broadcast-grade Indian sports English (works cleanly with en-IN-PrabhatNeural TTS; zero stage directions like '[pause]' or emojis inside narration).\n"
        "- NEVER be vague or shallow — explain the exact WHY and HOW in every script.\n"
        "- FIRST-SECOND HOOK: Scene 1 MUST grab attention in under 2 seconds with a bold question or shocking stat AND include at least one exact SEO keyword (player, team, or tournament) in `on_screen_text`.\n"
        "- Structure across 6-7 scenes: Instant 2-sec Hook -> Context/Setup -> Proof #1 (HOW + stat) -> Proof #2 (WHY + stat) -> X-Factor/Counter-point -> Clear Verdict + Low-Friction On-Screen Poll CTA (e.g., 'Comment A or B', share with a friend, follow @zeronoisecricket).\n"
        "- Every scene chooses one animation_style from: "
        "zoom_punch, ken_burns_pan, stat_counter_pop, scoreboard_slide, cutout_reveal, split_compare, kinetic_quote, timeline_flash.\n"
        "- on_screen_text: max 6 punchy words ALL CAPS (keep keywords readable and never cut off).\n"
        "- stat_badge: short crisp stat pill (e.g., 'SR 168.4', '₹18 CR?', 'ECON 6.42', '281 RUNS') whenever a number is cited.\n"
        "- player_query: exact real cricketer name + jersey/format for real cricket photo search (NEVER a city, temple, or generic stadium).\n\n"
        'Return strict JSON: {"scripts": [{"angle": "...", "topic": "...", '
        '"seo_keywords": ["Virat Kohli", "Indian Cricket", "IPL 2027"], '
        '"poll_cta": "COMMENT A OR B", '
        '"cover_headline": "3-6 WORDS ALL CAPS", "cover_highlight": "1-2 WORDS", '
        '"cover_eyebrow": "CRICKET HISTORY|IPL 2027 ANALYSIS|MATCH PREVIEW|TACTICAL DEEP DIVE|FAN DEBATE", '
        '"theme_accent": "#F5B800|#00E5FF|#EF4444", "trend_used": "", '
        '"scenes": [{"scene_number": 1, "narration": "...", "on_screen_text": "...", '
        '"animation_style": "zoom_punch", "stat_badge": "", "player_query": "...", "jersey_context": "..."}]}]}'
    )
    data = call_json(prompt, role="editorial")
    scripts = data.get("scripts", [])[:3]
    if not scripts:
        raise ValueError("Reel Scriptwriter returned zero scripts")
    return scripts


def _audit_three_scripts(scripts: List[dict], insights_ctx: str) -> tuple[int, float]:
    prompt = (
        "You are the Senior Script Auditor for @zeronoisecricket.\n"
        f"WHAT WORKS ON OUR PAGE (IG INSIGHTS):\n{insights_ctx}\n\n"
        "Rate each of the 3 Reel scripts out of 10 across:\n"
        "  - First-Second Hook Strength (instant scroll-stopper)\n"
        "  - Analytical Depth (clearly explains WHY and HOW with zero fluff)\n"
        "  - Factual Cricket & Stats Accuracy\n"
        "  - Instagram SEO Keyword Alignment (exact player/team/tournament in on_screen_text)\n"
        "  - Like, Comment (on-screen poll), Share & Follow Growth Potential\n"
        f"SCRIPTS:\n{json.dumps(scripts, indent=2)[:8500]}\n\n"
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


def _write_reel_caption(script_obj: dict, seo_keywords: List[str], poll_cta: str, mode: str, trends: TrendBrief) -> dict:
    """Dedicated Instagram SEO Reel Caption Writer (short keyword-rich caption + 3-5 specific cricket hashtags)."""
    trend_names = ", ".join(t.trend_name for t in trends.trends[:3]) or "None"
    kw_str = ", ".join(seo_keywords[:5]) or "Exact player, team, tournament"
    prompt = (
        "You are the Dedicated Instagram SEO & Growth Caption Writer for @zeronoisecricket.\n"
        f"MODE: {mode}\nTOPIC: {script_obj.get('topic')}\nCOVER: {script_obj.get('cover_headline')}\n"
        f"MANDATORY SEO KEYWORDS (MUST name these exact players, teams, or tournament naturally in the caption): {kw_str}\n"
        f"ON-SCREEN POLL CTA: {poll_cta}\n"
        f"ACTIVE TRENDS: {trend_names}\n\n"
        "Write a SHORT, keyword-rich Instagram Reels caption designed for Instagram SEO categorization & engagement:\n"
        "- Line 1: Bold hook naming the exact player(s), team(s), and tournament/format naturally.\n"
        "- Line 2: 1 concise sentence summarizing the exact WHY/HOW stat takeaway.\n"
        "- Line 3: Direct low-friction comment poll (matching the on-screen poll CTA) + nudge to share & follow @zeronoisecricket.\n"
        "- Hashtags: STRICTLY 3 to 5 specific cricket hashtags matching the exact players, teams, and tournament (NEVER spam 8-15 generic tags).\n"
        'Return strict JSON: {"caption": "...", "hashtags": ["#ViratKohli", "#IndianCricket", "#IPL2027", "#CricketAnalysis"]}'
    )
    return call_json(prompt, role="editorial")


def produce_reel_script_package(
    mode: Literal["live_explainer", "evergreen_history"],
    live_items: List[RawFeedItem],
    trends: TrendBrief,
    qa_feedback: str = "",
) -> ReelScriptPackage:
    # 1. Auto-sync learned Instagram Reels insights (cached 12h so zero redundant API load)
    try:
        insights_playbook = refresh_reel_insights_playbook(force=False, notify=False)
    except Exception:
        insights_playbook = read_json("reels_insights_playbook.json", {})
    insights_ctx = _format_insights_context(insights_playbook)

    # 2. Live scout of what cricket creators & fans are debating right now
    viral_buzz = _scout_viral_creator_buzz(max_items=12)

    if mode == "evergreen_history":
        topic_brief, picked_kws, picked_poll = _pick_evergreen_topic(insights_ctx, viral_buzz)
    else:
        topic_brief, picked_kws, picked_poll = _pick_upcoming_topic(live_items, trends, insights_ctx, viral_buzz)

    scripts = _draft_three_scripts(mode, topic_brief, picked_kws, picked_poll, insights_ctx, trends, qa_feedback=qa_feedback)
    win_idx, win_score = _audit_three_scripts(scripts, insights_ctx)
    chosen = scripts[win_idx]

    script_kws = [str(k).strip() for k in chosen.get("seo_keywords", []) if str(k).strip()]
    seo_keywords = (script_kws or picked_kws or ["Indian Cricket", "Cricket Analysis"])[:5]
    poll_cta = str(chosen.get("poll_cta", "") or picked_poll or "COMMENT YOUR PICK").strip().upper()[:38]

    cap_data = _write_reel_caption(chosen, seo_keywords, poll_cta, mode, trends)
    # Enforce 3-5 specific cricket hashtags for clean Instagram SEO
    hashtags = [str(h).strip() for h in cap_data.get("hashtags", []) if str(h).strip()][:5]
    raw_cap = str(cap_data.get("caption", "")).strip()
    full_cap = f"{raw_cap}\n\n{' '.join(hashtags)}" if hashtags and not any(h in raw_cap for h in hashtags[:2]) else raw_cap

    scenes = [ReelScene(**s) for s in chosen.get("scenes", [])[:8]]
    return ReelScriptPackage(
        mode=mode,
        topic=str(chosen.get("topic", "Cricket Deep Dive")),
        cover_headline=str(chosen.get("cover_headline", "CRICKET MASTERCLASS")).upper(),
        cover_highlight=str(chosen.get("cover_highlight", "")).upper(),
        cover_eyebrow=str(chosen.get("cover_eyebrow", "CRICKET HISTORY" if mode == "evergreen_history" else "TACTICAL DEEP DIVE")).upper(),
        theme_accent=str(chosen.get("theme_accent", "#F5B800")),
        scenes=scenes,
        caption=full_cap,
        hashtags=hashtags,
        seo_keywords=seo_keywords,
        poll_cta=poll_cta,
        script_score=win_score,
        trend_used=str(chosen.get("trend_used", "")),
    )


def generate_creator_assistant_ideas(live_items: List[RawFeedItem], trends: TrendBrief) -> List[Dict[str, Any]]:
    """Meta-AI-Creator-Assistant-style daily brief: Hydrogen invents 4 fresh, ready-to-make Reel ideas
    (Part-2 sequel + Viral Creator adaptation + Upcoming IPL/Match deep dive + Original debate)
    and sends them straight to Telegram."""
    try:
        insights_playbook = refresh_reel_insights_playbook(force=False, notify=False)
    except Exception:
        insights_playbook = read_json("reels_insights_playbook.json", {})
    insights_ctx = _format_insights_context(insights_playbook)
    viral_buzz = _scout_viral_creator_buzz(max_items=12)
    headlines = "\n".join(f"- {i.title}" for i in live_items[:8]) or "None."

    prompt = (
        "You are the personal AI Creator Assistant for @zeronoisecricket (just like Meta AI Creator Assistant).\n"
        "Generate 4 HIGH-POTENTIAL, READY-TO-POST Instagram Reel ideas for today — each engineered to maximize "
        "LIKES, COMMENTS, SHARES, and FOLLOWS:\n"
        "  Idea 1: PART-2 SEQUEL / WINNING FORMAT REPEAT based on our top-performing Reels in Insights.\n"
        "  Idea 2: VIRAL COMPETITOR / FAN DEBATE ADAPTATION from today's hot cricket buzz (e.g., player money/contract question, vs comparison, auction steal).\n"
        "  Idea 3: UPCOMING IPL 2027 OR NEXT MATCH DEEP DIVE (exact WHY & HOW with stats).\n"
        "  Idea 4: ORIGINAL WILDCARD / EVERGREEN HOOK that cricket fans will immediately share with friends.\n\n"
        f"OUR OWN INSTAGRAM REELS INSIGHTS:\n{insights_ctx}\n\n"
        f"LIVE VIRAL CRICKET BUZZ:\n{viral_buzz}\n\n"
        f"LATEST CRICKET HEADLINES:\n{headlines}\n\n"
        'Return strict JSON: {"ideas": [{"title": "...", "why_it_works": "1 crisp sentence", '
        '"two_sec_hook": "exact 2-second opening text hook", "on_screen_poll": "e.g. Comment A or B", '
        '"seo_keywords": ["Player", "Team", "IPL 2027"]}]}'
    )
    data = call_json(prompt, role="editorial")
    ideas = data.get("ideas", [])[:4]
    write_json("creator_assistant_ideas.json", {"ideas": ideas})

    if ideas:
        lines = ["💡 [HYDROGEN CREATOR ASSISTANT — TODAY'S TOP 4 REEL IDEAS]\n"]
        for i, idea in enumerate(ideas, 1):
            kws = ", ".join(idea.get("seo_keywords", [])[:4])
            lines.append(
                f"{i}. {idea.get('title', '')}\n"
                f"   Hook (0-2s): \"{idea.get('two_sec_hook', '')}\"\n"
                f"   Poll: {idea.get('on_screen_poll', '')} | SEO: {kws}\n"
                f"   Why: {idea.get('why_it_works', '')}"
            )
        notify_telegram("\n\n".join(lines)[:3800])
    return ideas
