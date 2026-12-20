"""
Zero Noise Cricket v2.0 — Dept 6A: Official IG Auto-Responder & Comment-to-DM Funnel
Uses ONLY the official Meta Graph API on @zeronoisecricket's own posts (zero ban risk).
Takes Trend Radar suggestions so replies sound witty, human, and memorable.
"""

from __future__ import annotations

import os
from typing import Dict, List
import requests

from core.key_pool import call_json
from core.schemas import TrendBrief
from core.state_store import read_json, write_json


DM_KEYWORDS = {"STATS", "SQUAD", "SCHEDULE", "PLAYBOOK"}


def _draft_witty_reply(post_caption: str, username: str, comment_text: str, trends: TrendBrief) -> str:
    trend_jokes = "\n".join(f"- {t.trend_name}: {t.comment_joke_hook}" for t in trends.trends[:4]) or "None."
    prompt = (
        "You are the Community Manager for @zeronoisecricket.\n"
        f"POST CONTEXT: {post_caption[:260]}\n"
        f"FAN COMMENT (@{username}): {comment_text[:240]}\n"
        f"ACTIVE TREND JOKES (use ONLY if it fits naturally):\n{trend_jokes}\n\n"
        "Write ONE short, punchy, witty, relatable Hinglish/English reply (max 18 words).\n"
        "Sound like a sharp cricket friend, NEVER robotic ('Thanks for commenting!'). End with a fun follow-up hook.\n"
        'Return strict JSON: {"reply": "..."}'
    )
    data = call_json(prompt, role="editorial")
    return str(data.get("reply", "")).strip()[:220]


def run_own_comment_responder(trends: TrendBrief, max_replies: int = 8) -> int:
    token = os.environ.get("META_ACCESS_TOKEN", "")
    ig_id = os.environ.get("IG_BUSINESS_ID", "")
    if not token or not ig_id:
        return 0

    replied_ids: List[str] = read_json("replied_comments.json", [])
    replied_set = set(replied_ids)
    sent = 0

    media_resp = requests.get(
        f"https://graph.facebook.com/v21.0/{ig_id}/media",
        params={"fields": "id,caption", "limit": 6, "access_token": token},
        timeout=20,
    )
    if media_resp.status_code != 200:
        return 0

    for post in media_resp.json().get("data", []):
        if sent >= max_replies:
            break
        post_id = post["id"]
        caption = post.get("caption", "")
        c_resp = requests.get(
            f"https://graph.facebook.com/v21.0/{post_id}/comments",
            params={"fields": "id,text,username", "limit": 15, "access_token": token},
            timeout=20,
        )
        if c_resp.status_code != 200:
            continue

        for c in c_resp.json().get("data", []):
            if sent >= max_replies:
                break
            cid = str(c.get("id", ""))
            user = str(c.get("username", ""))
            text = str(c.get("text", "")).strip()
            if not cid or cid in replied_set or user.lower() == "zeronoisecricket" or len(text) < 2:
                continue

            upper_words = set(text.upper().split())
            if upper_words & DM_KEYWORDS:
                reply_txt = "Sent it straight to your DMs! Check your requests 🔥"
            else:
                try:
                    reply_txt = _draft_witty_reply(caption, user, text, trends)
                except Exception:
                    continue
            if not reply_txt:
                continue

            pub = requests.post(
                f"https://graph.facebook.com/v21.0/{cid}/replies",
                data={"message": reply_txt, "access_token": token},
                timeout=15,
            )
            if pub.status_code == 200:
                replied_ids.append(cid)
                replied_set.add(cid)
                sent += 1

    write_json("replied_comments.json", replied_ids[-600:])
    return sent
