"""
Zero Noise Cricket v2.0 — Dept 7C: Corporate Daily Learner & Manual /learn Engine
Strict fixes carried over from v4:
  1. Dedicated 'reel_cover_thumbnail' category with Founder-intent override.
  2. 20.5 MB Telegram file limit (supports 38s muted videos/animations/documents).
  3. NEVER strips media into text-only LLMs; fails cleanly without polluting playbook.
  4. Saves rollback snapshot (design_playbook_prev.json) before every update.
"""

from __future__ import annotations

import os
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional
import requests

from core.key_pool import call_json
from core.state_store import read_json, write_json
from departments.publishing.publisher import notify_telegram


LEARN_CATEGORIES = [
    "breaking_news_post",
    "milestone_poster",
    "carousel_design",
    "reel_cover_thumbnail",
    "explainer_reel_style",
    "hype_edit_style",
    "caption_and_hook",
]

COVER_INTENT_RE = re.compile(r"\b(cover\s*image|cover\s*style|thumbnail|reel\s*cover|grid\s*cover)\b", re.IGNORECASE)
MAX_TG_BYTES = 20_500_000


def _download_telegram_media(file_id: str, out_dir: Path) -> Optional[Path]:
    bot = os.environ.get("TELEGRAM_BOT_TOKEN", "")
    if not bot or not file_id:
        return None
    r = requests.get(f"https://api.telegram.org/bot{bot}/getFile", params={"file_id": file_id}, timeout=20)
    if r.status_code != 200 or not r.json().get("ok"):
        return None
    info = r.json()["result"]
    if int(info.get("file_size", 0)) > MAX_TG_BYTES:
        return None
    fpath = info["file_path"]
    ext = Path(fpath).suffix or ".jpg"
    dest = out_dir / f"learn_media{ext}"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dl = requests.get(f"https://api.telegram.org/file/bot{bot}/{fpath}", timeout=40)
    if dl.status_code != 200:
        return None
    dest.write_bytes(dl.content)
    return dest


def learn_from_manual_upload(file_id: str, caption_note: str, work_dir: Path) -> bool:
    media_path = _download_telegram_media(file_id, work_dir) if file_id else None
    if file_id and not media_path:
        notify_telegram("⚠️ [v2.0 Learner] Could not download your Telegram media (exceeds 20.5MB or expired). Playbook unchanged.")
        return False

    # If video was uploaded, extract a sharp middle frame for Vision analysis
    inspect_path = media_path
    if media_path and media_path.suffix.lower() in (".mp4", ".mov", ".webm", ".mkv"):
        import subprocess

        frame_jpg = work_dir / "video_frame.jpg"
        subprocess.run(
            ["ffmpeg", "-y", "-ss", "2", "-i", str(media_path), "-vframes", "1", str(frame_jpg)],
            capture_output=True,
        )
        if frame_jpg.exists():
            inspect_path = frame_jpg

    forced_cat = "reel_cover_thumbnail" if COVER_INTENT_RE.search(caption_note or "") else ""
    prompt = (
        "You are the Corporate Design & Content Learner for @zeronoisecricket.\n"
        f"FOUNDER INSTRUCTION: {caption_note or 'Extract reusable high-engagement design/content patterns.'}\n"
        f"ALLOWED CATEGORIES: {', '.join(LEARN_CATEGORIES)}\n"
        + (f"REQUIRED CATEGORY (Founder specified): {forced_cat}\n" if forced_cat else "")
        + "\nAnalyze the attached visual carefully and extract concrete, reusable design/typography/composition/hook rules.\n"
        'Return strict JSON: {"category": "...", "rules": ["rule 1", "rule 2", "rule 3"], "summary": "1-sentence summary"}'
    )
    try:
        learned = call_json(prompt, role="auditor", image_path=str(inspect_path) if inspect_path else None)
    except Exception as exc:
        notify_telegram(f"⚠️ [v2.0 Learner] Vision API temporarily unavailable ({exc}). Playbook NOT modified.")
        return False

    cat = forced_cat or str(learned.get("category", "breaking_news_post"))
    if cat not in LEARN_CATEGORIES:
        cat = "breaking_news_post"
    rules = [str(r).strip() for r in learned.get("rules", []) if str(r).strip()][:5]

    playbook = read_json("design_playbook.json", {"version": 1, "categories": {}})
    write_json("design_playbook_prev.json", playbook)  # Rollback snapshot

    playbook["version"] = int(playbook.get("version", 1)) + 1
    playbook["updated_at"] = datetime.now(timezone.utc).isoformat()
    cat_list = playbook.setdefault("categories", {}).setdefault(cat, [])
    cat_list.extend(rules)
    playbook["categories"][cat] = cat_list[-15:]
    write_json("design_playbook.json", playbook)

    notify_telegram(
        f"🧠 [v2.0 PLAYBOOK UPDATED v{playbook['version']}]\n"
        f"Category: {cat}\n"
        f"Learned:\n- " + "\n- ".join(rules)
    )
    return True
