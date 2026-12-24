"""
Zero Noise Cricket v2.0 — Auto-Publisher & Telegram Reporter
Uploads QA-approved graphics to Cloudinary, auto-publishes to Instagram & Facebook Page,
and sends concise live/failure notifications to Telegram.
"""

from __future__ import annotations

import hashlib
import json
import os
import time
from pathlib import Path
from typing import Dict, Optional
import requests


def upload_to_cloudinary(image_path: Path) -> str:
    cloud = os.environ["CLOUDINARY_CLOUD_NAME"]
    api_key = os.environ["CLOUDINARY_API_KEY"]
    api_secret = os.environ["CLOUDINARY_API_SECRET"]
    ts = str(int(time.time()))
    sig = hashlib.sha1(f"timestamp={ts}{api_secret}".encode("utf-8")).hexdigest()
    with image_path.open("rb") as f:
        resp = requests.post(
            f"https://api.cloudinary.com/v1_1/{cloud}/image/upload",
            data={"api_key": api_key, "timestamp": ts, "signature": sig},
            files={"file": f},
            timeout=30,
        )
    resp.raise_for_status()
    return resp.json()["secure_url"]


def _wait_for_ig_container(creation_id: str, token: str, max_wait: int = 24) -> None:
    """Polls Instagram media container status until FINISHED before calling media_publish."""
    for _ in range(max(1, max_wait // 4)):
        time.sleep(4)
        try:
            st = requests.get(
                f"https://graph.facebook.com/v21.0/{creation_id}",
                params={"fields": "status_code", "access_token": token},
                timeout=15,
            )
            if st.status_code == 200:
                code = (st.json().get("status_code") or "").upper()
                if code == "FINISHED":
                    return
                if code == "ERROR":
                    print(f"[Publisher] IG container {creation_id} reported ERROR: {st.text[:300]}")
                    return
        except Exception:
            pass


def publish_to_instagram_and_facebook(image_url: str, caption: str) -> Dict[str, str]:
    token = os.environ.get("META_ACCESS_TOKEN", "")
    ig_id = os.environ.get("IG_BUSINESS_ID", "")
    fb_page_id = os.environ.get("FB_PAGE_ID", "")
    result = {"ig_id": "", "fb_id": ""}

    if token and ig_id:
        c = requests.post(
            f"https://graph.facebook.com/v21.0/{ig_id}/media",
            data={"image_url": image_url, "caption": caption, "access_token": token},
            timeout=30,
        )
        if c.status_code != 200:
            raise RuntimeError(f"IG /media failed ({c.status_code}): {c.text[:400]}")
        creation_id = c.json()["id"]
        _wait_for_ig_container(creation_id, token)

        p = requests.post(
            f"https://graph.facebook.com/v21.0/{ig_id}/media_publish",
            data={"creation_id": creation_id, "access_token": token},
            timeout=30,
        )
        if p.status_code == 403 or p.status_code >= 500:
            # Retry once after a short pause in case Meta container just finished
            time.sleep(6)
            p = requests.post(
                f"https://graph.facebook.com/v21.0/{ig_id}/media_publish",
                data={"creation_id": creation_id, "access_token": token},
                timeout=30,
            )
        if p.status_code != 200:
            raise RuntimeError(f"IG /media_publish failed ({p.status_code}): {p.text[:400]}")
        result["ig_id"] = p.json().get("id", "")

    if token and fb_page_id:
        fb = requests.post(
            f"https://graph.facebook.com/v21.0/{fb_page_id}/photos",
            data={"url": image_url, "caption": caption, "access_token": token},
            timeout=30,
        )
        if fb.status_code == 200:
            result["fb_id"] = fb.json().get("post_id", fb.json().get("id", ""))
        else:
            print(f"[Publisher] FB /photos returned {fb.status_code}: {fb.text[:300]}")

    return result


def _prepare_telegram_photo(photo_path: Path) -> Path:
    """Compresses oversized PNGs to a crisp JPEG (< 2MB) so Telegram sendPhoto never rejects or times out."""
    try:
        if photo_path.stat().st_size <= 2_500_000 and photo_path.suffix.lower() in (".jpg", ".jpeg"):
            return photo_path
        from PIL import Image
        jpg_path = photo_path.with_name(f"{photo_path.stem}_tg.jpg")
        with Image.open(photo_path) as im:
            im.convert("RGB").save(jpg_path, format="JPEG", quality=88, optimize=True)
        if jpg_path.exists() and jpg_path.stat().st_size > 10_000:
            return jpg_path
    except Exception:
        pass
    return photo_path


def notify_telegram(
    text: str,
    photo_path: Optional[Path] = None,
    reply_markup: Optional[Dict] = None,
) -> None:
    bot = os.environ.get("TELEGRAM_BOT_TOKEN", "")
    chat_id = os.environ.get("TELEGRAM_CHAT_ID", "")
    if not bot or not chat_id:
        print("[Telegram] Skipped: TELEGRAM_BOT_TOKEN or TELEGRAM_CHAT_ID missing", flush=True)
        return

    sent_photo = False
    if photo_path and photo_path.exists():
        try:
            upload_path = _prepare_telegram_photo(photo_path)
            # Keep caption safely <= 940 chars so multi-byte emojis never breach Telegram's 1024 UTF-16 limit
            data = {"chat_id": chat_id, "caption": text[:940]}
            if reply_markup:
                data["reply_markup"] = json.dumps(reply_markup)
            with upload_path.open("rb") as f:
                resp = requests.post(
                    f"https://api.telegram.org/bot{bot}/sendPhoto",
                    data=data,
                    files={"photo": f},
                    timeout=35,
                )
            if resp.status_code == 200:
                print("[Telegram] sendPhoto delivered OK", flush=True)
                sent_photo = True
            else:
                print(f"[Telegram] sendPhoto failed ({resp.status_code}): {resp.text[:300]} -> falling back to sendMessage", flush=True)
        except Exception as e:
            print(f"[Telegram] sendPhoto exception: {e} -> falling back to sendMessage", flush=True)

    if not sent_photo:
        try:
            payload = {"chat_id": chat_id, "text": text[:4000]}
            if reply_markup:
                payload["reply_markup"] = reply_markup
            resp = requests.post(
                f"https://api.telegram.org/bot{bot}/sendMessage",
                json=payload,
                timeout=25,
            )
            if resp.status_code == 200:
                print("[Telegram] sendMessage delivered OK", flush=True)
            else:
                print(f"[Telegram] sendMessage failed ({resp.status_code}): {resp.text[:300]}", flush=True)
        except Exception as e:
            print(f"[Telegram] sendMessage exception: {e}", flush=True)


def publish_carousel_to_instagram_and_facebook(image_urls: list[str], caption: str) -> Dict[str, str]:
    """Publishes a 5-7 slide carousel to Instagram and multi-photo album to Facebook Page."""
    token = os.environ.get("META_ACCESS_TOKEN", "")
    ig_id = os.environ.get("IG_BUSINESS_ID", "")
    fb_page_id = os.environ.get("FB_PAGE_ID", "")
    result = {"ig_id": "", "fb_id": ""}

    if token and ig_id and len(image_urls) >= 2:
        child_ids = []
        for u in image_urls[:10]:
            r = requests.post(
                f"https://graph.facebook.com/v21.0/{ig_id}/media",
                data={"image_url": u, "is_carousel_item": "true", "access_token": token},
                timeout=30,
            )
            r.raise_for_status()
            child_ids.append(r.json()["id"])
            time.sleep(1)

        parent = requests.post(
            f"https://graph.facebook.com/v21.0/{ig_id}/media",
            data={
                "media_type": "CAROUSEL",
                "children": ",".join(child_ids),
                "caption": caption,
                "access_token": token,
            },
            timeout=30,
        )
        parent.raise_for_status()
        creation_id = parent.json()["id"]
        time.sleep(4)
        pub = requests.post(
            f"https://graph.facebook.com/v21.0/{ig_id}/media_publish",
            data={"creation_id": creation_id, "access_token": token},
            timeout=30,
        )
        pub.raise_for_status()
        result["ig_id"] = pub.json().get("id", "")

    if token and fb_page_id and image_urls:
        attached = []
        for u in image_urls[:10]:
            r = requests.post(
                f"https://graph.facebook.com/v21.0/{fb_page_id}/photos",
                data={"url": u, "published": "false", "access_token": token},
                timeout=30,
            )
            if r.status_code == 200 and r.json().get("id"):
                attached.append({"media_fbid": r.json()["id"]})
        if attached:
            post_data = {"message": caption, "access_token": token}
            for idx, item in enumerate(attached):
                post_data[f"attached_media[{idx}]"] = f'{{"media_fbid":"{item["media_fbid"]}"}}'
            fb = requests.post(f"https://graph.facebook.com/v21.0/{fb_page_id}/feed", data=post_data, timeout=30)
            if fb.status_code == 200:
                result["fb_id"] = fb.json().get("id", "")

    return result


def upload_video_to_cloudinary(video_path: Path) -> str:
    cloud = os.environ["CLOUDINARY_CLOUD_NAME"]
    api_key = os.environ["CLOUDINARY_API_KEY"]
    api_secret = os.environ["CLOUDINARY_API_SECRET"]
    ts = str(int(time.time()))
    sig = hashlib.sha1(f"timestamp={ts}{api_secret}".encode("utf-8")).hexdigest()
    with video_path.open("rb") as f:
        resp = requests.post(
            f"https://api.cloudinary.com/v1_1/{cloud}/video/upload",
            data={"api_key": api_key, "timestamp": ts, "signature": sig},
            files={"file": f},
            timeout=180,
        )
    resp.raise_for_status()
    return resp.json()["secure_url"]


def publish_reel_to_instagram_and_facebook(video_url: str, cover_url: str, caption: str) -> Dict[str, str]:
    """Publishes a 9:16 Reel with custom cover thumbnail to Instagram Reels and Facebook Page."""
    token = os.environ.get("META_ACCESS_TOKEN", "")
    ig_id = os.environ.get("IG_BUSINESS_ID", "")
    fb_page_id = os.environ.get("FB_PAGE_ID", "")
    result = {"ig_id": "", "fb_id": ""}

    if token and ig_id:
        payload = {
            "media_type": "REELS",
            "video_url": video_url,
            "caption": caption,
            "share_to_feed": "true",
            "access_token": token,
        }
        if cover_url:
            payload["cover_url"] = cover_url
        c = requests.post(f"https://graph.facebook.com/v21.0/{ig_id}/media", data=payload, timeout=40)
        c.raise_for_status()
        creation_id = c.json()["id"]

        # Poll container processing status cleanly before publishing
        for _ in range(24):
            time.sleep(5)
            st = requests.get(
                f"https://graph.facebook.com/v21.0/{creation_id}",
                params={"fields": "status_code", "access_token": token},
                timeout=15,
            )
            code = st.json().get("status_code", "") if st.status_code == 200 else ""
            if code == "FINISHED":
                break
            if code == "ERROR":
                raise RuntimeError(f"Instagram Reel container failed: {st.text[:200]}")

        p = requests.post(
            f"https://graph.facebook.com/v21.0/{ig_id}/media_publish",
            data={"creation_id": creation_id, "access_token": token},
            timeout=30,
        )
        p.raise_for_status()
        result["ig_id"] = p.json().get("id", "")

    if token and fb_page_id:
        # 1. Exchange User/System token for the Page Access Token (required for Facebook Page Reels/Videos)
        page_token = token
        try:
            pt_r = requests.get(
                f"https://graph.facebook.com/v21.0/{fb_page_id}",
                params={"fields": "access_token", "access_token": token},
                timeout=15,
            )
            if pt_r.status_code == 200 and pt_r.json().get("access_token"):
                page_token = pt_r.json()["access_token"]
        except Exception as exc:
            print(f"[FB Cross-Post] Page token lookup note: {exc}", flush=True)

        # 2. Try native Facebook Video Reels 3-step API (start -> rupload file_url -> finish)
        fb_posted = False
        try:
            start_r = requests.post(
                f"https://graph.facebook.com/v21.0/{fb_page_id}/video_reels",
                data={"upload_phase": "start", "access_token": page_token},
                timeout=25,
            )
            if start_r.status_code == 200 and start_r.json().get("video_id"):
                fb_vid_id = start_r.json()["video_id"]
                up_url = start_r.json().get("upload_url") or f"https://rupload.facebook.com/video-upload/v21.0/{fb_vid_id}"
                up_r = requests.post(
                    up_url,
                    headers={"Authorization": f"OAuth {page_token}", "file_url": video_url},
                    timeout=90,
                )
                if up_r.status_code == 200:
                    fin_r = requests.post(
                        f"https://graph.facebook.com/v21.0/{fb_page_id}/video_reels",
                        data={
                            "upload_phase": "finish",
                            "video_id": fb_vid_id,
                            "video_state": "PUBLISHED",
                            "description": caption,
                            "access_token": page_token,
                        },
                        timeout=45,
                    )
                    if fin_r.status_code == 200 and fin_r.json().get("success", True):
                        result["fb_id"] = str(fb_vid_id)
                        fb_posted = True
                        print(f"[FB Cross-Post] Published native Facebook Reel ID: {fb_vid_id}", flush=True)
                    else:
                        print(f"[FB Cross-Post] video_reels finish failed ({fin_r.status_code}): {fin_r.text[:220]}", flush=True)
                else:
                    print(f"[FB Cross-Post] video_reels upload failed ({up_r.status_code}): {up_r.text[:220]}", flush=True)
            else:
                print(f"[FB Cross-Post] video_reels start failed ({start_r.status_code}): {start_r.text[:220]}", flush=True)
        except Exception as exc:
            print(f"[FB Cross-Post] video_reels exception: {exc}", flush=True)

        # 3. Fallback to standard Page /videos endpoint using Page Access Token
        if not fb_posted:
            try:
                fb = requests.post(
                    f"https://graph.facebook.com/v21.0/{fb_page_id}/videos",
                    data={"file_url": video_url, "description": caption, "access_token": page_token},
                    timeout=60,
                )
                if fb.status_code == 200:
                    result["fb_id"] = str(fb.json().get("id", ""))
                    print(f"[FB Cross-Post] Published via /videos fallback ID: {result['fb_id']}", flush=True)
                else:
                    print(f"[FB Cross-Post] /videos fallback failed ({fb.status_code}): {fb.text[:240]}", flush=True)
            except Exception as exc:
                print(f"[FB Cross-Post] /videos fallback exception: {exc}", flush=True)

    return result
