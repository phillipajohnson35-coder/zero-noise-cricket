"""
Zero Noise Cricket v2.0 — Dept 3A: Hinglish Viral Reels Script Studio
(Competitor Outlier Scout + Hydrogen Creator Assistant + IG Insights Learner + 4 Visual Worlds + IG SEO)
Workers inside this studio:
  1. Competitor Outlier Sync (pulls winning re-angled patterns from state/competitor_outliers.json)
  2. Reel Insights Learner Sync (auto-loads state/reels_insights_playbook.json from live IG Insights)
  3. Live Viral Creator & Fan Buzz Scout (free Reddit r/Cricket, r/IPL & Google News cricket debates)
  4. Autonomous Topic Hunter (prioritizes viral Indian cricket formats: Squad Shocks, Fan-War Debates,
     Comeback/Auction Journeys, IPL 2027 Playing XI Parts, ICC Ranking Math, Untold History Mysteries)
  5. 3-Script Hinglish Writer (energetic Roman Hinglish for captions + natural Devanagari/Hinglish spoken_tts
     for hi-IN-MadhurNeural + auto-matched visual_template, cover_template, caption_style, and bgm_mood)
  6. Script Auditor (/10 rubric across 0-2s Hook, Hinglish Storytelling, Stats, SEO, Share/Comment Triggers)
  7. Instagram SEO Caption Writer (short Hinglish/English keyword-rich caption + 3-5 specific hashtags)
  8. Creator Assistant Daily Ideas Brief (/ideas -> Top 4 ideas including Competitor Outliers to Telegram)
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
import hashlib
import json
import re
import urllib.parse
import xml.etree.ElementTree as ET
from typing import Any, Dict, List, Literal, Tuple

import requests

from core.key_pool import call_json
from core.schemas import RawFeedItem, ReelScene, ReelScriptPackage, TrendBrief
from core.state_store import read_json, write_json
from departments.agency_brain.data_analyst import refresh_reel_insights_playbook
from departments.intelligence.competitor_scout import get_competitor_outlier_context, scout_competitor_outliers
from departments.publishing.publisher import notify_telegram


EVERGREEN_CRICKET_HISTORY_VAULT = [
    ("2011 World Cup Final Double Toss Mystery: Ek Nahi Do Baar Toss Kyun Hua Tha?!", "MS Dhoni Kumar Sangakkara 2011 World Cup Final India", ["MS Dhoni", "2011 World Cup", "Indian Cricket", "ODI"]),
    ("2001 Eden Gardens Miracle: VVS Laxman 281 & Dravid 180 Ne Australia Ka 16-Test Streak Kaise Toda!", "VVS Laxman Rahul Dravid 2001 Eden Gardens India", ["VVS Laxman", "Rahul Dravid", "Indian Cricket", "Test Cricket"]),
    ("2007 T20 World Cup Bowl-Out: MS Dhoni Ka Masterstroke Jisne Pakistan Ko Hila Diya!", "MS Dhoni 2007 T20 World Cup India", ["MS Dhoni", "India vs Pakistan", "T20 World Cup", "Indian Cricket"]),
    ("1998 Desert Storm Sharjah: Sachin Tendulkar Ne Shane Warne & Australia Ko Kaise Destroy Kiya!", "Sachin Tendulkar Sharjah 1998 India", ["Sachin Tendulkar", "Shane Warne", "Indian Cricket", "ODI"]),
    ("2022 MCG Classic: Virat Kohli 82* — Haris Rauf Ke Wo Do Chhakke Kaise Aaye?", "Virat Kohli 82 MCG India vs Pakistan", ["Virat Kohli", "India vs Pakistan", "T20 World Cup", "Indian Cricket"]),
    ("2011 World Cup Final: MS Dhoni Yuvraj Se Pehle Kyun Aaye? Asli Muralitharan Plan!", "MS Dhoni Yuvraj Singh 2011 World Cup India", ["MS Dhoni", "Yuvraj Singh", "2011 World Cup", "Indian Cricket"]),
    ("2009 IPL Hat-Trick Mystery: Batter Rohit Sharma Ne Mumbai Indians Ke Khilaaf Hat-Trick Kaise Li?!", "Rohit Sharma Deccan Chargers IPL 2009", ["Rohit Sharma", "IPL", "Mumbai Indians", "Indian Cricket"]),
    ("2021 Gabba Breach: Injured India B-Team Ne Australia Ka 32 Saal Ka Fortress Kaise Toda!", "Rishabh Pant Gabba 2021 India", ["Rishabh Pant", "Border Gavaskar Trophy", "Indian Cricket", "Test Cricket"]),
    ("2007 Durban: Yuvraj Singh Ke 6 Sixes — Flintoff Ki Sledge Aur Exact Swing Mechanics!", "Yuvraj Singh 6 sixes 2007 India", ["Yuvraj Singh", "Stuart Broad", "T20 World Cup", "Indian Cricket"]),
    ("2013 Champions Trophy Final: MS Dhoni Ne 18th Over Ishant Sharma Ko Kyun Diya?", "MS Dhoni Ishant Sharma 2013 Champions Trophy", ["MS Dhoni", "Ishant Sharma", "Champions Trophy", "Indian Cricket"]),
    ("2024 T20 World Cup Final: 30 Balls 30 Runs — Bumrah & Hardik Ne Match Kaise Palta!", "Jasprit Bumrah Hardik Pandya 2024 T20 World Cup India", ["Jasprit Bumrah", "Hardik Pandya", "T20 World Cup", "Indian Cricket"]),
    ("2016 IPL Virat Kohli 973 Runs: Kya Koi Batter Ye Record Kabhi Tod Payega?", "Virat Kohli RCB IPL batting celebration", ["Virat Kohli", "RCB", "IPL", "Indian Cricket"]),
]

UPCOMING_DEEP_DIVE_ANGLES = [
    ("IPL 2027 Strongest Playing XI: Kaun Si Team Sabse Khatarnak Hai? Numbers Dekh Ke Shock Ho Jaoge!", "Virat Kohli Rohit Sharma IPL cricket players", ["IPL 2027", "IPL Teams", "Indian Cricket", "T20 Cricket"]),
    ("IPL 2027 Dark Horse Watch: Ye Underrated Team Sabko Shock Kar Sakti Hai!", "Shreyas Iyer Shubman Gill IPL cricket", ["IPL 2027", "IPL Auction", "Indian Cricket", "T20 Cricket"]),
    ("Team India Next Big Series: Kaun Hoga Sabse Bada Match-Winner? Venue & Head-to-Head Proof!", "Virat Kohli Jasprit Bumrah India cricket", ["Indian Cricket", "Team India", "Cricket Analysis", "ODI"]),
    ("IPL 2027 Deadliest Opening Pairs Ranked: Powerplay Mein Kaun Sabse Zyada Tabahi Machayega?", "Yashasvi Jaiswal Abhishek Sharma IPL batting", ["IPL 2027", "IPL Openers", "Indian Cricket", "T20 Cricket"]),
    ("Death-Over Kings: Bumrah vs Arshdeep — 16-20 Overs Mein Asli Baadshah Kaun Hai?", "Jasprit Bumrah Arshdeep Singh India bowling", ["Jasprit Bumrah", "Arshdeep Singh", "IPL 2027", "Indian Cricket"]),
    ("Rohit & Kohli Ke Baad Team India Ka Next Superstar Kaun? Gill vs Jaiswal Real Numbers!", "Shubman Gill Yashasvi Jaiswal India cricket", ["Shubman Gill", "Yashasvi Jaiswal", "Indian Cricket", "Team India"]),
]


def _scout_viral_creator_buzz(max_items: int = 16) -> str:
    """Free ₹0 live scout of hot cricket fan debates & creator viral angles across
    Reddit (r/Cricket, r/IPL), X (Twitter), Instagram, and 7-day-filtered cricket news portals."""
    items: List[str] = []
    headers = {"User-Agent": "ZeroNoiseCricketBot/2.0 (cricket editorial scout)"}

    # 1) Reddit live hot cricket discussions
    for sub in ("Cricket", "IPL"):
        try:
            r = requests.get(f"https://www.reddit.com/r/{sub}/hot.json?limit=8", headers=headers, timeout=6)
            if r.status_code == 200:
                for child in r.json().get("data", {}).get("children", []):
                    d = child.get("data", {})
                    title = str(d.get("title", "")).strip()
                    ups = int(d.get("ups", 0) or 0)
                    comms = int(d.get("num_comments", 0) or 0)
                    if title and not d.get("stickied") and (ups >= 40 or comms >= 15):
                        items.append(f"[Reddit r/{sub} | {ups} upvotes, {comms} comments] {title[:130]}")
        except Exception:
            pass

    from email.utils import parsedate_to_datetime as _parse_pubdate
    from datetime import datetime as _dt, timezone as _tz, timedelta as _td
    _cutoff_dt = _dt.now(_tz.utc) - _td(days=3)

    # 2) X (Twitter), Instagram, and multi-portal 7-day viral cricket buzz (₹0, zero paid API)
    buzz_queries = [
        ("X / Twitter Cricket Buzz", '("viral on X" OR "Twitter reacts" OR "X reacts" OR site:x.com) cricket when:3d'),
        ("Instagram Cricket Buzz", '("Instagram" OR "viral reel" OR "Instagram post") cricket cricketer when:3d'),
        (
            "Cricket Portals Buzz",
            "cricket latest news controversy stats (site:espncricinfo.com OR site:cricbuzz.com OR site:crex.live OR site:icc-cricket.com OR site:bcci.tv OR site:sportskeeda.com OR site:crictracker.com) when:3d",
        ),
    ]
    seen_titles: set = set()
    for label, query in buzz_queries:
        try:
            q_enc = urllib.parse.quote(query)
            r = requests.get(
                f"https://news.google.com/rss/search?q={q_enc}&hl=en-IN&gl=IN&ceid=IN:en",
                headers=headers,
                timeout=6,
            )
            if r.status_code == 200:
                root = ET.fromstring(r.text)
                added = 0
                for it in root.findall(".//item")[:8]:
                    t = (it.findtext("title") or "").strip()
                    pub = (it.findtext("pubDate") or "").strip()
                    pub_tag = ""
                    if pub:
                        try:
                            pdt = _parse_pubdate(pub)
                            if pdt.tzinfo is None:
                                pdt = pdt.replace(tzinfo=_tz.utc)
                            if pdt < _cutoff_dt:
                                continue  # Strictly drop stale >3-day-old articles
                            pub_tag = pdt.strftime("%Y-%m-%d")
                        except Exception:
                            pass
                    if t and t.lower() not in seen_titles:
                        seen_titles.add(t.lower())
                        tag_prefix = f"[{label} | {pub_tag}]" if pub_tag else f"[{label}]"
                        items.append(f"{tag_prefix} {t[:130]}")
                        added += 1
                        if added >= 4:
                            break
        except Exception:
            pass

    return "\n".join(f"- {x}" for x in items[:max_items]) or "No live viral buzz fetched — invent an original high-debate cricket topic."


def _format_insights_context(playbook: Dict[str, Any]) -> str:
    if not playbook:
        return "No prior Reel insights yet — optimize for Hinglish curiosity hooks, debate comments, and clean cricket SEO."
    parts = [
        f"REELS ANALYZED SO FAR: {playbook.get('reels_analyzed', 0)} (Followers: {playbook.get('followers_count', 0)})",
        f"WINNING TOPIC PATTERNS: {'; '.join(playbook.get('winning_topic_patterns', [])[:4]) or 'N/A'}",
        f"WINNING HOOKS: {'; '.join(playbook.get('winning_hooks', [])[:3]) or 'N/A'}",
        f"TOP SEO KEYWORDS: {', '.join(playbook.get('winning_seo_keywords', [])[:6]) or 'N/A'}",
        f"ENGAGEMENT TRIGGERS: {'; '.join(playbook.get('engagement_triggers', [])[:3]) or 'N/A'}",
        f"AVOID FLOP PATTERNS: {'; '.join(playbook.get('avoid_patterns', [])[:3]) or 'N/A'}",
    ]
    top_samples = playbook.get("top_reel_sample", [])
    if top_samples:
        sample_lines = [
            f"  * \"{s.get('caption_head', '')[:85]}\" (views={s.get('views', 0)}, likes={s.get('likes', 0)}, comments={s.get('comments', 0)}, shares={s.get('shares', 0)})"
            for s in top_samples[:3]
        ]
        parts.append("OUR OWN TOP-PERFORMING REELS (eligible for Part-2 sequels!):\n" + "\n".join(sample_lines))
    if playbook.get("next_high_potential_topics"):
        parts.append("ANALYST-SUGGESTED TOPICS: " + " | ".join(playbook["next_high_potential_topics"][:4]))
    return "\n".join(parts)



def _load_recent_formats() -> List[str]:
    try:
        hist = read_json("used_reel_formats.json", [])
        if isinstance(hist, list):
            return [str(x) for x in hist[-6:] if isinstance(x, str)]
    except Exception:
        pass
    return []


def _record_used_format(fmt: str, topic: str) -> None:
    try:
        hist = read_json("used_reel_formats.json", [])
        if not isinstance(hist, list):
            hist = []
        clean_fmt = (fmt or "").strip().lower()
        if " vs " in f" {(topic or '').lower()} " or "compare" in (topic or "").lower():
            clean_fmt = "vs_debate"
        if clean_fmt:
            hist.append(clean_fmt)
            write_json("used_reel_formats.json", hist[-15:])
    except Exception:
        pass


def _build_format_rotation_rule() -> str:
    recent = _load_recent_formats()
    recent_topics = _load_recent_topics()
    recent_had_vs = (
        any(f == "vs_debate" for f in recent[-2:])
        or any(" vs " in f" {t.lower()} " for t in recent_topics[-2:])
    )
    if recent_had_vs:
        return (
            "MANDATORY FORMAT ROTATION (STRICT BAN ON COMPARISON REELS THIS RUN!): "
            "Our recent Reels were 'X vs Y' comparisons. DO NOT pick a 'Player A vs Player B' or 'Team A vs Team B' comparison topic this time! "
            "Instead pick ONE of these non-comparison viral formats: "
            "(1) Untold Cricket Mystery / Behind-the-Scenes Conspiracy, "
            "(2) Underdog / Auction / Comeback Story of 1 player, "
            "(3) Squad Shock / Playing XI Tactical Breakdown, "
            "(4) Over-by-Over Iconic Match Storytime, OR "
            "(5) Single-Player Stat-Ladder / Deadpan Tribute / Record-Chase Math."
        )
    return (
        f"RECENT FORMATS USED (ROTATE TO A DIFFERENT CATEGORY!): {recent[-4:] or ['none']}. "
        "MANDATORY HIGH-ENGAGEMENT ROTATION: Prefer our 5 highest-reach viral formats — "
        "(1) Upcoming Records Countdown (`upcoming_records_countdown`), "
        "(2) Team Squad Weakness + A/B/C Poll (`squad_weakness_poll`), "
        "(3) Tribal Contrarian / Rivalry Clash (`tribal_contrarian_arc`), "
        "(4) Rare Moments #4-to-#1 Countdown (`countdown_4_to_1`), OR "
        "(5) Mystery Elimination / 3-Hint Quiz (`legend_elimination_grid` / `three_hint_quiz`). "
        "AVOID generic encyclopedic `standard_explainer` biographies!"
    )


def _pick_evergreen_topic(insights_ctx: str, viral_buzz: str, competitor_ctx: str, focus_angle: str = "", live_reality: str = "") -> tuple[str, List[str], str, str]:
    used: List[str] = read_json("evergreen_history_used.json", [])
    recent_block = "\n".join(f"- {u}" for u in used[-18:]) or "None yet."

    prompt = (
        "You are an elite Global Cricket Reels Strategist for @zeronoisecricket (narrating in crisp Hinglish for cricket fans everywhere).\n"
        "INVENT or DISCOVER ONE ultra-engaging, viral-ready Hinglish evergreen cricket Reel topic about ANY top player, team, or match from across world cricket (India, Australia, England, South Africa, Pakistan, New Zealand, West Indies, Sri Lanka, Afghanistan, Bangladesh, or IPL/global leagues) — NEVER limit topics to Indian players only; pick whoever has the strongest, most gripping story!\n"
        "Prioritize PROVEN viral formats:\n"
        "  1) COMPETITOR OUTLIER RE-ANGLE (if a strong outlier pattern is listed below, adapt it fresh with better stats!)\n"
        "  2) UNTOLD CRICKET MYSTERY / CONSPIRACY (e.g., '2011 WC Final Double Toss', 'Gambhir/Sehwag vs Dhoni', 'Why Pak Players Left IPL', 'Rohit's IPL Hat-Trick')\n"
        "  3) UPCOMING RECORDS COUNTDOWN (`upcoming_records_countdown`) OR TEAM SQUAD WEAKNESS + A/B/C POLL (`squad_weakness_poll`) — HIGHEST VIRAL SHAREABILITY! E.g. 'Next Series mein Rohit/Kohli/Bumrah 4 Bade Records Todenge 🔥' or 'CSK/RCB/MI Ki Sabse Badi Weakness — A, B ya C Kisko Khareedein?'.\n"
        "  ANTI-BORING BIOGRAPHY RULE: NEVER pitch a tired Wikipedia biography everyone already knows (e.g. 'lived in tent -> sold pani puri', 'TC se WC Captain') UNLESS you flip it with a shocking contrarian stat, hidden pattern/tally, or upcoming revenge angle!\n"
        "  MANDATORY NAMED-PLAYER RULE: Unless format_type is `three_hint_quiz` or a pure ICC Rule explainer, `topic` AND `visual_subject` MUST explicitly name the REAL cricketer(s) and exact tournament/year/stat — NEVER pick a generic anonymous title like 'Gully Cricket se IPL Auction Tak' without naming the actual player!\n"
        f"TODAY'S EXACT DATE (IST): {_today_ist_str()}. STRICT TEMPORAL RULE: NEVER frame past tournaments (like Champions Trophy 2025 or already-finished World Cups) as 'upcoming', 'next', or 'after Champions Trophy'! Only reference upcoming series/tournaments after {_today_ist_str()} OR explicitly dated historical throwbacks (e.g., 2011, 2013, 2019).\n"
        "  4) ICONIC OVER-BY-OVER MATCH TURNING POINT OR HIDDEN CRICKET RULE EXPLAINED (timeless cricket history — NEVER pick a recent/finished bilateral squad announcement or 'kiska patta katega' preview in evergreen mode!)\n"        "  5) HEAD-TO-HEAD LEGEND DEBATE ('A vs B — Asli GOAT Kaun?') with round-by-round stats & poll.\n""  6) 3-HINT FACELESS GUESS-THE-PLAYER QUIZ (3 pts / 2 pts / 1 pt escalating stat clues -> mystery reveal).\n""  7) #4 TO #1 RANKED COUNTDOWN STORY (e.g., net bowlers who became IPL stars, wild comebacks, forgotten debuts).\n\n"        f"{live_reality or _fetch_live_current_cricket_reality()}\n\n"
        f"FOCUS ANGLE FOR THIS RUN (prioritize this angle if provided): {focus_angle or 'Auto-select best non-repeating viral angle'}\n\n"
        f"{competitor_ctx}\n\n"
        f"OUR OWN INSTAGRAM REELS INSIGHTS:\n{insights_ctx}\n\n"
        f"LIVE CRICKET FAN DEBATES:\n{viral_buzz}\n\n"
        f"{_build_format_rotation_rule()}\n\n"
        f"RECENTLY COVERED (DO NOT REPEAT):\n{recent_block}\n\n"
        'Return strict JSON: {"topic": "punchy curiosity title", '
        '"format_type": "competitor_reangle|untold_mystery|comeback_story|vs_debate|three_hint_quiz|countdown_4_to_1", '
        '"competitor_inspiration": "@handle or empty string", '
        '"visual_subject": "exact cricket player(s) + jersey for verified photo search", '
        '"seo_keywords": ["Exact Player", "Team", "Tournament/Format", "Indian Cricket"], '
        '"poll_cta": "short 3-4 word engaging debate prompt like NAAM COMMENT KARO or KISKA COMEBACK BEST?", '
        '"key_questions_to_answer": ["Kya hua tha...", "Asli wajah kya thi...", "Kaunse exact stats prove karte hain..."]}'
    )
    try:
        picked = _as_dict(call_json(prompt, role="editorial"))
        topic = str(picked.get("topic", "")).strip()
        vis = str(picked.get("visual_subject", "")).strip()
        kws = [str(k).strip() for k in picked.get("seo_keywords", []) if str(k).strip()][:5]
        poll_cta = str(picked.get("poll_cta", "")).strip().upper()[:38]
        comp_insp = str(picked.get("competitor_inspiration", "")).strip()
        qs = picked.get("key_questions_to_answer", [])
        if topic:
            used.append(topic)
            write_json("evergreen_history_used.json", used[-50:])
            q_lines = "\n".join(f"  - {q}" for q in qs[:4]) if isinstance(qs, list) else ""
            brief = (
                f"Viral Hinglish Evergreen Topic ({picked.get('format_type', 'evergreen')}): {topic}\n"
                f"Primary Visual Subject: {vis}\n"
                f"Mandatory Instagram SEO Keywords: {', '.join(kws)}\n"
                f"On-Screen Poll CTA: {poll_cta}\n"
                f"Questions the script MUST clearly explain with stats:\n{q_lines}"
            )
            return brief, kws, poll_cta, comp_insp
    except Exception:
        pass

    used_set = set(used)
    for topic, query, kws in EVERGREEN_CRICKET_HISTORY_VAULT:
        if topic not in used_set:
            used.append(topic)
            write_json("evergreen_history_used.json", used[-50:])
            return (
                f"Evergreen Cricket Mystery Topic: {topic}\n"
                f"Primary Visual Subject: {query}\n"
                f"Mandatory Instagram SEO Keywords: {', '.join(kws)}"
            ), kws, "COMMENT MEIN BATAO!", ""
    topic, query, kws = EVERGREEN_CRICKET_HISTORY_VAULT[0]
    write_json("evergreen_history_used.json", [topic])
    return f"Evergreen Cricket Mystery Topic: {topic}\nPrimary Visual Subject: {query}", kws, "COMMENT MEIN BATAO!", ""


def _pick_upcoming_topic(
    live_items: List[RawFeedItem],
    trends: TrendBrief,
    insights_ctx: str,
    viral_buzz: str,
    competitor_ctx: str,
) -> tuple[str, List[str], str, str]:
    used_upcoming: List[str] = read_json("upcoming_reels_used.json", [])
    headlines = "\n".join(f"- {i.title}: {i.summary[:160]}" for i in live_items[:10]) or "No live RSS items."
    trend_txt = "\n".join(f"- {t.trend_name}: {t.cricket_angle}" for t in trends.trends[:4]) or "None."
    recent_block = "\n".join(f"- {u}" for u in used_upcoming[-18:]) or "None yet."

    prompt = (
        "You are an elite Global Cricket Reels Strategist for @zeronoisecricket (narrating in crisp Hinglish).\n"
        "INVENT or DISCOVER ONE ultra-clickable Hinglish cricket Reel topic engineered for massive comments, shares, and follows, covering ANY best player, team, series, or tournament across world cricket (India, Australia, England, South Africa, Pakistan, New Zealand, West Indies, Sri Lanka, Afghanistan, Bangladesh, ICC events, and IPL/global leagues) — never restrict to Indian players only.\n"
        "Choose the #1 highest-virality angle across these 5 engines:\n"
        "  1) BREAKING / TODAY'S VERIFIED CRICKET NEWS ONLY (highest priority — MUST come from LIVE NEWS SIGNALS below, NEVER from an old 5-14 day competitor Reel topic!)\n"
        "     Use COMPETITOR OUTLIER PATTERNS ONLY for hook style, pacing, and motion-graphics blueprint — NEVER copy an old news event!\n"
        "  2) SQUAD SHOCK / CAPTAINCY TWIST (e.g., 'No Gill, Rahul?!', 'New Captain Twist', '4 Bade Surprises')\n"
        "  3) IPL 2027 PLAYING XI / AUCTION / SALARY DEBATE (e.g., 'RCB Playing XI Part 1', '₹6 Crore Comeback')\n"
        "  4) ICC RANKING / RECORD CHASE MATH (e.g., 'Kohli #2 se #1 Kaise Banenge? Exact Points Math!')\n"
        "  5) FAN-WAR DEBATE / VS COMPARISON ('IPL vs PSL', 'Gill vs Jaiswal', 'RCB vs CSK') with round-by-round proof.\n\n"
        f"{competitor_ctx}\n\n"
        f"OUR OWN INSTAGRAM REELS INSIGHTS:\n{insights_ctx}\n\n"
        f"LIVE VIRAL CRICKET BUZZ (Reddit & Debates RIGHT NOW):\n{viral_buzz}\n\n"
        f"CURRENT CRICKET NEWS & SQUAD CONTEXT:\n{headlines}\n\n"
        f"ACTIVE TRENDS:\n{trend_txt}\n\n"
        f"{_build_format_rotation_rule()}\n\n"
        f"RECENTLY COVERED TOPICS (DO NOT REPEAT):\n{recent_block}\n\n"
        'Return strict JSON: {"topic": "clear high-curiosity title", '
        '"format_type": "competitor_reangle|squad_shock|ipl2027_xi|ranking_math|vs_debate", '
        '"competitor_inspiration": "@handle or empty string", '
        '"visual_subject": "exact cricket player(s) + jersey for verified photo search", '
        '"seo_keywords": ["Exact Player", "Exact Team", "IPL 2027", "Indian Cricket"], '
        '"poll_cta": "short 3-5 word Hinglish poll like COMMENT A YA B or GILL YA ROHIT?", '
        '"key_questions_to_answer": ["Kya hua...", "Exact stats / math kya hai...", "Verdict kya hai..."]}'
    )
    try:
        picked = _as_dict(call_json(prompt, role="editorial"))
        topic = str(picked.get("topic", "")).strip()
        vis = str(picked.get("visual_subject", "")).strip()
        kws = [str(k).strip() for k in picked.get("seo_keywords", []) if str(k).strip()][:5]
        poll_cta = str(picked.get("poll_cta", "")).strip().upper()[:38]
        comp_insp = str(picked.get("competitor_inspiration", "")).strip()
        qs = picked.get("key_questions_to_answer", [])
        if topic:
            used_upcoming.append(topic)
            write_json("upcoming_reels_used.json", used_upcoming[-50:])
            q_lines = "\n".join(f"  - {q}" for q in qs[:4]) if isinstance(qs, list) else ""
            brief = (
                f"Viral Hinglish Cricket Topic ({picked.get('format_type', 'upcoming')}): {topic}\n"
                f"Primary Visual Subject: {vis}\n"
                f"Mandatory Instagram SEO Keywords: {', '.join(kws)}\n"
                f"On-Screen Poll CTA: {poll_cta}\n"
                f"Questions the script MUST clearly explain with stats:\n{q_lines}\n"
                f"Live Context:\n{headlines[:800]}"
            )
            return brief, kws, poll_cta, comp_insp
    except Exception:
        pass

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
            ), kws, "COMMENT MEIN BATAO!", ""
    topic, query, kws = UPCOMING_DEEP_DIVE_ANGLES[0]
    return f"Upcoming Cricket Deep-Dive Topic: {topic}\nPrimary Visual Subject: {query}", kws, "COMMENT MEIN BATAO!", ""




def _today_ist_str() -> str:
    return datetime.now(timezone(timedelta(hours=5, minutes=30))).strftime("%d %B %Y")


_CRICKET_NEWS_SITES = (
    "(site:espncricinfo.com OR site:cricbuzz.com OR site:crex.live "
    "OR site:icc-cricket.com OR site:bcci.tv OR site:sportskeeda.com "
    "OR site:crictracker.com OR site:wisden.com)"
)

_MAINSTREAM_NEWS_SITES = (
    "(site:timesnownews.com OR site:timesofindia.indiatimes.com "
    "OR site:indianexpress.com OR site:hindustantimes.com OR site:ndtv.com "
    "OR site:thehindu.com OR site:indiatoday.in OR site:bbc.com OR site:theguardian.com)"
)

_STATS_RECORD_SITES = (
    "(site:stats.espncricinfo.com OR site:espncricinfo.com/records "
    "OR site:cricketarchive.com OR site:cricbuzz.com OR site:icc-cricket.com "
    "OR site:howstat.com OR site:cricarcade.com)"
)

_MATCHUP_SITES = "(site:cricmetric.com OR site:stats.espncricinfo.com OR site:howstat.com)"


def _parse_wikipedia_cricketer_infobox(wikitext: str) -> str:
    """Extracts structured format-by-format career stats (Test / ODI / T20I / IPL) directly
    from a cricketer's Wikipedia infobox wikitext so the LLM NEVER confuses ODI vs Test totals."""
    if not wikitext:
        return ""

    def _clean_val(raw: str) -> str:
        s = re.sub(r"<ref[^>]*>.*?</ref>|<ref[^/]*/>", "", raw, flags=re.DOTALL)
        s = re.sub(r"\{\{[^}]+\}\}", "", s)
        s = re.sub(r"\[\[(?:[^|\]]*\|)?([^\]]+)\]\]", r"\1", s)
        s = re.sub(r"<[^>]+>", " ", s)
        s = re.sub(r"\s+", " ", s).strip(" |,;")
        return s

    fields: Dict[str, str] = {}
    for m in re.finditer(r"^\s*\|\s*([a-zA-Z0-9_/\- ]+?)\s*=\s*(.+)$", wikitext, flags=re.MULTILINE):
        k = m.group(1).strip().lower()
        v = _clean_val(m.group(2))
        if v:
            fields[k] = v

    rows: List[str] = []
    for col in ("1", "2", "3", "4"):
        fmt = fields.get(f"column{col}", "")
        if not fmt:
            continue
        parts: List[str] = []
        for fk, lbl in (
            (f"matches{col}", "Mat"),
            (f"runs{col}", "Runs"),
            (f"bat avg{col}", "Avg"),
            (f"100s/50s{col}", "100s/50s"),
            (f"top score{col}", "HS"),
            (f"wickets{col}", "Wkts"),
            (f"bowl avg{col}", "BowlAvg"),
            (f"best bowling{col}", "BBI"),
        ):
            val = fields.get(fk, "")
            if val and val not in ("-", "–", "—", "0/0"):
                parts.append(f"{lbl}: {val}")
        if parts:
            rows.append(f"{fmt} [{' | '.join(parts)}]")
    return "; ".join(rows)


def _fetch_ddg_stat_snippets(query: str, headers: Dict[str, str], max_items: int = 3) -> List[str]:
    """Lightweight ₹0 DuckDuckGo HTML lite snippet lookup for cricket stat databases
    (Statsguru, Cricinfo Records, CricketArchive, Cricbuzz Stats, CricMetric, ICC Records, Howstat, CricArcade)."""
    hits: List[str] = []
    try:
        r = requests.get(
            "https://html.duckduckgo.com/html/",
            params={"q": query},
            headers={**headers, "Accept-Language": "en-IN,en;q=0.9"},
            timeout=6,
        )
        if r.status_code != 200:
            return hits
        # Extract result titles + snippets cleanly without extra dependencies
        blocks = re.findall(
            r'class="result__a"[^>]*>(.*?)</a>.*?class="result__snippet"[^>]*>(.*?)</a>',
            r.text,
            flags=re.DOTALL,
        )
        for raw_t, raw_s in blocks[:max_items]:
            t = re.sub(r"<[^>]+>", " ", raw_t)
            t = re.sub(r"\s+", " ", t).strip()[:110]
            s = re.sub(r"<[^>]+>", " ", raw_s)
            s = re.sub(r"\s+", " ", s).strip()[:240]
            if t or s:
                hits.append(f"{t} — {s}".strip(" —"))
    except Exception:
        pass
    return hits


def _fetch_live_current_cricket_reality() -> str:
    """Fetches a LIVE ₹0 snapshot of current cricket reality (India Test/ODI/T20I captains & coach,
    active & recently finished series) from Wikipedia + ESPNcricinfo, Cricbuzz, CREX, ICC, BCCI
    (Indian Cricket Team), Sportskeeda Cricket, and CricTracker."""
    today_str = _today_ist_str()
    headers = {"User-Agent": "ZeroNoiseCricketBot/2.0 (https://github.com/phillipajohnson35-coder/zero-noise-cricket)"}
    lines: List[str] = [f"LIVE CRICKET REALITY SNAPSHOT (AS OF {today_str}):"]

    # 1) Live Wikipedia infobox for India national cricket team (captains & coach)
    try:
        r = requests.get(
            "https://en.wikipedia.org/w/api.php",
            params={
                "action": "query",
                "titles": "India national cricket team",
                "prop": "revisions",
                "rvprop": "content",
                "rvsection": "0",
                "format": "json",
            },
            headers=headers,
            timeout=7,
        )
        if r.status_code == 200:
            pages = (r.json().get("query") or {}).get("pages") or {}
            for pg in pages.values():
                revs = pg.get("revisions") or []
                if revs:
                    wt = str(revs[0].get("*") or revs[0].get("slots", {}).get("main", {}).get("*") or "")
                    for field, label in (
                        ("test_captain", "Current India Test Captain"),
                        ("odi_captain", "Current India ODI Captain"),
                        ("t20i_captain", "Current India T20I Captain"),
                        ("coach", "Current India Head Coach"),
                    ):
                        m = re.search(rf"\|\s*{field}\s*=\s*([^\n]+)", wt, flags=re.IGNORECASE)
                        if m:
                            val = re.sub(r"\[\[(?:[^|\]]*\|)?([^\]]+)\]\]", r"\1", m.group(1))
                            val = re.sub(r"<ref[^>]*>.*?</ref>|<ref[^/]*/>|\{\{[^}]+\}\}", "", val)
                            val = re.sub(r"\s+", " ", val).strip(" |*")
                            if val:
                                lines.append(f"- {label}: {val}")
    except Exception:
        pass

    # 2) Multi-portal Live Cricket News (ESPNcricinfo, Cricbuzz, CREX, ICC, BCCI, Sportskeeda, CricTracker)
    seen_real: set = set()
    reality_queries = [
        f"cricket latest match result series squad {_CRICKET_NEWS_SITES} when:3d",
        f"India cricket team captain squad latest {_CRICKET_NEWS_SITES} when:3d",
    ]
    for q in reality_queries:
        try:
            q_enc = urllib.parse.quote(q)
            rr = requests.get(
                f"https://news.google.com/rss/search?q={q_enc}&hl=en-IN&gl=IN&ceid=IN:en",
                headers=headers,
                timeout=6,
            )
            if rr.status_code == 200:
                root = ET.fromstring(rr.text)
                for it in root.findall(".//item")[:4]:
                    t = (it.findtext("title") or "").strip()
                    pub = (it.findtext("pubDate") or "").strip()[:16]
                    src = (it.findtext("source") or "").strip()
                    if t and t.lower() not in seen_real:
                        seen_real.add(t.lower())
                        tag = f"{src} | {pub}" if src else pub
                        lines.append(f"- [Live {tag}] {t}")
        except Exception:
            pass

    # 3) Direct Cricket RSS Feeds (ESPNcricinfo India/Global, CricTracker, Sportskeeda Cricket)
    for feed_name, feed_url in (
        ("ESPNcricinfo", "https://www.espncricinfo.com/rss/content/story/feeds/6.xml"),
        ("CricTracker", "https://www.crictracker.com/feed/"),
        ("Sportskeeda", "https://www.sportskeeda.com/cricket/rss"),
    ):
        try:
            rf = requests.get(feed_url, headers=headers, timeout=5)
            if rf.status_code == 200:
                root = ET.fromstring(rf.text)
                for it in root.findall(".//item")[:2]:
                    t = (it.findtext("title") or "").strip()
                    if t and t.lower() not in seen_real:
                        seen_real.add(t.lower())
                        lines.append(f"- [{feed_name} Direct] {t[:130]}")
        except Exception:
            pass

    lines.append(
        "- HARD CONTEXT RULE: NEVER frame an already-appointed captain as a 'future/next captain candidate', "
        "NEVER treat finished tournaments or recently-ended bilateral series as upcoming, and NEVER treat "
        "retired players as active in formats they have retired from."
    )
    return "\n".join(lines)


def _fetch_live_topic_fact_dossier(topic_brief: str, seo_keywords: List[str]) -> str:
    """Fetches LIVE, UP-TO-DATE cricket facts, structured career stats, matchups, and era-specific news
    at ₹0 (zero paid APIs) from:
    - Cricket Portals: ESPNcricinfo, Cricbuzz, CREX, ICC, BCCI (Indian Cricket Team), Sportskeeda, CricTracker
    - Trusted Mainstream / Era News: Times Now, TOI, Indian Express, HT, NDTV, The Hindu, India Today, BBC, Guardian
    - Stats, Records & Matchup Databases: ESPNcricinfo Statsguru, Cricinfo Records, CricketArchive, Cricbuzz Stats,
      CricMetric (matchups), ICC Men's Cricket Records, Howstat, CricArcade + Live Wikipedia Infobox Career Tables."""
    today_str = _today_ist_str()
    headers = {"User-Agent": "ZeroNoiseCricketBot/2.0 (https://github.com/phillipajohnson35-coder/zero-noise-cricket)"}
    live_reality = _fetch_live_current_cricket_reality()
    facts: List[str] = [
        f"TODAY'S LIVE DATE: {today_str} (NEVER use outdated 2024/2025 totals if newer numbers appear below!)",
        live_reality,
    ]

    first_line = (topic_brief.splitlines()[0] if topic_brief else "").split(":", 1)[-1].strip()
    generic_kws = {
        "indian cricket", "ipl 2027", "ipl", "cricket analysis", "cricket reels",
        "t20 cricket", "odi", "test cricket", "cricket", "world cricket",
    }
    clean_kws = [
        kw.strip() for kw in (seo_keywords or [])
        if kw and kw.strip() and kw.strip().lower() not in generic_kws
    ]

    # 1. Live & Era-Specific News across Cricket Portals + Trusted Mainstream News Channels (Times Now, TOI, IE, HT, NDTV, BBC...)
    seen_titles: set = set()
    cricket_news_hits: List[str] = []
    mainstream_era_hits: List[str] = []

    targeted_news_queries = []
    if first_line:
        targeted_news_queries.append(("cricket", f"{first_line[:75]} {_CRICKET_NEWS_SITES}"))
        targeted_news_queries.append(("mainstream", f"{first_line[:75]} cricket news controversy reaction {_MAINSTREAM_NEWS_SITES}"))
    for kw in clean_kws[:2]:
        targeted_news_queries.append(("cricket", f"{kw} cricket stats records latest {_CRICKET_NEWS_SITES}"))

    for bucket, q in targeted_news_queries[:4]:
        try:
            q_enc = urllib.parse.quote(q)
            r = requests.get(
                f"https://news.google.com/rss/search?q={q_enc}&hl=en-IN&gl=IN&ceid=IN:en",
                headers=headers,
                timeout=6,
            )
            if r.status_code == 200:
                root = ET.fromstring(r.text)
                for it in root.findall(".//item")[:4]:
                    t = (it.findtext("title") or "").strip()
                    pub = (it.findtext("pubDate") or "").strip()[:16]
                    src = (it.findtext("source") or "").strip()
                    desc_raw = (it.findtext("description") or "").strip()
                    desc = re.sub(r"<[^>]+>", " ", desc_raw)
                    desc = re.sub(r"\s+", " ", desc).strip()[:260]
                    if t and t.lower() not in seen_titles:
                        seen_titles.add(t.lower())
                        tag = f"{src} | {pub}" if src else pub
                        entry = f"- [{tag}] {t} — {desc}"
                        if bucket == "mainstream":
                            mainstream_era_hits.append(entry)
                        else:
                            cricket_news_hits.append(entry)
        except Exception:
            pass

    # 1B. Direct Live RSS Feeds (ESPNcricinfo India/Global, CricTracker, Sportskeeda Cricket)
    kw_lowers = [k.lower() for k in clean_kws if len(k) >= 3]
    for feed_name, feed_url in (
        ("ESPNcricinfo", "https://www.espncricinfo.com/rss/content/story/feeds/6.xml"),
        ("ESPNcricinfo Global", "https://www.espncricinfo.com/rss/content/story/feeds/0.xml"),
        ("CricTracker", "https://www.crictracker.com/feed/"),
        ("Sportskeeda", "https://www.sportskeeda.com/cricket/rss"),
    ):
        try:
            r = requests.get(feed_url, headers=headers, timeout=5)
            if r.status_code == 200:
                root = ET.fromstring(r.text)
                for it in root.findall(".//item")[:8]:
                    t = (it.findtext("title") or "").strip()
                    desc = re.sub(r"<[^>]+>", " ", (it.findtext("description") or "").strip())
                    desc = re.sub(r"\s+", " ", desc).strip()[:220]
                    combined = f"{t} {desc}".lower()
                    if t and t.lower() not in seen_titles and (not kw_lowers or any(k in combined for k in kw_lowers)):
                        seen_titles.add(t.lower())
                        cricket_news_hits.append(f"- [{feed_name} Live] {t} — {desc}")
                        if len(cricket_news_hits) >= 12:
                            break
        except Exception:
            pass

    if cricket_news_hits:
        facts.append(
            "LIVE CRICKET PORTALS (ESPNCRICINFO / CRICBUZZ / CREX / ICC / BCCI / SPORTSKEEDA / CRICTRACKER):\n"
            + "\n".join(cricket_news_hits[:10])
        )
    if mainstream_era_hits:
        facts.append(
            "ERA-SPECIFIC & MAINSTREAM NEWS CONTEXT (TIMES NOW / TOI / INDIAN EXPRESS / HT / NDTV / THE HINDU / BBC):\n"
            + "\n".join(mainstream_era_hits[:6])
        )

    # 2. Cricket Stats, Records & Matchup Databases (Statsguru, Cricinfo Records, CricketArchive, Cricbuzz Stats, CricMetric, ICC Records, Howstat, CricArcade)
    db_hits: List[str] = []
    primary_subject = clean_kws[0] if clean_kws else first_line[:60]
    if primary_subject:
        for h in _fetch_ddg_stat_snippets(f"{primary_subject} career stats records {_STATS_RECORD_SITES}", headers, max_items=3):
            db_hits.append(f"- [Stats DB] {h}")
        if len(clean_kws) >= 2:
            matchup_q = f"{clean_kws[0]} vs {clean_kws[1]} stats matchup {_MATCHUP_SITES}"
        else:
            matchup_q = f"{primary_subject} stats matchup pace spin {_MATCHUP_SITES}"
        for h in _fetch_ddg_stat_snippets(matchup_q, headers, max_items=2):
            db_hits.append(f"- [CricMetric/Matchup] {h}")
        # v2.0 Applicable-Only Deep Data: Phase Splits (Powerplay/Death Econ & SR) + Match Scorecard / Over-by-Over / Fall of Wickets + Era Headlines
        _low_tb = f"{first_line} {topic_brief[:220]}".lower()
        _is_match_story = any(k in _low_tb for k in ("final", "chase", "match", "world cup", "ashes", "innings", "over", "vs ", "2011", "2016", "2019", "2022", "2023", "2024", "2025", "2026", "ipl"))
        if _is_match_story and first_line:
            for h in _fetch_ddg_stat_snippets(f"{first_line[:65]} scorecard fall of wickets over by over espncricinfo OR cricbuzz", headers, max_items=2):
                db_hits.append(f"- [Scorecard/Over-by-Over] {h}")
        for h in _fetch_ddg_stat_snippets(f"{primary_subject} powerplay death overs economy strike rate stats espncricinfo OR howstat OR cricmetric", headers, max_items=2):
            db_hits.append(f"- [Phase Splits/Econ-SR] {h}")
        if first_line:
            for h in _fetch_ddg_stat_snippets(f"{first_line[:65]} headline news reaction quote cricket", headers, max_items=2):
                db_hits.append(f"- [Era Headline/Quote] {h}")
    if db_hits:
        facts.append(
            "CRICKET STATS, SCORECARDS, OVER-BY-OVER, PHASE SPLITS, MATCHUPS & ERA HEADLINES (STATSGURU / CRICINFO / CRICBUZZ / CRICMETRIC / HOWSTAT):\n"
            + "\n".join(db_hits[:10])
        )

    # 3. Live Wikipedia Structured Infobox Career Tables (Test / ODI / T20I exact numbers) + Intro Bio + Historic Match Summary
    wiki_hits: List[str] = []
    wiki_checked: set = set()
    for kw in clean_kws[:3]:
        if kw.lower() in wiki_checked:
            continue
        wiki_checked.add(kw.lower())
        try:
            sr = requests.get(
                "https://en.wikipedia.org/w/api.php",
                params={
                    "action": "query",
                    "list": "search",
                    "srsearch": f"{kw} cricketer",
                    "srlimit": 2,
                    "format": "json",
                },
                headers=headers,
                timeout=6,
            )
            if sr.status_code != 200:
                continue
            hits = (sr.json().get("query") or {}).get("search") or []
            if not hits:
                continue
            title = hits[0].get("title", "")
            if not title:
                continue
            ex = requests.get(
                "https://en.wikipedia.org/w/api.php",
                params={
                    "action": "query",
                    "prop": "extracts|revisions",
                    "exintro": 1,
                    "explaintext": 1,
                    "rvprop": "content",
                    "rvsection": "0",
                    "titles": title,
                    "format": "json",
                },
                headers=headers,
                timeout=6,
            )
            if ex.status_code == 200:
                pages = (ex.json().get("query") or {}).get("pages") or {}
                for page in pages.values():
                    extract = re.sub(r"\s+", " ", str(page.get("extract", ""))).strip()
                    revs = page.get("revisions") or []
                    wt = str(revs[0].get("*") or revs[0].get("slots", {}).get("main", {}).get("*") or "") if revs else ""
                    career_table = _parse_wikipedia_cricketer_infobox(wt)
                    if extract and any(w in extract.lower() for w in ("cricket", "batter", "batsman", "bowler", "ipl", "wickets", "centuries")):
                        row_txt = f"- {title} CAREER TABLE: {career_table}\n  Bio: {extract[:360]}" if career_table else f"- {title}: {extract[:480]}"
                        wiki_hits.append(row_txt)
                        break
        except Exception:
            pass

    # 3B. Historic Match / Tournament Wikipedia summary (grounds evergreen matches & scorecards)
    if first_line and any(y in first_line for y in ("19", "20", "Final", "Test", "World Cup", "Ashes", "Gabba", "Trophy", "Series")):
        try:
            sr_m = requests.get(
                "https://en.wikipedia.org/w/api.php",
                params={"action": "query", "list": "search", "srsearch": f"{first_line[:70]} cricket", "srlimit": 1, "format": "json"},
                headers=headers,
                timeout=5,
            )
            if sr_m.status_code == 200:
                mhits = (sr_m.json().get("query") or {}).get("search") or []
                if mhits:
                    mtitle = mhits[0].get("title", "")
                    if mtitle and mtitle.lower() not in wiki_checked:
                        ex_m = requests.get(
                            "https://en.wikipedia.org/w/api.php",
                            params={"action": "query", "prop": "extracts", "exintro": 1, "explaintext": 1, "titles": mtitle, "format": "json"},
                            headers=headers,
                            timeout=5,
                        )
                        if ex_m.status_code == 200:
                            for pg in ((ex_m.json().get("query") or {}).get("pages") or {}).values():
                                mext = re.sub(r"\s+", " ", str(pg.get("extract", ""))).strip()
                                if mext and "cricket" in mext.lower():
                                    wiki_hits.append(f"- [Match/Series Archive: {mtitle}] {mext[:460]}")
                                    break
        except Exception:
            pass

    if wiki_hits:
        facts.append("LIVE STRUCTURED CAREER TABLES & ARCHIVE SUMMARIES (WIKIPEDIA INFOBOX):\n" + "\n".join(wiki_hits[:4]))

    return "\n\n".join(facts)


def _draft_three_scripts(
    mode: Literal["live_explainer", "evergreen_history"],
    topic_brief: str,
    seo_keywords: List[str],
    poll_cta: str,
    insights_ctx: str,
    trends: TrendBrief,
    fact_dossier: str = "",
    qa_feedback: str = "",
    competitor_ctx: str = "",
) -> List[dict]:
    trend_txt = "\n".join(f"- {t.trend_name}: {t.cricket_angle}" for t in trends.trends[:4]) or "None active."
    fb = f"\nVISUAL QA FIX INSTRUCTION (MUST OBEY): {qa_feedback}\n" if qa_feedback else ""
    kw_str = ", ".join(seo_keywords) if seo_keywords else "Exact player name, team name, tournament/format"

    prompt = (
        "You are the Lead Viral Hinglish Cricket Reel Scriptwriter for @zeronoisecricket.\n"
        f"MODE: {mode}\nTOPIC BRIEF:\n{topic_brief}\n\n"
        f"MANDATORY INSTAGRAM SEO KEYWORDS: {kw_str}\n"
        f"TARGET ON-SCREEN POLL CTA: {poll_cta or 'COMMENT MEIN BATAO!'}\n\n"
        f"LEARNED FROM OUR INSTAGRAM REELS INSIGHTS:\n{insights_ctx}\n\n"
        f"COMPETITOR OUTLIER CREATIVE INSPIRATION (ADAPT TOPIC, SCRIPT PACING, SCENES, MOTION GRAPHICS & ANIMATIONS — NEVER COPY):\n{competitor_ctx or 'None active.'}\n\n"
        f"LIVE VERIFIED FACT & STATS DOSSIER (AUTHORITATIVE — TODAY IS {_today_ist_str()}):\n{fact_dossier or 'No live dossier fetched.'}\n\n"
        f"ACTIVE TRENDS:\n{trend_txt}\n{fb}\n"
        "3-HOOK FORMULA + DEPTH-FIRST PACING (MANDATORY!):\n"
        "  * HOOK 1 (Visual): Frame-0 impact visual (vs_split, scoreboard, or photo_cutout).\n"
        "  * HOOK 2 (Text): 3-5 word curiosity-gap on-screen text readable in 0.8s on mute.\n"
        "  * 4 PROVEN 50K+ VIRAL HOOK FORMULAS (ROTATE THESE — ZERO GENERIC INTROS!): (1) Stat Escalation Ladder ('Pakistan 21... SA 22... Australia 24... aur Virat Kohli akele: 30!'), (2) Bait-and-Switch Flip (list the famous stat like 52 ODI tons or 6 sixes, then snap 'Tumhe laga yeh legacy hai? Nahi!'), (3) Universal-Rule Exception ('Kohli, Rohit, Dhoni, ABD sab roye... bas EK naam exceptional hai: Kane Williamson'), (4) Climax-First Cold Open (start at the exact turning point, then rewind to explain how it happened).\n"
        "  * STRICT ASCENDING COUNTDOWN ORDER (#4 -> #1) & ZERO SPOILERS: On ANY `countdown_4_to_1` Reel: (a) NEVER print #1's name on Scene 1's card or top keyword bar before #1 is revealed, (b) every step from #4 to #1 MUST strictly escalate in verified auction price or stat (NEVER drop from ₹2 Cr at #4 to ₹1.2 Cr at #3; double-check exact IPL auction prices like Kuldeep Sen ₹20L, Chetan Sakariya ₹1.2 Cr, Bumrah ₹18 Cr!), (c) if Scene 1 promises a ₹10+ Cr deal, #1 MUST explicitly state that verified ₹10+ Cr number, and (d) NEVER put descriptive traits like `LEFT-ARM VARIETY` or `DOMESTIC GRIND SUCCESS` as rows #2/#3 in `leaderboard_circle` (only real ranked players/teams)!\n"
        "  * VIRAL CLOSER & ZERO AWKWARD SPOKEN LABELS: NEVER put literal `COMMENT:` or `POLL:` prefixes inside `narration` or `spoken_tts`, and NEVER write nonsense polls like `NET BOWLER YA STAR`! End with either (a) a real named rival A-vs-B debate (`Bumrah vs Malinga — asli yorker king kaun?`), (b) a sharp poetic identity closer (`Mr. IPL wasn't a name, it was a job description`), or (c) a specific fan-memory prompt (`Raina ka favourite IPL moment kaunsa hai?`).\n"
        "  * HOOK 3 (Verbal Open-Loop): NEVER open with a flat generic question like 'Kaun best hai?' — tease a concrete verified stat twist (e.g. 'Dono ke paas 5 trophies hain, par EK stat hai jo puri debate khatam kar deta hai!').\n"
        "  * MID-VIDEO RE-HOOK (Scene 3/4): Drop a surprising second verified number/twist mid-reel to lock retention and drive likes/follows.\n"
        "  * NATURAL 3-TO-5 SECOND SCENE PACING (FLEXIBLE, SCRIPT-DRIVEN — ~12-16 SCENES FOR A 60s REEL, NEVER FIXED!): Every scene MUST be **one complete, natural spoken thought of 10 to 18 Hinglish words (~3.0 to 5.0 seconds per scene)** — give quick punchy hooks/reactions ~3 seconds (9-12 words) and rich stat/story beats ~4-5 seconds (13-18 words). Scale scene count naturally to the video length: 30-35s = 8-10 scenes, 45-50s = 10-14 scenes, 55-65s = 12-16 scenes (min 8 scenes, NEVER chop a single Hindi sentence in half mid-phrase!).\n"
        "  * IMAGES + CLIPS PAIRED WITH MOTION GRAPHICS (NOT MOTION-ONLY!): At least 50% of scenes MUST use photo/clip-forward visual types (`editorial_letterbox`, `photo_frame`, `stamp_polaroid`, `photo_cutout`, `vs_split`) alternating with motion graphics (`odometer_stat_tiles`, `procedural_motion_canvas`, `scoreboard`, `round_battle_card`, `silhouette_clue_constellation`, `bidding_bar_break`) so real visuals and animations flow together seamlessly!\n"
        "  * 3-TIER EXACT SCOUTING QUERIES IN `player_query` & `jersey_context`: (1) For a specific iconic scene/moment (e.g. MS Dhoni 2019 SF runout, Kapil Dev 1983 catch), write that EXACT detailed moment in `player_query`! (2) For a player in a specific jersey, write `<Player> <Team/Format> jersey`! (3) For a plain player shot, write just `<Player Name>`.\n"
        "  * ZERO QUIZ SPOILERS & CLEAN ODOMETERS: On `three_hint_quiz`, NEVER reveal the answer player's name in `on_screen_text` or `seo_keywords` before the final reveal scene! On `odometer_stat_tiles`, `compare_left_val` MUST be a numeric stat (e.g. `50/1` -> `140/10`), NEVER a plain word like `PLAYOFF`!\n"
        "  * ZERO PLACEHOLDER NAMES: NEVER invent fake names like 'FRANCHISE A', 'FRANCHISE B', 'TEAM C', 'OPTION 1', or 'PLAYER X'! Use ONLY real IPL teams/players (e.g., RCB, MI, CSK, PBKS) or skip the podium chart.\n"
        "  * MANDATORY NAMED PROTAGONIST & RICH DETAILS (ZERO ANONYMOUS STORIES!): Unless `script_archetype` is `three_hint_quiz`, NEVER write a nameless generic story saying 'is khiladi ne...' or 'gully cricket to IPL' without naming the real cricketer! Name the exact player, franchise/country, year, venue, and verified numbers/price in Scenes 1-2, and keep EVERY scene's `player_query` locked to that real player (or a real named teammate/rival in the story) so random unrelated players NEVER appear in photos!\n"
        "  * ZERO UNNAMED MYSTERY REVEALS & HOOK-TO-PROOF LOCK (CRITICAL!): On ANY `countdown_4_to_1`, `locked_reveal_card`, or mystery reveal, #1 MUST reveal a REAL, verified cricketer's name and exact stat/price (e.g., Jasprit Bumrah, Varun Chakravarthy, Rinku Singh, T. Natarajan) — NEVER write `MYSTERY STAR`, `TOP BARGAIN`, `UNKNOWN STAR`, or `ASLI UNDERDOG` as the revealed name or `player_query`! EVERY hook claim MUST be proven by the scenes (if Scene 1 says `Net bowler se 10 crore`, at least one named player in the Reel MUST have a verified ₹10+ Cr IPL deal; NEVER call an already-established international star like 2013 Rohit Sharma an `unknown talent` or `rookie`!).\n"
        "  * ZERO FRAME-1 SPOILERS ON MYSTERY HOOKS: If Scene 1-2 teases a mystery (`Kaunsa player?`, `Kaun tha?`, `Guess karo`), NEVER print the answer player's name in Scene 1 `player_name_tag`, `on_screen_text`, or `seo_keywords` before the reveal! Conversely, if you show the player in Frame 1, name them directly in Scene 1 narration instead of faking a mystery.\n"
        "  * FORCED A-VS-B COMMENT CTAs (HIGH COMMENT RATE): Whenever `ending_style` is `named_poll`, ALWAYS pit 2 REAL named players, innings, or options against each other (e.g., `Rohit 177 vs Dhawan 187 — better Test debut? Comment ROHIT ya DHAWAN!` or `Best IPL steal: Bumrah ya Rinku?`) — NEVER ask a vague open-ended question like `asli debut king kaun hai?` without naming the rivals!\n"
        "  * EXACT 1-TO-1 CTA PARITY: `on_screen_text`, `poll_cta`, and the spoken question in the final scene MUST use the EXACT same 2 short words (e.g. if headline says 'SPEND YA SAVE?', button MUST say 'COMMENT SPEND YA SAVE', NEVER 'COMMENT 1 / 2'!).\n"
        "  * NEVER PUT ABSTRACT CONCEPTS IN `vs_split` OR `podium_cutout_bars`: `vs_split` is ONLY for 2 real cricketers (NEVER 'DOMESTIC GRIND vs SHORTCUTS'!). For a player/expert quote (like Parthiv Patel), use `stamp_polaroid` or `stat_callout` with that person's real name. On `podium_cutout_bars`, list 3 concrete numbers/milestones, never vague phrases like 'PRESSURE HANDLING'.\n"
        "  * REAL CRICKETER NAMES ONLY IN `player_name_tag` & `player_query`: NEVER put a team, board, or group name ('PUNJAB KINGS', 'PBKS FANS', 'RCB', 'BCCI', 'MANAGEMENT') in `player_name_tag` or `player_query`! Always name a real cricketer featured in the story (e.g., 'Marco Jansen', 'Shreyas Iyer', 'Virat Kohli') so real player photos load instead of generic silhouettes.\n"
        "  * CRYSTAL-CLEAR HOOK & ENDING + BATTING-FIRST FACT CHECK: In Scene 1, NEVER use vague teasing like `wo chase` or `wo match` — name BOTH specific innings/opponents right away (e.g., `264 vs Sri Lanka ya 209 vs Australia?`). DOUBLE-CHECK whether an innings was Batting First or Chasing (e.g. Rohit's 209 vs AUS 2013 was BATTING FIRST, India won by 57 runs — NOT a chase!). And on any comparison/VS Reel, end with ONE crisp closing question naming both options (e.g. `264 vs SL ya 209 vs AUS — aapko kaunsi innings badi lagti hai?`).\n"
"  * STRICT SINGLE-TOPIC THREAD LOCK (ZERO TOPIC DRIFT!): EVERY single scene (Scenes 1 through final scene) MUST stay on the EXACT same single topic, match, player, or ICC/MCC Law introduced in Scene 1! NEVER hook with Wide Ball (Law 22) and switch to Fielder Movement (Law 41.5) or Dead Ball mid-video. If explaining a rule, verify the exact MCC Law number (Law 21=No Ball, Law 22=Wide Ball, Law 41=Unfair Play/Fielder Movement, Law 42=Player Conduct).\n"
        "  * CRYSTAL-CLEAR SINGLE STORYLINE (ZERO VAGUE MBA-ESSAY JARGON!): A viewer watching for 10 seconds MUST immediately know WHO, WHAT HAPPENED, and WHY IT MATTERS. STRICTLY BAN abstract essay filler like 'moral and financial dilemma', 'healthy market dynamics', 'franchise spending strategies', or 'systemic pay imbalance' repeated across scenes! Name the EXACT opposing player/price (e.g., who actually got ₹20-27 Cr, not just 'dusre players'), cite a real verified quote or concrete match/innings numbers, and NEVER dump abstract essay sentences onto `podium_cutout_bars` (podium bars are ONLY for 3 concrete numeric stats/rankings!).\n"
        "  * CLEAN DIGITS IN ROMAN CAPTIONS (ZERO SPELLED-OUT HINDI NUMBER TYPOS!): In `narration` (Roman Hinglish captions), ALWAYS write numbers as clean digits (`14 saal`, `20 se 22 crore`, `1.10 crore`, `264 runs`) — NEVER spell Hindi numbers in broken Roman like `chudve`, `chaudve`, `bis se baais`, or `ek dashamlav ek`!\n"
        "  * MANDATORY CLEAR CONCLUSION & VERDICT (NEVER LEAVE THE VIEWER HANGING!): Every Reel MUST deliver a clear, concrete conclusion/verdict in the second-to-last scene directly answering Scene 1's hook with REAL named players and verified stats (e.g., name WHO actually got dropped/picked or WHO won the debate and WHY — NEVER end with vague fence-sitting like 'pick ya drop ka call mushkil hai'!).\n"
        "  * NATURAL 3-5s SCENE PACING (MIN 8 SCENES, ~12-16 SCENES FOR 60s — COMPLETE SENTENCES ONLY!): EVERY Reel MUST have at least **8 scenes**, sized naturally to the script (give quick beats ~3s / 9-12 words and key stat/story beats ~4-5s / 13-18 words; NEVER force an exact fixed scene count and NEVER cut mid-sentence so Gemini voiceover stays 100% smooth!). Also keep EVERY scene's `on_screen_text` 100% factually aligned with that exact scene's `narration` (e.g. if narration describes a missed run-out, headline MUST say `RUN-OUT MISS` — never `DROPPED CATCH`!).\n"
        "  * SENSIBLE, ANSWERABLE CTAs ONLY: NEVER ask 'final Playing XI kya honi chahiye?' and then tell viewers 'Comment PLAYING XI ya BENCH!' (that does not answer the question!). Always pit 2 REAL named players/choices (e.g. 'SAMSON YA PANT? Comment karo!') or ask them to name 1 player ('APNA PLAYER COMMENT KARO!').\n"
        "  * INTELLIGENT, LOGIC-BACKED UPCOMING TOURNAMENT & SQUAD FRAMING (NEVER RESTRICT TO 1-2 RIGID TEMPLATES!): Whenever covering an upcoming tournament or series (e.g., WTC 2027, World Cup, Champions Trophy, IPL, bilateral tour), NEVER awkwardly compare just 2 players for an unconfirmed future final as if the matchup is already decided — AND do NOT limit yourself to only one formula! Use real cricket intelligence to pick whichever angle makes the sharpest sense right now: (1) **Qualification Race & Road-to-Final Breakdown** — compare contending TEAMS, live points/PCT standings, remaining key series, and exact qualification equations (ideally anchored from **Team India's perspective**: India's exact chances, wins needed, and biggest rival threat); (2) **Best Possible Playing XI & Bench-vs-Start Breakdown** — build the strongest Playing XI for any squad, explicitly proving **whom to pick in the XI and WHY** and **whom to bench and WHY** (using venue/pitch conditions, left-right balance, bowling depth, matchups, and recent form); or (3) **Any other smart cricket angle** (tactical matchup, team weakness/X-factor, bowling-attack balance, captaincy/strategy call, title contenders vs dark horses). **MANDATORY WHY / HOW / WHAT / WHEN PROOF RULE:** Every `why`, `how`, `what`, and `when` claim MUST have airtight cricket logic backed by verifiable **data, facts, news, or stats** from the dossier — and MUST end with a decisive, logical conclusion/verdict! And NEVER use limited-overs terms like 'death overs' or 'powerplay' in a Test cricket Reel (Test cricket has new-ball spells & reverse swing, NEVER death overs!).\n"
        "  * EMOTION / EGO / PRIDE-TRIGGERING CONCLUSION-MATCHED CTA (NEVER PHANTOM NAMES!): NEVER introduce a random unmentioned player (e.g. 'RASHID YA HARDEEP?') in `poll_cta`, and NEVER use boring filler like 'COMMENT MEIN NAAM BATAO!'. Match the Reel's exact conclusion with a punchy CTA that triggers the viewer's cricket ego, fan loyalty, or emotions so they MUST reply (e.g. 'RASHID #1 YA KOI AUR? PROVE KARO!', 'TUM CAPTAIN HOTE TOH KISKO CHUNTE?', 'BUMRAH YA RASHID — 1 OVER DEFEND?', 'IS JAZBE KO 1-10 RATE KARO!')!\n"
        "  * STRICT SUPERLATIVE, T20-VS-FRANCHISE & HEADLINE-NARRATION STAT PARITY: (a) NEVER claim an outdated 'FASTEST' record (e.g., Rashid Khan's 100 ODI wickets in 44 matches was broken by Sandeep Lamichhane in 42 matches in 2023 — say '44 MATCHES MEIN 100 ODI WICKETS' or 'FORMER FASTEST', NEVER 'FASTEST TO 100 ODI WICKETS'!), (b) NEVER call a player's OVERALL T20 career total (T20Is + IPL + BBL + all leagues combined, e.g., Rashid's 700+ T20 wickets) 'T20 franchise cricket' — say 'overall T20 cricket' cleanly, and (c) EVERY stat/milestone printed in `on_screen_text` or `stat_badge` (e.g. '100 ODI WICKETS') MUST actually be spoken and explained in THAT exact scene's `narration`!\n"
"  * NO REPETITIVE CHECKLIST CARDS: Do NOT default to `checklist_card` on every Reel — prefer diverse stat/data/news-cutout/match-board visuals (`motion_graphic_studio`, `odometer_stat_tiles`, `scoreboard`, `donut_share_ring`, `cumulative_line_race`, `stumps_ball_shatter`, `photo_polaroid`).\n"
"  * CLEAN HINGLISH SLANG ONLY: Use crisp cricket Hinglish like `bawaal`, `hungama`, `controversy`, `shock` — NEVER use vulgar or medical words like `bawasir`.\n"
"  * RICH SCORES, BOUNDARY SPLITS & NEWS HEADLINE CUTOUTS: Whenever grounded in the topic dossier, include EXACT match scores (e.g. 'IND 404/5', '264 (173 balls, 33x4, 9x6)', '209 (158 balls, 12x4, 16x6)'), venue, year, and opponent. When a breaking/historic moment suits a newspaper or website clipping, set `stamp_text` to a crisp source label like 'ESPNCRICINFO HEADLINE', 'CRICBUZZ REPORT', or 'OFFICIAL SCORECARD' and populate `visual_items` with 2-3 punchy verified headline facts!\n"
"  * REAL DATA, NEWS & FACT CUTOUTS (ZERO FAKE RULES!): Whenever a story is stronger with concrete verified stats, scorecards, exact match facts, or real news headlines, include those exact grounded numbers/facts in `stat_badge` & `visual_items` (and NEVER invent fake ICC rule numbers or scramble pre-injury vs post-injury stats!). Use `stamp_text` for newspaper/fact cutout stamps (e.g. 'OFFICIAL RECORD', 'NEWS CLIPPING', 'FACT CHECK').\n"
"  * DETAILED NEWS, HEADLINES, DATA & STATS DENSITY (BOTH LIVE & EVERGREEN ERA-TRENDING NEWS!): Pack every Reel with rich, verified cricket detail from the Fact Dossier — cite real dated news headlines & sources naturally (`ESPNcricinfo ki report ke mutabiq...`, `ICC ke official stats dekho...`), full scorecards (runs, balls, 4s/6s, strike rate, bowling figures like `3/35`, overs, venue, date/year, opponent, win margin), and concrete turning points. CRUCIAL FOR EVERGREEN TOPICS TOO: Whenever covering a historic/evergreen match, comeback, or controversy, ALWAYS weave in the massive news headlines, newspaper front pages, pundit reactions, or viral controversies that trended EXTREMELY at THAT exact time (e.g., what Australian/British/Indian media & fans were screaming right after that match or incident — plus any current viral tie-in if it is trending again today!). Use optional news-headline cutout cards (`stamp_text` like `ESPNCRICINFO HEADLINE` / `2019 NEWS ARCHIVE` / `VIRAL THEN` / `OFFICIAL SCORECARD`) whenever they genuinely elevate the Reel!\n"
"  * HIGH-ENGAGEMENT ENDING (NO BORING YES/NO!): NEVER ask generic 'Comment YES ya NO' or 'Comment 1 ya 2'. Either ask a real fan-debate / name-drop question (e.g. 'Aapko kya lagta hai — yeh greatest comeback tha, ya aapke dimaag mein koi aur khiladi hai? Naam batao!') OR end cleanly with a sharp mic-drop line (`ending_style: mic_drop_caption`)!\n"
"  * EXACT CTA ALIGNMENT: The final scene's spoken question MUST match the exact 2 options inside `poll_cta` (never ask 'which player?' if the button says 'COMMENT 7 CRORE YA PASS' — instead ask 'Spend 7 crore now ya save for mega buy? Comment SPEND ya SAVE!').\n"
        "  * CLEAR MODE IDENTITY: If mode is `live_explainer`, set `cover_eyebrow` to a crisp news tag (`BREAKING NEWS`, `LATEST UPDATE`, `SQUAD ALERT`, `MATCH UPDATE`) and narrate in urgent breaking-news present tense. If mode is `evergreen_history`, set `cover_eyebrow` to an archival storytelling tag (`CRICKET ARCHIVE`, `UNTOLD STORY`, `HISTORY REWIND`, `LEGEND FILES`) and narrate as an unforgettable cricket story.\n"
        "  * STRICT SAME-UNIT STAT INTEGRITY (ZERO NONSENSE CHARTS!): NEVER compare incompatible units on `stat_bar`, `vs_split`, or `podium_cutout_bars` (e.g., NEVER put '88 TONS' vs 'NO.1 RANK' or '100+ WKTS' vs '8000+ RUNS' on a shared bar scale, and NEVER invent fake gaps like 'runs minus wickets'!). For batter-vs-bowler clashes, compare TRUE head-to-head stats (runs scored vs bowler, balls, strike rate, dismissals) OR same-unit rankings only.\n"
        "  * SCENE-BY-SCENE MOMENT-MATCHED PHOTOS (HIGH VISUAL IMPACT!): Match EVERY scene's `player_query` and `jersey_context` to the EXACT visual moment spoken in THAT scene AND the exact historical era! Example: if Scene 1 says 'Sachin aur Sehwag out hue', set `player_query` to 'Sachin Tendulkar dismissal walking back 2011 World Cup final' (NOT a generic empty stadium!); on a poll scene like 'DHONI YA GARY', set `player_query` to 'MS Dhoni 2011 World Cup final Sahara India jersey' (NEVER a generic 'India cricket' query that pulls a 2024 player!). For IPL topics ALWAYS include the exact IPL team & era jersey (e.g. 'Lakshmipathy Balaji CSK yellow jersey IPL 2008').\n"
        f"PUBLISHED STORIES IN LAST 180 DAYS (STRICT 180-DAY STORY NO-REPEAT BAN — same player, tournament, or Series Part 2 IS allowed, ONLY repeating the exact same story/match moment is banned!): {_load_recent_topics(180)[-30:]}\n"
        "5 VIRAL STORYTELLING ARCHETYPES (PICK 3 DIFFERENT ONES ACROSS YOUR 3 SCRIPTS — NEVER MAKE ALL 3 GENERIC!):\n"
        "  A) `four_vs_one_mystery`: 4 Legends Combined vs 1 Pixelated Mystery Legend (Scene 2-3 = `combined_grid_2x2` summing 4 legends, Scene 4 = `pixel_mystery_reveal` unblurring the 1 legend, voice_pacing='metronomic_ladder').\n"
        "  B) `stat_ladder_reveal`: 'Agar aap...' Cumulative Stat Ladder narrowing down clue-by-clue to 1 shocking name (uses `checklist_card`, `leaderboard_circle`, `locked_reveal_card`, voice_pacing='metronomic_ladder').\n"
        "  C) `deadpan_sarcasm`: Reverse-psychology / ironic deadpan tribute ('Ye toh bilkul average player tha... bas 3 world records tod diye', uses `stamp_polaroid`, `scoreboard`, `dot_matrix_counter`, voice_pacing='documentary_slow').\n"
        "  D) `over_by_over_story` (TACTICAL CHESS-MATCH ARC): Open with a shocking secret/mechanism hook -> Rival's tactical trap & out-of-form setup -> The hidden weapon/adjustment -> Explosive stat payoff (exact runs, balls, 4s/6s, zone numbers) -> Controversy + official ICC/MCC verdict -> Crisp 2-word binary CTA (e.g. 'CHEATING YA GENIUS?'). Uses `timeline`, `odometer_stat_tiles`, `scoreboard`, `stamp_polaroid`, voice_pacing='high_energy'.\n"
        "  E) `strawman_flip` (HATER-DEMOLITION / ROLE-VS-ROLE ARC): Either (i) open with a bold provocative hater claim then flip ('Aisa main nahi, haters keh rahe hain!') and demolish it point-by-point with clutch World Cup/match receipts, OR (ii) crisp editorial role-contrast ('ANCHOR vs ATTACKER' — 2 named players side-by-side with exact role tags, selection twist, and 2-player CTA like 'GAIKWAD YA ISHAN?'). Uses `round_battle_card`, `vs_split`, `trophy_grid`, `photo_polaroid`, voice_pacing='high_energy' or 'balanced'.\n"
        "  F) `three_hint_quiz` (STRICT HARD -> MEDIUM -> EASY ESCALATION & ZERO FRAME-1 SPOILERS!): Scene 1 (Hook) = 1-line mystery hook with ZERO player/country/nickname chips in `visual_items` (ONLY use `['HINT 1: HARD', 'HINT 2: MEDIUM', 'HINT 3: EASY']` — NEVER put `MR 360`, `360 DEGREE BATTING`, `SOUTH AFRICA`, `KING KOHLI`, or `HITMAN` on Frame 1!). Hint 1 = **HARDEST / MOST OBSCURE** stat, debut/opposition detail, or record broken (NO country, NO famous nickname, NO signature style giveaway — e.g., for AB de Villiers, start with 16 sixes / breaking Corey Anderson's 36-ball record, NEVER '360 degree batting'!). Hint 2 = **MEDIUM** iconic match/venue/balls stat (e.g. 31-ball ODI century at Wanderers 2015 vs WI). Hint 3 = **EASIEST / ICONIC GIVEAWAY** (country + famous nickname/style like 'Mr. 360' / 'South Africa legend'). Reveal Scene = Real match-jersey photo reveal + high-energy Hinglish praise ('tauba-tauba paari'). Finale = Single crisp scene asking 'Hint 1, 2 ya 3?' with button 'COMMENT HINT 1, 2 YA 3!' (NEVER split Finale into 2 scenes!).\n"
        "  G) `countdown_4_to_1`: Ranked #4 -> #3 -> #2 -> #1 tension-building countdown (e.g., net bowlers turned IPL stars, forgotten debuts, wild bargains! Uses `leaderboard_circle`, `editorial_letterbox`, `odometer_stat_tiles`, voice_pacing='high_energy').\n"
        "REAL CAST & MICRO-STAT RULE (STORYTELLING UPGRADE — MANDATORY FOR NON-QUIZ SCRIPTS!):\n"
        "  * Name at least 2 REAL secondary supporting figures alongside the hero (captains, coaches, bowlers, opponents, selectors — e.g. Ashish Nehra, Stuart Broad, Harbhajan Singh, VVS Laxman).\n"
        "  * Include EXACT micro-stats instead of vague hype: specific dates, overs, auction prices, innings totals, return margins, wickets/runs.\n"
        "  * Close non-quiz stories with a crisp full-circle or ironic payoff tying the final line back to the opening hook.\n"
        "NATURAL INDIAN GEN-Z HINGLISH SLANG & CADENCE (50-60% TARGET — FACELESS CREATOR VOICE):\n"
        "  * Use natural Indian Gen-Z Hinglish wording & cricket slang in roughly 50-60% of scenes/lines wherever it genuinely fits the vibe (if a serious or emotional moment doesn't fit slang, keep it clean and natural—never force it).\n"
        "  * Mix sharp Desi street Hinglish ('Toh bhai', 'scene set hai', 'akela', 'hatthe le lena', 'lapetna', 'thoka hai', 'shatir', 'kifayati', 'khaatma', 'badla poora', 'bhai alag hi level') with clean Gen-Z cricket slang ('aura', 'cooked', 'cold', 'clutch', 'no cap', 'peak', 'lowkey', 'rent-free', 'main character energy', 'unreal', 'crazy scenes'). STRICTLY ZERO abusive words or direct gaalis.\n"
        "  * In `spoken_tts`, place '...' right before a big stat reveal or twist so the voiceover pauses naturally for suspense!\n"
        "ENTERTAINMENT & EMOTIONAL HOOK ENGINE (DRAMA, THRILLER, SUSPENSE, REVERSE HUMOR & COMEDY — APPLY ONLY WHERE IT SUITS!):\n"
        "  * Choose ONLY the entertainment tone that genuinely fits this specific story (NEVER force comedy or jokes onto serious injuries, tragedies, or emotional tributes!): (1) THRILLER/SUSPENSE for tight finishes, finals, mysteries & quizzes (paint sensory stadium tension, pin-drop silence, last-over stakes, micro-cliffhangers like 'Par agle hi over mein jo hua...'), (2) REVERSE HUMOR / PLAYFUL COMEDY only when it fits wild records, critics-proved-wrong, or cheeky banter (mock-accusation opens like 'Yeh banda literally cheat code laga ke khel raha tha...', deadpan irony — zero gaalis!), or (3) GOOSEBUMPS CINEMATIC DRAMA for comebacks, underdogs, and iconic rivalries (locker-room doubt, rival sledging, unlikely teammate hero).\n"
        "  * Plant 1-2 micro-cliffhangers between middle scenes so viewers CANNOT scroll away before the twist/payoff!\n"
        "  * In `spoken_tts`, spell `Bazball` as `बैज़बॉल` (NEVER `बाज़बॉल`), `Ashes` as `ऐशेज़`, and `Headingley` as `हेडिंग्ले` so pronunciation is 100% authentic!\n"
        "Write 3 DISTINCT, ULTRA-ENGAGING **HINGLISH** Instagram Reel scripts using 3 DIFFERENT visual themes (do NOT default everything to scrapbook_board!):\n"
        "  1) Scrapbook Mystery / Shock Breakdown (best for squad shocks, untold stories, fan-war twists -> visual_template='scrapbook_board', cover_template='scrapbook_polaroid')\n"
        "  2) Broadcast Data-Viz / VS Round-by-Round Proof (best for comparisons, rankings, IPL stats -> visual_template='broadcast_dataviz', cover_template='dramatic_cutout' or 'broadcast_gold')\n"
        "  3) Dramatic Comeback / Cinematic Documentary (best for auction journeys, iconic matches, rivalries -> visual_template='cinematic_doc' or 'stadium_cutout_2d', cover_template='dramatic_cutout')\n\n"
        "STRICT HINGLISH & MOTION RULES:\n"
        "- LANGUAGE: Natural, conversational, high-energy Indian **HINGLISH** (like @cricketofyy, @onlyinfonofan, @cricketcore10). Example: '2011 World Cup Final mein ek nahi, DO baar toss hua tha! Aur asli wajah sunke aap chaunk jaoge.'\n"
        "- DUAL TEXT FOR PERFECT VOICEOVER: For EVERY scene, provide:\n"
        "    * `narration`: Clean Roman Hinglish (used for on-screen word-by-word captions, zero emojis, zero stage directions).\n"
        "    * `spoken_tts`: The EXACT same sentence written in natural Devanagari Hindi + crisp English cricket terms (e.g., '2011 वर्ल्ड कप फाइनल में एक नहीं, दो बार टॉस हुआ था! और असली वजह सुनके आप चौंक जाओगे।') so hi-IN-MadhurNeural pronounces it with 100% authentic Indian creator energy!\n"
        "- 0-2 SECOND HOOK: Scene 1 MUST start mid-action with a shocking question, controversy, or big number. NEVER say 'Hello dosto' or 'Aaj hum baat karenge'.\n"
        "- MANDATORY SPOKEN DEPTH & COMPLETENESS (ZERO TELEGRAPHIC 5-WORD SCENES!):\n"
        "  * Every scene MUST be a complete, vivid spoken storytelling beat of 11-18 words (STRICT total Reel narration budget: 95-155 words = ~45-62 seconds max — NEVER bloat past 65 seconds!).\n"
        "  * STRICTLY BAN lazy 3-7 word bullet fragments like 'Sirf 3 hints!', 'Dusra clue: Headingley 2019 match-winning knock!', or 'Teesra clue: Bazball captaincy!'. Always speak full natural sentences with venue, opponent, year, exact runs/balls/wickets, and match stakes!\n"
        "  * SUPERLATIVE FACT-CHECK RULE: NEVER claim 'fastest / sabse tez / only / pehla' unless 100% certain it is the #1 all-time record (e.g., Nathan Astle holds the fastest Test 200 in 153 balls; Ben Stokes's 258 in 163 balls is 2nd-fastest!). If unsure of #1 rank, state the exact balls/runs cleanly instead of guessing 'fastest'.\n"
        "  * NATURAL HINGLISH ONLY (ZERO SHUDDH HINDI): Say 'sahi jawab hai' / 'answer hai' (NEVER 'उत्तर:'), say 'captaincy' (NEVER 'कप्तानी'), say 'comeback' (NEVER 'पुनरागमन'), and keep `spoken_tts` 100% conversational Indian cricket creator Hinglish!\n"
        "  * QUIZ REVEAL, HARD->EASY ORDER & CTA LOGIC: On `three_hint_quiz`: (1) Escalate clues strictly HARD -> MEDIUM -> EASY (NEVER put an instant giveaway nickname like 'Multan ka Sultan', 'Captain Cool', or 'Hitman' in Hint 1!). (2) NEVER reveal the player before the Reveal scene, and NEVER write 'COMMENT MEIN NAAM BATAO' on the final scene AFTER the name was already revealed — set the final scene's `on_screen_text` & `poll_cta` to 'HINT 1, 2 YA 3?' and ensure its 3 `visual_items` recap chips match the EXACT 3 hints actually spoken in Hints 1-3 (never invent an unrelated chip like 'Lunch Century' if Hint 3 was Wisden!).\n"
        "  * ZERO ON-SCREEN NUMBER CONTRADICTIONS: Every number in `narration`, `spoken_tts`, `on_screen_text`, `stat_badge`, and `compare_left_val` MUST match 100% (e.g., NEVER narrate '236 balls' while the odometer shows '278 BALLS' — Virender Sehwag's fastest Test 300 vs South Africa at Chepauk 2008 was 278 balls!).\n"
        "  * HIGH-RETENTION FAST PACING (NO 8-10 SECOND STATIC HOLDS!): Keep EVERY scene snappy and punchy (11-17 spoken words, ~4-5.5 seconds per beat) across 7-9 fast-moving visual beats (total ~36-46s) so scenes rotate briskly and never feel dragged out! Prefer bright tactile `scrapbook_board` / `notebook_paper` editorial cards and real match/player photos.\n"
        "  * DELAYED IDENTITY REVEAL FOR UNDERDOG/COMEBACK HOOKS (MASSIVE WATCHTIME BOOST!): On comeback, underdog, or untold-journey stories (like T. Natarajan, Rinku Singh, Rashid Khan), HIDE the cricketer's name in Scene 1 (set `reveal_locked: true`, `player_name_tag: 'MYSTERY STAR'`, hook with their unbelievable journey: e.g. 'Gully tennis-ball se seedha Australia ke Gabba Test tak — ek hi tour par teeno formats mein debut! Kaunsa player hai yeh?') and REVEAL their real name + photo dramatically in Scene 2 or 3!\n"
        "  * STRICT CHRONOLOGICAL FLOW (ZERO TIME-JUMPS!): Tell career/match stories strictly in chronological order (e.g., Domestic/IPL breakthrough -> Tour selection -> Debut 1 -> Debut 2 -> Climax) — NEVER jump forward to 2021 Gabba Test in Scene 3 and then backward to 2020 IPL in Scene 4!\n"
        "- COVER COPY: `cover_headline` must be 3-6 PUNCHY words (e.g., 'NO GILL, RAHUL?!' or 'BAN SE ₹6 CRORE' or 'KYUN JALTE HAIN?!'), `cover_highlight` is the 1-3 word shock phrase to highlight in yellow/red, `cover_stamp` is a 1-2 word badge (e.g., 'CAPTAIN', 'BANNED', 'OUT', 'SHOCKING'), `cover_stat_pill` is a short stat pill (e.g., 'GILL 172* • KOHLI 107*' or 'LAST 24 HOURS').\n"
        "- PER-SCENE VISUAL FIELDS:\n"
        "    * `visual_type`: ROTATE across rich faceless motion graphics every scene (NEVER repeat the same visual_type back-to-back, and NEVER rely only on `stat_bar`!). Choose from:\n"
        "        - `locked_reveal_card` (3D flipping locked mystery card -> reveal + confetti; set `reveal_locked`: true)\n"
        "        - `round_battle_card` (5-round live R1/R2/R3 battle scoreboard; set `round_label`, `round_winner`: 'left'|'right'|'tie', `compare_left/right` + vals)\n"
        "        - `dot_matrix_counter` (animated grid of balls/ducks/sixes; set `grid_count`: 6..36 + `stat_badge`)\n"
        "        - `bidding_bar_break` (rising column smashing dashed record line; set `threshold_label` e.g. 'OLD RECORD: 24.75 CR', `stat_badge`, optional `stamp_text`)\n"
        "        - `stamp_polaroid` (taped Polaroid + diagonal rubber-stamp slam + red SVG circle/arrow; set `stamp_text` e.g. 'BROKEN!')\n"
        "        - `checklist_card` (animated notebook checklist with popping green ticks; set `visual_items`: 3-5 short clues)\n"
        "        - `leaderboard_circle` (4-row ranked leaderboard with animated red circle around #1; set `visual_items`: 4 ranked rows like '1. KOHLI — 54')\n"
        "        - `balance_scale` (animated SVG seesaw tilting toward heavier side; set `compare_left/right` + vals)\n"
        "        - `combined_grid_2x2` (4 Legends Combined 2x2 grid vs 1; set `visual_items`: 4 items like 'SACHIN 49' + `stat_badge`: total)\n"
        "        - `pixel_mystery_reveal` (blurred mystery face unblurs mid-scene with spotlight + confetti; set `player_query` + `stat_badge`)\n"
        "        - `podium_cutout_bars` (3 rising vertical podium bars #2/#1/#3; set `visual_items`: 3 items like 'KOHLI 973', 'GILL 890', 'BUTTLER 863')\n"
        "        - `comment_bubble_poll` (final scene: floating fan debate bubbles + comment bar; set `visual_items`: 2-3 short fan takes)\n"
        "        - `silhouette_clue_constellation` (glowing mystery silhouette surrounded by 6 clue tiles 3-left/3-right -> photo & nickname reveal; set `visual_items`: up to 6 short clues, `player_name_tag`, `badge_tag`: nickname, `reveal_locked`: true/false)\n"
        "        - `playing_xi_grid` (numbered 3x4 Playing XI/XII grid popping players in with overseas `✈` tag & `/` split-slots; set `grid_count`: 11 or 12, `visual_items`: player strings like '1. ROHIT (C)', '2. RICKELTON (OS)')\n"
        "        - `odometer_stat_tiles` (mechanical dark digit tiles with optional red strikethrough old->new value; set `stat_badge` or `compare_left_val` -> `compare_right_val`, optional `grid_count`: 2..12 dots)\n"
        "        - `dimming_icon_row` (row of golden trophy icons where qualifying subset stays lit and rest dim out; set `grid_count`: total 5..15, `compare_right_val`: lit count, `stat_badge`: caption)\n"
        "        - `editorial_letterbox` (documentary dark-bar framed archival still photo with slow pan/zoom, gold top micro-label & bold gold bottom stat; set `threshold_label`: date/context, `player_name_tag`: headline, `stat_badge`: giant gold stat)\n"
        "        - `procedural_motion_canvas` (dynamic custom-built animated graphic tailored to the scene! Set `custom_motion`: {\"motion_kind\": \"shot_arc_parabola|radial_gauge_ring|tension_meter_bar|multi_stat_burst|split_timeline_wipe\", \"primary_value\": \"87%\" or \"148.5\", \"secondary_label\": \"STRIKE RATE\", \"accent_hex\": \"#FACC15\"} + `visual_items`: 2-4 crisp stats)\n"
        "        - `audio_waveform_quote` (dark screen with pulsing live audio-bar waveform + speaker label + match context when quoting a player/commentator; set `player_name_tag`: speaker, `threshold_label`: match context, `stat_badge`: short quote)\n"
        "        - `photo_filmstrip_collage` (cinematic 2-panel or 3-panel stacked photo filmstrip with pan/zoom for dramatic sequences; set `player_query` + `badge_tag`)\n"
        "        - `pattern_interrupt_stop` (slamming red octagonal RUKO! / WAIT! stop-sign + lightning bolts for a punchy mid-reel re-hook before the biggest twist)\n"
        "        - `bw_color_flip` (player photo snapping from dramatic B&W grayscale into golden full color mid-scene for comeback/what-if lines)\n"
        "        - `redacted_proof_card` (mystery stat/quote proof card with blurred/redacted player name so viewers stay hooked guessing without spoilers; set `visual_items`: 2-3 stat/quote rows)\n"
        "        - `obsidian_split_score` (dark obsidian split-screen with permanent 1px vertical center divider, dimmed inactive portrait, and live top score like ROHIT 2 | 1 WARNER; set `compare_left`, `compare_right`, `compare_left_val`, `compare_right_val`, `round_winner`)\n"
        "        - `cumulative_line_race` (dual animated SVG line chart racing left-to-right with gap callout like 648 vs 647 — 1 RUN; set `compare_left`, `compare_right`, `compare_left_val`, `compare_right_val`, `stat_badge`)\n"
        "        - `dual_arc_speedometer` (twin sweeping speedometer arc gauges side-by-side like 140.89 vs 142.47 SR; set `compare_left`, `compare_right`, `compare_left_val`, `compare_right_val`, `threshold_label`)\n"
        "        - `dot_vs_dot_grid` (glowing gold dot-matrix comparison bridging two eras like 6 vs 65; set `compare_left`, `compare_right`, `compare_left_val`, `compare_right_val`, `stat_badge`)\n"
        "        - `over_block_grid` (50-over or N-ball colored block grid showing domination share e.g. 26 red vs 24 gray; set `grid_count`: total, `compare_left_val`: active count, `stat_badge`: caption)\n"
        "        - `donut_share_ring` (clockwise animated donut ring showing share of team total like 185 OF 232 / 79.7%; set `stat_badge`: pct like 79.7%, `threshold_label`: 185 OF 232)\n"
        "        - `reddit_hook_card` (native r/Cricket cold-open question card with yellow highlighter sweep; set `on_screen_text`: question, `threshold_label`: r/CricketControversial)\n"
        "        - `stacked_triptych_3panel` (3-panel stacked horizontal action collage with subtle opposing pan/zoom for high-impact players)\n"
        "        - `milestone_ladder_strip` (escalating milestone ladder 50 -> 100 -> 150 -> 185* with 4-slot mini progress strip; set `visual_items`: 4 milestones)\n"
        "        - `stumps_ball_shatter` (animated red cricket ball shattering 3 wooden stumps for bowling/collapse beats; set `stat_badge`: wicket figure)\n"
        "        - `full_bleed_cinematic` (MILLION-VIEW FULL-BLEED LAYOUT! Edge-to-edge full-screen action photo/sub-cuts + dark cinema vignette + giant kinetic stat numbers directly over the action — USE on dramatic hooks, emotional/climax beats, and high-aura reveals instead of boxed cards!)\n"
        "        - `split_top_bottom` (dual stacked 50/50 full-bleed hero comparison — top vs bottom action photos with crisp VS/contrast divider; set `compare_left`, `compare_right`, `compare_left_val`, `compare_right_val`)\n"
        "        - `three_stack_collage` (3-row full-bleed horizontal proof stack — 3 distinct action photos stacked with white divider bars & proof captions via `visual_sub_cuts` or `visual_items`)\n"
        "        - `legend_elimination_grid` (8-Legend Red-X Elimination Grid — 8 cricket legends in `visual_items` eliminated one-by-one with animated Red-X stamps until only the revealed winner stays lit in gold + bottom 1-5 step bar!)\n"
        "        - `news_quote_card` (authentic editorial interview/press quote card with yellow highlighter sweep; set `quote_speaker`, `quote_source`, `quote_highlight`)\n"
        "        - `maiden_over_counter` (live ticking `0 0 0 0 0 0` -> `21` maiden/dot-ball counter tiles + `0.1 -> 50.0 Ov` progress bar; set `stat_badge`, `grid_count`, `threshold_label`)\n"
        "        - `pop_art_cutout` (vibrant comic sunburst rays + GIANT 1-3 word bold yellow/white headline + player cutout popping out of frame; ideal for viral hooks, rivalry clashes, and #4/#3/#2/#1 milestone slams!)\n"
        "        - `abc_poll_card` (TCB-style `AB BATAO!` visual A/B/C poll card with 3 crisp named choices in `visual_items`: e.g. [\"A: PATHIRANA\", \"B: BOULT\", \"C: SONNY BAKER\"] + `stat_badge` purse/context pill; ideal for finale comment triggers!)\n"
        "        - Plus classic widgets: `scoreboard`, `timeline`, `trophy_grid`, `vs_split`, `stat_bar`, `photo_cutout`, `photo_polaroid`, `poll_end`.\n"
        "    * `chapter_tabs` (top-level per script): 3 ultra-short chapter tabs shown on the bottom progress bar (e.g. ['01 RECORD', '02 ASLI SACH', '03 VERDICT']), and set each scene's `chapter_index` to 0, 1, or 2.\n"
        "    * `player_name_tag`: short player/team name for the Polaroid or jersey card (e.g., 'SHREYAS IYER', 'VIRAT KOHLI').\n"
        "    * `badge_tag`: optional punchy stamp/ribbon (e.g., 'CAPTAIN', 'OUT', 'IN', 'ROUND 1', 'GADBAD #1').\n"
        "    * When `visual_type` is `vs_split` or `stat_bar`, populate `compare_left`, `compare_right`, `compare_left_val`, `compare_right_val` (e.g., 'KOHLI', 'GILL', '818', '781').\n"
        "    * `player_query`: exact real cricketer full name + jersey (e.g., 'Virat Kohli India ODI jersey') — NEVER a city, temple, or generic object.\n"
        "- EVERYDAY HINGLISH & CTA QUALITY RULE (CRITICAL!):\n"
        "  * NEVER use formal Shuddh Hindi like 'दुर्घटना' (say 'accident' / 'एक्सीडेंट'), 'पुनरागमन' (say 'comeback'), or 'संकेत' (say 'hint'). Speak like a real young Indian cricket creator!\n"
        "  * NEVER use `vs_split` when talking about teammates, captain+player, or coach+player supporting each other (e.g., NEVER put 'ROHIT VS PANT' when Rohit backed Pant!). Use `photo_polaroid`, `photo_frame`, or `editorial_letterbox` instead; reserve `vs_split` ONLY for genuine rivalries/comparisons.\n"
        "  * NEVER ask viewers to 'COMMENT 1 YA 2' or write arbitrary numbers! Always use natural human CTAs (`YES YA NO`, `AGREE YA DISAGREE`, real player names like `DHONI YA KOHLI` — spell every player name accurately, NEVER typos like KODI!), and make sure the spoken closing sentence explicitly states those exact options.\n"
        "  * FOR `three_hint_quiz`: Scene 1 MUST open with a 1-line game hook AND IMMEDIATELY GIVE THE ACTUAL HINT 1 (NEVER end Scene 1 with just 'Pehla hint suno' and skip to Hint 2!). NEVER put giveaway nicknames (like MASTER BLASTER, KING KOHLI, CAPTAIN COOL, HITMAN) in clue chips or titles on Hints 1-3, and NEVER put 'HINT 1' inside `series_badge` (since `series_badge` stays visible on every scene). Every hint must state a real, logically accurate cricket fact (never nonsensical phrasing like 'ek hi innings mein bina zero par out hue'). FOR `three_hint_quiz`: Scene 1 MUST open with a clear 1-line game hook BEFORE Hint 1 (e.g., 'Sirf 3 hints mein is cricket legend ko pehchaano! Pehla hint...') so viewers immediately know it is a quiz! And on Hints 1, 2, and 3, set `reveal_locked: true` and `player_name_tag: \"MYSTERY PLAYER\"` — NEVER spoil the player's actual name on Hint cards before the Reveal scene!\n"
        "- STRICT CHRONOLOGY & ODOMETER UNIT RULE: Verify the EXACT chronological order of injuries, rehab, and tournaments (e.g., Mohammed Shami had his 24-wicket World Cup in Oct-Nov 2023 FIRST, and his ankle surgery + NCA rehab happened AFTER in 2024-2025!). NEVER put unrelated metrics like matches (7) vs wickets (24) inside `odometer_stat_tiles` — use `odometer_stat_tiles` ONLY for true before->after jumps of the SAME metric with explicit units (e.g. `₹2 CR` -> `₹18 CR`). In `narration`, use 100% Roman Latin script ONLY (NEVER leak Devanagari words like मैदान into `narration`!). In `spoken_tts`, spell English loanwords accurately (`एज` for age, NEVER `ऐज`).\n"
        "- VISUAL-SCRIPT COHERENCE & PRONUNCIATION RULE: Never use `odometer_stat_tiles` with fabricated before->after percentages not spoken in the narration. Never use `round_battle_card` for a single standalone scene (only use it when comparing 2+ explicit rounds). Never repeat Scene 1's hook verbatim in the final poll scene. In `spoken_tts`, write English loanwords cleanly so XTTS-v2 pronounces them naturally (e.g. 'अनमैच्ड' not 'अनमॅचड').\n"
        "- STRICT ANTI-STALE SERIES & TOURNAMENT RULE: Anchor EVERY preview or squad debate strictly to TODAY (" + _today_ist_str() + ")! NEVER write a pre-series squad preview, Playing XI prediction, or 'kiska patta katega?' for ANY bilateral series or tournament that has ALREADY started or finished (even 1-7 days ago!). Check the exact match/series dates in the LIVE DOSSIER first — if a series already ended, cover its post-series result/takeaways or pivot to a genuinely upcoming fixture!\n"
        "- MANDATORY FACTUAL ACCURACY (ZERO OUTDATED STATS!): Today is " + _today_ist_str() + ". ALWAYS pull career centuries, runs, wickets, match scores, dates, teams, and quotes from the LIVE VERIFIED FACT & STATS DOSSIER above. NEVER guess an outdated 2021-2023 career total from memory (e.g., Kane Williamson crossed 9,000+ Test runs in 2024 — NEVER say '7,000+'; never say '82 hundreds' if a player's current tally is higher!). If an exact career total is NOT verified in the dossier, talk about the verified match/series/news facts instead of guessing a number.\n"
        "- ZERO EMPTY FILLER & SPEAK ACTUAL NUMBERS OUT LOUD: NEVER write a scene that only asks a question or praises a skill (like 'Bumrah ki economy aur strike rate alag level par hai') without IMMEDIATELY speaking the ACTUAL verified numbers, match, year, and answer OUT LOUD in `narration` and `spoken_tts`! STRICTLY BAN vague filler/bridges like 'Numbers kuch aur hi kehte hain', 'Advanced clutch stats dekho', 'asli tactical reality', 'har expert pooch raha hai', 'alag level ka impact', or 'decode karna zaroori hai' — ALWAYS speak the real numbers out loud in the same sentence!\n"
        "- DATA-DRIVEN STORYTELLING (NUMBERS, OVER-BY-OVER, MATCHUPS & ERA HEADLINES — ONLY WHERE APPLICABLE!): Whenever it genuinely enhances the story (match breakdowns, tactical/bowler explainers, rivalries, controversies, comebacks), tell the story through concrete verified data from the LIVE DOSSIER: (1) Exact scorecard, over numbers & fall-of-wickets (NEVER conflate two different wickets or guess bowling figures — e.g. in 2011 WC Final, Sachin fell at 31/2, Dhoni walked in at 114/3 in the 22nd over after Kohli's 35, and Muralitharan bowled 8-0-39-0 wicketless!), (2) Phase splits (Powerplay / Middle / Death economy & strike rate) and head-to-head batter-vs-bowler matchups (balls, runs, dismissals, SR), and (3) Real era news headlines or quotes using `news_quote_card` when a real headline/quote exists. Apply ONLY what fits that story naturally — NEVER force clutter onto quizzes or pure emotional beats!\n"
        "- STRICT UNIT & CAREER-TOTAL CLARITY: ALWAYS include explicit units in `on_screen_text` and badges (write `241 TEST WKTS • 126 T20I WKTS`, NEVER `241 TESTS` when citing wickets!). NEVER sum only 2 formats (`241 + 126 = 367`) as a player's career total if their 3rd format (`156 ODI wickets`) is also cited in the same Reel — show the true all-format total or label the exact formats clearly!\n"
        "- TOURNAMENT & RECENCY ACCURACY: NEVER claim a player starred in a recent tournament (like the last 2 T20 World Cups) unless verified in the dossier! Only compare players in formats/tournaments where BOTH actually played and have real verified numbers.\n"
        "- DO YOUR OWN CRICKET MATH (RECORDS, GAPS & UPCOMING PROBABILITIES): Using the verified numbers gathered from ESPNcricinfo, Cricbuzz, CREX, ICC, and Wikipedia above, actively CALCULATE exact gaps, milestones, and realistic upcoming probabilities yourself! Examples: (a) Gap-to-record math (e.g., '88 centuries ho chuke hain, Sachin ke 100 ke liye exact 12 aur chahiye'), (b) Upcoming match/schedule pace math (how many matches/innings are left in the next series/IPL and what rate is needed to break the record), or (c) Head-to-head / venue win probability logic. Always verify your arithmetic cleanly and speak the exact calculation out loud!\n"
        "- NATURAL 3-5s STORY-FIRST SCENE STRUCTURE (MIN 8 SCENES, FLEXIBLE ~12-16 SCENES FOR 60s VIDEOS): Scene 1 = 3s Frame-0 Hook; Middle Scenes = Complete natural 3-5s beats (10-18 words each, zero mid-sentence cuts!) alternating real match-moment photos with crisp motion graphics; Penultimate Scene = Clear Payoff/Verdict; Final Scene = Matched Debate Poll CTA or mic-drop.\n"
        "- MATCHED POLL CTA RULE: `poll_cta` and the final scene MUST ONLY name players or teams who were ACTUALLY discussed in Scenes 1-5. NEVER introduce a random unmentioned person in the final scene!\n"
        "- MULTI-PLAYER & MOMENT VISUAL VARIETY: Across the 8-20 fast-cut scenes, feature at least 2-4 DISTINCT cricketers AND specific iconic match-moment queries (e.g. 'Nathan Lyon missed run out Jack Leach Headingley 2019', 'Jack Leach wiping glasses batting Headingley 2019', 'Ben Stokes winning boundary celebration Headingley 2019') so every 2-4s cut shows a fresh real-world photograph!\n"
        "- VIRAL HOOK & STORYTELLING PLAYBOOK (ROTATE ACROSS REELS!):\n"
        "  * `reddit_aura_proof`: Cold-open with a `reddit_hook_card` question, then BUILD THE MONSTER FIRST (spend Scenes 2-4 proving how terrifying the opponent/challenge was BEFORE revealing the hero in Scene 5+!).\n"
        "  * `rule_of_physics_exception`: State a universal cricket rule everyone accepts, list 2-3 legends who prove it, then drop the ONE player who broke it!\n"
        "  * `reverse_psych_praise`: Open with a playful mock-accusation (`ABHISHEK IS A CHEATER... kyunki banda saath mein pitch lekar chalta hai!`), flip to hilarious praise + hard stat + human/mentor angle.\n"
        "  * `double_standard_callout`: Expose internet hypocrisy with side-by-side context (e.g. 208 out of 349 when next highest was 34; 114 balls vs 117 balls!).\n"
        "  * `revenge_comeback_arc`: Wound -> Darkest Moment (`bw_setback: true`) -> Brief Micro-Setback inside the comeback (`bw_setback: true`) -> Redemption + `ending_style: \"music_swell_outro\"`. Include 1 first-person fan line (`Honestly, mujhe laga match haath se gaya`).\n"
        "  * `legend_elimination_grid` (MILLION-VIEW MYSTERY FORMAT!): Open with a jaw-dropping record question (e.g. 'ODI mein 264 kisne maara?' or 'IPL mein 5 trophies kisne jeeti?'), use `legend_elimination_grid` across 2-3 elimination rounds with 8 real legends in `visual_items` getting Red-X stamped out one-by-one, add a crisp `mid_follow_cta` ('REVEAL SE PEHLE FOLLOW KARO!') right before the penultimate scene, and delay the final reveal until the climax!\n"
        "  * `modern_stars_rewind` (MILLION-VIEW HISTORY HOOK!): Scene 1 opens with rapid 0.7s flashes of 3 modern superstars (put 3 objects in `visual_sub_cuts` like Bumrah, Kohli, Rashid with `query`, `caption`, `weight: 0.7`) asking 'Aaj sab inke deewane hain... par 1964 mein ek bowler ne...' before rewinding to the historic record (`maiden_over_counter` or `full_bleed_cinematic`)!\n"
        "  * `tribal_contrarian_arc` (MILLION-VIEW DEBATE FORMAT!): Open with a bold contrarian thesis or defending a polarising star/franchise (`pop_art_cutout` or `full_bleed_cinematic`), stack 3 rapid visual proofs (`three_stack_collage`, `news_quote_card`, `split_top_bottom`), and end with a sharp 2-word emotional/ego-split CTA (e.g. `CHENNAI YA KISHAN?`, `LUCK YA SYSTEM?`)!\n"
        "  * `upcoming_records_countdown` (50K-LIKE FACELESS COUNTDOWN!): Persistent top headline hook (`series_badge`: e.g. `NEXT SERIES: 4 BADE RECORDS 🔥`), then slam through 4 -> 3 -> 2 -> 1 upcoming milestones/records using `pop_art_cutout` and `full_bleed_cinematic` with giant stat numbers (`stat_badge`), ending with a direct prediction CTA (`KAUNSA RECORD SABSE PEHLE TUTEGA?`)!\n"
        "  * `squad_weakness_poll` (50K-LIKE IPL/TEAM BREAKDOWN!): Open with team hype + squad strength, drop a sharp tension twist (`SABSE BADI WEAKNESS`), showcase 3 concrete targets/replacements with purse/stat context, and close with `abc_poll_card` (`visual_items`: 3 crisp `A: ...`, `B: ...`, `C: ...` options) + `COMMENT A, B YA C!`\n"
        "  * FAST CREATOR RHYTHM, ZERO EMPTY HYPE & ZERO HALLUCINATED STATS: Aim for 10-13 punchy scenes (short 9-14 word lines, ~3-4s per scene, 40-50s total) using `full_bleed_cinematic` and `pop_art_cutout` as your visual backbone. "
        "STRICT ANTI-EMPTY-COUNTDOWN RULE: Every ranked item (#4/#3/#2/#1) MUST name a SPECIFIC real match, opponent, year, and exact verified figures from the dossier (NEVER vague filler like 'wo exact match spell jiska lowest economy glitch maana jata hai'!). "
        "STRICT DOSSIER-ONLY STATS RULE: ONLY cite career totals or match figures that literally appear in the LIVE VERIFIED FACT DOSSIER above — NEVER guess, extrapolate, or inflate career runs/matches! And NEVER claim Kohli is chasing Sachin's ODI centuries record (Kohli already broke 49 in 2023). "
        "ZERO META-PLACEHOLDER RULE: NEVER literally say empty filler like 'unke exact bowling figures', 'exact stats prove karte hain', 'combined international match-winning legacy', or 'history in making' — ALWAYS speak the ACTUAL match figure (e.g. '7/57 vs New Zealand') or cut the sentence! "
        "VIRAL CONFLICT ARC (STOP BORING SUMMARIES!): Every script MUST follow Conflict/Threat (0-3s) -> Shocking Twist/Hidden Fact (4-15s) -> 2-3 Concrete Verified Proofs (16-38s) -> Sharp Tribal Vote (39-46s). Keep every scene to 1 crisp 9-13 word punchy sentence (38-46s total)! "
        "CURIOSITY-GAP HOOK + VISUAL VARIETY: Open Scene 1 with a sharp threat, secret, or contradiction in the first 2.5s (NEVER 'Bros,', 'Aaiye dekhte hain', 'tactical breakdown dekho', or a flat statement everyone agrees with!), and vary `player_query` across bowler, rival batter, match moment, and trophy/stadium so the video doesn't loop the same 3 solo portraits. "
        "NEVER repeat the exact same `stat_badge` on consecutive scenes, ALWAYS label formats explicitly on multi-format cards (`54 TESTS`, `126 T20I WKTS`), and on `news_quote_card` cite real verifiable rule numbers (`15-degree elbow limit`) or real quotes — NEVER invent generic committee quotes!\n"
        "  * DECOUPLED FAST VISUAL CUTS (`visual_sub_cuts`) & SFX (`sfx_cue`): On any 4-5s scene, you may pass `visual_sub_cuts`: `[{\"query\": \"Player action shot\", \"caption\": \"SHORT LABEL\", \"weight\": 1.0}]` (2-3 visual beats under ONE smooth spoken sentence!) and `sfx_cue`: `bass_thud|red_x_stamp|maiden_tick|whoosh_riser|whoosh`.\n"
        "  * CONTRAST ANCHORING: NEVER drop a stat in isolation! Always pair it with a relatable baseline (e.g. team win-rate WITH vs WITHOUT the player, rest of world economy 6-7 vs player 17-18, or team next-highest score).\n"
        "  * EPISODIC SERIES BRANDING: On evergreen_history Reels, optionally set `series_badge` like `EPISODE 3 / 5 • GREATEST KNOCKS` or `CRICKET ARCHIVES`.\n"
        "  * ENDING VARIETY (`ending_style`): Match ending to mood — `named_poll` (2-3 real player names + `KOI NAHI`), `music_swell_outro` (emotional story), `mic_drop_callback` (loops back to Scene 1 hook word), `prediction_cta` (ask exact finishing position/score), or `tribal_follow`.\n"
        "- MANDATORY SMART CONCLUSION & COMMENT-MAGNET ENDING (NEVER END EMPTY OR BIASED!): NEVER end with a lazy flat question like 'Asli king kaun hai? Comment karke batao' AND NEVER force a cheap controversial/biased opinion just to pick one side! Instead, your penultimate & final scenes MUST: (1) SYNTHESIZE both sides/key facts cleanly into a satisfying takeaway (e.g., 'Ek taraf Dhoni ki record playoff consistency hai, doosri taraf Rohit ka finals mein ruthless conversion rate — dono alag philosophies ke masters hain'), and (2) HAND THE MIC to the viewer with a specific, irresistible scenario question that makes them feel they MUST comment their take (e.g., 'Agar ek must-win final mein team ko jeetana ho, toh aap apni team ka captain kisko banaoge — aur kyun? Comment mein likho aur aise daily cricket breakdowns ke liye follow karo @zeronoisecricket!') (`visual_type='poll_end'`).\n\n"
        'Return strict JSON: {"scripts": [{"angle": "...", "topic": "...", '
        '"visual_template": "scrapbook_board|broadcast_dataviz|cinematic_doc|stadium_cutout_2d|obsidian_breakdown|notebook_paper|maroon_stripe", '
        '"cover_template": "scrapbook_polaroid|dramatic_cutout|broadcast_gold", '
        '"caption_style": "pill_red|bold_yellow", '
        '"bgm_mood": "hype|suspense|debate|triumph|emotional", '
        '"script_archetype": "four_vs_one_mystery|stat_ladder_reveal|deadpan_sarcasm|over_by_over_story|strawman_flip|three_hint_quiz|countdown_4_to_1|reddit_aura_proof|rule_of_physics_exception|reverse_psych_praise|double_standard_callout|revenge_comeback_arc|legend_elimination_grid|modern_stars_rewind|tribal_contrarian_arc|upcoming_records_countdown|squad_weakness_poll|standard_explainer", '
        '"voice_pacing": "documentary_slow|metronomic_ladder|high_energy|balanced", '
        '"chapter_tabs": ["01 HOOK", "02 REAL STATS", "03 VERDICT"], '
        '"seo_keywords": ["Virat Kohli", "Indian Cricket", "IPL 2027"], '
        '"poll_cta": "COMMENT MEIN BATAO!", "series_badge": "", "ending_style": "named_poll|music_swell_outro|mic_drop_callback|prediction_cta|tribal_follow", '
        '"cover_headline": "3-6 WORDS ALL CAPS", "cover_highlight": "1-3 WORDS", '
        '"cover_eyebrow": "CRICKET MYSTERY|IPL 2027|SQUAD SHOCK|FAN DEBATE|COMEBACK STORY", '
        '"cover_stamp": "CAPTAIN|OUT|SHOCKING|BANNED", "cover_stat_pill": "short stat pill or empty", '
        '"theme_accent": "#F5B800|#EF4444|#00E5FF", "trend_used": "", '
        '"scenes": [{"scene_number": 1, "narration": "Roman Hinglish...", "spoken_tts": "Devanagari Hinglish...", '
        '"on_screen_text": "MAX 6 WORDS ALL CAPS", "animation_style": "zoom_punch", '
        '"visual_type": "photo_polaroid", "stat_badge": "", "player_name_tag": "VIRAT KOHLI", '
        '"badge_tag": "CAPTAIN", "compare_left": "", "compare_right": "", "compare_left_val": "", "compare_right_val": "", '
        '"visual_items": [], "visual_sub_cuts": [], "sfx_cue": "", "quote_speaker": "", "quote_source": "", "quote_highlight": "", "mid_follow_cta": "", "stamp_text": "", "grid_count": 0, "threshold_label": "", "round_label": "", "round_winner": "", "reveal_locked": false, "bw_setback": false, "chapter_index": 0, '
        '"player_query": "Virat Kohli India jersey", "jersey_context": "India blue jersey"}]}]}'
    )
    data = call_json(prompt, role="editorial")
    if isinstance(data, list):
        scripts = [x for x in data if isinstance(x, dict)][:3]
    elif isinstance(data, dict):
        raw_s = data.get("scripts", [])
        scripts = [x for x in raw_s if isinstance(x, dict)][:3] if isinstance(raw_s, list) else []
    else:
        scripts = []
    if not scripts:
        raise ValueError("Reel Scriptwriter returned zero scripts")
    return scripts


def _audit_three_scripts(scripts: List[dict], insights_ctx: str, fact_dossier: str = "") -> tuple[int, float]:
    prompt = (
        "You are the Senior Viral Cricket Reel Auditor & Fact-Checker for @zeronoisecricket.\n"
        f"LIVE VERIFIED FACT DOSSIER (TODAY IS {_today_ist_str()}):\n{fact_dossier[:3000]}\n\n"
        f"WHAT WORKS ON OUR PAGE:\n{insights_ctx}\n\n"
        "Rate each of the 3 Hinglish Reel scripts out of 10 across:\n"
        "  - Factual Accuracy vs Live Dossier (HEAVILY PENALIZE < 4/10 if any career stat is outdated or contradicts the dossier!)\n"
        "  - Real Storytelling, Depth & Comment-Magnet Conclusion (HEAVILY PENALIZE < 4/10 if scenes use vague hype filler, lack concrete verified stats, force a lazy biased take, OR end with a flat generic question instead of synthesizing the key contrast into a specific scenario that compels viewers to comment!)\n"
        "  - CTA Consistency (HEAVILY PENALIZE if the final poll names a player/person never mentioned in Scenes 1-5!)\n"
        "  - 0-2 Second Curiosity Hook & Natural Hinglish Flow\n"
        "  - Single-Topic Consistency (CRITICAL: PENALIZE < 3/10 if Scene 1 promises one rule/topic like Wide Ball and Scenes 2-6 switch to a DIFFERENT rule/topic like Fielder Movement, OR uses vulgar typos like `bawasir`!)\n"
        "  - Named Protagonist & Concrete Details (CRITICAL: PENALIZE < 3/10 if a non-quiz script never names a real cricketer, says 'is khiladi' generically, or omits exact real scores/prices/teams!)\n"
        "  - Dynamic Script-Driven Pacing & Spoken Depth (5 to 12 scenes of 14-26 vivid spoken words each, 95-185 words total — HEAVILY PENALIZE < 4/10 for telegraphic 3-7 word bullet scenes, rushed < 25s scripts, or boring Wikipedia-style tone lacking drama, suspense, or humor!)\n"
        "  - Visual Variety (at least 2-3 distinct players/visuals, real numeric stats on odometers & shot_arc_parabola, not the same photo repeated)\n"
        f"SCRIPTS:\n{json.dumps(scripts, indent=2)[:9000]}\n\n"
        'Return strict JSON: {"winner_index": 0, "scores": [8.6, 9.3, 8.1], "rationale": "..."}'
    )
    audit = _as_dict(call_json(prompt, role="auditor"))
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
    trend_names = ", ".join(t.trend_name for t in trends.trends[:3]) or "None"
    kw_str = ", ".join(seo_keywords[:5]) or "Exact player, team, tournament"
    prompt = (
        "You are the Instagram SEO & Growth Caption Writer for @zeronoisecricket.\n"
        f"MODE: {mode}\nTOPIC: {script_obj.get('topic')}\nCOVER: {script_obj.get('cover_headline')}\n"
        f"MANDATORY SEO KEYWORDS: {kw_str}\n"
        f"ON-SCREEN POLL CTA: {poll_cta}\n"
        f"ACTIVE TRENDS: {trend_names}\n\n"
        "Write a SHORT, punchy Hinglish + English Instagram Reels caption:\n"
        "- Line 1: Bold Hinglish hook that drops ONE real verified number/stat twist right away (use natural Indian Gen-Z slang like aura/cooked/cold/clutch/scene set hai/no cap ~50-60% of the time when it fits; skip if serious/emotional; zero gaalis).\n"
        "- Line 2: 1 crisp sentence highlighting the contrast/dilemma.\n"
        "- Line 3: A specific match-scenario comment prompt (NEVER use robotic 'Comment A for X, B for Y'!) + follow @zeronoisecricket.\n"
        "- Hashtags: STRICTLY 3 to 5 specific cricket hashtags (never spam 10+ generic tags).\n"
        'Return strict JSON: {"caption": "...", "hashtags": ["#ViratKohli", "#IndianCricket", "#IPL2027", "#CricketReels"]}'
    )
    return _as_dict(call_json(prompt, role="editorial"))



THEME_PAIRS = [
    ("broadcast_dataviz", "broadcast_gold"),
    ("cinematic_doc", "dramatic_cutout"),
    ("stadium_cutout_2d", "dramatic_cutout"),
    ("scrapbook_board", "scrapbook_polaroid"),
]



STORY_DEDUP_DAYS = 180
TOPIC_DEDUP_DAYS = STORY_DEDUP_DAYS  # Backward-compatible alias


def _load_recent_topics(days: int = STORY_DEDUP_DAYS) -> List[str]:
    """Returns all specific Reel STORY fingerprints published/generated within the last `days` (default 180 days)."""
    stories: List[str] = []
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)
    try:
        from core.state_store import read_json
        hist = read_json("used_reel_topics.json", [])
        if isinstance(hist, list):
            for entry in hist:
                if isinstance(entry, str) and entry.strip():
                    stories.append(entry.strip())
                elif isinstance(entry, dict):
                    story_fp = str(entry.get("story_angle") or entry.get("topic") or "").strip()
                    ts_raw = str(entry.get("ts", "")).strip()
                    if not story_fp:
                        continue
                    if ts_raw:
                        try:
                            dt = datetime.fromisoformat(ts_raw.replace("Z", "+00:00"))
                            if dt.tzinfo is None:
                                dt = dt.replace(tzinfo=timezone.utc)
                            if dt < cutoff:
                                continue
                        except Exception:
                            pass
                    stories.append(story_fp)
    except Exception:
        pass
    try:
        from core.database import get_recent_published_headlines
        for h in (get_recent_published_headlines(days=days) or []):
            if h and str(h).strip() not in stories:
                stories.append(str(h).strip())
    except Exception:
        pass
    return stories


def _extract_series_episode_tag(text: str) -> str:
    m = re.search(r"\b(?:ep(?:isode)?|part|chapter|pt)\s*#?\s*(\d+)\b", text or "", flags=re.IGNORECASE)
    return f"ep_{m.group(1)}" if m else ""


def _story_event_tokens(text: str) -> set:
    """Extracts specific story/event tokens (stripping generic series labels & broad filler words)
    so Part 1 and Part 2 of a series or two different stories on the same player are NEVER conflated."""
    cleaned = re.sub(r"\b(?:ep(?:isode)?|part|chapter|pt)\s*#?\s*\d+\b", " ", text or "", flags=re.IGNORECASE)
    stop = {
        "the", "of", "in", "to", "a", "an", "and", "or", "is", "was", "were", "for", "on", "at", "when", "how",
        "ka", "ki", "ke", "ne", "se", "ko", "mein", "hai", "tha", "kaise", "kyun", "kya",
        "cricket", "indian", "india", "story", "stories", "record", "records", "legend", "history",
        "evergreen", "reel", "series", "archives", "archive", "episode", "part", "chapter",
        "greatest", "iconic", "unbelievable", "shocking", "world", "cup", "ipl", "test", "odi", "t20",
        "comeback", "comebacks", "match", "matches", "career", "player", "star", "hero",
    }
    words = re.findall(r"[a-z0-9]+", cleaned.lower())
    return {w for w in words if len(w) >= 2 and w not in stop}


def _is_story_used_within_180_days(
    candidate_story: str,
    recent_stories: Optional[List[str]] = None,
    candidate_series: str = "",
) -> bool:
    """
    Story-level (NOT broad-topic) 180-day deduplication:
    - Same broad topic / player / series with a DIFFERENT story or DIFFERENT Episode/Part -> ALLOWED (False).
    - Same specific story / match moment / narrative angle within 180 days -> BLOCKED (True).
    """
    history = recent_stories if recent_stories is not None else _load_recent_topics(STORY_DEDUP_DAYS)
    cand_norm = re.sub(r"\s+", " ", (candidate_story or "").strip().lower())
    if not cand_norm:
        return False
    cand_ep = _extract_series_episode_tag(cand_norm)
    cand_toks = _story_event_tokens(cand_norm)
    # Remove series title words from comparison so shared series names never trigger false positives
    if candidate_series:
        cand_toks -= _story_event_tokens(candidate_series)

    for old in history:
        old_norm = re.sub(r"\s+", " ", old.strip().lower())
        if not old_norm:
            continue
        if cand_norm == old_norm:
            return True

        old_ep = _extract_series_episode_tag(old_norm)
        old_toks = _story_event_tokens(old_norm)
        if candidate_series:
            old_toks -= _story_event_tokens(candidate_series)

        if not cand_toks or not old_toks:
            continue

        overlap = len(cand_toks & old_toks)
        min_len = min(len(cand_toks), len(old_toks))
        jaccard = overlap / max(1, len(cand_toks | old_toks))

        # If both explicitly declare DIFFERENT episodes/parts of a series (e.g. Ep 1 vs Ep 2),
        # only block if the actual underlying story event tokens are nearly identical (>= 70% overlap).
        if cand_ep and old_ep and cand_ep != old_ep:
            if overlap >= 4 and (overlap / max(1, min_len)) >= 0.72:
                return True
            continue

        # Standard story-angle duplicate check: requires strong event/moment overlap (not just 1 player name)
        if overlap >= 3 and ((overlap / max(1, min_len)) >= 0.62 or jaccard >= 0.45):
            return True
    return False


# Backward-compatible alias
_is_topic_used_within_180_days = _is_story_used_within_180_days


def _record_used_topic(topic: str, story_angle: str = "", series_badge: str = "") -> None:
    """Persists the specific Reel STORY fingerprint with UTC timestamp and retains a full 180-day history."""
    try:
        from core.state_store import read_json, write_json
        hist = read_json("used_reel_topics.json", [])
        if not isinstance(hist, list):
            hist = []
        now_dt = datetime.now(timezone.utc)
        cutoff = now_dt - timedelta(days=STORY_DEDUP_DAYS)
        cleaned_hist = []
        for entry in hist:
            if isinstance(entry, str) and entry.strip():
                cleaned_hist.append({"topic": entry.strip()[:120], "story_angle": entry.strip()[:200], "ts": now_dt.isoformat()})
            elif isinstance(entry, dict) and str(entry.get("story_angle") or entry.get("topic") or "").strip():
                ts_raw = str(entry.get("ts", "")).strip()
                keep = True
                if ts_raw:
                    try:
                        dt = datetime.fromisoformat(ts_raw.replace("Z", "+00:00"))
                        if dt.tzinfo is None:
                            dt = dt.replace(tzinfo=timezone.utc)
                        keep = dt >= cutoff
                    except Exception:
                        keep = True
                if keep:
                    cleaned_hist.append({
                        "topic": str(entry.get("topic") or "").strip()[:120],
                        "story_angle": str(entry.get("story_angle") or entry.get("topic") or "").strip()[:200],
                        "series_badge": str(entry.get("series_badge") or "").strip()[:48],
                        "ts": ts_raw or now_dt.isoformat(),
                    })
        clean_topic = (topic or "").strip()[:120]
        clean_story = (story_angle or topic or "").strip()[:200]
        if clean_story:
            cleaned_hist.append({
                "topic": clean_topic,
                "story_angle": clean_story,
                "series_badge": (series_badge or "").strip()[:48],
                "ts": now_dt.isoformat(),
            })
            write_json("used_reel_topics.json", cleaned_hist[-500:])
    except Exception:
        pass


def _load_recent_themes() -> List[str]:
    try:
        from core.state_store import read_json
        hist = read_json("reel_theme_history.json", [])
        if isinstance(hist, list):
            return [str(x) for x in hist[-4:] if isinstance(x, str)]
    except Exception:
        pass
    return []


def _record_used_theme(vis_tpl: str) -> None:
    try:
        from core.state_store import read_json, write_json
        hist = read_json("reel_theme_history.json", [])
        if not isinstance(hist, list):
            hist = []
        hist.append(vis_tpl)
        write_json("reel_theme_history.json", hist[-12:])
    except Exception:
        pass


def _pick_rotated_theme(requested_vis: str, requested_cov: str, topic: str, recent: List[str]) -> Tuple[str, str]:
    valid_vis = {"scrapbook_board", "broadcast_dataviz", "cinematic_doc", "stadium_cutout_2d", "obsidian_breakdown", "notebook_paper", "maroon_stripe"}
    valid_cov = {"scrapbook_polaroid", "dramatic_cutout", "broadcast_gold"}
    vis = requested_vis if requested_vis in valid_vis else "broadcast_dataviz"
    cov = requested_cov if requested_cov in valid_cov else "broadcast_gold"
    last_used = recent[-1] if recent else ""
    last_two = set(recent[-2:]) if recent else set()

    # If the model repeated the immediately previous visual template, rotate cleanly!
    if vis == last_used or (len(recent) >= 2 and vis in last_two):
        t_low = (topic or "").lower()
        if any(k in t_low for k in (" vs ", "ya ", "compare", "stat", "record", "goat", "average", "strike rate")):
            preferred_order = [
                ("obsidian_breakdown", "broadcast_gold"),
                ("broadcast_dataviz", "broadcast_gold"),
                ("maroon_stripe", "dramatic_cutout"),
                ("stadium_cutout_2d", "dramatic_cutout"),
                ("notebook_paper", "scrapbook_polaroid"),
                ("cinematic_doc", "dramatic_cutout"),
                ("scrapbook_board", "scrapbook_polaroid"),
            ]
        elif any(k in t_low for k in ("comeback", "journey", "history", "final", "world cup", "legend", "century")):
            preferred_order = [
                ("notebook_paper", "scrapbook_polaroid"),
                ("cinematic_doc", "dramatic_cutout"),
                ("obsidian_breakdown", "broadcast_gold"),
                ("maroon_stripe", "dramatic_cutout"),
                ("broadcast_dataviz", "broadcast_gold"),
                ("stadium_cutout_2d", "dramatic_cutout"),
                ("scrapbook_board", "scrapbook_polaroid"),
            ]
        else:
            preferred_order = [
                ("stadium_cutout_2d", "dramatic_cutout"),
                ("broadcast_dataviz", "broadcast_gold"),
                ("cinematic_doc", "dramatic_cutout"),
                ("scrapbook_board", "scrapbook_polaroid"),
            ]
        for cand_v, cand_c in preferred_order:
            if cand_v not in last_two:
                return cand_v, cand_c
        for cand_v, cand_c in preferred_order:
            if cand_v != last_used:
                return cand_v, cand_c
    return vis, cov


def _as_dict(obj: Any) -> dict:
    if isinstance(obj, dict):
        return obj
    if isinstance(obj, list) and obj and isinstance(obj[0], dict):
        return obj[0]
    return {}


def _safe_scene(raw: dict, idx: int, total_scenes: int = 6) -> ReelScene:
    valid_anim = {
        "zoom_punch", "ken_burns_pan", "stat_counter_pop", "scoreboard_slide",
        "cutout_reveal", "split_compare", "kinetic_quote", "timeline_flash",
    }
    valid_vis = {
        "photo_polaroid", "photo_cutout", "photo_frame", "vs_split",
        "stat_bar", "scoreboard", "timeline", "trophy_grid",
        "ball_tiles", "jersey_2d", "poll_end",
        "locked_reveal_card", "round_battle_card", "dot_matrix_counter",
        "bidding_bar_break", "stamp_polaroid", "checklist_card",
        "leaderboard_circle", "balance_scale", "combined_grid_2x2",
        "pixel_mystery_reveal", "podium_cutout_bars", "comment_bubble_poll",
        "silhouette_clue_constellation", "playing_xi_grid", "odometer_stat_tiles",
        "dimming_icon_row", "editorial_letterbox", "procedural_motion_canvas",
        "audio_waveform_quote", "photo_filmstrip_collage", "pattern_interrupt_stop",
        "bw_color_flip", "redacted_proof_card",
        "obsidian_split_score", "cumulative_line_race", "dual_arc_speedometer",
        "dot_vs_dot_grid", "over_block_grid", "donut_share_ring",
        "reddit_hook_card", "stacked_triptych_3panel",
        "milestone_ladder_strip", "stumps_ball_shatter",
        "full_bleed_cinematic", "split_top_bottom", "three_stack_collage",
        "legend_elimination_grid", "news_quote_card", "maiden_over_counter",
        "pop_art_cutout", "abc_poll_card",
    }
    anim = str(raw.get("animation_style", "zoom_punch")).strip()
    if anim not in valid_anim:
        anim = "zoom_punch"
    vis = str(raw.get("visual_type", "photo_polaroid")).strip()
    if vis not in valid_vis:
        vis = "photo_polaroid"
    raw_spoken = str(raw.get("spoken_tts", "")).strip()
    raw_ost = str(raw.get("on_screen_text", "")).strip()
    narr = str(raw.get("narration", "")).strip() or raw_spoken or raw_ost or "Cricket ka sabse bada turning point!"
    ost = str(raw.get("on_screen_text", "")).strip() or "BIG CRICKET TWIST"
    raw_items = raw.get("visual_items", [])
    vis_items = [str(x).strip()[:44] for x in raw_items if str(x).strip()][:12] if isinstance(raw_items, list) else []
    try:
        grid_count = max(0, min(40, int(raw.get("grid_count", 0) or 0)))
    except (TypeError, ValueError):
        grid_count = 0
    rw = str(raw.get("round_winner", "")).strip().lower()
    if rw not in {"", "left", "right", "tie"}:
        rw = ""
    default_ch = 0 if idx == 0 else (2 if idx >= max(1, total_scenes - 2) else 1)
    try:
        ch_idx = int(raw.get("chapter_index", default_ch))
        if ch_idx not in (0, 1, 2):
            ch_idx = default_ch
    except (TypeError, ValueError):
        ch_idx = default_ch
    # Hinglish brand-safety sanitizer: fix LLM slang hallucinations (e.g. 'bawasir' -> 'bawaal')
    _slang_fixes = [
        (r"\bbawas+ir\b", "bawaal"),
        (r"\bबवासीर\b", "बवाल"),
        (r"\banusaasan\b", "anushasan"),
        (r"\bbanglalor[e]?\b", "Bengaluru"),
        (r"\bBANGLALORE\b", "BENGALURU"),
        (r"\bchud+ve\b", "14"),
        (r"\bchaud+ve\b", "14"),
        (r"\bbis\s+se\s+baa?is\b", "20 se 22"),
        (r"\bbees\s+se\s+baa?is\b", "20 se 22"),
        (r"\bLEGENDRY\b", "LEGENDARY"),
        (r"\bpadas\b", "pahaad"),
        (r"\bMASTERSOOT\b", "MASTERSTROKE"),
        (r"\bkharanaanak\b", "khatarnaak"),
        (r"\bparari\b", "paari"),
        (r"\bjinh\b", "jinhone"),
        (r"\bAbhishek usko\b", "Abhishek ko"),
        (r"\bhaaralmost\b", "haar almost"),
        (r"\bballsheli\b", "balls kheli"),
        (r"\bballsface\b", "balls face"),
        (r"\bballs(ka|ki|ke|mein|par|kheli)\b", r"balls \1"),
        (r"\bbolari\b", "bowling"),
        (r"\bjayshas+h?vi\b", "Yashasvi"),
        (r"\b(unhe|use|unko|usko)\s+likh\s+diya\s+tha\b", r"\1 write off kar diya tha"),
        (r"\b(Test|ODI|T20)\s+cricket\s+ne\s+(\d)", r"\1 cricket mein \2"),
        (r"\blaash\s+jaise\b", "behaal"),
        (r"\bCRAMPS\s+SE\s+LAASH\s+JAISE\s+HAALAT\b", "CRAMPS SE BEHAAL HAALAT"),
        (r"\bback\s+spam\b", "back spasms"),
        (r"\bASSHES\b", "ASHES"),
        (r"\bKNOTE\b", "KNOCK"),
        (r"\bknote\b", "knock"),
        (r"\bMASTERCIND\b", "MASTERMIND"),
        (r"\bmastercind\b", "mastermind"),
        (r"\bjhaa[dr]\s+liye\b", "le chuke"),
        (r"झाड़\s+लिए", "ले चुके"),
        (r"\btodgea\b", "todega"),
        (r"\bgagan[\s-]*chumbi\b", "shaandaar"),
        (r"गगन[\s-]*चुंबी", "शानदार"),
        (r"^\s*Bros[,!]?\s+", ""),
        (r"\basshes\b", "Ashes"),
        (r"\b1\s+RUN\s+PARTNERSHIP\b", "76-RUN STAND (LEACH 1*)"),
        (r"\bSTOKESIA\b", "STOKES 135*"),
        (r"\b359/9\s+TARGET\s+CHASED\b", "359 TARGET CHASED (362/9)"),
        (r"\bunhone(part|ball|match|apni|ek|sab)\b", r"unhone \1"),
        (r"विकल्प", "ऑप्शंस"),
        (r"शुद्ध\s+बल्लेबाज", "प्योर बैट्समैन"),
        (r"आधुनिक", "मॉडर्न"),
        (r"\bnirnay\b", "decision"),
        (r"निर्णय", "डिसीजन"),
        (r"\banubhavi\b", "experienced"),
        (r"अनुभवी", "एक्सपीरियंस्ड"),
        (r"\bvisphotak\b", "explosive"),
        (r"विस्फोटक", "एक्सप्लोसिव"),
        (r"\b(Par|Aur|Woh|Phir|Lekin|Jab|Tab)\s+[bcdfghjklmnpqrstvwxyz]\s+([a-z]{3,})\b", r"\1 \2"),
    ]
    for _pat, _rep in _slang_fixes:
        narr = re.sub(_pat, _rep, narr, flags=re.IGNORECASE)
        ost = re.sub(_pat, _rep, ost, flags=re.IGNORECASE)
    if raw.get("stat_badge") or raw.get("badge_tag"):
        raw = dict(raw)
        for _bk in ("stat_badge", "badge_tag"):
            if raw.get(_bk):
                _bv = re.sub(r"\bKNOTE\b", "KNOCK", str(raw[_bk]), flags=re.IGNORECASE)
                _bv = re.sub(r"\bMASTERCIND\b", "MASTERMIND", _bv, flags=re.IGNORECASE)
                raw[_bk] = _bv
    # Hard-ban 'COMMENT 1 YA 2' / '1 for YES ya 2 for NO' at code level using exact local vars
    ost = re.sub(r"COMMENT\s*1\s+FOR\s+([A-Z]{2,16})\s*(?:YA|OR)\s*2\s+FOR\s+([A-Z]{2,16})", r"\1 YA \2 — COMMENT KARO!", ost, flags=re.IGNORECASE)
    ost = re.sub(r"COMMENT\s*1\s*(?:YA|OR)\s*2", "APNA NAAM BATAO", ost, flags=re.IGNORECASE)
    ost = re.sub(r"PLAYING\s*XI\s*(?:YA|OR)\s*BENCH", "APNA PLAYER BATAO", ost, flags=re.IGNORECASE)
    narr = re.sub(r"comment\s+mein\s+playing\s*xi\s+(?:ya|or)\s+bench\s+likhiye", "comment mein apna player batao", narr, flags=re.IGNORECASE)
    if re.search(r"hint\s*1.{0,20}hint\s*2", narr, flags=re.IGNORECASE) and re.search(r"naam\s+batao", ost, flags=re.IGNORECASE):
        ost = "HINT 1, 2 YA 3?"
        narr = re.sub(r"comment\s+mein\s+naam\s+batao", "comment mein hint number batao", narr, flags=re.IGNORECASE)
    narr = re.sub(r"comment\s*1\s+for\s+([a-zA-Z]{2,16})\s*(?:ya|or)\s*2\s+for\s+([a-zA-Z]{2,16})", r"\1 ya \2, comment mein batao", narr, flags=re.IGNORECASE)
    narr = re.sub(r"(?:comment\s*)?1\s*(?:for\s*yes\s*)?(?:ya|or)\s*2(?:\s*for\s*no)?", "comment mein naam batao", narr, flags=re.IGNORECASE)
    clean_spoken = re.sub(
        r"(?:कमेंट|comment)\s*(?:1|वन)\s*(?:फॉर|for)\s*([^\s,।]+)\s*(?:या|ya|or)\s*(?:2|टू)\s*(?:फॉर|for)\s*([^\s,।!?]+)",
        r"\1 या \2, कमेंट में बताओ",
        str(raw.get("spoken_tts", "")).strip(),
        flags=re.IGNORECASE,
    )
    clean_spoken = re.sub(
        r"(?:कमेंट\s*|comment\s*)?(?:1|वन)\s*(?:फॉर\s*यस\s*|for\s*yes\s*)?(?:या|ya|or)\s*(?:2|टू)(?:\s*फॉर\s*नो|\s*for\s*no)?",
        "कमेंट में नाम बताओ",
        clean_spoken,
        flags=re.IGNORECASE,
    )
    clean_spoken = re.sub(r"स्टेट[\s-]*वाइज", "स्टैट-वाइज", clean_spoken)
    clean_spoken = re.sub(r"झाड़\s+लिए", "ले चुके", clean_spoken)
    clean_spoken = re.sub(r"गगन[\s-]*चुंबी", "शानदार", clean_spoken)
    clean_spoken = re.sub(r"\btactical\b", "टैक्टिकल", clean_spoken, flags=re.IGNORECASE)
    clean_spoken = re.sub(r"टिकल\s+ब्रेकडाउन", "टैक्टिकल ब्रेकडाउन", clean_spoken)
    for _dp, _dr in ((r"निर्णय", "डिसीजन"), (r"अनुभवी", "एक्सपीरियंस्ड"), (r"विस्फोटक", "एक्सप्लोसिव"), (r"विकल्प", "ऑप्शंस"), (r"शुद्ध\s+बल्लेबाज", "प्योर बैट्समैन"), (r"आधुनिक", "मॉडर्न")):
        clean_spoken = re.sub(_dp, _dr, clean_spoken)
    # Prevent nonsensical 'MATCHES VS RUNS' vs_split cards
    _metric_words = {"MATCHES", "RUNS", "WICKETS", "AVERAGE", "STRIKE RATE", "CENTURIES", "INNINGS", "FIFTY", "FIFTIES"}
    cmp_left = str(raw.get("compare_left", "")).strip().upper()[:24]
    cmp_right = str(raw.get("compare_right", "")).strip().upper()[:24]
    if vis == "vs_split" and (cmp_left in _metric_words or cmp_right in _metric_words):
        vis = "motion_graphic_studio"
    # Downgrade odometer_stat_tiles when it just prints 'HINT 3' or lacks a real cricket stat
    if vis == "odometer_stat_tiles":
        _odo_blob = f"{raw.get('compare_left_val', '')} {raw.get('stat_badge', '')}".upper()
        if "HINT" in _odo_blob or "CLUE" in _odo_blob or not re.search(r"\d", _odo_blob):
            vis = "photo_polaroid"
    # Clean dummy placeholders on podium_cutout_bars (never invent '3. NEW ZEALAND LEGEND'!)
    if vis == "podium_cutout_bars":
        _DUMMY_PODIUM_RE = re.compile(r"\b(NEW ZEALAND LEGEND|INDIA LEGEND|CRICKET LEGEND|WORLD LEGEND|OTHER LEGEND|PLAYER\s*3|NO\.?\s*3)\b", re.IGNORECASE)
        vis_items = [_it for _it in vis_items if not _DUMMY_PODIUM_RE.search(_it)]
        if len(vis_items) < 2:
            vis = "full_bleed_cinematic"
    # Downgrade half-empty or placeholder playing_xi_grid scenes
    if vis == "playing_xi_grid":
        _valid_xi = [x for x in vis_items if x and not re.search(r"\b(TBD|PLAYER\s*[A-Z0-9]|OPTION|SLOT)\b", x, re.IGNORECASE)]
        if len(_valid_xi) < 8:
            vis = "editorial_letterbox"
    for _pat, _rep in _slang_fixes:
        clean_spoken = re.sub(_pat, _rep, clean_spoken, flags=re.IGNORECASE)
    # v2.0 Viral Caption & TTS Hygiene: strip stray underscores (crore_pati -> crorepati), Devanagari leaks, typos, & spoken COMMENT: prefixes
    narr = re.sub(r"([A-Za-z])_([A-Za-z])", r"\1\2", narr)
    narr = re.sub(r"\bHYPEREXTENTION\b", "HYPEREXTENSION", narr, flags=re.IGNORECASE)
    ost = re.sub(r"\bHYPEREXTENTION\b", "HYPEREXTENSION", ost, flags=re.IGNORECASE)
    ost = re.sub(r"([A-Za-z])_([A-Za-z])", r"\1\2", ost)
    for _dev, _rom in [("तीनों", "teeno"), ("दोनों", "dono"), ("मैदान", "maidan"), ("खिलाड़ी", "khiladi"), ("विकेट", "wicket")]:
        narr = narr.replace(_dev, _rom)
    narr = re.sub(r"[\u0900-\u097F]+", "", narr)
    narr = re.sub(r"\s*COMMENT\s*:\s*[^?!.]*[?!.]?$", "", narr, flags=re.IGNORECASE).strip()
    clean_spoken = re.sub(r"\s*COMMENT\s*:\s*[^?!।.]*[?!।.]?$", "", clean_spoken, flags=re.IGNORECASE).strip()
    narr = re.sub(r"\s{2,}", " ", narr).strip()
    return ReelScene(
        scene_number=int(raw.get("scene_number", idx + 1) or (idx + 1)),
        narration=narr[:315],
        spoken_tts=clean_spoken[:360],
        on_screen_text=ost[:70],
        animation_style=anim,  # type: ignore
        visual_type=vis,  # type: ignore
        stat_badge=str(raw.get("stat_badge", "")).strip()[:28],
        player_name_tag=str(raw.get("player_name_tag", "")).strip().upper()[:28],
        badge_tag=str(raw.get("badge_tag", "")).strip().upper()[:22],
        compare_left=str(raw.get("compare_left", "")).strip().upper()[:24],
        compare_right=str(raw.get("compare_right", "")).strip().upper()[:24],
        compare_left_val=str(raw.get("compare_left_val", "")).strip()[:16],
        compare_right_val=str(raw.get("compare_right_val", "")).strip()[:16],
        player_query=str(raw.get("player_query", "")).strip()[:90],
        jersey_context=str(raw.get("jersey_context", "")).strip()[:60],
        visual_items=vis_items,
        stamp_text=str(raw.get("stamp_text", "")).strip().upper()[:24],
        grid_count=grid_count,
        threshold_label=str(raw.get("threshold_label", "")).strip().upper()[:32],
        round_label=str(raw.get("round_label", "")).strip().upper()[:32],
        round_winner=rw,  # type: ignore
        reveal_locked=bool(raw.get("reveal_locked", False)),
        chapter_index=ch_idx,
        bw_setback=bool(raw.get("bw_setback", False)),
        visual_sub_cuts=([x for x in (raw.get('visual_sub_cuts') or []) if isinstance(x, dict)][:6] if isinstance(raw.get('visual_sub_cuts'), list) else []),
        sfx_cue=str(raw.get('sfx_cue', '')).strip().lower()[:24],
        quote_speaker=str(raw.get('quote_speaker', '')).strip()[:40],
        quote_source=str(raw.get('quote_source', '')).strip()[:36],
        quote_highlight=str(raw.get('quote_highlight', '')).strip()[:80],
        mid_follow_cta=str(raw.get('mid_follow_cta', '')).strip().upper()[:44],
        custom_motion=(raw.get('custom_motion') if isinstance(raw.get('custom_motion'), dict) else {}),
    )




def _split_text_clause_balanced(text: str) -> tuple[str, str]:
    """Splits a long narration/TTS string ONLY at a natural sentence or clause boundary so each half
    is a smooth 3-5s complete thought (~8-15 words) and Gemini TTS NEVER breaks mid-phrase."""
    t = re.sub(r"\s+", " ", (text or "").strip())
    words = t.split()
    if len(words) < 18:
        return t, ""
    mid = len(words) // 2
    min_half = 8  # ~3.5s minimum so voiceover NEVER breaks mid-phrase
    _NO_START_WORDS = {
        "ne", "ke", "ki", "ka", "ko", "mein", "me", "se", "par", "pe", "tak", "bhi", "hi", "tha", "thi", "the",
        "hai", "hain", "hua", "hui", "hue", "raha", "rahi", "rahe", "diya", "di", "kiya", "kar", "ke", "liye",
        "ने", "के", "की", "का", "को", "में", "से", "पर", "पे", "तक", "भी", "ही", "था", "थी", "थे", "है", "हैं",
    }
    best_idx = None
    best_dist = 999
    # 1. Strongest: complete sentence boundary (. ! ? । ...)
    for i in range(min_half - 1, len(words) - min_half):
        if words[i].endswith((".", "!", "?", "।", "...")):
            dist = abs((i + 1) - mid)
            if dist < best_dist:
                best_dist = dist
                best_idx = i + 1
    # 2. Next best: comma / em-dash / natural clause connector (NEVER mid-phrase before a postposition!)
    if best_idx is None:
        _conns = {"lekin", "kyunki", "jahan", "jinhone", "phir", "fir", "लेकिन", "क्योंकि", "जिन्होंने", "फिर"}
        for i in range(min_half - 1, len(words) - min_half):
            w = words[i]
            nxt = words[i + 1].lower().strip(",.?!।")
            if w.endswith((",", "—")) and nxt not in _NO_START_WORDS:
                dist = abs((i + 1) - mid)
                if dist < best_dist:
                    best_dist = dist
                    best_idx = i + 1
            elif w.lower().strip(",.?!।") in _conns and words[i - 1].lower().strip(",.?!।") not in _NO_START_WORDS:
                dist = abs(i - mid)
                if dist < best_dist:
                    best_dist = dist
                    best_idx = i
    # If NO clean sentence/clause boundary exists, DO NOT chop the sentence awkwardly!
    if best_idx is None or best_idx < min_half or (len(words) - best_idx) < min_half:
        return t, ""
    left = " ".join(words[:best_idx]).strip(" ,—-")
    right = " ".join(words[best_idx:]).strip(" ,—-")
    if len(left.split()) < min_half or len(right.split()) < min_half:
        return t, ""
    return left, right


def _enforce_fast_cut_scene_pacing(
    scenes: List[ReelScene],
    topic: str,
    min_scenes: int = 8,
    max_scenes: int = 20,
    max_words_per_scene: int = 13,
) -> List[ReelScene]:
    """Guarantees fast-cut 2-4s scene pacing (min 8 scenes, up to 20 for ~60s Reels) by splitting
    any slow 14+ word monologue scene into 2 snappy visual beats with alternating visual types."""
    if not scenes:
        return scenes
    _PHOTO_CYCLE = ["full_bleed_cinematic", "photo_frame", "editorial_letterbox", "photo_polaroid"]
    _MOTION_CYCLE = ["motion_graphic_studio", "scoreboard", "odometer_stat_tiles"]
    work = list(scenes)

    # Pass 1: split any overly long scene (> max_words_per_scene, i.e., > ~4.5s) up to max_scenes
    # Pass 2: if still < min_scenes, split the longest remaining scenes (>= 12 words) until >= min_scenes
    for pass_num in (1, 2):
        unsplitable: set[int] = set()
        changed = True
        while changed and len(work) < max_scenes:
            changed = False
            threshold = max_words_per_scene if pass_num == 1 else 12
            if pass_num == 2 and len(work) >= min_scenes:
                break
            # Pick longest eligible scene not yet marked unsplitable
            best_i = -1
            best_wc = 0
            for i, sc in enumerate(work):
                if i in unsplitable:
                    continue
                wc = len((sc.narration or "").split())
                if wc > threshold and wc > best_wc:
                    if sc.visual_type in ("poll_end", "comment_bubble_poll", "news_quote_card", "legend_elimination_grid") or "hint 1, 2 ya 3" in (sc.on_screen_text or "").lower():
                        continue
                    best_wc = wc
                    best_i = i
            if best_i < 0:
                break
            sc = work[best_i]
            n1, n2 = _split_text_clause_balanced(sc.narration)
            if not n2:
                unsplitable.add(best_i)
                changed = True
                continue
            t1, t2 = _split_text_clause_balanced(sc.spoken_tts or sc.narration)
            if not t2:
                t1, t2 = n1, n2

            # Pick complementary visual type for second half so every 2-4s cut feels visually fresh
            v1 = sc.visual_type
            is_v1_photo = v1 in ("photo_frame", "photo_polaroid", "stamp_polaroid", "editorial_letterbox", "photo_cutout", "dramatic_cutout")
            v2 = _PHOTO_CYCLE[best_i % len(_PHOTO_CYCLE)] if not is_v1_photo else _MOTION_CYCLE[best_i % len(_MOTION_CYCLE)]
            # Keep photo-forward on dramatic action moments (run-out, catch, six, wicket, celebration)
            _n2_low = n2.lower()
            if any(k in _n2_low for k in ("run out", "run-out", "runout", "catch", "drs", "lbw", "bowled", "boundary", "six", "chashma", "glasses", "celebrat", "wicket", "jeeta", "jeet")):
                v2 = _PHOTO_CYCLE[(best_i + 1) % len(_PHOTO_CYCLE)]

            # Craft crisp 3-5 word on_screen_text for second half if possible
            h2 = sc.on_screen_text
            if "run out" in _n2_low or "run-out" in _n2_low or "runout" in _n2_low:
                h2 = "RUN-OUT CHANCE MISSED!"
            elif "drs" in _n2_low or "lbw" in _n2_low:
                h2 = "DRS GAWAAYA AUSTRALIA NE!"
            elif "catch" in _n2_low or "drop" in _n2_low:
                h2 = "CRUCIAL CATCH DROPPED!"
            elif "chashma" in _n2_low or "glasses" in _n2_low:
                h2 = "ICONIC CHASHMA MOMENT!"
            elif "boundary" in _n2_low or "amar" in _n2_low or "itihas" in _n2_low or "winning" in _n2_low:
                h2 = "HISTORY CREATED!"
            elif h2 == sc.on_screen_text:
                _STOP_H2 = {"PHIR", "FIR", "AUR", "PAR", "NE", "KO", "KE", "KI", "KA", "SE", "MEIN", "BHI", "THE", "THA", "THI", "AND", "BUT", "WITH"}
                _raw_h2 = [w.strip(",.?!-").upper() for w in n2.split() if len(w.strip(",.?!-")) >= 3]
                while _raw_h2 and _raw_h2[0] in _STOP_H2:
                    _raw_h2.pop(0)
                _cand_h2 = _raw_h2[:3]
                while _cand_h2 and _cand_h2[-1] in _STOP_H2:
                    _cand_h2.pop()
                if sc.stat_badge and len(sc.stat_badge) >= 4 and sc.stat_badge.upper() != sc.on_screen_text.upper():
                    h2 = sc.stat_badge.upper()[:40]
                elif len(_cand_h2) >= 2:
                    h2 = " ".join(_cand_h2)[:40]
                else:
                    h2 = "THE TURNING POINT!"

            # Craft moment-specific player_query for second half when action cue appears
            q2 = sc.player_query
            if "run out" in _n2_low or "run-out" in _n2_low or "runout" in _n2_low:
                q2 = f"{sc.player_name_tag or topic[:35]} missed run out {topic[:40]}".strip()
            elif "drs" in _n2_low or "lbw" in _n2_low:
                q2 = f"{sc.player_name_tag or topic[:35]} LBW DRS appeal {topic[:40]}".strip()
            elif "chashma" in _n2_low or "glasses" in _n2_low:
                q2 = f"{sc.player_name_tag or topic[:35]} wiping glasses batting {topic[:40]}".strip()
            elif "boundary" in _n2_low or "winning" in _n2_low or "amar" in _n2_low:
                q2 = f"{sc.player_name_tag or topic[:35]} winning celebration {topic[:40]}".strip()

            sc1 = sc.model_copy(update={"narration": n1, "spoken_tts": t1})
            sc2 = sc.model_copy(update={
                "narration": n2,
                "spoken_tts": t2,
                "on_screen_text": h2[:70],
                "visual_type": v2,
                "player_query": q2,
                "animation_style": "slide_left" if sc.animation_style == "zoom_punch" else "zoom_punch",
            })
            work[best_i:best_i + 1] = [sc1, sc2]
            changed = True

    # Renumber sequentially 1..N
    renumbered = [s.model_copy(update={"scene_number": idx + 1}) for idx, s in enumerate(work[:max_scenes])]
    return renumbered


def _ensure_min_scenes(
    scenes: List[ReelScene],
    topic: str,
    poll_cta: str,
    seo_keywords: List[str],
) -> List[ReelScene]:
    """Guarantees at least 4 well-formed scenes so Pydantic validation never crashes if the LLM returns 3."""
    result = list(scenes)[:22]
    primary_kw = (seo_keywords[0] if seo_keywords else "CRICKET").strip()
    if not result:
        result.append(
            ReelScene(
                scene_number=1,
                narration=f"Toh bhai, {topic} ke peeche ka asli number sunke aap chaunk jaoge!",
                spoken_tts=f"तो भाई, {topic} के पीछे का असली नंबर सुनके आप चौंक जाओगे!",
                on_screen_text="ASLI CRICKET TWIST",
                visual_type="scoreboard",
                player_name_tag=primary_kw.upper()[:28],
                player_query=f"{primary_kw} cricket jersey",
                chapter_index=0,
            )
        )
    while len(result) < 4:
        next_num = len(result) + 1
        last = result[-1]
        if next_num < 4:
            result.append(
                ReelScene(
                    scene_number=next_num,
                    narration="Aur sabse bada difference sirf hype mein nahi, asli pressure numbers aur consistency mein dikhta hai.",
                    spoken_tts="और सबसे बड़ा डिफरेंस सिर्फ हाइप में नहीं... असली प्रेशर नंबर्स और कंसिस्टेंसी में दिखता है।",
                    on_screen_text="PRESSURE NUMBERS MATTER",
                    visual_type="scoreboard",
                    stat_badge=last.stat_badge or "KEY STAT",
                    player_name_tag=last.player_name_tag or primary_kw.upper()[:28],
                    player_query=last.player_query or f"{primary_kw} cricket jersey",
                    chapter_index=1,
                )
            )
        else:
            cta_clean = poll_cta or "COMMENT MEIN BATAO!"
            result.append(
                ReelScene(
                    scene_number=next_num,
                    narration=f"Dono sides ke apne strong points hain — agar aap captain hote toh kisko choose karte? Comment mein likho aur follow karo @zeronoisecricket!",
                    spoken_tts="दोनों साइड्स के अपने स्ट्रॉन्ग पॉइंट्स हैं... अगर आप कैप्टन होते तो किसको चूज़ करते? कमेंट में लिखो और फॉलो करो ज़ीरो नॉइज़ क्रिकेट!",
                    on_screen_text=cta_clean[:40],
                    visual_type="comment_bubble_poll",
                    player_name_tag=last.player_name_tag or primary_kw.upper()[:28],
                    compare_left=last.compare_left,
                    compare_right=last.compare_right,
                    player_query=last.player_query or f"{primary_kw} cricket jersey",
                    chapter_index=2,
                )
            )
    for i, sc in enumerate(result, start=1):
        sc.scene_number = i
    return result



def _classify_and_verify_topic_freshness(topic: str, summary: str, mode: str, fact_dossier: str = "") -> Tuple[bool, str]:
    """
    Classifies a candidate topic as `evergreen` or `news_event`.
    If it is `news_event`, verifies the exact event date via LLM/today's UTC+IST date.
    Rejects ANY news/event topic that is more than 2 days (48 hours) old (e.g., an auction from Dec 16 on Dec 25).
    """
    from datetime import datetime, timedelta, timezone, timedelta
    ist_now = datetime.now(timezone.utc) + timedelta(hours=5, minutes=30)
    today_str = ist_now.strftime("%Y-%m-%d (%A)")

    _newsy_blob = f"{topic} {summary}".lower()
    _looks_like_squad_or_series_news = any(
        k in _newsy_blob
        for k in ("squad", "kiska patta", "playing xi", "announce", "upcoming", "squad alert", "series preview", "bench strength")
    )
    if mode == "evergreen_history" and not _looks_like_squad_or_series_news:
        import random as _rand
        _evergreen_angles = [
            "upcoming milestone / world record about to be broken",
            "untold rising journey of any world cricketer (India, AUS, ENG, SA, PAK, NZ, WI, SL, AFG, or IPL) from struggle to stardom",
            "iconic player comeback after injury or being dropped",
            "unforgettable international debut story",
            "hidden cricket rule or tactical mystery explained",
            "classic match over-by-over turning point from cricket history",
        ]
        _angle = (
            "upcoming future milestone, record chase, or major series storyline ahead"
            if locals().get("chosen_pillar") == "upcoming_milestone"
            else _rand.choice(_evergreen_angles)
        )
        print(f"[REEL] Evergreen angle focus: {_angle}", flush=True)
        return True, f"evergreen (history mode)"

    prompt = (
        f"TODAY'S EXACT DATE (IST): {today_str}\n"
        f"CANDIDATE TOPIC: {topic}\n"
        f"SCRIPT SUMMARY: {summary[:450]}\n"
        f"LIVE VERIFIED CRICKET NEWS & DATA DOSSIER:\n{(fact_dossier or 'No live dossier')[:1200]}\n\n"
        "STRICT TODAY-RELEVANCE & FACT AUDIT (return JSON only):\n"
        "1) Cross-check the candidate topic against TODAY'S DATE and the LIVE DOSSIER above.\n"
        "2) `category`: 'evergreen' (timeless history/records/quiz) OR 'news_event' (match, tournament, captaincy debate, auction, squad, quote).\n"
        "3) `event_date`: exact YYYY-MM-DD of when the core event happened/happens ('' if timeless).\n"
        "4) `days_old`: integer days before TODAY (0=today, 1=yesterday, 2=2 days ago, negative=upcoming future match/tournament within 30 days, 99=stale/old tournament or months-old debate with no news today).\n"
        "5) `is_relevant_today`: true ONLY if (a) event happened within last 2 days (0<=days_old<=2) and appears in current cricket news, OR (b) it is an upcoming match/tournament within the next 30 days. Set false for old tournaments (e.g., a World Cup from months ago) or stale captaincy debates with zero news today!\n"
        "6) `reason`: short 1-line explanation.\n"
        'Return ONLY JSON: {"category":"...","event_date":"YYYY-MM-DD","days_old":0,"is_relevant_today":true,"reason":"..."}'
    )
    try:
        obj = _as_dict(call_json(prompt, role="editorial"))
        cat = str(obj.get("category", "news_event")).lower()
        days_old = int(obj.get("days_old", 99))
        ev_date = str(obj.get("event_date", ""))
        rel_today = bool(obj.get("is_relevant_today", False))
        reason = str(obj.get("reason", ""))
        if cat == "evergreen" and rel_today:
            return True, f"evergreen ({reason})"
        if not rel_today or days_old > 2:
            return False, f"STALE / NOT RELEVANT TODAY ({ev_date or 'old event'}, {days_old}d old: {reason})"
        return True, f"verified relevant today ({ev_date or today_str}, {days_old}d old: {reason})"
    except Exception as exc:
        print(f"[REEL] Date-relevance gate error ({type(exc).__name__}: {exc}) — pivoting to evergreen for safety.", flush=True)
        return False, f"gate_error_safe_pivot ({type(exc).__name__})"



def _generate_dynamic_template_blueprint(
    topic: str,
    mode: str,
    archetype: str,
    theme_accent: str,
    motion_seed: int,
) -> Dict[str, Any]:
    """v2.0 Dynamic Template Creation System:
    Synthesizes a fresh, non-repeating visual template blueprint per Reel so consecutive videos
    never share the same palette, background pattern, card geometry, or motion choreography."""
    import random as _rt

    PALETTE_WORLDS = [
        {"id": "team_light_flip", "bg_primary": "#F8FAFC", "bg_alt": "#0B2559", "surface": "#FFFFFF", "text_primary": "#0F172A", "accent": "#DC2626", "light_beats": True},
        {"id": "royal_stadium_blue", "bg_primary": "#0A1E5E", "bg_alt": "#071440", "surface": "#102A7A", "text_primary": "#FFFFFF", "accent": "#FACC15", "light_beats": False},
        {"id": "editorial_noir_gold", "bg_primary": "#050608", "bg_alt": "#111318", "surface": "#0F172A", "text_primary": "#FFFFFF", "accent": "#EAB308", "light_beats": False},
        {"id": "cricket_turf_emerald", "bg_primary": "#04261C", "bg_alt": "#063729", "surface": "#0B3D2E", "text_primary": "#FFFFFF", "accent": "#4ADE80", "light_beats": False},
        {"id": "sunset_ipl_crimson", "bg_primary": "#1C0812", "bg_alt": "#2B0C1B", "surface": "#361124", "text_primary": "#FFFFFF", "accent": "#FB923C", "light_beats": False},
        {"id": "newspaper_cream_ink", "bg_primary": "#F4EFE6", "bg_alt": "#171717", "surface": "#FFFFFF", "text_primary": "#111111", "accent": "#B91C1C", "light_beats": True},
        {"id": "cyber_broadcast_cyan", "bg_primary": "#07111F", "bg_alt": "#0D1B2E", "surface": "#11243D", "text_primary": "#FFFFFF", "accent": "#38BDF8", "light_beats": False},
        {"id": "vintage_sepia_archive", "bg_primary": "#1C1610", "bg_alt": "#292017", "surface": "#2E241A", "text_primary": "#FEF3C7", "accent": "#F59E0B", "light_beats": False},
    ]
    PATTERNS = ["diagonal_stripes", "stadium_skyline", "halftone_dots", "speed_lines", "pitch_contours", "spotlight_cones", "corkboard_grid", "clean_minimal"]
    CARD_STYLES = ["sharp_editorial", "glass_neon", "polaroid_tape", "pill_broadcast", "brutalist_shadow"]
    CHOREOGRAPHIES = ["kinetic_slam", "smooth_slide", "elastic_pop", "flip_reveal", "zoom_drift"]

    recent_bp = read_json("used_template_blueprints.json", [])
    if not isinstance(recent_bp, list):
        recent_bp = []
    recent_pals = {str(x.get("palette_id", "")) for x in recent_bp[-3:] if isinstance(x, dict)}
    recent_pats = {str(x.get("pattern", "")) for x in recent_bp[-3:] if isinstance(x, dict)}

    avail_pals = [p for p in PALETTE_WORLDS if p["id"] not in recent_pals] or PALETTE_WORLDS
    avail_pats = [pt for pt in PATTERNS if pt not in recent_pats] or PATTERNS

    rng = _rt.Random(motion_seed)
    pal = rng.choice(avail_pals)
    pat = rng.choice(avail_pats)
    card_style = rng.choice(CARD_STYLES)
    choreo = rng.choice(CHOREOGRAPHIES)

    blueprint = {
        "palette_id": pal["id"],
        "bg_primary": pal["bg_primary"],
        "bg_alt": pal["bg_alt"],
        "surface": pal["surface"],
        "text_primary": pal["text_primary"],
        "accent": pal["accent"] or theme_accent or "#F5B800",
        "light_beats": bool(pal["light_beats"]),
        "pattern": pat,
        "card_style": card_style,
        "choreography": choreo,
        "seed": motion_seed,
    }
    recent_bp.append({"palette_id": pal["id"], "pattern": pat, "card_style": card_style})
    write_json("used_template_blueprints.json", recent_bp[-12:])
    print(f"[REEL] Dynamic Template created: palette={pal['id']}, pattern={pat}, card={card_style}, motion={choreo}", flush=True)
    return blueprint


def _verify_script_factual_context(
    topic: str,
    full_narration: str,
    fact_dossier: str,
    scenes: Optional[List[dict]] = None,
) -> tuple[bool, str, List[dict]]:
    """Universal Deep Fact-Check, Timeline & Auto-Repair Gate (runs on ALL modes).
    Cross-checks EVERY claim — dates/years/time, stats, superlatives (fastest/only/first),
    batting positions, match scorecards, venues, opponents, captains, and live news —
    against TODAY'S IST timestamp + LIVE FACT DOSSIER + verified cricket history.
    Returns (context_valid, reason, scene_patches) so minor factual slips (e.g. #4 vs #5,
    fastest vs 2nd-fastest) are auto-corrected in place before TTS runs!"""
    today_str = _today_ist_str()
    scene_dump = ""
    if scenes:
        compact = [
            {
                "scene_number": s.get("scene_number", idx + 1),
                "on_screen_text": s.get("on_screen_text", ""),
                "stat_badge": s.get("stat_badge", ""),
                "narration": s.get("narration", ""),
                "spoken_tts": s.get("spoken_tts", ""),
            }
            for idx, s in enumerate(scenes)
            if isinstance(s, dict)
        ]
        scene_dump = json.dumps(compact, ensure_ascii=False)[:4200]
    prompt = (
        f"TODAY'S EXACT DATE & TIME (IST): {today_str}\n"
        f"LIVE VERIFIED REALITY & FACT DOSSIER:\n{(fact_dossier or '')[:3200]}\n\n"
        f"CANDIDATE REEL TOPIC: {topic}\n"
        f"CANDIDATE NARRATION: {full_narration[:1800]}\n"
        + (f"SCENES JSON:\n{scene_dump}\n\n" if scene_dump else "\n")
        + "STRICT FULL FACT-CHECK & AUTO-REPAIR AUDIT (return JSON only):\n"
        "1. PREMISE & TIMELINE CHECK — Set `context_valid=false` ONLY if the ENTIRE premise is broken/outdated:\n"
        "   - Asks 'who will become captain?' for a role already filled per LIVE REALITY, OR assigns the WRONG captain to a format (verify Test/ODI/T20I captains strictly against LIVE REALITY — never invent a wrong captain!).\n"
        "   - Frames ANY finished tournament OR recently-ended bilateral series (even one that ended 1-14 days ago!) as 'upcoming', 'next', or writes a pre-series 'squad selection / Playing XI / kiska patta katega' preview for a series that has ALREADY started or finished, OR whose squad was announced more than 3 days before TODAY'S DATE (e.g., a Dec 4 squad announcement on Dec 30 is 26 days stale -> MUST set context_valid=false!).\n"
        "   - Treats a retired player as currently competing for that format, OR invents a completely fake match/news event.\n"
        "   - Mislabeled old IPL auction deals or old controversies as 'IPL 2027 AUCTION' or 'breaking today' (e.g., Vaibhav Sooryavanshi's ₹1.10 Cr Rajasthan Royals deal happened at the IPL 2025 Mega Auction in Nov 2024 when he was 13 — NEVER label a 2024/2025 auction deal as 'IPL 2027 AUCTION ROOM' or 'current auction'!).\n"
        "   - Frames an unconfirmed future tournament final (like WTC 2027 Final) as an already-decided 2-player showdown instead of a sensible qualification-race, Playing XI (whom to pick/bench & why), or tactical team breakdown, OR makes illogical `why/how/what/when` claims with zero data/fact/news/stats proof and no clear conclusion.\n"
        "2. CLAIM-BY-CLAIM FACT CHECK (stats, dates, years, venues, opponents, batting order, superlatives, news):\n"
        "   - Verify EVERY stat, run/ball/wicket figure, batting position (e.g. Dhoni batted #5 in 2011 WC Final, Kohli was #4),\n"
        "     venue/stadium, opponent, date/year, bowling/batting matchup physics (e.g., off-spinners like Muttiah Muralitharan are deadly against LEFT-handers like Yuvraj Singh & Gambhir — NEVER say Murali was deadly against right-handers! That is why right-handed MS Dhoni promoted himself ahead of left-handed Yuvraj in 2011 WC Final!), exact tournament match facts (e.g., Lakshmipathy Balaji took the FIRST hat-trick in IPL history on May 10 2008 for CSK vs KXIP — NOT in 'IPL ke pehle match'!), format-specific career totals (NEVER mix ODI runs with Test runs! e.g. Virat Kohli finished his Test career with 9,230 Test runs & 30 Test centuries, NOT 13,000+ Test runs — 14,000+ is his ODI total! Sachin Tendulkar has 15,921 Test runs, 51 Test tons, and 29 away Test tons vs Kohli's 16 away Test tons — NEVER crown a Round Winner without verifying the real format-specific numbers!), exact chronological debut order & match captain (e.g., T. Natarajan debuted ODI first on Dec 2 2020, then T20I on Dec 4 2020, then Gabba Test on Jan 15 2021 under captain Ajinkya Rahane — NOT Virat Kohli, who was on paternity leave!), partnership arithmetic (e.g., if chasing 292 from 91/7, Maxwell+Cummins partnership was 202*, NEVER 291*!), exact record balls (e.g., Virender Sehwag's fastest Test 300 vs SA at Chepauk 2008 was 278 balls, NEVER 236 balls!), on-screen vs narration number parity (narration and stat_badge/odometer MUST never show two different numbers!), exact year gaps of off-field events (e.g., Maxwell's mental health break was Oct 2019, 4 years before Nov 2023 WC — NEVER 'kuch mahine pehle'!), and superlatives ('fastest'/'only'/'first' — e.g. Nathan Astle holds fastest Test 200 in 153 balls; Ben Stokes 258 in 163 balls is 2nd-fastest; Sandeep Lamichhane holds fastest 100 ODI wickets in 42 matches, NOT Rashid Khan's 44 matches!), rival nationalities (e.g. Corey Anderson is from New Zealand, NEVER call him South African or 'apne hi desh ke player' when talking about AB de Villiers!), NEVER exaggerate stats into fake zeroes (e.g. at SCG 2021, Ashwin 39* & Vihari 23* scored 62 runs in 259 balls / 42.4 overs — NEVER say '0 runs in 42 overs'!), exact dismissal modes (e.g. Rohit Sharma's 2009 IPL hat-trick bowled Abhishek Nayar & Harbhajan Singh and had JP Duminy caught behind — never guess 'caught out' if bowled!), OVERALL T20 vs Franchise-only T20 labeling (NEVER label combined T20I + league career totals like Rashid Khan's 700+ T20 wickets as 'T20 franchise cricket' — call it 'overall T20 cricket'!), and headline-to-narration stat parity (if `on_screen_text` or `stat_badge` displays a milestone like '100 ODI WICKETS', THAT exact scene's narration MUST actually speak that stat!).\n"
        "   - If the premise is valid (`context_valid=true`) but ANY scene has a factual slip, wrong superlative, wrong venue/year/batting order, or wrong stat, return exact corrected fields in `scene_patches` (matching `scene_number`) so we auto-fix it cleanly!\n"
        'Return ONLY JSON: {"context_valid": true|false, "reason": "short 12-word summary", "scene_patches": [{"scene_number": 2, "on_screen_text": "...", "stat_badge": "...", "narration": "...", "spoken_tts": "..."}]}'
    )
    try:
        obj = call_json(prompt, role="auditor")
        if isinstance(obj, list) and obj and isinstance(obj[0], dict):
            obj = obj[0]
        if isinstance(obj, dict) and "context_valid" in obj:
            patches = obj.get("scene_patches") if isinstance(obj.get("scene_patches"), list) else []
            clean_patches = [p for p in patches if isinstance(p, dict) and p.get("scene_number")]
            return bool(obj["context_valid"]), str(obj.get("reason", "")), clean_patches
    except Exception:
        pass
    return True, "audit_skipped", []


def produce_reel_script_package(
    mode: Literal["live_explainer", "evergreen_history"],
    live_items: List[RawFeedItem],
    trends: TrendBrief,
    qa_feedback: str = "",
) -> ReelScriptPackage:
    # 1. Auto-sync learned Instagram Reels insights (cached 12h)
    try:
        insights_playbook = refresh_reel_insights_playbook(force=False, notify=False)
    except Exception:
        insights_playbook = read_json("reels_insights_playbook.json", {})
    insights_ctx = _format_insights_context(insights_playbook)

    # 2. Auto-sync Competitor Outlier Scout (cached 12h)
    try:
        scout_competitor_outliers(force=False, notify=False)
    except Exception:
        pass
    competitor_ctx = get_competitor_outlier_context()

    # Smart Randomized Content-Mix Roll (replaces fixed slot lock!)
    # Picks dynamically between: Fresh <=48h News, Upcoming Milestones/Records, and Evergreen Past Stories
    chosen_pillar = "evergreen_story"
    if mode == "live_explainer":
        import random as _rand
        roll = _rand.random()
        if roll < 0.15:
            chosen_pillar = "fresh_news"
        elif roll < 0.55:
            chosen_pillar = "upcoming_milestone"
            mode = "evergreen_history"
        else:
            chosen_pillar = "evergreen_story"
            mode = "evergreen_history"
        print(f"[REEL] Smart Mix Roll ({roll:.2f}) -> pillar={chosen_pillar} (mode={mode})", flush=True)

    # 3. Live scout of what cricket fans are debating right now
    viral_buzz = _scout_viral_creator_buzz(max_items=12)

    import random as _r_ang
    _future_angles = [
        "best Playing XI from the squad for an upcoming tournament or series (highlight tough bench calls)",
        "upcoming future milestone or world record about to be broken",
        "key tactical player-vs-player matchup heading into the next verified upcoming international series or ICC tournament (any major cricketing nations, strictly matching current captains & active squads)",
    ]
    _past_angles = [
        "untold rising journey of any world cricketer (India, AUS, ENG, SA, PAK, NZ, WI, SL, AFG, or IPL) from struggle to stardom",
        "iconic world cricketer comeback after injury, setback, or being dropped (any cricket nation)",
        "unforgettable international debut story from any cricket nation",
        "hidden cricket rule or tactical mystery explained",
        "classic match over-by-over turning point from cricket history",
        "3-hint faceless guess-the-player cricket quiz (3 pts / 2 pts / 1 pt escalating stat clues — any global cricket star or legend)",
        "#4 to #1 ranked countdown of underrated world cricket & IPL stories (net bowlers turned stars, wild bargains, comebacks from any nation)",
    ]
    _focus_angle = _r_ang.choice(_future_angles) if chosen_pillar == "upcoming_milestone" else _r_ang.choice(_past_angles)
    if mode == "evergreen_history":
        print(f"[REEL] Selected angle: {_focus_angle}", flush=True)
        topic_brief, picked_kws, picked_poll, comp_insp = _pick_evergreen_topic(insights_ctx, viral_buzz, competitor_ctx, focus_angle=_focus_angle)
    else:
        topic_brief, picked_kws, picked_poll, comp_insp = _pick_upcoming_topic(live_items, trends, insights_ctx, viral_buzz, competitor_ctx)

    fact_dossier = _fetch_live_topic_fact_dossier(topic_brief, picked_kws)
    scripts = _draft_three_scripts(
        mode, topic_brief, picked_kws, picked_poll, insights_ctx, trends,
        fact_dossier=fact_dossier, qa_feedback=qa_feedback, competitor_ctx=competitor_ctx,
    )
    win_idx, win_score = _audit_three_scripts(scripts, insights_ctx, fact_dossier=fact_dossier)
    chosen = scripts[win_idx]
    if len(chosen.get('scenes') or []) < 4:
        for cand in scripts:
            if len(cand.get('scenes') or []) >= 4:
                chosen = cand
                break

    if mode == "live_explainer":
        ok_fresh, fresh_note = _classify_and_verify_topic_freshness(
            str(chosen.get("topic", topic_brief)),
            " ".join(str(s.get("narration", "")) for s in (chosen.get("scenes") or []) if isinstance(s, dict)),
            mode,
            fact_dossier=fact_dossier,
        )
        print(f"[REEL] Date-freshness gate: {fresh_note}", flush=True)
        if not ok_fresh:
            import random as _r_piv
            piv_pillar = _r_piv.choice(["upcoming_milestone", "evergreen_story"])
            print(f"[REEL] News topic is >2 days old or not date-verified! Pivoting randomly to {piv_pillar}.", flush=True)
            mode = "evergreen_history"
            _piv_angle = _r_piv.choice(_future_angles) if piv_pillar == "upcoming_milestone" else _r_piv.choice(_past_angles)
            print(f"[REEL] Pivot angle: {_piv_angle}", flush=True)
            topic_brief, picked_kws, picked_poll, comp_insp = _pick_evergreen_topic(
                insights_ctx, viral_buzz, competitor_ctx, focus_angle=_piv_angle
            )
            fact_dossier = _fetch_live_topic_fact_dossier(topic_brief, picked_kws)
            scripts = _draft_three_scripts(
                mode, topic_brief, picked_kws, picked_poll, insights_ctx, trends,
                fact_dossier=fact_dossier, qa_feedback=qa_feedback, competitor_ctx=competitor_ctx,
            )
            win_idx, win_score = _audit_three_scripts(scripts, insights_ctx, fact_dossier=fact_dossier)
            chosen = scripts[win_idx]
    def _apply_fact_patches(target_script: dict, patches: List[dict]) -> None:
        if not patches or not isinstance(target_script.get("scenes"), list):
            return
        patch_by_num = {int(p["scene_number"]): p for p in patches if str(p.get("scene_number", "")).isdigit()}
        for idx_s, sc_item in enumerate(target_script["scenes"]):
            if not isinstance(sc_item, dict):
                continue
            snum = int(sc_item.get("scene_number") or (idx_s + 1))
            if snum in patch_by_num:
                p = patch_by_num[snum]
                for field in ("on_screen_text", "stat_badge", "narration", "spoken_tts"):
                    if p.get(field) and str(p[field]).strip():
                        sc_item[field] = str(p[field]).strip()
                print(f"[REEL] Deep Fact-Check auto-repaired Scene {snum} cleanly!", flush=True)

    # Universal Deep Fact-Check, Timeline & Auto-Repair Gate (stats, dates/years, venues, opponents, superlatives, news!)
    ok_ctx, ctx_reason, fact_patches = _verify_script_factual_context(
        str(chosen.get("topic", topic_brief)),
        " ".join(str(s.get("narration", "")) for s in (chosen.get("scenes") or []) if isinstance(s, dict)),
        fact_dossier=fact_dossier,
        scenes=chosen.get("scenes") or [],
    )
    print(f"[REEL] Deep Fact-Check Gate: valid={ok_ctx} | patches={len(fact_patches)} ({ctx_reason})", flush=True)
    if ok_ctx and fact_patches:
        _apply_fact_patches(chosen, fact_patches)
    if not ok_ctx:
        import random as _r_ctx
        print(f"[REEL] Outdated premise detected ({ctx_reason}) — pivoting to timeless cricket history story!", flush=True)
        mode = "evergreen_history"
        _safe_past_angle = _r_ctx.choice(_past_angles)
        topic_brief, picked_kws, picked_poll, comp_insp = _pick_evergreen_topic(
            insights_ctx, viral_buzz, competitor_ctx, focus_angle=_safe_past_angle
        )
        fact_dossier = _fetch_live_topic_fact_dossier(topic_brief, picked_kws)
        scripts = _draft_three_scripts(
            mode, topic_brief, picked_kws, picked_poll, insights_ctx, trends,
            fact_dossier=fact_dossier, qa_feedback=qa_feedback, competitor_ctx=competitor_ctx,
        )
        win_idx, win_score = _audit_three_scripts(scripts, insights_ctx, fact_dossier=fact_dossier)
        chosen = scripts[win_idx]
        ok_ctx2, ctx_reason2, fact_patches2 = _verify_script_factual_context(
            str(chosen.get("topic", topic_brief)),
            " ".join(str(s.get("narration", "")) for s in (chosen.get("scenes") or []) if isinstance(s, dict)),
            fact_dossier=fact_dossier,
            scenes=chosen.get("scenes") or [],
        )
        print(f"[REEL] Deep Fact-Check Gate (pivot): valid={ok_ctx2} | patches={len(fact_patches2)} ({ctx_reason2})", flush=True)
        if ok_ctx2 and fact_patches2:
            _apply_fact_patches(chosen, fact_patches2)

    script_kws = [str(k).strip() for k in chosen.get("seo_keywords", []) if str(k).strip()]
    seo_keywords = (script_kws or picked_kws or ["Indian Cricket", "Cricket Analysis"])[:5]
    _topic_low = str(chosen.get("topic", "") or "").lower()
    _is_rule_or_fact = any(k in _topic_low for k in ("rule", "law", "mcc", "icc", "wide", "no ball", "penalty", "dead ball", "secret", "fact", "umpire"))
    _default_cta = "YEH RULE FAIR HAI? BATAO!" if _is_rule_or_fact else "KAUN HAI BEST? BATAO!"
    poll_cta = str(chosen.get("poll_cta", "") or picked_poll or _default_cta).strip().upper()[:38]
    if any(bad in poll_cta for bad in ("YES YA NO", "1 YA 2", "YES OR NO")):
        poll_cta = _default_cta

    cap_data = _write_reel_caption(chosen, seo_keywords, poll_cta, mode, trends)
    hashtags = [str(h).strip() for h in cap_data.get("hashtags", []) if str(h).strip()][:5]
    raw_cap = str(cap_data.get("caption", "")).strip()
    # Strip any trailing hashtags from raw_cap so we enforce exact order: Caption -> SEO -> Hashtags
    cap_lines = [ln for ln in raw_cap.splitlines() if not (ln.strip().startswith("#") and len(ln.strip().split()) <= 8)]
    clean_cap = "\n".join(cap_lines).strip() or raw_cap
    seo_block = f"SEO: {', '.join(seo_keywords[:5])}" if seo_keywords else ""
    hash_block = " ".join(hashtags) if hashtags else ""
    parts_cap = [clean_cap]
    if seo_block:
        parts_cap.append(seo_block)
    if hash_block:
        parts_cap.append(hash_block)
    full_cap = "\n\n".join(parts_cap)

    recent_themes = _load_recent_themes()
    req_vis = str(chosen.get("visual_template", "broadcast_dataviz")).strip()
    req_cov = str(chosen.get("cover_template", "broadcast_gold")).strip()
    vis_tpl, cov_tpl = _pick_rotated_theme(req_vis, req_cov, str(chosen.get("topic", "")), recent_themes)
    _record_used_theme(vis_tpl)
    _story_bits = " | ".join(
        str(s.get("on_screen_text", "")).strip()
        for s in (chosen.get("scenes") or [])[:3]
        if isinstance(s, dict) and str(s.get("on_screen_text", "")).strip()
    )
    _story_fp = f"{str(chosen.get('topic', '')).strip()} — {_story_bits}".strip(" —")
    _record_used_topic(
        str(chosen.get("topic", "")),
        story_angle=_story_fp,
        series_badge=str(chosen.get("series_badge", "")),
    )
    _record_used_format(str(chosen.get("script_archetype", "")), str(chosen.get("topic", "")))
    print(f"[REEL] Theme selected: {vis_tpl} + {cov_tpl} (recent: {recent_themes[-2:]})", flush=True)
    cap_style = str(chosen.get("caption_style", "pill_red")).strip()
    if cap_style not in {"pill_red", "bold_yellow"}:
        cap_style = "pill_red"
    bgm_mood = str(chosen.get("bgm_mood", "debate")).strip()
    if bgm_mood not in {"hype", "suspense", "debate", "triumph", "emotional"}:
        bgm_mood = "debate"

    raw_scenes = [s for s in (chosen.get("scenes") or []) if isinstance(s, dict)][:12]
    scenes = [_safe_scene(s, i, total_scenes=max(4, len(raw_scenes))) for i, s in enumerate(raw_scenes)]
    scenes = _ensure_min_scenes(scenes, str(chosen.get("topic", "Cricket Deep Dive")), poll_cta, seo_keywords)
    scenes = _enforce_fast_cut_scene_pacing(scenes, str(chosen.get("topic", "Cricket Deep Dive")), min_scenes=8, max_scenes=16, max_words_per_scene=18)
    # Deterministic Frame-1 Quiz Spoiler Scrubber: NEVER leak 'MR 360', '360 DEGREE', or country on Scene 1 of a 3-hint quiz!
    if str(chosen.get("script_archetype", "")).strip() == "three_hint_quiz" and scenes:
        scenes[0] = scenes[0].model_copy(update={
            "visual_items": ["HINT 1: HARD", "HINT 2: MEDIUM", "HINT 3: EASY"],
            "player_name_tag": "MYSTERY LEGEND",
            "reveal_locked": True,
        })
        # Smart Conclusion-Matched Emotion/Ego-Triggering CTA Guard (never allow phantom names like 'RASHID YA HARDEEP?')
    _m_ya = re.search(r"\b([A-Za-z]{3,18})\s+(?:YA|VS)\s+([A-Za-z]{3,18})\b", poll_cta or "", flags=re.IGNORECASE)
    if _m_ya:
        _opt_a, _opt_b = _m_ya.group(1).lower(), _m_ya.group(2).lower()
        _generic_opts = {"yes", "no", "agree", "disagree", "spend", "save", "hit", "flop", "goat", "overrated", "genius", "cheating", "right", "wrong", "fair", "unfair", "keep", "drop", "pick", "bench", "aur", "koi"}
        _all_script_txt = (str(chosen.get("topic", "")) + " " + " ".join((s.narration or "") + " " + (s.on_screen_text or "") + " " + (s.player_name_tag or "") for s in scenes)).lower()
        if (_opt_a not in _generic_opts and _opt_a not in _all_script_txt) or (_opt_b not in _generic_opts and _opt_b not in _all_script_txt):
            # Build an engaging, conclusion-matched CTA that triggers cricket pride/ego/emotion instead of a generic label!
            _last_nar = ((scenes[-1].narration if scenes else "") + " " + (scenes[-2].narration if len(scenes) >= 2 else "")).lower()
            _hero_name = ""
            for _sc_h in scenes:
                _tg = (_sc_h.player_name_tag or "").strip()
                if _tg and _tg.upper() not in ("CRICKET", "MYSTERY", "MYSTERY LEGEND", "UNKNOWN", "POLL", "VOTE", "ZERONOISECRICKET"):
                    _hero_name = _tg.split()[0].upper()
                    break
            if any(k in _last_nar for k in ("goat", "match-winner", "match winner", "sabse bade", "sabse bada", "no.1", "number 1", "legend", "best")):
                poll_cta = f"{_hero_name} #1 YA KOI AUR? PROVE KARO!" if _hero_name else "ASLI #1 KAUN? PROVE KARO!"
            elif any(k in _last_nar for k in ("playing xi", "bench", "drop", "squad", "captain", "select")):
                poll_cta = "TUM CAPTAIN HOTE TOH KISKO CHUNTE?"
            elif any(k in _last_nar for k in ("refugee", "struggle", "comeback", "hosla", "inspire", "journey", "safar", "war")):
                poll_cta = f"{_hero_name} KE JAZBE KO 1-10 RATE KARO!" if _hero_name else "IS COMEBACK KO 1-10 RATE KARO!"
            elif any(k in _last_nar for k in ("haters", "controversy", "galat", "cheat", "unfair", "shock")):
                poll_cta = "AGREE YA GALAT? LOGIC LIKHO!"
            else:
                poll_cta = f"{_hero_name} REAL GOAT YA HYPE? BATAO!" if _hero_name else "APNA UNPOPULAR OPINION LIKHO!"


    valid_archetypes = {
        "standard_explainer", "four_vs_one_mystery", "stat_ladder_reveal",
        "deadpan_sarcasm", "over_by_over_story", "strawman_flip",
        "three_hint_quiz", "countdown_4_to_1",
        "reddit_aura_proof", "rule_of_physics_exception",
        "reverse_psych_praise", "double_standard_callout", "revenge_comeback_arc",
        "legend_elimination_grid", "modern_stars_rewind", "tribal_contrarian_arc",
        "upcoming_records_countdown", "squad_weakness_poll",
    }
    script_archetype = str(chosen.get("script_archetype", "standard_explainer")).strip()
    if script_archetype not in valid_archetypes:
        script_archetype = "standard_explainer"

    default_pacing_map = {
        "deadpan_sarcasm": "documentary_slow",
        "strawman_flip": "documentary_slow",
        "four_vs_one_mystery": "metronomic_ladder",
        "stat_ladder_reveal": "metronomic_ladder",
        "over_by_over_story": "high_energy",
        "three_hint_quiz": "metronomic_ladder",
        "countdown_4_to_1": "high_energy",
        "reddit_aura_proof": "balanced",
        "rule_of_physics_exception": "balanced",
        "reverse_psych_praise": "high_energy",
        "double_standard_callout": "high_energy",
        "revenge_comeback_arc": "documentary_slow",
        "legend_elimination_grid": "metronomic_ladder",
        "modern_stars_rewind": "high_energy",
        "tribal_contrarian_arc": "high_energy",
        "upcoming_records_countdown": "high_energy",
        "squad_weakness_poll": "high_energy",
        "standard_explainer": "balanced",
    }
    valid_pacings = {"documentary_slow", "metronomic_ladder", "high_energy", "balanced"}
    voice_pacing = str(chosen.get("voice_pacing", "")).strip()
    if voice_pacing not in valid_pacings:
        voice_pacing = default_pacing_map.get(script_archetype, "balanced")

    raw_tabs = chosen.get("chapter_tabs", [])
    chapter_tabs = [str(t).strip().upper()[:18] for t in raw_tabs if str(t).strip()][:3] if isinstance(raw_tabs, list) else []
    if len(chapter_tabs) < 3:
        chapter_tabs = ["01 HOOK", "02 REAL STATS", "03 VERDICT"]

    seed_basis = f"{chosen.get('topic', '')}|{datetime.now(timezone.utc).isoformat()}"
    motion_seed = int(hashlib.md5(seed_basis.encode("utf-8")).hexdigest()[:6], 16) % 999999
    template_blueprint = _generate_dynamic_template_blueprint(
        str(chosen.get('topic', '')), mode, script_archetype, str(chosen.get('theme_accent', '#F5B800')), motion_seed
    )

    # v2.0 Viral Guard: strip unnamed MYSTERY STAR placeholders & prevent Frame-1 mystery spoilers
    _PLACEHOLDER_NAMES = {
        "MYSTERY STAR", "UNKNOWN STAR", "TOP BARGAIN", "ASLI UNDERDOG",
        "MYSTERY PLAYER", "SECRET PLAYER", "UNKNOWN PLAYER", "MYSTERY",
    }
    _real_named_players = [
        sc.player_name_tag.strip()
        for sc in scenes
        if sc.player_name_tag and sc.player_name_tag.strip().upper() not in _PLACEHOLDER_NAMES
    ]
    for sc in scenes:
        if sc.player_name_tag and sc.player_name_tag.strip().upper() in _PLACEHOLDER_NAMES:
            sc.player_name_tag = _real_named_players[-1] if (_real_named_players and sc == scenes[-1]) else ""
        if sc.player_query and sc.player_query.strip().upper() in _PLACEHOLDER_NAMES:
            sc.player_query = _real_named_players[0] if _real_named_players else ""
    if len(scenes) >= 2:
        _s1_narr = (scenes[0].narration or "").lower()
        _s2_narr = (scenes[1].narration or "").lower()
        _is_mystery_open = any(
            kw in _s1_narr or kw in _s2_narr
            for kw in ("kaunsa", "kaun tha", "unknown talent", "mystery star", "guess karo")
        )
        if _is_mystery_open and scenes[0].player_name_tag:
            _ans_name = scenes[0].player_name_tag.strip().lower()
            scenes[0].player_name_tag = ""
            seo_keywords = [kw for kw in seo_keywords if _ans_name not in kw.lower()]

    # v2.0 Tautology CTA Guard: catch nonsensical 'COMMENT KANE YA LEGEND' / 'KOHLI YA GOAT' where both sides are the same person!
    _TAUTOLOGY_RE = re.compile(
        r"\b(?:COMMENT\s+)?([A-Z]{3,16})\s+(?:YA|OR)\s+(LEGEND|GOAT|KING|GREAT|HERO|STAR|MASTER|SIR|COMEBACK|JOURNEY|STORY|RETURN|LEGACY)\b",
        re.IGNORECASE,
    )
    if scenes:
        _last_sc_t = scenes[-1]
        _SINGLE_PRAISE_CTA_RE = re.compile(r"^\s*COMMENT\s+[A-Z]+\s+(?:GOAT|KING|LEGEND|HERO)\s*$", re.IGNORECASE)
        if _TAUTOLOGY_RE.search(poll_cta or "") or _TAUTOLOGY_RE.search(_last_sc_t.on_screen_text or "") or _SINGLE_PRAISE_CTA_RE.match(_last_sc_t.on_screen_text or ""):
            _hero_parts = _real_named_players[0].split() if _real_named_players else []
            _hero_t = (_hero_parts[-1].upper() if (len(_hero_parts) >= 2 and len(_hero_parts[0].rstrip(".")) <= 3) else (_hero_parts[0].upper() if _hero_parts else "UNKA"))
            _rival_t = next((nm.split()[-1].upper() for nm in _real_named_players[1:] if nm.split()[0].upper() != _hero_t), "")
            if _rival_t:
                poll_cta = f"{_hero_t} YA {_rival_t} — #1 KAUN?"
            else:
                poll_cta = f"{_hero_t} #1 YA KOI AUR? BATAO!"
            _last_sc_t.on_screen_text = poll_cta[:40]
            _last_sc_t.narration = _TAUTOLOGY_RE.sub(poll_cta, _last_sc_t.narration)

    # v2.0 Non-Quiz Mystery Pill Guard: strip misplaced quiz pills (e.g. NAME THE NEW STAR) on non-quiz Reels
    if script_archetype not in ("three_hint_quiz", "four_vs_one_mystery", "legend_elimination_grid"):
        _QUIZ_PILL_RE = re.compile(r"\b(?:NAME\s+THE\s+(?:NEW\s+)?(?:STAR|PLAYER|LEGEND)|GUESS\s+THE\s+(?:STAR|PLAYER))\b", re.IGNORECASE)
        for _qsc in scenes:
            if _qsc.badge_tag and _QUIZ_PILL_RE.search(_qsc.badge_tag):
                _qsc.badge_tag = ""
            if _qsc.stat_badge and _QUIZ_PILL_RE.search(_qsc.stat_badge):
                _qsc.stat_badge = ""

    # v2.0 Consecutive Stat-Badge Dedupe Guard: never repeat identical stat_badge back-to-back (e.g. 241 TEST WICKETS on Scene 1 & 2)
    for _si in range(1, len(scenes)):
        _prev_sb = (scenes[_si - 1].stat_badge or "").strip().upper()
        _curr_sb = (scenes[_si].stat_badge or "").strip().upper()
        if _curr_sb and _curr_sb == _prev_sb:
            scenes[_si].stat_badge = ""

    # v2.0 Binary CTA Alignment Guard: never show APNA NAAM BATAO when the final question is a binary choice (e.g. Kismat ya Skill)
    if scenes and script_archetype != "three_hint_quiz":
        _f_sc = scenes[-1]
        _f_narr = (_f_sc.narration or "").lower()
        if "apna naam" in (_f_sc.on_screen_text or "").lower() or "kaun hai best" in (poll_cta or "").lower():
            if "kismat" in _f_narr and "skill" in _f_narr:
                poll_cta = "KISMAT YA PURE SKILL?"
                _f_sc.on_screen_text = "KISMAT YA PURE SKILL?"
            elif "fair" in _f_narr and ("rule" in _f_narr or "badlav" in _f_narr):
                poll_cta = "FAIR THA YA RULE BADLO?"
                _f_sc.on_screen_text = "FAIR THA YA RULE BADLO?"

    # v2.0 Scrub banned "COMMENT 1 FOR X YA 2 FOR Y" from poll_cta as well
    if poll_cta:
        poll_cta = re.sub(
            r"COMMENT\s*1\s+FOR\s+([A-Z]{2,16})\s*(?:YA|OR)\s*2\s+FOR\s+([A-Z]{2,16})",
            r"\1 YA \2 — COMMENT KARO!",
            poll_cta,
            flags=re.IGNORECASE,
        )

    # v2.0 Mandatory Closing Engagement Trigger Guard: never end a non-outro Reel with zero comment hook
    if scenes and script_archetype != "three_hint_quiz" and not (poll_cta or "").strip():
        poll_cta = "AAPKA VOTE KISKO? COMMENT KARO!"

    # v2.0 Countdown Spoiler Guard: on `countdown_4_to_1`, NEVER show a full 4-player leaderboard on early scenes (#4/#3/#2)!
    if script_archetype == "countdown_4_to_1" and len(scenes) >= 3:
        for _ci, _csc in enumerate(scenes[:-1]):
            if _csc.visual_type in ("leaderboard_circle", "podium_cutout_bars") or (
                _ci <= 2 and len(_csc.visual_items or []) >= 3
            ):
                _csc.visual_type = "photo_frame"
                _csc.visual_items = []

    # v2.0 Three-Hint Quiz Finale Lock: NEVER ask for the player's name AFTER already revealing it!
    if script_archetype == "three_hint_quiz" and scenes:
        _q_last = scenes[-1]
        _q_bad_name_cta = re.compile(
            r"(?:name\s+comment|naam\s+(?:comment|batao|likho)|apn[ai]\s+name\s+comment)",
            re.IGNORECASE,
        )
        if _q_bad_name_cta.search(poll_cta or "") or _q_bad_name_cta.search(_q_last.on_screen_text or "") or _q_bad_name_cta.search(_q_last.narration or ""):
            poll_cta = "HINT 1, 2 YA 3?"
            _q_last.on_screen_text = "HINT 1, 2 YA 3?"
            _q_last.narration = _q_bad_name_cta.sub("Hint 1, 2 ya 3 comment", _q_last.narration or "")
            if _q_last.spoken_tts:
                _q_last.spoken_tts = re.sub(
                    r"(?:अपना|अपनी)\s*(?:नाम|नेम)\s*कमेंट\s*(?:कर\s*दो|करदो|करो|बताओ)",
                    "हिंट 1, 2 या 3 कमेंट करो",
                    _q_last.spoken_tts,
                )

    # v2.0 Mid-Follow CTA Guard: NEVER show 'REVEAL SE PEHLE FOLLOW KARO!' when there is no mystery/delayed reveal!
    _MYSTERY_ARCHETYPES = {"three_hint_quiz", "four_vs_one_mystery", "legend_elimination_grid", "stat_ladder_reveal"}
    if script_archetype not in _MYSTERY_ARCHETYPES:
        for _sc_m in scenes:
            if _sc_m.mid_follow_cta and "REVEAL" in _sc_m.mid_follow_cta.upper():
                _sc_m.mid_follow_cta = ""

    # Clean up boring binary YES/NO CTA headlines AND auto-align poll_cta with actual final narration
    _valid_endings = {"named_poll", "music_swell_outro", "mic_drop_callback", "prediction_cta", "tribal_follow"}
    _resolved_ending = (
        str(chosen.get("ending_style", "named_poll")).strip()
        if str(chosen.get("ending_style", "")).strip() in _valid_endings
        else ("music_swell_outro" if script_archetype == "revenge_comeback_arc" else "named_poll")
    )
    if scenes:
        last_sc = scenes[-1]
        last_narr = (last_sc.narration or "").lower()
        has_real_question = ("?" in last_narr) or any(
            q in last_narr for q in ("batao", "comment", "kaun", "kiska", "kisne", "aapke hisaab", "your pick", "kya lagta")
        )
        if not has_real_question:
            # Final scene is a dramatic mic-drop statement — do NOT slap a mismatched poll pill on screen!
            _resolved_ending = "mic_drop_callback"
            poll_cta = ""
        else:
            if any(bad in last_sc.on_screen_text.upper() for bad in ("COMMENT YES", "YES YA NO", "1 YA 2")):
                last_sc.on_screen_text = poll_cta[:40] if poll_cta else "AAPKA VERDICT?"
            if re.search(r"comment\s+mein\s+likho[^?!.]{0,30}fan\??", last_sc.narration or "", flags=re.IGNORECASE):
                last_sc.narration = re.sub(
                    r"comment\s+mein\s+likho[^?!.]{0,35}fan\??",
                    "comment mein YES ya NO likhkar batao!",
                    last_sc.narration,
                    flags=re.IGNORECASE,
                )
            if any(bad in last_sc.badge_tag.upper() for bad in ("COMMENT POLL", "POLL CTA")):
                last_sc.badge_tag = "FAN VERDICT"

    return ReelScriptPackage(
        mode=mode,
        topic=str(chosen.get("topic", "Cricket Deep Dive"))[:138],
        cover_headline=str(chosen.get("cover_headline", "CRICKET MASTERCLASS")).upper()[:70],
        cover_highlight=str(chosen.get("cover_highlight", "")).upper()[:40],
        cover_eyebrow=str(chosen.get("cover_eyebrow", "CRICKET MYSTERY" if mode == "evergreen_history" else "CRICKET DEEP DIVE")).upper()[:36],
        cover_stamp=str(chosen.get("cover_stamp", "")).upper()[:24],
        cover_stat_pill=str(chosen.get("cover_stat_pill", "")).upper()[:38],
        theme_accent=str(chosen.get("theme_accent", "#F5B800")),
        visual_template=vis_tpl,  # type: ignore
        cover_template=cov_tpl,  # type: ignore
        caption_style=cap_style,  # type: ignore
        bgm_mood=bgm_mood,  # type: ignore
        script_archetype=script_archetype,  # type: ignore
        voice_pacing=voice_pacing,  # type: ignore
        chapter_tabs=chapter_tabs,
        motion_seed=motion_seed,
        competitor_inspiration=("" if "zeronoisecricket" in (comp_insp or "").lower() else comp_insp),
        scenes=scenes,
        caption=full_cap,
        hashtags=hashtags,
        seo_keywords=seo_keywords,
        poll_cta=poll_cta,
        series_badge=str(chosen.get("series_badge", "")).strip().upper()[:42],
        ending_style=_resolved_ending,  # type: ignore
        script_score=win_score,
        template_blueprint=template_blueprint,
        trend_used=str(chosen.get("trend_used", "")),
    )


def generate_creator_assistant_ideas(live_items: List[RawFeedItem], trends: TrendBrief) -> List[Dict[str, Any]]:
    """Daily Creator Assistant Brief: 4 fresh Hinglish Reel ideas combining Competitor Outliers,
    our own IG Insights, Reddit buzz, and upcoming cricket fixtures -> Telegram."""
    try:
        insights_playbook = refresh_reel_insights_playbook(force=False, notify=False)
    except Exception:
        insights_playbook = read_json("reels_insights_playbook.json", {})
    insights_ctx = _format_insights_context(insights_playbook)
    competitor_ctx = get_competitor_outlier_context()
    viral_buzz = _scout_viral_creator_buzz(max_items=12)
    headlines = "\n".join(f"- {i.title}" for i in live_items[:8]) or "None."

    prompt = (
        "You are the personal Hinglish Cricket Creator Assistant for @zeronoisecricket.\n"
        "Generate 4 HIGH-VIRALITY, READY-TO-MAKE Hinglish Instagram Reel ideas for today:\n"
        "  Idea 1: COMPETITOR OUTLIER RE-ANGLE (or Part-2 sequel if no competitors added yet).\n"
        "  Idea 2: SQUAD SHOCK / FAN-WAR DEBATE ('Kyun...?', 'No X?!') for Scrapbook Polaroid style.\n"
        "  Idea 3: SMART UPCOMING TOURNAMENT ANGLE (e.g. WTC 2027 Qualification Math & Team India's Road to Final, Best Possible Playing XI + Whom to Bench & Why, or Tactical Squad Breakdown — every why/how/what/when backed by data, facts, news, or stats + clear verdict) for Broadcast Data-Viz style.\n"
        "  Idea 4: COMEBACK / UNTOLD CRICKET MYSTERY ('Ban se ₹6 Cr' / 'Double Toss' style).\n\n"
        f"{competitor_ctx}\n\n"
        f"OUR OWN INSTAGRAM REELS INSIGHTS:\n{insights_ctx}\n\n"
        f"LIVE VIRAL CRICKET BUZZ:\n{viral_buzz}\n\n"
        f"LATEST CRICKET HEADLINES:\n{headlines}\n\n"
        'Return strict JSON: {"ideas": [{"title": "...", "why_it_works": "1 crisp sentence", '
        '"two_sec_hook": "exact 2-second Hinglish hook", "visual_template": "scrapbook_board|broadcast_dataviz|cinematic_doc|stadium_cutout_2d", '
        '"cover_template": "scrapbook_polaroid|dramatic_cutout|broadcast_gold", '
        '"on_screen_poll": "e.g. Comment A ya B", "seo_keywords": ["Player", "Team", "IPL 2027"]}]}'
    )
    raw_data = call_json(prompt, role="editorial")
    data = {"ideas": raw_data} if isinstance(raw_data, list) else _as_dict(raw_data)
    ideas = data.get("ideas", [])[:4]
    write_json("creator_assistant_ideas.json", {"ideas": ideas})

    if ideas:
        lines = ["💡 [CREATOR ASSISTANT — TODAY'S TOP 4 HINGLISH REEL IDEAS]\n"]
        for i, idea in enumerate(ideas, 1):
            kws = ", ".join(idea.get("seo_keywords", [])[:4])
            lines.append(
                f"{i}. {idea.get('title', '')}\n"
                f"   Hook (0-2s): \"{idea.get('two_sec_hook', '')}\"\n"
                f"   Style: {idea.get('visual_template', 'scrapbook_board')} + {idea.get('cover_template', 'scrapbook_polaroid')}\n"
                f"   Poll: {idea.get('on_screen_poll', '')} | SEO: {kws}\n"
                f"   Why: {idea.get('why_it_works', '')}"
            )
        notify_telegram("\n\n".join(lines)[:3800])
    return ideas
